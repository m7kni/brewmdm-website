"""Offline checks for the declared public self-host release, not a prose classifier."""

from html import unescape
from pathlib import Path
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest

import markdown
from test_site_contract import ROOT, build_site, read, text_content
from check_release_copy import (  # noqa: E402
    AVAILABILITY,
    HEADING,
    PRERELEASE,
    check,
    release_copy,
    worker_markdown,
)




class ReleaseStatusTests(unittest.TestCase):
    def assert_about_markdown(self, page: str, statement: str, links: dict[str, str]) -> None:
        _, heading, rest = page.partition(f"\n{HEADING}\n")
        self.assertTrue(heading, f"missing {HEADING}")
        section = rest.split("\n## ", 1)[0].strip()
        copy, _, link_list = section.partition("\n\n")
        self.assertEqual(copy, statement)
        self.assertCountEqual(
            link_list.splitlines(), [f"- [{label}]({url})" for label, url in links.items()]
        )

    def assert_about_html(self, page: str, statement: str, links: dict[str, str]) -> None:
        section = re.search(r'<h2 id="self-host-release-status">.*?</h2>(.*?)<h2\b', page, re.DOTALL)
        self.assertIsNotNone(section, f"missing {HEADING} section in built About page")
        body = section.group(1)
        actual = re.findall(r'<a href="([^"]+)">([^<]+)</a>', body)
        actual_links = [(unescape(label), unescape(url)) for url, label in actual]
        self.assertCountEqual(actual_links, list(links.items()))
        self.assertEqual(text_content("<body>" + body), " ".join([statement, *(label for label, _ in actual_links)]))

    def test_declared_release_status_reaches_public_output(self) -> None:
        declaration = read("release-status.toml")
        statement, links = release_copy(declaration)
        site = build_site()
        markdown = worker_markdown()
        self.assert_about_markdown(markdown["/about/"], statement, links)
        self.assert_about_html((site / "about" / "index.html").read_text(encoding="utf-8"), statement, links)
        if tomllib.loads(declaration)["status"] == "prerelease":
            homepage = (site / "index.html").read_text(encoding="utf-8")
            self.assertIn(PRERELEASE, text_content(homepage))
            self.assertIn(PRERELEASE, markdown["/"])
            llms = " ".join((site / "llms.txt").read_text(encoding="utf-8").split())
            self.assertIn("it is not released. There is no download", llms)
            block = re.search(r'<script type="application/ld\+json">(.*?)</script>', homepage, re.DOTALL)
            self.assertIsNotNone(block)
            software = next(
                node for node in json.loads(block.group(1))["@graph"] if node["@type"] == "SoftwareApplication"
            )
            self.assertEqual(software["releaseNotes"], "Pre-release. Not yet available to download.")
            self.assertFalse({"downloadUrl", "installUrl", "softwareVersion"} & software.keys())

    def test_qualified_release_needs_one_version_and_all_six_targets(self) -> None:
        version = 'version = "v9.8.7"\n'
        targets = """[targets]
bundle = "https://release.example/v9.8.7/bundle"
platforms = "https://release.example/v9.8.7/platforms"
sizing = "https://release.example/v9.8.7/sizing"
provenance = "https://release.example/v9.8.7/provenance"
runbooks = "https://release.example/v9.8.7/runbooks"
limitations = "https://release.example/v9.8.7/limitations"
"""
        qualified = 'status = "qualified"\n'
        statement, links = release_copy(qualified + version + targets)
        self.assertEqual(statement, "BrewMDM v9.8.7 is available for self-hosting.")
        about = """
## Self-host release status

BrewMDM v9.8.7 is available for self-hosting.

- [Public bundle](https://release.example/v9.8.7/bundle)
- [Supported platforms](https://release.example/v9.8.7/platforms)
- [Sizing statement](https://release.example/v9.8.7/sizing)
- [Image provenance](https://release.example/v9.8.7/provenance)
- [Operator runbooks](https://release.example/v9.8.7/runbooks)
- [Limitations](https://release.example/v9.8.7/limitations)

## Follow the project
"""
        self.assert_about_markdown(about, statement, links)
        html = markdown.markdown(about, extensions=["toc"])
        self.assert_about_html(html, statement, links)
        with self.assertRaises(AssertionError):
            self.assert_about_html(html.replace("v9.8.7/bundle", "latest/bundle"), statement, links)
        for port in ("not-a-port", "65536"):
            with self.subTest(port=port), self.assertRaisesRegex(ValueError, "bundle.*port"):
                release_copy((qualified + version + targets).replace(
                    "release.example/v9.8.7/bundle", f"release.example:{port}/v9.8.7/bundle"
                ))
        ported_bundle = "https://release.example:8443/v9.8.7/bundle"
        _, ported_links = release_copy((qualified + version + targets).replace(
            "https://release.example/v9.8.7/bundle", ported_bundle
        ))
        self.assertEqual(ported_links["Public bundle"], ported_bundle)
        for name, declaration, error in (
            ("missing version", qualified + targets, "concrete version"),
            ("moving version", qualified + version.replace("v9.8.7", "latest") + targets, "concrete version"),
            ("wrong version", qualified + version + targets.replace("v9.8.7/bundle", "v9.8.6/bundle"), "bundle"),
            ("unversioned", qualified + version + targets.replace("v9.8.7/bundle", "latest/bundle"), "bundle"),
            ("prerelease with targets", 'status = "prerelease"\n' + version + targets, "must not declare"),
            ("unknown state", 'status = "pending"', "status must be"),
        ):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, error):
                release_copy(declaration)
        for omitted in targets.splitlines()[1:]:
            with self.subTest(omitted=omitted), self.assertRaisesRegex(ValueError, "target keys"):
                release_copy(qualified + version + targets.replace(omitted + "\n", ""))

    def test_truthful_prerelease_prose_does_not_trigger_the_release_gate(self) -> None:
        statement, links = release_copy('status = "prerelease"')
        self.assertEqual(links, {})
        about = (
            "# About\n\n"
            "There is no public install command for BrewMDM.\n\n"
            f"{HEADING}\n\n{PRERELEASE}\n\n"
            "## Follow the project\n\n"
            "Operators cannot download a packaged release today.\n\n"
            "Self-host support does not mean the public bundle is ready.\n"
        )
        self.assert_about_markdown(about, statement, links)
        self.assert_about_html(markdown.markdown(about, extensions=["toc"]), statement, links)


