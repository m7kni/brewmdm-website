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
