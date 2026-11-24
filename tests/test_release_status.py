"""Offline checks for the declared public self-host release, not a prose classifier."""

from html import unescape
import json
import re
import tomllib
import unittest
from urllib.parse import unquote, urlsplit

import markdown
from test_site_contract import build_site, read, text_content


PRERELEASE = "BrewMDM is pre-release. There is no public self-host download yet."
HEADING = "## Self-host release status"
LABELS = {
    "bundle": "Public bundle",
    "platforms": "Supported platforms",
    "sizing": "Sizing statement",
    "provenance": "Image provenance",
    "runbooks": "Operator runbooks",
    "limitations": "Limitations",
}


def release_copy(declaration: str) -> tuple[str, dict[str, str]]:
    """Return the statement and links required in the canonical About section."""
    data = tomllib.loads(declaration)
    status = data.get("status")
    if status == "prerelease":
        if data.keys() != {"status"}:
            raise ValueError("prerelease must not declare a version or release targets")
        return PRERELEASE, {}
    if status != "qualified":
        raise ValueError("status must be prerelease or qualified")
    version = data.get("version")
    if not isinstance(version, str) or not re.fullmatch(r"v?[0-9]+\.[0-9]+\.[0-9]+", version):
        raise ValueError("qualified release needs a concrete version")
    targets = data.get("targets")
    if data.keys() != {"status", "version", "targets"} or not isinstance(targets, dict):
        raise ValueError("qualified release needs version and targets only")
    if targets.keys() != LABELS.keys():
        raise ValueError("qualified release target keys must be: " + ", ".join(LABELS))
    for key, target in targets.items():
        if not isinstance(target, str) or re.search(r"[\s\x00-\x1f\x7f\\]", target):
            raise ValueError(f"{key} must be a versioned HTTPS URL")
        url = urlsplit(target)
        segments = unquote(url.path).split("/")
        if (
            url.scheme != "https"
            or not url.hostname
            or url.username is not None
            or url.query
            or version not in url.path.split("/")
            or {".", ".."}.intersection(segments)
        ):
            raise ValueError(f"{key} must be a versioned HTTPS URL for {version}")
        try:
            _ = url.port  # urlsplit defers port validation until this property is read.
        except ValueError as exc:
            raise ValueError(f"{key} has an invalid HTTPS port") from exc
    if len(set(targets.values())) != len(LABELS):
        raise ValueError("qualified release needs distinct targets")
    return f"BrewMDM {version} is available for self-hosting.", {
        label: targets[key] for key, label in LABELS.items()
    }


def worker_markdown() -> dict[str, str]:
    # Check the committed response body, not a fresh render that could hide drift.
    module = read("worker", "markdown.generated.ts")
    return json.loads(module.split(" = ", 1)[1].removesuffix(",\n};\n") + "}")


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
