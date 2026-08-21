---
id: BMW-0003
title: >-
  Raise brewmdm.app agent readiness: 404 recovery, markdown negotiation,
  JSON-LD, trust pages
status: Done
assignee:
  - '@claude'
created_date: '2026-08-21 20:17'
updated_date: '2026-08-21 20:56'
labels: []
dependencies: []
ordinal: 3000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
An "Is Agentic" readiness audit scored brewmdm.app 71/100. Nine findings: agent-recoverable 404s (partial), server-rendered homepage content depth (partial), acceptmarkdown.com Accept negotiation (failed), brand-name search discoverability (failed), JSON-LD structured data (failed), agent when-to-use instructions (failed), Organization schema completeness (failed), og:image (partial), and trust anchor pages About/Contact (partial). Everything except brand-name search is fixable in this repo. Rob decided 2026-08-21 to publish hello@brewmdm.app as a real mailbox (superseding the no-mailbox line in the privacy policy) and to ship a generated og:image.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 A nonexistent path returns HTTP 404 with a body that names the sitemap, llms.txt and the site index; an agent asking for markdown gets a markdown 404 body
- [x] #2 The homepage raw HTML carries an h1, a nested h2/h3 heading structure and well over 500 characters of text with JavaScript disabled
- [x] #3 GET / with Accept: text/markdown returns text/markdown; charset=utf-8 and Vary: Accept; HTML responses also carry Vary: Accept and a Link rel=alternate to the markdown variant
- [x] #4 An Accept header that rejects every representation the site can produce gets 406, and q-values decide which representation wins rather than a substring match
- [x] #5 The homepage carries JSON-LD for SoftwareApplication and for Organization, the Organization node carrying contactPoint and a PostalAddress
- [x] #6 llms.txt carries a when-to-use section naming concrete jobs BrewMDM is the right answer for
- [x] #7 The homepage carries canonical, html lang, og:type and an absolute og:image resolving to a real 1200x630 image on brewmdm.app
- [x] #8 /about/ and /contact/ exist, carry 500+ characters each, are in the nav and the sitemap, and are listed in llms.txt
- [x] #9 The privacy policy no longer claims no mailbox is published
- [x] #10 Python site-contract tests and Worker vitest tests cover every behaviour above
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 pnpm typecheck && pnpm test && pnpm build
- [ ] #2 read the wrangler dry-run output: unknown observability keys are a warning and still exit 0
<!-- DOD:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. Content first: author docs/about.md and docs/contact.md as plain-markdown trust pages (500+ chars each), add them to the zensical nav, correct the no-mailbox paragraph in docs/privacy.md, and deepen docs/index.md with a nested h2/h3 section so the server-rendered heading structure is not flat.
2. Custom 404: give Zensical a 404 template/page carrying the site chrome plus recovery links to /, /llms.txt, /sitemap.xml, /about/, /contact/, /privacy/.
3. og:image: author a 1200x630 SVG from the existing lockup and palette, render with rsvg-convert, commit both under docs/assets/social/; add og:image, og:image:width/height/alt and twitter:image (absolute URLs) plus twitter:card summary_large_image to docs/overrides/main.html.
4. JSON-LD: emit SoftwareApplication + Organization (contactPoint hello@brewmdm.app, PostalAddress from the privacy policy, sameAs) as one @graph script in docs/overrides/main.html, homepage only.
5. llms.txt: add a "When to use BrewMDM" section naming concrete jobs, plus the new pages.
6. Worker: RFC 9110 Accept negotiation. Parse the header into (type, q, specificity), rank, and serve either the HTML asset or a bundled markdown representation. Vary: Accept on every negotiated response; Link rel=alternate type=text/markdown on HTML; 406 when the client rejects everything available. Markdown comes from Text-rule module imports of docs/*.md (front matter stripped at runtime) so it cannot drift from the published prose, with a purpose-written worker/markdown/index.md for the landing page whose prose is pinned to docs/index.md by a test.
7. Worker 404: intercept an asset 404 and return a markdown recovery body for markdown-preferring clients, the site 404 page otherwise, both with Vary: Accept.
8. wrangler.toml: run_worker_first with glob plus ! exceptions for the hashed static asset directories, so HTML pages and misses reach the Worker but fonts/css/js/search do not; add the [[rules]] Text entry.
9. Tests: extend tests/test_site_contract.py (new pages, nav, sitemap, JSON-LD, og:image, 404 body, llms.txt) and test/worker.spec.ts (negotiation, q-values, 406, Vary, Link, 404 bodies).
10. Gate: npm run lint and typecheck and test and build, plus the Python contract suite; then verify every public endpoint live after deploy.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Landed in f86aeba (feature) and 56c2e23 (follow-up), both deployed green.

Design decisions worth keeping:

- The Markdown twins are GENERATED from the published sources by
  scripts/generate_markdown_module.py and bundled into the Worker as
  worker/markdown.generated.ts. Two representations of one resource that are
  hand-maintained separately will disagree, so the generator is the only writer
  and tests/test_site_contract.py re-runs it and fails on any difference. The
  landing page's prose lives inside its markup, so its twin is extracted from
  the HTML (headings and paragraphs in document order, dropping form, footer,
  svg and aria-hidden) rather than written twice.
- Bundled rather than emitted into site/. A stray .md under docs/ becomes a
  Zensical page of its own, and a post-build copy step is wiped by the next
  `--clean` -- the trap already recorded in AGENTS.md.
- Negotiation ranks by SPECIFICITY before quality (worker/negotiate.ts). A
  substring test for "text/markdown" passes the obvious cases and gets
  `text/html;q=0, */*;q=1` wrong, serving HTML through the wildcard to a client
  that just refused it.
- Markdown responses carry `Cache-Control: private, no-store`. Cloudflare does
  not honour Vary on arbitrary request headers, so `Vary: Accept` alone would
  let a Markdown body be stored under the page's URL and handed to a browser.
  HTML keeps its normal caching; the asymmetry is deliberate.
- A miss never returns 406, even when the client refuses both representations.
  406 describes the request; the useful fact about /nonsense is that it is not
  there, and an agent told 406 may go on believing the path exists.
- run_worker_first is `/*` minus the build-output prefixes. Every HTML page view
  is now a Worker invocation; the hashed CSS/JS/fonts and the search index stay
  on the asset path so a page view is one invocation, not one per subresource.
  A miss under an excluded prefix is still a real 404, just without the Markdown
  variant.
- `page.is_homepage` renders falsy in the Zensical template even on index.html,
  so the JSON-LD guard compares page.canonical_url to config.site_url.
- The og:image PNG is committed, rendered from a committed SVG via rsvg-convert
  with docs/assets/fonts on the fontconfig path so it uses the site's own Geist.
  A test reads the PNG header, so a declared size that stops matching the file
  is a red build rather than a card that renders wrong everywhere.

Verification: npm run lint, typecheck, test (60 passing, 29 new) and build all
green; 40 Python contract tests green. Live against https://brewmdm.app after
deploy: 404 status and both 404 bodies; text/markdown with Vary: Accept on all
four pages plus their .md siblings; browser Accept still gets HTML; 406 on
application/pdf; the three q-value cases including the specificity trap; all
four metadata signals; JSON-LD parsed and its address/company number/email
checked against the contact and privacy pages; og-image.png 200 at 1200x630;
/confirm, /unsubscribe, /api/subscribe, robots.txt, sitemap.xml, llms.txt,
security.txt and the three redirect domains all unchanged.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Eight of the nine audit findings are fixed and live on brewmdm.app. The Worker now sits in front of the assets binding (run_worker_first = /* minus build output) and content-negotiates the four content pages per RFC 9110 and acceptmarkdown.com: text/markdown with Vary: Accept, .md siblings, a Link alternate on the HTML, 406 when the client refuses both, and specificity-before-quality ranking. Misses return a real 404 with a recovery body in whichever representation was asked for. The landing page went from an h1 and a flat run of h2s at 993 characters to a nested h1>h2>h3 outline at 2646. /about/ and /contact/ published, hello@brewmdm.app published as a real mailbox with the privacy policy's contradicting no-mailbox line corrected, JSON-LD @graph (Organization with contactPoint and PostalAddress, WebSite, SoftwareApplication) on the homepage, a generated 1200x630 og:image, and a when-to-use section in llms.txt. A follow-up commit stopped Zensical publishing the theme overrides as pages. Verified by 60 vitest and 40 Python tests, then by curl against the live domain after both deploys went green. Brand-name search discoverability is the one finding this repo cannot address; hello@brewmdm.app needs inbound Email Routing provisioned on the zone.
<!-- SECTION:FINAL_SUMMARY:END -->
