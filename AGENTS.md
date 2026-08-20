# BrewMDM website

Public site. Zensical docs build plus a Cloudflare Worker in `worker/`.

The campaign model, standing constraints and wave procedures are the two board documents:
`backlog doc list --plain`.

## Gate

`npm run lint && npm run typecheck && npm test && npm run build`. `build` is `wrangler deploy --dry-run`, so it validates
the Worker config as well as the bundle — read its output rather than trusting the exit code, because
unknown keys under `observability` are a **warning** and still exit 0.

## Zensical silently skips dot-directories

`docs/.well-known/security.txt` is **never** copied into `site/` by `zensical build`. The build
exits 0 and the only symptom is a 404 on a path nothing links to. Verified against Zensical 0.0.46
on 2026-08-20.

`scripts/copy_well_known.py` is the fix and runs **after** the build in both `ci.yml` and
`deploy.yml` — after, because `--clean` wipes `site/` first, so running it earlier is a no-op that
looks like it worked. A contract test asserts the step is still wired into both workflows.

**`test_zensical_build_generates_every_page_the_worker_redirects_to` rmtree's and rebuilds `site/`
without re-running that copy**, so anything asserting on a leftover `site/.well-known/` passes or
fails on test *order*. Test the script by running it, not by inspecting the directory. CI is
unaffected: `deploy.yml` never runs this suite, so the copy made after its build survives to the
deploy step.

The `Contact` is the fleet's central `security@m7kni.com` — the address m7kni.io publishes in
preference to its own domain — written `mailto:security@m7kni.com` with **no space**. m7kni.com's
served copy has a space, which makes it a malformed URI under RFC 9116 that a parser may reject.
`Expires` is mandatory, and a lapsed file is worse than none because a researcher trusts a contact
nobody monitors; the test fails once it is within 90 days rather than after it has lapsed.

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
