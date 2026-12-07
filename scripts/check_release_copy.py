"""Gate public self-host availability copy on the declared release.

The declaration is `release-status.toml`. Run this with no arguments: it builds the
site with the repository's own Zensical config into a temporary directory, so the
pages it checks are exactly the pages that config publishes (a page the config
excludes is not checked, and an About page it excludes is a failure), writes the
Markdown twins beside them, then checks those pages and twins against the
declaration.

It makes no network call and needs only the standard library plus the pinned
Zensical already in the repository environment.
"""

from __future__ import annotations

import codecs
import fcntl
import json
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unicodedata
from html import unescape
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]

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
# The one phrase a qualified release uses to say the release exists. It may appear
# once, in About's release section, and only when the declaration is qualified.
AVAILABILITY = "available for self-hosting"
CLAIM = re.compile(r"available for self-hosting")


# A tag, with quoted attribute values allowed to contain ">".
TAG = re.compile(r"<(?:\"[^\"]*\"|'[^']*'|[^>\"'])*>")
# Every attribute value, whatever the name or quoting.
ATTRIBUTE = re.compile(r"[^\s=\"'/>]+\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s\"'>]+))")


def normalise(text: str) -> str:
    """Unescape entities, apply NFKC, drop invisible format characters (soft hyphen, zero-width
    characters, bidi controls), map every dash variant to "-", fold whitespace and case."""
    text = unicodedata.normalize("NFKC", unescape(text))
    text = "".join(
        "-" if unicodedata.category(ch) == "Pd" or ch == "\N{MINUS SIGN}" else ch
        for ch in text
        if unicodedata.category(ch) != "Cf"
    )
    return re.sub(r"\s+", " ", text).casefold()


def claims(text: str) -> int:
    return len(CLAIM.findall(normalise(text)))


def html_view(markup: str) -> str:
    """All text a reader, crawler or link preview can get from a page: the head's metadata
    attribute values, script and style bodies and the visible text, tags removed."""
    markup = re.sub(r"<!--(.*?)-->", r" \1 ", markup, flags=re.DOTALL)
    values = []
    for tag in TAG.finditer(markup):
        for match in ATTRIBUTE.finditer(tag.group(0)):
            values.append(next(group for group in match.groups() if group is not None))
    return TAG.sub(" ", markup) + " " + " ".join(values)


UNRESERVED = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~")


def normalise_percent(path: str) -> str:
    """Decode percent-escaped unreserved characters and upper-case the hex of the rest."""

    def fix(match: re.Match[str]) -> str:
        char = chr(int(match.group(1), 16))
        return char if char in UNRESERVED else "%" + match.group(1).upper()

    return re.sub(r"%([0-9A-Fa-f]{2})", fix, path)


def normalised_target(url: str) -> str:
    parts = urlsplit(url)
    host = (parts.hostname or "").rstrip(".")
    try:
        host = host.encode("idna").decode("ascii").lower()
    except UnicodeError as exc:
        raise ValueError(f"{url!r} has an invalid host") from exc
    port = "" if parts.port in (None, 443) else f":{parts.port}"
    path = normalise_percent(re.sub(r"/+", "/", parts.path)).rstrip("/")
    return f"{parts.scheme.lower()}://{host}{port}{path}"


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
    if len({normalised_target(target) for target in targets.values()}) != len(LABELS):
        raise ValueError("qualified release needs distinct targets")
    return f"BrewMDM {version} is {AVAILABILITY}.", {
        label: targets[key] for key, label in LABELS.items()
    }


def text_content(markup: str) -> str:
    """The text a crawler sees with scripting off."""
    body = markup[markup.index("<body") :] if "<body" in markup else markup
    body = re.sub(r"<script.*?</script>", " ", body, flags=re.DOTALL)
    body = re.sub(r"<style.*?</style>", " ", body, flags=re.DOTALL)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body)).strip()


