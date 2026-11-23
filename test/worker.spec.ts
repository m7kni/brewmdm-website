import { env as bindings } from "cloudflare:workers";
import { createScheduledController } from "cloudflare:test";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import worker from "../worker/index";
import type { Subscriber } from "../worker/subscribers";
import { hashToken } from "../worker/tokens";

const ORIGIN = "https://brewmdm.app";
const SITEVERIFY = "https://challenges.cloudflare.com/turnstile/v0/siteverify";

interface SentEmail {
  to: string;
  subject: string;
  text: string;
  html: string;
  headers?: Record<string, string>;
}

const sent: SentEmail[] = [];
let sendShouldFail = false;

function sentEmail(index: number): SentEmail {
  const email = sent[index];
  if (!email) throw new Error(`expected sent email at index ${index}`);
  return email;
}

/**
 * The real `send_email` and `ratelimit` bindings do not exist under the test
 * runner, so those two are supplied here. D1 is the genuine article — the SQL
 * is the part most likely to be wrong, so it is not stubbed.
 */
function testEnv(overrides: Partial<Env> = {}): Env {
  return {
    ...bindings,
    TURNSTILE_SECRET_KEY: "turnstile-test-secret",
    EMAIL: {
      async send(message: SentEmail) {
        if (sendShouldFail) {
          const error = new Error("delivery failed") as Error & { code: string };
          error.code = "E_DELIVERY_FAILED";
          throw error;
        }
        sent.push(message);
      },
    },
    SIGNUP_RATE_LIMITER: undefined,
    ...overrides,
  } as unknown as Env;
}

/** Turnstile is an outbound fetch, so the stub sits on the global. */
function stubTurnstile(success: boolean, errorCodes: string[] = []) {
  vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
    const url =
      typeof input === "string" ? input : input instanceof Request ? input.url : String(input);
    if (url.startsWith(SITEVERIFY)) {
      return Response.json({ success, "error-codes": errorCodes });
    }
    throw new Error(`unexpected outbound fetch: ${url}`);
  });
}

function signupRequest(email: string, init: RequestInit = {}): Request {
  // `headers` is merged and applied last on purpose: spreading `init` over a
  // headers key would replace the whole object, silently dropping Content-Type
  // and turning every override into a malformed-body test.
  return new Request(`${ORIGIN}/api/subscribe`, {
    method: "POST",
    body: JSON.stringify({ email, turnstileToken: "client-token" }),
    ...init,
    headers: { "Content-Type": "application/json", Origin: ORIGIN, ...(init.headers ?? {}) },
  });
}

async function signup(email: string, env: Env = testEnv()): Promise<Response> {
  return worker.fetch(signupRequest(email), env);
}

async function row(email: string): Promise<Subscriber | null> {
  return bindings.DB.prepare("SELECT * FROM subscribers WHERE email = ?")
    .bind(email)
    .first<Subscriber>();
}

/** Pulls the raw token back out of the link in the email we just "sent". */
function tokenFromEmail(email: SentEmail, path: "confirm" | "unsubscribe"): string {
  const match = email.text.match(new RegExp(`https://\\S*/${path}\\?token=([A-Za-z0-9_-]+)`));
  if (!match) throw new Error(`no ${path} link in email:\n${email.text}`);
  const token = match[1];
  if (!token) throw new Error(`no ${path} token in email:\n${email.text}`);
  return token;
}

beforeEach(() => {
  sent.length = 0;
  sendShouldFail = false;
  stubTurnstile(true);
});

afterEach(() => {
  vi.restoreAllMocks();
});

