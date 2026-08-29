---
id: BMW-0006
title: Migrate the repo task surface to just and retire Makefiles and ad-hoc scripts
status: Done
assignee: []
created_date: '2026-08-28 19:33'
updated_date: '2026-08-29 14:47'
labels:
  - 'wave:2-fleet'
dependencies: []
priority: medium
type: chore
ordinal: 6000
---

## Description

<!-- SECTION:DESCRIPTION:BEGIN -->
# Migrate the repo task surface to `just`

## 1. Outcome

`brewmdm-website` has one top-level `justfile` implementing the fleet's seven mandatory recipes plus
repo-specific `build`, `gen`, `run` and `docs-serve` recipes. `just check` is the exact local
equivalent of the `Build site` CI job in `.github/workflows/ci.yml`. There is no Makefile (none exist
today). Both Python helper scripts (`scripts/finalize_sitemap.py`,
`scripts/generate_markdown_module.py`) survive as files — they are real programs, not orchestration —
and are reachable only through `just` recipes, never typed directly. `ci.yml` and `deploy.yml` call
`just <recipe>` instead of inlining `npm`/`zensical`/`python` commands. `AGENTS.md`, `README.md` and
`backlog/config.yml` point at `just` instead of raw `npm run` / `uv pip install` invocations.

This repo has two independently-versioned toolchains that both need wiring into `just`: Node (npm,
biome, tsc, vitest, wrangler) and Python (uv, zensical). `uv.lock` already exists — `setup` and every
Python-touching recipe body go through `uv run` / `uv sync`, never bare `python3`/`zensical`, so a
recipe works identically whether or not the developer has activated `.venv` by hand. `uv run` auto-
syncs the environment from `uv.lock` on demand, so CI does not strictly need a separate sync step, but
`setup` still runs `uv sync --frozen` explicitly to satisfy the mandatory contract ("idempotent, safe
on an already-set-up checkout").

## 2. The complete justfile

Drop this in as `justfile` at the repo root, adjust nothing else needed to make it work as written
(all commands below were read from this repo's real `package.json`, `pyproject.toml`,
`.github/workflows/ci.yml`, `.github/workflows/deploy.yml`, `AGENTS.md` and `README.md`).

```just
set shell := ["bash", "-euo", "pipefail", "-c"]

# show the task surface
default:
    @just --list

# install Node and Python toolchains into the repo-local environment
setup:
    npm ci
    uv sync --frozen

# format Worker and site source in place
[group('dev')]
fmt:
    npx biome format --write .

# verify formatting without changing files
[group('check')]
[no-exit-message]
fmt-check:
    npx biome format .
    just --fmt --check

# static analysis on the Worker and site scripts
[group('check')]
[no-exit-message]
lint:
    npm run lint

# typecheck the Worker source and its tests
[group('check')]
[no-exit-message]
typecheck:
    npm run typecheck

# run the Worker test suite (vitest, against real D1) and the Python site-contract suite
[group('check')]
[no-exit-message]
test filter="":
    npm test -- {{ filter }}
    uv run python -m unittest discover -s tests -v

# build the Zensical static site into site/ and finalize its sitemap
[group('build')]
site:
    uv run zensical build --clean -f zensical.toml
    uv run python3 scripts/finalize_sitemap.py

# dry-run the Worker bundle; a wrangler warning on unknown observability keys is not fatal, read it
[group('build')]
[no-exit-message]
build: site
    npm run build

# the full PR gate -- exactly what CI enforces, in CI's own step order
[group('check')]
check: fmt-check lint typecheck build test

# regenerate committed generated files: the Markdown twin and Worker environment types
[group('gen')]
gen:
    npm run gen:markdown
    npm run types

# serve the Worker + built site locally with live D1 (long-running)
[group('dev')]
run:
    npx wrangler dev

# serve just the Zensical docs with live reload, no Worker (long-running)
[group('dev')]
docs-serve:
    uv run zensical serve

# apply D1 migrations against the LOCAL store
[group('dev')]
migrate-local:
    npx wrangler d1 migrations apply brewmdm-website-subscribers --local

# remove build output and caches that setup/build can reproduce
[group('dev')]
[confirm('remove site/, .wrangler/tmp and .cache -- re-run just setup or just site after?')]
clean:
    rm -rf site .wrangler/tmp .cache
```

Notes baked into the file above, do not re-derive them:

- `test`'s `filter` param is forwarded to `npm test -- {{ filter }}` (vitest's own filter syntax).
  The Python suite (`unittest discover`) has no per-test filter wired here — `unittest`'s own `-k` flag
  could be added later if needed, out of scope for this migration.
