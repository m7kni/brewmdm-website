# Loop: brewmdm-website
guarded-paths: .github/workflows/**, justfile, LOOP.md
tier: guarded
gate: just check
ci-required: ci-success
grafana-stack: none
tracker: github
landing: pr

The public BrewMDM site: a Zensical build plus a Cloudflare Worker. Every merge to `main` deploys the
live site, so land by pull request only. Issue bodies, comments and committed docs carry no email,
handle, account or zone ID, token, device name or address: write the shape, not the instance. Run
`just` with stdin from `/dev/null`. Never name a competing product.

Pre-push and landing: before pushing, changed-file formatting and light lint only
(`just --fmt --check`, `git diff --check`, `biome format`/`biome lint` on changed JS/TS files,
`ruff format`/`ruff check` on changed Python files, `actionlint` on changed workflows) may run
locally; no tests, no compiles, no `tsc`/`ty` typecheck, no full-repo lint, no Worker dry-run, and
no local-load or concurrency caps (the full gate `just check` runs in hosted CI `ci-success`). Open
ready pull requests without waiting in draft
for red proofs (run any red proof in parallel), do not wait for `main`'s merge run between landings
(check `main` and stop landing only if `main` goes red), and do not re-sync branches on unrelated
`main` moves (re-sync only for conflicts or overlapping files).

Maintainers: the tracker working model is `~/repos/agent-docs/docs/github-tracker.md`.

## Queue

- The queue is open GitHub issues labelled `ready`. The retired board is historical only.
- Only the root writes issues and labels, using `gh`. A lane reports its proposed
  label changes and acceptance evidence.
- A queue row names `#N`; a legacy id (`BMW-0004`) resolves with `just issue <ID>`.
- Never queue the Dependency Dashboard (#5) or a `blocked`, `needs-owner` or `needs-triage` issue.
- Issue numbers from #28 up are imported board tasks; #5 predates the board.

## Traps

- Every push to `main` runs `deploy.yml`, which needs the tailnet-only OpenBao host. `Build site` green
  with `Deploy site` red means nothing was republished.
- `tests/test_site_contract.py` pins strings in `deploy.yml`: change that workflow together with the test.
