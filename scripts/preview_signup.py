"""Build and serve a loopback-only signup fixture without Worker bindings."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
# Cloudflare's visible always-pass test widget key. No secret or Siteverify call
# is needed here: a hidden input supplies a local-only token for signup.js.
TEST_SITE_KEY = "1x00000000000000000000AA"
TEST_TOKEN = "local-signup-preview"
TEST_EMAIL = "signup@example.test"
TURNSTILE_SCRIPT = (
    '<script src="https://challenges.cloudflare.com/turnstile/v0/api.js" async defer></script>'
)


def build_preview(workspace: Path) -> Path:
    # A separate project keeps the publish output and Zensical cache untouched.
    shutil.copy2(ROOT / "zensical.toml", workspace)
    for name in ("docs", "overrides"):
        shutil.copytree(ROOT / name, workspace / name)
    template = workspace / "overrides" / "main.html"
    template.write_text(
        template.read_text(encoding="utf-8").replace(TURNSTILE_SCRIPT, ""), encoding="utf-8"
    )
    index = workspace / "docs" / "index.md"
    page, count = re.subn(
        r'(<div [^>]*\bdata-sitekey=")[^"]+("[^>]*></div>)',
        rf"\g<1>{TEST_SITE_KEY}\g<2>"
        "\n"
        f'<input type="hidden" name="cf-turnstile-response" value="{TEST_TOKEN}">\n'
        f"<p>Local signup preview. Use {TEST_EMAIL}; no email is sent.</p>",
        index.read_text(encoding="utf-8"),
    )
    if count != 1:
        raise SystemExit("expected exactly one signup widget on the landing page")
    index.write_text(page, encoding="utf-8")
    subprocess.run(
        [
            str(Path(sys.executable).with_name("zensical")),
            "build",
            "--clean",
            "-f",
            "zensical.toml",
        ],
        cwd=workspace,
        stdout=sys.stderr,
        timeout=45,
        check=True,
    )
    return workspace / "site"


class PreviewHandler(SimpleHTTPRequestHandler):
    def end_headers(self) -> None:
        # The preview must not load production analytics or other edge resources.
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
            "connect-src 'self'; form-action 'self'",
        )
        super().end_headers()

    def do_POST(self) -> None:
        if self.path != "/api/subscribe":
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length)) if 0 < length <= 4096 else None
        except ValueError:
            payload = None
        ok = isinstance(payload, dict) and payload == {
            "email": TEST_EMAIL,
            "turnstileToken": TEST_TOKEN,
        }
        body = json.dumps(
            {
                "ok": ok,
                "message": "Local signup accepted. No email was sent."
                if ok
                else f"Use {TEST_EMAIL}.",
            }
        ).encode("utf-8")
        self.send_response(HTTPStatus.OK if ok else HTTPStatus.BAD_REQUEST)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", type=int)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="brewmdm-signup-") as temp:
        site = build_preview(Path(temp))
        with ThreadingHTTPServer(
            ("127.0.0.1", args.port), partial(PreviewHandler, directory=str(site))
        ) as server:
            print(f"http://127.0.0.1:{server.server_port}/", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass


if __name__ == "__main__":
    main()
