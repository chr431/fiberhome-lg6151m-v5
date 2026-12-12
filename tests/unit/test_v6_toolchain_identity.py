#!/usr/bin/env python3
"""Unit tests for tools/build/v6_toolchain_identity.py (ADR-0066 decision 2).

The compiler's directory and the versions behind it are read from the prepared
tree, never typed: a lock that disagrees with the tree is the refusal that keeps
a recorded identity from drifting away from the compiler that built the image.
"""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOL = ROOT / "tools" / "build" / "v6_toolchain_identity.py"

DIR_NAME = "toolchain-aarch64_cortex-a55+neon-vfpv4_gcc-14.4.0_musl"
CROSS = "aarch64-openwrt-linux-musl-"
HEADER = "name\tversion\tsource\tsha256\tnotes\n"


class V6ToolchainIdentityTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.tree = self.root / "tree"
        self.lock = self.root / "toolchain.lock"
        self.lock.write_text(HEADER + "ubuntu\t24.04.5 LTS\tWSL\t-\thost\n", encoding="utf-8")
        self.make_tree("14.4.0", "1.2.6", "2.46.1")

    def make_tree(self, gcc: str, musl: str, binutils: str) -> None:
        directory = self.tree / "staging_dir" / DIR_NAME
        (directory / "bin").mkdir(parents=True, exist_ok=True)
        (directory / "info.mk").write_text(
            "TARGET_CROSS=%s\nGCC_VERSION=%s\nLIBC_TYPE=musl\nLIBC_VERSION=%s\n"
            % (CROSS, gcc, musl), encoding="utf-8")
        linker = directory / "bin" / (CROSS + "ld")
        linker.write_text('#!/bin/sh\necho "GNU ld (GNU Binutils) %s"\n' % binutils,
                          encoding="utf-8")
        linker.chmod(0o755)

    def run_tool(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run([sys.executable, str(TOOL), "--lock", str(self.lock), *args],
                              capture_output=True, text=True, timeout=20)

    def test_print_reads_the_directory_and_the_three_versions(self) -> None:
        res = self.run_tool("--build-root", str(self.tree), "--print")
        self.assertEqual(res.returncode, 0, res.stderr)
        rows = dict(line.split("\t")[:2] for line in res.stdout.splitlines())
        self.assertEqual(rows, {"v6-toolchain-dir": DIR_NAME, "v6-gcc": "14.4.0",
                                "v6-binutils": "2.46.1", "v6-musl": "1.2.6"})

    def test_write_records_it_and_check_refuses_a_drift(self) -> None:
        written = self.run_tool("--build-root", str(self.tree), "--write")
        self.assertEqual(written.returncode, 0, written.stderr)
        self.assertIn(DIR_NAME, self.lock.read_text(encoding="utf-8"))
        self.assertEqual(self.run_tool("--dir-name").stdout.strip(), DIR_NAME)
        agreed = self.run_tool("--build-root", str(self.tree), "--check")
        self.assertEqual(agreed.returncode, 0, agreed.stderr)
        self.make_tree("14.5.0", "1.2.6", "2.46.1")  # the tree moves, the lock does not
        drifted = self.run_tool("--build-root", str(self.tree), "--check")
        self.assertEqual(drifted.returncode, 1)
        self.assertIn("v6-gcc is '14.4.0', the tree builds '14.5.0'", drifted.stderr)

    def test_an_unbuilt_or_ambiguous_tree_is_refused(self) -> None:
        empty = self.root / "empty"
        empty.mkdir()
        no_staging = self.run_tool("--build-root", str(empty), "--print")
        self.assertEqual(no_staging.returncode, 2)
        self.assertIn("has no staging_dir", no_staging.stderr)
        (self.tree / "staging_dir" / "toolchain-aarch64_cortex-a55+neon-vfpv4_gcc-14.3.0_musl").mkdir()
        ambiguous = self.run_tool("--build-root", str(self.tree), "--print")
        self.assertEqual(ambiguous.returncode, 2)
        self.assertIn("the identity is ambiguous", ambiguous.stderr)

    def test_the_lock_alone_answers_dir_name(self) -> None:
        self.assertEqual(self.run_tool("--dir-name").returncode, 2)
        missing = self.run_tool("--dir-name")
        self.assertIn("no v6-toolchain-dir row", missing.stderr)


if __name__ == "__main__":
    unittest.main()
