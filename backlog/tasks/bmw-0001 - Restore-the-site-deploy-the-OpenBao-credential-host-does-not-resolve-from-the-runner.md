---
id: BMW-0001
title: >-
  Restore the site deploy: the OpenBao credential host does not resolve from the
  runner
status: To Do
assignee: []
created_date: '2026-08-14 16:23'
labels:
  - ci
  - ops
dependencies: []
references:
  - .github/workflows/deploy.yml
ordinal: 1000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
The `Deploy site` workflow has failed on every push since 2026-08-14. `Build site` passes, so **the live site is not being republished and its content is unchanged** — this is a broken publish path, not a broken site.

## Symptom

The `Read the deploy credential from OpenBao` step fails in its `Work out how to reach OpenBao` sub-step with **exit code 2** and **no error message at all**. Observed on runs `31817343355` (`4c9e1a4`) and the following run on `cb6702d`, both on the `arc-arm64` runner.

## Why there is no diagnostic, which is the part worth fixing

The step resolves the credential host with, in substance:

```sh
set -euo pipefail
ip=$(getent hosts "$RESOLVE_VIA" | head -1 | awk "{print \$1}")
[ -n "$ip" ] || { echo "::error::could not resolve ${RESOLVE_VIA}"; exit 1; }
```

`getent hosts` exits **2** when the name has no entry. Under `set -o pipefail` the pipeline inherits that 2, and under `set -e` the failing assignment terminates the script — **before** the `[ -n "$ip" ]` guard can run. So the friendly `::error::could not resolve` line is unreachable by construction, and the observed exit code 2 is `getent`\s own, not the guard's 1.

That is the same defect class this org has hit before: a fail-closed path that is correct to fail but silent about why, so the failure is indistinguishable from an unrelated one.

## Ownership boundary — half of this is not in this repository

The resolution logic lives in the **shared composite action** `rknightion/.github/.github/actions/bao-secret`, pinned at `0104f5892b5ad5414c98bfdc213430dce083ad80`. Hardening the diagnostic is a change to that repository, not this one, and it lands in every consumer at once. What this repository owns is `.github/workflows/deploy.yml` and the inputs it passes: `role: brewmdm-website`, `path: brewmdm/website`, and the `resolve-via` cluster-internal service name.

## Not yet established

Whether the credential host is down, whether the runner lost tailnet or cluster DNS, or whether the service name changed. `Deploy site` last succeeded on 2026-08-12 (`d4cb9ef`) and the next push was 2026-08-14, so the change happened somewhere in that window and nothing in this repository touched `.github/workflows/` in it. Secret-store custody and host access are Rob-owned; do not attempt to work around the credential path, mint a token, or move the secret into repository secrets — that is the arrangement this design exists to avoid.

Migrated context: `docs/history/` does not cover this — the website repository never had GitHub issues.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [ ] #1 Root cause named with evidence: credential host down, runner DNS/tailnet loss, or a changed service name — not a guess.
- [ ] #2 A push to main produces a Deploy site run that completes successfully end to end.
- [ ] #3 The resolution step emits a diagnostic naming the unresolved host instead of exiting mute; the existing guard is proven reachable, since set -e plus pipefail currently kills the script on getent's exit 2 before it runs.
- [ ] #4 If the diagnostic fix lands in rknightion/.github's bao-secret action, its other consumers are enumerated and the change is dispatched from a real consumer, because a reusable action proves nothing from its own repository.
- [ ] #5 If the cause turns out to be transient infrastructure, that is stated explicitly along with what would make it recur, rather than closing on a green run alone.
<!-- AC:END -->
