# BrewMDM website

Public site: a Zensical build plus a Cloudflare Worker in `worker/`.

Loops: the protocol lives in `~/repos/agent-docs/sources/loop/`; this repository's loop facts are in `LOOP.md`.

**Never name a competing product** in code, comments, commits, docs, tests, fixtures, tasks or UI prose. A vendor BrewMDM integrates with is named plainly. The full constraint list is in `brewmdm-control-plane/AGENTS.md`.

## Task interface

- `just check` is the full gate and exactly what CI enforces; it must pass before you commit. Its
  `build` step is `wrangler deploy --dry-run`: read the output, because unknown `observability` keys
  only warn and exit 0.
- Run `just` with stdin from /dev/null. `[confirm]` recipes are destructive: ask first, never pass
  `--yes` or `JUST_YES=1`.

## Publishing

- Every push to `main` deploys (`deploy.yml`: build, remote D1 migrations, Worker deploy). Push
  normally. Only `docs/` (with its explicit `nav`) is published.
- A deploy failure is usually the tailnet-only OpenBao host being unreachable. `Build site` green
  with `Deploy site` red means nothing was republished.
- Running `npm run deploy` or `wrangler deploy` by hand is Rob's. Runtime secrets are set out of
  band, never committed or put in argv; CI deploys code and `wrangler.toml` only.
- `persist = false` in `wrangler.toml` is deliberate (Grafana is the only log consumer). Keep the
  observability wiring.

## security.txt is zone config

On all five m7kni sites `/.well-known/security.txt` comes from Cloudflare Security Center's managed security.txt
(`/zones/{zone_id}/security-center/securitytxt`; `PUT` replaces the whole document, so resend every field; contact
`security@m7kni.com`). **Never add a `docs/.well-known/` copy**: two layers give inconsistent answers.

Anything else that must land in `site/` outside Zensical's output:

- Zensical silently skips dot-directories. A fix must run after the build, because `--clean` wipes
  `site/` first.
- `test_zensical_build_generates_every_page_the_worker_redirects_to` deletes and rebuilds `site/`, so
  assert by running the producing step, not by inspecting the directory.

## Tracking work

Work is tracked in this repository's GitHub issues. An issue's body is its contract: the outcome and
an `Acceptance criteria` list of `- [ ] ACn` lines.

- A pull request body says, on a line of its own, `Closes #N` with the `Acceptance evidence` table
  from `.github/pull_request_template.md` (one row per AC of each closed issue), `Refs #N` when it
  only relates to an issue, or `Task: none, <reason>` when there is no issue. The `ac-evidence`
  job in `ci.yml` checks every pull request, and `ci-success` covers it.
- A pull request that changes `.github/workflows/` or `.github/actions/` carries no closing keyword:
  `Task: none, <reason>`, optionally beside `Refs #N`.
- Contributors never need the project board or the tracker tooling.
- Board ids from before the move (`BMW-0004`) stay valid wherever code, commits or docs cite them.
  `just issue <ID>` prints the issue each one became; `.github/tracker/id-map.json` is the map.
- Older GitHub issues keep their numbers; the Renovate Dependency Dashboard (#5) stays open. Never
  delete an issue.
- Issue bodies and comments carry no email addresses, handles, account or zone IDs, tokens, device
  names or addresses. Write the shape, not the instance.