describe("signup", () => {
  it("refuses a JSON body that is not an object", async () => {
    for (const body of ["null", "[]", '"text"']) {
      const response = await worker.fetch(signupRequest("rob@example.com", { body }), testEnv());

      expect(response.status).toBe(400);
      await expect(response.json()).resolves.toMatchObject({ ok: false });
    }
    const count = await bindings.DB.prepare("SELECT COUNT(*) AS n FROM subscribers").first<{
      n: number;
    }>();
    expect(count?.n).toBe(0);
    expect(sent).toHaveLength(0);
  });

  it("stores a pending subscriber and sends exactly one confirmation email", async () => {
    const response = await signup("rob@example.com");

    expect(response.status).toBe(200);
    await expect(response.json()).resolves.toMatchObject({ ok: true });

    const subscriber = await row("rob@example.com");
    expect(subscriber?.status).toBe("pending");
    expect(subscriber?.confirmed_at).toBeNull();
    expect(subscriber?.consent_version).toBe(bindings.CONSENT_VERSION);
    expect(subscriber?.source).toBe("landing-page");

    expect(sent).toHaveLength(1);
    expect(sentEmail(0).to).toBe("rob@example.com");
    expect(sentEmail(0).headers?.["List-Unsubscribe-Post"]).toBe("List-Unsubscribe=One-Click");
  });

  it("renders the confirmation on the BrewMDM email shell", async () => {
    await signup("rob@example.com");
    const { html, text } = sentEmail(0);

    // The shell, ported from the design system's layout.gohtml. Each of these
    // is a rule that file states rather than an incidental detail.
    expect(html).toContain('width="600"'); // one 600px sheet
    expect(html).toContain("#00764d"); // Jade, the only interactive colour
    expect(html).toContain("prefers-color-scheme:dark"); // class-hook dark mode
    expect(html).toContain("mso-line-height-rule:exactly");
    expect(html).not.toMatch(/<img|<script|fonts\.googleapis/); // no images, JS or web fonts

    // Every email carries a safety note saying what has *not* happened, and
    // both parts state the expiry the database will actually enforce.
    // Whitespace-normalised: the text part hard-wraps mid-sentence, so a raw
    // substring match would depend on where the line happens to break.
    for (const body of [html, text]) {
      const flat = body.replace(/\s+/g, " ");
      expect(flat).toContain("not on the list until the link");
      expect(flat).toContain("in 7 days");
    }

    // Deliberate departure from the shell's "no unsubscribe link" rule: this
    // is consent mail for a launch list, not control-plane transactional mail.
    expect(html).toContain("Unsubscribe");
    expect(html).not.toContain("cannot be unsubscribed from");
  });

  it("stores only the hash of the confirmation token, never the token itself", async () => {
    await signup("rob@example.com");

    const rawToken = tokenFromEmail(sentEmail(0), "confirm");
    const subscriber = await row("rob@example.com");

    expect(subscriber?.confirmation_token_hash).toBe(await hashToken(rawToken));
    expect(subscriber?.confirmation_token_hash).not.toBe(rawToken);
  });

  it("normalises case so one person cannot become two rows", async () => {
    await signup("Rob@Example.COM");

    expect(await row("rob@example.com")).not.toBeNull();
    expect(await row("Rob@Example.COM")).toBeNull();
  });

  it("rejects an address that is not plausibly an email, without sending", async () => {
    for (const bad of ["not-an-email", "no@tld", "two@@at.com", "sp ace@example.com", ""]) {
      const response = await signup(bad);
      expect(response.status, bad).toBe(400);
    }
    expect(sent).toHaveLength(0);
  });

  it("refuses a cross-site Origin", async () => {
    const response = await worker.fetch(
      signupRequest("rob@example.com", { headers: { Origin: "https://evil.example" } }),
      testEnv(),
    );

    expect(response.status).toBe(403);
    expect(sent).toHaveLength(0);
  });

  it("accepts a known host on a different scheme", async () => {
    // `wrangler dev` rewrites Origin to `http://<custom domain>`. Matching full
    // origins made the form 403 locally while passing in production.
    const response = await worker.fetch(
      signupRequest("rob@example.com", { headers: { Origin: "http://brewmdm.app" } }),
      testEnv(),
    );

    expect(response.status).toBe(200);
  });

  it("refuses an Origin that is not a URL at all", async () => {
    const response = await worker.fetch(
      signupRequest("rob@example.com", { headers: { Origin: "not-a-url" } }),
      testEnv(),
    );

    expect(response.status).toBe(403);
    expect(sent).toHaveLength(0);
  });

  it("only answers POST", async () => {
    const response = await worker.fetch(new Request(`${ORIGIN}/api/subscribe`), testEnv());
    expect(response.status).toBe(405);
  });
});

