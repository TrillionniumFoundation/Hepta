"""Independent supplied-object semantics controls; no A64 is executed.

Producers construct test inputs only. The consumer is exercised with retained
actual objects, including equivalent words the canonical producer does not emit.
"""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

import z3

from hepta import hia_arm64_object_validation as validation
from hepta.clang_capture import CaptureFailure, CaptureRejected, run_bounded
from hepta.hia_arm64_object_format import Arm64ObjectUnsupported, bind_arm64_scalar_object
from hepta.hia_arm64_object_machine import (
    _stack_fault_normalization, decode_arm64_scalar, execute_arm64_scalar,
)
from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object
from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
from hepta.hia_ios_arm64_scalar import emit_ios_arm64_scalar_object
from hepta.hia_machine_aarch64_elf import write_elf_object
from hepta.hia_machine_aarch64_macho import write_macho_object
from hepta.hia_program import verify_program
from tools import check_hia_arm64_scalar_object as command
from tools.qualify_hia_macos_arm64_scalar import canonical, fixtures

TARGETS = ("arm64-apple-macos13", "aarch64-linux-android")
ENTRY = (0xa9bf7bfd, 0x910003fd)
EXIT = (0x910003bf, 0xa8c17bfd, 0xd65f03c0)


def identity_core(typ="u64", *, constant=None):
    parameters = [] if constant is not None else [{"name": "x", "type": typ}]
    operations = [] if constant is None else [{"op": "const", "args": [],
        "out": [{"name": "answer", "type": typ}], "attrs": {"value": constant}}]
    return {"schema": "hepta.hia.program.v8", "module": "supplied_object_controls",
            "functions": [{"name": "scalar", "params": parameters, "returns": [typ],
                "effects": [], "entry": "entry", "blocks": [{"id": "entry", "params": parameters,
                    "ops": operations, "term": {"op": "ret", "values": ["x" if constant is None else "answer"]}}]}]}


def raw_object(words, target, *, name="scalar"):
    text = struct.pack("<" + "I" * len(words), *words)
    symbols = [{"name": name, "offset": 0, "size": len(text), "global": True}]
    return (write_macho_object(text, symbols, [], platform="macos") if target == TARGETS[0]
            else write_elf_object(text, symbols, []))


