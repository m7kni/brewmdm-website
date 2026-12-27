# BrewMDM website - brewmdm.app

[![Live site](https://img.shields.io/badge/site-brewmdm.app-003f40?style=flat)](https://brewmdm.app/)
[![Release status](https://img.shields.io/badge/release-pre--release-ffbf47?style=flat&labelColor=07191c)](https://brewmdm.app/about/#self-host-release-status)
[![Build site](https://github.com/m7kni/brewmdm-website/actions/workflows/ci.yml/badge.svg)](https://github.com/m7kni/brewmdm-website/actions/workflows/ci.yml)

Source for the [BrewMDM website](https://brewmdm.app/). BrewMDM is a pre-release, open-source,
self-hosted MDM for Mac, iPhone and iPad with Homebrew management built in. The site publishes
the [feature matrix](https://brewmdm.app/features/), the
[self-host release status](https://brewmdm.app/about/#self-host-release-status) and the
[component status](https://brewmdm.app/status/).
For setup and day-to-day use, see the [product documentation](https://docs.brewmdm.app/).
For the server and agents, see the [BrewMDM repositories](https://github.com/brewmdm).

The site is built with [Zensical](https://zensical.org/) and served as Cloudflare Workers Static
Assets: every page and file is answered from the built files in `site/`. One small script answers
`/status.json` and stops a missing font being cached. The site has no database, email sending or
form.

![BrewMDM website preview - Apple device management you run yourself](docs/assets/social/og-image.png)

## Quick start

```sh
just setup
just docs-serve     # live reload; no Markdown twins
```

To build the exact artefacts deployed to Cloudflare (including the sitemap and Markdown twins) and
preview them locally with Wrangler:

```sh
just site
just run
```

Run the full verification gate enforced by CI:

```sh
just check          # fmt-check, lint, typecheck, build, release-copy, test
```

`just build` runs `wrangler deploy --dry-run`. Read its output: an unknown configuration key only
warns and exits 0.

## Architecture

![How brewmdm.app is built and served. zensical build --clean turns docs/*.md and zensical.toml into HTML. scripts/finalize_sitemap.py then finishes the sitemap and scripts/markdown_twins.py writes a Markdown twin of each content page. The result in site/ holds the HTML, sitemap.xml, the Markdown twins and llms.txt. Cloudflare Workers serves it as static assets, with a script for /status.json only, using the headers in docs/_headers, at https://brewmdm.app/. Requests to brewmdm.com, brewmdm.io and brewmdm.net get a 301 redirect at the edge to brewmdm.app.](.github/diagrams/site-build.svg)

## Layout

| Path | What |
| --- | --- |
| `docs/` | Page source. `index.md` is the landing page; `features.md`, `changelog/`, `status.md`, `about.md`, `contact.md` and `privacy.md` are the content pages. |
| `docs/_headers` | Response headers for the static assets, including the Markdown content type. |
| `docs/stylesheets/extra.css` | The whole design. A port of the slice of the m7kni design system this page uses. |
| `docs/stylesheets/consent-bar.css`, `docs/javascripts/consent-bar.js` | The cookie bar. **Vendored byte-identical from a shared upstream** — see Consent below. |
| `scripts/markdown_twins.py` | Writes the Markdown twin of each content page into `site/`. |
| `src/status-route.js`, `docs/javascripts/status.js` | The status route and the script that shows its answer on the status page. See Component status below. |
| `wrangler.toml` | Assets directory, 404 handling, the status route and the four custom domains. |
| `tests/` | Repository contract tests (Python, string assertions over config and build output) and the status route tests (Node). |
| `site/` | Build output, gitignored. Built in CI and uploaded by `[assets]`, so a deploy without a preceding build has nothing to serve. |

## Markdown copies for agents

Each published page has a Markdown twin, a plain file next to its page, such as `/index.md` and
`/about/index.md`. `docs/_headers` serves them as
`text/markdown; charset=utf-8`, and `docs/llms.txt` lists them. A miss is the plain HTML 404 page.

`scripts/markdown_twins.py` derives each twin from the page's own source, so the two cannot drift. It
runs as the last step of `just site`, after `zensical build --clean`, because `--clean` wipes `site/`.
Zensical would publish a stray `.md` under `docs/` as a page of its own, so the twins are never kept in
the sources. `just release-copy` builds the twins too and checks them against the release declaration.

## Component status

The [status page](https://brewmdm.app/status/) shows two components, the website and the push
certificate signing service, and nothing else. `/status.json` reads the latest result of the outside
checks from the metrics store and answers one state for each: `up`, `degraded`, `down` or `unknown`.

- The answer holds the two states and the time of the read. It never carries a check's name, location
  or address, or an error.
- Anything that cannot be read is `unknown`. The built page says so too, and a failed refresh puts it
  back, so an old or healthy state is never shown in its place.
- One read serves a minute at each Cloudflare location, whatever the number of readers.

The route needs three Worker secrets, set out of band: `STATUS_METRICS_URL` (the Prometheus address
of the metrics store, without `/api/v1`), `STATUS_METRICS_USER` and `STATUS_METRICS_TOKEN`. Give the
token read access to metrics only, limited to the series of the two checks. Until all three are set,
both components are `unknown`.

## Public self-host release status

Keep the [release declaration](release-status.toml) at `prerelease` until the release owner has
qualified the packaged distribution and verified its public destinations. Put installable-release
copy and its versioned links in the self-host release status section of [About](docs/about.md).
The offline check matches that section in both public representations (the HTML page and its Markdown twin) to the declaration and
checks the known prerelease notices. `just release-copy` (part of `just check` and `just check-fast`)
builds the site offline with the repository's own config and checks exactly the pages that build
publishes: About must be one of them, and the availability sentence may appear only in its release
section. It does not classify free prose or check that URLs resolve, so review other copy for
conflicting claims before publishing.

## Consent

Analytics runs through Cloudflare Zaraz, and **Zaraz's own consent dialog is off** —
`consent.hideModal` is true on the `brewmdm.app` zone. It opened with `showModal()`, so the page
behind it was genuinely inert rather than dimmed. The replacement is
the bottom cookie bar: `docs/stylesheets/consent-bar.css` + `docs/javascripts/consent-bar.js`, both
wired in `zensical.toml`. It is a region, not a dialog — it blocks nothing and traps no focus.

**Both files are vendored BYTE-IDENTICAL from a shared upstream** (`shared/stylesheets/consent-bar.css`
and `shared/consent/consent-bar.js`), which owns them. Edit the hub first, then copy outward; keeping
them in step is a `diff`, not a reading exercise. Do not restyle them here — the colours already
follow this site's own `--color-*` tokens.

**The repo half and the zone half must ship together, and both failures are silent.** The flag
without the bar leaves visitors with no way to give or withdraw consent, so GA4 is never granted its
purpose and analytics simply stops with nothing on the page saying so. The bar without the flag
renders underneath the blocking dialog. The zone half is
`scripts/push_consent_config.py --zone brewmdm.app`, in the hub repo, run by hand and deliberately
not in CI.

The consent cookie here is **`zaraz-consent`**. The **Manage cookies** buttons in `overrides/main.html` (the footer) and
`docs/privacy.md` are the only route back to the choice, because the bar shows once and then stays
away — and they must stay `data-consent-open`. They were `zaraz.showConsentModal()`, which with
`hideModal` set is the one thing that can put the blocking dialog back on screen.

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
one and that domain silently starts answering with a full, indexable copy of the page.

## Deployment

The production Worker holds all four domains as Cloudflare Custom Domains, though only `brewmdm.app`
reaches it — see [The other domains](#the-other-domains) for why the rest are attached. Every push
to `main` builds the site (`just site`) and deploys it, through GitHub Actions using a narrowly scoped
Cloudflare API token.

That token is **not** a repository secret. `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` live in
OpenBao at the website KV path, and the deploy job reads both per run against the
job's GitHub OIDC identity: the deploy runs on a GitHub-hosted runner that joins the tailnet as a
short-lived node, the OpenBao role pins this repository, `refs/heads/main` and a GitHub-hosted runner,
and the token it issues lasts five minutes. Nothing durable is stored here.
Rotating the credential means writing a new value to that KV path — no change to this repository.

**Cloudflare has no OIDC or federated identity for Workers deploys** — checked again 2026-08-10.
`CLOUDFLARE_API_TOKEN` is the only supported CI credential, which is why the custody problem is
solved in OpenBao rather than at Cloudflare.

The trade is that deploys now depend on OpenBao being up, unsealed and reachable from the runner's
temporary tailnet node. A failure in the tailnet or OpenBao step is infrastructure, not the commit.

To deploy a verified build manually:

```sh
just site
npx wrangler deploy
```

CI must use a scoped API token, never a Global API Key.

## Removed: the launch-list signup

The site once ran a Worker with a double opt-in launch-list signup (a D1 database, email sending, a
Turnstile check, a rate limiter and a daily cron). It was removed on 2026-12-07 when the site became
static. The endpoints `/api/subscribe`, `/confirm` and `/unsubscribe` no longer exist and answer with the
404 page. The Cloudflare-side resources it used (the D1 database, the Turnstile widget, the Email
Sending onboarding and the Secrets Store binding) are no longer referenced by this repository and are
cleaned up separately.
