"""Finite positive/rejection data controls; never execute HIA or machine code."""
from __future__ import annotations
import copy
import importlib.util
import io
import json
from pathlib import Path
import struct
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("private_successor_data", ROOT / "check_private_successor.py")
C = importlib.util.module_from_spec(spec)
spec.loader.exec_module(C)
ACTUAL = ROOT / "recovered/actual/inline8724"
RAW_PACKET = (ACTUAL / "02-frontend1/output.bin").read_bytes()
RAW_OBJECT = (ACTUAL / "04-object1/output.bin").read_bytes()
RAW_ELF = (ACTUAL / "06-inspect/linked-image.elf").read_bytes()
HIA = (ROOT / "recovered/inputs/source/examples/hia_bootstrap/current_budgeted_core_object.hepta").read_bytes()

def rewritten_assembly(raw):
    p = C.packet(RAW_PACKET)
    header = bytearray(RAW_PACKET[:p["assembly_offset"]])
    struct.pack_into("<Q", header, 40, len(raw))
    return bytes(header) + raw

class DataControls(unittest.TestCase):
    def test_actual_nonempty_named_successor(self):
        p, o = C.packet(RAW_PACKET), C.object_metadata(RAW_OBJECT)
        m = C.derive_boundaries(p, o)
        self.assertEqual((m["ordinal"], m["definition_count"]), (63, 64))
        self.assertEqual(len(m["known_starts"]), 60)
        self.assertEqual(set(m["unresolved_starts"]), {"f32", "f33", "f34", "f116"})
        anchor = [r for r in m["anchors"] if r["definition"] == "f127"]
        self.assertEqual(len(anchor), 1)
        self.assertEqual(anchor[0]["reason"]["of"], "f126")
        self.assertEqual(m["start"], anchor[0]["reason"]["value"] + anchor[0]["reason"]["size"])
        self.assertEqual(C.linked_span(RAW_ELF, o["text"], m["start"], m["end"])["target_bytes"], C.PROOF_BYTES)
        self.assertTrue(C.verify_emitter_expressions(HIA)["successor_guard"])

    def test_definition_order_cannot_be_sorted_or_substituted(self):
        p, o = C.packet(RAW_PACKET), C.object_metadata(RAW_OBJECT)
        p["functions"][-2:] = reversed(p["functions"][-2:])
        with self.assertRaises(C.Invalid): C.derive_boundaries(p, o)

    def test_all_typed_export_signatures_are_checked(self):
        p, o = C.packet(RAW_PACKET), C.object_metadata(RAW_OBJECT)
        f = next(f for f in p["functions"] if f["name"] == "f126")
        f["params"][0] = (f["params"][0][0], "u32")
        with self.assertRaisesRegex(C.Invalid, "typed symbol"): C.derive_boundaries(p, o)

    def test_imports_not_silently_ignored(self):
        raw = bytearray(RAW_PACKET)
        struct.pack_into("<Q", raw, 24, 1)
        with self.assertRaises(C.Invalid): C.packet(bytes(raw))

    def test_public_wrapper_not_assumed_absent(self):
        assembly = C.packet(RAW_PACKET)["assembly"]
        first, rest = assembly.split(b"\n", 1)
        with self.assertRaises(C.Invalid):
            C.packet(rewritten_assembly(first + b"\nexport entry = f2\n" + rest))

    def test_private_function_must_be_complete_and_unique(self):
        assembly = C.packet(RAW_PACKET)["assembly"]
        with self.assertRaises(C.Invalid): C.packet(rewritten_assembly(assembly.rsplit(b"end\n", 1)[0]))
        body = next(f["raw"] for f in C.packet(RAW_PACKET)["functions"] if f["name"] == "f127")
        with self.assertRaises(C.Invalid): C.packet(rewritten_assembly(assembly + body))

    def test_adjacent_public_boundaries_must_agree(self):
        p, o = C.packet(RAW_PACKET), C.object_metadata(RAW_OBJECT)
        o["symbols"][2]["size"] += 1
        with self.assertRaisesRegex(C.Invalid, "inconsistent adjacent"): C.derive_boundaries(p, o)

    def test_wrong_private_span_does_not_inherit_byte_proof(self):
        p, o = C.packet(RAW_PACKET), C.object_metadata(RAW_OBJECT)
        o["symbols"][-1]["size"] += 1
        m = C.derive_boundaries(p, o)
        candidate = C.linked_span(RAW_ELF, o["text"], m["start"], m["end"])
        with self.assertRaises(C.Invalid):
            C.require(candidate["target_bytes"] == C.PROOF_BYTES, "wrong 227-byte proof subject")

    def test_unknown_private_run_is_explicitly_rejected(self):
        with self.assertRaisesRegex(C.Invalid, "no metadata anchor"):
            C.derive_boundaries(C.packet(RAW_PACKET), C.object_metadata(RAW_OBJECT), "f32")

    def test_relocation_section_cannot_be_ignored(self):
        raw = bytearray(RAW_OBJECT)
        shoff = struct.unpack_from("<Q", raw, 40)[0]
        struct.pack_into("<Q", raw, shoff + 6 * 64 + 32, 24)
        with self.assertRaises(C.Invalid): C.object_metadata(bytes(raw))

    def test_whole_helper_text_not_only_target_suffix(self):
        p, o = C.packet(RAW_PACKET), C.object_metadata(RAW_OBJECT)
        m = C.derive_boundaries(p, o)
        s = C.linked_span(RAW_ELF, o["text"], m["start"], m["end"])
        bad = bytearray(RAW_ELF)
        bad[s["helper_text_file_offset"]] ^= 1
        with self.assertRaisesRegex(C.Invalid, "complete helper text"):
            C.linked_span(bytes(bad), o["text"], m["start"], m["end"])

    def test_actual_hia_successor_and_size_expressions(self):
        changed = HIA.replace(b'  v181:u64 = const() {"value":1}\n  v182:u64 = int.add.wrap(v153,v181)',
                              b'  v181:u64 = const() {"value":2}\n  v182:u64 = int.add.wrap(v153,v181)', 1)
        self.assertNotEqual(changed, HIA)
        with self.assertRaisesRegex(C.Invalid, "immediate definition successor"):
            C.verify_emitter_expressions(changed)
        changed = HIA.replace(b'  v19:u64 = call(v0,v1,v5) {"function":"f70"}',
                              b'  v19:u64 = call(v0,v1,v4) {"function":"f70"}', 1)
        self.assertNotEqual(changed, HIA)
        with self.assertRaisesRegex(C.Invalid, "serialization"):
            C.verify_emitter_expressions(changed)

