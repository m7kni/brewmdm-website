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


def main() -> None:
    sitemap = SITE / "sitemap.xml"
    ET.register_namespace("", NS)
    tree = ET.parse(sitemap)
    root = tree.getroot()
    lastmod = subprocess.run(
        ["git", "log", "-1", "--format=%cs"], cwd=ROOT, check=True,
        capture_output=True, text=True,
    ).stdout.strip()
    for url in list(root.findall(f"{{{NS}}}url")):
        loc = url.findtext(f"{{{NS}}}loc")
        parser = RobotsParser()
        parser.feed(page_path(loc).read_text(encoding="utf-8"))
        if parser.noindex:
            root.remove(url)
            continue
        ET.SubElement(url, f"{{{NS}}}lastmod").text = lastmod
    ET.indent(tree, space="  ")
    tree.write(sitemap, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    main()
