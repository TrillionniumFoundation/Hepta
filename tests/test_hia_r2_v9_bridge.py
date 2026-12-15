# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Fail closed on drift before executing any compiler."""
from pathlib import Path
import tempfile
import unittest

from tools import hia_r2_v9_bridge as bridge


class BridgeTests(unittest.TestCase):
    def test_entry_conversion_is_one_site_only(self):
        self.assertEqual(bridge.executable(b"v9 selfhost\n"), b"v9 selfhost_exec\n")
        for raw in (b"", b"v9 selfhost_exec\n", b"v9 selfhost\nv8 selfhost\n"):
            with self.assertRaisesRegex(ValueError, "ambiguous source site"):
                bridge.executable(raw)

    def test_wrong_source_refused_before_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "no-build"
            with self.assertRaisesRegex(ValueError, "compiler sources"):
                bridge.run(out, bridge.SOURCE.read_bytes())
            self.assertFalse(out.exists())

    def test_executable_digests_are_distinct(self):
        self.assertEqual(len(set(bridge.ELF.values())), len(bridge.ELF))
        self.assertTrue(set(bridge.FLAT.values()).isdisjoint(bridge.ELF.values()))
        self.assertEqual(bridge.digest(bridge.SOURCE.read_bytes()), bridge.R2)
