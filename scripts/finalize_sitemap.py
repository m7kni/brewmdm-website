"""Remove noindex pages from Zensical's sitemap and add stable lastmod dates."""

import subprocess
import xml.etree.ElementTree as ET
from datetime import UTC
from datetime import datetime as date_module
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
NS = "http://www.sitemaps.org/schemas/sitemap/0.9"


class RobotsParser(HTMLParser):
    noindex = False

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag == "meta" and values.get("name", "").lower() == "robots":
            self.noindex |= "noindex" in values.get("content", "").lower().split(", ")


def page_path(url: str) -> Path:
    path = urlparse(url).path
    return (
        SITE / (path.lstrip("/") or "index.html") / "index.html"
        if path != "/"
        else SITE / "index.html"
    )


def source_path(url: str) -> Path:
    slug = urlparse(url).path.strip("/") or "index"
    page = ROOT / "docs" / f"{slug}.md"
    # A section index has a directory URL but its source is index.md. Prefer a
    # direct page when both shapes could exist so /changelog/ keeps mapping to
    # docs/changelog.md should the site ever deliberately choose that layout.
    return page if page.is_file() else ROOT / "docs" / slug / "index.md"


def git_date(path: Path) -> str:
    """The date the page's source was last committed.

    A page added but not yet committed has no Git date at all -- `git log` is
    silent for a path no commit has ever touched, and `git add` does not change
    that. Raising there made the build unrunnable between writing a new page and
    committing it, locally and in a pre-commit gate, for a page that will get a
    real date on its very first commit. So an uncommitted source falls back to
    its own mtime: never absent, never wrong by more than the time it sits
    uncommitted, and superseded by the commit date from then on.
    """
    relative = path.relative_to(ROOT)
    date = subprocess.run(
        ["git", "log", "-1", "--format=%cs", "--", str(relative)],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    if date:
        return date
    if not path.is_file():
        raise RuntimeError(f"no sitemap source at {relative}")
    return date_module.fromtimestamp(path.stat().st_mtime, tz=UTC).strftime("%Y-%m-%d")


def main() -> None:
    sitemap = SITE / "sitemap.xml"
    ET.register_namespace("", NS)
    tree = ET.parse(sitemap)
    root = tree.getroot()
    for url in list(root.findall(f"{{{NS}}}url")):
        loc = url.findtext(f"{{{NS}}}loc")
        if loc is None:
            raise ValueError("sitemap URL entry is missing its loc element")
        parser = RobotsParser()
        parser.feed(page_path(loc).read_text(encoding="utf-8"))
        if parser.noindex:
            root.remove(url)
            continue
        ET.SubElement(url, f"{{{NS}}}lastmod").text = git_date(source_path(loc))
    ET.indent(tree, space="  ")
    tree.write(sitemap, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    main()
