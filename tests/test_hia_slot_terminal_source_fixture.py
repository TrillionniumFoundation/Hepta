"""Physical custody controls for the explicit retained Slot Source domain."""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

from tests import hia_slot_terminal_source_fixture as subject

ROOT = Path(__file__).resolve().parents[1]


class SlotTerminalSourceFixtureTests(unittest.TestCase):
    def copy_inputs(self, root):
        held = subject.SlotTerminalFixture(ROOT)
        try:
            for name, (raw, mode) in held.captured.items():
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
                target.chmod(mode)
        finally:
            held.close()

    def test_complete_physical_sources_remain_distinct_from_fixed_comparison_data(self):
        held = subject.SlotTerminalFixture(ROOT)
        try:
            report = held.report
            authority = json.loads((ROOT / subject.FIXTURE).read_bytes())
            terminal = json.loads((ROOT / authority["original_terminal_authority"]["path"]).read_bytes())
            for name in subject.RETAINED:
                physical = (ROOT / name).read_bytes()
                self.assertEqual(subject.base._pin(physical), authority["physical_current"][name])
                self.assertNotEqual((held.stage / name).read_bytes(), physical)
                self.assertEqual(subject.base._pin((held.stage / name).read_bytes()),
                                 terminal["source_successors"][name]["current"])
            self.assertFalse(report["current_native_qualification_transferred"])
            self.assertFalse(report["original_test_methods_modified"])
            self.assertFalse(report["physical_capture_rewritten"])
            held.verify()
        finally:
            held.close()

    def test_changed_fixed_authority_and_mixed_complete_source_are_refused_before_staging(self):
        for name in (subject.FIXTURE, *subject.RETAINED):
            with self.subTest(path=name), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                self.copy_inputs(root)
                target = root / name
                target.write_bytes(target.read_bytes() + b"\n")
                with patch.object(subject.tempfile, "TemporaryDirectory") as create:
                    with self.assertRaises(ValueError):
                        subject.SlotTerminalFixture(root)
                    create.assert_not_called()

    def test_each_prior_reader_cannot_be_mixed_with_current_physical_custody(self):
        from tools import hia_frozen_component_sources as engine
        for name, row in subject.CURRENT_SOURCE_SUCCESSORS.items():
            with self.subTest(path=name), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                self.copy_inputs(root)
                target = root / name
                prior = engine.history_inverse(target.read_bytes(), row, {
                    'bytes': row['old_bytes'], 'sha256': row['old_sha256']})
                target.write_bytes(prior)
                with patch.object(subject.tempfile, 'TemporaryDirectory') as create:
                    with self.assertRaisesRegex(ValueError, 'reader source group is mixed'):
                        subject.SlotTerminalFixture(root)
                    create.assert_not_called()

    def test_late_physical_and_private_changes_are_refused_and_report_copies_cannot_grant_a_pass(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.copy_inputs(root)
            held = subject.SlotTerminalFixture(root)
            try:
                report = held.report
                report["current_native_qualification_transferred"] = True
                self.assertFalse(held.report["current_native_qualification_transferred"])
                held.verify()
                for target in (root / subject.RETAINED[0], held.stage / subject.RETAINED[1]):
                    original = target.read_bytes()
                    try:
                        target.write_bytes(original + b"\n")
                        with self.assertRaises(ValueError):
                            held.verify()
                    finally:
                        target.write_bytes(original)
                    held.verify()
            finally:
                held.close()


if __name__ == "__main__":
    unittest.main()
