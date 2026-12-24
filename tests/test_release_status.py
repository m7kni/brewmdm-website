"""Offline checks for the declared public self-host release, not a prose classifier."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from html import unescape
from pathlib import Path

import markdown
from test_site_contract import ROOT, build_site, read, text_content

from scripts import markdown_twins
from scripts.check_release_copy import (
    AVAILABILITY,
    HEADING,
    LABELS,
    PRERELEASE,
    check,
    release_copy,
)
from scripts.check_release_copy import (
    markdown_twins as published_twins,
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
        section = re.search(
            r'<h2 id="self-host-release-status">.*?</h2>(.*?)<h2\b', page, re.DOTALL
        )
        if section is None:
            self.fail(f"missing {HEADING} section in built About page")
        body = section.group(1)
        actual = re.findall(r'<a href="([^"]+)">([^<]+)</a>', body)
        actual_links = [(unescape(label), unescape(url)) for url, label in actual]
        self.assertCountEqual(actual_links, list(links.items()))
        self.assertEqual(
            text_content("<body>" + body),
            " ".join([statement, *(label for label, _ in actual_links)]),
        )

    def test_about_section_ends_at_the_next_second_level_heading(self) -> None:
        markdown_page = "## Before\nOld\n## Self-host release status\n\nCurrent\n\n## After\nOther"
        html_page = (
            '<h2>Before</h2>Old<h2 id="self-host-release-status">Self-host release status</h2>'
            '<p>Current</p><h2 id="after">After</h2>Other'
        )
        self.assert_about_markdown(markdown_page, "Current", {})
        self.assert_about_html(html_page, "Current", {})

    def test_declared_release_status_reaches_public_output(self) -> None:
        declaration = read("release-status.toml")
        statement, links = release_copy(declaration)
        site = build_site()
        markdown = published_twins(build_site())
        self.assert_about_markdown(markdown["/about/"], statement, links)
        self.assert_about_html(
            (site / "about" / "index.html").read_text(encoding="utf-8"), statement, links
        )
        if tomllib.loads(declaration)["status"] == "prerelease":
            homepage = (site / "index.html").read_text(encoding="utf-8")
            self.assertIn(PRERELEASE, text_content(homepage))
            self.assertIn(PRERELEASE, markdown["/"])
            llms = " ".join((site / "llms.txt").read_text(encoding="utf-8").split())
            self.assertIn("it is not released. There is no download", llms)
            block = re.search(
                r'<script type="application/ld\+json">(.*?)</script>', homepage, re.DOTALL
            )
            if block is None:
                self.fail("missing homepage JSON-LD block")
            software = next(
                node
                for node in json.loads(block.group(1))["@graph"]
                if node["@type"] == "SoftwareApplication"
            )
            self.assertEqual(
                software["releaseNotes"], "Pre-release. Not yet available to download."
            )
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
                release_copy(
                    (qualified + version + targets).replace(
                        "release.example/v9.8.7/bundle", f"release.example:{port}/v9.8.7/bundle"
                    )
                )
        ported_bundle = "https://release.example:8443/v9.8.7/bundle"
        _, ported_links = release_copy(
            (qualified + version + targets).replace(
                "https://release.example/v9.8.7/bundle", ported_bundle
            )
        )
        self.assertEqual(ported_links["Public bundle"], ported_bundle)
        for name, declaration, error in (
            ("missing version", qualified + targets, "concrete version"),
            (
                "moving version",
                qualified + version.replace("v9.8.7", "latest") + targets,
                "concrete version",
            ),
            (
                "wrong version",
                qualified + version + targets.replace("v9.8.7/bundle", "v9.8.6/bundle"),
                "bundle",
            ),
            (
                "unversioned",
                qualified + version + targets.replace("v9.8.7/bundle", "latest/bundle"),
                "bundle",
            ),
            (
                "prerelease with targets",
                'status = "prerelease"\n' + version + targets,
                "must not declare",
            ),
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
        config = read("zensical.toml").replace(
            'docs_dir = "docs"', 'docs_dir = "docs"\n' + config_extra, 1
        )
        (tmp / "zensical.toml").write_text(config, encoding="utf-8")
        subprocess.run(
            [
                str(Path(sys.executable).parent / "zensical"),
                "build",
                "--clean",
                "-f",
                "zensical.toml",
            ],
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
            problems = check(site, declaration, published_twins(build_site()))
        self.assertTrue(any("does not build the About page" in p for p in problems), problems)

    def test_availability_copy_on_any_built_page_other_than_about_fails(self) -> None:
        declaration = read("release-status.toml")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            site = self.build_variant(root, "")
            extra = site / "extra" / "index.html"
            extra.parent.mkdir()
            extra.write_text(
                f"<html><body><p>BrewMDM v1.2.3 is {AVAILABILITY}.</p></body></html>",
                encoding="utf-8",
            )
            problems = check(site, declaration, published_twins(build_site()))
        self.assertTrue(any(p.startswith("/extra/ says") for p in problems), problems)

    def test_a_correct_qualified_release_passes_the_whole_gate(self) -> None:
        version = "v9.8.7"
        keys = list(LABELS)
        body = "".join(f'{key} = "https://release.example/{version}/{key}"\n' for key in keys)
        declaration = f'status = "qualified"\nversion = "{version}"\n[targets]\n{body}'
        statement, links = release_copy(declaration)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("docs", "overrides"):
                shutil.copytree(ROOT / name, root / name)
            about = root / "docs" / "about.md"
            source = about.read_text(encoding="utf-8")
            section = "\n".join(
                [statement, "", *(f"- [{label}]({url})" for label, url in links.items())]
            )
            self.assertIn(PRERELEASE, source)
            about.write_text(source.replace(PRERELEASE, section, 1), encoding="utf-8")
            shutil.copy(ROOT / "zensical.toml", root / "zensical.toml")
            subprocess.run(
                [
                    str(Path(sys.executable).parent / "zensical"),
                    "build",
                    "--clean",
                    "-f",
                    "zensical.toml",
                ],
                cwd=root,
                check=True,
                capture_output=True,
                text=True,
            )
            site = root / "site"
            self.assertIn(AVAILABILITY, (site / "search.json").read_text(encoding="utf-8"))
            twin = dict(published_twins(build_site()))
            twin["/about/"] = markdown_twins.render("/about/", about)
            self.assertEqual(check(site, declaration, twin), [])

    def test_the_committed_site_passes(self) -> None:
        self.assertEqual(
            check(build_site(), read("release-status.toml"), published_twins(build_site())), []
        )


class ClaimScanTests(unittest.TestCase):
    """The availability sentence is found however it is cased, spaced, escaped or placed."""

    def scan(self, mutate) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp) / "site"
            shutil.copytree(build_site(), site)
            twin = dict(published_twins(build_site()))
            mutate(site, twin)
            return check(site, read("release-status.toml"), twin)

    def append_html(self, name: str, fragment: str):
        def mutate(site: Path, twin: dict[str, str]) -> None:
            page = site / name
            page.write_text(
                page.read_text(encoding="utf-8").replace("</body>", fragment + "</body>", 1),
                encoding="utf-8",
            )

        return mutate

    def test_match_is_case_insensitive_and_survives_entities_and_whitespace(self) -> None:
        for name, fragment in (
            ("capitalised", "<p>Available for self-hosting: BrewMDM v1.2.3.</p>"),
            ("shouting", "<p>AVAILABLE FOR SELF-HOSTING</p>"),
            ("nbsp", "<p>available&nbsp;for&nbsp;self-hosting</p>"),
            ("numeric nbsp", "<p>available&#160;for self-hosting</p>"),
            ("split by newline", "<p>available\n  for\tself-hosting</p>"),
        ):
            with self.subTest(name=name):
                problems = self.scan(self.append_html("index.html", fragment))
                self.assertTrue(any(p.startswith("/ ") for p in problems), problems)

    def test_head_metadata_is_scanned(self) -> None:
        def mutate(site: Path, twin: dict[str, str]) -> None:
            page = site / "contact" / "index.html"
            markup = page.read_text(encoding="utf-8")
            marker = '<meta name="description" content="'
            self.assertIn(marker, markup)
            page.write_text(
                markup.replace(marker, marker + "Available for self-hosting. ", 1), encoding="utf-8"
            )

        problems = self.scan(mutate)
        self.assertTrue(any(p.startswith("/contact/ ") for p in problems), problems)

    def test_every_published_text_output_is_scanned(self) -> None:
        for name in ("llms.txt", "feed.xml", "manifest.json", "notes.md"):
            with self.subTest(name=name):

                def mutate(site: Path, twin: dict[str, str], name: str = name) -> None:
                    (site / name).write_text(
                        "BrewMDM is Available for self-hosting.\n", encoding="utf-8"
                    )

                problems = self.scan(mutate)
                self.assertTrue(any(p.startswith(f"/{name} ") for p in problems), problems)

    def test_markdown_twin_is_scanned_case_insensitively(self) -> None:
        def mutate(site: Path, twin: dict[str, str]) -> None:
            twin["/contact/"] += "\nAVAILABLE FOR SELF-HOSTING\n"

        problems = self.scan(mutate)
        self.assertTrue(any("Markdown twin /contact/" in p for p in problems), problems)

    def test_look_alike_and_invisible_characters_are_normalised(self) -> None:
        for name, phrase in (
            ("non-breaking hyphen", "available for self\N{NON-BREAKING HYPHEN}hosting"),
            ("en dash", "available for self\N{EN DASH}hosting"),
            ("soft hyphen", "available for self\N{SOFT HYPHEN}-hosting"),
            ("zero width", "avail\N{ZERO WIDTH SPACE}able for self-host\N{WORD JOINER}ing"),
            ("fullwidth", "\N{FULLWIDTH LATIN SMALL LETTER A}vailable for self-hosting"),
        ):
            with self.subTest(name=name):
                problems = self.scan(self.append_html("index.html", f"<p>{phrase}</p>"))
                self.assertTrue(any(p.startswith("/ ") for p in problems), problems)

    def test_every_attribute_value_is_scanned_whatever_its_name_or_quoting(self) -> None:
        for name, fragment in (
            ("placeholder", '<input placeholder="Available for self-hosting">'),
            ("single quoted", "<img alt='Available for self-hosting'>"),
            ("unquoted", "<p data-x=available&nbsp;for&nbsp;self-hosting>x</p>"),
            ("comment", "<!-- Available for self-hosting -->"),
        ):
            with self.subTest(name=name):
                problems = self.scan(self.append_html("index.html", fragment))
                self.assertTrue(any(p.startswith("/ ") for p in problems), problems)

    def test_non_utf8_text_outputs_are_decoded_not_skipped(self) -> None:
        phrase = "Available for self-hosting"
        for name, payload in (
            ("utf16.txt", ("\N{ZERO WIDTH NO-BREAK SPACE}" + phrase).encode("utf-16")),
            ("latin1.txt", ("caf\N{LATIN SMALL LETTER E WITH ACUTE} " + phrase).encode("latin-1")),
        ):
            with self.subTest(name=name):

                def mutate(
                    site: Path, twin: dict[str, str], name: str = name, payload: bytes = payload
                ) -> None:
                    (site / name).write_bytes(payload)

                problems = self.scan(mutate)
                self.assertTrue(any(p.startswith(f"/{name} ") for p in problems), problems)

    def test_search_index_allows_only_the_about_release_section(self) -> None:
        def mutate(site: Path, twin: dict[str, str]) -> None:
            index = json.loads((site / "search.json").read_text(encoding="utf-8"))
            index["items"][0]["text"] += " Available for self-hosting"
            (site / "search.json").write_text(json.dumps(index), encoding="utf-8")

        problems = self.scan(mutate)
        self.assertTrue(any(p.startswith("/search.json ") for p in problems), problems)

    def test_idna_hosts_count_as_one_target(self) -> None:
        keys = list(LABELS)
        targets = {key: f"https://release.example/v9.8.7/{key}" for key in keys}
        targets["bundle"] = (
            "https://b\N{LATIN SMALL LETTER U WITH DIAERESIS}cher.example/v9.8.7/bundle"
        )
        targets["platforms"] = "https://xn--bcher-kva.example/v9.8.7/bundle"
        body = "".join(f'{key} = "{url}"\n' for key, url in targets.items())
        with self.assertRaisesRegex(ValueError, "distinct"):
            release_copy(f'status = "qualified"\nversion = "v9.8.7"\n[targets]\n{body}')

    def test_distinct_targets_are_counted_after_normalisation(self) -> None:
        keys = list(LABELS)
        base = "https://release.example/v9.8.7/bundle"
        for name, variant in (
            ("fragment", base + "#other"),
            ("trailing slash", base + "/"),
            ("host case", "https://Release.Example/v9.8.7/bundle"),
            ("default port", "https://release.example:443/v9.8.7/bundle"),
            ("trailing dot", "https://release.example./v9.8.7/bundle"),
            ("double slash", "https://release.example/v9.8.7//bundle"),
            ("percent-encoded unreserved", "https://release.example/v9.8.7/%62undle"),
        ):
            targets = {key: f"https://release.example/v9.8.7/{key}" for key in keys}
            targets["bundle"] = base
            targets["platforms"] = variant
            body = "".join(f'{key} = "{url}"\n' for key, url in targets.items())
            declaration = f'status = "qualified"\nversion = "v9.8.7"\n[targets]\n{body}'
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "distinct"):
                release_copy(declaration)


class ConcurrentRunTests(unittest.TestCase):
    def test_three_runs_at_once_all_pass(self) -> None:
        command = [sys.executable, str(ROOT / "scripts" / "check_release_copy.py")]
        runs = [
            subprocess.Popen(
                command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
            )
            for _ in range(3)
        ]
        for run in runs:
            _, err = run.communicate()
            self.assertEqual(run.returncode, 0, err)


class ColdEntryPointTests(unittest.TestCase):
    def test_real_entry_point_makes_no_network_call(self) -> None:
        """Run the locked release-copy entry point with sockets and network commands refused.

        Every refusal is logged to a file, so a caller that swallows the error still fails the test.
        This covers Python-level sockets in the script, its children and uv's Python; the bwrap
        --unshare-net run in the pull request covers the kernel level. os.system and os.exec* are
        not guarded here, so that run is the proof for them.
        """
        uv = shutil.which("uv")
        if uv is None:
            self.fail("uv is required")
        with tempfile.TemporaryDirectory() as tmp:
            refusals = Path(tmp, "refusals.log")
            Path(tmp, "sitecustomize.py").write_text(
                "import os, socket, subprocess\n"
                "LOG = os.environ['NETWORK_REFUSAL_LOG']\n"
                "def refuse(what):\n"
                "    def deny(*a, **k):\n"
                "        open(LOG, 'a').write(what + '\\n')\n"
                "        raise OSError('network denied by the test')\n"
                "    return deny\n"
                "for name in ('connect', 'connect_ex', 'sendto'):\n"
                "    setattr(socket.socket, name, refuse('socket.' + name))\n"
                "for name in ('getaddrinfo', 'gethostbyname', 'create_connection'):\n"
                "    setattr(socket, name, refuse('socket.' + name))\n"
                "ALLOWED = {'zensical', 'python', 'python3', 'python3.15'}\n"
                "_init = subprocess.Popen.__init__\n"
                "def guarded(self, args, *a, **k):\n"
                "    argv = [args] if isinstance(args, (str, bytes, os.PathLike)) else list(args)\n"
                "    if os.path.basename(os.fsdecode(argv[0])) not in ALLOWED:\n"
                "        refuse('subprocess ' + os.fsdecode(argv[0]))()\n"
                "    _init(self, args, *a, **k)\n"
                "subprocess.Popen.__init__ = guarded\n",
                encoding="utf-8",
            )
            env = {**os.environ, "PYTHONPATH": tmp, "NETWORK_REFUSAL_LOG": str(refusals)}
            result = subprocess.run(
                [uv, "run", "--locked", "--offline", "python", "scripts/check_release_copy.py"],
                cwd=ROOT,
                check=False,
                env=env,
                capture_output=True,
                text=True,
            )
            log = refusals.read_text(encoding="utf-8") if refusals.exists() else ""
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(log, "", "the entry point attempted network access")
