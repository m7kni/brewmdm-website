---
id: BMW-0007
title: Gate public self-host availability copy on the packaged release
status: To Do
assignee: []
created_date: '2026-08-30 13:56'
labels:
  - website
  - distribution
dependencies: []
priority: high
type: docs
ordinal: 7000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Size S. Keep the pre-release and no-download qualification visible until the packaged self-host distribution acceptance gate is green; then link the versioned public artifacts and limitations.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 The self-host claim links the public bundle, supported platforms, sizing statement, image provenance, operator runbooks and limitations
- [ ] #2 A content check prevents installable-release copy without those versioned targets
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 just check
- [ ] #2 read the wrangler dry-run output: unknown observability keys are a warning and still exit 0
<!-- DOD:END -->
