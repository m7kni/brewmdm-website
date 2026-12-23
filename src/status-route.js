/* The site's only server code. It answers GET /status.json, the state of two
 * public components as the outside checks last reported it, and it keeps a
 * missing asset from being cached.
 *
 * Every other request is a static asset. wrangler.toml runs this first for
 * /status.json and for the paths docs/_headers caches for a long time; a path
 * with no asset also arrives here and gets the asset server's own 404 page.
 * _headers matches on the path alone, so that 404 would carry the lifetime of
 * a real file: an error answer is marked no-store.
 *
 * The answer carries component states and a time, and nothing else: no job
 * name, location, address or error text. Whatever cannot be read is "unknown".
 */
const PATH = "/status.json";
const JOBS = { website: "brewmdm-website", signing: "brewmdm-vendor-signing" };
const QUERY = `probe_success{job=~"${Object.values(JOBS).join("|")}"}`;
const TIMEOUT_MS = 5000;
// One read a minute per Cloudflare location, however many readers there are.
const READ_SECONDS = 60;
const UNREAD_SECONDS = 15;

// One value per check location: 1 passed, 0 failed. Every check runs from at
// least two, so fewer means one stopped reporting and nothing can be claimed.
const LOCATIONS = 2;
function state(values) {
  if (values.length < LOCATIONS || values.some((value) => value !== "0" && value !== "1")) {
    return "unknown";
  }
  const failed = values.filter((value) => value === "0").length;
  if (failed === 0) return "up";
  return failed === values.length ? "down" : "degraded";
}

async function readChecks(env) {
  const { STATUS_METRICS_URL: base, STATUS_METRICS_USER: user, STATUS_METRICS_TOKEN: token } = env;
  if (!base || !user || !token) throw new Error("not configured");
  const response = await fetch(
    `${base.replace(/\/+$/, "")}/api/v1/query?query=${encodeURIComponent(QUERY)}`,
    {
      headers: { Authorization: `Basic ${btoa(`${user}:${token}`)}` },
      // Never carry the credential to another host.
      redirect: "manual",
      signal: AbortSignal.timeout(TIMEOUT_MS),
    },
  );
  if (response.status !== 200) throw new Error(`answered ${response.status}`);
  const body = await response.json();
  if (body.status !== "success" || body.data.resultType !== "vector") {
    throw new Error("unexpected answer");
  }
  const values = (job) =>
    body.data.result.filter((series) => series.metric.job === job).map((series) => series.value[1]);
  return Object.fromEntries(
    Object.entries(JOBS).map(([component, job]) => [component, state(values(job))]),
  );
}

async function status(request, env, ctx) {
  const key = new URL(PATH, request.url).href;
  const cached = await caches.default.match(key);
  let body = await cached?.text();
  if (body === undefined) {
    let components;
    let seconds = READ_SECONDS;
    try {
      components = await readChecks(env);
    } catch (error) {
      // The name only: a message can quote the address.
      console.error("status checks unread", error instanceof Error ? error.name : "unknown");
      components = Object.fromEntries(Object.keys(JOBS).map((name) => [name, "unknown"]));
      seconds = UNREAD_SECONDS;
    }
    body = JSON.stringify({ components, readAt: new Date().toISOString() });
    ctx.waitUntil(
      caches.default.put(
        key,
        new Response(body, { headers: { "Cache-Control": `max-age=${seconds}` } }),
      ),
    );
  }
  return new Response(request.method === "HEAD" ? null : body, {
    headers: {
      "Content-Type": "application/json",
      "Cache-Control": "no-store",
      "X-Content-Type-Options": "nosniff",
    },
  });
}

export default {
  async fetch(request, env, ctx) {
    if (new URL(request.url).pathname !== PATH) {
      const asset = await env.ASSETS.fetch(request);
      if (asset.status < 400) return asset;
      const refused = new Response(asset.body, asset);
      refused.headers.set("Cache-Control", "no-store");
      return refused;
    }
    if (request.method !== "GET" && request.method !== "HEAD") {
      return new Response(null, { status: 405, headers: { Allow: "GET, HEAD" } });
    }
    return status(request, env, ctx);
  },
};
