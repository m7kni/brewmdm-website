"""Write the Markdown twin of each content page next to its page in the built site.

A twin is a plain file, `site/about/index.md` beside `site/about/index.html`, so
the static asset server returns it with no Worker in front. It is derived from the
page's own source rather than written by hand, so the Markdown cannot drift from
the HTML it is a representation of.

Two shapes of source, because the site has two shapes of page:

* every page but the landing page is an ordinary Markdown document. It is used
  as-is with the YAML front matter and any inline `<span>` styling removed.
* `index.md` is a designed landing page written as HTML inside a Markdown file,
  so its raw bytes are markup rather than prose. Its headings and paragraphs are
  extracted in document order instead. Anything inside a `<footer>`, and anything
  `aria-hidden`, is chrome rather than content and is dropped.

Run it after the Zensical build, because `zensical build --clean` wipes `site/`:
`just site` does both. Zensical would publish a stray .md under `docs/` as a page
of its own, which is why the twins are written here and not kept in the sources.

    python scripts/markdown_twins.py [SITE_DIR]
"""

from __future__ import annotations

import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Canonical path -> source file. The twin is published at `<path>index.md`.
PAGES: dict[str, str] = {
    "/": "docs/index.md",
    "/features/": "docs/features.md",
    "/changelog/": "docs/changelog/index.md",
    "/changelog/2026-12-23-the-story-so-far/": "docs/changelog/2026-12-23-the-story-so-far.md",
    "/changelog/2026-09-22-public-surfaces/": "docs/changelog/2026-09-22-public-surfaces.md",
    "/status/": "docs/status.md",
    "/about/": "docs/about.md",
    "/contact/": "docs/contact.md",
    "/privacy/": "docs/privacy.md",
}

FRONT_MATTER = re.compile(r"\A---\r?\n.*?\r?\n---\r?\n", re.DOTALL)

# The feature tables mark each state with a styling span. The words inside it are
# content, the tags are not.
SPAN_TAG = re.compile(r"</?span\b[^>]*>")
# Screenshots and the aria-hidden diagram are pictures, and the div lines are
# layout. None of them is content in a plain document.
PICTURE = re.compile(r'<figure\b.*?</figure>|<div[^>]*aria-hidden="true">.*?</div>', re.DOTALL)
DIV_LINE = re.compile(r"^</?div\b[^>]*>\n", re.MULTILINE)
# An icon on its own line, or ahead of a heading's words.
ICON = re.compile(r"<span[^>]*brew-ico[^>]*></span>")

FOOTER = """
---

This is the Markdown version of <{url}>, which serves the same content as HTML.
See <https://brewmdm.app/llms.txt> for what this site is for and how to use it.
"""


def strip_front_matter(text: str) -> tuple[dict[str, str], str]:
    """Split a page into its front matter (title/description only) and its body."""
    match = FRONT_MATTER.match(text)
    if not match:
        return {}, text
    meta: dict[str, str] = {}
    for line in match.group(0).splitlines():
        for key in ("title", "description"):
            prefix = f"{key}: "
            if line.startswith(prefix):
                meta[key] = line[len(prefix) :].strip().strip('"')
    return meta, text[match.end() :].lstrip("\n")