describe("link origin", () => {
  // brewmdm.app is the only production host, so the recognised-but-not-canonical
  // case is now the dev server. A link back to production in a locally captured
  // email is unfollowable, which is exactly what this stops.
  it("keeps a signup on the recognised host it arrived at", async () => {
    const request = new Request("http://localhost:8787/api/subscribe", {
      method: "POST",
      headers: { "Content-Type": "application/json", Origin: "http://localhost:8787" },
      body: JSON.stringify({ email: "rob@example.com", turnstileToken: "client-token" }),
    });

    await worker.fetch(request, testEnv());

    expect(sentEmail(0).text).toContain("http://localhost:8787/confirm?token=");
    expect(sentEmail(0).text).not.toContain("https://brewmdm.app/confirm");
  });

  it("falls back to SITE_ORIGIN rather than reflecting an unrecognised host", async () => {
    const request = new Request("https://spoofed.example/api/subscribe", {
      method: "POST",
      // No Origin header, so the origin check passes and only the Host is odd.
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: "rob@example.com", turnstileToken: "client-token" }),
    });

    await worker.fetch(request, testEnv());

    expect(sentEmail(0).text).toContain(`${bindings.SITE_ORIGIN}/confirm?token=`);
    expect(sentEmail(0).text).not.toContain("spoofed.example");
  });
});

describe("Turnstile", () => {
  it("refuses the signup and sends nothing when the challenge fails", async () => {
    stubTurnstile(false, ["invalid-input-response"]);

    const response = await signup("rob@example.com");

    expect(response.status).toBe(403);
    expect(sent).toHaveLength(0);
    expect(await row("rob@example.com")).toBeNull();
  });

  it("fails closed when siteverify itself is unreachable", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("network down"));

    const response = await signup("rob@example.com");

    expect(response.status).toBe(403);
    expect(sent).toHaveLength(0);
  });

  it("is refused when the client sends no token at all", async () => {
    const response = await worker.fetch(
      new Request(`${ORIGIN}/api/subscribe`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Origin: ORIGIN },
        body: JSON.stringify({ email: "rob@example.com" }),
      }),
      testEnv(),
    );

    expect(response.status).toBe(403);
    expect(sent).toHaveLength(0);
  });
});

describe("rate limiting", () => {
  it("refuses once the per-IP limiter says no, before reaching Turnstile", async () => {
    const env = testEnv({
      SIGNUP_RATE_LIMITER: { limit: async () => ({ success: false }) },
    } as unknown as Partial<Env>);

    const response = await worker.fetch(signupRequest("rob@example.com"), env);

    expect(response.status).toBe(429);
    expect(sent).toHaveLength(0);
    expect(await row("rob@example.com")).toBeNull();
  });
});

describe("duplicate signups", () => {
  it("does not re-send while a confirmation is still fresh", async () => {
    await signup("rob@example.com");
    const second = await signup("rob@example.com");

    expect(second.status).toBe(200);
    expect(sent).toHaveLength(1);
  });

  it("re-sends with a new token once the cooldown has passed, retiring the old link", async () => {
    await signup("rob@example.com");
    const firstToken = tokenFromEmail(sentEmail(0), "confirm");

    await bindings.DB.prepare("UPDATE subscribers SET confirmation_sent_at = ? WHERE email = ?")
      .bind(new Date(Date.now() - 60 * 60 * 1000).toISOString(), "rob@example.com")
      .run();

    await signup("rob@example.com");
    expect(sent).toHaveLength(2);

    const secondToken = tokenFromEmail(sentEmail(1), "confirm");
    expect(secondToken).not.toBe(firstToken);

    // The superseded link must not still work.
    expect((await confirmWith(firstToken)).headers.get("Location")).toContain("/confirm-failed/");
    expect((await confirmWith(secondToken)).headers.get("Location")).toContain("/confirmed/");
  });

  it("sends nothing to an address that is already confirmed, and still says the same thing", async () => {
    await signup("rob@example.com");
    await confirmWith(tokenFromEmail(sentEmail(0), "confirm"));

    const response = await signup("rob@example.com");
    const body = (await response.json()) as { ok: boolean; message: string };

    expect(response.status).toBe(200);
    expect(sent).toHaveLength(1);
    expect((await row("rob@example.com"))?.status).toBe("confirmed");

    // Same status and same wording as a brand-new address, so the endpoint
    // cannot be used to test whether someone is on the list.
    const fresh = await signup("someone-else@example.com");
    expect(body).toEqual(await fresh.json());
  });

  it("requires a fresh confirmation before an unsubscribed address comes back", async () => {
    await signup("rob@example.com");
    await confirmWith(tokenFromEmail(sentEmail(0), "confirm"));
    await unsubscribeWith(tokenFromEmail(sentEmail(0), "unsubscribe"));
    expect((await row("rob@example.com"))?.status).toBe("unsubscribed");

    await signup("rob@example.com");

    expect(sent).toHaveLength(2);
    expect((await row("rob@example.com"))?.status).toBe("pending");

    await confirmWith(tokenFromEmail(sentEmail(1), "confirm"));
    const resubscribed = await row("rob@example.com");
    expect(resubscribed?.status).toBe("confirmed");
    expect(resubscribed?.unsubscribed_at).toBeNull();
  });
});

