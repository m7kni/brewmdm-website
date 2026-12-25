import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { beforeEach, test } from "node:test";
import vm from "node:vm";
import route from "../src/status-route.js";

const env = {
  STATUS_METRICS_URL: "https://metrics.example.test/api/prom/",
  STATUS_METRICS_USER: "fixture-user",
  STATUS_METRICS_TOKEN: "fixture-token",
  ASSETS: { fetch: async () => new Response("asset server", { status: 404 }) },
};
const unknown = { website: "unknown", signing: "unknown" };
let stored;
let reads;

beforeEach(() => {
  stored = new Map();
  reads = [];
  globalThis.caches = {
    default: {
      match: async (key) => stored.get(key)?.clone(),
      put: async (key, response) => void stored.set(key, response),
    },
  };
});

function checks(website, signing) {
  const series = (job, values) =>
    values.map((value) => ({ metric: { job, probe: "Fixture", instance: "private.example.test" }, value: [1, value] }));
  return Response.json({
    status: "success",
    data: {
      resultType: "vector",
      result: [...series("brewmdm-website", website), ...series("brewmdm-vendor-signing", signing)],
    },
  });
}

async function get(answer, { path = "/status.json", method = "GET", environment = env } = {}) {
  globalThis.fetch = async (url, init) => {
    reads.push({ url, init });
    return answer();
  };
  const response = await route.fetch(new Request(`https://site.example.test${path}`, { method }), environment, {
    waitUntil() {},
  });
  const text = await response.text();
  return { response, text, body: response.status === 200 && text ? JSON.parse(text) : null };
}

// The asset server applies docs/_headers by path, to a 404 as much as to a file.
test("a missing asset is never kept, and one that exists keeps its lifetime", async () => {
  const year = "public, max-age=31536000, immutable";
  for (const [status, want] of [
    [404, "no-store"],
    [500, "no-store"],
    [200, year],
    [304, year],
  ]) {
    const body = status === 304 ? null : "asset server";
    const assets = { fetch: async () => new Response(body, { status, headers: { "Cache-Control": year } }) };
    const response = await route.fetch(
      new Request("https://site.example.test/assets/fonts/a.woff2"),
      { ...env, ASSETS: assets },
      { waitUntil() {} },
    );
    assert.equal(response.status, status);
    assert.equal(response.headers.get("Cache-Control"), want, String(status));
  }
});

test("each component reports what its own checks saw", async () => {
  for (const [values, want] of [
    [["1", "1"], "up"],
    [["1", "0"], "degraded"],
    [["1"], "unknown"],
    [["0"], "unknown"],
    [["0", "0"], "down"],
    [[], "unknown"],
    [["1", "NaN"], "unknown"],
  ]) {
    stored.clear();
    const { body } = await get(() => checks(values, ["1", "1"]));
    assert.deepEqual(body.components, { website: want, signing: "up" }, values.join());
  }
});

test("an answer that cannot be read is unknown and gives nothing away", async () => {
  const log = console.error;
  const logged = [];
  console.error = (...parts) => logged.push(parts.join(" "));
  try {
    for (const [name, answer] of Object.entries({
      refused: () => new Response("private.example.test refused", { status: 401 }),
      redirected: () => new Response(null, { status: 302, headers: { Location: "https://other.example.test" } }),
      unreachable: () => {
        throw new TypeError("private.example.test");
      },
      "not JSON": () => new Response("<html>"),
      "query error": () => Response.json({ status: "error", error: "private.example.test" }),
      "missing fields": () => Response.json({ status: "success", data: { resultType: "vector" } }),
    })) {
      stored.clear();
      const { response, text, body } = await get(answer);
      assert.equal(response.status, 200, name);
      assert.deepEqual(body.components, unknown, name);
      assert.deepEqual(Object.keys(body), ["components", "readAt"], name);
      assert.doesNotMatch(text, /example|fixture/u, name);
    }
    stored.clear();
    reads = [];
    const { body } = await get(() => checks(["1"], ["1"]), { environment: { ASSETS: env.ASSETS } });
    assert.deepEqual(body.components, unknown);
    assert.equal(reads.length, 0, "a site with no credential asks nobody");
  } finally {
    console.error = log;
  }
  assert.doesNotMatch(logged.join("\n"), /example|fixture/u);
});

test("the credential goes only to the metrics host, and one read serves a minute", async () => {
  const first = await get(() => checks(["1", "1"], ["1", "1"]));
  assert.equal(first.response.headers.get("Cache-Control"), "no-store");
  assert.doesNotMatch(first.text, /example|Fixture|fixture|brewmdm-/u);
  const { url, init } = reads[0];
  assert.equal(new URL(url).origin + new URL(url).pathname, "https://metrics.example.test/api/prom/api/v1/query");
  assert.equal(init.headers.Authorization, `Basic ${btoa("fixture-user:fixture-token")}`);
  assert.equal(init.redirect, "manual");

  const second = await get(() => checks(["0", "0"], ["0", "0"]), { path: "/status.json?again" });
  assert.equal(second.text, first.text);
  assert.equal(reads.length, 1);
  assert.equal([...stored.values()][0].headers.get("Cache-Control"), "max-age=60");
});

