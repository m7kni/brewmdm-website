import { env as bindings } from "cloudflare:workers";
import { afterEach, describe, expect, it, vi } from "vitest";

import worker from "../worker/index";
import { normaliseEnvironment } from "../worker/telemetry";

const TRACES_URL = "https://otlp-gateway-prod-gb-south-1.grafana.net/otlp/v1/traces";
const AUTHORIZATION = "Basic dGVzdDp0ZXN0";

interface OtlpAttribute {
  key: string;
  value: { stringValue?: string; intValue?: string };
}
interface OtlpPayload {
  resourceSpans: {
    resource: { attributes: OtlpAttribute[] };
    scopeSpans: {
      spans: { name: string; kind: number; attributes: OtlpAttribute[] }[];
    }[];
  }[];
}

const pending: Promise<unknown>[] = [];
const ctx = {
  waitUntil: (p: Promise<unknown>) => void pending.push(p),
} as unknown as ExecutionContext;

afterEach(() => {
  vi.restoreAllMocks();
  pending.length = 0;
});

function attr(list: OtlpAttribute[], key: string): string | undefined {
  const found = list.find((a) => a.key === key)?.value;
  return found?.stringValue ?? found?.intValue;
}

/** Fake fetch at the process edge: records the OTLP export, answers everything else. */
function captureExport() {
  const exported: { url: string; authorization: string | null; payload: OtlpPayload }[] = [];
  vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
    const url =
      typeof input === "string" ? input : input instanceof Request ? input.url : String(input);
    if (url === TRACES_URL) {
      const headers = new Headers(init?.headers);
      exported.push({
        url,
        authorization: headers.get("authorization"),
        payload: JSON.parse(String(init?.body)) as OtlpPayload,
      });
      return new Response("{}");
    }
    return Response.json({ success: true });
  });
  return exported;
}

function telemetryEnv(deployment: string | undefined): Env {
  return {
    ...bindings,
    TURNSTILE_SECRET_KEY: "secret",
    EMAIL: { async send() {} },
    SIGNUP_RATE_LIMITER: undefined,
    OTLP_EXPORT_ENDPOINT: "https://otlp-gateway-prod-gb-south-1.grafana.net/otlp",
    OTLP_EXPORT_AUTHORIZATION_STORE: { get: async () => AUTHORIZATION },
    ...(deployment === undefined ? {} : { DEPLOYMENT_ENVIRONMENT: deployment }),
  } as unknown as Env;
}

describe("in-code OTLP trace export", () => {
  it.each([
    ["production", "production"],
    [undefined, "production"],
    ["stage", "test"],
    ["test", "test"],
  ])("brewmdm-website with %s deploys as environment %s", async (deployment, expected) => {
    const exported = captureExport();
    const response = await worker.fetch(
      new Request("https://brewmdm.app/confirm"),
      telemetryEnv(deployment),
      ctx,
    );
    expect(response.status).toBe(303);
    await Promise.all(pending);

    expect(exported).toHaveLength(1);
    const [only] = exported;
    expect(only?.authorization).toBe(AUTHORIZATION);
    const resource = only?.payload.resourceSpans[0]?.resource.attributes ?? [];
    expect(attr(resource, "deployment.environment.name")).toBe(expected);
    expect(attr(resource, "service.name")).toBe("brewmdm-website");
    expect(attr(resource, "service.namespace")).toBe("brewmdm");
    expect(resource.some((a) => a.key === "deployment.environment")).toBe(false);
  });

  it("emits a SERVER span for the request and CLIENT spans with peers for D1 and fetch", async () => {
    const exported = captureExport();
    await worker.fetch(
      new Request("https://brewmdm.app/api/subscribe", {
        method: "POST",
        body: JSON.stringify({ email: "rob@example.com", turnstileToken: "t" }),
        headers: { "Content-Type": "application/json", Origin: "https://brewmdm.app" },
      }),
      telemetryEnv("production"),
      ctx,
    );
    await Promise.all(pending);

    const spans = exported[0]?.payload.resourceSpans[0]?.scopeSpans[0]?.spans ?? [];
    const server = spans.filter((s) => s.kind === 2);
    expect(server).toHaveLength(1);
    expect(attr(server[0]?.attributes ?? [], "http.response.status_code")).toBe("200");
    const peers = spans.filter((s) => s.kind === 3).map((s) => attr(s.attributes, "peer.service"));
    expect(peers).toContain("cloudflare-d1");
    expect(peers).toContain("challenges.cloudflare.com");
    expect(peers).toContain("cloudflare-email");
    const d1 = spans.find((s) => attr(s.attributes, "db.system") === "cloudflare-d1");
    expect(attr(d1?.attributes ?? [], "db.name")).toBe("brewmdm-website-subscribers");
  });

  it("exports nothing, and still serves, when no endpoint is configured", async () => {
    const exported = captureExport();
    const env = {
      ...telemetryEnv("production"),
      OTLP_EXPORT_ENDPOINT: undefined,
    } as unknown as Env;
    const response = await worker.fetch(new Request("https://brewmdm.app/confirm"), env, ctx);
    await Promise.all(pending);
    expect(response.status).toBe(303);
    expect(exported).toHaveLength(0);
  });

  it("maps anything that is not production to test", () => {
    expect(normaliseEnvironment("staging")).toBe("test");
    expect(normaliseEnvironment("Production")).toBe("production");
  });
});
