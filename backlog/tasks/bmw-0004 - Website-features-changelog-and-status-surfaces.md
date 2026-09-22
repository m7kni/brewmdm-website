---
id: BMW-0004
title: 'Website: features, changelog and status surfaces'
status: To Do
assignee: []
created_date: '2026-08-24 18:48'
updated_date: '2026-09-22 20:54'
labels:
  - website
milestone: m-0
dependencies: []
priority: medium
type: feature
ordinal: 4000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The site is a landing page, about, contact, privacy and a signup flow - no features page detailing what the product actually does, no changelog, no status page, and no link target for public docs. For a security-adjacent product these are trust artifacts as much as marketing. Add: a features page built from the real capability set (fleet inventory, signed policy, offline enforcement, vulnerability intelligence, self-service, rings, notifications, SCIM/SSO, audit); a dated changelog surface ready to receive release notes at stable per-release URLs; a status page (external monitor with a couple of real components is enough) linked from the footer; and navigation slots for the public docs once they exist. Also fix the README's claim that the site has no privacy policy - docs/privacy.md exists and is linked site-wide.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 A features page describes the shipped capability set without naming competing products
- [ ] #2 A changelog surface exists with stable per-entry URLs
- [ ] #3 A status page reachable from the site reports real component health
- [ ] #4 The README contradiction about the privacy policy is fixed
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 pnpm typecheck && pnpm test && pnpm build
- [ ] #2 read the wrangler dry-run output: unknown observability keys are a warning and still exit 0
<!-- DOD:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Wave139 FQ2 landed 9874ca86 with Build and Deploy green, adding features, stable changelog entry and status/README surfaces. AC3 is unmet: docs/status.md explicitly states no public monitoring feed and lists both components as No monitor published. Do not finalize until status reports real component health with live evidence.
<!-- SECTION:NOTES:END -->
