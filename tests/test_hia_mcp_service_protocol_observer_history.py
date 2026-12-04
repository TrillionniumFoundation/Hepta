"""The corrected observer preserves all original inputs and rejects incomplete responses."""
from hashlib import sha256
from pathlib import Path
import copy
import json
import os
import tempfile
import types
import unittest

from tools import hia_mcp_service_protocol_observer_history as history
from tools import qualify_hia_mcp_service_protocol_current as current

ROOT = Path(__file__).resolve().parents[1]

class ProtocolObserverHistoryTests(unittest.TestCase):
    def original(self):
        path = ROOT / history.ORIGINALS["qualifier"][0]
        raw = history.checked_original("qualifier", path.read_bytes())
        module = types.ModuleType("_full_original_mcp_protocol_observer")
        module.__file__ = str(path)
        exec(compile(raw, str(path), "exec"), module.__dict__)
        return module

    def test_complete_qualifier_and_reader_inverse(self):
        for kind, (name, size, digest) in history.ORIGINALS.items():
            with self.subTest(kind=kind):
                raw = (ROOT / name).read_bytes()
                self.assertEqual((len(raw), sha256(raw).hexdigest()), (size, digest))
                successor = history.successor_source(kind, raw)
                self.assertNotEqual(successor, raw)
                self.assertEqual(history.original_source(kind, successor), raw)
                self.assertEqual((ROOT / name).read_bytes(), raw)

    def test_all_original_cases_and_input_bytes_remain(self):
        old = list(self.original().framing_cases())
        new = list(current.framing_cases())
        self.assertEqual(len(old), 8)
        self.assertEqual([(n, b) for n, b, ids in old], [(n, b) for n, b, ids in new])
        changed = [(a[0], a[2], b[2]) for a, b in zip(old, new) if a[2] != b[2]]
        self.assertEqual(changed, [(history.BOM_NAME, ["init"], ["init", "ping"])])
        corpus = json.loads((current.FIXTURES / "hia_mcp_sdk_wire_cases.json").read_bytes())
        from tests.hia_mcp_stream_cases import cases
        streams = list(cases())
        old_controls = list(self.original().control_cases())
        new_controls = list(current.control_cases())
        self.assertEqual(old_controls, new_controls)
        self.assertEqual(len(corpus) + len(old) + len(streams) + len(old_controls), 1146)
        self.assertEqual(len(corpus), 1050)
        self.assertEqual(history.REFERENCE_SHA256, current.REFERENCE_SHA256)

    def test_fixed_reference_exposes_original_bom_contradiction(self):
        raw = (ROOT / history.BOM_EVIDENCE).read_bytes()
        self.assertEqual(history.pin(raw), history.BOM_EVIDENCE_PIN)
        evidence = json.loads(raw)
        self.assertEqual(evidence["reference_sha256"], history.REFERENCE_SHA256)
        old = next(row for row in self.original().framing_cases() if row[0] == history.BOM_NAME)
        new = next(row for row in current.framing_cases() if row[0] == history.BOM_NAME)
        self.assertEqual(bytes.fromhex(evidence["input_hex"]), old[1])
        left = evidence["reference"]
        right = evidence["native"]
        profiles = json.loads((current.FIXTURES / "hia_mcp_sdk_wire_profiles.json").read_bytes())
        self.assertTrue(current.messages_equal(left["messages"], right["messages"], profiles))
        self.assertEqual(left["returncode"], 0)
        self.assertEqual([m["id"] for m in left["messages"]], ["init", "ping"])
        self.assertFalse(self.original().compare_case(old[0], left, right, profiles, old[2]))
        self.assertTrue(current.compare_case(new[0], left, right, profiles, new[2]))
        for side in ("reference", "native"):
            self.assertEqual([json.loads(line) for line in bytes.fromhex(evidence[side + "_stdout_hex"]).splitlines()], evidence[side]["messages"])
            self.assertEqual(bytes.fromhex(evidence[side + "_stderr_hex"]), b"")

    def test_missing_extra_changed_and_failed_responses_still_refuse(self):
        evidence = json.loads((ROOT / history.BOM_EVIDENCE).read_bytes())
        profiles = json.loads((current.FIXTURES / "hia_mcp_sdk_wire_profiles.json").read_bytes())
        left, right = evidence["reference"], evidence["native"]
        variants = []
        missing = copy.deepcopy(right); missing["messages"].pop(); variants.append(missing)
        extra = copy.deepcopy(right); extra["messages"].append(copy.deepcopy(extra["messages"][-1])); variants.append(extra)
        changed = copy.deepcopy(right); changed["messages"][-1]["id"] = "other"; variants.append(changed)
        value = copy.deepcopy(right); value["messages"][-1]["result"] = {"unexpected": True}; variants.append(value)
        failed = copy.deepcopy(right); failed["returncode"] = 1; variants.append(failed)
        reversed_messages = copy.deepcopy(right); reversed_messages["messages"].reverse(); variants.append(reversed_messages)
        for variant in variants:
            self.assertFalse(current.compare_case(history.BOM_NAME, left, variant, profiles, ["init", "ping"]))

    def test_unknown_truncated_and_changed_sources_refuse_before_execution(self):
        for kind, (name, size, digest) in history.ORIGINALS.items():
            raw = (ROOT / name).read_bytes()
            for candidate in (raw[:-1], raw + b"\n", b"# changed\n" + raw, b"", raw.decode()):
                with self.assertRaises(ValueError):
                    history.successor_source(kind, candidate)
            successor = history.successor_source(kind, raw)
            for candidate in (successor[:-1], successor + b"\n", b"# changed\n" + successor):
                with self.assertRaises(ValueError):
                    history.original_source(kind, candidate)
        with self.assertRaises(ValueError):
            history.successor_source("unknown", b"")

    def test_source_capture_detects_restored_in_place_mutation_and_replacement(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "source.py"
            path.write_bytes(b"complete source\n")
            captured = {path: history.capture(path)}
            path.write_bytes(b"changed source\n")
            path.write_bytes(captured[path][0])
            with self.assertRaises(ValueError):
                history.verify_capture(captured)
            captured = {path: history.capture(path)}
            replacement = path.with_name("replacement.py")
            replacement.write_bytes(path.read_bytes())
            os.replace(replacement, path)
            with self.assertRaises(ValueError):
                history.verify_capture(captured)

if __name__ == "__main__":
    unittest.main()
