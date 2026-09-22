---
id: BMW-0005
title: Public agent privacy and transparency page
status: Done
assignee: []
created_date: '2026-08-24 18:48'
updated_date: '2026-09-22 13:14'
labels:
  - website
  - docs
milestone: m-0
dependencies: []
priority: medium
type: docs
ordinal: 5000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
An agent with privileged access to developer machines needs a public, plain-language statement of exactly what it collects and what it deliberately does not - the zero-telemetry promise already on the site raises the bar for precision. Publish the transparency page: the four fixed read-only Homebrew commands, the device-fact set (including serial number and security posture), brew command telemetry's closed-vocabulary design and its opt-out, endpoint log streaming's bounds, and the explicit not-collected list (file contents, browsing, keystrokes). Keep it consistent with the companion app's first-run copy and the control-plane docs - one source of truth, referenced by the others.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 The page enumerates collected data, cadence and the not-collected list, consistent with the agent's first-run copy
- [x] #2 Brew command telemetry's closed vocabulary and opt-out are described accurately
- [x] #3 The agent first-run copy and control-plane docs reference or match this page - no divergent claims
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Wave138: publish one plain-language privacy section from source-backed macOS agent and control-plane contracts; regenerate the committed Markdown representation; verify the rendered page and full website gate on current main. Existing first-run copy and control-plane contracts must be checked for consistency.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Wave138 FQ2: docs/privacy.md and worker/markdown.generated.ts at source diff SHA-256 60cb51ea8d9cc5b49b571950054394f4e2587701078dbb036a5a632fa1536f9e. Four inventory reads and not-collected promise match BrewMDMFirstRun.swift:111-124; device-fact fields and cadence match MacOSDeviceFactsCollector.swift:90-115 and daemon main.swift:673-689; closed telemetry/Owner opt-out match brew-command-path-shim.md:119-165; optional log bounds match endpoint-log-streaming.md:19-40. Control-plane command-analytics models and agent first-run copy show no divergent promise. The rendered privacy page was inspected with no browser console errors. On current website main 57ef3d2, just check passed: 60 Vitest and 50 site-contract tests, including generated Markdown current; dry-run Worker build passed. No application logic changed, so CodeRabbit was skipped.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Wave138: published a source-backed explanation of data kept inside a self-hosted deployment, command telemetry and its Owner opt-out, optional log streaming, and data never collected. Verified source consistency, rendered page and the complete website gate on current main.
<!-- SECTION:FINAL_SUMMARY:END -->
