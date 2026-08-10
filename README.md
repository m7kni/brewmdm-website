# BrewMDM website

The coming-soon landing page for BrewMDM, plus its launch-notification signup. Built with
[Zensical](https://zensical.com/) and served as Cloudflare Workers Static Assets behind a Worker that
owns three endpoints.

## Layout

| Path | What |
| --- | --- |
| `docs/` | Page source. `index.md` is the landing page; the rest are the outcome pages the Worker redirects to. |
| `docs/stylesheets/extra.css` | The whole design. A port of the slice of the m7kni design system this page uses. |
| `worker/` | The Worker: routing, signup, confirmation, unsubscribe. |
| `migrations/` | D1 schema. Applied by the deploy workflow before the Worker goes live. |
| `test/` | Worker behaviour tests (vitest, real D1). |
| `tests/` | Repository contract tests (Python, string assertions over config and build output). |
| `site/` | Build output, gitignored. Built in CI and uploaded by `[assets]`, so a deploy without a preceding build has nothing to serve. |

## Launch-notification signup

Double opt-in. An address is on the list only once someone has opened a link sent to it.

1. `POST /api/subscribe` — validates the address, checks the per-IP rate limit, then redeems the
   Turnstile token against siteverify.
2. A row is written to D1 as `pending`, with a 256-bit confirmation token and unsubscribe token. Only
   the **SHA-256 of each token** is stored; the raw token exists solely in the email.
3. Cloudflare Email Service sends the confirmation, carrying `List-Unsubscribe` and
   `List-Unsubscribe-Post` so Gmail and Outlook show a native unsubscribe control.
4. `GET /confirm?token=…` marks the row `confirmed`, stamps `confirmed_at`, and clears the token hash
   in the same statement — so the link works exactly once, and two clicks racing cannot both win.
5. `GET /unsubscribe?token=…` **shows a page and does nothing**. Mail clients and link scanners
   prefetch links, so acting on GET would silently unsubscribe people who never clicked.
   `POST /unsubscribe?token=…` is what removes them, and is also the RFC 8058 one-click endpoint.

Confirmation tokens expire after 7 days, and the email states that expiry in
both absolute and relative form, computed from the same instant the row is written.

### The email itself

Built on the **BrewMDM transactional email system** (Claude Design project
`81cc5060-9b88-4e63-9962-28fea12a348f`, `email/layout.gohtml`). That system is Go templates
for the control plane, so `worker/email.ts` is a port of the same 600px shell rather than a
shared renderer — table-based, inline-styled with class hooks for a `prefers-color-scheme`
override, no images, no web fonts, no JavaScript, one action, and a safety note above the
hairline rule saying what has *not* happened.

**One of that system's rules is deliberately broken.** It says "no unsubscribe link — all
six are transactional", and its footer says the message cannot be unsubscribed from. This is
consent mail for a launch list, not control-plane mail about someone's account, so it carries
an unsubscribe link and the RFC 8058 headers and the footer says the opposite. Tests assert
both the shell and this departure, so neither drifts back by accident.

If the shell changes upstream, this port has to be updated by hand — nothing detects that.

### Duplicate submissions

| State of the address | What happens |
| --- | --- |
| New | Row created `pending`, confirmation sent. |
| `pending`, emailed under 5 minutes ago | Nothing sent. |
| `pending`, emailed longer ago | New token minted and sent; the previous link stops working. |
| `confirmed` | Nothing sent. It is already where it needs to be. |
| `unsubscribed` | Reset to `pending` and a fresh confirmation sent — resubscribing needs new consent. |

**Every one of those returns the same status and the same wording.** The endpoint is
unauthenticated, so a response that varied by outcome would be an oracle for testing whether a given
person is on the list.

### Not being an email-spam primitive

Four layers, because each covers a case the others do not:

- **Turnstile**, verified server-side and failing closed if siteverify is unreachable. Redeeming the
  token is also what makes it single-use. The widget is **managed** with `appearance=interaction-only`,
  so the challenge runs on load and almost nobody ever sees it, but a visitor who trips the heuristics
  still gets something to solve.

  **Not the Invisible widget type, deliberately.** Cloudflare makes referencing its Turnstile Privacy
  Addendum in your own privacy policy *a condition* of invisible mode, and this site has no privacy
  policy. Invisible also has no interactive fallback at all, so a real person on a VPN or a hardened
  browser fails with no way to recover — on a signup form that is a silently lost subscriber.
  `interaction-only` looks the same to virtually every visitor without either problem.
- **Per-IP rate limit** (5/min, `ratelimit` binding), checked first so a flood costs one binding call
  rather than a siteverify round trip and a D1 read.
- **Per-address resend cooldown** (5 min). This is the only one that keys on the *victim* rather than
  the sender, and so the only one that stops many clients mailbombing one inbox.
- **Origin check** on the browser path.

Logs ship to Grafana Cloud, so they carry a domain and a short hash of the address rather than the
address itself.

## Local development

```sh
uv venv && uv pip install .
.venv/bin/zensical serve
```

For the Worker, including the API:

```sh
npm install
cp .dev.vars.example .dev.vars          # Turnstile test keys, always-pass
npx wrangler d1 migrations apply brewmdm-website-subscribers --local
npx wrangler dev
```

`wrangler dev` serves `site/`, so run a Zensical build first if you have changed anything under
`docs/`. Email is not sent for real: miniflare writes each message to
`.wrangler/tmp/email/*/email-{text,html}/`, which is where you read the confirmation link from.
Copying that HTML into `site/` and opening it is the quickest way to eyeball a change to the
template.

**Submitting the form in a local browser fails, and the failure is misleading.** The page
renders the *production* Turnstile site key while `.dev.vars` holds Turnstile's *test* secret,
and a test secret only validates a test token — so the Worker logs `invalid-input-secret` and
the page says the check did not pass, which looks like a broken integration rather than a key
mismatch. To exercise the success path locally, swap the key in the built page
(`site/index.html`, gitignored) to `1x00000000000000000000AA` for the session. Driving
`/api/subscribe` with curl needs no widget at all.

Two `wrangler dev` quirks worth knowing before they waste an afternoon:

- **It rewrites the `Origin` header to `http://brewmdm.app`**, whatever the browser sent. This is why
  the signup endpoint matches on *host* rather than full origin — a scheme-sensitive check passes in
  production and 403s every local submission.
- **It rewrites the request URL host the same way**, so the links in a locally captured email read
  `http://brewmdm.app/confirm?token=…`. Swap the host for `localhost:8787` to follow them.

The local database is separate from production; `--local` and `--remote` are different stores.

## Verification

```sh
npm test            # Worker behaviour, against real D1 and the real migrations
npm run typecheck
npm run build       # wrangler dry-run; surfaces unknown observability keys
python -m unittest discover -s tests -v
```

`npm run types` regenerates `worker-configuration.d.ts` after any change to `wrangler.toml`.

## Cloudflare setup

Already provisioned on the `rob` account. Recorded here because none of it is recoverable from this
repository alone.

| Thing | Value |
| --- | --- |
| D1 database | `brewmdm-website-subscribers`, `1f427aae-cc53-4fdf-be1b-73f1a7673505`, primary in WEUR |
| Turnstile widget | `brewmdm-website`, managed, sitekey `0x4AAAAAAEMC--vXWHQ2sld4` |
| Email Sending | Onboarded on `brewmdm.app` |
| Observability | Exports to the account-level `grafana-logs` and `grafana-traces` destinations |

Recreating it from nothing:

```sh
npx wrangler d1 create brewmdm-website-subscribers --location weur
npx wrangler d1 migrations apply brewmdm-website-subscribers --remote
npx wrangler email sending enable brewmdm.app
# Turnstile widget: create for brewmdm.app, brewmdm.io and localhost, then
npx wrangler secret put TURNSTILE_SECRET_KEY
```

**`EMAIL_FROM` must stay on a domain onboarded to Email Sending.** It is `noreply@brewmdm.app`;
`brewmdm.io` is not onboarded, so a signup arriving there still gets mail from `brewmdm.app`. Sending
from anything else fails every send with `E_SENDER_NOT_VERIFIED`.

The only secret is `TURNSTILE_SECRET_KEY`, set with `wrangler secret put`. The site key beside it in
`wrangler.toml` is public and is rendered into the page; a contract test asserts the two copies of it
have not drifted.

## Deployment

The production Worker serves `brewmdm.app` and `brewmdm.io` as Cloudflare Custom Domains. Every push
to `main` builds the site, applies any pending D1 migration, and deploys, through GitHub Actions
using a narrowly scoped Cloudflare API token.

That token is **not** a repository secret. `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` live in
OpenBao on camden at `secret/brewmdm/website`, and the deploy job reads both per run against the
job's GitHub OIDC identity: the OpenBao role pins this repository, `refs/heads/main` and a
self-hosted runner, and the token it issues lasts five minutes. Nothing durable is stored here.
Rotating the credential means writing a new value to that KV path — no change to this repository.

The token is `brewmdm-website-deploy`. It carries `Workers Scripts Write`, `Workers Routes Write`
(the two custom domains), `Workers Observability Write` and `Read`, `D1 Write` and `Read`,
`Account Settings Read`, and the `Memberships Read` / `User Details Read` pair Wrangler uses to
resolve the account.

**Cloudflare has no OIDC or federated identity for Workers deploys** — checked again 2026-08-10.
`CLOUDFLARE_API_TOKEN` is the only supported CI credential, which is why the custody problem is
solved in OpenBao rather than at Cloudflare.

The trade is that deploys now depend on camden being up, unsealed and reachable on the tailnet. A
failure in the OpenBao step is infrastructure, not the commit.

Migrations run before the deploy on purpose: a Worker live ahead of its schema answers every signup
with a D1 error, and a failed migration leaves the currently deployed Worker untouched.

To deploy a verified build manually:

```sh
uv pip install . && .venv/bin/zensical build --clean -f zensical.toml
npx wrangler d1 migrations apply brewmdm-website-subscribers --remote
npx wrangler deploy
```

CI must use a scoped API token, never a Global API Key.

## Reading the list

```sh
npx wrangler d1 execute brewmdm-website-subscribers --remote \
  --command "SELECT COUNT(*) FROM subscribers WHERE status = 'confirmed'"
```

Only `confirmed` rows have consented. `pending` rows are people who never opened the link, and
mailing them is exactly what double opt-in exists to prevent.
