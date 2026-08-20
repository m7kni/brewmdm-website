#!/usr/bin/env python3
"""Copy docs/.well-known/ into the built site.

**Zensical silently skips dot-directories.** `docs/.well-known/security.txt` is
never copied to `site/`, the build exits 0, and the only symptom is a 404 on a
path nothing on the site links to — so nobody notices. Verified against
Zensical 0.0.46 on 2026-08-20, and previously recorded in m7kni-net-site
MKN-0016.

That is the whole reason this script exists. The source stays under `docs/`
where a docs author would look for it; this puts it where the build needs it.

Runs AFTER `zensical build --clean`, which wipes `site/` — running it before
would be a no-op that looks like it worked.

Run:  python scripts/copy_well_known.py
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / ".well-known"
DESTINATION = ROOT / "site" / ".well-known"


def main() -> int:
    if not SOURCE.is_dir():
        print(f"no {SOURCE.relative_to(ROOT)} to copy", file=sys.stderr)
        return 1
    if not (ROOT / "site").is_dir():
        print("site/ does not exist — run `zensical build` first", file=sys.stderr)
        return 1

    shutil.copytree(SOURCE, DESTINATION, dirs_exist_ok=True)
    copied = sorted(p.relative_to(ROOT) for p in DESTINATION.rglob("*") if p.is_file())
    for path in copied:
        print(f"copied {path}")
    return 0 if copied else 1


if __name__ == "__main__":
    raise SystemExit(main())
