---
id: BMW-0008
title: Fix prose heading colours and measure across themes
status: Done
assignee: []
created_date: '2026-09-01 20:32'
updated_date: '2026-09-01 20:44'
labels: []
dependencies: []
modified_files:
  - tests/test_site_contract.py
  - overrides/main.html
  - docs/stylesheets/extra.css
priority: high
type: bug
ordinal: 8000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
About, contact and privacy render their headings from the wrong theme state and lose their intended prose measure because the CSS selectors do not match the wrapped template shape. Align the design token theme with the body palette and restore the bounded prose layout without changing the masthead band.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 Every page with brew_chrome true renders h1 inside the explicit prose wrapper selected by extra.css
- [x] #2 About, contact and privacy headings compute to color-fg-default and the page canvas uses the same active theme for both OS preferences and both stale stored palette pairings
- [x] #3 Prose content has a 760px measure without doubled horizontal padding and the masthead band remains unchanged
- [x] #4 Regression tests cover built prose structure and body palette theme synchronisation
- [x] #5 Light and dark privacy screenshots show readable headings
- [x] #6 just check passes
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 just check
- [x] #2 read the wrangler dry-run output: unknown observability keys are a warning and still exit 0
<!-- DOD:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. Add built site regression tests for the prose wrapper contract and source contract for body palette synchronisation, then confirm both fail for the intended defects. 2. Add the explicit prose wrapper class, rescope the prose rules to the wrapped Markdown children, and make the post body theme bridge read the body scheme. 3. Run targeted tests and the site build, then verify all preference and stale storage pairings plus light and dark screenshots in a real browser. 4. Run just check, review the diff with CodeRabbit, fix required findings, finalize the task, commit to main, push, and inspect the publication workflow.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Added the two regression tests first and observed the expected failures: the built prose selector contract was absent and the theme bridge did not read the body palette. Browser verification exercised all four resolved preference and stored palette combinations on privacy, plus opposite stale pairings on about, contact and privacy. In every case the html theme matched the body scheme, h1 matched the active foreground token, and h1 computed to 760px. Captured readable light and dark privacy screenshots at /tmp/brewmdm-privacy-light.png and /tmp/brewmdm-privacy-dark.png. just check passed: Biome format and lint, both TypeScript checks, Zensical build, Wrangler dry run with 59 assets and all expected bindings, 60 Vitest tests, and 50 Python tests. The dry run emitted no unknown observability key warning. CodeRabbit reviewed all four changed files on the m7kni plan with zero findings.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Added an explicit prose wrapper and matched the prose CSS to its built shape, restoring the centred 760px measure without duplicate horizontal padding. Changed the post body theme bridge to follow Material data-md-color-scheme, preventing stored palette and resolved body theme disagreement. Verified built structure, full automated gate, all theme pairings in Chrome, readable light and dark screenshots, and a zero finding CodeRabbit review.
<!-- SECTION:FINAL_SUMMARY:END -->
