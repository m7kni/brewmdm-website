---
id: BMW-0002
title: Adopt Biome as the TypeScript linter
status: Done
assignee:
  - '@codex'
created_date: '2026-08-18 22:01'
updated_date: '2026-08-19 00:37'
labels: []
dependencies: []
references:
  - 'https://github.com/m7kni/coderabbit/blob/main/.coderabbit.yaml'
priority: high
ordinal: 2000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
This repo ships no TypeScript linter config at all — no biome.json, no eslint.config.js. The m7kni CodeRabbit org baseline (m7kni/coderabbit) mutes eslint and oxc org-wide on the stated grounds that m7kni TypeScript is Biome, so review currently applies no TS linter here whatsoever. Standardising on Biome is the org direction; adopting it closes the gap rather than re-enabling a linter this repo does not use.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 biome.json exists at the repo root and matches the conventions in m7kni/brewmdm-protocol and m7kni/control-plane-ts, the two repos already on Biome
- [x] #2 A Biome lint script is wired into package.json and runs clean on the current tree
- [x] #3 Biome lint runs in CI and fails the build on a violation
- [x] #4 The repo's Definition of Done gate is updated if the lint step is not already covered by it
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 read the wrangler dry-run output: unknown observability keys are a warning and still exit 0
- [x] #2 npm run lint && npm run typecheck && npm test && npm run build
<!-- DOD:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
Wave 47 execution plan (2026-08-19):
1. Compare the existing Biome conventions in the named repositories and adopt the smallest compatible root configuration.
2. Add the pinned package dependency and package.json lint script, then apply only the formatting or lint corrections required for the current site tree.
3. Wire the lint command into the existing CI workflow with every third-party action remaining commit-SHA pinned.
4. Run Biome lint plus the repository Definition of Done commands and inspect the Wrangler dry-run warning/exit behavior.
5. Return the exact diff and validation to root for review, commit, push, exact-SHA CI, and tracker finalization.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Wave 47 correction: package-lock.json, npm ci in CI, and the package scripts establish npm as this repository package manager. The task inherited a pnpm DoD string that caused pnpm 11 to synthesize untracked lock/workspace files and fail on ignored build scripts. Those generated files were removed; the DoD was corrected through Backlog CLI to the actual npm gate. Local npm ci plus lint, typecheck, 31 tests, and Wrangler dry-run all passed; Wrangler 4.120.0 emitted no unknown-observability warning. CodeRabbit used the m7kni plan and completed with one unrelated minor tracker-wording suggestion, dismissed because tracker Markdown is CLI-owned and the recorded status/conclusion is unambiguous. Exact-head proof: Build site run 32201634747 and Deploy site run 32201634732 both completed successfully at full SHA 42950a888c9de6ae9855e598256ee2a34fd38e5f, which contains product commit 89020a8d7f6712b0e132e37fd5718339e24d940c.
<!-- SECTION:NOTES:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Wave 47 landed Biome 2.5.6 at product SHA 89020a8d7f6712b0e132e37fd5718339e24d940c and proved it at containing exact head 42950a888c9de6ae9855e598256ee2a34fd38e5f: Build site 32201634747 and Deploy site 32201634732 both completed successfully. The npm gate passed locally with 31 tests and a clean Wrangler dry-run; CI now runs npm run lint. The repository gate now names npm, correcting the stale pnpm task wording.
<!-- SECTION:FINAL_SUMMARY:END -->