def about_markdown_problems(page: str, statement: str, links: dict[str, str]) -> list[str]:
    _, heading, rest = page.partition(f"\n{HEADING}\n")
    if not heading:
        return [f"Markdown About is missing {HEADING}"]
    section = rest.split("\n## ", 1)[0].strip()
    copy, _, link_list = section.partition("\n\n")
    problems = []
    if copy != statement:
        problems.append(f"Markdown About says {copy!r}, declaration requires {statement!r}")
    if sorted(link_list.splitlines()) != sorted(
        f"- [{label}]({url})" for label, url in links.items()
    ):
        problems.append("Markdown About links differ from the declared targets")
    return problems


def about_html_section(page: str) -> str | None:
    section = re.search(r'<h2 id="self-host-release-status">.*?</h2>(.*?)<h2\b', page, re.DOTALL)
    return section.group(1) if section else None


def about_html_problems(page: str, statement: str, links: dict[str, str]) -> list[str]:
    section = re.search(r'<h2 id="self-host-release-status">.*?</h2>(.*?)<h2\b', page, re.DOTALL)
    if section is None:
        return [f"built About page is missing the {HEADING} section"]
    body = section.group(1)
    actual = [
        (unescape(label), unescape(url))
        for url, label in re.findall(r'<a href="([^"]+)">([^<]+)</a>', body)
    ]
    problems = []
    if sorted(actual) != sorted(links.items()):
        problems.append("built About links differ from the declared targets")
    expected_text = " ".join([statement, *(label for label, _ in actual)])
    if text_content("<body>" + body) != expected_text:
        problems.append("built About section text differs from the declared statement")
    return problems


def site_pages(site: Path) -> dict[str, Path]:
    """Every page of a built site, keyed by its public path."""
    pages = {}
    for html in sorted(site.rglob("*.html")):
        relative = html.relative_to(site).as_posix()
        if relative.endswith("index.html"):
            pages["/" + relative.removesuffix("index.html")] = html
        else:
            pages["/" + relative] = html
    return pages


def decode(raw: bytes) -> str:
    """Decode a published file: BOM-detected UTF-16/32, else UTF-8, else Latin-1 (never fails)."""
    for bom, encoding in (
        (codecs.BOM_UTF32_LE, "utf-32"),
        (codecs.BOM_UTF32_BE, "utf-32"),
        (codecs.BOM_UTF16_LE, "utf-16"),
        (codecs.BOM_UTF16_BE, "utf-16"),
    ):
        if raw.startswith(bom):
            try:
                return raw.decode(encoding)
            except UnicodeError:
                break
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def site_text_outputs(site: Path) -> dict[str, str]:
    """Every published file that is not HTML, decoded as text (llms.txt, XML, JSON, ...)."""
    return {
        "/" + path.relative_to(site).as_posix(): decode(path.read_bytes())
        for path in sorted(site.rglob("*"))
        # The index.md files are the Markdown twins; check() scans them as twins.
        if path.is_file() and path.suffix != ".html" and path.name != "index.md"
    }


RELEASE_LOCATION = "about/#self-host-release-status"


def search_index_claims(text: str) -> tuple[int, int]:
    """Return (claims outside About's release section, claims inside it) for search.json."""
    try:
        items = json.loads(text)["items"]
        entries = [
            (
                str(item.get("location", "")),
                html_view(f"{item.get('title', '')} {item.get('text', '')}"),
            )
            for item in items
        ]
    except ValueError, KeyError, AttributeError, TypeError:
        return claims(text), 0
    inside = sum(claims(view) for location, view in entries if location == RELEASE_LOCATION)
    outside = sum(claims(view) for location, view in entries if location != RELEASE_LOCATION)
    return outside, inside