describe("suppression record", () => {
  async function unsubscribedAddress(): Promise<void> {
    await signup("rob@example.com");
    await confirmWith(tokenFromEmail(sentEmail(0), "confirm"));
    await unsubscribeWith(tokenFromEmail(sentEmail(0), "unsubscribe"));
  }

  async function runScheduled(): Promise<void> {
    await worker.scheduled?.(createScheduledController({ scheduledTime: Date.now() }), testEnv());
  }

  it("is not confirmed again by an unconfirmed re-signup, and keeps when it unsubscribed", async () => {
    await unsubscribedAddress();
    const unsubscribedAt = (await row("rob@example.com"))?.unsubscribed_at;

    await signup("rob@example.com");

    const rearmed = await row("rob@example.com");
    expect(rearmed?.status).toBe("pending");
    expect(rearmed?.unsubscribed_at).toBe(unsubscribedAt);
  });

  it("falls back to the bare suppression record when the fresh confirmation expires unused", async () => {
    await unsubscribedAddress();
    const unsubscribedAt = (await row("rob@example.com"))?.unsubscribed_at;
    await signup("rob@example.com");
    await bindings.DB.prepare("UPDATE subscribers SET confirmation_expires_at = ? WHERE email = ?")
      .bind(new Date(Date.now() - 1000).toISOString(), "rob@example.com")
      .run();

    await runScheduled();

    expect(await row("rob@example.com")).toEqual({
      email: "rob@example.com",
      status: "unsubscribed",
      unsubscribed_at: unsubscribedAt,
      created_at: null,
      confirmed_at: null,
      confirmation_token_hash: null,
      confirmation_sent_at: null,
      confirmation_expires_at: null,
      unsubscribe_token_hash: null,
      source: null,
      consent_version: null,
    });
  });
});

describe("confirmation", () => {
  it("confirms once and records when", async () => {
    await signup("rob@example.com");
    const response = await confirmWith(tokenFromEmail(sentEmail(0), "confirm"));

    expect(response.status).toBe(303);
    expect(response.headers.get("Location")).toContain("/confirmed/");

    const subscriber = await row("rob@example.com");
    expect(subscriber?.status).toBe("confirmed");
    expect(subscriber?.confirmed_at).not.toBeNull();
    // Burned, so the link cannot be replayed.
    expect(subscriber?.confirmation_token_hash).toBeNull();
  });

  it("refuses a reused token", async () => {
    await signup("rob@example.com");
    const token = tokenFromEmail(sentEmail(0), "confirm");

    await confirmWith(token);
    const replay = await confirmWith(token);

    expect(replay.headers.get("Location")).toContain("/confirm-failed/");
  });

  it("refuses an unknown token and a missing one", async () => {
    expect((await confirmWith("not-a-real-token")).headers.get("Location")).toContain(
      "/confirm-failed/",
    );
    const noToken = await worker.fetch(new Request(`${ORIGIN}/confirm`), testEnv());
    expect(noToken.headers.get("Location")).toContain("/confirm-failed/");
  });

  it("refuses an expired token and leaves the subscriber pending", async () => {
    await signup("rob@example.com");
    const token = tokenFromEmail(sentEmail(0), "confirm");

    await bindings.DB.prepare("UPDATE subscribers SET confirmation_expires_at = ? WHERE email = ?")
      .bind(new Date(Date.now() - 1000).toISOString(), "rob@example.com")
      .run();

    const response = await confirmWith(token);

    expect(response.headers.get("Location")).toContain("/confirm-failed/");
    expect((await row("rob@example.com"))?.status).toBe("pending");
  });
});

