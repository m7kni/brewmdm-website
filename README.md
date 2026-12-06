# BrewMDM website

The coming-soon landing page for BrewMDM, plus its launch-notification signup. Built with
[Zensical](https://zensical.com/) and served as Cloudflare Workers Static Assets behind a Worker that
owns three endpoints.

## Layout

| Path | What |
| --- | --- |
| `docs/` | Page source. `index.md` is the landing page; the rest are the outcome pages the Worker redirects to. |
| `docs/stylesheets/extra.css` | The whole design. A port of the slice of the m7kni design system this page uses. |
| `docs/stylesheets/consent-bar.css`, `docs/javascripts/consent-bar.js` | The cookie bar. **Vendored byte-identical from `m7kni-net-site`** — see Consent below. |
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
   It reduces the row to a suppression record: the address and `unsubscribed_at`, every other column
   nulled in the same statement, including the unsubscribe token hash. A retry of the same link
   therefore answers 400. The record keeps the address from being re-added or re-mailed; a new signup
   for it goes back to `pending` with the suppression timestamp intact and needs a fresh confirmation,
   and if that link expires the daily purge restores the bare record. Erasure on request deletes the
   row by hand (D1 console or `wrangler d1 execute`).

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
| `unsubscribed` | Reset to `pending` (suppression timestamp kept) and a fresh confirmation sent — resubscribing needs new consent. |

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
  Addendum in your own privacy policy *a condition* of invisible mode. This site has a
  [privacy policy](docs/privacy.md), but `interaction-only` also gives a real person on a VPN or a
  hardened browser an interactive fallback rather than silently losing their signup.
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
just setup
just docs-serve
```

To try the signup form without contacting the edge or sending email, run `just signup-local`.
Open the loopback URL printed by the recipe and submit `signup@example.test`. The preview
builds into a temporary directory and uses the official always-pass Turnstile site key.
It supplies a synthetic response instead of loading Turnstile, and the local endpoint accepts
only the sample address and token. It does not start the Worker or use email or D1 bindings.
`just site` still builds the production page and does not use the preview files.

For the real Worker API against local bindings:

```sh
just setup
cp .dev.vars.example .dev.vars          # Turnstile test keys, always-pass
just migrate-local
just run
```

`just run` serves `site/`, so run `just site` first if you have changed anything under
`docs/`. Email is not sent for real: miniflare writes each message to
`.wrangler/tmp/email/*/email-{text,html}/`, which is where you read the confirmation link from.
Copying that HTML into `site/` and opening it is the quickest way to eyeball a change to the
template.

The page served by `just run` still has the production widget key. It cannot produce a
siteverify token for the test secret in `.dev.vars`. Use `just signup-local` for a browser
preview. Use `just run` for Worker API development, which can make a Turnstile siteverify call.

Two `wrangler dev` quirks worth knowing before they waste an afternoon:

- **It rewrites the `Origin` header to `http://brewmdm.app`**, whatever the browser sent. This is why
  the signup endpoint matches on *host* rather than full origin — a scheme-sensitive check passes in
  production and 403s every local submission.
- **It rewrites the request URL host the same way**, so the links in a locally captured email read
  `http://brewmdm.app/confirm?token=…`. Swap the host for `localhost:8787` to follow them.

The local database is separate from production; `--local` and `--remote` are different stores.

## Verification

```sh
just check          # fmt-check, lint, typecheck, build, test -- everything CI enforces
```

`just gen` regenerates `worker-configuration.d.ts` (via `wrangler types`) and the Markdown twin
(`worker/markdown.generated.ts`) after any change to `wrangler.toml` or a negotiated page's source.

## Public self-host release status

Keep the [release declaration](release-status.toml) at `prerelease` until the release owner has
qualified the packaged distribution and verified its public destinations. Put installable-release
copy and its versioned links in the self-host release status section of [About](docs/about.md).
The offline check matches that section in both public representations to the declaration and
checks the known prerelease notices. `just release-copy` (part of `just check` and `just check-fast`)
builds the site offline with the repository's own config and checks exactly the pages that build
publishes: About must be one of them, and the availability sentence may appear only in its release
section. It does not classify free prose or check that URLs resolve, so review other copy for
conflicting claims before publishing.

## Consent

Analytics runs through Cloudflare Zaraz, and **Zaraz's own consent dialog is off** —
`consent.hideModal` is true on the `brewmdm.app` zone. It opened with `showModal()`, so the page
behind it was genuinely inert rather than dimmed, sitting over the signup form. The replacement is
the bottom cookie bar: `docs/stylesheets/consent-bar.css` + `docs/javascripts/consent-bar.js`, both
wired in `zensical.toml`. It is a region, not a dialog — it blocks nothing and traps no focus.

**Both files are vendored BYTE-IDENTICAL from `m7kni-net-site`** (`shared/stylesheets/consent-bar.css`
and `shared/consent/consent-bar.js`), which owns them. Edit the hub first, then copy outward; keeping
them in step is a `diff`, not a reading exercise. Do not restyle them here — the colours already
follow this site's own `--color-*` tokens.

**The repo half and the zone half must ship together, and both failures are silent.** The flag
without the bar leaves visitors with no way to give or withdraw consent, so GA4 is never granted its
purpose and analytics simply stops with nothing on the page saying so. The bar without the flag
renders underneath the blocking dialog. The zone half is
`scripts/push_consent_config.py --zone brewmdm.app`, in the hub repo, run by hand and deliberately
not in CI.

The consent cookie here is **`zaraz-consent`**. The **Manage cookies** buttons in `docs/index.md` and
`docs/privacy.md` are the only route back to the choice, because the bar shows once and then stays
away — and they must stay `data-consent-open`. They were `zaraz.showConsentModal()`, which with
`hideModal` set is the one thing that can put the blocking dialog back on screen.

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
# Turnstile widget: create for brewmdm.app and localhost, then
npx wrangler secret put TURNSTILE_SECRET_KEY
```

**`EMAIL_FROM` must stay on a domain onboarded to Email Sending.** It is `noreply@brewmdm.app`, the
only onboarded domain. Sending from anything else fails every send with `E_SENDER_NOT_VERIFIED`.

## The other domains

`brewmdm.app` is the only origin that serves the site. `brewmdm.com`, `brewmdm.io` and `brewmdm.net`
**301 to it**, so there is one indexable copy of the page and one URL for links to accumulate
against. `brewmdm.uk` is left alone — it becomes the staging site.

Each redirect is a zone-level **Single Redirect** rule in the `http_request_dynamic_redirect` phase,
matching `true` and targeting `concat("https://brewmdm.app", http.request.uri.path)` with
`preserve_query_string`. Path and query survive the hop.

```sh
curl -sI https://brewmdm.com/some/path?a=1 | grep -i '^location'
# location: https://brewmdm.app/some/path?a=1
```

Two things about this are not obvious, and both cost an evening on 2026-08-10:

**The redirect rule fires ahead of the Worker.** All four domains are attached to this Worker as
Custom Domains, but the three redirect domains never reach it — the dynamic redirect phase runs at
the edge before origin selection. Observed directly: `brewmdm.io` started returning 301 while it was
still serving the site through its Custom Domain.

**A zone will not serve a proxied DNS record until a Custom Domain has provisioned it at the edge.**
This is why the redirect domains are attached to the Worker at all, and they must stay attached — an
unproxied domain never reaches Cloudflare, so its redirect rule can never run. On `brewmdm.com` a
hand-created proxied `A`, `AAAA` and `CNAME` each returned `NOERROR` with no answer for 30+ minutes,
while a DNS-only record in the same zone resolved in seconds and the identical proxied record on
`brewmdm.io` resolved instantly. The zones' settings diffed to nothing. Attaching the Custom Domain
fixed it in 20 seconds. If a redirect domain ever goes dark, check for the Custom Domain first.

Diagnosing this from the machine that created the records needs `--resolve`: querying a proxied
hostname before it is provisioned caches the empty answer locally for the zone's SOA minimum (1800s),
so `curl` keeps reporting `Could not resolve host` well after the authoritative nameservers are
answering correctly.

**The redirect rules are the only thing keeping these domains from serving a duplicate site.** Delete
one and that domain silently starts answering with a full, indexable copy of the page. The signup
path is safe either way: `ALLOWED_HOSTS` names `brewmdm.app` alone, so a POST from any other origin
is refused before it reaches Turnstile.

The only secret is `TURNSTILE_SECRET_KEY`, set with `wrangler secret put`. The site key beside it in
`wrangler.toml` is public and is rendered into the page; a contract test asserts the two copies of it
have not drifted.

## Deployment

The production Worker holds all four domains as Cloudflare Custom Domains, though only `brewmdm.app`
reaches it — see [The other domains](#the-other-domains) for why the rest are attached. Every push
to `main` builds the site, applies any pending D1 migration, and deploys, through GitHub Actions
using a narrowly scoped Cloudflare API token.

That token is **not** a repository secret. `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` live in
OpenBao on studio at the website KV path, and the deploy job reads both per run against the
job's GitHub OIDC identity: the OpenBao role pins this repository, `refs/heads/main` and a
self-hosted runner, and the token it issues lasts five minutes. Nothing durable is stored here.
Rotating the credential means writing a new value to that KV path — no change to this repository.

The token is `brewmdm-website-deploy`. It carries `Workers Scripts Write`, `Workers Routes Write`
(the four custom domains), `Workers Observability Write` and `Read`, `D1 Write` and `Read`,
`Account Settings Read`, and the `Memberships Read` / `User Details Read` pair Wrangler uses to
resolve the account.

**Cloudflare has no OIDC or federated identity for Workers deploys** — checked again 2026-08-10.
`CLOUDFLARE_API_TOKEN` is the only supported CI credential, which is why the custody problem is
solved in OpenBao rather than at Cloudflare.

The trade is that deploys now depend on studio being up, unsealed and reachable on the tailnet. A
failure in the OpenBao step is infrastructure, not the commit.

Migrations run before the deploy on purpose: a Worker live ahead of its schema answers every signup
with a D1 error, and a failed migration leaves the currently deployed Worker untouched.

To deploy a verified build manually:

```sh
just site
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
