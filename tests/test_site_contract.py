from __future__ import annotations

import datetime
from pathlib import Path
import re
import subprocess
import sys
import shutil
import unittest


ROOT = Path(__file__).resolve().parents[1]


def read(*parts: str) -> str:
    return ROOT.joinpath(*parts).read_text()


class SiteContractTests(unittest.TestCase):
    def test_landing_page_sets_the_expected_message_and_metadata(self) -> None:
        config = read("zensical.toml")
        landing_page = read("docs", "index.md")

        self.assertIn('site_name = "BrewMDM"', config)
        self.assertIn('site_url = "https://brewmdm.app/"', config)
        self.assertIn("Coming soon", landing_page)
        self.assertIn("Homebrew", landing_page)
        self.assertIn("Mac", landing_page)

    def test_signup_states_what_it_will_do_with_the_address(self) -> None:
        landing_page = read("docs", "index.md")

        # Consent has to be on the page next to the button, not only in a
        # privacy policy, because CONSENT_VERSION records that this is what the
        # subscriber agreed to.
        self.assertIn("you agree to receive an email when we launch", landing_page)
        self.assertIn("You can unsubscribe at any time", landing_page)

    def test_worker_serves_the_built_site_with_a_real_404(self) -> None:
        worker = read("wrangler.toml")

        self.assertIn('directory = "./site"', worker)
        self.assertIn('not_found_handling = "404-page"', worker)
        self.assertNotIn("single-page-application", worker)
        self.assertIn('pattern = "brewmdm.app"', worker)

    def test_the_redirect_domains_stay_attached(self) -> None:
        worker = read("wrangler.toml")

        # These three redirect to brewmdm.app from a zone-level Single Redirect
        # rule, but they have to stay attached as Custom Domains regardless:
        # the zone will not serve a proxied DNS record until a Custom Domain has
        # provisioned it at the edge, and without a proxied record the traffic
        # never reaches Cloudflare for the rule to act on. Dropping one here
        # takes that domain off the internet on the next deploy.
        for domain in ("brewmdm.app", "brewmdm.com", "brewmdm.io", "brewmdm.net"):
            self.assertIn(f'pattern = "{domain}"', worker)
        self.assertEqual(worker.count("custom_domain = true"), 4)

        # Staging. Attaching it here would point it at production.
        self.assertNotIn('pattern = "brewmdm.uk"', worker)

    def test_only_the_canonical_domain_serves_the_site(self) -> None:
        worker = read("wrangler.toml")
        config = read("zensical.toml")

        # Everything the site emits about itself has to name one origin, or a
        # confirmation link and the canonical tag disagree about where the site
        # lives. ALLOWED_HOSTS naming brewmdm.app alone is also what keeps the
        # redirect domains from working as a second signup surface if their
        # redirect rule is ever removed.
        self.assertIn('SITE_ORIGIN = "https://brewmdm.app"', worker)
        self.assertIn('ALLOWED_HOSTS = "brewmdm.app,localhost:8787,localhost:8000"', worker)
        self.assertIn('site_url = "https://brewmdm.app/"', config)

    def test_signup_endpoints_are_reached_before_static_assets(self) -> None:
        worker = read("wrangler.toml")

        # Assets are served ahead of the Worker by default. Without these three
        # entries /confirm and /unsubscribe are answered by the 404 page and the
        # links in every confirmation email are dead.
        self.assertIn('main = "worker/index.ts"', worker)
        self.assertIn('run_worker_first = ["/api/*", "/confirm", "/unsubscribe"]', worker)

    def test_the_subscriber_store_and_its_sender_are_bound(self) -> None:
        worker = read("wrangler.toml")

        self.assertIn('database_name = "brewmdm-website-subscribers"', worker)
        self.assertIn('migrations_dir = "migrations"', worker)
        self.assertIn("[[send_email]]", worker)
        self.assertIn("[[ratelimits]]", worker)

        # Email Sending is onboarded on brewmdm.app. A from address on any other
        # domain fails every send with E_SENDER_NOT_VERIFIED.
        self.assertIn('EMAIL_FROM = "noreply@brewmdm.app"', worker)

    def test_turnstile_site_key_matches_between_the_page_and_the_worker(self) -> None:
        worker = read("wrangler.toml")
        landing_page = read("docs", "index.md")

        configured = re.search(r'TURNSTILE_SITE_KEY = "([^"]+)"', worker)
        rendered = re.search(r'data-sitekey="([^"]+)"', landing_page)

        assert configured is not None, "no TURNSTILE_SITE_KEY in wrangler.toml"
        assert rendered is not None, "no Turnstile widget on the landing page"
        # These are two hand-maintained copies of one value. A mismatch fails
        # every signup with a challenge error and looks like an outage.
        self.assertEqual(configured.group(1), rendered.group(1))

    def test_no_turnstile_secret_is_committed(self) -> None:
        worker = read("wrangler.toml")

        # The site key is public and belongs in the repo; the secret key does
        # not, and lives in `wrangler secret put`.
        self.assertNotIn("TURNSTILE_SECRET_KEY", worker)
        self.assertIn("TURNSTILE_SECRET_KEY", read("worker", "env.d.ts"))

    def test_only_hashed_tokens_are_stored(self) -> None:
        schema = read("migrations", "0001_create_subscribers.sql")

        self.assertIn("confirmation_token_hash", schema)
        self.assertIn("unsubscribe_token_hash", schema)
        # A column holding a raw token would make a database dump enough to
        # confirm or unsubscribe an address nobody controls.
        self.assertNotIn("confirmation_token TEXT", schema)
        self.assertNotIn("unsubscribe_token TEXT", schema)
        self.assertIn("consent_version TEXT NOT NULL", schema)

    def test_worker_telemetry_reaches_grafana(self) -> None:
        worker = read("wrangler.toml")

        # Slugs are account-level and exact. Telemetry that stops at the
        # Cloudflare dashboard is invisible to every alert that already exists.
        self.assertIn('destinations = ["grafana-logs"]', worker)
        self.assertIn('destinations = ["grafana-traces"]', worker)
        self.assertIn("[observability.traces]", worker)

    def test_main_pushes_deploy_with_brokered_credentials(self) -> None:
        deploy_workflow = read(".github", "workflows", "deploy.yml")
        readme = read("README.md")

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

    def test_deploy_applies_migrations_before_the_worker_goes_live(self) -> None:
        deploy_workflow = read(".github", "workflows", "deploy.yml")

        # A Worker deployed ahead of its schema answers every signup with a D1
        # error, so the migration step runs first and gates the deploy.
        self.assertIn("d1 migrations apply", deploy_workflow)
        # Anchored on the step names: both steps use wrangler-action, so
        # searching for the action itself finds the migration step twice.
        migrate_at = deploy_workflow.index("name: Apply D1 migrations")
        deploy_at = deploy_workflow.index("name: Deploy to Cloudflare Workers")
        self.assertLess(migrate_at, deploy_at)

    def test_zensical_build_generates_every_page_the_worker_redirects_to(self) -> None:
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

        # Every path the Worker 303s to has to exist, or a confirmed subscriber
        # lands on the 404 page.
        for page in ("confirmed", "confirm-failed", "unsubscribe", "unsubscribed", "unsubscribe-failed"):
            self.assertTrue(
                (ROOT / "site" / page / "index.html").is_file(),
                f"the Worker redirects to /{page}/ but the build produced no such page",
            )

        # These pages are reached from a link in an email, which is the least
        # trusted context the brand appears in, so they carry the same lockup
        # and footer as the landing page rather than bare body copy.
        for page in ("confirmed", "confirm-failed", "unsubscribe", "unsubscribed", "unsubscribe-failed"):
            markup = (ROOT / "site" / page / "index.html").read_text()
            self.assertIn('class="brew-lockup"', markup, f"/{page}/ is missing the brand lockup")
            self.assertIn('class="brew-wordmark">BrewMDM<', markup, f"/{page}/ is missing the wordmark")
            self.assertIn("brew-footer", markup, f"/{page}/ is missing the site footer")

        # The theme appends the site name to page.meta.title, and these titles
        # already end in the brand. Without the htmltitle override every tab
        # reads "... — BrewMDM - BrewMDM".
        for page in ("confirmed", "confirm-failed", "unsubscribe", "unsubscribed", "unsubscribe-failed"):
            title = (ROOT / "site" / page / "index.html").read_text()
            title = title[title.index("<title>") : title.index("</title>")]
            self.assertEqual(title.count("BrewMDM"), 1, f"/{page}/ has a doubled brand in its title")

        homepage = (ROOT / "site" / "index.html").read_text()
        self.assertIn(
            '<h1 class="brew-title">Fleet-scale Homebrew management, open source.</h1>',
            homepage,
        )
        self.assertNotIn("<pre><code>", homepage)

        # brewmdm.com, .io and .net 301 here, so this is the one URL that should
        # ever be indexed. The tag is the backstop if a redirect rule is removed.
        self.assertIn('<link rel="canonical" href="https://brewmdm.app/">', homepage)

        # Self-hosted Geist, so no visitor is handed to a third party to render
        # the page.
        self.assertNotIn("fonts.googleapis.com", homepage)
        self.assertTrue((ROOT / "site" / "assets" / "fonts" / "Geist-Variable.ttf").is_file())