describe("unsubscribe", () => {
  it("does not act on GET, because mail clients prefetch links", async () => {
    await signup("rob@example.com");
    const token = tokenFromEmail(sentEmail(0), "unsubscribe");

    const response = await worker.fetch(
      new Request(`${ORIGIN}/unsubscribe?token=${token}`),
      testEnv({
        ASSETS: { fetch: async () => new Response("the unsubscribe page") },
      } as unknown as Partial<Env>),
    );

    expect(await response.text()).toBe("the unsubscribe page");
    expect((await row("rob@example.com"))?.status).toBe("pending");
  });

  it("unsubscribes on a one-click POST from a mail provider", async () => {
    await signup("rob@example.com");
    const response = await unsubscribeWith(tokenFromEmail(sentEmail(0), "unsubscribe"));

    expect(response.status).toBe(200);

    const subscriber = await row("rob@example.com");
    expect(subscriber?.status).toBe("unsubscribed");
    expect(subscriber?.unsubscribed_at).not.toBeNull();
    // A pending confirmation must not survive an unsubscribe.
    expect(subscriber?.confirmation_token_hash).toBeNull();
  });

  it("redirects a browser form post to the confirmation page", async () => {
    await signup("rob@example.com");
    const token = tokenFromEmail(sentEmail(0), "unsubscribe");

    const response = await worker.fetch(
      new Request(`${ORIGIN}/unsubscribe`, {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded", Accept: "text/html" },
        body: new URLSearchParams({ token }).toString(),
      }),
      testEnv(),
    );

    expect(response.status).toBe(303);
    expect(response.headers.get("Location")).toContain("/unsubscribed/");
  });

  it("keeps only the address and when it unsubscribed", async () => {
    await signup("rob@example.com");
    await confirmWith(tokenFromEmail(sentEmail(0), "confirm"));

    await unsubscribeWith(tokenFromEmail(sentEmail(0), "unsubscribe"));

    const subscriber = await row("rob@example.com");
    expect(subscriber).toEqual({
      email: "rob@example.com",
      status: "unsubscribed",
      unsubscribed_at: expect.any(String),
      created_at: null,
      confirmed_at: null,
      confirmation_token_hash: null,
      confirmation_sent_at: null,
      confirmation_expires_at: null,
      unsubscribe_token_hash: null,
      source: null,
      consent_version: null,
    });
  });

  it("answers a retry of a used token with 400, because the token is gone with the rest", async () => {
    await signup("rob@example.com");
    const token = tokenFromEmail(sentEmail(0), "unsubscribe");

    expect((await unsubscribeWith(token)).status).toBe(200);
    expect((await unsubscribeWith(token)).status).toBe(400);
    expect((await row("rob@example.com"))?.status).toBe("unsubscribed");
  });

  it("refuses an unknown token", async () => {
    expect((await unsubscribeWith("not-a-real-token")).status).toBe(400);
  });
});

describe("expired signup purge", () => {
  async function runScheduled(): Promise<void> {
    const controller = createScheduledController({ scheduledTime: Date.now(), cron: "17 3 * * *" });
    await worker.scheduled?.(controller, testEnv());
  }

  async function expireConfirmation(email: string): Promise<void> {
    await bindings.DB.prepare("UPDATE subscribers SET confirmation_expires_at = ? WHERE email = ?")
      .bind(new Date(Date.now() - 1000).toISOString(), email)
      .run();
  }

  it("deletes a pending row whose confirmation has expired", async () => {
    await signup("stale@example.com");
    await expireConfirmation("stale@example.com");

    await runScheduled();

    expect(await row("stale@example.com")).toBeNull();
  });

  it("keeps a pending row that has not expired", async () => {
    await signup("fresh@example.com");

    await runScheduled();

    expect((await row("fresh@example.com"))?.status).toBe("pending");
  });

  it("keeps confirmed and unsubscribed rows", async () => {
    await signup("in@example.com");
    await confirmWith(tokenFromEmail(sentEmail(0), "confirm"));
    await signup("out@example.com");
    await confirmWith(tokenFromEmail(sentEmail(1), "confirm"));
    await unsubscribeWith(tokenFromEmail(sentEmail(1), "unsubscribe"));

    await runScheduled();

    expect((await row("in@example.com"))?.status).toBe("confirmed");
    expect((await row("out@example.com"))?.status).toBe("unsubscribed");
  });

  it("logs a count and never an address", async () => {
    const log = vi.spyOn(console, "log").mockImplementation(() => {});
    await signup("stale@example.com");
    await expireConfirmation("stale@example.com");
    log.mockClear();

    await runScheduled();

    const lines = log.mock.calls.map((call) => call.join(" "));
    expect(lines.some((line) => /1/.test(line))).toBe(true);
    expect(lines.join("\n")).not.toContain("stale@example.com");
  });
});

