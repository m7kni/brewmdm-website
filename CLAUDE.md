# BrewMDM website

Public site. Zensical docs build plus a Cloudflare Worker in `worker/`.

Parent guidance is in `../CLAUDE.md` — standing constraints and how waves run.

## Gate

`pnpm typecheck && pnpm test && pnpm build`. `build` is `wrangler deploy --dry-run`, so it validates
the Worker config as well as the bundle — read its output rather than trusting the exit code, because
unknown keys under `observability` are a **warning** and still exit 0.

## Worker observability is already wired — do not remove it

`wrangler.toml` exports logs and traces to the account-level `grafana-logs` and `grafana-traces`
destinations with `persist = false`. Telemetry that stops at the Cloudflare dashboard is invisible to
every dashboard and alert that exists, and dashboard retention is days. `persist = false` is
deliberate: Grafana is the only consumer, and dashboard storage bills separately.

## Pushing to `main` IS a production deploy

`.github/workflows/deploy.yml` runs on **every push to `main`** — it builds the site, applies D1
migrations against the remote database and deploys the Worker. There is no separate release step and
no approval gate.

So the rule is not "don't run `wrangler deploy`", it is **don't push unless you intend to publish**.
A commit touching only agent instructions still triggers the full deploy; it republishes identical
content, which is harmless but is not nothing — it runs migrations and consumes a deploy. Batch
incidental changes rather than pushing them one at a time, and never push a half-finished doc change
to "save it".

Running `pnpm deploy` or `wrangler deploy` by hand remains Rob-owned. CI deploys code and
`wrangler.toml` only; runtime secrets are set out of band and are never committed, pasted or placed
in argv.

The site is built by Zensical from `docs_dir = "docs"` with an explicit `nav`. Nothing outside
`docs/` is published — `backlog/` and the agent instructions are not part of the site.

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