if __name__ == "__main__":
    unittest.main()


CONTENT_SIGNAL = "Content-Signal: search=yes, ai-input=yes, ai-train=yes"


class AgentReadinessTests(unittest.TestCase):
    """https://contentsignals.org/ and RFC 8288/9309.

    Before these, brewmdm.app shipped no robots.txt at all. Cloudflare filled
    the gap with the Content Signals *preamble* alone — 25 lines of comments
    explaining what a content signal is, with no User-agent line and no actual
    directive — so the live file parsed to nothing.
    """

    def _groups(self, robots: str) -> dict[str, list[str]]:
        """Split robots.txt into {user-agent: [directives]}, the way a crawler does.

        Per RFC 9309 a run of consecutive User-agent lines opens one shared
        group, and blank lines are ignored rather than closing anything.
        """
        groups: dict[str, list[str]] = {}
        current: list[list[str]] = []
        prev_was_agent = False
        for line in robots.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            key, _, value = stripped.partition(":")
            if key.strip().lower() == "user-agent":
                if not prev_was_agent:
                    current = []
                current.append(groups.setdefault(value.strip(), []))
                prev_was_agent = True
                continue
            prev_was_agent = False
            for directives in current:
                directives.append(stripped)
        return groups

    def test_robots_txt_declares_a_content_signal_in_every_group(self) -> None:
        groups = self._groups(read("docs", "robots.txt"))

        self.assertIn("*", groups)
        # A crawler with its own group reads only that group, so the wildcard's
        # signal never reaches it. Repetition is the only placement that works.
        for agent in ("GPTBot", "ClaudeBot", "Google-Extended", "*"):
            self.assertIn(agent, groups)
            self.assertIn(CONTENT_SIGNAL, groups[agent], f"{agent} has no content signal")

    def test_robots_txt_points_at_the_sitemap(self) -> None:
        self.assertIn("Sitemap: https://brewmdm.app/sitemap.xml", read("docs", "robots.txt"))

    def test_headers_file_advertises_llms_txt_for_agent_discovery(self) -> None:
        headers = read("docs", "_headers")

        self.assertIn('rel="describedby"', headers)
        self.assertIn("</llms.txt>", headers)
        self.assertIn(CONTENT_SIGNAL, headers)
        # An indented line inside a rule block is parsed as a header, so a
        # comment can only ever sit flush left.
        in_rule = False
        for line in headers.splitlines():
            if line.startswith("/"):
                in_rule = True
                continue
            if not line.strip():
                in_rule = False
                continue
            if in_rule:
                self.assertFalse(
                    line.strip().startswith("#"),
                    f"indented comment inside a _headers rule: {line!r}",
                )

    def test_llms_txt_links_every_indexable_page(self) -> None:
        llms = read("docs", "llms.txt")

        self.assertTrue(llms.startswith("# BrewMDM"))
        for url in ("https://brewmdm.app/", "https://brewmdm.app/privacy/"):
            self.assertIn(url, llms)