class LandingPageExtractor(HTMLParser):
    """Pull the prose out of the landing page's markup, in document order."""

    CONTENT_TAGS = frozenset({"h1", "h2", "h3", "h4", "p"})
    # A footer and the controls in it are chrome, not content, and read as
    # nonsense out of context.
    SKIP_TAGS = frozenset({"form", "footer", "svg", "button", "label"})

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[tuple[str, str]] = []
        self._skip_depth = 0
        self._capture: str | None = None
        self._buffer: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if self._skip_depth or tag in self.SKIP_TAGS or "aria-hidden" in attributes:
            # Nested identical tags have to be counted, or the first closing tag
            # would end the skip while still inside the skipped subtree.
            if tag in self.SKIP_TAGS or "aria-hidden" in attributes or self._skip_depth:
                self._skip_depth += 1
            return
        if tag in self.CONTENT_TAGS:
            self._capture = tag
            self._buffer = []

    def handle_endtag(self, tag: str) -> None:
        if self._skip_depth:
            self._skip_depth -= 1
            return
        if self._capture == tag:
            text = re.sub(r"\s+", " ", "".join(self._buffer)).strip()
            if text:
                self.blocks.append((tag, text))
            self._capture = None
            self._buffer = []

    def handle_data(self, data: str) -> None:
        if not self._skip_depth and self._capture:
            self._buffer.append(data)


def landing_page_to_markdown(source: str) -> str:
    extractor = LandingPageExtractor()
    extractor.feed(source)
    levels = {"h1": "#", "h2": "##", "h3": "###", "h4": "####"}
    lines: list[str] = []
    # Everything above the h1 is masthead: the wordmark, the "Coming soon" pill
    # and the eyebrow line. Read on its own, ahead of the headline, it is noise.
    blocks = extractor.blocks
    for index, (tag, _) in enumerate(blocks):
        if tag == "h1":
            blocks = blocks[index:]
            break
    for tag, text in blocks:
        lines.extend((f"{levels[tag]} {text}" if tag in levels else text, ""))
    return "\n".join(lines).strip() + "\n"


def render(path: str, source_path: Path) -> str:
    raw = source_path.read_text(encoding="utf-8")
    meta, body = strip_front_matter(raw)
    if path == "/":
        # The page's own h1 is the headline and it is the only h1 the Markdown
        # gets. The description goes under it as a blockquote, matching the
        # summary line every other agent-facing file on this site opens with,
        # and the footer's links are re-stated because the footer itself is
        # chrome and does not survive extraction.
        body = landing_page_to_markdown(body)
        body = (
            f"{body}\n"
            "## Pages\n\n"
            "- [Features](https://brewmdm.app/features/) - what is built, in progress and planned.\n"
            "- [Changelog](https://brewmdm.app/changelog/) - dated release notes and website updates.\n"
            "- [Status](https://brewmdm.app/status/) - public availability information.\n"
            "- [About](https://brewmdm.app/about/) - scope, release state and the company behind it.\n"
            "- [Contact](https://brewmdm.app/contact/) - general, security, press and data protection.\n"
            "- [Privacy](https://brewmdm.app/privacy/) - what the site measures and what the software reports.\n"
        )
        description = meta.get("description", "")
        if description:
            first_break = body.index("\n")
            body = f"{body[:first_break]}\n\n> {description}\n{body[first_break:]}"
    else:
        body = DIV_LINE.sub("", PICTURE.sub("", body))
        body = SPAN_TAG.sub("", ICON.sub("", body))
    body = body.rstrip() + "\n" + FOOTER.format(url=f"https://brewmdm.app{path}")
    # Extraction leaves runs of blank lines where chrome was dropped.
    return re.sub(r"\n{3,}", "\n\n", body).strip() + "\n"


def twin_path(site: Path, path: str) -> Path:
    """Where the twin of a canonical page path (`/about/`) is published."""
    return site / path.strip("/") / "index.md"


def generate() -> dict[str, str]:
    """Return the Markdown twin of every content page, keyed by canonical path."""
    return {path: render(path, ROOT / source) for path, source in PAGES.items()}


def write(site: Path) -> list[Path]:
    """Write every twin into a built site and return the files written."""
    written = []
    for path, text in generate().items():
        target = twin_path(site, path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        written.append(target)
    return written


if __name__ == "__main__":
    site_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "site"
    if not site_dir.is_dir():
        raise SystemExit(f"{site_dir} is not a built site: run zensical build first")
    for target in write(site_dir):
        print(f"wrote {target.relative_to(site_dir)}")
