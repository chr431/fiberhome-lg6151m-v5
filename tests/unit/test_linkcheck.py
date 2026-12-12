#!/usr/bin/env python3
"""Unit tests for tools/check/linkcheck.py: what it refuses, and what it does not judge."""
from __future__ import annotations

import contextlib
import importlib.util
import io
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "check"))


def load_module():
    spec = importlib.util.spec_from_file_location(
        "v5_linkcheck", ROOT / "tools" / "check" / "linkcheck.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class LinkcheckTests(unittest.TestCase):
    """The venue is a temporary tree: a live page, a retired record, a target."""

    def setUp(self) -> None:
        self.mod = load_module()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "src").mkdir(parents=True)
        self.write("src/present.c", "int main(void){return 0;}\n")
        self.write("docs/reference/live.md",
                   "# Live\n\nSee [the source](../../src/present.c).\n")
        self.write("docs/archive/adr/0001-old.md",
                   "# Old\n\nSee [the source](../../src/gone.c).\n")

    def write(self, name: str, body: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")

    def run_tool(self, *args: str) -> tuple[str, int]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = self.mod.main([*args, "--root", str(self.root)])
        return out.getvalue(), rc

    def test_a_live_page_with_a_dead_link_is_refused(self):
        """A present target passes; a deleted one is refused with file and link."""
        printed, rc = self.run_tool()
        self.assertEqual(rc, 0, printed)
        self.assertIn("dead targets inside the frozen archive not judged", printed)

        (self.root / "src" / "present.c").unlink()
        printed, rc = self.run_tool()
        self.assertEqual(rc, 1, printed)
        self.assertIn("docs/reference/live.md: missing link target ../../src/present.c",
                      printed)

    def test_a_frozen_record_is_not_judged_for_a_dead_target(self):
        """A record links the tree it was written against, not the one it sits in."""
        printed, rc = self.run_tool()
        self.assertEqual(rc, 0, printed)
        self.assertNotIn("docs/archive/adr/0001-old.md", printed)
        self.assertIn("1 dead targets inside the frozen archive not judged", printed)

    def test_the_archive_still_obeys_the_other_rules(self):
        """An absolute path, a line reference, an absolute link, a _local link."""
        self.write("docs/archive/adr/0002-rules.md",
                   "# Rules\n\nA C:\\Repo\\note.md:12 path, [x](/etc/passwd) and\n"
                   "[evidence](../../../_local/evidence).\n")
        printed, rc = self.run_tool()
        self.assertEqual(rc, 1, printed)
        self.assertIn("absolute Windows path", printed)
        self.assertIn("line-number reference", printed)
        self.assertIn("absolute link /etc/passwd", printed)
        self.assertIn("link into _local/", printed)

    def test_the_archive_readme_is_judged(self):
        """The one file there that is not a record: it states the semantics."""
        self.write("docs/archive/README.md",
                   "# Archive\n\nSee [gone](../../src/gone.c).\n")
        printed, rc = self.run_tool()
        self.assertEqual(rc, 1, printed)
        self.assertIn("docs/archive/README.md: missing link target ../../src/gone.c",
                      printed)


if __name__ == "__main__":
    unittest.main()