class Arm64SuppliedObjectValidationTests(unittest.TestCase):
    def setUp(self):
        self.assertEqual(z3.get_version_string(), validation.PINNED_Z3_VERSION)
        base = os.environ.get("HEPTA_HIA_ARM64_VALIDATION_EVIDENCE")
        if base:
            self.root = Path(tempfile.mkdtemp(prefix=self._testMethodName + "-", dir=base))
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-arm64-object-proof-")
            self.addCleanup(temporary.cleanup)
            self.root = Path(temporary.name).resolve()
        self.index = 0

    def validate(self, source, obj, target, *, ios_device=False):
        if type(source) is dict:
            source = canonical(source)
        index = self.index
        self.index += 1
        (self.root / f"{index}.core.json").write_bytes(source)
        (self.root / f"{index}.o").write_bytes(obj)
        directory = self.root / f"queries-{index}"
        if ios_device:
            self.assertEqual(target, "arm64-apple-ios16")
            result = validation.validate_ios_arm64_scalar_object(source, obj, query_directory=directory)
        else:
            result = validation.validate_arm64_scalar_object(
                source, obj, target=target, query_directory=directory)
        (self.root / f"{index}.result.json").write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
        return result

    def assert_validated(self, result):
        self.assertTrue(result["ok"], result.get("error", result.get("publication_error")))
        self.assertEqual(result["status"], "smt_validated_not_executed")
        self.assertEqual([row["result"] for row in result["obligations"]], ["sat"] + ["unsat"] * 4)
        self.assertEqual(result["checker_before"], result["checker_after"])
        self.assertEqual(result["solver_before"], result["solver_after"])
        for key in ("re_emission_used", "native_execution_observed", "adopted", "whole_isa_proved",
                    "whole_abi_proved", "fp_simd_proved", "lean_kernel_proved", "mcp_arm_proof_enabled"):
            self.assertFalse(result["scope"][key])
        for row in result["obligations"]:
            self.assertEqual(sha256(row["smt2"].encode()).hexdigest(), row["smt2_sha256"])

    def test_same_eleven_portable_cores_in_both_actual_object_formats(self):
        workload = fixtures()
        self.assertEqual(len(workload), 11)
        for fixture in workload:
            checked = verify_program(fixture["document"])
            for target, producer in zip(TARGETS, (emit_macos_arm64_scalar_object, emit_android_arm64_scalar_object)):
                with self.subTest(name=fixture["name"], target=target):
                    obj = producer(checked).object_bytes
                    result = self.validate(canonical(fixture["document"]), obj, target)
                    self.assert_validated(result)
                    self.assertEqual(result["object_sha256"], sha256(obj).hexdigest())

    def test_ios_device_proves_eleven_supplied_objects_without_reemission(self):
        programs = fixtures()
        self.assertEqual(len(programs), 11)
        for fixture in programs:
            with self.subTest(name=fixture["name"]):
                checked = verify_program(fixture["document"])
                image = emit_ios_arm64_scalar_object(checked)
                blocked = AssertionError("checker called a producer or writer")
                with patch("hepta.hia_ios_arm64_scalar.emit_ios_arm64_scalar_object", side_effect=blocked), \
                     patch("hepta.hia_ios_arm64_scalar.write_macho_object", side_effect=blocked), \
                     patch("hepta.hia_machine_aarch64_macho.write_macho_object", side_effect=blocked):
                    result = self.validate(fixture["document"], image.object_bytes, image.target, ios_device=True)
                self.assert_validated(result)
                self.assertEqual(result["schema"], validation.IOS_SCHEMA)
                self.assertEqual(result["profile"], validation.IOS_PROFILE)
                self.assertEqual(result["target"], image.target)
                self.assertEqual(result["core_sha256"], checked.sha256)
                self.assertEqual(result["object_sha256"], image.sha256)
                binding = result["object_binding"]
                self.assertEqual(binding["target"], image.target)
                self.assertEqual(binding["layout"], "hia.arm64.scalar-object.ios16.macho.v1")
                self.assertEqual(binding["text_sha256"], sha256(image.text_bytes).hexdigest())
                self.assertEqual(result["machine"]["instructions_executed"] * 4, len(image.text_bytes))

    def test_ios_device_refuses_other_containers_and_keeps_original_target_set(self):
        core = identity_core()
        checked = verify_program(core)
        image = emit_ios_arm64_scalar_object(checked)
        self.assertNotIn(image.target, command.TARGETS)
        original = self.validate(core, image.object_bytes, image.target)
        self.assertEqual(original["status"], "unsupported")
        self.assertEqual(original["schema"], validation.SCHEMA)
        simulator = bytearray(image.object_bytes)
        struct.pack_into("<I", simulator, 192, 7)
        for obj in (bytes(simulator), emit_macos_arm64_scalar_object(checked).object_bytes,
                    emit_android_arm64_scalar_object(checked).object_bytes, image.object_bytes + b"\0"):
            result = self.validate(core, obj, image.target, ios_device=True)
            self.assertEqual(result["status"], "unsupported")
            self.assertFalse(result["ok"])
            self.assertEqual(result["obligations"], [])

    def test_ios_device_checks_semantics_beyond_valid_macho_metadata(self):
        # A well-formed alternate body returns one. A Core constant of zero
        # must produce a concrete disagreement despite identical ABI behavior.
        words = ENTRY + (0xd2800020,) + EXIT
        text = struct.pack("<" + "I" * len(words), *words)
        obj = write_macho_object(text, [
            {"name": "scalar", "offset": 0, "size": len(text), "global": True}
        ], [], platform="ios")
        target = "arm64-apple-ios16"
        self.assert_validated(self.validate(identity_core(constant=1), obj, target, ios_device=True))
        result = self.validate(identity_core(constant=0), obj, target, ios_device=True)
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "refuted")
        self.assertEqual([row["result"] for row in result["obligations"]],
                         ["sat", "unsat", "unsat", "unsat", "sat"])
        witness = result["obligations"][-1]["witness"]
        self.assertEqual((witness["actual_x0"], witness["expected_x0"]), (1, 0))

    def test_noncanonical_no_local_frame_identity_is_proved_without_reemission(self):
        core = identity_core()
        checked = verify_program(core)
        for target, producer in zip(TARGETS, (emit_macos_arm64_scalar_object, emit_android_arm64_scalar_object)):
            with self.subTest(target=target):
                supplied = raw_object(ENTRY + EXIT, target)
                self.assertNotEqual(supplied, producer(checked).object_bytes)
                with patch("hepta.hia_arm64_scalar.emit_macos_arm64_scalar_object", side_effect=AssertionError("producer called")), \
                     patch("hepta.hia_android_arm64_scalar.emit_android_arm64_scalar_object", side_effect=AssertionError("producer called")), \
                     patch("hepta.hia_machine_aarch64_macho.write_macho_object", side_effect=AssertionError("writer called")), \
                     patch("hepta.hia_machine_aarch64_elf.write_elf_object", side_effect=AssertionError("writer called")):
                    result = self.validate(core, supplied, target)
                self.assert_validated(result)
                self.assertEqual(result["machine"]["instructions_executed"], 5)
                self.assertEqual(result["machine"]["frame_bytes"], 0)

    def test_arbitrary_entry_high_bits_require_full_zero_extended_x0(self):
        for typ in ("u8", "u32"):
            with self.subTest(typ=typ):
                result = self.validate(identity_core(typ), raw_object(ENTRY + EXIT, TARGETS[1]), TARGETS[1])
                self.assertFalse(result["ok"])
                self.assertEqual(result["status"], "refuted")
                self.assertEqual([row["result"] for row in result["obligations"]], ["sat", "unsat", "unsat", "unsat", "sat"])
                witness = result["obligations"][-1]["witness"]
                self.assertNotEqual(witness["actual_x0"], witness["expected_x0"])
                self.assertEqual(witness["expected_x0"], witness["x0"] & ((1 << int(typ[1:])) - 1))

    def test_instruction_class_distinguishes_zero_register_and_stack_pointer(self):
        # STR's data field 31 is XZR; the same instruction's base field 31 is SP.
        stack_zero = ENTRY + (0xd10043ff, 0xf90003ff, 0xf94003e0) + EXIT
        self.assert_validated(self.validate(identity_core(constant=0), raw_object(stack_zero, TARGETS[1]), TARGETS[1]))
        # ADDS's Rn field 31 is XZR, while the exact entry ADD used SP.
        add_zero = ENTRY + (0xab0003e0,) + EXIT
        self.assert_validated(self.validate(identity_core(), raw_object(add_zero, TARGETS[0]), TARGETS[0]))

    def test_explicit_shift_aliases_normalize_u8_and_u32(self):
        for width in (8, 32):
            shift_words = (0xd3400000 | width << 16 | (width - 1) << 10,
                           0xd3400000 | (64 - width) << 16 | 63 << 10)
            self.assert_validated(self.validate(identity_core("u" + str(width)),
                raw_object(ENTRY + shift_words + EXIT, TARGETS[1]), TARGETS[1]))
        unmodeled_bitfield = 0xd3400000 | 1 << 16 | 10 << 10
        with self.assertRaises(Arm64ObjectUnsupported):
            decode_arm64_scalar(struct.pack("<I", unmodeled_bitfield))

    def test_maximum_frame_and_operation_bounds(self):
        from tests.test_hia_arm64_scalar import scalar_document
        document = scalar_document("u8", count=6, operations=64, name="scalar")
        obj = emit_android_arm64_scalar_object(verify_program(document)).object_bytes
        result = self.validate(document, obj, TARGETS[1])
        self.assert_validated(result)
        self.assertEqual(result["machine"]["frame_bytes"], 560)
        self.assertEqual(result["machine"]["stack_bytes"], 576)
        accesses = result["machine"]["memory_accesses"]
        self.assertEqual(min(row["offset"] for row in accesses), -576)
        self.assertEqual(max(row["offset"] for row in accesses), -8)
        self.assertEqual(result["machine"]["stack_fault_normalization"]["actual_decoded_accesses_checked"],
                         len(accesses))
        too_many = scalar_document("u8", count=6, operations=65, name="scalar")
        self.assertEqual(self.validate(too_many, obj, TARGETS[1])["status"], "unsupported")

    def test_stack_normalization_identity_covers_all_sp_and_admitted_distances(self):
        context = z3.Context()
        sp = z3.BitVec("entry_sp", 64, ctx=context)
        normalized, counterexample, _ = _stack_fault_normalization(
            [{"offset": -576, "bytes": 8}, {"offset": -8, "bytes": 8}],
            z3, context, sp, lambda: None)
        solver = z3.Solver(ctx=context)
        solver.set(timeout=15000)
        # No caller assumptions: both SP and the helper's distance are free.
        solver.add(counterexample)
        self.assertEqual(solver.check(), z3.unsat)
        for unsafe_sp in (0, 8, 575, 577):
            concrete = z3.substitute(normalized, (sp, z3.BitVecVal(unsafe_sp, 64, ctx=context)))
            self.assertTrue(z3.is_true(z3.simplify(concrete)))

    def test_actual_stack_faults_and_normalization_keep_alignment_and_wrap_failures(self):
        context = z3.Context()
        sp = z3.BitVec("entry_sp", 64, ctx=context)
        initial = tuple(z3.BitVec("entry_x" + str(i), 64, ctx=context) for i in range(31))
        machine = execute_arm64_scalar(struct.pack("<5I", *(ENTRY + EXIT)),
                                        z3, context, initial, sp, lambda: None)
        for value, fault in ((0, True), (8, True), (575, True), (577, True),
                             (576, False), (592, False), ((1 << 64) - 16, False)):
            with self.subTest(sp=value):
                replacement = (sp, z3.BitVecVal(value, 64, ctx=context))
                for name in ("memory_fault", "normalized_memory_fault"):
                    observed = z3.simplify(z3.substitute(machine[name], replacement))
                    self.assertEqual(z3.is_true(observed), fault)
                    self.assertTrue(z3.is_true(observed) or z3.is_false(observed))

    def test_normalization_checks_every_decoded_access_domain(self):
        context = z3.Context()
        sp = z3.BitVec("entry_sp", 64, ctx=context)
        for row in ({"offset": -584, "bytes": 8}, {"offset": 0, "bytes": 8},
                    {"offset": -9, "bytes": 8}, {"offset": -16, "bytes": 16}):
            with self.subTest(access=row), self.assertRaisesRegex(
                    Arm64ObjectUnsupported, "word-normalization domain"):
                _stack_fault_normalization([{"offset": -16, "bytes": 8}, row],
                                            z3, context, sp, lambda: None)

    def test_normalization_counterexample_remains_a_required_memory_obligation(self):
        original = validation.execute_arm64_scalar

        def changed(*args, **kwargs):
            model = original(*args, **kwargs)
            model["memory_fault_normalization_counterexample"] = z3.BoolVal(True, ctx=args[2])
            return model

        with patch.object(validation, "execute_arm64_scalar", changed):
            result = self.validate(identity_core(), raw_object(ENTRY + EXIT, TARGETS[1]), TARGETS[1])
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "unknown")
        self.assertEqual([row["result"] for row in result["obligations"]], ["sat", "sat"])
        self.assertEqual(result["error"]["message"], "stack_accesses_within_owned_initialized_frame")
        self.assertEqual(result["error"]["type"], "StackFaultNormalizationNotEstablished")
        self.assertTrue(result["obligations"][-1]["stack_normalization_witness"]["identity_counterexample"])

    def test_unknown_text_padding_and_additional_object_bytes_are_not_ignored(self):
        for target in TARGETS:
            good = raw_object(ENTRY + EXIT, target)
            for obj in (good + b"\0", raw_object(ENTRY + EXIT + (0xd503201f,), target),
                        raw_object(ENTRY + (0xd503201f,) + EXIT, target)):
                with self.subTest(target=target, size=len(obj)):
                    result = self.validate(identity_core(), obj, target)
                    self.assertFalse(result["ok"])
                    self.assertEqual(result["status"], "unsupported")
        malformed = bytearray(raw_object(ENTRY + EXIT, TARGETS[0]))
        malformed[312] = 1
        self.assertEqual(self.validate(identity_core(), bytes(malformed), TARGETS[0])["status"], "unsupported")

    def test_symbol_mapping_and_target_metadata_must_bind_complete_text(self):
        good = raw_object(ENTRY + EXIT, TARGETS[1])
        shoff = struct.unpack_from("<Q", good, 40)[0]
        symoff = struct.unpack_from("<Q", good, shoff + 3 * 64 + 24)[0]
        cases = []
        # Local mapping symbol size must be zero; public function size must cover all text.
        for offset, value in ((symoff + 48 + 16, 4), (symoff + 72 + 16, 16)):
            changed = bytearray(good)
            struct.pack_into("<Q", changed, offset, value)
            cases.append(bytes(changed))
        for obj in cases:
            self.assertEqual(self.validate(identity_core(), obj, TARGETS[1])["status"], "unsupported")
        self.assertEqual(self.validate(identity_core(), good, TARGETS[0])["status"], "unsupported")

    def test_body_cannot_access_saved_frame_or_read_uninitialized_stack(self):
        for words in (ENTRY + (0xf94003a0,) + EXIT,
                      ENTRY + (0xd10043ff, 0xf94003e0) + EXIT):
            result = self.validate(identity_core(), raw_object(words, TARGETS[1]), TARGETS[1])
            self.assertFalse(result["ok"])
            self.assertEqual(result["status"], "unsupported")
            self.assertEqual(result["obligations"], [])

    def test_saved_register_write_and_additional_control_transfer_are_unsupported(self):
        for word in (0xd2800012, 0xd2800013, 0xd280001d, 0xd65f03c0):
            result = self.validate(identity_core(), raw_object(ENTRY + (word,) + EXIT, TARGETS[1]), TARGETS[1])
            self.assertFalse(result["ok"])
            self.assertEqual(result["status"], "unsupported")
        wrong_epilogue = ENTRY + (0x910003bf, 0xa8c17bfd, 0xd65f0000)
        self.assertEqual(self.validate(identity_core(), raw_object(wrong_epilogue, TARGETS[1]), TARGETS[1])["status"], "unsupported")

    def test_invalid_core_and_selected_native_helper_are_not_silently_reinterpreted(self):
        obj = raw_object(ENTRY + EXIT, TARGETS[1])
        invalid = identity_core()
        invalid["functions"][0]["blocks"][0]["term"]["values"] = ["not_defined"]
        self.assertEqual(self.validate(invalid, obj, TARGETS[1])["status"], "rejected")
        with patch.dict(os.environ, {"HEPTA_HIA_CORE_ADMISSION_MANIFEST": "/operator-selected/not-read"}):
            result = self.validate(identity_core(), obj, TARGETS[1])
            self.assertEqual(result["status"], "unsupported")
            self.assertEqual(os.environ["HEPTA_HIA_CORE_ADMISSION_MANIFEST"], "/operator-selected/not-read")
        self.assertEqual(result["obligations"], [])

    def test_unknown_solver_keeps_prior_results_and_original_queries(self):
        calls, original = [], z3.Solver.check

        def unknown_on_third(solver, *args, **kwargs):
            calls.append(True)
            return z3.unknown if len(calls) == 3 else original(solver, *args, **kwargs)

        with patch.object(z3.Solver, "check", unknown_on_third):
            result = self.validate(identity_core(), raw_object(ENTRY + EXIT, TARGETS[1]), TARGETS[1])
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "unknown")
        self.assertEqual([row["result"] for row in result["obligations"]], ["sat", "unsat", "unknown"])
        for row in result["obligations"]:
            raw = (self.root / "queries-0" / row["query_file"]).read_bytes()
            self.assertEqual(sha256(raw).hexdigest(), row["smt2_sha256"])
            self.assertEqual(raw.decode(), row["smt2"])

    def test_exhausted_publication_keeps_sat_nonvacuity_without_approval(self):
        original, interrupted = validation._save, []

        def late(path, record):
            original(path, record)
            if record["obligations"] and record["obligations"][-1]["result"] == "sat" and not interrupted:
                interrupted.append(True)
                raise validation.ValidationDeadline("controlled deadline at retained precondition")

        with patch.object(validation, "_save", late):
            result = self.validate(identity_core(), raw_object(ENTRY + EXIT, TARGETS[1]), TARGETS[1])
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["obligations"][0]["result"], "sat")
        self.assertFalse(json.loads((self.root / "queries-0" / "validation.json").read_text())["ok"])

    def test_source_identity_change_after_queries_cannot_approve(self):
        original, calls = validation._checker_identity, []

        def changed(budget):
            identity = original(budget)
            calls.append(True)
            if len(calls) == 2:
                identity["sha256"] = "0" * 64
            return identity

        with patch.object(validation, "_checker_identity", changed):
            result = self.validate(identity_core(), raw_object(ENTRY + EXIT, TARGETS[1]), TARGETS[1])
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(len(result["obligations"]), 5)
        self.assertEqual(result["claims"], {})

    def test_query_directory_is_new_and_existing_evidence_is_untouched(self):
        directory = self.root / "queries"
        directory.mkdir()
        sentinel = directory / "validation.json"
        sentinel.write_bytes(b"original evidence")
        result = validation.validate_arm64_scalar_object(canonical(identity_core()),
            raw_object(ENTRY + EXIT, TARGETS[1]), target=TARGETS[1], query_directory=directory)
        self.assertFalse(result["ok"])
        self.assertEqual(sentinel.read_bytes(), b"original evidence")

    def test_fresh_validator_import_does_not_load_a_producer(self):
        script = """import sys
import hepta.hia_arm64_object_validation
assert not [n for n in sys.modules if n.startswith('hepta.hia_machine') or n in
 ('hepta.hia_arm64_scalar','hepta.hia_android_arm64_scalar','hepta.hia_program_native')]
print('consumer import closure has no machine producer')
"""
        result = run_bounded([sys.executable, "-B", "-c", script], cwd=str(Path(__file__).resolve().parents[1]),
                             timeout=5, stdout_limit=4096, stderr_limit=4096)
        self.assertEqual(result.returncode, 0, result.stderr)

    def _command_inputs(self):
        source, obj = self.root / "input.core.json", self.root / "input.o"
        source.write_bytes(canonical(identity_core()))
        obj.write_bytes(raw_object(ENTRY + EXIT, TARGETS[1]))
        return source, obj

    def test_public_command_retains_actual_inputs_queries_and_owned_terminal(self):
        source, obj = self._command_inputs()
        result = command.check(source, obj, self.root / "attempt", target=TARGETS[1],
            expected_sha256={"source": sha256(source.read_bytes()).hexdigest(), "object": sha256(obj.read_bytes()).hexdigest()})
        self.assertTrue(result["ok"], result.get("error"))
        self.assert_validated(result["validation"])
        self.assertTrue(result["process"]["leader_reaped"])
        self.assertTrue(result["process"]["cleanup_confirmed"])
        self.assertEqual(result["owner_before"]["validation_owner_helpers"]["sha256"],
                         sha256(Path(validation.__file__).read_bytes()).hexdigest())
        helper = ("windows_capture.py" if os.name == "nt" else
                  "darwin_capture.py" if sys.platform == "darwin" else None)
        if helper is not None:
            identity = result["owner_before"]["platform_process_capture"]
            self.assertEqual(identity["file"], helper)
            self.assertEqual(identity["sha256"], sha256(
                Path(command.clang_capture.__file__).with_name(helper).read_bytes()).hexdigest())
        else:
            self.assertNotIn("platform_process_capture", result["owner_before"])
        self.assertFalse(result["process"]["detached_descendant_containment"])
        self.assertLess(result["elapsed_seconds"], result["timeout_ms"] / 1000)
        self.assertEqual((self.root / "attempt" / "candidate.o").read_bytes(), obj.read_bytes())
        self.assertEqual(len(list((self.root / "attempt" / "queries").glob("*.smt2"))), 5)
        self.assertEqual(result["published_receipt_sha256"], sha256((self.root / "attempt" / "attempt.json").read_bytes()).hexdigest())
        self.assertFalse(json.loads((self.root / "attempt" / "queries" / "validation.json").read_text())["ok"])
        with self.assertRaises(FileExistsError):
            command.check(source, obj, self.root / "attempt", target=TARGETS[1])

    def test_command_inherits_native_helper_selection_and_refuses_it(self):
        source, obj = self._command_inputs()
        selected = str(self.root / "selected-helper-not-opened.json")
        with patch.dict(os.environ, {"HEPTA_HIA_CORE_ADMISSION_MANIFEST": selected}):
            result = command.check(source, obj, self.root / "selected", target=TARGETS[1])
            self.assertEqual(os.environ["HEPTA_HIA_CORE_ADMISSION_MANIFEST"], selected)
        self.assertFalse(result["ok"])
        self.assertIn("does not accept selected native helpers", result["error"]["message"])
        self.assertTrue(result["process"]["started"])
        self.assertTrue(result["process"]["leader_reaped"])
        self.assertTrue(result["process"]["cleanup_confirmed"])
        self.assertEqual(result["process"]["returncode"], 1)
        self.assertFalse(result["validation"]["ok"])
        self.assertEqual(result["validation"]["obligations"], [])
        self.assertEqual(result["published_receipt_sha256"],
                         sha256((self.root / "selected" / "attempt.json").read_bytes()).hexdigest())

    def test_command_pin_failure_preserves_capture_and_original_reason(self):
        source, obj = self._command_inputs()
        result = command.check(source, obj, self.root / "mismatch", target=TARGETS[1],
                               expected_sha256={"source": "0" * 64})
        self.assertFalse(result["ok"])
        self.assertIn("supplied source SHA256 differs", result["error"]["message"])
        self.assertEqual(result["inputs"]["source"]["sha256"], sha256(source.read_bytes()).hexdigest())
        self.assertFalse((self.root / "mismatch" / "queries").exists())

    def test_capture_failure_retains_prefix_and_does_not_invent_cleanup(self):
        source, obj = self._command_inputs()
        failure = CaptureRejected("E_CAPTURE_CLEANUP", "controlled unknown child cleanup")
        failure.capture = CaptureFailure(("controlled-python",), None, b"original prefix", b"original error", 90000, 160000)
        with patch.object(command.clang_capture, "run_bounded", side_effect=failure):
            result = command.check(source, obj, self.root / "capture", target=TARGETS[1])
        self.assertFalse(result["ok"])
        self.assertFalse(result["process"]["leader_reaped"])
        self.assertFalse(result["process"]["cleanup_confirmed"])
        self.assertEqual(result["process"]["stdout"]["total_bytes"], 90000)
        self.assertEqual((self.root / "capture" / "worker.stdout").read_bytes(), b"original prefix")

    def test_command_final_publication_is_inside_the_original_owner_deadline(self):
        source, obj = self._command_inputs()
        budgets, original_budget, original_save = [], command.Budget, command._save

        def owner_budget(*args, **kwargs):
            budget = original_budget(*args, **kwargs)
            budgets.append(budget)
            return budget

        def late(path, record):
            original_save(path, record)
            if record.get("schema") == "hepta.hia.arm64-scalar-object-check.v1" and record["ok"]:
                budgets[0].deadline = 0.0

        with patch.object(command, "Budget", owner_budget), patch.object(command, "_save", late):
            result = command.check(source, obj, self.root / "late", target=TARGETS[1])
        self.assertFalse(result["ok"])
        self.assertEqual(result["status"], "unknown")
        self.assertFalse(json.loads((self.root / "late" / "attempt.json").read_text())["ok"])


if __name__ == "__main__":
    unittest.main()