def check(site: Path, declaration: str, twins: dict[str, str]) -> list[str]:
    """Return every way the built site and Markdown twin disagree with the declaration."""
    try:
        statement, links = release_copy(declaration)
    except ValueError as exc:
        return [f"release-status.toml: {exc}"]
    pages = site_pages(site)
    problems: list[str] = []
    qualified = statement != PRERELEASE
    about = pages.get("/about/")
    section_claims = 0
    if about is None:
        problems.append(
            "the site config does not build the About page that carries the release status"
        )
    else:
        about_markup = decode(about.read_bytes())
        problems += about_html_problems(about_markup, statement, links)
        section_claims = claims(html_view(about_html_section(about_markup) or ""))
    twin = twins.get("/about/")
    twin_section_claims = 0
    if twin is None:
        problems.append("the Markdown twin has no About page")
    else:
        problems += about_markdown_problems(twin, statement, links)
        _, heading, rest = twin.partition(f"\n{HEADING}\n")
        twin_section_claims = claims(rest.split("\n## ", 1)[0]) if heading else 0
    # The sentence is allowed once, inside About's release section, and only when qualified.
    expected_in_section = 1 if qualified else 0
    for path, html in pages.items():
        found = claims(html_view(decode(html.read_bytes())))
        inside = section_claims if path == "/about/" else 0
        if found - inside != 0 or (path == "/about/" and inside != expected_in_section):
            problems.append(
                f"{path} says {AVAILABILITY!r} outside the one place the declaration allows"
            )
    for path, text in site_text_outputs(site).items():
        if path == "/search.json":
            outside, inside = search_index_claims(text)
            if outside or inside != (expected_in_section if about is not None else 0):
                problems.append(
                    f"{path} says {AVAILABILITY!r} outside About's release section entry"
                )
        elif claims(text):
            problems.append(f"{path} says {AVAILABILITY!r}; only About's release section may")
    for path, page in twins.items():
        inside = twin_section_claims if path == "/about/" else 0
        if claims(page) - inside != 0:
            problems.append(
                f"Markdown twin {path} says {AVAILABILITY!r} outside About's release section"
            )
    return problems


def markdown_twins(site: Path) -> dict[str, str]:
    """The Markdown twins in a built site, keyed by the page path they mirror.

    A twin is the `index.md` beside a page's `index.html`, so `/about/index.md` is the
    twin of `/about/`. These are the files that are published, not a fresh render.
    """
    twins = {}
    for path in sorted(site.rglob("index.md")):
        parent = path.parent.relative_to(site).as_posix()
        twins["/" if parent == "." else f"/{parent}/"] = decode(path.read_bytes())
    return twins


def zensical() -> str:
    found = shutil.which("zensical", path=str(Path(sys.executable).parent)) or shutil.which(
        "zensical"
    )
    if not found:
        raise SystemExit("zensical is not installed: run just setup")
    return found


def build_into(output: Path) -> None:
    """Build with the repository config, redirecting only where the output goes."""
    source = (ROOT / "zensical.toml").read_text(encoding="utf-8")
    redirected, count = re.subn(
        r'^site_dir = "site"$',
        f"site_dir = {json.dumps(str(output.relative_to(ROOT)))}",
        source,
        flags=re.MULTILINE,
    )
    if count != 1:
        raise SystemExit('zensical.toml must set site_dir = "site" exactly once')
    # Written beside the real config so its relative docs_dir and custom_dir still resolve.
    handle, name = tempfile.mkstemp(prefix=".release-copy-", suffix=".toml", dir=ROOT)
    scratch = Path(name)
    with open(handle, "w", encoding="utf-8") as out:
        out.write(redirected)
    # `--clean` wipes the shared .cache, so concurrent builds in one checkout take turns.
    try:
        with open(ROOT / ".release-copy-lock", "w", encoding="utf-8") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            subprocess.run(
                [zensical(), "build", "--clean", "-f", str(scratch)],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            )
    finally:
        scratch.unlink(missing_ok=True)


def main() -> int:
    declaration = (ROOT / "release-status.toml").read_text(encoding="utf-8")
    # Zensical refuses a site_dir outside the project root, and `--clean` deletes .cache, so a
    # concurrent run's output must not live there: use a unique dot-directory beside it.
    with tempfile.TemporaryDirectory(prefix=".release-copy-", dir=ROOT) as tmp:
        site = Path(tmp) / "site"
        build_into(site)
        # The twins are part of what the deploy publishes, so they are checked too.
        subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "markdown_twins.py"), str(site)],
            check=True,
            capture_output=True,
            text=True,
        )
        problems = check(site, declaration, markdown_twins(site))
    for problem in problems:
        print(f"release copy: {problem}", file=sys.stderr)
    if not problems:
        print("release copy: public pages match release-status.toml")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
