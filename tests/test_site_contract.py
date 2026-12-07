from __future__ import annotations

import http.client
import json
import os
import re
import select
import shutil
import signal
import sys
import subprocess
import tomllib
import unittest
from contextlib import closing
from functools import lru_cache
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory
from textwrap import dedent
from urllib.parse import urlsplit

from scripts import finalize_sitemap, generate_markdown_module

ROOT = Path(__file__).resolve().parents[1]


def read(*parts: str) -> str:
    # Explicit, because these pages carry em-dashes and the locale decides
    # otherwise before Python 3.15.
    return ROOT.joinpath(*parts).read_text(encoding="utf-8")


@lru_cache(maxsize=1)
def build_site() -> Path:
    """Build the site and return its output directory.

    Asserting on `site/` without running the build makes a test pass or fail on
    the order the suite happens to run in, because another test rmtree's and
    rebuilds it. Every test that reads a built page goes through here instead.
    """
    shutil.rmtree(ROOT / "site", ignore_errors=True)
    subprocess.run(
        ["zensical", "build", "--clean", "-f", "zensical.toml"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    finalize_sitemap.main()
    return ROOT / "site"


def text_content(markup: str) -> str:
    """The text a crawler sees with scripting off."""
    body = markup[markup.index("<body") :]
    body = re.sub(r"<script.*?</script>", " ", body, flags=re.DOTALL)
    body = re.sub(r"<style.*?</style>", " ", body, flags=re.DOTALL)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body)).strip()


def headings(markup: str) -> list[tuple[int, str]]:
    return [
        (int(level), re.sub(r"<[^>]+>", "", inner).strip())
        for level, inner in re.findall(r"<h([1-6])[^>]*>(.*?)</h\1>", markup, flags=re.DOTALL)
    ]


