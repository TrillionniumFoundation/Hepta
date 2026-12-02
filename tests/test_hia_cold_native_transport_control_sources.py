"""Source-domain regression controls; these do not execute or qualify CT36."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from tools import read_hia_cold_native_transport_controls as reader


class ColdNativeTransportControlSourceTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.native = "examples/native-policy.hepta"
        self.hosted = {"tools/hia_selfhost_contract.py", "tools/original-observer.py",
                       "hepta/original.py"}
        self.python = {"hepta/original.py", "hepta/nested/current.py"}
        self.expected = (self.hosted | self.python | {self.native}
                         | {"docs/HIA_SELFHOST_CORE_SUPPORT.json"}
                         | set(reader.SOURCE_INPUTS) | set(reader.NEW_INPUTS))
        for name in self.expected:
            self.write(name, (name + "\n").encode())
        self.declaration = (
            'CONTRACT_PATH = "docs/HIA_SELFHOST_CORE_SUPPORT.json"\n'
            'HOSTED = ("tools/hia_selfhost_contract.py", "hepta/original.py")\n'
            'SOURCE_FILES = (*HOSTED, "tools/original-observer.py")\n')
        self.write("tools/hia_selfhost_contract.py", self.declaration.encode())
        self.contract = {"source_identity": {"files": {
            self.native: hashlib.sha256((self.root / self.native).read_bytes()).hexdigest()}}}
        self.write("docs/HIA_SELFHOST_CORE_SUPPORT.json",
                   json.dumps(self.contract).encode())
        self.report = self.report_for(self.expected)

    def write(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def report_for(self, names):
        before = {name: reader.pin((self.root / name).read_bytes()) for name in names}
        return {"source_before": before, "source_after": dict(before), "source_stable": True}

    def test_complete_native_hosted_and_current_python_domains(self):
        capture = reader.Captures()
        names, contract = reader.read_sources(capture, self.report, root=self.root)
        self.assertEqual(names, self.expected)
        self.assertEqual(contract, self.contract)
        self.assertIn(self.native, names)
        self.assertIn("tools/original-observer.py", names)
        self.assertIn("hepta/nested/current.py", names)
        capture.unchanged()

    def test_missing_native_contract_member_is_rejected(self):
        report = self.report_for(self.expected - {self.native})
        with self.assertRaisesRegex(ValueError, "complete current source"):
            reader.read_sources(reader.Captures(), report, root=self.root)

    def test_extra_self_signed_input_is_rejected(self):
        self.write("unreviewed-extra.txt", b"extra")
        report = self.report_for(self.expected | {"unreviewed-extra.txt"})
        with self.assertRaisesRegex(ValueError, "complete current source"):
            reader.read_sources(reader.Captures(), report, root=self.root)

    def test_matching_report_pin_cannot_replace_native_contract_identity(self):
        self.write(self.native, b"changed native source")
        report = self.report_for(self.expected)
        with self.assertRaisesRegex(ValueError, "official current source identity"):
            reader.read_sources(reader.Captures(), report, root=self.root)

    def test_before_after_source_map_mismatch_is_rejected(self):
        self.report["source_after"] = dict(self.report["source_after"])
        self.report["source_after"].pop("tools/original-observer.py")
        with self.assertRaisesRegex(ValueError, "complete current source"):
            reader.read_sources(reader.Captures(), self.report, root=self.root)

    def test_complete_captured_hosted_bytes_are_rechecked(self):
        capture = reader.Captures()
        reader.read_sources(capture, self.report, root=self.root)
        self.write("tools/original-observer.py", b"changed original observer")
        with self.assertRaisesRegex(ValueError, "terminal raw changed"):
            capture.unchanged()

    def test_terminal_python_inventory_addition_is_detected(self):
        capture = reader.Captures()
        names, contract = reader.read_sources(capture, self.report, root=self.root)
        self.write("hepta/new-unrecorded.py", b"new source")
        self.assertNotEqual(reader.source_inventory(capture, contract, root=self.root), names)

    def test_literal_inventory_does_not_execute_source(self):
        marker = self.root / "must-not-exist"
        changed = self.declaration.replace(
            'SOURCE_FILES = (*HOSTED, "tools/original-observer.py")',
            'SOURCE_FILES = (__import__("pathlib").Path(' + repr(str(marker))
            + ').write_text("executed"),)')
        self.write("tools/hia_selfhost_contract.py", changed.encode())
        with self.assertRaisesRegex(ValueError, "literal source path"):
            reader.source_inventory(reader.Captures(), self.contract, root=self.root)
        self.assertFalse(marker.exists())

    def test_ambiguous_cyclic_and_escaping_declarations_are_rejected(self):
        for replacement, message in (
                ('SOURCE_FILES = (*SOURCE_FILES,)', "cyclic"),
                ('SOURCE_FILES = ("../escape",)', "canonical child"),
                ('SOURCE_FILES = (*MISSING,)', "one literal"),
                ('SOURCE_FILES = (*HOSTED,)\nSOURCE_FILES = (*HOSTED,)', "one literal"),
                ('SOURCE_FILES = ("hepta/original.py",)', "bind itself")):
            with self.subTest(replacement=replacement):
                changed = self.declaration.replace(
                    'SOURCE_FILES = (*HOSTED, "tools/original-observer.py")', replacement)
                self.write("tools/hia_selfhost_contract.py", changed.encode())
                with self.assertRaisesRegex(ValueError, message):
                    reader.source_inventory(reader.Captures(), self.contract, root=self.root)


if __name__ == "__main__":
    unittest.main()
