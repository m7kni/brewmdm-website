/**
 * In-code OTLP/HTTP trace export, replacing Cloudflare's native traces export.
 *
 * Why: the native export cannot set resource attributes, so Grafana's Knowledge
 * Graph saw this service with no `deployment.environment.name`. This module
 * sends the same request as one SERVER span plus CLIENT spans for D1, fetch and
 * other bindings, straight to Grafana Cloud's OTLP gateway (a Worker cannot
 * reach the studio collector). The pattern is adapted from the dmarc-reporties
 * Worker's `src/observability/otlp.ts`: JSON over fetch, authorization read
 * from the same Secrets Store secret, everything inside `waitUntil`, and an
 * export failure never reaches the request path.
 *
 * Resource attributes are fixed seams: `service.name` is never changed (dashboards
 * and alerts key on it), `service.namespace` is the product, and
 * `deployment.environment.name` is only ever "production" or "test".
 */

export const SERVICE_NAME = "brewmdm-website";
export const SERVICE_NAMESPACE = "brewmdm";

export type DeploymentEnvironment = "production" | "test";

export interface TelemetryEnv {
  /** OTLP/HTTP base, e.g. https://otlp-gateway-prod-gb-south-1.grafana.net/otlp. Export is off when unset. */
  OTLP_EXPORT_ENDPOINT?: string;
  /** Secrets Store binding holding a full "Basic ..." Authorization header value. */
  OTLP_EXPORT_AUTHORIZATION_STORE?: { get(): Promise<string> };
  /** Per-wrangler-environment var; "production" when unset. Anything but production or test maps to test. */
  DEPLOYMENT_ENVIRONMENT?: string;
}

interface Attribute {
  key: string;
  value: { stringValue?: string; intValue?: string; boolValue?: boolean };
}

interface SpanRecord {
  traceId: string;
  spanId: string;
  parentSpanId?: string;
  name: string;
  kind: 2 | 3;
  startTimeUnixNano: string;
  endTimeUnixNano: string;
  attributes: Attribute[];
  status: { code: 1 | 2; message?: string };
}

type AttributeInput = Record<string, string | number | boolean | undefined>;

export function normaliseEnvironment(value: string | undefined): DeploymentEnvironment {
  const v = value?.trim().toLowerCase();
  if (v === undefined || v === "" || v === "production" || v === "prod") return "production";
  return "test";
}

function hex(length: number): string {
  const bytes = new Uint8Array(length);
  crypto.getRandomValues(bytes);
  return [...bytes].map((b) => b.toString(16).padStart(2, "0")).join("");
}

function nanos(ms: number): string {
  return String(BigInt(Math.round(ms * 1000)) * 1000n);
}

function toAttributes(input: AttributeInput): Attribute[] {
  const out: Attribute[] = [];
  for (const [key, value] of Object.entries(input)) {
    if (value === undefined) continue;
    if (typeof value === "string") out.push({ key, value: { stringValue: value } });
    else if (typeof value === "boolean") out.push({ key, value: { boolValue: value } });
    else out.push({ key, value: { intValue: String(Math.trunc(value)) } });
  }
  return out;
}

/** Collects the spans of one request. Request-local: nothing is shared across requests. */
export class Tracer {
  readonly traceId = hex(16);
  readonly rootSpanId = hex(8);
  readonly spans: SpanRecord[] = [];

  /** Runs `work` as a CLIENT span under the request's SERVER span. */
  async client<T>(name: string, attributes: AttributeInput, work: () => Promise<T>): Promise<T> {
    const start = Date.now();
    const spanId = hex(8);
    try {
      const result = await work();
      this.record(spanId, name, 3, start, attributes, { code: 1 });
      return result;
    } catch (error) {
      this.record(spanId, name, 3, start, attributes, {
        code: 2,
        message: error instanceof Error ? error.name : "error",
      });
      throw error;
    }
  }

