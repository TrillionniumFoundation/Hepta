"""Bounded supplied-ELF controls for the NEW dual-borrow Q32 checker.

The producer/linker creates untrusted test data. Validation is independent of
both. No generated function is loaded or executed, and no Agent owner/lease is
created. Every expected proof must contain all five original-strength results.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import tempfile
import unittest
from unittest.mock import patch

import z3

from hepta.hia_program import verify_program
from hepta.hia_program_native import emit_program_machine, compile_program_machine
from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS, SafeCoreRejected
from hepta.hia_safe_core_dual_validation import (
    ARTIFACT_PROFILE, CLAIMS, SCHEMA, validate_dual_q32_artifact,
)
from hepta.hia_safe_core_elf import _ELF
from hepta.hia_safe_core_x64 import decode
from tests.test_hia_safe_core_dual_source import (
    constant, copy_document, document, operation,
)


def arithmetic_document(kind):
    ops = [constant("zero", "usize", 0),
           operation("buffer.load.u64.le", ["input", "zero"], [("left", "u64")])]
    if kind == "multiply":
        ops.append(constant("right", "u64", 2))
        name = "int.mul.checked"
    else:
        ops.extend([constant("eight", "usize", 8),
                    operation("buffer.load.u64.le", ["input", "eight"], [("right", "u64")])])
        name = "int.shr.checked"
    ops.extend([operation(name, ["left", "right"], [("result", "u64")]),
                operation("buffer.store.u64.le", ["output", "zero", "result"]),
                constant("answer", "u32", 7)])
    return document(ops)


class DualSuppliedArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (platform.system() == "Linux"
                and platform.machine().lower() in {"x86_64", "amd64"} and shutil.which("ld")):
            raise AssertionError("Linux x86-64 and GNU ld are required; skipping is not PASS")
        if z3.get_version_string() != "4.15.4":
            raise AssertionError("the exact pinned Z3 version is required")
        retained = os.environ.get("HIA_DUAL_Q32_EVIDENCE")
        if retained:
            cls.root = Path(retained)
            cls.root.mkdir(parents=False, exist_ok=False)
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-dual-proof-data-")
            cls.addClassCleanup(temporary.cleanup)
            cls.root = Path(temporary.name)
        cls.cache = {}

    def artifact(self, kind="copy"):
        if kind not in self.cache:
            core = verify_program(copy_document() if kind == "copy" else arithmetic_document(kind))
            image = emit_program_machine(core, foreign_buffer_exports=(("copy_word", 88),))
            directory = self.root / ("build-" + kind)
            directory.mkdir()
            final = directory / "candidate.so"
            compile_program_machine(image, program=core, output=final, linker="ld")
            (directory / "candidate.o").write_bytes(image.object_bytes)
            (directory / "core.json").write_bytes(core.canonical_bytes)
            self.cache[kind] = (core, image, final.read_bytes())
        return self.cache[kind]

    def rows(self, image):
        return list(decode(image.text_bytes, word_memory_forms=True, dual_q32_forms=True).items())

    def instruction(self, image, predicate):
        matches = [(at, item) for at, item in self.rows(image) if predicate(item)]
        self.assertEqual(len(matches), 1, matches)
        return matches[0]

    def mutate(self, image, final, offset, replacement):
        result = []
        for original, kind in ((image.object_bytes, 1), (final, 3)):
            elf = _ELF(original, kind)
            changed = bytearray(original)
            start = elf.section(".text")["offset"] + offset
            changed[start:start + len(replacement)] = replacement
            self.assertEqual(len(changed), len(original))
            result.append(bytes(changed))
        return tuple(result)

    def validate(self, core, object_bytes, final, label, *, failing_obligation=None):
        directory = self.root / label
        directory.mkdir()
        (directory / "supplied.o").write_bytes(object_bytes)
        (directory / "supplied.so").write_bytes(final)
        (directory / "core.json").write_bytes(core.canonical_bytes)
        with patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("producer invoked")), \
                patch("hepta.hia_program_native.compile_program_machine", side_effect=AssertionError("producer invoked")):
            try:
                report = validate_dual_q32_artifact(
                    core, object_bytes, final, foreign_buffer_exports=(("copy_word", 88),),
                    timeout_ms=60000, query_directory=directory / "queries")
            except SafeCoreRejected as error:
                if failing_obligation is None:
                    raise
                self.assertIsNotNone(error.validation)
                self.assertIsNotNone(error.counterexample)
                report = error.validation
                self.assertEqual(error.counterexample["obligation"], failing_obligation)
                self.assertEqual(len(error.counterexample["abi_words"]), 4)
                self.assertIsInstance(error.counterexample["model_smt2"], str)
                (directory / "counterexample.json").write_text(json.dumps(error.counterexample, indent=2) + "\n")
        (directory / "validation.json").write_text(json.dumps(report, indent=2) + "\n")
        self.assertEqual(report["schema"], SCHEMA)
        self.assertEqual(report["profile"], ARTIFACT_PROFILE)
        self.assertEqual(report["subject"]["object_sha256"], sha256(object_bytes).hexdigest())
        self.assertEqual(report["subject"]["final_image_sha256"], sha256(final).hexdigest())
        self.assertEqual(report["subject"]["foreign_buffer_exports"], [["copy_word", 88]])
        self.assertFalse(report["checker"]["producer_reemission_used"])
        rows = report["obligations"]
        for index, row in enumerate(rows):
            path = directory / "queries" / f"{index:02d}-{row['name']}.smt2"
            self.assertEqual(path.name, row["query_file"])
            self.assertEqual(sha256(path.read_bytes()).hexdigest(), row["query_sha256"])
        if failing_obligation is None:
            self.assertEqual(report["status"], "smt_validated")
            self.assertTrue(report["ok"] and report["complete"])
            self.assertEqual(report["claims"], CLAIMS)
            self.assertEqual(tuple((row["name"], row["result"]) for row in rows), ARTIFACT_OBLIGATIONS)
            self.assertFalse(report["claims"]["whole_recursive_ndu_objective_proved"])
            self.assertFalse(report["claims"]["serialized_receipt_authorizes_execution"])
        else:
            self.assertEqual(report["status"], "refuted")
            self.assertFalse(report["ok"] or report["complete"])
            self.assertEqual(report["claims"], {})
            self.assertEqual(rows[-1]["name"], failing_obligation)
            self.assertEqual(rows[-1]["result"], "sat")
            self.assertTrue(all(row["result"] == row["expected"] for row in rows[:-1]))
        return report

    def test_complete_copy_artifact_proves_all_raw_arguments(self):
        core, image, final = self.artifact()
        self.validate(core, image.object_bytes, final, "proof-copy")

    def test_checked_arithmetic_artifacts_prove_all_raw_arguments(self):
        for kind in ("multiply", "shift"):
            with self.subTest(kind=kind):
                core, image, final = self.artifact(kind)
                self.validate(core, image.object_bytes, final, "proof-" + kind)

    def test_readonly_machine_store_is_refuted(self):
        core, image, final = self.artifact()
        at, instruction = self.instruction(image, lambda item: item.op == "load" and item.args == (0, 0, 0))
        old = image.text_bytes[at:at + instruction.size]
        self.assertEqual(old[:2], b"\x48\x8b")
        pair = self.mutate(image, final, at, b"\x48\x89" + old[2:])
        self.validate(core, *pair, "refute-readonly", failing_obligation="machine_memory_access_bounds")

    def test_saved_register_corruption_is_refuted(self):
        core, image, final = self.artifact()
        at, instruction = self.instruction(image, lambda item: item.op == "imm" and item.args == (0, 7))
        old = image.text_bytes[at:at + instruction.size]
        self.assertEqual(old[:2], b"\x48\xb8")
        pair = self.mutate(image, final, at, b"\x48\xbb" + old[2:])
        self.validate(core, *pair, "refute-saved-rbx",
                      failing_obligation="sysv_stack_alignment_and_preservation")

    def test_wrong_normal_return_is_refuted(self):
        core, image, final = self.artifact()
        at, instruction = self.instruction(image, lambda item: item.op == "imm" and item.args == (0, 7))
        old = image.text_bytes[at:at + instruction.size]
        self.assertEqual(old[:2], b"\x48\xb8")
        pair = self.mutate(image, final, at, old[:2] + (8).to_bytes(8, "little"))
        self.validate(core, *pair, "refute-return",
                      failing_obligation="core_to_final_image_return_abort_and_caller_bytes")

    def alias_jump(self, image):
        reject_at, _ = self.instruction(image, lambda item: item.op == "imm" and item.args == (0, 4 << 32))
        return self.instruction(image, lambda item: item.op == "jmp" and item.args == (reject_at,))

    def test_missing_alias_guard_is_refuted_without_disjointness_premise(self):
        core, image, final = self.artifact()
        at, instruction = self.alias_jump(image)
        pair = self.mutate(image, final, at, b"\x90" * instruction.size)
        self.validate(core, *pair, "refute-alias-guard", failing_obligation="machine_memory_access_bounds")

    def test_unsigned_multiply_replaced_by_not_is_refuted(self):
        core, image, final = self.artifact("multiply")
        at, instruction = self.instruction(image, lambda item: item.op == "dual_mul")
        old = image.text_bytes[at:at + instruction.size]
        self.assertEqual(len(old), 3)
        self.assertEqual(old[1], 0xf7)
        pair = self.mutate(image, final, at, old[:2] + bytes(((old[2] & 0xc7) | (2 << 3),)))
        self.validate(core, *pair, "refute-unsigned-multiply",
                      failing_obligation="core_to_final_image_return_abort_and_caller_bytes")

    def test_variable_count_guard_deletion_is_refuted(self):
        core, image, final = self.artifact("shift")
        rows = self.rows(image)
        matches = [(rows[index + 2][0], rows[index + 2][1])
                   for index, (_, item) in enumerate(rows[:-2])
                   if item.op == "imm" and item.args == (11, 64)
                   and rows[index + 1][1].op == "cmp" and rows[index + 1][1].args == (1, 11)
                   and rows[index + 2][1].op == "jcc" and rows[index + 2][1].args[0] == 3]
        self.assertEqual(len(matches), 1, matches)
        at, instruction = matches[0]
        pair = self.mutate(image, final, at, b"\x90" * instruction.size)
        self.validate(core, *pair, "refute-variable-count",
                      failing_obligation="core_to_final_image_return_abort_and_caller_bytes")

    def test_machine_cycle_is_outside_the_closed_acyclic_profile(self):
        core, image, final = self.artifact()
        at, instruction = self.alias_jump(image)
        self.assertEqual(instruction.size, 5)
        pair = self.mutate(image, final, at, b"\xe9\xfb\xff\xff\xff")
        with self.assertRaises(ValueError):
            validate_dual_q32_artifact(core, *pair, foreign_buffer_exports=(("copy_word", 88),))
        # This is structural refusal, not a fabricated UNSAT coverage result.

    def test_mutable_or_malformed_supplied_bytes_are_rejected(self):
        core, image, final = self.artifact()
        for obj, linked in ((bytearray(image.object_bytes), final),
                            (image.object_bytes, bytearray(final)),
                            (image.object_bytes, final[:-1])):
            with self.subTest(object_type=type(obj).__name__, final_size=len(linked)), \
                    self.assertRaises(ValueError):
                validate_dual_q32_artifact(core, obj, linked,
                                          foreign_buffer_exports=(("copy_word", 88),))


if __name__ == "__main__":
    unittest.main()
