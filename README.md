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

The production Worker serves `brewmdm.app` and `brewmdm.io` as Cloudflare Custom Domains. Every push to `main` builds the site and deploys it through GitHub Actions using a narrowly scoped Cloudflare API token.

That token is **not** a repository secret. `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID` live in OpenBao on camden at `secret/brewmdm/website`, and the deploy job reads both per run against the job's GitHub OIDC identity: the OpenBao role pins this repository, `refs/heads/main` and a self-hosted runner, and the token it issues lasts five minutes. Nothing durable is stored here. Rotating the credential means writing a new value to that KV path — no change to this repository.

The trade is that deploys now depend on camden being up, unsealed and reachable on the tailnet. A failure in the OpenBao step is infrastructure, not the commit.

To deploy a verified build manually:

```sh
python -m pip install . && zensical build --clean -f zensical.toml
npx wrangler deploy --config wrangler.toml
```

CI must use a scoped API token, never a Global API Key.
