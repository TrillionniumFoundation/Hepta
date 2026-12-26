"""Explicit optional integration gate with Unicorn and pyelftools installed."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from tests.test_hia_arm64_scalar import scalar_document
from tests.test_hia_portable_scalar import SOURCE
from tools.build_hia_portable_scalar import build


class PortableEmulationTests(unittest.TestCase):
    def test_three_images_agree_with_the_vm_at_profile_boundaries(self):
        calls = 0
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for typ in ("u8", "u32", "u64"):
                for params, ops in ((0, 1), (1, 3), (6, 64)):
                    name = f"portable_{typ}_{params}_{ops}"
                    doc = scalar_document(typ, count=params, operations=ops, name=name)
                    file = root / (name + ".hepta")
                    file.write_text(render_assembly(verify_program(doc)), encoding="utf-8")
                    observed = build(file, file.with_suffix(".zip"), emulate=True)["emulation"]
                    self.assertEqual(set(observed["instruction_images"]),
                                     {"linux_x86_64", "linux_aarch64", "common_arm64"})
                    self.assertEqual(observed["calls"], 3 * len(observed["matched_cases"]))
                    calls += observed["calls"]
            self.assertEqual(calls, 765)

    def test_affine_results_against_arithmetic_and_wrong_return_control(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            report = build(SOURCE, root / "valid.zip", emulate=True)["emulation"]
            self.assertEqual(report["calls"], 123)
            for row in report["matched_cases"]:
                x, gain, bias = row["arguments"]
                self.assertEqual(row["result"], (x * gain + bias - 1) & 0xffffffff)
            with patch("tools.hia_portable_scalar_emulation._call", return_value=0), \
                    self.assertRaisesRegex(ValueError, "differs from Core"):
                build(SOURCE, root / "wrong.zip", emulate=True)
            self.assertFalse((root / "wrong.zip").exists())
