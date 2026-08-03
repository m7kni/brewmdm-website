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

The production Worker serves `brewmdm.app` and `brewmdm.io` as Cloudflare Custom Domains. Every push to `main` builds the site and deploys it through GitHub Actions using a narrowly scoped Cloudflare API token stored as the `CLOUDFLARE_API_TOKEN` repository secret. The account ID is stored separately as `CLOUDFLARE_ACCOUNT_ID`.

To deploy a verified build manually:

```sh
python -m pip install . && zensical build --clean -f zensical.toml
npx wrangler deploy --config wrangler.toml
```

CI must use a scoped API token, never a Global API Key.
