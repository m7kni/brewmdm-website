import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { createRequire } from "node:module";
import { join } from "node:path";
import { test } from "node:test";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright");
const origin = "http://site.test";

async function openHome(browser, viewport, wideSpacing = false) {
  const page = await browser.newPage({ viewport, reducedMotion: "reduce" });
  await page.route("**/*", async (route) => {
    const { origin: requestOrigin, pathname } = new URL(route.request().url());
    if (requestOrigin !== origin) return route.abort();
    if (pathname === "/cdn-cgi/zaraz/i.js") {
      return route.fulfill({
        contentType: "application/javascript",
        body: "window.zaraz = { consent: { APIReady: true } };",
      });
    }
    const asset = pathname.endsWith("/") ? pathname + "index.html" : pathname;
    const path = join("site", asset);
    return existsSync(path) ? route.fulfill({ path }) : route.fulfill({ status: 404 });
  });
  await page.goto(origin);
  const bar = page.getByRole("region", { name: "Cookies" });
  await bar.waitFor();
  if (wideSpacing) {
    await page.addStyleTag({ content: `
      * {
        line-height: 1.5 !important;
        letter-spacing: 0.12em !important;
        word-spacing: 0.16em !important;
      }
      p { margin-bottom: 2em !important; }
    ` });
  }
  await page.evaluate(async () => {
    await document.fonts.ready;
    await new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  });
  return { page, bar };
}

async function assertUncovered(control, label) {
  await control.focus();
  const uncovered = await control.evaluate((node) => {
    const rect = node.getBoundingClientRect();
    const bar = document.querySelector('[role="region"][aria-label="Cookies"]');
    const overlay = bar.getBoundingClientRect();
    const top = Math.max(rect.top, 0);
    const bottom = Math.min(rect.bottom, innerHeight);
    return top < bottom && (bottom <= overlay.top || top >= overlay.bottom);
  });
  assert.ok(uncovered, `Consent bar obscures ${label} at 320x256`);
}

test("cookie consent reflows", { timeout: 60_000 }, async (t) => {
  const browser = await chromium.launch();
  t.after(() => browser.close());

  for (const wideSpacing of [false, true]) {
    const { page, bar } = await openHome(browser, { width: 320, height: 256 }, wideSpacing);
    await bar.evaluate((node) => node.scrollIntoView({ block: "start", behavior: "instant" }));
    assert.ok(await page.evaluate(() => scrollY > 0),
      "Consent bar does not scroll with the page at 320x256");
    const top = (await bar.boundingBox()).y;
    assert.ok(top >= -1 && top < 256, "Start of the consent bar is clipped");
    for (const name of ["Reject", "Accept"]) {
      const button = bar.getByRole("button", { name });
      await button.evaluate((node) => node.scrollIntoView({ block: "nearest", behavior: "instant" }));
      await button.focus();
      const box = await button.boundingBox();
      assert.ok(box.x >= 0 && box.x + box.width <= 320 && box.y >= 0 && box.y + box.height <= 256,
        `${name} does not scroll fully into view`);
    }

    await page.evaluate(() => scrollTo({ top: 0, behavior: "instant" }));
    await assertUncovered(page.getByText(/skip to content/i, { exact: true }), "the skip link");
    await assertUncovered(page.getByRole("banner").getByRole("link", { name: "Features" }),
      "the header link");
    await page.close();
  }

  const { page, bar } = await openHome(browser, { width: 1280, height: 800 });
  const before = await bar.boundingBox();
  await page.evaluate(() => scrollTo({ top: document.documentElement.scrollHeight, behavior: "instant" }));
  assert.ok(await page.evaluate(() => scrollY > 0), "The desktop page did not scroll");
  const after = await bar.boundingBox();
  assert.equal(before.y + before.height, 800, "The bar is not at the bottom on desktop");
  assert.equal(after.y, before.y, "The bar moves with the page at 1280x800");
});