class SiteContractTests(unittest.TestCase):
    def test_every_analytics_collector_is_disclosed(self) -> None:
        template = read("overrides", "main.html")
        site = urlsplit(tomllib.loads(read("zensical.toml"))["project"]["site_url"])

        for tag in re.findall(r"<script\s[^>]*>", template):
            src = re.search(r"""\ssrc\s*=\s*["']((?:https:)?//[^"']+)["']""", tag)
            if not src:
                continue
            script = urlsplit(src[1])
            if script.netloc == site.netloc or script.path == "/turnstile/v0/api.js":
                continue
            self.fail("Classify the new external script and disclose it if it collects analytics")

    def test_no_traks_analytics_ships(self) -> None:
        for parts in (
            ("overrides", "main.html"),
            ("docs", "privacy.md"),
            ("worker", "markdown.generated.ts"),
        ):
            text = read(*parts).lower()
            for needle in ("traks", "analytics-collect.m7kni.io", "pb_live_"):
                self.assertNotIn(needle, text, f"{needle} must not ship in {'/'.join(parts)}")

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

        # Assets are served ahead of the Worker by default. Without a
        # run_worker_first pattern covering them, /confirm and /unsubscribe are
        # answered by the 404 page and the links in every confirmation email are
        # dead. `/*` covers those, the content pages that negotiate, and every
        # miss; the exceptions are build output with one representation each.
        self.assertIn('main = "worker/index.ts"', worker)
        patterns = re.search(r"run_worker_first = \[(.*?)\]", worker, flags=re.DOTALL)
        assert patterns is not None, "no run_worker_first in wrangler.toml"
        entries = re.findall(r'"([^"]+)"', patterns.group(1))

        self.assertIn("/*", entries)
        for excluded in ("!/assets/*", "!/javascripts/*", "!/stylesheets/*"):
            self.assertIn(excluded, entries)
        # An exclusion that swallowed a form endpoint or a content page would
        # take it off the Worker silently, and the symptom is a dead email link.
        for reachable in (
            "/api/subscribe",
            "/confirm",
            "/unsubscribe",
            "/",
            "/about/",
            "/privacy/",
        ):
            for entry in entries:
                if entry.startswith("!") and re.fullmatch(entry[1:].replace("*", ".*"), reachable):
                    self.fail(f"{reachable} is excluded from the Worker by {entry}")

    def test_the_subscriber_store_and_its_sender_are_bound(self) -> None:
        worker = read("wrangler.toml")

        self.assertIn('database_name = "brewmdm-website-subscribers"', worker)
        self.assertIn('migrations_dir = "migrations"', worker)
        self.assertIn("[[send_email]]", worker)
        self.assertIn("[[ratelimits]]", worker)

        # Email Sending is onboarded on brewmdm.app. A from address on any other
        # domain fails every send with E_SENDER_NOT_VERIFIED.
        self.assertIn('EMAIL_FROM = "noreply@brewmdm.app"', worker)

    def test_a_daily_cron_purges_expired_signups(self) -> None:
        worker = read("wrangler.toml")

        # The privacy policy promises unconfirmed signups are deleted; only the
        # scheduled handler does it, so dropping the trigger breaks the promise.
        self.assertRegex(worker, r'(?m)^crons = \["\d+ \d+ \* \* \*"\]')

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
        published = (build_site() / "index.html").read_text(encoding="utf-8")
        self.assertIn(f'data-sitekey="{configured.group(1)}"', published)
        self.assertNotIn('data-sitekey="1x00000000000000000000AA"', published)
        self.assertNotIn('name="cf-turnstile-response"', published)
        self.assertIn("/turnstile/v0/api.js", published)

    def test_local_signup_serves_test_widget_and_accepts_only_synthetic_signup(self) -> None:
        with subprocess.Popen(
            ["just", "signup-local", "0"],
            cwd=ROOT,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            text=True,
            start_new_session=True,
        ) as preview:
            try:
                assert preview.stdout is not None
                ready, _, _ = select.select([preview.stdout], [], [], 60)
                self.assertTrue(ready, "local signup preview did not start")
                address = urlsplit(preview.stdout.readline().strip())
                self.assertEqual(address.hostname, "127.0.0.1", address.geturl())
                assert address.port is not None
                with closing(
                    http.client.HTTPConnection("127.0.0.1", address.port, timeout=5)
                ) as connection:
                    connection.request("GET", "/")
                    page = connection.getresponse()
                    self.assertEqual(page.status, 200)
                    self.assertIn(
                        "connect-src 'self'", page.getheader("Content-Security-Policy", "")
                    )
                    html = page.read().decode("utf-8")
                    widget = re.search(r'data-sitekey="([^"]+)"', html)
                    self.assertTrue(
                        widget is not None and widget.group(1) == "1x00000000000000000000AA",
                        "local signup did not render the official always-pass site key",
                    )
                    self.assertNotIn("/turnstile/v0/api.js", html)
                    token = re.search(r'name="cf-turnstile-response" value="([^"]+)"', html)
                    assert token is not None, "missing offline Turnstile fixture"
                    for email, expected in (
                        ("signup@example.test", 200),
                        ("other@example.test", 400),
                    ):
                        connection.request(
                            "POST",
                            "/api/subscribe",
                            json.dumps({"email": email, "turnstileToken": token.group(1)}),
                            {"Content-Type": "application/json"},
                        )
                        response = connection.getresponse()
                        self.assertEqual(response.status, expected)
                        self.assertEqual(json.loads(response.read())["ok"], expected == 200)
            finally:
                if preview.poll() is None:
                    os.killpg(preview.pid, signal.SIGINT)
                    try:
                        preview.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        os.killpg(preview.pid, signal.SIGKILL)
                        preview.wait(timeout=5)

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

        # Slugs are account-level and exact. Logs use the native export to the
        # BrewMDM-only destination, which reaches Grafana; telemetry that stops at
        # the Cloudflare dashboard is invisible to every alert that already exists.
        logs = re.search(r"\[observability\.logs\]\n(.*?)(?=\n\[|\Z)", worker, re.DOTALL)
        if logs is None:
            self.fail("missing Worker log observability configuration")
        self.assertRegex(logs.group(1), r"(?m)^enabled = true$")
        self.assertIn('destinations = ["brewmdm-logs"]', logs.group(1))

        # Traces are exported in code, because the native export cannot set
        # deployment.environment.name. Native traces must stay off, or a second
        # service without that attribute is published.
        traces = re.search(r"\[observability\.traces\]\n(.*?)(?=\n\[|\Z)", worker, re.DOTALL)
        if traces is None:
            self.fail("missing Worker trace observability configuration")
        self.assertRegex(traces.group(1), r"(?m)^enabled = false$")
        self.assertNotIn("grafana-traces", worker)

        # The in-code export needs its endpoint and the Authorization secret.
        self.assertRegex(worker, r'(?m)^OTLP_EXPORT_ENDPOINT = "https://')
        self.assertIn("[[secrets_store_secrets]]", worker)
        self.assertIn('binding = "OTLP_EXPORT_AUTHORIZATION_STORE"', worker)

        # And the Worker entry must actually load the exporter.
        self.assertTrue((ROOT / "worker" / "telemetry.ts").is_file())
        self.assertRegex(read("worker", "index.ts"), r'from "\./telemetry"')

    def test_main_pushes_deploy_with_brokered_credentials(self) -> None:
        deploy_workflow = read(".github", "workflows", "deploy.yml")
        readme = read("README.md")

        self.assertIn("push:", deploy_workflow)
        self.assertIn("branches: [main]", deploy_workflow)
        self.assertIn(
            "cloudflare/wrangler-action@953926a2e2182532811c01a25e53647d93bf07c0",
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

    def test_openbao_probe_opts_into_authenticated_denial_only_on_manual_main_runs(self) -> None:
        # The pinned bao-secret reader owns the synthetic transport tests. This
        # caller must select that reader mode, not issue a separate HTTP read.
        workflow = read(".github", "workflows", "openbao-probe.yml")
        self.assertRegex(workflow, r"(?m)^on:\n  workflow_dispatch:\n\npermissions:$")
        self.assertIn(
            "github.repository == 'm7kni/brewmdm-website' &&\n"
            "      github.ref == 'refs/heads/main'",
            workflow,
        )
        steps = workflow.split("\n      - name: ")
        readers = [step for step in steps if ".github/actions/bao-secret@" in step]
        self.assertEqual(len(readers), 1)
        reader = readers[0]
        self.assertIn('          assert-denial: "true"\n', reader)
        self.assertIn('          join-tailnet: "false"\n', reader)
        for key in ("role", "path", "bao-addr"):
            self.assertIn(f"          {key}: ${{{{ steps.inputs.outputs.{key} }}}}\n", reader)
        pin = re.search(r"bao-secret@([a-f0-9]{40}) # v\d+\.\d+\.\d+", reader)
        if pin is None:
            self.fail("the probe's shared reader must be pinned to a release SHA")
        self.assertIn(f"          ref: {pin.group(1)}\n", workflow)
        self.assertLess(workflow.index("        id: inputs\n"), workflow.index("        id: bao\n"))
        self.assertNotRegex(workflow, r"\bcurl\b")
        self.assertNotIn("assert-denial:", read(".github", "workflows", "deploy.yml"))

    def test_openbao_probe_masks_private_inputs_before_exporting_them(self) -> None:
        workflow = read(".github", "workflows", "openbao-probe.yml")
        step = re.search(
            r"^        id: inputs\n(?:^        [^\n]*\n)*?^        run: \|\n"
            r"((?:^          [^\n]*\n)+)",
            workflow,
            re.MULTILINE,
        )
        if step is None:
            self.fail("the probe must prepare masks before invoking the reader")
        bash, awk = shutil.which("bash"), shutil.which("awk")
        if not bash or not awk:
            self.fail("bash and awk are required")

        with TemporaryDirectory() as directory:
            root = Path(directory)
            action = root / "bao-source" / ".github" / "actions" / "bao-secret" / "action.yml"
            action.parent.mkdir(parents=True)
            bin_dir = root / "bin"
            bin_dir.mkdir()
            (bin_dir / "awk").symlink_to(awk)
            output = root / "outputs"
            for address, success in (("https://bao.test", True), ("https://bao.test/path", False)):
                with self.subTest(success=success):
                    action.write_text(
                        f"inputs:\n  bao-addr:\n    description: Endpoint\n    default: {address}\n",
                        encoding="utf-8",
                    )
                    output.write_text("", encoding="utf-8")
                    result = subprocess.run(
                        [bash, "--noprofile", "--norc", "-c", dedent(step.group(1))],
                        cwd=root,
                        check=False,
                        env={
                            "HOME": directory,
                            "PATH": str(bin_dir),
                            "GITHUB_REPOSITORY": "example-org/demo-website",
                            "GITHUB_OUTPUT": str(output),
                        },
                        stdin=subprocess.DEVNULL,
                        capture_output=True,
                        text=True,
                        timeout=5,
                    )
                    self.assertEqual(result.returncode, 0 if success else 1)
                    self.assertEqual(result.stderr, "")
                    if success:
                        self.assertEqual(
                            result.stdout.splitlines(),
                            [
                                "::add-mask::https://bao.test",
                                "::add-mask::bao.test",
                                "::add-mask::brewmdm-website-probe",
                                "::add-mask::brewmdm/website-probe",
                            ],
                        )
                        self.assertEqual(
                            output.read_text(encoding="utf-8").splitlines(),
                            [
                                "bao-addr=https://bao.test",
                                "role=brewmdm-website-probe",
                                "path=brewmdm/website-probe",
                            ],
                        )
                    else:
                        self.assertNotIn(address, result.stdout)
                        self.assertEqual(output.read_text(encoding="utf-8"), "")

    def test_openbao_probe_requires_one_synthetic_canary_without_printing_it(self) -> None:
        workflow = read(".github", "workflows", "openbao-probe.yml")
        step = re.search(
            r"^          KEYS: \$\{\{ steps\.bao\.outputs\.keys \}\}\n"
            r"(?:^        [^\n]*\n)*?^        run: \|\n"
            r"((?:^          [^\n]*\n)+)",
            workflow,
            re.MULTILINE,
        )
        if step is None:
            self.fail("the probe must validate the reader's output")
        bash = shutil.which("bash")
        if bash is None:
            self.fail("bash is required")

        value = "website-probe-0123456789abcde"
        cases = (
            ("single synthetic canary", "CANARY", value, 0),
            ("no key reported", "", value, 1),
            ("extra key", "CANARY EXTRA", value, 1),
            ("no value", "CANARY", "", 1),
            ("short value", "CANARY", value[:-1], 1),
            ("same length, not synthetic", "CANARY", "x" * len(value), 1),
            ("same length, multiline", "CANARY", value[:-2] + "\ne", 1),
        )
        with TemporaryDirectory() as directory:
            for case, keys, canary, exit_code in cases:
                with self.subTest(case=case):
                    result = subprocess.run(
                        [bash, "--noprofile", "--norc", "-c", dedent(step.group(1))],
                        cwd=directory,
                        check=False,
                        env={"HOME": directory, "PATH": "", "KEYS": keys, "CANARY": canary},
                        stdin=subprocess.DEVNULL,
                        capture_output=True,
                        text=True,
                        timeout=5,
                    )
                    self.assertEqual(result.returncode, exit_code)
                    for line in canary.splitlines():
                        if len(line) > 1:
                            self.assertNotIn(line, result.stdout + result.stderr)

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

    def test_deploy_runs_the_wrangler_the_gate_dry_runs(self) -> None:
        deploy_workflow = read(".github", "workflows", "deploy.yml")
        lock = json.loads(read("package-lock.json"))
        locked = lock["packages"]["node_modules/wrangler"]["version"]

        # Locked dependencies are installed before the credential is read, so
        # nothing installed after it can see the deploy token.
        credential_at = deploy_workflow.index("name: Read the deploy credential from OpenBao")
        install_at = deploy_workflow.index("run: npm ci")
        self.assertLess(install_at, credential_at)

        # Both wrangler-action steps install the exact version package-lock.json
        # pins, which is the one the gate's dry-run build uses.
        pins = re.findall(r"wranglerVersion:\s*[\"']?([^\s\"']+)", deploy_workflow)
        self.assertEqual(pins, [locked, locked])

    def test_zensical_build_generates_every_page_the_worker_redirects_to(self) -> None:
        build_site()

        self.assertTrue((ROOT / "site" / "index.html").is_file())
        self.assertTrue((ROOT / "site" / "404.html").is_file())

        # Every path the Worker 303s to has to exist, or a confirmed subscriber
        # lands on the 404 page.
        for page in (
            "confirmed",
            "confirm-failed",
            "unsubscribe",
            "unsubscribed",
            "unsubscribe-failed",
        ):
            self.assertTrue(
                (ROOT / "site" / page / "index.html").is_file(),
                f"the Worker redirects to /{page}/ but the build produced no such page",
            )

        # These pages are reached from a link in an email, which is the least
        # trusted context the brand appears in, so they carry the same lockup
        # and footer as the landing page rather than bare body copy.
        for page in (
            "confirmed",
            "confirm-failed",
            "unsubscribe",
            "unsubscribed",
            "unsubscribe-failed",
        ):
            markup = (ROOT / "site" / page / "index.html").read_text(encoding="utf-8")
            self.assertIn('class="brew-lockup"', markup, f"/{page}/ is missing the brand lockup")
            self.assertIn(
                'class="brew-wordmark">BrewMDM<', markup, f"/{page}/ is missing the wordmark"
            )
            self.assertIn("brew-footer", markup, f"/{page}/ is missing the site footer")

        # The theme appends the site name to page.meta.title, and these titles
        # already end in the brand. Without the htmltitle override every tab
        # reads "... — BrewMDM - BrewMDM".
        for page in (
            "confirmed",
            "confirm-failed",
            "unsubscribe",
            "unsubscribed",
            "unsubscribe-failed",
        ):
            title = (ROOT / "site" / page / "index.html").read_text(encoding="utf-8")
            title = title[title.index("<title>") : title.index("</title>")]
            self.assertEqual(
                title.count("BrewMDM"), 1, f"/{page}/ has a doubled brand in its title"
            )

        homepage = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
        self.assertIn(
            '<h1 class="brew-title">Fleet-scale Homebrew management, open source.</h1>',
            homepage,
        )
        self.assertNotIn("<pre><code>", homepage)

        # brewmdm.com, .io and .net 301 here, so this is the one URL that should
        # ever be indexed. The tag is the backstop if a redirect rule is removed.
        self.assertIn('<link rel="canonical" href="https://brewmdm.app/">', homepage)

        # Self-hosted type, so no visitor is handed to a third party to render
        # the page. The design system permits a static site to link
        # design.m7kni.io/fonts.css directly; this site does not, for the same
        # reason it does not link Google's.
        for host in ("fonts.googleapis.com", "fonts.gstatic.com", "design.m7kni.io"):
            self.assertNotIn(host, homepage, f"the homepage fetches type from {host}")
        for face in (
            "hanken-grotesk-latin.woff2",
            "hanken-grotesk-latin-ext.woff2",
            "jetbrains-mono-latin.woff2",
            "jetbrains-mono-latin-ext.woff2",
        ):
            self.assertTrue(
                (ROOT / "site" / "assets" / "fonts" / face).is_file(),
                f"stylesheets/fonts.css names {face} and the build does not produce it",
            )
        # Geist was the v1 face. A leftover copy is 169KB nothing references.
        self.assertFalse((ROOT / "site" / "assets" / "fonts" / "Geist-Variable.ttf").exists())

    def test_public_product_surfaces_are_reachable_and_honest(self) -> None:
        site = build_site()
        homepage = (site / "index.html").read_text(encoding="utf-8")
        features = (site / "features" / "index.html").read_text(encoding="utf-8")
        changelog = (site / "changelog" / "index.html").read_text(encoding="utf-8")
        status = (site / "status" / "index.html").read_text(encoding="utf-8")

        for path in ("features", "changelog", "status", "changelog/2026-09-22-public-surfaces"):
            self.assertTrue((site / path / "index.html").is_file(), f"/{path}/ was not built")

        for href in ("/features/", "/changelog/", "/status/", "https://docs.brewmdm.app/"):
            self.assertIn(
                f'href="{href}"', homepage, f"the homepage footer does not link to {href}"
            )
            self.assertIn(f'href="{href}"', features, f"the page footer does not link to {href}")

        for capability in (
            "Fleet inventory",
            "Signed policy and offline enforcement",
            "Vulnerability intelligence",
            "Self-service",
            "Rings and notifications",
            "SCIM and SSO",
            "Audit trail",
        ):
            self.assertIn(capability, features)

        self.assertIn("/changelog/2026-09-22-public-surfaces/", changelog)
        self.assertIn("No monitor published", status)
        self.assertNotIn("Operational", status)
        self.assertNotIn("Healthy", status)
        self.assertNotIn("this site has no privacy policy", read("README.md"))
        self.assertEqual(
            finalize_sitemap.source_path("https://brewmdm.app/changelog/"),
            ROOT / "docs" / "changelog" / "index.md",
        )


class StaticAssetsOnlyTests(unittest.TestCase):
    """The site is a Cloudflare Worker with static assets and no Worker script."""

    @staticmethod
    def build_with_twins() -> Path:
        site = build_site()
        subprocess.run(
            [sys.executable, "scripts/markdown_twins.py", str(site)],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        return site

    def test_wrangler_config_is_assets_only(self) -> None:
        config = tomllib.loads(read("wrangler.toml"))

        # Anything beyond these keys is a Worker script, a binding or a trigger
        # that has nothing to run on: an assets-only Worker has no invocations.
        self.assertEqual(
            set(config), {"name", "compatibility_date", "workers_dev", "routes", "assets"}
        )
        self.assertIs(config["workers_dev"], False)
        self.assertEqual(
            config["assets"], {"directory": "./site", "not_found_handling": "404-page"}
        )
        self.assertEqual(
            [(route["pattern"], route["custom_domain"]) for route in config["routes"]],
            [
                ("brewmdm.app", True),
                ("brewmdm.com", True),
                ("brewmdm.io", True),
                ("brewmdm.net", True),
            ],
        )

    def test_no_worker_code_or_its_tooling_remains(self) -> None:
        for gone in (
            "worker",
            "migrations",
            "test",
            "scripts/preview_signup.py",
            "scripts/generate_markdown_module.py",
            "docs/javascripts/signup.js",
            "docs/javascripts/unsubscribe.js",
            ".dev.vars.example",
            "worker-configuration.d.ts",
            "vitest.config.ts",
            "tsconfig.json",
            "biome.json",
        ):
            self.assertFalse((ROOT / gone).exists(), f"{gone} serves only the removed Worker")
        for page in (
            "confirm",
            "confirmed",
            "confirm-failed",
            "unsubscribe",
            "unsubscribed",
            "unsubscribe-failed",
        ):
            self.assertFalse((ROOT / "docs" / f"{page}.md").exists(), f"docs/{page}.md remains")

        package = json.loads(read("package.json"))
        self.assertEqual(set(package["devDependencies"]), {"wrangler"})
        self.assertLessEqual(set(package["scripts"]), {"build", "deploy"})

    def test_deploy_has_no_database_step(self) -> None:
        deploy_workflow = read(".github", "workflows", "deploy.yml").lower()

        for needle in ("d1", "migrations"):
            self.assertNotIn(needle, deploy_workflow)

    def test_the_built_site_has_no_signup_form(self) -> None:
        site = self.build_with_twins()

        for page in site.rglob("*.html"):
            markup = page.read_text(encoding="utf-8")
            where = page.relative_to(site).as_posix()
            for needle in (
                "<form",
                "brew-signup",
                "api/subscribe",
                "challenges.cloudflare.com",
                "cf-turnstile",
                "signup.js",
                "unsubscribe.js",
            ):
                self.assertNotIn(needle, markup, f"{where} still carries {needle}")
        for gone in (
            "confirmed",
            "confirm-failed",
            "unsubscribe",
            "unsubscribed",
            "unsubscribe-failed",
        ):
            self.assertFalse((site / gone).exists(), f"/{gone}/ is still published")
        stylesheet = (site / "stylesheets" / "extra.css").read_text(encoding="utf-8")
        for needle in ("brew-signup", "brew-turnstile", "brew-form"):
            self.assertNotIn(needle, stylesheet)

    def test_every_page_has_a_static_markdown_twin(self) -> None:
        site = self.build_with_twins()

        for twin in ("index.md", "about/index.md", "contact/index.md", "privacy/index.md"):
            text = (site / twin).read_text(encoding="utf-8")
            self.assertTrue(text.startswith("# "), f"{twin} should open with its heading")
            self.assertNotIn("Accept:", text)
            self.assertNotIn("launch list", text.lower())
        # A miss is the plain 404 page and nothing else.
        self.assertFalse((site / "404.md").exists())
        self.assertTrue((site / "404.html").is_file())

    def test_the_twins_are_served_as_markdown(self) -> None:
        headers = read("docs", "_headers")

        self.assertIn("text/markdown; charset=utf-8", headers)
        self.assertNotIn("turnstile", headers.lower())

    def test_the_twins_are_built_after_zensical_in_the_deploy_recipe(self) -> None:
        recipe = read("justfile").split("\nsite:\n", 1)[1].split("\n\n", 1)[0]

        # `zensical build --clean` wipes site/, so the twins have to come after it.
        self.assertLess(recipe.index("zensical build"), recipe.index("markdown_twins.py"))
        self.assertIn("just site", read(".github", "workflows", "deploy.yml"))

    def test_llms_txt_and_the_404_point_at_the_md_urls(self) -> None:
        llms = read("docs", "llms.txt")

        for url in (
            "https://brewmdm.app/index.md",
            "https://brewmdm.app/about/index.md",
            "https://brewmdm.app/contact/index.md",
            "https://brewmdm.app/privacy/index.md",
        ):
            self.assertIn(url, llms)
        for text in (llms, read("overrides", "404.html")):
            self.assertNotIn("Accept: text/markdown", text)
            self.assertNotIn("content-negotiate", text)

    def test_no_page_mentions_the_launch_list(self) -> None:
        corpus = [
            *(p for p in (ROOT / "docs").rglob("*") if p.suffix in {".md", ".txt", ".css", ".js"}),
            *(ROOT / "overrides").glob("*.html"),
        ]
        for path in corpus:
            text = path.read_text(encoding="utf-8").lower()
            for needle in (
                "launch list",
                "launch-list",
                "launch-notification",
                "launch notification",
                "unsubscribe",
                "turnstile",
                "be the first to know",
                "notify me",
                "double opt-in",
            ):
                self.assertNotIn(needle, text, f"{path.relative_to(ROOT)} still says {needle!r}")

    def test_the_privacy_policy_describes_only_what_remains(self) -> None:
        privacy = read("docs", "privacy.md")

        self.assertIn("Last updated 7 December 2026.", privacy)
        for kept in (
            "## Agent data in your deployment",
            "## Analytics and cookies",
            "## Your rights",
            "## Complaining",
            "Cloudflare",
        ):
            self.assertIn(kept, privacy)
        for gone in (
            "confirmation",
            "suppression",
            "consent version",
            "email address you enter",
            "mailing",
        ):
            self.assertNotIn(gone, privacy.lower())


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
        # The bare homepage URL is a prefix of every other URL here, so it has
        # to be checked in its link form or the assertion passes on any file
        # that mentions the domain at all.
        self.assertIn("[Home](https://brewmdm.app/)", llms)
        for url in (
            "https://brewmdm.app/about/",
            "https://brewmdm.app/contact/",
            "https://brewmdm.app/privacy/",
        ):
            self.assertIn(url, llms)

    def test_llms_txt_says_when_an_agent_should_reach_for_this_site(self) -> None:
        llms = read("docs", "llms.txt")

        # Marketing copy does not read as guidance. What an agent needs is the
        # jobs this site is the right answer for, the jobs it is the wrong
        # answer for, and the questions it must not answer from here at all.
        self.assertIn("## When to use this site", llms)
        self.assertIn("## How to call this site", llms)
        for job in ("fleet of Macs", "not released", "security"):
            self.assertIn(job, llms)
        # The most expensive failure mode is an agent inventing an install
        # command for a product that has not shipped.
        self.assertIn("bad one for", llms)
        self.assertIn("fabricated", llms)


class ServerRenderedContentTests(unittest.TestCase):
    """What a crawler with no JavaScript sees."""

    def test_the_homepage_carries_real_content_without_scripting(self) -> None:
        homepage = (build_site() / "index.html").read_text(encoding="utf-8")

        text = text_content(homepage)
        # 500 characters is the readiness bar and this asserts three times it,
        # deliberately. The homepage is a launch page, so it is the one page
        # that gets trimmed back towards a headline and a form; a floor set at
        # the bar itself would let it lose two thirds of its content and still
        # pass the day before an audit.
        self.assertGreater(len(text), 1500, "the homepage has too little text without scripting")

    def test_the_homepage_heading_structure_is_nested_rather_than_flat(self) -> None:
        levels = [
            level
            for level, _ in headings((build_site() / "index.html").read_text(encoding="utf-8"))
        ]

        self.assertEqual(levels.count(1), 1, "a page needs exactly one h1")
        self.assertEqual(levels[0], 1)
        self.assertIn(2, levels)
        self.assertIn(3, levels, "an h1 followed only by h2s reads as a flat outline")
        # No level may be skipped -- an h1 followed by an h3 is not a hierarchy.
        for previous, current in pairwise(levels):
            self.assertLessEqual(current - previous, 1, f"h{previous} is followed by h{current}")

    def test_every_trust_anchor_page_is_substantial(self) -> None:
        site = build_site()

        # These are the pages an agent reads to decide whether a business is
        # real before recommending it. A stub page is worse than none.
        for page in ("about", "contact", "privacy"):
            markup = (site / page / "index.html").read_text(encoding="utf-8")
            self.assertGreater(
                len(text_content(markup)),
                500,
                f"/{page}/ has under 500 characters of text",
            )
            self.assertTrue(headings(markup), f"/{page}/ has no headings")

    def test_the_trust_anchor_pages_are_reachable_and_advertised(self) -> None:
        sitemap = (build_site() / "sitemap.xml").read_text(encoding="utf-8")
        homepage = (build_site() / "index.html").read_text(encoding="utf-8")

        for page in ("about", "contact", "privacy"):
            self.assertIn(f"<loc>https://brewmdm.app/{page}/</loc>", sitemap)
            # A page nothing links to is a page an agent has to guess at.
            self.assertIn(f'href="/{page}/"', homepage)

    def test_the_contact_page_states_a_reachable_address_and_a_postal_one(self) -> None:
        contact = read("docs", "contact.md")

        self.assertIn("hello@brewmdm.app", contact)
        self.assertIn("security@m7kni.com", contact)
        self.assertIn("BH16 6FA", contact)
        self.assertIn("17385187", contact)

    def test_the_privacy_policy_no_longer_claims_no_mailbox_is_published(self) -> None:
        privacy = read("docs", "privacy.md")

        # It said "we do not publish a mailbox" until hello@brewmdm.app was
        # published. Two pages disagreeing about how to reach a controller is
        # exactly what a trust check is looking for.
        self.assertNotIn("we do not publish a mailbox", privacy)
        self.assertIn("hello@brewmdm.app", privacy)


class MetadataTests(unittest.TestCase):
    def test_the_homepage_carries_all_four_entity_resolution_signals(self) -> None:
        homepage = (build_site() / "index.html").read_text(encoding="utf-8")

        self.assertIn('<link rel="canonical" href="https://brewmdm.app/">', homepage)
        self.assertIn('<html lang="en"', homepage)
        self.assertIn('<meta property="og:type" content="website">', homepage)
        self.assertIn(
            '<meta property="og:image" content="https://brewmdm.app/assets/social/og-image.png">',
            homepage,
        )

    def test_the_social_image_is_absolute_real_and_the_declared_size(self) -> None:
        site = build_site()
        homepage = (site / "index.html").read_text(encoding="utf-8")

        # A scraper never saw the page's base URL, so a relative og:image is
        # unusable to it.
        for tag in re.findall(r'<meta property="og:image"[^>]*content="([^"]+)"', homepage):
            self.assertTrue(tag.startswith("https://"), f"og:image is not absolute: {tag}")

        image = site / "assets" / "social" / "og-image.png"
        self.assertTrue(image.is_file(), "og:image points at a file the build does not produce")

        header = image.read_bytes()[:33]
        self.assertEqual(header[:8], b"\x89PNG\r\n\x1a\n")
        width = int.from_bytes(header[16:20], "big")
        height = int.from_bytes(header[20:24], "big")
        # A declared size that does not match the file makes a card render wrong
        # on every network that trusts the declaration.
        self.assertEqual((width, height), (1200, 630))
        self.assertIn('<meta property="og:image:width" content="1200">', homepage)
        self.assertIn('<meta property="og:image:height" content="630">', homepage)

    def test_the_theme_overrides_are_not_published_as_pages(self) -> None:
        site = build_site()

        # custom_dir has to stay outside docs_dir. Inside it, Zensical copies
        # each override into site/ like any other non-Markdown file and the raw
        # Jinja is served as text/html -- /overrides/main was live until
        # 2026-08-21. Nothing links to it, which is exactly why nobody noticed.
        self.assertFalse((site / "overrides").exists())
        self.assertIn('custom_dir = "overrides"', read("zensical.toml"))
        self.assertFalse((ROOT / "docs" / "overrides").exists())

    def test_the_social_image_is_generated_from_the_committed_source(self) -> None:
        # The PNG is a build artefact of the SVG, and the SVG is what carries the
        # design tokens. Committing one without the other leaves nothing to
        # regenerate from.
        self.assertTrue((ROOT / "docs" / "assets" / "social" / "og-image.svg").is_file())
        self.assertTrue((ROOT / "docs" / "assets" / "social" / "logo.svg").is_file())


class DesignSystemTests(unittest.TestCase):
    """The site is a consumer of the m7kni design system, not its own design.

    https://design.m7kni.io/docs/adoption.md, "Consuming - docs sites (Zensical)
    and static marketing pages": tokens plus CSS, never a restated colour value.
    """

    DASHES = ("\u2014", "\u2013")
    REDESIGNED = ("index.md",)

    def test_the_site_stylesheet_states_no_colour_of_its_own(self) -> None:
        stylesheet = read("docs", "stylesheets", "extra.css")

        # A hex here is a colour the design system does not know about, so it
        # drifts from the console the moment either side changes. The tokens are
        # where a new colour goes.
        self.assertEqual(
            re.findall(r"#[0-9a-fA-F]{3,8}\b", stylesheet),
            [],
            "extra.css states a raw colour; put it in the design system instead",
        )
        # oklch() and rgb() would be the same defect wearing a different hat.
        for function in ("oklch(", "rgb(", "hsl("):
            self.assertNotIn(function, stylesheet, f"extra.css computes a colour with {function}")

    def test_the_tokens_are_vendored_rather_than_fetched_from_the_design_site(self) -> None:
        tokens = read("docs", "stylesheets", "tokens.css")
        config = read("zensical.toml")

        # Both themes have to be present or dark is a stylesheet that never
        # loads. Order matters too: extra.css maps onto these variables and has
        # to come after the file that declares them.
        self.assertIn(":root {", tokens)
        self.assertIn('[data-theme="dark"] {', tokens)
        self.assertIn("--color-bg-accent:", tokens)
        sheets = re.search(r"extra_css = \[(.*?)\]", config, flags=re.DOTALL)
        assert sheets is not None, "no extra_css in zensical.toml"
        order = re.findall(r'"stylesheets/([^"]+)"', sheets.group(1))
        self.assertEqual(order.index("tokens.css"), 0)
        self.assertLess(order.index("fonts.css"), order.index("extra.css"))
        self.assertEqual(order[-1], "extra.css")

    def test_dark_is_reachable_without_restating_a_single_token(self) -> None:
        overrides = read("overrides", "main.html")

        # The theme puts its scheme on <body> from JavaScript and the design
        # system keys dark off [data-theme] on any ancestor. Without this bridge
        # the only way to get dark would be a second copy of every value.
        self.assertIn('data-theme"', overrides)
        self.assertIn("prefers-color-scheme: dark", overrides)
        self.assertIn("__palette", overrides)
        self.assertIn('"slate"', overrides)

    def test_prose_pages_render_inside_the_wrapper_selected_by_css(self) -> None:
        site = build_site()
        stylesheet = read("docs", "stylesheets", "extra.css")
        prose_class = "brew-prose"

        self.assertIn(f".md-typeset .{prose_class} > h1", stylesheet)

        prose_pages = [
            page
            for page in sorted((ROOT / "docs").glob("*.md"))
            if re.search(r"(?m)^brew_chrome: true$", page.read_text(encoding="utf-8"))
        ]
        self.assertTrue(prose_pages, "no page opts into the prose wrapper")

        for page in prose_pages:
            markup = (site / page.stem / "index.html").read_text(encoding="utf-8")
            wrapper = re.search(
                rf'<div class="[^"]*\b{prose_class}\b[^"]*">\s*'
                r"<header\b.*?</header>\s*<h1\b",
                markup,
                flags=re.DOTALL,
            )
            self.assertIsNotNone(
                wrapper,
                f"/{page.stem}/ does not render h1 as a direct child of .{prose_class}",
            )

    def test_theme_bridge_follows_the_body_palette_after_first_paint(self) -> None:
        overrides = read("overrides", "main.html")

        self.assertIn("document.body.dataset.mdColorScheme", overrides)

    def test_the_redesigned_pages_carry_no_inline_style_attribute(self) -> None:
        site = build_site()

        # The Claude Design export inlines every declaration. Shipping that
        # leaves the design unmaintainable and unthemeable, because an inline
        # value cannot respond to [data-theme].
        for page in ("index.html",):
            markup = (site / page).read_text(encoding="utf-8")
            self.assertEqual(
                re.findall(r'<[^>]+\sstyle="[^"]*"', markup), [], f"/{page} has an inline style"
            )

    def test_the_redesigned_pages_use_only_a_spaced_hyphen(self) -> None:
        for page in self.REDESIGNED:
            source = read("docs", page)
            for dash in self.DASHES:
                self.assertNotIn(dash, source, f"docs/{page} carries {dash!r}")

    def test_the_brand_mark_is_the_official_one_everywhere_it_appears(self) -> None:
        # Fetched from https://design.m7kni.io/brand/brewmdm/mark.svg. Every
        # lockup on the site draws these four paths and nothing else; the v1
        # mark was a different drawing and a page still carrying it would be
        # off-brand in a way nobody looks for.
        official = '<rect x="9" y="27" width="28" height="34" rx="3">'
        for page in sorted((ROOT / "docs").glob("*.md")):
            source = page.read_text(encoding="utf-8")
            if 'class="brew-mark"' not in source:
                continue
            self.assertIn(official, source, f"docs/{page.name} does not draw the official mark")
        for asset in ("logo.svg", "og-image.svg"):
            self.assertIn(official.rstrip(">") + "/>", read("docs", "assets", "social", asset))

    def test_status_is_shape_and_word_rather_than_colour_alone(self) -> None:
        landing = read("docs", "index.md")

        # FOUNDATIONS.md: a reader who cannot separate the three status colours
        # still has to be able to read the table.
        for marker in ("■</span> OK", "◆</span> WARN", "●</span> FAIL"):
            self.assertIn(marker, landing, f"the fleet table is missing {marker!r}")


class StructuredDataTests(unittest.TestCase):
    def _graph(self) -> list[dict]:
        homepage = (build_site() / "index.html").read_text(encoding="utf-8")
        blocks = re.findall(
            r'<script type="application/ld\+json">(.*?)</script>', homepage, flags=re.DOTALL
        )
        self.assertEqual(len(blocks), 1, "expected exactly one JSON-LD block on the homepage")
        # Parsed rather than pattern-matched: a JSON-LD block that does not parse
        # is worth nothing and looks fine in a grep.
        return json.loads(blocks[0])["@graph"]

    def _node(self, node_type: str) -> dict:
        for node in self._graph():
            if node["@type"] == node_type:
                return node
        self.fail(f"no {node_type} node in the homepage JSON-LD")

    def test_the_homepage_declares_the_software_and_who_publishes_it(self) -> None:
        software = self._node("SoftwareApplication")

        for field in ("name", "description", "url", "applicationCategory", "operatingSystem"):
            self.assertIn(field, software)
        self.assertEqual(software["name"], "BrewMDM")
        self.assertEqual(software["url"], "https://brewmdm.app/")
        self.assertEqual(software["publisher"]["@id"], "https://brewmdm.app/#organization")

    def test_the_organization_can_be_contacted_and_located(self) -> None:
        org = self._node("Organization")

        address = org["address"]
        self.assertEqual(address["@type"], "PostalAddress")
        for field in ("streetAddress", "addressLocality", "postalCode", "addressCountry"):
            self.assertIn(field, address)

        contacts = org["contactPoint"]
        self.assertTrue(contacts, "Organization has no contactPoint")
        for contact in contacts:
            self.assertEqual(contact["@type"], "ContactPoint")
            self.assertIn("contactType", contact)
            # An email or a phone number, not only a form URL: a contactPoint
            # with neither cannot answer a contact query.
            self.assertTrue(
                contact.get("email") or contact.get("telephone"),
                f"contactPoint {contact.get('contactType')} has no email or telephone",
            )

    def test_the_structured_data_agrees_with_the_pages_it_describes(self) -> None:
        org = self._node("Organization")
        contact_page = read("docs", "contact.md")
        privacy = read("docs", "privacy.md")

        # Three places state the same postal address and company number. A
        # structured-data claim a human-readable page contradicts is worse than
        # no claim at all.
        self.assertIn(org["address"]["postalCode"], contact_page)
        self.assertIn(org["address"]["postalCode"], privacy)
        self.assertIn(org["identifier"][0]["value"], contact_page)
        self.assertIn(org["identifier"][0]["value"], privacy)
        self.assertIn(org["email"], contact_page)

    def test_content_pages_carry_page_specific_structured_data(self) -> None:
        site = build_site()
        expected = {"about": "AboutPage", "contact": "ContactPage", "privacy": "PrivacyPolicy"}
        for page, node_type in expected.items():
            markup = (site / page / "index.html").read_text(encoding="utf-8")
            blocks = re.findall(
                r'<script type="application/ld\+json">(.*?)</script>', markup, re.DOTALL
            )
            self.assertEqual(len(blocks), 1)
            node = json.loads(blocks[0])
            self.assertEqual(node["@type"], node_type)
            self.assertEqual(node["url"], f"https://brewmdm.app/{page}/")
            self.assertEqual(node["isPartOf"]["@id"], "https://brewmdm.app/#website")
        self.assertNotIn("application/ld+json", (site / "404.html").read_text(encoding="utf-8"))

    def test_sitemap_excludes_noindex_pages_and_dates_every_entry(self) -> None:
        sitemap = (build_site() / "sitemap.xml").read_text(encoding="utf-8")
        # Public content pages stay indexable; the email outcome pages do not.
        public_pages = (
            "",
            "about",
            "contact",
            "privacy",
            "features",
            "changelog",
            "changelog/2026-09-22-public-surfaces",
            "status",
        )
        self.assertEqual(sitemap.count("<url>"), len(public_pages))
        self.assertEqual(sitemap.count("<lastmod>"), len(public_pages))
        for page in public_pages:
            suffix = f"/{page}/" if page else "/"
            self.assertIn(f"<loc>https://brewmdm.app{suffix}</loc>", sitemap)
        for page in (
            "confirm-failed",
            "confirmed",
            "unsubscribe",
            "unsubscribe-failed",
            "unsubscribed",
        ):
            self.assertNotIn(f"https://brewmdm.app/{page}/", sitemap)


class NotFoundTests(unittest.TestCase):
    def test_the_404_page_tells_a_reader_where_to_go_next(self) -> None:
        page = (build_site() / "404.html").read_text(encoding="utf-8")

        # The stock template is a bare "404 - Not found", which is a dead end.
        self.assertNotIn("404 - Not found", page)
        for route in ("/", "/about/", "/contact/", "/privacy/", "/llms.txt", "/sitemap.xml"):
            self.assertIn(f'href="{route}"', page)
        self.assertGreater(len(text_content(page)), 500)

    def test_the_html_and_markdown_404s_point_at_the_same_places(self) -> None:
        page = (build_site() / "404.html").read_text(encoding="utf-8")
        markdown = read("worker", "markdown", "not-found.md")

        # Two representations of one resource. A caller that asked for Markdown
        # and a caller that did not must not be sent to different places.
        for route in (
            "/about/",
            "/contact/",
            "/privacy/",
            "/llms.txt",
            "/sitemap.xml",
            "/robots.txt",
        ):
            self.assertIn(f'href="{route}"', page)
            self.assertIn(route, markdown)


class MarkdownRepresentationTests(unittest.TestCase):
    def test_the_generated_module_is_current(self) -> None:
        # Generated, not hand-written, so the Markdown cannot drift from the
        # HTML it is a representation of. This asserts by running the producing
        # step rather than by trusting whatever is on disk.
        self.assertEqual(
            read("worker", "markdown.generated.ts"),
            generate_markdown_module.generate(),
            "worker/markdown.generated.ts is stale -- run `just gen`",
        )

    def test_every_negotiable_page_has_a_markdown_twin(self) -> None:
        generated = read("worker", "markdown.generated.ts")
        site_module = read("worker", "site.ts")

        for path in ("/", "/about/", "/contact/", "/privacy/"):
            self.assertIn(f"{json.dumps(path)}:", generated)
            self.assertIn(f'"{path}"', site_module)
        self.assertIn('"404":', generated)

    def test_the_landing_pages_markdown_says_what_the_html_says(self) -> None:
        markdown = generate_markdown_module.render("/", ROOT / "docs" / "index.md")
        homepage_headings = [text for _, text in headings(read("docs", "index.md"))]

        # The landing page's prose lives inside its markup, so the Markdown twin
        # is extracted from it rather than written twice. Every heading the page
        # renders has to survive that extraction.
        for heading in homepage_headings:
            self.assertIn(heading, markdown, f"the markdown twin dropped the heading {heading!r}")

        self.assertEqual(
            len([line for line in markdown.splitlines() if line.startswith("# ")]),
            1,
            "the markdown twin has more than one h1",
        )
        # Interaction and chrome are not content: a form's placeholder text and
        # the cookie button read as nonsense in a document.
        self.assertNotIn("Manage cookies", markdown)
        self.assertNotIn("Notify me", markdown)

    def test_the_markdown_twins_carry_no_front_matter(self) -> None:
        for page in ("/about/", "/contact/", "/privacy/"):
            source = ROOT / "docs" / f"{page.strip('/')}.md"
            rendered = generate_markdown_module.render(page, source)
            # YAML front matter is build metadata. Left in, it reads to an agent
            # as content and the first line of the document is `---`.
            self.assertFalse(rendered.startswith("---"))
            self.assertNotIn("hide:\n", rendered)
            self.assertTrue(rendered.startswith("# "))

    def test_the_worker_negotiates_by_quality_rather_than_by_substring(self) -> None:
        negotiate = read("worker", "negotiate.ts")

        # The behaviour is covered by test/worker.spec.ts; this is the guard on
        # the one shortcut that passes those tests for the common cases and
        # fails for a browser's own Accept header.
        self.assertNotIn('.includes("text/markdown")', negotiate)
        self.assertIn("specificity", negotiate)
