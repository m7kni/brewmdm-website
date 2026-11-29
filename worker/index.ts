/**
 * BrewMDM website Worker.
 *
 * Serves the built Zensical site from the assets binding and owns three
 * endpoints behind it: signup, confirm, unsubscribe. Double opt-in throughout —
 * an address is on the list only once someone has opened a link sent to it.
 *
 * Site requests are handled by ./site, which content-negotiates the pages that
 * have a Markdown twin and turns an asset miss into a 404 an agent can recover
 * from. `assets.run_worker_first` in wrangler.toml is what routes them here;
 * without it the assets binding would answer first and neither would happen.
 */

import { sendConfirmationEmail } from "./email";
import { handleSite } from "./site";
import {
  CONFIRMATION_TTL_MS,
  clearConfirmationSent,
  confirm,
  deleteExpired,
  findByConfirmationToken,
  findByEmail,
  findByUnsubscribeToken,
  isWithinResendCooldown,
  unsubscribe,
  upsertPending,
} from "./subscribers";
import { emailLogRef, generateToken, hashToken, isPlausibleEmail, normaliseEmail } from "./tokens";
import {
  instrumentD1,
  instrumentMethod,
  observeJob,
  observeRequest,
  type Tracer,
  tracedFetch,
} from "./telemetry";
import { verifyTurnstile } from "./turnstile";

/** Every public response the signup endpoint can give. */
const MESSAGES = {
  /**
   * Deliberately identical for a brand-new address, one already pending, one
   * already confirmed, and one that unsubscribed. The endpoint is unauthenticated,
   * so any wording that varied by outcome would turn it into an oracle for
   * checking whether a given person is on the list.
   */
  accepted: "Check your inbox and confirm your address.",
  invalidEmail: "That does not look like an email address.",
  challengeFailed: "That check did not pass. Reload the page and try again.",
  rateLimited: "Too many attempts. Wait a minute and try again.",
  sendFailed: "We could not send the confirmation email. Try again shortly.",
  badRequest: "Malformed request.",
} as const;

const MAX_BODY_BYTES = 4096;

const app = {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);

    switch (url.pathname) {
      case "/api/subscribe":
        return request.method === "POST" ? handleSubscribe(request, env) : methodNotAllowed("POST");
      case "/confirm":
        return request.method === "GET" ? handleConfirm(request, env) : methodNotAllowed("GET");
      case "/unsubscribe":
        return handleUnsubscribe(request, env);
      default:
        // Everything else is the built site. It goes through handleSite rather
        // than straight to the assets binding so the content pages can be
        // negotiated and a miss can answer with somewhere to go next.
        return handleSite(request, env);
    }
  },

  /** Daily purge of expired unconfirmed signups; the count is logged, never an address. */
  async scheduled(controller: ScheduledController, env: Env): Promise<void> {
    const deleted = await deleteExpired(env.DB, new Date(controller.scheduledTime));
    console.log(`expired signups purged: ${deleted}`);
  },
};

/**
 * Wraps the bindings that leave the Worker so each call is a CLIENT span.
 * `peer.service` names keep the Tempo service graph's existing nodes.
 */
function instrumentEnv(env: Env, tracer: Tracer): Env {
  return {
    ...env,
    DB: instrumentD1(env.DB, "brewmdm-website-subscribers", tracer),
    ...(env.EMAIL
      ? { EMAIL: instrumentMethod(env.EMAIL, "send", "cloudflare-email", tracer) }
      : {}),
    ASSETS: instrumentMethod(env.ASSETS, "fetch", "cloudflare-assets", tracer),
  };
}

// Traces are exported in code (see ./telemetry) so the resource carries
// deployment.environment.name; ctx is optional because the unit tests call
// the handlers directly without one.
export default {
  fetch(request: Request, env: Env, ctx?: ExecutionContext): Promise<Response> {
    return observeRequest(request, env, ctx, instrumentEnv, (traced) => app.fetch(request, traced));
  },
  scheduled(controller: ScheduledController, env: Env, ctx?: ExecutionContext): Promise<void> {
    return observeJob("scheduled purge", env, ctx, instrumentEnv, (traced) =>
      app.scheduled(controller, traced),
    );
  },
} satisfies ExportedHandler<Env>;

/* ── signup ─────────────────────────────────────────────────────────────── */

