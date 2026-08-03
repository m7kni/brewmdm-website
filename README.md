# BrewMDM website

The coming-soon landing page for BrewMDM, built with [Zensical](https://zensical.com/) and deployed as Cloudflare Workers Static Assets.

## Local development

```sh
python -m pip install .
zensical serve
```

## Verification

```sh
python -m unittest discover -s tests -v
```

## Deployment

Cloudflare Workers Builds deploys the `main` branch. Its production trigger runs:

```sh
python -m pip install . && zensical build --clean -f zensical.toml
npx wrangler deploy --config wrangler.toml
```

`wrangler.toml` maps the Worker directly to `brewmdm.app` and `brewmdm.io` as Cloudflare Custom Domains. GitHub Actions validates source and build output only; it does not hold Cloudflare deployment credentials.
