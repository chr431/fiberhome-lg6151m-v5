#!/usr/bin/env python3
"""Check relative Markdown links and reject absolute/line-number references.

A link into `_local/` is rejected too: nothing there is tracked (AGENTS.md
section 2), so the link is dead for everyone but the machine that wrote it, and
CI proved it - two docs had linked their evidence and the gate had never run on
a clone without it.

**The frozen archive is the one set not judged for a dead target.** A document
under `docs/archive/` is a retired record (charter 3.5, `archive_freeze`): its
links describe the tree it was written against - for a retired V5 document,
branch `release/5.0` (docs/archive/README.md) - so on `main` they are dead by
construction, and rewriting them would edit the record. `refcheck` already
excuses the two directories whose documents live there for the same reason. The
frozen set is `archive_freeze`'s, so the two gates cannot disagree about what
the archive is, and a green run says how many dead targets it did not judge.
Every other rule - an absolute path, a line-number reference, a link into
`_local/` - still applies inside the archive.

usage: linkcheck.py [--root DIR] [--quiet]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import ROOT  # noqa: E402
from archive_freeze import ARCHIVE, EXEMPT  # noqa: E402

LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
ABS_WIN = re.compile(r"\b[A-Za-z]:[\\/]")
LINE_REF = re.compile(r"\b[\w./-]+\.md:\d+\b")


def rel_to(path: Path, root: Path) -> str:
    """The path as the report spells it: repository-relative when inside."""
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def inside_local(path: Path, root: Path) -> bool:
    """True when a resolved link lands in _local/, which git never carries."""
    try:
        path.relative_to(root / "_local")
    except ValueError:
        return False
    return True


def frozen_record(path: Path, root: Path) -> bool:
    """True for a document archive_freeze pins: a record, not a live page."""
    name = rel_to(path, root)
    return name.startswith(ARCHIVE + "/") and name not in EXEMPT


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--quiet", action="store_true", help="only print failures")
    ap.add_argument("--root", type=Path, default=ROOT, help="repository root")
    args = ap.parse_args(argv)
    root = args.root.resolve()
    errors: list[str] = []
    external = 0
    checked = 0
    archived = 0
    files = [root / "README.md", root / "AGENTS.md", root / "CHANGELOG.md"]
    files += sorted((root / "docs").rglob("*.md"))
    for path in files:
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        if ABS_WIN.search(text):
            errors.append(f"{rel_to(path, root)}: absolute Windows path")
        for m in LINE_REF.finditer(text):
            errors.append(f"{rel_to(path, root)}: line-number reference {m.group(0)}")
        for raw in LINK_RE.findall(text):
            target = raw.strip().strip("<>").split(" ", 1)[0]
            if not target or target.startswith(("#", "http://", "https://", "mailto:", "{{")):
                if target.startswith(("http://", "https://")):
                    external += 1
                continue
            if target.startswith("/"):
                errors.append(f"{rel_to(path, root)}: absolute link {target}")
                continue
            clean = unquote(target.split("#", 1)[0])
            if not clean:
                continue
            checked += 1
            resolved = (path.parent / clean).resolve()
            if inside_local(resolved, root):
                errors.append(
                    f"{rel_to(path, root)}: link into _local/ (never tracked): name the "
                    f"evidence in code instead of linking it - {target}")
                continue
            if not resolved.exists():
                if frozen_record(path, root):
                    archived += 1
                    continue
                errors.append(f"{rel_to(path, root)}: missing link target {target}")
    if errors:
        for error in errors:
            print(f"ERROR {error}")
        print(f"linkcheck: FAIL ({len(errors)} errors)")
        return 1
    if not args.quiet:
        kept = (f"; {archived} dead targets inside the frozen archive not judged"
                if archived else "")
        print(f"linkcheck: OK ({checked} relative links, "
              f"{external} external links not fetched{kept})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
