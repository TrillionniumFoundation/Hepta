"""New integration-data controls using the original two actual HIA packets.

No component execution: NativeHiaJsonImage construction is blocked throughout.
These checks do not confer cold, compiler, or integrated native qualification.
"""
from pathlib import Path
import copy
import hashlib
import io
import json
import os
import stat
import struct
import sys
import time
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent / "source"
sys.path.insert(0, str(ROOT))


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def capture(path):
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and not path.is_symlink()
    raw = path.read_bytes()
    after = path.lstat()
    names = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    a, b = ({n: getattr(value, n) for n in names} for value in (before, after))
    assert a == b
    return {"pin": pin(raw), "physical": b}


from hepta import hia_native_budgeted_pipeline_contract as target
from hepta.hia_native_budgeted_projection_wire import decode_native_budgeted_projection_wire
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_current_core_pipeline_protocol import split_request


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                      allow_nan=False).encode()


class NewNativePipelineDataControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.actual = {}
        for case in ("inline8724", "capacity8262"):
            folder = HERE / "originals" / case
            core = (folder / "complete.core.json").read_bytes()
            partition = (folder / "partition.json").read_bytes()
            packet = (folder / "native.packet.bin").read_bytes()
            modules = tuple((folder / ("module" + str(i) + ".json")).read_bytes() for i in range(2))
            admitted = target.admit_native_pipeline_input(core, partition)
            cls.actual[case] = (core, partition, packet, modules, admitted)

    def test_both_complete_actual_native_packets_feed_exact_original_frontend_inputs(self):
        expected = {"inline8724": (128, 8724, [64, 64], [52, 0], [1017, 0]),
                    "capacity8262": (65, 8262, [33, 32], [32, 0], [32, 0])}
        for case, (core, partition, packet, modules, admitted) in self.actual.items():
            with self.subTest(case=case):
                actual, framed = target.admit_actual_projector_packet(admitted, packet)
                self.assertEqual(actual, modules)
                self.assertEqual(split_request(framed), modules)
                self.assertEqual(admitted.original_core, core)
                self.assertEqual(admitted.original_partition, partition)
                self.assertEqual(admitted.canonical_core, core)
                shape = admitted.shape
                self.assertEqual((shape["functions"], shape["ordinary_operations"], shape["definitions"],
                                  shape["imports"], shape["external_call_relocations_expected"]), expected[case])
                self.assertEqual(shape["limits"]["module_ordinary_operations"], 8192)
                self.assertEqual(shape["limits"]["module_functions_and_imports"], 128)
                self.assertEqual(shape["whole_core_body_admission"], "hosted")
                self.assertFalse(shape["target_executed"])

    def test_native_packet_header_cannot_relabel_the_public_module(self):
        for _, _, packet, _, admitted in self.actual.values():
            changed = bytearray(packet)
            struct.pack_into("<Q", changed, 24, 1)
            self.assertEqual(decode_native_budgeted_projection_wire(bytes(changed)).public_module_index, 1)
            with self.assertRaisesRegex(ValueError, "retained carrier domain"):
                target.admit_actual_projector_packet(admitted, bytes(changed))

    def test_one_changed_request_byte_cannot_substitute_for_actual_native_output(self):
        for _, _, packet, _, admitted in self.actual.values():
            changed = bytearray(packet)
            changed[-1] ^= 1
            self.assertEqual(len(decode_native_budgeted_projection_wire(bytes(changed)).requests), 2)
            with self.assertRaisesRegex(ValueError, "requests differ"):
                target.admit_actual_projector_packet(admitted, bytes(changed))

    def test_unused_original_helper_cannot_disappear_from_the_whole_program(self):
        core, part, _, _, _ = self.actual["inline8724"]
        changed = json.loads(part)
        found = 0
        for module in changed["modules"]:
            if "f127" in module["functions"]:
                module["functions"].remove("f127")
                found += 1
        self.assertEqual(found, 1)
        with self.assertRaises(ValueError):
            target.admit_native_pipeline_input(core, wire(changed))

    def test_original_read_only_borrow_still_rejects_a_write(self):
        core, part, _, _, _ = self.actual["capacity8262"]
        changed = json.loads(core)
        root = changed["functions"][0]
        write = next(op for block in root["blocks"] for op in block["ops"]
                     if op["op"] == "buffer.store.u64.le")
        write["args"][0] = root["params"][0]["name"]
        with self.assertRaises(ValueError):
            target.admit_native_pipeline_input(wire(changed), part)

    def test_two_module_carrier_does_not_silently_reorder_a_valid_partition(self):
        core, part, _, _, _ = self.actual["capacity8262"]
        changed = json.loads(part)
        changed["modules"].reverse()
        with self.assertRaisesRegex(ValueError, "public f0 in module zero"):
            target.admit_native_pipeline_input(core, wire(changed))

    def test_existing_budget_and_hosted_admission_claims_remain_explicit(self):
        for _, _, _, _, admitted in self.actual.values():
            record = json.loads(admitted.requests_record)
            self.assertFalse(record["old_profile_qualification_inherited"])
            self.assertFalse(record["native_abi_qualified"])
            self.assertFalse(admitted.shape["native_projector_semantic_verifier_claimed"])
            self.assertFalse(admitted.shape["whole_compiler_qualified"])
            self.assertEqual(admitted.shape["call_contract"], record["call_contract"])


def main():
    assert not any(k.startswith("HEPTA_") for k in os.environ)
    out = HERE / "attempt001"
    out.mkdir(mode=0o700, exist_ok=False)
    paths = sorted([*ROOT.rglob("*"), *(HERE / "originals").rglob("*"), Path(__file__)])
    paths = [p for p in paths if p.is_file()]
    before = {str(p): capture(p) for p in paths}
    (out / "BEFORE.json").write_text(json.dumps(before, indent=2, sort_keys=True) + "\n")
    started = time.monotonic_ns()
    stream = io.StringIO()
    result = None
    error = None
    try:
        with mock.patch.object(NativeHiaJsonImage, "__init__", side_effect=AssertionError("native mapping forbidden")) as mapping:
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(
                unittest.defaultTestLoader.loadTestsFromTestCase(NewNativePipelineDataControls))
            assert mapping.call_count == 0
    except BaseException as exc:
        error = {"type": type(exc).__name__, "message": str(exc)}
    after = {str(p): capture(p) for p in paths}
    (out / "AFTER.json").write_text(json.dumps(after, indent=2, sort_keys=True) + "\n")
    text = stream.getvalue().encode()
    (out / "unittest.stderr").write_bytes(text)
    report = {"schema": "hepta.audit.native-pipeline-new-data-controls.v1",
              "passed": result is not None and result.wasSuccessful() and before == after and error is None,
              "tests": None if result is None else result.testsRun,
              "failures": None if result is None else len(result.failures),
              "errors": None if result is None else len(result.errors),
              "skips": None if result is None else len(result.skipped),
              "elapsed_ns": time.monotonic_ns() - started, "exception": error,
              "inputs_unchanged": before == after, "captured_files": len(before),
              "native_mapping_attempts": 0 if error is None else None,
              "native_calls": 0, "old_product_replayed": False,
              "whole_cold_qualified": False, "integrated_native_run_qualified": False,
              "original_archive_git_blob": "fa09602359efc897c9dec93854800c68f44d0ba3",
              "stderr": pin(text), "reader": pin(Path(__file__).read_bytes())}
    (out / "RESULT.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps(report, sort_keys=True))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