class WellKnownTests(unittest.TestCase):
    """security.txt, and the build step that exists only because of a trap.

    Zensical silently skips dot-directories, so `docs/.well-known/` is never
    copied into `site/` and the build still exits 0 — the only symptom is a 404
    on a path nothing links to. `scripts/copy_well_known.py` runs after the
    build to put it there; these pin both halves.
    """

    def test_the_source_file_is_valid_under_rfc_9116(self) -> None:
        txt = read("docs", ".well-known", "security.txt")
        fields = dict(
            (k.strip(), v.strip())
            for k, _, v in (
                line.partition(":")
                for line in txt.splitlines()
                if line and not line.startswith("#")
            )
        )

        # Contact must be a URI. m7kni.com's served copy is
        # "mailto: security@m7kni.com", and that space makes it malformed —
        # a parser is entitled to reject the contact entirely.
        self.assertEqual(fields["Contact"], "mailto:security@m7kni.com")
        self.assertNotIn(" ", fields["Contact"])

        # Expires is mandatory, and a file past it is worse than no file: a
        # researcher reads it and trusts a contact nobody monitors. The 90-day
        # margin fails with runway rather than the morning after it lapses.
        expires = datetime.datetime.fromisoformat(fields["Expires"].replace("Z", "+00:00"))
        self.assertGreater(
            expires,
            datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=90),
            "security.txt Expires is within 90 days — push it out and re-confirm the contact",
        )

    def test_the_copy_step_is_wired_into_both_workflows(self) -> None:
        """A build that quietly stops copying it looks completely healthy."""
        for workflow in ("deploy.yml", "ci.yml"):
            with self.subTest(workflow=workflow):
                self.assertIn(
                    "scripts/copy_well_known.py",
                    read(".github", "workflows", workflow),
                )

    def test_the_copy_script_puts_it_into_the_build(self) -> None:
        """Runs the script rather than asserting on whatever is lying in
        site/. test_zensical_build_generates_every_page_the_worker_redirects_to
        rmtree's and rebuilds site/ without re-running the copy, so an
        artifact-based assertion here would pass or fail on test ORDER.

        CI is unaffected by that rebuild: deploy.yml never runs this suite, so
        the copy made after its build survives to the deploy step.
        """
        built = ROOT / "site" / ".well-known" / "security.txt"
        built.unlink(missing_ok=True)

        result = subprocess.run(
            [sys.executable, "scripts/copy_well_known.py"],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(built.is_file())
        self.assertEqual(built.read_text(), read("docs", ".well-known", "security.txt"))
