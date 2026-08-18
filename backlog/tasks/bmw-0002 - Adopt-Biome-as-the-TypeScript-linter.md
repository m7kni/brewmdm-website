---
id: BMW-0002
title: Adopt Biome as the TypeScript linter
status: To Do
assignee: []
created_date: '2026-08-18 22:01'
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
- [ ] #1 biome.json exists at the repo root and matches the conventions in m7kni/brewmdm-protocol and m7kni/control-plane-ts, the two repos already on Biome
- [ ] #2 A Biome lint script is wired into package.json and runs clean on the current tree
- [ ] #3 Biome lint runs in CI and fails the build on a violation
- [ ] #4 The repo's Definition of Done gate is updated if the lint step is not already covered by it
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [ ] #1 pnpm typecheck && pnpm test && pnpm build
- [ ] #2 read the wrangler dry-run output: unknown observability keys are a warning and still exit 0
<!-- DOD:END -->
