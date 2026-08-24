---
id: BMW-0005
title: Public agent privacy and transparency page
status: To Do
assignee: []
created_date: '2026-08-24 18:48'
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
- [ ] #1 The page enumerates collected data, cadence and the not-collected list, consistent with the agent's first-run copy
- [ ] #2 Brew command telemetry's closed vocabulary and opt-out are described accurately
- [ ] #3 The agent first-run copy and control-plane docs reference or match this page - no divergent claims
<!-- AC:END -->
