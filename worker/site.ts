/**
 * Serving the built site: content negotiation, the Markdown twins, and 404s
 * that an agent can recover from.
 *
 * Everything here sits in front of the assets binding rather than replacing it.
 * The HTML is still whatever Zensical built; this module decides which
 * representation a caller gets and makes sure a caller that guessed a URL wrong
 * is told where to look instead.
 */

import { MARKDOWN } from "./markdown.generated";
import { selectMediaType } from "./negotiate";

const HTML = "text/html";
const MARKDOWN_TYPE = "text/markdown";

/**
 * Server preference order. HTML first, so a client that states no preference —
 * or states `*​/*`, which is what a bare `curl` sends — keeps getting the page a
 * browser would get. Markdown is opt-in, never a surprise.
 */
const REPRESENTATIONS = [HTML, MARKDOWN_TYPE] as const;

/**
 * Canonical path to the `.md` sibling that serves the same bytes without any
 * negotiation. RFC 8288 calls this an alternate; it exists for the agents that
 * follow a link rather than set a header, and it is what the `Link` header on
 * every negotiated HTML response points at.
 */
const ALTERNATE: Record<string, string> = {
  "/": "/index.md",
  "/about/": "/about.md",
  "/contact/": "/contact.md",
  "/privacy/": "/privacy.md",
};

/** Every URL that serves a Markdown twin directly, mapped back to its canonical page. */
const CANONICAL_FOR_ALTERNATE: Record<string, string> = Object.fromEntries(
  Object.entries(ALTERNATE).flatMap(([canonical, alternate]) => [
    [alternate, canonical],
    // `/about/index.md` as well as `/about.md`: static-site generators disagree
    // about which layout is idiomatic and an agent may well try either.
    [`${canonical}index.md`, canonical],
  ]),
);

/**
 * Handles anything that is not one of the three form endpoints.
 *
 * Only the pages with a Markdown twin negotiate. A stylesheet, a font or
 * `robots.txt` has exactly one representation, so putting `Vary: Accept` on it
 * would fragment its cache key for nothing, and answering `406` because
 * somebody sent an odd `Accept` would be actively wrong.
 */
export async function handleSite(request: Request, env: Env): Promise<Response> {
  const url = new URL(request.url);
  const path = url.pathname;

  const canonicalForAlternate = CANONICAL_FOR_ALTERNATE[path];
  if (canonicalForAlternate !== undefined && isReadOnly(request)) {
    return markdownResponse(request, canonicalForAlternate, { negotiated: false });
  }

  if (ALTERNATE[path] !== undefined && isReadOnly(request)) {
    const chosen = selectMediaType(request.headers.get("Accept"), REPRESENTATIONS);
    if (chosen === null) return notAcceptable(request, path);
    if (chosen === MARKDOWN_TYPE) return markdownResponse(request, path, { negotiated: true });
    return withNegotiationHeaders(await env.ASSETS.fetch(request), ALTERNATE[path]);
  }

  const response = await env.ASSETS.fetch(request);
  return response.status === 404 ? await notFound(request, response) : response;
}

function isReadOnly(request: Request): boolean {
  return request.method === "GET" || request.method === "HEAD";
}

/**
 * The Markdown representation.
 *
 * Deliberately not cacheable by a shared cache. Cloudflare's edge does not
 * honour `Vary` on arbitrary request headers the way an origin cache would, so
 * a Markdown body stored under the page's URL could be handed to a browser that
 * never asked for it. `Vary: Accept` is still emitted because it is what the
 * convention requires and what a correct intermediary needs; `no-store` is the
 * belt that does not depend on the intermediary being correct. The bodies are
 * bundled constants, so there is nothing to re-fetch and nothing to save.
 */
function markdownResponse(
  request: Request,
  canonicalPath: string,
  options: { negotiated: boolean },
): Response {
  const body = MARKDOWN[canonicalPath];
  if (body === undefined) return new Response("Not found", { status: 404 });

  const headers = new Headers({
    "Content-Type": "text/markdown; charset=utf-8",
    "Cache-Control": "private, no-store",
    Link: `<${canonicalPath}>; rel="canonical"`,
  });
  if (options.negotiated) headers.set("Vary", "Accept");

  return new Response(request.method === "HEAD" ? null : body, { status: 200, headers });
}

/** Adds the negotiation headers to a response the assets binding produced. */
function withNegotiationHeaders(response: Response, alternate: string | undefined): Response {
  const headers = new Headers(response.headers);
  addVaryAccept(headers);
  if (alternate) {
    // Appended, not set: `docs/_headers` already puts a `describedby` link on
    // every asset, and replacing it would take `/llms.txt` off the wire.
    headers.append("Link", `<${alternate}>; rel="alternate"; type="text/markdown"`);
  }
  return new Response(response.body, {
    status: response.status,
    statusText: response.statusText,
    headers,
  });
}

/**
 * `Vary` is a list. Appending blindly would produce `Accept, Accept` on any
 * response that already declared it, which is legal but reads as a bug.
 */
function addVaryAccept(headers: Headers): void {
  const existing = headers.get("Vary");
  if (!existing) {
    headers.set("Vary", "Accept");
    return;
  }
  if (existing === "*") return;
  const parts = existing.split(",").map((part) => part.trim().toLowerCase());
  if (!parts.includes("accept")) headers.set("Vary", `${existing}, Accept`);
}

/**
 * A path that is not here.
 *
 * The status is always 404 — never a 200 carrying a shell, which would tell an
 * agent that every path on the domain exists — and the body always names
 * somewhere to go next. A client that prefers Markdown gets the Markdown
 * version of that list.
 *
 * This covers the misses that reach the Worker, which is every path except the
 * build-output prefixes excluded in `assets.run_worker_first`. A miss under
 * those — a stale hashed stylesheet, say — is still a real 404 from the assets
 * layer's own 404.html; it just does not get the Markdown variant, because a
 * client fetching a stylesheet is not an agent looking for the site index.
 *
 * No 406 on this branch, even when the client has ruled out both
 * representations. The useful thing to report about `/nonsense` is that it does
 * not exist; answering 406 would describe the request instead of the resource
 * and leave the caller thinking the path might be real.
 */
async function notFound(request: Request, assetResponse: Response): Promise<Response> {
  const chosen = selectMediaType(request.headers.get("Accept"), REPRESENTATIONS);

  if (chosen === MARKDOWN_TYPE) {
    return new Response(request.method === "HEAD" ? null : MARKDOWN["404"], {
      status: 404,
      headers: {
        "Content-Type": "text/markdown; charset=utf-8",
        "Cache-Control": "private, no-store",
        Vary: "Accept",
      },
    });
  }

  const headers = new Headers(assetResponse.headers);
  addVaryAccept(headers);
  return new Response(assetResponse.body, {
    status: 404,
    statusText: assetResponse.statusText,
    headers,
  });
}

/** The one case that earns a 406: the client refused every representation on offer. */
function notAcceptable(request: Request, path: string): Response {
  const body =
    `406 Not Acceptable\n\n` +
    `${path} is available as text/html and as text/markdown, and this request accepted neither.\n` +
    `Send "Accept: text/html" or "Accept: text/markdown".\n`;

  return new Response(request.method === "HEAD" ? null : body, {
    status: 406,
    headers: {
      "Content-Type": "text/plain; charset=utf-8",
      "Cache-Control": "private, no-store",
      Vary: "Accept",
      Link: `<${ALTERNATE[path]}>; rel="alternate"; type="text/markdown"`,
    },
  });
}