describe("suppression record migration", () => {
  it("scrubs an address that unsubscribed under the old schema and leaves the others alone", async () => {
    const [first, second] = bindings.TEST_MIGRATIONS;
    if (!first || !second) throw new Error("expected the two migrations");
    const run = (queries: string[]) =>
      bindings.DB.batch(queries.map((query) => bindings.DB.prepare(query)));

    await bindings.DB.prepare("DROP TABLE subscribers").run();
    await run(first.queries);
    await bindings.DB.prepare(
      `INSERT INTO subscribers (
         email, status, created_at, confirmed_at, unsubscribed_at,
         confirmation_token_hash, confirmation_sent_at, confirmation_expires_at,
         unsubscribe_token_hash, source, consent_version
       ) VALUES
         ('gone@example.com', 'unsubscribed', '2026-01-01T00:00:00.000Z', '2026-01-02T00:00:00.000Z',
          '2026-02-01T00:00:00.000Z', NULL, '2026-01-01T00:00:00.000Z', NULL, 'old-hash', 'footer', 'v1'),
         ('kept@example.com', 'confirmed', '2026-01-01T00:00:00.000Z', '2026-01-02T00:00:00.000Z',
          NULL, NULL, NULL, NULL, 'kept-hash', 'footer', 'v1')`,
    ).run();

    await run(second.queries);

    expect(await row("gone@example.com")).toEqual({
      email: "gone@example.com",
      status: "unsubscribed",
      unsubscribed_at: "2026-02-01T00:00:00.000Z",
      created_at: null,
      confirmed_at: null,
      confirmation_token_hash: null,
      confirmation_sent_at: null,
      confirmation_expires_at: null,
      unsubscribe_token_hash: null,
      source: null,
      consent_version: null,
    });
    expect(await row("kept@example.com")).toMatchObject({
      status: "confirmed",
      created_at: "2026-01-01T00:00:00.000Z",
      unsubscribe_token_hash: "kept-hash",
      source: "footer",
      consent_version: "v1",
    });
  });
});

describe("email delivery failure", () => {
  it("reports failure and leaves nothing confirmed", async () => {
    sendShouldFail = true;

    const response = await signup("rob@example.com");

    expect(response.status).toBe(502);
    await expect(response.json()).resolves.toMatchObject({ ok: false });
    expect((await row("rob@example.com"))?.status).toBe("pending");
  });

  it("sends on an immediate retry after a failed send", async () => {
    sendShouldFail = true;
    await signup("rob@example.com");

    sendShouldFail = false;
    const retry = await signup("rob@example.com");

    expect(retry.status).toBe(200);
    expect(sent).toHaveLength(1);
  });

  it("lets the address try again once the cooldown has passed", async () => {
    sendShouldFail = true;
    await signup("rob@example.com");

    await bindings.DB.prepare("UPDATE subscribers SET confirmation_sent_at = ? WHERE email = ?")
      .bind(new Date(Date.now() - 60 * 60 * 1000).toISOString(), "rob@example.com")
      .run();

    sendShouldFail = false;
    const retry = await signup("rob@example.com");

    expect(retry.status).toBe(200);
    expect(sent).toHaveLength(1);
  });
});