async function handleSubscribe(request: Request, env: Env): Promise<Response> {
  if (!isAllowedOrigin(request, env)) return json(403, { ok: false, message: MESSAGES.badRequest });

  const submission = await readSubmission(request);
  if (!submission) return json(400, { ok: false, message: MESSAGES.badRequest });

  const email = normaliseEmail(submission.email);
  if (!isPlausibleEmail(email)) return json(400, { ok: false, message: MESSAGES.invalidEmail });

  const clientIp = request.headers.get("CF-Connecting-IP");

  // Per-IP first, so a flood costs one binding call rather than a siteverify
  // round trip and a D1 read each.
  if (!(await withinRateLimit(env, clientIp))) {
    return json(429, { ok: false, message: MESSAGES.rateLimited });
  }

  const challenge = await verifyTurnstile(
    submission.turnstileToken,
    env.TURNSTILE_SECRET_KEY,
    clientIp,
    tracedFetch(env),
  );
  if (!challenge.ok) {
    console.warn(`turnstile rejected signup: ${challenge.errorCodes.join(",") || "unknown"}`);
    return json(403, { ok: false, message: MESSAGES.challengeFailed });
  }

  const now = new Date();
  const logRef = await emailLogRef(email);
  const existing = await findByEmail(env.DB, email);

  // A confirmed address is already where it needs to be, and re-sending would
  // be an unrequested email to someone who did not ask for one.
  if (existing?.status === "confirmed") {
    console.log(`signup ignored, already confirmed: ${logRef}`);
    return json(200, { ok: true, message: MESSAGES.accepted });
  }

  // Pending and recently emailed: say the same thing, send nothing. This is the
  // per-address half of the anti-mailbomb story.
  if (existing?.status === "pending" && isWithinResendCooldown(existing, now)) {
    console.log(`signup throttled, confirmation already sent: ${logRef}`);
    return json(200, { ok: true, message: MESSAGES.accepted });
  }

  const confirmationToken = generateToken();
  // Both tokens are minted fresh. Only the hash of the previous unsubscribe
  // token was kept, so there is no way to put the old one back in an email —
  // which means an unsubscribe link from a superseded confirmation email stops
  // working. That only affects addresses still pending, since a confirmed one
  // returns above without ever reaching here.
  const unsubscribeToken = generateToken();

  const confirmationTokenHash = await hashToken(confirmationToken);
  await upsertPending(env.DB, {
    email,
    confirmationTokenHash,
    unsubscribeTokenHash: await hashToken(unsubscribeToken),
    source: "landing-page",
    consentVersion: env.CONSENT_VERSION,
    now,
  });

  const origin = linkOrigin(request, env);

  try {
    await sendConfirmationEmail(env, {
      to: email,
      confirmUrl: linkTo(origin, "/confirm", confirmationToken),
      unsubscribeUrl: linkTo(origin, "/unsubscribe", unsubscribeToken),
      // Same instant the row was written from, so the expiry the email states
      // is the one the database will actually enforce.
      expiresAt: new Date(now.getTime() + CONFIRMATION_TTL_MS),
      now,
    });
  } catch (error) {
    // The row stays pending with a live token, but nothing was sent, so the
    // resend cooldown is released and an immediate retry sends again.
    console.error(`confirmation send failed for ${logRef}: ${errorCode(error)}`);
    await clearConfirmationSent(env.DB, email, confirmationTokenHash);
    return json(502, { ok: false, message: MESSAGES.sendFailed });
  }

  console.log(`confirmation sent: ${logRef}`);
  return json(200, { ok: true, message: MESSAGES.accepted });
}

interface Submission {
  email: string;
  turnstileToken: string;
}

/** Accepts JSON from the page's fetch, or a form post if scripting is off. */
async function readSubmission(request: Request): Promise<Submission | null> {
  if (isOversized(request)) return null;
  const contentType = request.headers.get("Content-Type") ?? "";

  if (contentType.includes("application/json")) {
    let parsed: unknown;
    try {
      parsed = await request.json();
    } catch {
      return null;
    }
    if (typeof parsed !== "object" || parsed === null || Array.isArray(parsed)) return null;
    const { email, turnstileToken } = parsed as Record<string, unknown>;
    if (typeof email !== "string") return null;
    return { email, turnstileToken: typeof turnstileToken === "string" ? turnstileToken : "" };
  }

  if (contentType.includes("application/x-www-form-urlencoded")) {
    const form = await request.formData();
    const email = form.get("email");
    if (typeof email !== "string") return null;
    const token = form.get("cf-turnstile-response");
    return { email, turnstileToken: typeof token === "string" ? token : "" };
  }

  return null;
}

/**
 * Bodies here are two short fields. Checked from the header rather than by
 * reading, so an oversized request is refused without being buffered first.
 */
function isOversized(request: Request): boolean {
  const declared = Number(request.headers.get("Content-Length"));
  return Number.isFinite(declared) && declared > MAX_BODY_BYTES;
}

/* ── confirm ────────────────────────────────────────────────────────────── */

async function handleConfirm(request: Request, env: Env): Promise<Response> {
  const token = new URL(request.url).searchParams.get("token");
  if (!token) return redirect(request, env, "/confirm-failed/");

  const tokenHash = await hashToken(token);

  // Read before the update purely so the log can say which case this was; the
  // update itself is what decides, and it is atomic.
  const subscriber = await findByConfirmationToken(env.DB, tokenHash);
  const confirmed = await confirm(env.DB, tokenHash, new Date());

  if (!confirmed) {
    console.warn(
      `confirmation rejected: ${subscriber ? "expired token" : "unknown or spent token"}`,
    );
    return redirect(request, env, "/confirm-failed/");
  }

  const logRef = subscriber ? await emailLogRef(subscriber.email) : "unknown";
  console.log(`subscriber confirmed: ${logRef}`);
  return redirect(request, env, "/confirmed/");
}