  record(
    spanId: string,
    name: string,
    kind: 2 | 3,
    startMs: number,
    attributes: AttributeInput,
    status: SpanRecord["status"],
  ): void {
    this.spans.push({
      traceId: this.traceId,
      spanId,
      ...(kind === 3 ? { parentSpanId: this.rootSpanId } : {}),
      name,
      kind,
      startTimeUnixNano: nanos(startMs),
      endTimeUnixNano: nanos(Date.now()),
      attributes: toAttributes(attributes),
      status,
    });
  }
}

const tracers = new WeakMap<object, Tracer>();

/** The tracer attached to an instrumented env, if any. */
export function tracerFor(env: object): Tracer | undefined {
  return tracers.get(env);
}

/** fetch() that records a CLIENT span when `env` is instrumented, and is plain fetch otherwise. */
export function tracedFetch(env: object): typeof fetch {
  const tracer = tracers.get(env);
  if (tracer === undefined) return (input, init) => fetch(input, init);
  return (input, init) => {
    const url = new URL(
      typeof input === "string"
        ? input
        : input instanceof URL
          ? input.href
          : (input as Request).url,
    );
    const method = (
      init?.method ?? (input instanceof Request ? input.method : "GET")
    ).toUpperCase();
    return tracer.client(
      method,
      {
        "http.request.method": method,
        "server.address": url.hostname,
        "server.port": url.port === "" ? (url.protocol === "https:" ? 443 : 80) : Number(url.port),
        "url.scheme": url.protocol.replace(":", ""),
        "peer.service": url.hostname,
      },
      () => fetch(input, init),
    );
  };
}

function sqlVerb(sql: string): string {
  const verb = /^\s*([A-Za-z]+)/.exec(sql)?.[1]?.toUpperCase();
  return verb ?? "QUERY";
}

/**
 * Wraps a D1 binding so each statement is a CLIENT span. `peer.service` is
 * "cloudflare-d1" (the node name Tempo already draws) and `db.name` is the
 * database, so the service graph keeps its edge.
 */
export function instrumentD1(db: D1Database, databaseName: string, tracer: Tracer): D1Database {
  const spanned = <T>(sql: string, operation: string, work: () => Promise<T>): Promise<T> =>
    tracer.client(
      `${sqlVerb(sql)} ${databaseName}`,
      {
        "peer.service": "cloudflare-d1",
        "db.system": "cloudflare-d1",
        "db.name": databaseName,
        "db.operation.name": operation,
      },
      work,
    );

  const wrapStatement = (statement: D1PreparedStatement, sql: string): D1PreparedStatement =>
    new Proxy(statement, {
      get(target, property) {
        if (property === "bind") {
          return (...values: unknown[]) => wrapStatement(target.bind(...values), sql);
        }
        if (
          property === "first" ||
          property === "all" ||
          property === "run" ||
          property === "raw"
        ) {
          return (...args: unknown[]) =>
            spanned(sql, String(property), async () =>
              Reflect.apply(Reflect.get(target, property, target), target, args),
            );
        }
        const value = Reflect.get(target, property, target);
        return typeof value === "function" ? value.bind(target) : value;
      },
    });

  return new Proxy(db, {
    get(target, property) {
      if (property === "prepare") {
        return (sql: string) => wrapStatement(target.prepare(sql), sql);
      }
      if (property === "batch") {
        return (statements: D1PreparedStatement[]) =>
          spanned("BATCH", "batch", () => target.batch(statements));
      }
      const value = Reflect.get(target, property, target);
      return typeof value === "function" ? value.bind(target) : value;
    },
  });
}

/** Wraps one method of a binding so each call is a CLIENT span with a fixed peer name. */
export function instrumentMethod<B extends object>(
  binding: B,
  method: keyof B & string,
  peer: string,
  tracer: Tracer,
): B {
  return new Proxy(binding, {
    get(target, property) {
      const value = Reflect.get(target, property, target);
      if (property !== method || typeof value !== "function") {
        return typeof value === "function" ? value.bind(target) : value;
      }
      return (...args: unknown[]) =>
        tracer.client(
          `${peer} ${method}`,
          { "peer.service": peer, "rpc.system": "cloudflare-binding", "rpc.method": method },
          async () => value.apply(target, args),
        );
    },
  });
}

