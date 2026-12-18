"""Supplied-byte controls; the separate SMT class alone invokes Z3."""
from __future__ import annotations
import base64
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
from hepta import hia_arm64_pie_image as image
from hepta import hia_arm64_pie_validation as validation
from hepta import hia_arm64_object_validation as original

_FIXTURE = Path(__file__).with_name("fixtures") / "arm64_pie_android_case.json"

def _inputs():
    doc = json.loads(_FIXTURE.read_bytes())
    if doc["schema"] != "hepta.hia.arm64-pie-file-fixture.v1":
        raise ValueError("fixed fixture schema differs")
    out = {}
    for name in ("source", "object", "pie"):
        row = doc["assets"][name]
        raw = base64.b64decode(row["base64"], validate=True)
        if len(raw) != row["bytes"] or sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError("complete input differs")
        out[name] = raw
    return out

def _layout(data):
    h = struct.unpack_from("<16sHHIQQQIHHHHHH", data)
    rows = [struct.unpack_from("<IIQQQQIIQQ", data, h[6] + i * 64) for i in range(h[12])]
    names = data[rows[h[13]][4]:rows[h[13]][4] + rows[h[13]][5]]
    return h, {names[r[0]:names.index(0, r[0])].decode(): (i, r) for i, r in enumerate(rows)}

def _put(data, offset, pattern, *values):
    out = bytearray(data)
    struct.pack_into(pattern, out, offset, *values)
    return bytes(out)

