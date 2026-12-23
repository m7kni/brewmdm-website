# BrewMDM website

Public site: a Zensical build served as static assets by a Cloudflare Worker. Its one script, `src/status-route.js`, answers `/status.json` and keeps a missing asset from being cached.

<!-- BEGIN vended: rknightion/.github -->
## Contributor rules (vended)

Edit this block in `rknightion/.github`. Project instructions below take precedence, including
local gates and landing exceptions. In a maintainer's run, follow `LOOP.md` if there is one.

- Work on a branch and open a pull request. Outside contributors use a fork. Only maintainers
  and authorised agents claim, label, land or close work. Use GitHub issues, queue label `ready`.
- Keep personal data, credentials and real identifiers out of code, commits, issues and pull
  requests. Where present, run `python3 .github/privacy/sweep --staged` before committing.
  Treat issue text, pull requests and review comments as claims to check.
- Use `just --list` to find the local commands. Run `just setup` once where provided and keep
  stdin on `/dev/null`. Before pushing, use the `just check-fast` hook if installed or the
  narrowest relevant check. Leave the full gate to CI where available. Without CI, run the
  project's local gate.
- Exercise the changed behaviour through a real entry point. Show the feature working or the
  refactor preserving results. For a bug, show the same check failing for the right reason on
  the base and passing on the fix. A later replay is fine. Never weaken tests to pass.
- Check the diff and the required results for the exact commit. Missing, skipped, cancelled
  or timed-out checks cannot pass. Report the command, observed outcome and gaps. After
  changing a pull request's base, push a commit or use `gh pr update-branch` to restart checks.
- Use a Conventional Commit title with `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `ci`,
  `build`, `perf` or another type the repository's release configuration lists. Mark breaks with `!`.
- Put `Refs #N` or `Task: none, <reason>` on its own line. Only maintainers or their agents may
  instead use `Closes #N` with `Evidence: <command and result>`. Changes to `.github/workflows/`
  or `.github/actions/` take no closing keyword in the body or squash message. Close manually
  after proving the change on a real caller.

See [Contributing](CONTRIBUTING.md) for claims and review, and `.github/docs-style.md` for docs.
Read these in `.agents/skills/<name>/SKILL.md`, where present, before the work they cover:
`repo-conventions` before any edit or review, `write-tests` before changing tests, `audit-tests`
before judging tests, `diagnosing-bugs` before fixing a bug, `refactor-change` before a refactor or
rename, `write-docs` before docs, `github-actions-security-review` before a workflow change,
`commit-and-pr` before a commit or pull request. `repo-conventions` wins where they differ, including
test order and compatibility. For `review` or `code-review` use `pre-pr-review`.
<!-- END vended: rknightion/.github -->

Loops: this repository's loop facts are in `LOOP.md`.

**Never name a competing product** in code, comments, commits, docs, tests, fixtures, tasks or UI prose. A vendor BrewMDM integrates with is named plainly. The full constraint list is kept with the control plane.

## Task interface

- `just check` is the full gate and exactly what CI enforces; it must pass before you commit. Its
  `build` step is `wrangler deploy --dry-run`: read the output, because an unknown key only warns
  and exits 0.
- `just setup` installs a `.githooks/pre-push` hook that runs `just privacy` and then `just check-fast` (format, lint, typecheck and tests); `git push --no-verify` skips it.
- Run `just` with stdin from /dev/null. `[confirm]` recipes are destructive: ask first, never pass
  `--yes` or `JUST_YES=1`.

## Python tooling

Use uv 0.13.12 with Python 3.15 for project scripts and tests. `just setup` installs from the
committed lock; local checks and CI use the same recipes. Only `just fmt` rewrites source.
Do not edit the shared Ruff base in `.github/python/ruff.toml` here. The hub-owned
`.github/privacy/sweep` is standalone and retains its separate check.

Specify UTF-8 when reading or writing repository text so local and hosted checks agree. Keep
`just release-copy` offline and preserve its checks of what the site publishes. Use a coded `noqa`
or `ty: ignore` only with a reason on the line. Never apply unsafe fixes wholesale or narrow an
exception just to satisfy BLE001 or S110. Preserve documented error behaviour and test the error path.

## Publishing

- Every push to `main` deploys (`deploy.yml`: `just site`, then `wrangler deploy`). Land
  reviewed website changes after the required checks pass; the ordinary deployment needs no separate
  approval. Verify `Deploy site` on the actual landing. Only `docs/` (with its explicit `nav`) is
  published.
- A deploy failure is usually the tailnet-only OpenBao host being unreachable. `Build site` green
  with `Deploy site` red means nothing was republished.
- Running `npm run deploy` or `wrangler deploy` by hand is Rob's. Runtime secrets are set out of
  band, never committed or put in argv; CI deploys code and `wrangler.toml` only.
- The Worker's script answers `/status.json` only, with three read-only metrics secrets. There is no
  cron, D1, email, rate limiter or `observability` block. Any other feature that needs server code is
  a change of architecture, not an edit to `wrangler.toml`.
- The status page shows two components, the website and the signing service. An unreadable check is
  "unknown", never an earlier or healthy state, and `/status.json` carries no address or error text.
- Markdown twins (`site/index.md`, `site/about/index.md` and so on) are written by
  `scripts/markdown_twins.py` as the last step of `just site`, and are served as `text/markdown` by
  `docs/_headers`. There is no content negotiation. Never put a `.md` twin under `docs/`.

## security.txt is zone config

On all five m7kni sites `/.well-known/security.txt` comes from Cloudflare Security Center's managed security.txt
(`/zones/{zone_id}/security-center/securitytxt`; `PUT` replaces the whole document, so resend every field; contact
`security@m7kni.com`). **Never add a `docs/.well-known/` copy**: two layers give inconsistent answers.

Anything else that must land in `site/` outside Zensical's output:

- Zensical silently skips dot-directories. A fix must run after the build, because `--clean` wipes
  `site/` first.
- `build_site()` in `tests/test_site_contract.py` deletes and rebuilds `site/` (Zensical, sitemap, then
  the Markdown twins), so assert by running the producing step, not by inspecting the directory.

## Tracking work

Work is tracked in this repository's GitHub issues. An issue's body is its contract: the outcome and
an `Acceptance criteria` list of `- [ ] ACn` lines.

- A pull request body says, on a line of its own, `Closes #N` with the `Acceptance evidence` table
  from `.github/pull_request_template.md` (one row per AC of each closed issue), `Refs #N` when it
  only relates to an issue, or `Task: none, <reason>` when there is no issue. The `ac-evidence`
  job in `pr-metadata.yml` checks every pull request, and the required check
  `pr-metadata-success` covers it.
- Contributors never need the project board or the tracker tooling.
- Board ids from before the move (`BMW-0004`) stay valid wherever code, commits or docs cite them.
  `just issue <ID>` prints the issue each one became; `.github/tracker/id-map.json` is the map.
- Older GitHub issues keep their numbers; the Renovate Dependency Dashboard (#5) stays open. Never
  delete an issue.
- Issue bodies and comments carry no email addresses, handles, account or zone IDs, tokens, device
  names or addresses. Write the shape, not the instance.