class PageSelectionTests(unittest.TestCase):
    """The gate checks exactly the pages the site config builds."""

    def build_variant(self, tmp: Path, config_extra: str) -> Path:
        for name in ("docs", "overrides"):
            shutil.copytree(ROOT / name, tmp / name)
        config = read("zensical.toml").replace('docs_dir = "docs"', 'docs_dir = "docs"\n' + config_extra, 1)
        (tmp / "zensical.toml").write_text(config, encoding="utf-8")
        subprocess.run(
            [str(Path(sys.executable).parent / "zensical"), "build", "--clean", "-f", "zensical.toml"],
            cwd=tmp,
            check=True,
            capture_output=True,
            text=True,
        )
        return tmp / "site"

    def test_about_excluded_by_the_site_config_fails_the_gate(self) -> None:
        declaration = read("release-status.toml")
        with tempfile.TemporaryDirectory() as tmp:
            site = self.build_variant(Path(tmp), 'exclude_docs = "about.md"')
            self.assertFalse((site / "about").exists(), "the config must really exclude About")
            problems = check(site, declaration, worker_markdown())
        self.assertTrue(any("does not build the About page" in p for p in problems), problems)

    def test_availability_copy_on_any_built_page_other_than_about_fails(self) -> None:
        declaration = read("release-status.toml")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            site = self.build_variant(root, "")
            extra = site / "extra" / "index.html"
            extra.parent.mkdir()
            extra.write_text(f"<html><body><p>BrewMDM v1.2.3 is {AVAILABILITY}.</p></body></html>", encoding="utf-8")
            problems = check(site, declaration, worker_markdown())
        self.assertTrue(any(p.startswith("/extra/ says") for p in problems), problems)

    def test_the_committed_site_passes(self) -> None:
        self.assertEqual(check(build_site(), read("release-status.toml"), worker_markdown()), [])


class ColdEntryPointTests(unittest.TestCase):
    def test_default_entry_point_makes_no_network_call(self) -> None:
        """Run the script as invoked by `just release-copy` with every socket refused."""
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "sitecustomize.py").write_text(
                "import socket\n"
                "def refuse(*a, **k):\n"
                "    raise OSError('network denied by the test')\n"
                "socket.socket.connect = refuse\n"
                "socket.socket.connect_ex = refuse\n"
                "socket.getaddrinfo = refuse\n"
                "socket.create_connection = refuse\n",
                encoding="utf-8",
            )
            env = {**os.environ, "PYTHONPATH": tmp}
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "check_release_copy.py")],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("network denied", result.stderr)
