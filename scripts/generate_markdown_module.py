"""Derive the Markdown representation of each negotiable page from its source.

`worker/markdown.generated.ts` is what the Worker returns to a client that asked
for `text/markdown`. It is generated rather than hand-written so the Markdown
cannot drift from the HTML it is supposed to be a representation *of* — the
whole point of content negotiation is that both variants say the same thing.

Two shapes of source, because the site has two shapes of page:

* `about.md`, `contact.md` and `privacy.md` are ordinary Markdown documents.
  They are used as-is with the YAML front matter removed.
* `index.md` is a designed landing page written as HTML inside a Markdown file,
  so its raw bytes are markup rather than prose. Its headings and paragraphs are
  extracted in document order instead. Anything inside a `<form>` or `<footer>`,
  and anything `aria-hidden`, is chrome rather than content and is dropped.

Run it with `just gen`. `tests/test_site_contract.py` calls
`generate()` directly and fails if the committed file differs, so the producing
step is what the test asserts on rather than a build artefact left lying around.
"""

from __future__ import annotations

from html.parser import HTMLParser
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "worker" / "markdown.generated.ts"

# Canonical path -> source file. The key is the URL the Worker negotiates on;
# the Markdown twin is also served at the `.md` sibling named in worker/site.ts.
PAGES: dict[str, str] = {
    "/": "docs/index.md",
    "/about/": "docs/about.md",
    "/contact/": "docs/contact.md",
    "/privacy/": "docs/privacy.md",
}

FRONT_MATTER = re.compile(r"\A---\r?\n.*?\r?\n---\r?\n", re.DOTALL)

FOOTER = """
---

This is the Markdown representation of <{url}>. The same content is served as
HTML at that address; ask for it with `Accept: text/markdown` to get this
instead. See <https://brewmdm.app/llms.txt> for what this site is for and how to
call it.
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

    CONTENT_TAGS = {"h1", "h2", "h3", "h4", "p"}
    # A form is an interaction and a footer is chrome. Neither is content, and
    # both contain text that reads as nonsense out of context.
    SKIP_TAGS = {"form", "footer", "svg", "button", "label"}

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
        lines.append(f"{levels[tag]} {text}" if tag in levels else text)
        lines.append("")
    return "\n".join(lines).strip() + "\n"


def render(path: str, source_path: Path) -> str:
    raw = source_path.read_text(encoding="utf-8")
    meta, body = strip_front_matter(raw)
    if source_path.name == "index.md":
        # The page's own h1 is the headline and it is the only h1 the Markdown
        # gets. The description goes under it as a blockquote, matching the
        # summary line every other agent-facing file on this site opens with,
        # and the footer's links are re-stated because the footer itself is
        # chrome and does not survive extraction.
        body = landing_page_to_markdown(body)
        body = (
            f"{body}\n"
            "## Pages\n\n"
            "- [How it works](https://brewmdm.app/how-it-works/) - why it exists and the three steps.\n"
            "- [About](https://brewmdm.app/about/) - scope, release state and the company behind it.\n"
            "- [Contact](https://brewmdm.app/contact/) - general, security, press and data protection.\n"
            "- [Privacy](https://brewmdm.app/privacy/) - what the launch list stores.\n"
        )
        description = meta.get("description", "")
        if description:
            first_break = body.index("\n")
            body = f"{body[:first_break]}\n\n> {description}\n{body[first_break:]}"
    body = body.rstrip() + "\n" + FOOTER.format(url=f"https://brewmdm.app{path}")
    # Extraction leaves runs of blank lines where chrome was dropped.
    return re.sub(r"\n{3,}", "\n\n", body).strip() + "\n"


def generate() -> str:
    """Return the exact contents `worker/markdown.generated.ts` should have."""
    entries = {path: render(path, ROOT / source) for path, source in PAGES.items()}
    entries["404"] = (ROOT / "worker" / "markdown" / "not-found.md").read_text(encoding="utf-8").strip() + "\n"

    body = ",\n".join(
        f"  {json.dumps(key)}: {json.dumps(value)}" for key, value in entries.items()
    )
    return (
        "// GENERATED BY scripts/generate_markdown_module.py -- DO NOT EDIT.\n"
        "//\n"
        "// Regenerate with `just gen` after changing any page under\n"
        "// docs/ or worker/markdown/. tests/test_site_contract.py re-runs the\n"
        "// generator and fails if this file is stale, so a forgotten regenerate\n"
        "// is a red build rather than a Markdown variant that quietly disagrees\n"
        "// with the HTML one.\n"
        "\n"
        "/** Markdown representation of each negotiable page, keyed by canonical path. */\n"
        "export const MARKDOWN: Record<string, string> = {\n"
        f"{body},\n"
        "};\n"
    )


if __name__ == "__main__":
    OUTPUT.write_text(generate(), encoding="utf-8")
    print(f"wrote {OUTPUT.relative_to(ROOT)}")