/* ── unsubscribe ────────────────────────────────────────────────────────── */

async function handleUnsubscribe(request: Request, env: Env): Promise<Response> {
  const url = new URL(request.url);

  // GET only ever shows the page. Mail clients and security scanners prefetch
  // links, and an unsubscribe that acted on GET would drop people off the list
  // without them ever clicking.
  if (request.method === "GET") {
    return env.ASSETS.fetch(new Request(new URL("/unsubscribe/", url), request));
  }

  if (request.method !== "POST") return methodNotAllowed("GET, POST");

  const token = url.searchParams.get("token") ?? (await readUnsubscribeTokenFromBody(request));
  const wantsHtml = (request.headers.get("Accept") ?? "").includes("text/html");

  if (!token) {
    return wantsHtml
      ? redirect(request, env, "/unsubscribe-failed/")
      : new Response("Missing token", { status: 400 });
  }

  const tokenHash = await hashToken(token);
  const subscriber = await findByUnsubscribeToken(env.DB, tokenHash);
  const removed = await unsubscribe(env.DB, tokenHash, new Date());

  if (!removed) {
    console.warn("unsubscribe rejected: unknown token");
    return wantsHtml
      ? redirect(request, env, "/unsubscribe-failed/")
      : new Response("Unknown token", { status: 400 });
  }

  const logRef = subscriber ? await emailLogRef(subscriber.email) : "unknown";
  console.log(`subscriber unsubscribed: ${logRef}`);

  // RFC 8058 one-click posts come from the mail provider, not a browser, and
  // want a plain 200 rather than somewhere to navigate to.
  return wantsHtml
    ? redirect(request, env, "/unsubscribed/")
    : new Response("Unsubscribed", { status: 200 });
}

async function readUnsubscribeTokenFromBody(request: Request): Promise<string | null> {
  const contentType = request.headers.get("Content-Type") ?? "";
  if (!contentType.includes("application/x-www-form-urlencoded")) return null;
  if (isOversized(request)) return null;

  const token = (await request.formData()).get("token");
  return typeof token === "string" ? token : null;
}

/* ── shared ─────────────────────────────────────────────────────────────── */

/**
 * The rate-limit binding is absent under `vitest-pool-workers`, and an absent
 * limiter must not mean an absent limit in production — so this is optional
 * here and asserted present by the deployed configuration.
 */
async function withinRateLimit(env: Env, clientIp: string | null): Promise<boolean> {
  if (!env.SIGNUP_RATE_LIMITER) return true;
  const { success } = await env.SIGNUP_RATE_LIMITER.limit({ key: clientIp ?? "unknown" });
  return success;
}

/**
 * Hosts, not full origins, deliberately.
 *
 * The scheme would carry no security weight — both domains are HTTPS-only, so
 * an `http://` origin never reaches a browser here — and matching on it breaks
 * `wrangler dev`, which rewrites the Origin header to `http://<custom domain>`
 * before the Worker sees it. Matching origins made the form 403 against the
 * local dev server while working in production, which is the worst way round.
 */
function isAllowedHost(env: Env, host: string): boolean {
  return env.ALLOWED_HOSTS.split(",")
    .map((value) => value.trim())
    .includes(host);
}

function isAllowedOrigin(request: Request, env: Env): boolean {
  const origin = request.headers.get("Origin");
  // Non-browser clients omit Origin entirely. Turnstile, not this check, is
  // what stands between those and the send path.
  if (!origin) return true;
  try {
    return isAllowedHost(env, new URL(origin).host);
  } catch {
    return false;
  }
}

/**
 * Which host the links in the email, and the redirects, should point at.
 *
 * In production this is always SITE_ORIGIN: brewmdm.app is the only host that
 * reaches this Worker, because the other domains 301 at the edge. The
 * request's own origin still wins when its host is recognised, which is what
 * keeps the links in a locally captured email pointing at the dev server.
 * Anything unrecognised falls back to SITE_ORIGIN rather than reflecting an
 * attacker-chosen Host into an email we send.
 */
function linkOrigin(request: Request, env: Env): string {
  const url = new URL(request.url);
  return isAllowedHost(env, url.host) ? url.origin : env.SITE_ORIGIN;
}

function linkTo(origin: string, path: string, token: string): string {
  const url = new URL(path, origin);
  url.searchParams.set("token", token);
  return url.toString();
}

function redirect(request: Request, env: Env, path: string): Response {
  return Response.redirect(new URL(path, linkOrigin(request, env)).toString(), 303);
}

function json(status: number, body: { ok: boolean; message: string }): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store" },
  });
}

function methodNotAllowed(allow: string): Response {
  return new Response("Method not allowed", { status: 405, headers: { Allow: allow } });
}

function errorCode(error: unknown): string {
  if (typeof error === "object" && error !== null && "code" in error) return String(error.code);
  return error instanceof Error ? error.name : "unknown";
}
