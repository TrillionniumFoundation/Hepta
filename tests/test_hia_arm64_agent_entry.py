# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Cheap checks for the ARM64 development entry, independent of Lean and QEMU."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import hia_arm64_agent as agent


class AgentSourceTests(unittest.TestCase):
    def setUp(self):
        base = agent.ROOT/"experiments"/agent.PROOF
        self.records = json.loads((base/"bindings.json").read_bytes())
        self.pair = self.records["bindings"]["new_pair"]

    def test_contract(self):
        spec = agent.sources()
        self.assertEqual(len(spec["revision"]),40)
        self.assertIn("experiments/hia_arm64_native_profile/check.py",spec["runtime"])

    def test_source_changed(self):
        self.pair["source"] = "0"*64
        with self.assertRaises(ValueError):
            agent.audit(self.records)

    def test_target_lost(self):
        self.pair["targets"].pop("arm64-apple-ios16.0")
        with self.assertRaises(ValueError):
            agent.audit(self.records)

    def test_incorrect_text_start(self):
        self.pair["targets"]["arm64-apple-macos13"]["text_offset"] = 64
        with self.assertRaises(ValueError):
            agent.audit(self.records)

    def test_early_return(self):
        self.pair["words"][0] = "0xd65f03c0"
        with self.assertRaises(ValueError):
            agent.audit(self.records)

    def test_missing_runtime_file(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            with self.assertRaises(ValueError):
                agent.copy_inputs(root,agent.sources(),root/"copy")
            self.assertFalse((root/"copy").exists())

    def test_existing_output_is_untouched(self):
        with TemporaryDirectory() as folder:
            sentinel = Path(folder)/"sample"
            sentinel.write_bytes(b"existing")
            with patch("sys.argv",["agent","install","--runtime",folder,"--output",folder]):
                with self.assertRaisesRegex(ValueError,"new output"):
                    agent.main()
            self.assertEqual(sentinel.read_bytes(),b"existing")

    def test_failed_qualification_is_not_published(self):
        with TemporaryDirectory() as folder:
            out = Path(folder)/"unused"
            with patch("sys.argv",["agent","install","--runtime",folder,"--output",str(out)]), \
                    patch.object(agent,"copy_inputs"), patch.object(agent,"invoke",return_value=(agent.KIT+"\n").encode()), \
                    patch.object(agent,"qualify",side_effect=ValueError("proof failed")), \
                    patch("shutil.which",return_value="/test"), patch.object(Path,"is_file",return_value=True):
                with self.assertRaisesRegex(ValueError,"proof failed"):
                    agent.main()
            self.assertEqual(list(Path(folder).iterdir()),[])


if __name__=="__main__":
    unittest.main()
