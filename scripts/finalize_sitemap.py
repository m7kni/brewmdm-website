#!/usr/bin/env python3
"""Remove noindex pages from Zensical's sitemap and add stable lastmod dates."""

from html.parser import HTMLParser
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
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
    return SITE / (path.lstrip("/") or "index.html") / "index.html" if path != "/" else SITE / "index.html"


def source_path(url: str) -> Path:
    slug = urlparse(url).path.strip("/") or "index"
    return ROOT / "docs" / f"{slug}.md"


def git_date(path: Path) -> str:
    date = subprocess.run(
        ["git", "log", "-1", "--format=%cs", "--", str(path.relative_to(ROOT))],
        cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()
    if not date:
        raise RuntimeError(f"no Git date for sitemap source {path.relative_to(ROOT)}")
    return date


def main() -> None:
    sitemap = SITE / "sitemap.xml"
    ET.register_namespace("", NS)
    tree = ET.parse(sitemap)
    root = tree.getroot()
    for url in list(root.findall(f"{{{NS}}}url")):
        loc = url.findtext(f"{{{NS}}}loc")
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
