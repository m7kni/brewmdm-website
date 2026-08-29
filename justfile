set shell := ["bash", "-euo", "pipefail", "-c"]

# show the task surface
default:
    @just --list

# install Node and Python toolchains into the repo-local environment
setup:
    npm ci
    uv sync --frozen

# format Worker and site source in place
[group('dev')]
fmt:
    npx biome format --write .

# verify formatting without changing files
[group('check')]
[no-exit-message]
fmt-check:
    npx biome format .
    just --fmt --check

# static analysis on the Worker and site scripts
[group('check')]
[no-exit-message]
lint:
    npm run lint

# typecheck the Worker source and its tests
[group('check')]
[no-exit-message]
typecheck:
    npm run typecheck

# run the Worker test suite (vitest, against real D1) and the Python site-contract suite
[group('check')]
[no-exit-message]
test filter="":
    npm test -- {{ filter }}
    uv run python -m unittest discover -s tests -v

# build the Zensical static site into site/ and finalize its sitemap
[group('build')]
site:
    uv run zensical build --clean -f zensical.toml
    uv run python3 scripts/finalize_sitemap.py

# dry-run the Worker bundle; a wrangler warning on unknown observability keys is not fatal, read it
[group('build')]
[no-exit-message]
build: site
    npm run build

# the full PR gate -- exactly what CI enforces, in CI's own step order
[group('check')]
check: fmt-check lint typecheck build test

# regenerate committed generated files: the Markdown twin and Worker environment types
[group('gen')]
gen:
    npm run gen:markdown
    npm run types

# serve the Worker + built site locally with live D1 (long-running)
[group('dev')]
run:
    npx wrangler dev

# serve just the Zensical docs with live reload, no Worker (long-running)
[group('dev')]
docs-serve:
    uv run zensical serve

# apply D1 migrations against the LOCAL store
[group('dev')]
migrate-local:
    npx wrangler d1 migrations apply brewmdm-website-subscribers --local

# remove build output and caches that setup/build can reproduce
[confirm('remove site/, .wrangler/tmp and .cache -- re-run just setup or just site after?')]
[group('dev')]
clean:
    rm -rf site .wrangler/tmp .cache
