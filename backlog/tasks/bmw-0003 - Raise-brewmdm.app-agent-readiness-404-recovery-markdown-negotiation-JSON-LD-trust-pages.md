---
id: BMW-0003
title: >-
  Raise brewmdm.app agent readiness: 404 recovery, markdown negotiation,
  JSON-LD, trust pages
status: In Progress
assignee:
  - '@claude'
created_date: '2026-08-21 20:17'
updated_date: '2026-08-21 20:17'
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
- [ ] #1 A nonexistent path returns HTTP 404 with a body that names the sitemap, llms.txt and the site index; an agent asking for markdown gets a markdown 404 body
- [ ] #2 The homepage raw HTML carries an h1, a nested h2/h3 heading structure and well over 500 characters of text with JavaScript disabled
- [ ] #3 GET / with Accept: text/markdown returns text/markdown; charset=utf-8 and Vary: Accept; HTML responses also carry Vary: Accept and a Link rel=alternate to the markdown variant
- [ ] #4 An Accept header that rejects every representation the site can produce gets 406, and q-values decide which representation wins rather than a substring match
- [ ] #5 The homepage carries JSON-LD for SoftwareApplication and for Organization, the Organization node carrying contactPoint and a PostalAddress
- [ ] #6 llms.txt carries a when-to-use section naming concrete jobs BrewMDM is the right answer for
- [ ] #7 The homepage carries canonical, html lang, og:type and an absolute og:image resolving to a real 1200x630 image on brewmdm.app
- [ ] #8 /about/ and /contact/ exist, carry 500+ characters each, are in the nav and the sitemap, and are listed in llms.txt
- [ ] #9 The privacy policy no longer claims no mailbox is published
- [ ] #10 Python site-contract tests and Worker vitest tests cover every behaviour above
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
