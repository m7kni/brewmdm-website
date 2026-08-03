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

The production Worker serves `brewmdm.app` and `brewmdm.io` as Cloudflare Custom Domains. Deploy a verified build with:

```sh
python -m pip install . && zensical build --clean -f zensical.toml
npx wrangler deploy --config wrangler.toml
```

GitHub Actions validates source and build output only. To enable the same `cloudflare/wrangler-action` deployment pattern as the m7kni site, add a narrowly scoped `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` to this repository; do not use a Global API Key for CI.