def main():
    out = ROOT / "controls001"
    out.mkdir(exist_ok=False)
    original = json.loads((ROOT / "attempt001/RESULT.json").read_text())
    names = sorted(set(original["before"]) | {"run_data_controls.py"})
    before = {n: C.capture(ROOT / n)[1] for n in names}
    log = io.StringIO()
    start = time.monotonic_ns()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(DataControls)
    result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    elapsed = time.monotonic_ns() - start
    after = {n: C.capture(ROOT / n)[1] for n in names}
    passed = result.wasSuccessful() and result.testsRun == 12 and not result.skipped and before == after
    record = {"schema": "private-offset-data-controls.v1", "status": "PASS" if passed else "FAIL",
              "tests": result.testsRun, "skips": len(result.skipped), "failures": len(result.failures),
              "errors": len(result.errors), "elapsed_ns": elapsed, "before": before, "after": after,
              "source_inputs_unchanged": before == after, "new_hia_calls": 0, "new_native_calls": 0,
              "new_lean_calls": 0, "project_imports": 0, "target_executed": False}
    (out / "RESULT.json").write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")
    (out / "unittest.log").write_text(log.getvalue())
    print(log.getvalue(), end="")
    print(json.dumps({"status": record["status"], "tests": record["tests"], "elapsed_ns": elapsed}))
    return 0 if passed else 1

if __name__ == "__main__":
    raise SystemExit(main())
