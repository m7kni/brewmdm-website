---
id: BMW-0001
title: >-
  Restore the site deploy: the OpenBao credential host does not resolve from the
  runner
status: Done
assignee:
  - '@codex'
created_date: '2026-08-14 16:23'
updated_date: '2026-08-24 09:43'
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
- [x] #1 Root cause named with evidence: credential host down, runner DNS/tailnet loss, or a changed service name — not a guess.
- [x] #2 A push to main produces a Deploy site run that completes successfully end to end.
- [x] #3 The resolution step emits a diagnostic naming the unresolved host instead of exiting mute; the existing guard is proven reachable, since set -e plus pipefail currently kills the script on getent's exit 2 before it runs.
- [x] #4 If the diagnostic fix lands in rknightion/.github's bao-secret action, its other consumers are enumerated and the change is dispatched from a real consumer, because a reusable action proves nothing from its own repository.
- [x] #5 If the cause turns out to be transient infrastructure, that is stated explicitly along with what would make it recur, rather than closing on a green run alone.
<!-- AC:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Wave 63: make the shared bao-secret unresolved-host guard reachable without changing resolution semantics; enumerate all consumers; update the real website consumer to the landed shared-action SHA; dispatch Deploy site and verify the host-naming diagnostic through a controlled unresolved input, then restore/prove the normal green path.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
2026-08-19 (assistant, wave 47 preflight): the root cause is known and lives in another tracker - rkps-awsinfra EKS-0053, Done. Argo selfHeal plus ServerSideApply reverted the Tailscale operator's rewrite of spec.externalName back to the committed placeholder on every reconcile, reporting Synced because the placeholder matched git; RespectIgnoreDifferences was absent. The Argo fix alone was not sufficient - the backed-off operator needed a rollout restart. Same fault as environments BME-0008; this repo's deploy.yml is one of the three affected workflows.

AC #2 is satisfied by live evidence: 'Deploy site' succeeded on 1899b9e (2026-08-18 19:38 UTC) and again on head 67c6800 (22:01 UTC), both main pushes reaching the OpenBao step, so the path is fixed and staying green rather than passing once.

AC #1 is therefore answerable with that citation. AC #5 is answerable now: the cause was not transient infra, it was a persistent Argo/operator conflict, and it recurs if any future Argo Application onboards a Service the operator also field-manages without the same ignoreDifferences plus RespectIgnoreDifferences pairing.

AC #3 and AC #4 remain genuinely out of this repository's write scope: they land in rknightion/.github's bao-secret composite action, and AC #4 requires dispatching from a real consumer because a reusable action proves nothing from its own repository.

Wave 47 live verification (2026-08-19): full SHA 1899b9eff232908002c323c4534378cf70bc93c5 has Deploy site run 32177709259 completed/success on push; full SHA 67c68003bf7a13c774f3b7ef07225581d7f017c2 has Deploy site run 32190757580 completed/success on push. Root cause remains rkps-awsinfra EKS-0053: Argo selfHeal plus ServerSideApply repeatedly restored the operator-managed ExternalName placeholder; the fix required ignoreDifferences plus RespectIgnoreDifferences and an operator rollout restart. This was persistent, not transient, and recurs if another operator-managed Service is onboarded without both Argo protections.

2026-08-24 (assistant, wave 62 read-out): unparked. AC1/AC2/AC5 are checked and the root cause is settled in rkps-awsinfra EKS-0053; the live remainder is AC3 and AC4 only - harden the bao-secret resolution diagnostic in rknightion/.github and prove it from a real consumer. Deploy site is currently green (run at fee74509, 2026-08-23), so this is no longer a broken publish path, it is an unreachable-guard defect in a shared action.

Wave 63: shared bao-secret action f2c547ab3f199be26bd439664edaa16cd72450d1 makes the unresolved-host guard reachable without changing successful resolution. CodeRabbit returned zero findings; actionlint, shellcheck, bash syntax, deterministic unresolved/success harnesses, and shared-action CI run 32711411013 passed. Fourteen call sites across twelve repositories were enumerated. Real consumer negative run 32711550733 failed closed with 'could not resolve unresolved-openbao.invalid' and exit 1; the restored website head b3a5bf3b309fe95910968026d6d59ddf3c2d321f then completed Deploy site successfully in run 32711701574.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Wave 47 reconciliation: ACs 1, 2 and 5 are proven by EKS-0053 and two successful real main-push deploys at 1899b9e and 67c6800. Parked with ACs 3 and 4 open. Resume boundary: rknightion/.github must harden bao-secret so getent failure reaches a host-naming diagnostic, enumerate every consumer, then dispatch and prove the changed shared action from a real consumer. That repository is outside this wave write authority.

Done in shared action f2c547ab3f199be26bd439664edaa16cd72450d1 and website head b3a5bf3b309fe95910968026d6d59ddf3c2d321f. Real consumer run 32711550733 proved the host-naming failure; restored run 32711701574 proved the normal end-to-end deploy.
<!-- SECTION:FINAL_SUMMARY:END -->
