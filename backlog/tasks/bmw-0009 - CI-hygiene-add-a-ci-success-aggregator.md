---
id: BMW-0009
title: 'CI hygiene: add a ci-success aggregator'
status: To Do
assignee: []
created_date: '2026-09-26 15:56'
labels: []
dependencies: []
priority: high
type: chore
ordinal: 9000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
Add a `ci-success` aggregator job so the fleet's gated `main` ruleset can require it: `if: always()`, `needs:` the jobs below, fail unless every needed result is success (or skipped where that is legitimate). Run it on pull_request and push to main. The aligner only applies the gated ruleset and allow_auto_merge once `ci-success` has reported on the default branch, so nothing breaks before this lands. Jobs: `build` in ci.yml. deploy.yml has no pull_request trigger and stays out.

Context: fleet CI hygiene, tracked centrally as GHC-0006 in rknightion/.github. The container-publish.yml buildx cache move to a GHCR registry cache happens there and arrives here through the normal Renovate bump; orphaned PR and tag caches are deleted by the n8n repo-settings aligner. Neither needs work in this repo.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 A ci-success check reports on PRs and main
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 just check
- [ ] #2 read the wrangler dry-run output: unknown observability keys are a warning and still exit 0
<!-- DOD:END -->