class Arm64PieSourceTests(unittest.TestCase):
    """No solver: real byte parsing and explicitly mocked report plumbing."""
    def setUp(self):
        data = _inputs()
        self.source, self.object, self.pie = (data[n] for n in ("source", "object", "pie"))
        self.header, self.sections = _layout(self.pie)

    def bind(self, *, pie=None, obj=None):
        return image.bind_arm64_scalar_pie_image(
            self.object if obj is None else obj, self.pie if pie is None else pie,
            "calculate", image.TARGET)

    def validate(self, *, pie=None, budget=None, directory=None):
        return validation._validate(
            self.source, self.object, self.pie if pie is None else pie,
            image.TARGET, validation.PROFILE,
            original.Budget(15000) if budget is None else budget, directory)

    def refuse(self, variants):
        for raw in variants:
            with self.subTest(sha=sha256(raw).hexdigest()), self.assertRaises(image.Arm64PieImageUnsupported):
                self.bind(pie=raw)

    def control_report(self):
        # SOURCE MOCK ONLY: this document is never a solver execution receipt.
        checked, _, _ = original._core(self.source, original.Budget(15000))
        names = (
            ("caller_precondition_is_satisfiable", "sat"),
            ("stack_accesses_within_owned_initialized_frame", "unsat"),
            ("integer_callee_state_and_sp_preserved", "unsat"),
            ("complete_straight_line_returns_to_restored_lr", "unsat"),
            ("full_x0_equals_zero_extended_core_result", "unsat"),
        )
        raw = b"; SOURCE MOCK ONLY\n(check-sat)\n"
        identity = {"control": True}
        return {
            "schema": original.SCHEMA, "profile": original.PROFILE,
            "ok": True, "status": "smt_validated_not_executed", "target": image.TARGET,
            "input_sha256": sha256(self.source).hexdigest(),
            "core_sha256": sha256(checked.canonical_bytes).hexdigest(),
            "object_sha256": sha256(self.object).hexdigest(), "object_binding": self.bind().object_binding,
            "scope": {"supplied_object_only": True, "final_image_checked": False,
                      "loaded_image_checked": False, "native_execution_observed": False,
                      "whole_abi_proved": False, "whole_isa_proved": False,
                      "lean_kernel_proved": False, "adopted": False},
            "claims": {k: True for k in ("core_result_equivalent", "bounded_private_stack_only",
                      "integer_callee_state_preserved", "finite_normal_return", "nonvacuous_caller_precondition")},
            "obligations": [{"name": n, "expected": e, "result": e, "smt2": raw.decode(),
                             "bytes": len(raw), "smt2_sha256": sha256(raw).hexdigest(), "timeout_ms": 100}
                            for n, e in names],
            "checker_before": identity, "checker_after": deepcopy(identity),
            "solver_before": identity, "solver_after": deepcopy(identity),
            "machine": {"full_text_consumed": True, "instructions_executed": 43},
        }

    def test_complete_fixed_object_pie_and_direct_call_bindings(self):
        bound = self.bind()
        row = bound.binding
        self.assertEqual((len(self.object), len(self.pie), len(bound.text)), (864, 7192, 172))
        self.assertEqual((row["function_file_offset"], row["function_virtual_address"]), (2784, 19168))
        self.assertEqual(row["text_sha256"], "fdf56363e131af0d494bacedc4027f32497cca656fa45409d58e2932738eea2c")
        self.assertEqual(len(row["dynamic_relocations"]), 14)
        self.assertEqual(len(row["all_described_write_ranges"]), 16)
        self.assertEqual(len(row["caller"]["direct_bl_encodings"]), 8)
        self.assertTrue(all(r["destination_virtual_address"] == 19168 for r in row["caller"]["direct_bl_encodings"]))
        self.assertEqual(row["needed_libraries"], ["libdl.so", "libc.so"])
        self.assertFalse(row["loaded_image_checked"])
        self.assertFalse(row["loader_implementation_proved"])
        row["loads"].clear()
        bound.object_binding["text_sha256"] = "mutated"
        self.assertEqual(len(bound.binding["loads"]), 4)
        self.assertEqual(bound.object_binding["text_sha256"], sha256(bound.text).hexdigest())
        checked, _, _ = original._core(self.source, original.Budget(15000))
        self.assertNotEqual(sha256(self.source).hexdigest(), sha256(checked.canonical_bytes).hexdigest())

    def test_explicit_profile_rejects_et_exec_wrong_target_and_mutable_bytes(self):
        self.refuse([_put(self.pie, 16, "<H", 2)])
        with self.assertRaises(image.Arm64PieImageUnsupported):
            self.bind(pie=bytearray(self.pie))
        with self.assertRaises(image.Arm64PieImageUnsupported):
            image.bind_arm64_scalar_pie_image(self.object, self.pie, "calculate", "arm64-apple-macos13")
        with patch.object(original, "_validate", side_effect=AssertionError("no solver")) as invoke:
            result = validation.validate_arm64_pie_function(
                self.source, self.object, self.pie, target=image.TARGET, profile="old-static-or-object")
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "unsupported")
        invoke.assert_not_called()
        with patch.object(original, "_validate", side_effect=AssertionError("no solver")) as invoke:
            result = validation.validate_arm64_pie_function(
                self.source, self.object, self.pie, target=image.TARGET,
                profile=validation.PROFILE, timeout_ms=60000)
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "unsupported")
        invoke.assert_not_called()

    def test_whole_function_symbol_bytes_alias_and_call_encodings_refuse(self):
        row = self.bind().binding
        bad = bytearray(self.pie); bad[row["function_file_offset"] + 168] ^= 1
        variants = [
            bytes(bad),
            _put(self.pie, row["symbol_file_offset"] + 16, "<Q", 168),
            _put(self.pie, row["caller"]["direct_bl_encodings"][0]["file_offset"], "<I", 0x94000000),
        ]
        sy = self.sections[".symtab"][1]
        main = next(i for i in range(sy[5] // 24)
                    if struct.unpack_from("<B", self.pie, sy[4] + i * 24 + 4)[0] == 0x12
                    and struct.unpack_from("<Q", self.pie, sy[4] + i * 24 + 8)[0] == 18640)
        variants.append(_put(self.pie, sy[4] + main * 24 + 8, "<QQ", 19168, 172))
        self.refuse(variants)

    def test_load_mapping_page_alias_and_unsupported_segment_refuse(self):
        ph = self.header[5]
        rx = next(i for i in range(self.header[10])
                  if struct.unpack_from("<II", self.pie, ph + i * 56) == (1, 5))
        self.refuse([
            _put(self.pie, ph + rx * 56 + 4, "<I", 7),
            _put(self.pie, ph + rx * 56 + 16, "<QQ", 2000, 2000),
            _put(self.pie, ph + rx * 56 + 40, "<Q", (1 << 64) - 1),
            _put(self.pie, ph, "<I", 7),
        ])
        tail = max(i for i in range(self.header[10])
                   if struct.unpack_from("<II", self.pie, ph + i * 56) == (1, 6))
        va = struct.unpack_from("<Q", self.pie, ph + tail * 56 + 16)[0]
        # Both literal and rounded exclusive end at 2**64 made the old bias
        # maximum -1. The strict profile must reject an empty bias domain.
        for end in (1 << 64, (1 << 64) - 1):
            raw = _put(self.pie, ph + tail * 56 + 40, "<Q", end - va)
            with self.subTest(exclusive_end=end), self.assertRaisesRegex(
                    image.Arm64PieImageUnsupported, "nonempty strict 64-bit"):
                self.bind(pie=raw)

    def test_pt_dynamic_tables_formats_flags_and_bookkeeping_refuse(self):
        dy = self.sections[".dynamic"][1]
        offsets = {struct.unpack_from("<q", self.pie, p)[0]: p
                   for p in range(dy[4], dy[4] + dy[5], 16)}
        got = self.sections[".got.plt"][1]
        ds = self.sections[".dynsym"][1]
        self.refuse([
            _put(self.pie, offsets[7] + 8, "<Q", self.sections[".rela.plt"][1][3]),
            _put(self.pie, offsets[8] + 8, "<Q", 24),
            _put(self.pie, offsets[30] + 8, "<Q", 12),
            _put(self.pie, offsets[21] + 8, "<Q", 1),
            _put(self.pie, offsets[7], "<q", 36),
            _put(self.pie, offsets[7], "<q", 0x60000011),
            _put(self.pie, offsets[21], "<q", 12),
            _put(self.pie, offsets[21], "<q", 7),
            _put(self.pie, got[4], "<Q", 19168),
            _put(self.pie, ds[4] + 24 + 4, "<B", 0x1a),
        ])

    def test_relocation_complete_write_extent_type_and_count_refuse(self):
        re = self.sections[".rela.dyn"][1]
        dy = self.sections[".dynamic"][1]
        count = next(p for p in range(dy[4], dy[4] + dy[5], 16)
                     if struct.unpack_from("<q", self.pie, p)[0] == 0x6ffffff9)
        self.refuse([
            _put(self.pie, re[4], "<Q", 19168),
            _put(self.pie, re[4], "<Q", 19164),
            _put(self.pie, re[4], "<Q", (1 << 64) - 4),
            _put(self.pie, re[4], "<Q", 52772),
            _put(self.pie, re[4] + 8, "<Q", 1032),
            _put(self.pie, re[4] + 8, "<Q", 1031),
            _put(self.pie, count + 8, "<Q", 5),
        ])

    def test_one_shared_budget_and_original_five_query_plumbing(self):
        budget = original.Budget(15000)
        control = self.control_report()
        with patch.object(validation, "_checker_identity", return_value={"control": 1}), \
                patch.object(original, "_validate", return_value=control) as invoke:
            result = self.validate(budget=budget)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["status"], "pie_function_smt_validated_not_executed")
        self.assertIs(invoke.call_args.args[3], budget)
        self.assertEqual(invoke.call_count, 1)
        self.assertEqual(result["object_validation"], control)
        self.assertFalse(result["object_validation"]["scope"]["final_image_checked"])
        for key in ("loaded_image_checked", "whole_abi_proved", "execution_authority_granted"):
            self.assertFalse(result["scope"][key])

    def test_missing_changed_unknown_and_refuted_object_reports_never_approve(self):
        good = self.control_report()
        variants = []
        row = deepcopy(good); row["obligations"].pop(); variants.append(row)
        row = deepcopy(good); row["object_sha256"] = "f" * 64; variants.append(row)
        row = deepcopy(good); row["core_sha256"] = "f" * 64; variants.append(row)
        row = deepcopy(good); row["scope"]["final_image_checked"] = True; variants.append(row)
        row = deepcopy(good); row["obligations"][4]["smt2"] += "; changed"; variants.append(row)
        row = deepcopy(good); row["solver_after"] = {"changed": True}; variants.append(row)
        for status in ("unknown", "refuted", "unsupported"):
            row = deepcopy(good); row.update(ok=False, status=status, claims={})
            row.pop("object_binding")
            variants.append(row)
        for control in variants:
            with self.subTest(control=control.get("status")), \
                    patch.object(validation, "_checker_identity", return_value={"control": 1}), \
                    patch.object(original, "_validate", return_value=control):
                result = self.validate()
            self.assertFalse(result["ok"])
            self.assertEqual(result["claims"], {})
            if control["ok"] is False:
                self.assertEqual(result["status"], control["status"])

    def test_late_source_drift_and_diagnostic_publication_fail_closed(self):
        control = self.control_report()
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp) / "existing-proof"
            directory.mkdir()
            (directory / "validation.json").write_bytes(b"original validation sentinel\n")
            (directory / "other-original.bin").write_bytes(b"other retained evidence\x00")
            before = {p.name: p.read_bytes() for p in directory.iterdir()}
            with patch.object(validation, "_checker_identity", side_effect=AssertionError("no checker")) as checker, \
                    patch.object(original, "_validate", side_effect=AssertionError("no solver")) as invoke:
                existing = self.validate(directory=directory)
            self.assertFalse(existing["ok"])
            self.assertEqual(existing["claims"], {})
            self.assertEqual(existing["error"]["type"], "FileExistsError")
            self.assertNotIn("publication_error", existing)
            self.assertEqual({p.name: p.read_bytes() for p in directory.iterdir()}, before)
            checker.assert_not_called()
            invoke.assert_not_called()
        with patch.object(validation, "_checker_identity", side_effect=[{"control": 1}, {"control": 2}]), \
                patch.object(original, "_validate", return_value=control):
            changed = self.validate()
        self.assertFalse(changed["ok"])
        self.assertEqual(changed["claims"], {})
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp) / "proof"
            with patch.object(validation, "_checker_identity", return_value={"control": 1}), \
                    patch.object(original, "_validate", return_value=control):
                result = self.validate(directory=directory)
            self.assertTrue(result["ok"])
            diagnostic = json.loads((directory / "validation.json").read_bytes())
            self.assertFalse(diagnostic["ok"])
            self.assertEqual(diagnostic["claims"], {})
            self.assertFalse(diagnostic["finality"]["terminal"])
            self.assertTrue(diagnostic["finality"]["requires_successful_owner_terminal"])
        budget = original.Budget(15000)
        def late(*args):
            budget.deadline = 0
            return control
        with patch.object(validation, "_checker_identity", return_value={"control": 1}), \
                patch.object(original, "_validate", side_effect=late):
            result = self.validate(budget=budget)
        self.assertFalse(result["ok"])
        self.assertEqual(result["claims"], {})
        saved = original._save
        calls = []
        def late_retention(path, record):
            calls.append(record)
            if len(calls) >= 3:
                raise OSError("terminal diagnostic retention control")
            return saved(path, record)
        with tempfile.TemporaryDirectory() as temp, \
                patch.object(validation, "_checker_identity", return_value={"control": 1}), \
                patch.object(original, "_validate", return_value=control), \
                patch.object(original, "_save", side_effect=late_retention):
            failed = self.validate(directory=Path(temp) / "proof")
        self.assertGreaterEqual(len(calls), 3)
        self.assertFalse(failed["ok"])
        self.assertEqual(failed["claims"], {})
        self.assertIn("publication_error", failed)