describe("asset passthrough", () => {
  it("hands every other path to the assets binding untouched", async () => {
    const response = await worker.fetch(new Request(`${ORIGIN}/some/page/`), siteEnv());

    expect(await response.text()).toBe("asset:/some/page/");
    // A path with one representation must not be given a negotiation vocabulary
    // it cannot honour: no Vary, and an odd Accept can never make it 406.
    expect(response.headers.get("Vary")).toBeNull();
  });

  it("leaves a stylesheet alone whatever it is asked for", async () => {
    const response = await worker.fetch(
      new Request(`${ORIGIN}/stylesheets/extra.css`, { headers: { Accept: "text/markdown" } }),
      siteEnv(),
    );

    expect(response.status).toBe(200);
    expect(response.headers.get("Vary")).toBeNull();
  });
});

/* ── content negotiation ────────────────────────────────────────────────── */

/**
 * A stand-in for the assets binding that answers the four content pages and
 * 404s everything else, so the Worker's own routing is what is under test.
 */
function siteEnv(): Env {
  const pages = new Set(["/", "/about/", "/contact/", "/privacy/"]);
  return testEnv({
    ASSETS: {
      fetch: async (request: Request) => {
        const path = new URL(request.url).pathname;
        if (pages.has(path)) {
          return new Response(`<!doctype html><title>asset:${path}</title>`, {
            headers: {
              "Content-Type": "text/html; charset=utf-8",
              Link: '</llms.txt>; rel="describedby"',
            },
          });
        }
        if (path.startsWith("/stylesheets/") || path.startsWith("/assets/")) {
          return new Response(`asset:${path}`, { headers: { "Content-Type": "text/css" } });
        }
        if (path === "/some/page/") return new Response(`asset:${path}`);
        return new Response("<!doctype html><h1>404 — page not found</h1>", {
          status: 404,
          headers: { "Content-Type": "text/html; charset=utf-8" },
        });
      },
    },
  } as unknown as Partial<Env>);
}

async function get(path: string, accept?: string, method = "GET"): Promise<Response> {
  return worker.fetch(
    new Request(`${ORIGIN}${path}`, {
      method,
      headers: accept === undefined ? {} : { Accept: accept },
    }),
    siteEnv(),
  );
}

