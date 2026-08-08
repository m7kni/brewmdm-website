from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import unittest


ROOT = Path(__file__).resolve().parents[1]


class SiteContractTests(unittest.TestCase):
    def test_landing_page_sets_the_expected_message_and_metadata(self) -> None:
        config = (ROOT / "zensical.toml").read_text()
        landing_page = (ROOT / "docs" / "index.md").read_text()

        self.assertIn('site_name = "BrewMDM"', config)
        self.assertIn('site_url = "https://brewmdm.app/"', config)
        self.assertIn("Coming soon", landing_page)
        self.assertIn("Homebrew", landing_page)
        self.assertIn("Mac", landing_page)

    def test_worker_serves_the_built_site_with_a_real_404(self) -> None:
        worker = (ROOT / "wrangler.toml").read_text()

        self.assertIn('directory = "./site"', worker)
        self.assertIn('not_found_handling = "404-page"', worker)
        self.assertNotIn("single-page-application", worker)
        self.assertIn('pattern = "brewmdm.app"', worker)
        self.assertIn('pattern = "brewmdm.io"', worker)
        self.assertEqual(worker.count("custom_domain = true"), 2)

    def test_main_pushes_deploy_with_brokered_credentials(self) -> None:
        deploy_workflow = (
            ROOT / ".github" / "workflows" / "deploy.yml"
        ).read_text()
        readme = (ROOT / "README.md").read_text()

        self.assertIn("push:", deploy_workflow)
        self.assertIn("branches: [main]", deploy_workflow)
        self.assertIn(
            "cloudflare/wrangler-action@ebbaa1584979971c8614a24965b4405ff95890e0",
            deploy_workflow,
        )

        # The deploy credential comes from OpenBao, not from a GitHub secret.
        # bao-secret exports each KV key as a masked environment variable named
        # after it, so the wrangler step reads env rather than secrets.
        self.assertIn("rknightion/.github/.github/actions/bao-secret@", deploy_workflow)
        self.assertIn("role: brewmdm-website", deploy_workflow)
        self.assertIn("path: brewmdm/website", deploy_workflow)
        self.assertIn("env.CLOUDFLARE_API_TOKEN", deploy_workflow)
        self.assertIn("env.CLOUDFLARE_ACCOUNT_ID", deploy_workflow)

        # The point of the migration: no repository secret holds the deploy
        # credential any more. This is the assertion that would catch a revert.
        self.assertNotIn("secrets.CLOUDFLARE_API_TOKEN", deploy_workflow)
        self.assertNotIn("secrets.CLOUDFLARE_ACCOUNT_ID", deploy_workflow)

        # id-token: write is required for the OIDC exchange; without it the
        # token request returns nothing and the read fails at the first step.
        self.assertIn("id-token: write", deploy_workflow)

        self.assertNotIn("cfat_", deploy_workflow)
        self.assertIn("CLOUDFLARE_API_TOKEN", readme)

    def test_zensical_build_generates_a_landing_and_404_page(self) -> None:
        shutil.rmtree(ROOT / "site", ignore_errors=True)
        subprocess.run(
            ["zensical", "build", "--clean", "-f", "zensical.toml"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )

        self.assertTrue((ROOT / "site" / "index.html").is_file())
        self.assertTrue((ROOT / "site" / "404.html").is_file())

        homepage = (ROOT / "site" / "index.html").read_text()
        self.assertIn('<h1 id="brew-title">Homebrew, kept in good order.</h1>', homepage)
        self.assertNotIn("<pre><code>", homepage)


if __name__ == "__main__":
    unittest.main()