class Arm64PieSmtTests(unittest.TestCase):
    """Separate real Z3 case: no emission, linking, loading or native calls."""

    def test_fixed_supplied_pie_reuses_all_five_actual_obligations(self):
        inputs = _inputs()
        root = os.environ.get("HEPTA_HIA_ARM64_VALIDATION_EVIDENCE")
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(root if root else temp) / "supplied-android-pie-function"
            result = validation.validate_arm64_pie_function(
                inputs["source"], inputs["object"], inputs["pie"],
                target=image.TARGET, profile=validation.PROFILE, timeout_ms=15000,
                query_directory=directory)
            (directory.parent / "supplied-android-pie-function-test-result.json").write_text(
                json.dumps(result, sort_keys=True, indent=2) + "\n", encoding="utf-8")
            self.assertTrue(result["ok"], result)
            self.assertEqual(result["status"], "pie_function_smt_validated_not_executed")
            nested = result["object_validation"]
            self.assertEqual([r["result"] for r in nested["obligations"]], ["sat", "unsat", "unsat", "unsat", "unsat"])
            self.assertEqual(nested["machine"]["instructions_executed"], 43)
            self.assertEqual(result["pie_binding"]["function_bytes"], 172)
            self.assertEqual(result["pie_binding"]["final_image_bytes"], 7192)
            self.assertEqual(len(result["pie_binding"]["caller"]["direct_bl_encodings"]), 8)
            for key in ("loaded_image_checked", "whole_abi_proved", "native_execution_observed"):
                self.assertFalse(result["scope"][key])
            self.assertFalse(nested["scope"]["final_image_checked"])
            self.assertEqual(result["checker_before"], result["checker_after"])
            self.assertEqual(nested["solver_before"], nested["solver_after"])
            for row in nested["obligations"]:
                raw = (directory / "object" / row["query_file"]).read_bytes()
                self.assertEqual(len(raw), row["bytes"])
                self.assertEqual(sha256(raw).hexdigest(), row["smt2_sha256"])
            diagnostic = json.loads((directory / "validation.json").read_bytes())
            self.assertFalse(diagnostic["ok"])
            self.assertEqual(diagnostic["claims"], {})


if __name__ == "__main__":
    unittest.main()