function resourceAttributes(env: TelemetryEnv): Attribute[] {
  return toAttributes({
    "service.name": SERVICE_NAME,
    "service.namespace": SERVICE_NAMESPACE,
    "deployment.environment.name": normaliseEnvironment(env.DEPLOYMENT_ENVIRONMENT),
    "cloud.provider": "cloudflare",
    "cloud.platform": "cloudflare_workers",
    "telemetry.sdk.name": "in-code-otlp",
    "telemetry.sdk.language": "webjs",
  });
}

function buildPayload(env: TelemetryEnv, tracer: Tracer): string {
  return JSON.stringify({
    resourceSpans: [
      {
        resource: { attributes: resourceAttributes(env) },
        scopeSpans: [
          {
            scope: { name: `${SERVICE_NAME}.in-code-otlp`, version: "1.0.0" },
            spans: tracer.spans,
          },
        ],
      },
    ],
  });
}

async function exportSpans(env: TelemetryEnv, tracer: Tracer): Promise<void> {
  try {
    const endpoint = env.OTLP_EXPORT_ENDPOINT?.trim();
    const store = env.OTLP_EXPORT_AUTHORIZATION_STORE;
    if (!endpoint || store === undefined) return;
    const base = new URL(endpoint);
    if (base.protocol !== "https:") return;
    if (!base.pathname.endsWith("/")) base.pathname += "/";
    const authorization = (await store.get())?.trim();
    if (!authorization) return;
    await fetch(new URL("v1/traces", base).toString(), {
      method: "POST",
      headers: { authorization, "content-type": "application/json" },
      body: buildPayload(env, tracer),
    });
  } catch {
    // Optional telemetry: an outage or a missing secret is never a request error,
    // and logging here would feed the logs export.
  }
}

/**
 * Runs one inbound request as a SERVER span. `instrument` receives the request
 * tracer and returns the env to hand to the handler, with D1 and other bindings
 * wrapped. The export is queued on `ctx.waitUntil`.
 */
export async function observeRequest<E extends TelemetryEnv>(
  request: Request,
  env: E,
  ctx: { waitUntil(promise: Promise<unknown>): void } | undefined,
  instrument: (env: E, tracer: Tracer) => E,
  handle: (env: E) => Promise<Response>,
): Promise<Response> {
  const tracer = new Tracer();
  const tracedEnv = instrument(env, tracer);
  tracers.set(tracedEnv, tracer);
  const url = new URL(request.url);
  const start = Date.now();
  const attributes: AttributeInput = {
    "http.request.method": request.method,
    "url.path": url.pathname,
    "url.scheme": url.protocol.replace(":", ""),
    "server.address": url.hostname,
  };
  let status: SpanRecord["status"] = { code: 1 };
  try {
    const response = await handle(tracedEnv);
    attributes["http.response.status_code"] = response.status;
    if (response.status >= 500) status = { code: 2 };
    return response;
  } catch (error) {
    status = { code: 2, message: error instanceof Error ? error.name : "error" };
    throw error;
  } finally {
    tracer.record(
      tracer.rootSpanId,
      `${request.method} ${url.pathname}`,
      2,
      start,
      attributes,
      status,
    );
    ctx?.waitUntil(exportSpans(env, tracer));
  }
}

/** Same for non-HTTP triggers (cron): an INTERNAL-ish SERVER span named for the trigger. */
export async function observeJob<E extends TelemetryEnv>(
  name: string,
  env: E,
  ctx: { waitUntil(promise: Promise<unknown>): void } | undefined,
  instrument: (env: E, tracer: Tracer) => E,
  handle: (env: E) => Promise<void>,
): Promise<void> {
  const tracer = new Tracer();
  const tracedEnv = instrument(env, tracer);
  tracers.set(tracedEnv, tracer);
  const start = Date.now();
  let status: SpanRecord["status"] = { code: 1 };
  try {
    await handle(tracedEnv);
  } catch (error) {
    status = { code: 2, message: error instanceof Error ? error.name : "error" };
    throw error;
  } finally {
    tracer.record(tracer.rootSpanId, name, 2, start, { "faas.trigger": "timer" }, status);
    ctx?.waitUntil(exportSpans(env, tracer));
  }
}