test("only reads are answered, and every other path is the asset server's", async () => {
  assert.equal((await get(() => checks([], []), { method: "POST" })).response.status, 405);
  assert.equal((await get(() => checks([], []), { path: "/nothing" })).text, "asset server");
  assert.equal(reads.length, 0);
});

// The page's own script, against the smallest document it needs.
function page(answers) {
  const cell = (name) => ({ textContent: "– Unknown", className: "", getAttribute: () => name });
  const cells = { website: cell("website"), signing: cell("signing") };
  const note = { textContent: "The current state is read when the page opens, and needs JavaScript." };
  const listeners = {};
  const button = {
    hidden: true,
    textContent: "Pause updates",
    addEventListener: (name, run) => void (listeners[name] = run),
  };
  let tick;
  const document = {
    visibilityState: "visible",
    querySelectorAll: () => Object.values(cells),
    querySelector: (selector) => (selector === "[data-status-pause]" ? button : note),
    addEventListener: (name, run) => void (listeners[name] = run),
  };
  vm.runInNewContext(readFileSync(new URL("../docs/javascripts/status.js", import.meta.url), "utf8"), {
    document,
    window: { addEventListener() {} },
    AbortSignal,
    Date,
    setInterval: (run) => void (tick = run),
    fetch: async () => answers.shift()(),
  });
  const settle = () => new Promise((resolve) => setImmediate(resolve));
  const press = () => listeners.click();
  return { cells, note, button, press, settle, tick: () => tick(), show: () => listeners.visibilitychange() };
}

test("the page says it is reading the checks before the first read finishes, and notes the retry on failure", async () => {
  let release;
  const { cells, note, settle } = page([() => new Promise((resolve) => (release = resolve))]);
  assert.equal(cells.website.textContent, "– Unknown");
  assert.equal(cells.signing.textContent, "– Unknown");
  assert.match(note.textContent, /reading the checks/iu);
  assert.doesNotMatch(note.textContent, /needs JavaScript/u);

  release(new Response("", { status: 503 }));
  await settle();
  assert.equal(cells.website.textContent, "– Unknown");
  assert.equal(cells.signing.textContent, "– Unknown");
  assert.match(note.textContent, /could not be read/u);
  assert.match(note.textContent, /every minute/iu);
});

test("the page drops a state it can no longer read", async () => {
  const read = (website, signing) => () =>
    Response.json({ components: { website, signing }, readAt: "2026-01-01T00:00:00.000Z" });
  let release;
  const { cells, note, settle, tick, show } = page([
    read("up", "down"),
    () => new Response("", { status: 503 }),
    read("up", "a word from later"),
    () => new Promise((resolve) => (release = resolve)),
  ]);
  await settle();
  assert.equal(cells.website.textContent, "■ Working");
  assert.equal(cells.signing.textContent, "● Not answering");

  tick();
  await settle();
  assert.equal(cells.website.textContent, "– Unknown");
  assert.equal(cells.signing.textContent, "– Unknown");
  assert.match(note.textContent, /could not be read/u);
  assert.match(note.textContent, /every minute/iu);

  tick();
  await settle();
  assert.equal(cells.website.textContent, "■ Working");
  assert.equal(cells.signing.textContent, "– Unknown", "a state the page does not know");

  show();
  await settle();
  assert.equal(cells.website.textContent, "– Unknown", "a page returned to waits for a fresh read");
  release(new Response("", { status: 503 }));
});

test("a reader can pause the updates, and a paused page shows no earlier state", async () => {
  const up = () =>
    Response.json({ components: { website: "up", signing: "up" }, readAt: "2026-01-01T00:00:00.000Z" });
  let release;
  const answers = [up, () => new Promise((resolve) => void (release = resolve)), up];
  const { cells, note, button, press, settle, tick, show } = page(answers);
  await settle();
  assert.equal(button.hidden, false, "the control appears once the script runs");

  tick();
  press();
  assert.equal(button.textContent, "Resume updates");
  assert.equal(cells.website.textContent, "– Unknown");
  assert.match(note.textContent, /paused/u);
  release(up());
  tick();
  show();
  await settle();
  assert.equal(cells.website.textContent, "– Unknown", "a read already under way changes nothing");
  assert.match(note.textContent, /paused/u);
  assert.equal(answers.length, 1, "nothing is read while paused");

  press();
  await settle();
  assert.equal(button.textContent, "Pause updates");
  assert.equal(cells.website.textContent, "■ Working");
});
