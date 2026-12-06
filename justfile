set shell := ["bash", "-euo", "pipefail", "-c"]

# show the task surface
default:
    @just --list

# install Node and Python toolchains into the repo-local environment
setup:
    if git rev-parse --git-dir >/dev/null 2>&1; then git config core.hooksPath .githooks; fi
    npm ci
    uv sync --locked

# Reuse the locked setup with the toolchains selected by CI.
cloud-bootstrap:
    uv python install --no-bin 3.15
    if ! fnm exec --using=26 -- node --version >/dev/null 2>&1; then fnm install 26; fi
    npm_config_audit=false npm_config_fund=false just cloud-run just setup

[positional-arguments]
cloud-run command *args:
    UV_PYTHON=3.15 UV_MANAGED_PYTHON=1 UV_LOCKED=1 WRANGLER_SEND_METRICS=false fnm exec --using=26 -- "$@"

# format Worker and site source in place
[group('dev')]
fmt:
    npx biome format --write .
    uv run --locked ruff format scripts tests

# verify formatting without changing files
[group('check')]
[no-exit-message]
fmt-check:
    npx biome format .
    just --fmt --check
    uv run --locked ruff format --check scripts tests

# static analysis on the Worker and site scripts
[group('check')]
[no-exit-message]
lint:
    npm run lint
    uv run --locked ruff check scripts tests

# typecheck the Worker and Python source and tests
[group('check')]
[no-exit-message]
typecheck:
    npm run typecheck
    uv run --locked ty check scripts tests

# gate self-host availability copy on release-status.toml; builds offline, makes no network call
[group('check')]
[no-exit-message]
release-copy:
    uv run --locked --offline python scripts/check_release_copy.py

# run the Worker test suite (vitest, against real D1) and the Python site-contract suite
[group('check')]
[no-exit-message]
test filter="":
    npm test -- {{ filter }}
    uv run --locked python -m unittest discover -s tests -v

# build the Zensical static site into site/ and finalize its sitemap
[group('build')]
site:
    uv run --locked --no-dev zensical build --clean -f zensical.toml
    uv run --locked --no-dev python scripts/finalize_sitemap.py

# dry-run the Worker bundle; a wrangler warning on unknown observability keys is not fatal, read it
[group('build')]
[no-exit-message]
build: site
    npm run build

# the full PR gate -- exactly what CI enforces, in CI's own step order
[group('check')]
check: fmt-check lint typecheck build release-copy test

# Sweep the lines this branch adds for identifiers that must not be published.
[group('check')]
privacy:
    python3 .github/privacy/sweep

# the fast local tier the pre-push hook runs: format, lint, typecheck, the release-copy gate (an offline site build) and tests, no Worker dry-run
[group('check')]
[no-exit-message]
check-fast: fmt-check lint typecheck release-copy test

# regenerate committed generated files: the Markdown twin and Worker environment types
[group('gen')]
gen:
    npm run gen:markdown
    npm run types

# re-render the social PNGs from their committed SVG sources
#
# og-image.svg sets its type in the vendored woff2 faces, and rsvg-convert
# resolves fonts through fontconfig, which does not read woff2 -- it renders the
# card in a fallback face and the mistake is invisible until the card is shared.
# Chrome honours the @font-face, so the card is screenshotted rather than
# converted. logo.svg has no text, so rsvg is right for it.
[group('gen')]
social:
    rsvg-convert -w 512 -h 512 docs/assets/social/logo.svg -o docs/assets/social/logo.png
    test -x "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
      || { echo "Google Chrome is required to render og-image.png"; exit 1; }
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
      --headless=new --no-first-run --no-default-browser-check --disable-gpu \
      --hide-scrollbars --force-device-scale-factor=1 --virtual-time-budget=5000 \
      --window-size=1200,630 \
      --screenshot="$PWD/docs/assets/social/og-image.png" \
      --user-data-dir="$(mktemp -d)" \
      "file://$PWD/docs/assets/social/og-image.svg"

# serve the Worker + built site with local D1 (long-running)
[group('dev')]
run:
    npx wrangler dev

# build and serve an offline signup preview, separate from the publish build
[group('dev')]
signup-local port="8788":
    @exec uv run --locked --offline --no-dev python scripts/preview_signup.py {{ quote(port) }}

# serve just the Zensical docs with live reload, no Worker (long-running)
[group('dev')]
docs-serve:
    uv run --locked --no-dev zensical serve

# apply D1 migrations against the LOCAL store
[group('dev')]
migrate-local:
    npx wrangler d1 migrations apply brewmdm-website-subscribers --local

# remove build output and caches that setup/build can reproduce
[confirm('remove site/, .wrangler/tmp and .cache -- re-run just setup or just site after?')]
[group('dev')]
clean:
    rm -rf site .wrangler/tmp .cache

# GitHub issues and the m7kni Project; maintainers only (needs the tracker tools and credentials)
[group('tracker')]
[positional-arguments]
tracker *args:
    #!/usr/bin/env bash
    set -euo pipefail
    export TRACKER_REPO=m7kni/brewmdm-website TRACKER_PROJECT_OWNER=m7kni TRACKER_PROJECT=2
    export TRACKER_ISSUE_IDENTITY=app TRACKER_PROJECT_IDENTITY=user
    exec tracker-with-token "$@"

# print the issue a legacy board id (BMW-0001) became
[group('tracker')]
issue id:
    TRACKER_REPO=m7kni/brewmdm-website tracker legacy {{ quote(id) }}