- `build` depends on `site` because `npm run build` is `wrangler deploy --dry-run`, which resolves
  `assets.directory` and fails on a clean checkout if `site/` does not exist yet (this is explicitly
  called out in `ci.yml`'s existing comment on the "Build site" step — read it before changing this).
- `check`'s dependency order is `fmt-check lint typecheck build test`, matching `ci.yml`'s existing
  step order (lint, test, typecheck, build-site, build-worker, python-verify) as closely as the new
  recipes allow, with `fmt-check` added first since nothing currently gates on formatting and this is
  a genuine, deliberate new gate this migration introduces.
- `gen` is not gated by a `gen-check` recipe. `worker/markdown.generated.ts` already has a drift
  assertion inside `tests/test_site_contract.py` (it imports `generate_markdown_module` and asserts
  the committed file matches `generate()`'s output, with message `"worker/markdown.generated.ts is
  stale -- run `npm run gen:markdown`"`) — that assertion runs as part of `just test`, so `just check`
  already catches drift on that file. `worker-configuration.d.ts` (the `wrangler types` output) has
  **no** drift check anywhere today; this migration does not add one — flagged under Traps below.

## 3. Makefile disposition

No `Makefile` or `GNUmakefile` exists anywhere in this repository (verified: `find . -iname Makefile
-o -iname GNUmakefile` returns nothing outside `node_modules/`). No table entries, no `git rm` needed
for this section — do not create a Makefile as part of this task.

## 4. Script disposition

| Script | Verdict | Replacement | Why |
|---|---|---|---|
| `scripts/finalize_sitemap.py` | KEEP | `just site` runs `uv run python3 scripts/finalize_sitemap.py` as its second line | Real program: an `HTMLParser` subclass, XML tree editing via `xml.etree.ElementTree`, `subprocess` calls to `git log`, non-trivial control flow (conditional removal of noindex URLs, per-URL `lastmod` lookup). §6 KEEP bar. |
| `scripts/generate_markdown_module.py` | KEEP | `just gen` runs `npm run gen:markdown`, whose package.json body already is `python3 scripts/generate_markdown_module.py` | 180-line program: an `HTMLParser` subclass, a `PAGES` dict-driven dispatch between two rendering strategies, regex-based front-matter stripping, is directly imported (`import generate_markdown_module`) by `tests/test_site_contract.py` as a library, not just invoked as a CLI. Not a thin wrapper — §6 KEEP bar, and it fails the "would this still need to exist" test emphatically (it's imported as a module elsewhere in the test suite, so it cannot be inlined into a recipe at all). |

No shell scripts (`*.sh`, `*.bash`, `*.zsh`, `*.ps1`) are tracked by git in this repository —
`git ls-files | grep -E '\.(sh|bash|zsh|ps1)$'` returns nothing. There is nothing to ABSORB.

## 5. CI changes

### `.github/workflows/ci.yml`

Current steps (job `build`, `runs-on: arc-arm64`):

```yaml
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7
      - uses: actions/setup-python@5fda3b95a4ea91299a34e894583c3862153e4b97 # v7.0.0
        with:
          python-version: "3.14"
      - uses: actions/setup-node@820762786026740c76f36085b0efc47a31fe5020 # v7.0.0
        with:
          node-version: "24"
          cache: npm

      - name: Install Zensical
        run: python -m pip install .
      - name: Install Worker toolchain
        run: npm ci
      - name: Lint the Worker and site scripts
        run: npm run lint

      - name: Test the Worker
        run: npm test
      - name: Typecheck the Worker
        run: npm run typecheck
      - name: Build site
        run: |
          zensical build --clean -f zensical.toml
          python3 scripts/finalize_sitemap.py

      - name: Build the Worker
        run: npm run build

      - name: Verify source and build
        run: python -m unittest discover -s tests -v
```

Replace with:

```yaml
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7
      - uses: actions/setup-python@5fda3b95a4ea91299a34e894583c3862153e4b97 # v7.0.0
        with:
          python-version: "3.14"
      - uses: actions/setup-node@820762786026740c76f36085b0efc47a31fe5020 # v7.0.0
        with:
          node-version: "24"
          cache: npm
      - uses: extractions/setup-just@<PIN_THIS_SHA> # v4
        with:
          just-version: '1.58.0'
      - uses: astral-sh/setup-uv@<PIN_THIS_SHA> # vN
        with:
          enable-cache: true

      - name: Install dependencies
        run: just setup

      - name: Run the gate
        run: just check
```

The single `Run the gate` step reproduces, in order, `fmt-check` (new), `lint`, `typecheck`, `site`
build, `build` (wrangler dry-run), `test` (vitest + python unittest) — a strict superset of what the
six original steps did, plus formatting enforcement that did not exist before. Nothing else in this
file changes: `permissions: { contents: read }`, the `on:` triggers, and `runs-on: arc-arm64` are
untouched. This workflow has no `ci-success` aggregator job (it is a single `build` job) — do not
invent one.

### `.github/workflows/deploy.yml`

Current relevant steps:

```yaml
      - name: Set up Python
        uses: actions/setup-python@5fda3b95a4ea91299a34e894583c3862153e4b97 # v7
        with:
          python-version: "3.14"

      - name: Install Zensical
        run: python -m pip install .

      - name: Build site
        run: |
          zensical build --clean -f zensical.toml
          python3 scripts/finalize_sitemap.py

      - name: Set up Node.js
        uses: actions/setup-node@820762786026740c76f36085b0efc47a31fe5020 # v7.0.0
        with:
          node-version: "24"
```

Replace with:

```yaml
      - name: Set up Python
        uses: actions/setup-python@5fda3b95a4ea91299a34e894583c3862153e4b97 # v7
        with:
          python-version: "3.14"

      - uses: extractions/setup-just@<PIN_THIS_SHA> # v4
        with:
          just-version: '1.58.0'
      - uses: astral-sh/setup-uv@<PIN_THIS_SHA> # vN
        with:
          enable-cache: true

      - name: Build site
        run: just site

      - name: Set up Node.js
        uses: actions/setup-node@820762786026740c76f36085b0efc47a31fe5020 # v7.0.0
        with:
          node-version: "24"
```

`just site` runs `uv run zensical build ...`, and `uv run` auto-syncs `.venv` from `uv.lock` on
demand — the separate `Install Zensical` / `python -m pip install .` step is no longer needed and is
deleted. Everything after this block is untouched: `concurrency: { group: production-deploy,
cancel-in-progress: true }`, the `id-token: write` permission and its comment, the `bao-secret` action
call (role, path, `join-tailnet`, `resolve-via` — do not touch, it is OpenBao-broker auth per
`[[release-please-pat]]`-adjacent `[[docs-sync-pat]]`-style custody, unrelated to this migration), and
both `cloudflare/wrangler-action` steps (D1 migration apply, deploy) — these stay `uses:` calls, never
convert to `run: just`, per §8 FROZEN.

### `.github/workflows/openbao-probe.yml`

**Do not touch.** It has no build/test/lint/format/generate/validate logic — it is a manual-dispatch
infrastructure probe (OIDC → Tailscale WIF → OpenBao KV read, plus a negative-path policy check via
raw `curl`). Its `run:` blocks contain real branching/control-flow logic (§6 KEEP bar for scripts
applies to workflow steps too) and are already minimal shell, not orchestration. Leave it exactly as
is.

## 6. Docs and agent-contract changes

### `AGENTS.md` (imported into `CLAUDE.md` via `@AGENTS.md` — edit `AGENTS.md` only, never `CLAUDE.md`)

Current `## Gate` section:

```markdown
## Gate

`npm run lint && npm run typecheck && npm test && npm run build`. `build` is `wrangler deploy --dry-run`, so it validates
the Worker config as well as the bundle — read its output rather than trusting the exit code, because
unknown keys under `observability` are a **warning** and still exit 0.
```

Replace with:

```markdown
## Gate

`just check`. `check`'s `build` step is `wrangler deploy --dry-run`, so it validates the Worker
config as well as the bundle — read its output rather than trusting the exit code, because unknown
keys under `observability` are a **warning** and still exit 0.

## Task interface

This repo's task surface is a `justfile`. Discover it, don't guess it:

    just --list                        # human-readable
    just --dump --dump-format json     # machine-readable
    just --show <recipe>               # what a recipe actually runs

- `just check` is the full gate and is exactly what CI enforces. It must pass before you commit.
- Prefer `just <recipe>` over the underlying tool. If you are typing `pytest` or `vitest`, you want
  `just test`.
- Run `just` with stdin from /dev/null. Recipes marked `[confirm]` are destructive — stop and ask
  before running one; never pass `--yes` or `JUST_YES=1`.
- If a task you need does not exist, add a recipe with a `#` doc comment and a `[group(...)]` rather
  than running a bare command.
```

Insert the `## Task interface` section immediately after `## Gate`, before `## security.txt is zone
config -- do not put it in docs/`. Do **not** paste the recipe list anywhere in this file — it rots
the moment a recipe is added or renamed (§9 FROZEN).

### `README.md`

Line ~96, `## Local development`:

```
uv venv && uv pip install .
.venv/bin/zensical serve
```

becomes:

```
just setup
just docs-serve
```

Lines ~133-142, `## Verification`:

```
npm test            # Worker behaviour, against real D1 and the real migrations
npm run typecheck
npm run build       # wrangler dry-run; surfaces unknown observability keys
python -m unittest discover -s tests -v
```

`npm run types` regenerates `worker-configuration.d.ts` after any change to `wrangler.toml`.

becomes:

```
just check          # fmt-check, lint, typecheck, build, test -- everything CI enforces
```

`just gen` regenerates `worker-configuration.d.ts` (via `wrangler types`) and the Markdown twin
(`worker/markdown.generated.ts`) after any change to `wrangler.toml` or a negotiated page's source.

Line ~269, the manual deploy snippet under `## Deployment`:

```
uv pip install . && .venv/bin/zensical build --clean -f zensical.toml
npx wrangler d1 migrations apply brewmdm-website-subscribers --remote
npx wrangler deploy
```

becomes:

```
just site
npx wrangler d1 migrations apply brewmdm-website-subscribers --remote
npx wrangler deploy
```

(the D1-migrate and deploy lines are Rob-owned manual commands, not recipe candidates — they mutate
production directly and are explicitly called out in `AGENTS.md` as staying manual; do not wrap them
in a `[confirm]` recipe as part of this task, that is a separate decision).

Leave the "For the Worker, including the API" block (README ~line 89-98, `npm install`, `cp
.dev.vars.example .dev.vars`, `npx wrangler d1 migrations apply ... --local`, `npx wrangler dev`)
alone except: replace `npx wrangler d1 migrations apply brewmdm-website-subscribers --local` with
`just migrate-local` and `npx wrangler dev` with `just run`. `npm install` stays as a first-time
bootstrap hint or can become `just setup` — prefer `just setup` for consistency.

## 7. `backlog/config.yml`

Current:

```yaml
definition_of_done:
  - "pnpm typecheck && pnpm test && pnpm build"
  - "read the wrangler dry-run output: unknown observability keys are a warning and still exit 0"
```

Note: this already names the wrong package manager (`pnpm` — this repo uses `npm`, see
`package-lock.json` and every `npm run ...` in `package.json`/CI). This migration fixes that
incidentally.

New:

```yaml
definition_of_done:
  - "just check"
  - "read the wrangler dry-run output: unknown observability keys are a warning and still exit 0"
```

Apply via `backlog config` CLI editing (or whatever mechanism this repo's Backlog.md tooling exposes
for editing `config.yml` — check `backlog --help` for a config-set command before hand-editing; if
none exists, this file is explicitly one of the few Backlog.md files editable directly since it is
tool configuration, not a task/doc/decision record covered by the CLI-only rule in `AGENTS.md`'s
Backlog.md guidelines block).

## 8. Order of work

1. Add `justfile` at repo root (section 2), verbatim.
2. Locally run `just setup`, then `just --fmt --check` (fix the file if unformatted, `just` authors it
   with `just --fmt` applied first is fine), then `just check`. Fix any real failures the new
   `fmt-check` step surfaces (biome may have formatting complaints that were never checked before —
   run `just fmt` once to normalize, review the diff, commit it separately from the justfile if it
   touches many files).
3. Confirm `just --list` shows every public recipe with a doc comment and a group.
4. Update `.github/workflows/ci.yml` (section 5) and `.github/workflows/deploy.yml` (section 5).
   Resolve and pin the real SHAs for `extractions/setup-just` and `astral-sh/setup-uv` before merging
   — do not leave `<PIN_THIS_SHA>` placeholders in the committed workflow.
5. Push a branch / let CI run once with both old inline steps and new `just`-based steps coexisting
   if you want a belt-and-braces check, OR go straight to the replacement — this repo pushes straight
   to `main` (`[[git-push-bypass]]`, `m7kni` org) so there is no PR gate forcing a two-step rollout.
   Recommended: replace and push, watch the next `ci.yml` run on `main` go green before touching
   anything else.
6. Update `AGENTS.md`, `README.md`, `backlog/config.yml` (sections 6-7).
7. Nothing to delete — there is no Makefile and no ABSORB-classified script. Skip any "delete last"
   step for those. If `just fmt` step 2 touched files, that commit should land before or with the
   justfile commit, not after.

## 9. Traps specific to this repo

- **`build` (wrangler dry-run) needs `site/` to exist first.** This is already explicit in `ci.yml`'s
  own comment ("The dry-run below resolves `assets.directory`, so site/ has to exist first"). The
  justfile's `build: site` dependency encodes this — do not drop that dependency when editing.
- **`site/` is gitignored** (`/site` in `.gitignore`) and **rebuilt from scratch by `just test`
  independently of `just site`** — `tests/test_site_contract.py`'s `build_site()` does its own
  `shutil.rmtree(ROOT / "site")` + `zensical build --clean` before every test run, memoized with
  `@lru_cache`. Running `just site` then `just test` rebuilds the site twice; this is correct and
  intentional (per the AGENTS.md note: "Any test asserting on a build artifact another step produced
  will pass or fail on test order. Assert by running the producing step, not by inspecting the
  directory.") — do not try to "optimize" this into a single build.
- **`worker-configuration.d.ts` has no drift gate.** `just gen`'s `npm run types` regenerates it but
  nothing in `check` verifies it is not stale (unlike `worker/markdown.generated.ts`, which
  `tests/test_site_contract.py` explicitly asserts on). This is a pre-existing gap, not introduced by
  this migration — do not silently add a `gen-check` recipe as part of this task; if Rob wants that
  gap closed it is a separate task.
- **Zensical silently skips dot-directories** (`docs/.well-known/` never lands in `site/`, exit 0, no
  error) — documented in `AGENTS.md`. Irrelevant to the migration itself, but if `just site`'s output
  is ever spot-checked against `docs/`, do not be surprised by this.
- **CI currently has no format-check step at all.** Adding `fmt-check` to `just check` is a genuine
  new gate this migration introduces (biome only lints today, never checks formatting in CI). Run
  `just fmt` once locally before wiring `fmt-check` into CI, or the very first `just check` in CI will
  fail on pre-existing formatting drift that nobody has ever been asked to fix.
- **`uv run` auto-syncs from `uv.lock` on demand** — every Python-touching recipe (`site`, `test`,
  `docs-serve`) works even if `just setup`'s `uv sync --frozen` step is skipped, because `uv run`
  syncs itself first. Do not remove `uv sync --frozen` from `setup` anyway — it is the fast/idempotent
  path an agent expects from the mandatory `setup` contract, and it fails loudly and immediately on a
  `uv.lock` that's out of sync with `pyproject.toml`, whereas a bare `uv run` failure is buried inside
  whatever recipe first happened to trigger the sync.
- **`test`'s `filter` param only reaches vitest** (`npm test -- {{ filter }}`), not the Python
  unittest suite. `unittest discover` has its own `-k` pattern flag if per-test filtering on the
  Python side is ever wanted — out of scope here, do not add it unasked.
- **`npx biome format .` (no `--write`) is the fmt-check contract** — confirm this repo's pinned biome
  version (`2.5.6`, see `devDependencies`) still treats bare `format` as check-mode-by-default before
  relying on it; Biome's CLI has changed default flag behaviour across major versions before. If it
  does not, use `npx biome format --write=false .` explicitly instead.
- **No `ci-success` aggregator job exists in `ci.yml`.** It is a single `build` job. Do not invent an
  aggregator as part of this migration — that would be scope creep unrelated to `just`.

## 10. Out of scope

- `.github/workflows/openbao-probe.yml` — GitHub-native infra probe, no build/test/lint logic, leave
  untouched (section 5).
- The two `cloudflare/wrangler-action@ebbaa1584979971c8614a24965b4405ff95890e0` steps in `deploy.yml`
  (D1 migration apply, Worker deploy) and the `rknightion/.github/.github/actions/bao-secret@...`
  step — these stay `uses:` calls, never `run: just ...`, per §8 FROZEN ("Never convert a `uses:` into
  a `run: just`").
- `renovate.json` (extends `local>m7kni/renovate-config`) and `.coderabbit.yaml` — unrelated tooling,
  do not touch.
- The manual `npx wrangler d1 migrations apply ... --remote` and `npx wrangler deploy` commands in
  README's Deployment section — Rob-owned, explicitly manual per `AGENTS.md` ("Running `pnpm deploy`
  or `wrangler deploy` by hand remains Rob-owned"), not recipe candidates.
- Closing the `worker-configuration.d.ts` drift-gate gap (Trap above) — pre-existing, separate task if
  wanted.
- `security.txt` / Cloudflare Security Center config — explicitly repo-external per `AGENTS.md`,
  nothing to migrate.
- Any change to `wrangler.toml`'s observability block (`grafana-logs`/`grafana-traces` export) — leave
  exactly as configured.
<!-- SECTION:DESCRIPTION:END -->

## Acceptance Criteria
<!-- AC:BEGIN -->
- [x] #1 A top-level justfile exists defining all seven mandatory recipes (default, setup, fmt, fmt-check, lint, test, check) plus build, gen, run and docs-serve
- [x] #2 just check passes locally and its recipe body (fmt-check lint typecheck build test) is exactly what ci.yml's gate job runs
- [x] #3 just --fmt --check passes and is part of fmt-check
- [x] #4 just --list shows a # doc comment and a [group(...)] for every public recipe
- [x] #5 No Makefile exists in the repo (verified none did before this task and none was introduced)
- [x] #6 scripts/finalize_sitemap.py and scripts/generate_markdown_module.py remain as files and are reachable only via just site and just gen respectively, never typed directly
- [x] #7 ci.yml and deploy.yml call just <recipe> for setup/lint/typecheck/test/build/site steps, keep every uses: step (checkout, setup-python, setup-node, bao-secret, wrangler-action) unconverted, and ci.yml's single build job still runs on every push/PR to main
- [x] #8 AGENTS.md's Gate section reads just check and includes the Task interface block from the fleet standard, with no pasted recipe list
- [x] #9 README.md's Local development, Verification and Deployment sections reference just setup / just docs-serve / just check / just site instead of raw npm/uv/python commands
- [x] #10 backlog/config.yml's definition_of_done names just check instead of the current pnpm-based line
<!-- AC:END -->

## Definition of Done
<!-- DOD:BEGIN -->
- [x] #1 read the wrangler dry-run output: unknown observability keys are a warning and still exit 0
- [x] #2 just check
<!-- DOD:END -->

## Implementation Plan

<!-- SECTION:PLAN:BEGIN -->
1. Add the top-level justfile with the mandatory and website-specific recipes, then normalize any newly enforced formatting.
2. Replace CI and deploy build/setup commands with the runner-appropriate just surface while preserving all existing uses-based deployment and secret steps.
3. Update the agent contract, README, and Backlog definition of done; search every retired command and script entry point.
4. Run format, dump, local gate, workflow checks, focused review if applicable, commit/push main, verify exact-head CI, then finalize BMW-0006 with evidence.
<!-- SECTION:PLAN:END -->

## Implementation Notes

<!-- SECTION:NOTES:BEGIN -->
Validated the formatted justfile, JSON dump, complete local gate, actionlint, and zizmor. The local gate passed with 60 Vitest tests and 41 Python contract tests; the Worker dry-run output was inspected. CodeRabbit found one pre-existing minor sitemap lastmod concern, left outside this migration scope.
<!-- SECTION:NOTES:END -->

## Comments

<!-- COMMENTS:BEGIN -->
author: campaign-ordering
created: 2026-08-29 09:18
---
## Fleet ordering — WAVE 2. Starts after the Wave 0 pilot (`sf2loki` / SFL-0073) and the Wave 1 hubs land.

Within Wave 2 the order is free — these repos do not depend on each other. Batching by language is worthwhile so one lane reuses its Makefile-to-recipe mapping across similar repos.

Do not start before the pilot reports. The standard may be amended off the back of it, and picking this up early risks coding against a superseded seam.

**Provisioning `just` in CI.** Which mechanism depends on the runner, and the two must not be mixed:

| Runner | Mechanism |
| --- | --- |
| `arc-arm64` (m7kni self-hosted) | `just` is **baked into the runner image** by `m7kni/ci-tools` (`runner-image/Dockerfile`, `ARG JUST_VERSION`). Do **not** add `extractions/setup-just`, and delete the step if this repo already has one — it installs a second `just` earlier on `PATH` and turns the image pin into a lie. |
| GitHub-hosted (all `rknightion` repos) | `extractions/setup-just`, SHA-pinned, with an explicit `just-version:`. |

Both sides currently sit on **1.58.0** and are Renovate-managed. `ci-tools`' `Tool version drift` workflow fails if the Dockerfile `ARG` and the published image ever disagree, and lists any repo still carrying a second pin.

**While you are in the workflow files, check the hub pin.** On 2026-08-29 Renovate was unfrozen for `rknightion/.github` in `m7kni/renovate-config` — it had been `enabled: false` on the mistaken belief that callers tracked `@main`, which froze the fleet across 19 different hub SHAs (v1.3.1 June → v1.9.7 August) so that no hub fix ever propagated. Bumps now arrive as one grouped, CI-gated, automerged PR per repo. **A `uses:` whose comment is not a real `# vX.Y.Z` still cannot be bumped** (it resolves to a digest-only update, which the fleet rules disable) — if you find one, repair the comment as part of this task.
---

author: campaign-ordering
created: 2026-08-29 10:43
---
## Standard amendment — `ci` is the sanctioned superset of `check` (RATIFIED)

This supersedes the frozen wording *"`check` is the complete local gate and reproduces every CI job that can run off a GitHub runner"*, which several lanes could not honour without making the pre-commit gate depend on a Docker daemon.

**The definitions now are:**

- **`check`** — everything that runs with **only the language toolchain installed**. This is the pre-commit gate. A leg that runs on a bare toolchain belongs here *however long it takes*.
- **`ci`** — `check` plus the legs CI gates that need a **Docker daemon, a service container, or cross-compilation**, and nothing else. Written as `ci: check <heavy legs>`.

**Every leg you put in `ci` must carry a comment naming which of those three it needs.** That comment is the guard: without it `ci` becomes the bin for anything slow or awkward, `check` quietly stops meaning much, and the fleet is back to a per-repo gate.

Eleven of the 42 lanes arrived at this shape independently before it was ratified, which is why it won.

**If this repo has no such legs, it has no `ci` recipe at all** and `check` is the whole gate. Do not add an empty one.
---
<!-- COMMENTS:END -->

## Final Summary

<!-- SECTION:FINAL_SUMMARY:BEGIN -->
Migrated the repository task surface to just, updated CI and deployment build steps, and refreshed the agent, README, and Backlog contracts. The pushed Build site workflow passed at the implementation commit.
<!-- SECTION:FINAL_SUMMARY:END -->
