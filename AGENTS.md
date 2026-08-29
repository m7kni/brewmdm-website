# BrewMDM website

Public site. Zensical docs build plus a Cloudflare Worker in `worker/`.

The campaign model, standing constraints and wave procedures are the two board documents:
`backlog doc list --plain`.

## Gate

`just check`. `check`'s `build` step is `wrangler deploy --dry-run`, so it validates the Worker
config as well as the bundle — read its output rather than trusting the exit code, because
unknown keys under `observability` are a **warning** and still exit 0.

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

## security.txt is zone config — do not put it in `docs/`

All five m7kni sites serve `/.well-known/security.txt` from **Cloudflare Security Center's managed
security.txt**, `GET|PUT|DELETE /zones/{zone_id}/security-center/securitytxt`. Nothing in this repo
produces it and nothing here tests it. `PUT` replaces the whole document, so resend every field.
Contact is `security@m7kni.com` fleet-wide.

A `docs/.well-known/` copy plus a post-build script existed for a few hours on 2026-08-20 and was
removed when the fleet standardised on the edge feature. **Both layers at once produce an
inconsistent answer, not a redundant one** — measured on trustheader.app with the two carrying
different `Expires` values: the first request returned the asset and every later one returned the
edge copy.

Two findings from that attempt are worth keeping, because they will bite anything else that needs a
file in `site/` that Zensical does not put there:

- **Zensical silently skips dot-directories.** `docs/.well-known/` is never copied into `site/`, the
  build exits 0, and the only symptom is a 404 on a path nothing links to. Verified against Zensical
  0.0.46 on 2026-08-20. Anything that fixes this must run **after** the build — `--clean` wipes
  `site/` first, so running it earlier is a no-op that looks like it worked.
- **`test_zensical_build_generates_every_page_the_worker_redirects_to` rmtree's and rebuilds
  `site/`.** Any test asserting on a build artifact another step produced will pass or fail on test
  *order*. Assert by running the producing step, not by inspecting the directory.

## Worker observability is already wired — do not remove it

`wrangler.toml` exports logs and traces to the account-level `grafana-logs` and `grafana-traces`
destinations with `persist = false`. Telemetry that stops at the Cloudflare dashboard is invisible to
every dashboard and alert that exists, and dashboard retention is days. `persist = false` is
deliberate: Grafana is the only consumer, and dashboard storage bills separately.

## Pushing to `main` publishes, and that is intended

`.github/workflows/deploy.yml` runs on every push to `main` — it builds the site, applies D1
migrations against the remote database and deploys the Worker. Continuous publication is the design;
push normally.

The site is built by Zensical from `docs_dir = "docs"` with an explicit `nav`, so nothing outside
`docs/` is published — `backlog/`, `docs/history/` and the agent instructions are not part of the
site.

**The deploy depends on the tailnet-only secret store, and that is where it fails.** The credential
step resolves the OpenBao host and exits non-zero when it cannot, so a deploy failure is usually that
host being unreachable rather than anything wrong with the commit — observed 2026-08-14. The build
step runs first and independently, so `Build site` green with `Deploy site` red means the site was
**not** republished and the live content is unchanged. Check the failing step before assuming the
change broke something.

Running `pnpm deploy` or `wrangler deploy` by hand remains Rob-owned. CI deploys code and
`wrangler.toml` only; runtime secrets are set out of band and are never committed, pasted or placed
in argv.

<!-- BACKLOG.MD GUIDELINES START -->
<!-- backlog.md-instructions-version: 1.50.1 -->
<CRITICAL_INSTRUCTION>

## Backlog.md Workflow

This project uses Backlog.md for task and project management.

**For every user request in this project, run `backlog instructions overview` before answering or taking action.**

Use the overview to decide whether to search, read, create, or update Backlog tasks.

Before task lifecycle actions, read the matching detailed guide:
- `backlog instructions task-creation` before creating or splitting tasks
- `backlog instructions task-execution` before planning, changing status or assignee, adding a plan or implementation notes, or implementing task work
- `backlog instructions task-finalization` before checking acceptance criteria, writing final summaries, or moving tasks to terminal statuses

Use `backlog <command> --help` before running unfamiliar commands. Help shows options, fields, and examples.

Do not edit Backlog task, draft, document, decision, or milestone markdown files directly. Use the `backlog` CLI so metadata, relationships, and history stay consistent.

</CRITICAL_INSTRUCTION>
<!-- BACKLOG.MD GUIDELINES END -->