describe("markdown content negotiation", () => {
  const NEGOTIABLE = ["/", "/about/", "/contact/", "/privacy/"] as const;

  it.each(NEGOTIABLE)("serves %s as markdown when markdown is asked for", async (path) => {
    const response = await get(path, "text/markdown");

    expect(response.status).toBe(200);
    expect(response.headers.get("Content-Type")).toBe("text/markdown; charset=utf-8");
    expect(response.headers.get("Vary")).toBe("Accept");
    expect(await response.text()).toContain("# ");
  });

  it.each(NEGOTIABLE)("still serves %s as HTML to a browser", async (path) => {
    // The header Chrome and Safari actually send. It names no markdown at all,
    // so a substring match for "text/markdown" would be wrong here either way;
    // what this pins is that the wildcard at q=0.8 does not outrank text/html.
    const response = await get(
      path,
      "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    );

    expect(response.status).toBe(200);
    expect(await response.text()).toContain(`asset:${path}`);
  });

  it("defaults to HTML when no Accept header is sent at all", async () => {
    const response = await get("/");

    expect(await response.text()).toContain("asset:/");
  });

  it("defaults to HTML for a bare wildcard, which is what curl sends", async () => {
    const response = await get("/", "*/*");

    expect(await response.text()).toContain("asset:/");
  });

  it("advertises the markdown twin on the HTML response", async () => {
    const response = await get("/about/", "text/html");

    expect(response.headers.get("Vary")).toBe("Accept");
    // Appended rather than set: the assets layer's own describedby link to
    // /llms.txt has to survive.
    const link = response.headers.get("Link") ?? "";
    expect(link).toContain('</llms.txt>; rel="describedby"');
    expect(link).toContain('</about.md>; rel="alternate"; type="text/markdown"');
  });

  it("honours q-values rather than the order types happen to appear in", async () => {
    const markdownWins = await get("/", "text/html;q=0.5, text/markdown;q=0.9");
    expect(markdownWins.headers.get("Content-Type")).toBe("text/markdown; charset=utf-8");

    const htmlWins = await get("/", "text/markdown;q=0.2, text/html;q=0.8");
    expect(await htmlWins.text()).toContain("asset:/");
  });

  it("breaks an exact q tie on the order the client stated", async () => {
    const response = await get("/", "text/markdown, text/html");

    expect(response.headers.get("Content-Type")).toBe("text/markdown; charset=utf-8");
  });

  it("treats a more specific q=0 as a refusal the wildcard cannot undo", async () => {
    // The trap the specificity rule exists for: */*;q=1 appears to accept HTML,
    // but text/html;q=0 is the more specific statement and it wins.
    const response = await get("/", "text/html;q=0, */*;q=1");

    expect(response.headers.get("Content-Type")).toBe("text/markdown; charset=utf-8");
  });

  it("returns 406 when the client accepts neither representation", async () => {
    const response = await get("/", "application/pdf");

    expect(response.status).toBe(406);
    expect(response.headers.get("Vary")).toBe("Accept");
    expect(await response.text()).toContain("text/markdown");
  });

  it("returns 406 when every representation is explicitly refused", async () => {
    const response = await get("/privacy/", "text/html;q=0, text/markdown;q=0");

    expect(response.status).toBe(406);
  });

  it("keeps the markdown body out of shared caches", async () => {
    // Cloudflare does not honour Vary on arbitrary request headers, so the only
    // thing stopping a markdown body being handed to a browser under the page's
    // own URL is that it is never stored.
    const response = await get("/", "text/markdown");

    expect(response.headers.get("Cache-Control")).toBe("private, no-store");
  });

  it("sends no body for a HEAD, but the same headers", async () => {
    const response = await get("/", "text/markdown", "HEAD");

    expect(response.headers.get("Content-Type")).toBe("text/markdown; charset=utf-8");
    expect(await response.text()).toBe("");
  });
});

describe("markdown siblings", () => {
  it.each([
    ["/index.md", "/"],
    ["/about.md", "/about/"],
    ["/contact.md", "/contact/"],
    ["/privacy.md", "/privacy/"],
    ["/about/index.md", "/about/"],
  ])(
    "serves %s for the agents that follow a link instead of setting a header",
    async (path, canonical) => {
      const response = await get(path);

      expect(response.status).toBe(200);
      expect(response.headers.get("Content-Type")).toBe("text/markdown; charset=utf-8");
      expect(response.headers.get("Link")).toBe(`<${canonical}>; rel="canonical"`);
      // A .md URL has one representation, so it does not vary by Accept.
      expect(response.headers.get("Vary")).toBeNull();
    },
  );

  it("hands a markdown sibling the same bytes the negotiated page returns", async () => {
    const negotiated = await get("/about/", "text/markdown");
    const sibling = await get("/about.md");

    expect(await sibling.text()).toBe(await negotiated.text());
  });
});

describe("agent-recoverable 404s", () => {
  it("returns a real 404 for a path that does not exist", async () => {
    const response = await get("/no-such-page/");

    expect(response.status).toBe(404);
    expect(response.headers.get("Vary")).toBe("Accept");
  });

  it("gives a markdown client a markdown body naming where to look next", async () => {
    const response = await get("/no-such-page/", "text/markdown");
    const body = await response.text();

    expect(response.status).toBe(404);
    expect(response.headers.get("Content-Type")).toBe("text/markdown; charset=utf-8");
    for (const route of ["/llms.txt", "/sitemap.xml", "/about/", "/privacy/"]) {
      expect(body).toContain(route);
    }
  });

  it("stays a 404 even when the client accepts neither representation", async () => {
    // 406 would describe the request; the useful fact about /nonsense is that
    // there is nothing there, and an agent told 406 may go on believing the
    // path exists.
    const response = await get("/no-such-page/", "application/pdf");

    expect(response.status).toBe(404);
  });

  it("never answers a miss with 200", async () => {
    for (const accept of [undefined, "*/*", "text/html", "text/markdown"]) {
      expect((await get("/definitely/not/here", accept)).status).toBe(404);
    }
  });
});

async function confirmWith(token: string): Promise<Response> {
  return worker.fetch(
    new Request(`${ORIGIN}/confirm?token=${encodeURIComponent(token)}`),
    testEnv(),
  );
}

async function unsubscribeWith(token: string): Promise<Response> {
  return worker.fetch(
    new Request(`${ORIGIN}/unsubscribe?token=${encodeURIComponent(token)}`, {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: "List-Unsubscribe=One-Click",
    }),
    testEnv(),
  );
}
