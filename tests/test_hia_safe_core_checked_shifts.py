"""Explicit unsigned checked-shift semantics and exact final-image relations.

Mutated native images are inspected and refuted; they are never loaded.
Actual native witnesses execute only the valid-count domain of validated ELF.
"""
from __future__ import annotations

from copy import deepcopy
import ctypes
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_optimization import build_optimized_direct, OptimizationRejected, verify_optimization
from hepta.hia_program import verify_program
from hepta.hia_program_native import emit_program_machine, compile_program_machine
from hepta.hia_program_runtime import execute_program, HIAProgramTrap
from hepta.hia_safe_core import (
    ARTIFACT_OBLIGATIONS, CHECKED_SHIFT_ARTIFACT_PROFILE, CHECKED_SHIFT_LAYOUT,
    CHECKED_SHIFT_LIMITS, CHECKED_SHIFT_CLAIMS, CLAIMS, WIDTHS_V2,
    SafeCoreRejected, _profile, _checked_shift_profile, _Theory,
    validate_safe_core_artifact,
)
from hepta.hia_safe_core_discovery import checked_shift_validation_description
from hepta.hia_safe_core_elf import _ELF
from hepta.hia_safe_core_x64 import Executor, State, decode, SafeCoreMachineRejected
from tests.test_hia_program import arithmetic, b, branch, c, f, i, jump, ret


def shift_document(direction="shl", typ="u64", version=8):
    result = arithmetic("int." + direction + ".checked", typ)
    result["schema"] = "hepta.hia.program.v" + str(version)
    if version >= 8:
        result["functions"][0]["return_loans"] = [None]
    return result


def reference_outcomes(document):
    import z3
    fn, blocks, _ = _checked_shift_profile(verify_program(document))
    theory = _Theory(z3, 15000, widths=WIDTHS_V2)
    theory.arguments(fn)
    return theory, theory.merge(theory.reference(fn, blocks, None))


def bit_walk(value, count, direction, cf, zf):
    """Concrete ISA oracle: repeated single-bit moves, not a masked shift expression."""
    count %= 64
    result = value
    if not count:
        return result, cf, zf
    for _ in range(count):
        if direction == "shl":
            cf, result = bool(result & (1 << 63)), (result * 2) % (1 << 64)
        else:
            cf, result = bool(result % 2), result // 2
    return result, cf, result == 0


class CheckedShiftAdmissionTests(unittest.TestCase):
    def test_old_profiles_do_not_admit_checked_shifts(self):
        for version in (8, 9):
            for direction in ("shl", "shr"):
                core = verify_program(shift_document(direction, version=version))
                for old_profile in (1, 2, 3):
                    with self.subTest(version=version, direction=direction, profile=old_profile):
                        with self.assertRaises(SafeCoreRejected):
                            _profile(core, profile_version=old_profile)

    def test_new_scope_uses_actual_operation_counts_and_existing_limits(self):
        for version in (8, 9):
            for typ in ("u8", "u16", "u32", "u64", "usize"):
                fn, blocks, scope = _checked_shift_profile(verify_program(shift_document(typ=typ, version=version)))
                self.assertEqual(scope["checked_shifts"], {"int.shl.checked": 1, "int.shr.checked": 0})
                self.assertEqual((scope["entry"], scope["functions"], scope["blocks"], scope["operations"]),
                                 (fn["name"], 1, len(blocks), 1))
                self.assertEqual(scope["core_schema"], "hepta.hia.program.v" + str(version))
        self.assertEqual((CHECKED_SHIFT_LIMITS["blocks"], CHECKED_SHIFT_LIMITS["operations"],
                          CHECKED_SHIFT_LIMITS["borrowed_ranges"]), (16, 64, 0))

    def test_older_core_and_signed_values_remain_outside_new_scope(self):
        for version, typ in ((7, "u64"), (8, "i8"), (8, "i64"), (9, "isize")):
            with self.subTest(version=version, type=typ), self.assertRaises(SafeCoreRejected):
                _checked_shift_profile(verify_program(shift_document(typ=typ, version=version)))

    def test_new_scope_requires_an_actual_shift(self):
        document = shift_document()
        document["functions"][0]["blocks"][0]["ops"][0]["op"] = "int.add.wrap"
        with self.assertRaisesRegex(SafeCoreRejected, "requires a checked shift"):
            _checked_shift_profile(verify_program(document))

    def test_public_scalar_export_is_bound_to_the_exact_single_entry(self):
        document = shift_document()
        name = document["functions"][0]["name"]
        document["exports"] = [name]
        _, _, scope = _checked_shift_profile(verify_program(document))
        self.assertEqual(scope["scalar_entrypoints"], [name])
        document["exports"] = []
        with self.assertRaisesRegex(SafeCoreRejected, "public scalar export"):
            _checked_shift_profile(verify_program(document))

    def test_existing_operation_limit_is_not_increased(self):
        document = shift_document()
        body = document["functions"][0]["blocks"][0]
        body["ops"] = [c("extra_" + str(n), "u64", n) for n in range(64)] + body["ops"]
        with self.assertRaisesRegex(SafeCoreRejected, "block/operation budget"):
            _checked_shift_profile(verify_program(document))

    def test_resource_and_multi_function_domains_remain_rejected(self):
        pair = shift_document()
        extra = deepcopy(pair["functions"][0]); extra["name"] = "other"
        pair["functions"].append(extra)
        with self.assertRaises(SafeCoreRejected):
            _checked_shift_profile(verify_program(pair))
        doc = shift_document()
        fn = doc["functions"][0]
        fn["params"].append({"name": "range", "type": "readbuf"})
        fn["blocks"][0]["params"].append({"name": "range", "type": "readbuf"})
        with self.assertRaises(SafeCoreRejected):
            _checked_shift_profile(verify_program(doc))

    def test_cfg_cycles_remain_rejected(self):
        doc = shift_document()
        fn = doc["functions"][0]
        fn["blocks"] = [
            b("entry", [("a", "u64"), ("z", "u64")], [], jump("cycle", "a", "z")),
            b("cycle", [("ca", "u64"), ("cz", "u64")], [
                i("int.shl.checked", ["ca", "cz"], [("shifted", "u64")])],
                jump("cycle", "shifted", "cz")),
        ]
        with self.assertRaisesRegex(SafeCoreRejected, "loops or recursion"):
            _checked_shift_profile(verify_program(doc))

    def test_instruction_policy_is_an_exact_boolean(self):
        for invalid in (0, 1, None, "true", [], {}):
            with self.subTest(value=repr(invalid)), self.assertRaises(SafeCoreMachineRejected):
                decode(b"\xc3", checked_shift_forms=invalid)

    def test_explicit_artifact_profile_rejects_wrong_version_and_foreign_range(self):
        doc = shift_document()
        for options in ({"profile_version": 1}, {"profile_version": 3},
                        {"profile_version": True}, {"profile_version": 4},
                        {"profile_version": 2, "foreign_buffer_exports": (("calculate", 8),)}):
            with self.subTest(options=options), self.assertRaises(SafeCoreRejected):
                validate_safe_core_artifact(doc, b"not-an-ELF", b"not-an-ELF",
                                           artifact_layout=CHECKED_SHIFT_LAYOUT, **options)

    def test_discovery_is_detached_and_does_not_grant_adoption(self):
        first = checked_shift_validation_description()
        self.assertEqual(first["selection"], {"profile_version": 2, "artifact_layout": CHECKED_SHIFT_LAYOUT})
        self.assertFalse(first["proof_receipt_consumable_via_hia_evaluate_or_hia_adopt"])
        self.assertFalse(first["execution_authority_granted"])
        self.assertFalse(first["prefix_verified_accepted"])
        first["limits"]["operations"] = 999
        first["scope"]["operations"].clear()
        second = checked_shift_validation_description()
        self.assertEqual(second["limits"], CHECKED_SHIFT_LIMITS)
        self.assertIn("int.shl.checked", second["scope"]["operations"])


class CheckedShiftDecoderTests(unittest.TestCase):
    def test_every_register_field_is_decoded_only_under_explicit_selection(self):
        for action, group in (("shl", 4), ("shr", 5)):
            for register in range(16):
                data = bytes((0x48 | (register >> 3), 0xd3, 0xc0 | group << 3 | register & 7))
                with self.subTest(action=action, register=register):
                    instruction = decode(data, checked_shift_forms=True)[0]
                    self.assertEqual((instruction.op, instruction.args, instruction.size),
                                     ("shift_cl", (action, register), 3))
                    with self.assertRaises(SafeCoreMachineRejected):
                        decode(data)

    def test_unreviewed_width_address_prefix_and_arithmetic_forms_reject(self):
        for data in ("d3e0", "40d3e0", "66d3e0", "48d2e0", "48d3f8", "48d3f0",
                     "48d3c0", "48d3a000000000", "48d320", "4ad3e0", "4cd3e0",
                     "f048d3e0", "4848d3e0", "48d3", "c348d3f8"):
            with self.subTest(hex=data), self.assertRaises(SafeCoreMachineRejected):
                decode(bytes.fromhex(data), checked_shift_forms=True)

    def test_branch_into_shift_operand_is_rejected(self):
        # JMP at offset 3 would land inside the preceding D3 instruction.
        with self.assertRaisesRegex(SafeCoreMachineRejected, "instruction boundary"):
            decode(bytes.fromhex("48d3e0e9faffffff"), checked_shift_forms=True)

    def test_signed_overflow_and_other_flag_consumers_reject_even_when_dead(self):
        for cc in (0, 1, 8, 9, 10, 11, 12, 13, 14, 15):
            data = b"\xc3\x48\xd3\xe0" + bytes((0x40, 0x0f, 0x90 | cc, 0xc0))
            with self.subTest(condition=cc), self.assertRaises(SafeCoreMachineRejected):
                decode(data, checked_shift_forms=True)

    def test_all_counts_flags_and_rcx_alias_match_independent_bit_walk(self):
        import z3
        theory = _Theory(z3, 15000, widths=WIDTHS_V2)
        machine = Executor(theory, {"text": bytes.fromhex("48d3e0c3"), "entry": 0, "calls": {}},
                           [], None, checked_shift_forms=True)
        for action in ("shl", "shr"):
            for register in (0, 1, 9):
                for count in range(256):
                    word = ((1 << 63) | (0x123456789abc00) | count) if register == 1 else (
                        (0, 1, (1 << 64) - 1, 1 << 63)[count % 4])
                    registers = {r: theory.bv(0) for r in range(16)}
                    registers[1], registers[register] = theory.bv(count), theory.bv(word)
                    actual_count = word if register == 1 else count
                    cf, zf = bool(count & 1), bool(count & 2)
                    state = State(0, z3.BoolVal(True, ctx=theory.ctx), registers,
                                  {"cf": z3.BoolVal(cf, ctx=theory.ctx), "zf": z3.BoolVal(zf, ctx=theory.ctx)},
                                  {}, {}, theory.memory)
                    machine.shift_cl(state, action, register)
                    expected = bit_walk(word, actual_count, action, cf, zf)
                    observed = (z3.simplify(state.registers[register]).as_long(),
                                z3.is_true(z3.simplify(state.flags["cf"])),
                                z3.is_true(z3.simplify(state.flags["zf"])))
                    self.assertEqual(observed, expected, (action, register, count))

    def test_zero_masked_count_preserves_arbitrary_symbolic_destination_and_flags(self):
        import z3
        theory = _Theory(z3, 15000, widths=WIDTHS_V2)
        machine = Executor(theory, {"text": bytes.fromhex("48d3e0c3"), "entry": 0, "calls": {}},
                           [], None, checked_shift_forms=True)
        for action in ("shl", "shr"):
            for register in (0, 1, 15):
                words = {r: z3.BitVec("reg_" + str(r), 64, ctx=theory.ctx) for r in range(16)}
                before = words[register]
                cf, zf = z3.Bools("old_cf old_zf", ctx=theory.ctx)
                state = State(0, z3.BoolVal(True, ctx=theory.ctx), dict(words), {"cf": cf, "zf": zf}, {}, {}, theory.memory)
                machine.shift_cl(state, action, register)
                solver = z3.Solver(ctx=theory.ctx); solver.set(timeout=5000)
                solver.add((words[1] & theory.bv(63)) == 0,
                           z3.Or(state.registers[register] != before,
                                 state.flags["cf"] != cf, state.flags["zf"] != zf))
                self.assertEqual(solver.check(), z3.unsat)


class CheckedShiftCoreSemanticsTests(unittest.TestCase):
    def test_reference_matches_current_vm_at_width_and_dirty_argument_boundaries(self):
        import z3
        for typ in ("u8", "u16", "u32", "u64", "usize"):
            width, mask = WIDTHS_V2[typ], (1 << WIDTHS_V2[typ]) - 1
            for direction in ("shl", "shr"):
                core = verify_program(shift_document(direction, typ, 9))
                theory, (coverage, abort, value, _) = reference_outcomes(core)
                for raw_a in (0, 1, 1 << (width - 1), mask, (1 << 64) - 1):
                    for raw_count in sorted({0, 1, width - 1, width, width + 1, 63, 64, 65, 255, (1 << 64) - 1}):
                        a, count = raw_a & mask, raw_count & mask
                        pairs = ((theory.words[0], theory.bv(raw_a)), (theory.words[1], theory.bv(raw_count)))
                        observed = lambda term: z3.simplify(z3.substitute(term, *pairs))
                        self.assertTrue(z3.is_true(observed(coverage)))
                        self.assertEqual(z3.is_true(observed(abort)), count >= width)
                        if count >= width:
                            with self.assertRaises(HIAProgramTrap) as caught:
                                execute_program(core, "calculate", [a, count])
                            self.assertEqual(caught.exception.code, "overflow")
                        else:
                            expected = (a * (2 ** count)) % (2 ** width) if direction == "shl" else a // (2 ** count)
                            self.assertEqual(observed(value).as_long(), expected)
                            self.assertEqual(execute_program(core, "calculate", [a, count])["result"], expected)

    def test_left_shift_discards_high_bits_without_an_overflow_trap(self):
        import z3
        for typ in ("u8", "u16", "u32", "u64", "usize"):
            document = shift_document("shl", typ)
            theory, (_, abort, value, _) = reference_outcomes(document)
            top = 1 << (WIDTHS_V2[typ] - 1)
            pairs = ((theory.words[0], theory.bv(top)), (theory.words[1], theory.bv(1)))
            self.assertTrue(z3.is_false(z3.simplify(z3.substitute(abort, *pairs))))
            self.assertEqual(z3.simplify(z3.substitute(value, *pairs)).as_long(), 0)
            self.assertEqual(execute_program(document, "calculate", [top, 1])["result"], 0)

    def test_first_bad_count_precedes_a_later_explicit_trap(self):
        import z3
        document = shift_document()
        document["functions"][0]["blocks"][0]["term"] = {"op": "trap", "code": "bounds"}
        core = verify_program(document)
        for count, code in ((64, "overflow"), (0, "bounds")):
            with self.assertRaises(HIAProgramTrap) as caught:
                execute_program(core, "calculate", [1, count])
            self.assertEqual(caught.exception.code, code)
        fn, blocks, _ = _checked_shift_profile(core)
        theory = _Theory(z3, 15000, widths=WIDTHS_V2); theory.arguments(fn)
        outcomes = theory.reference(fn, blocks, None)
        self.assertEqual([x["kind"] for x in outcomes], ["abort", "abort"])
        first, later = outcomes
        solver = z3.Solver(ctx=theory.ctx); solver.set(timeout=5000)
        solver.add(z3.And(first["path"], later["path"]))
        self.assertEqual(solver.check(), z3.unsat)
        # The native ABI observes these as abort, not as distinct trap codes.
        self.assertFalse(CHECKED_SHIFT_CLAIMS["distinct_native_trap_codes_preserved"])

    def test_source_profile_does_not_mask_count_before_the_guard(self):
        import z3
        for typ, count in (("u8", 8), ("u16", 16), ("u32", 32), ("u64", 64), ("usize", 128)):
            theory, (_, abort, _, _) = reference_outcomes(shift_document(typ=typ))
            pairs = ((theory.words[0], theory.bv(1)), (theory.words[1], theory.bv(count)))
            self.assertTrue(z3.is_true(z3.simplify(z3.substitute(abort, *pairs))))


NATIVE_AVAILABLE = (platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"}
                    and shutil.which("ld") is not None and importlib.util.find_spec("z3") is not None)


@unittest.skipUnless(NATIVE_AVAILABLE, "Linux x86-64, GNU ld and pinned z3-solver are required")
class CheckedShiftArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        retained = os.environ.get("HIA_SAFE_CORE_CHECKED_SHIFT_EVIDENCE")
        if retained:
            cls.root = Path(retained); cls.root.mkdir(parents=False, exist_ok=False)
        else:
            cls.temporary = tempfile.TemporaryDirectory(prefix="hia-checked-shifts-")
            cls.addClassCleanup(cls.temporary.cleanup); cls.root = Path(cls.temporary.name)
        cls.subjects = {}

    def subject(self, direction="shl", typ="u64", version=8):
        key = (direction, typ, version)
        if key not in self.subjects:
            directory = self.root / (direction + "-" + typ + "-v" + str(version))
            directory.mkdir()
            core = verify_program(shift_document(direction, typ, version))
            image = emit_program_machine(core)
            final = directory / "candidate.so"
            compilation = compile_program_machine(image, program=core, output=final, linker="ld")
            (directory / "source.json").write_bytes(core.canonical_bytes)
            (directory / "candidate.o").write_bytes(image.object_bytes)
            (directory / "compilation.json").write_text(json.dumps(compilation, sort_keys=True, indent=2) + "\n")
            self.subjects[key] = core, image, final.read_bytes(), final
        return self.subjects[key]

    def prove(self, core, image, final_bytes, *, name):
        report = validate_safe_core_artifact(core, image.object_bytes, final_bytes,
            profile_version=2, artifact_layout=CHECKED_SHIFT_LAYOUT,
            query_directory=self.root / (name + "-queries"))
        (self.root / (name + "-validation.json")).write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
        self.assertTrue(report["ok"] and report["complete"])
        self.assertEqual(report["profile"], CHECKED_SHIFT_ARTIFACT_PROFILE)
        self.assertEqual(report["checked_shift_profile"], _checked_shift_profile(core)[2])
        self.assertEqual(report["claims"], {**CLAIMS, **CHECKED_SHIFT_CLAIMS})
        self.assertEqual([(x["name"], x["result"]) for x in report["obligations"]], list(ARTIFACT_OBLIGATIONS))
        self.assertEqual(report["subject"]["final_image_sha256"], sha256(final_bytes).hexdigest())
        self.assertFalse(report["checker"]["producer_reemission_used"])
        self.assertFalse(report["claims"]["machine_checked_isa_refinement_proved"])
        return report

    def mutate(self, image, final_bytes, offset, replacement):
        pair = []
        for raw, elf_kind in ((image.object_bytes, 1), (final_bytes, 3)):
            data = bytearray(raw)
            start = _ELF(raw, elf_kind).section(".text")["offset"] + offset
            data[start:start + len(replacement)] = replacement
            pair.append(bytes(data))
        return pair

    def refute(self, core, pair, name):
        (self.root / (name + "-mutated.o")).write_bytes(pair[0])
        (self.root / (name + "-mutated.so")).write_bytes(pair[1])
        with self.assertRaises(SafeCoreRejected) as caught:
            validate_safe_core_artifact(core, *pair, profile_version=2,
                artifact_layout=CHECKED_SHIFT_LAYOUT, query_directory=self.root / (name + "-queries"))
        report = caught.exception.validation
        self.assertEqual(report["status"], "refuted")
        self.assertFalse(report["ok"] or report["complete"])
        self.assertEqual(report["claims"], {})
        self.assertEqual(caught.exception.counterexample["obligation"],
                         "core_to_final_image_return_abort_and_caller_bytes")
        (self.root / (name + "-refutation.json")).write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
        (self.root / (name + "-counterexample.json")).write_text(
            json.dumps(caught.exception.counterexample, sort_keys=True, indent=2) + "\n")
        return caught.exception.counterexample

    def shift_offset(self, image):
        rows = [(offset, row) for offset, row in decode(image.text_bytes, checked_shift_forms=True).items()
                if row.op == "shift_cl"]
        self.assertEqual(len(rows), 1)
        return rows[0]

    def guard_offset(self, image):
        instructions = decode(image.text_bytes, checked_shift_forms=True)
        shift, _ = self.shift_offset(image)
        rows = [(offset, row) for offset, row in instructions.items()
                if offset < shift and row.op == "jcc" and row.args[0] == 3]
        self.assertEqual(len(rows), 1)
        return rows[0]

    def test_actual_v8_v9_all_unsigned_widths_prove_and_execute_valid_counts(self):
        for version in (8, 9):
            for typ in ("u8", "u16", "u32", "u64", "usize"):
                width, mask = WIDTHS_V2[typ], (1 << WIDTHS_V2[typ]) - 1
                for direction in ("shl", "shr"):
                    core, image, data, final = self.subject(direction, typ, version)
                    name = "positive-" + direction + "-" + typ + "-" + str(version)
                    self.prove(core, image, data, name=name)
                    function = ctypes.CDLL(str(final)).calculate
                    function.argtypes, function.restype = [ctypes.c_uint64, ctypes.c_uint64], ctypes.c_uint64
                    for a in (0, 1, 1 << (width - 1), mask, (1 << 64) - 1):
                        for count in (0, 1, width - 1):
                            # The new proof does not itself grant execution;
                            # this test explicitly executes only its own exact
                            # built ELF on the valid-count domain.
                            expected = ((a & mask) << count) & mask if direction == "shl" else (a & mask) >> count
                            self.assertEqual(function(a, count), expected)
                            if width < 64:
                                dirty_count = count | (1 << width)
                                self.assertEqual(function(a, dirty_count), expected)

    def test_supplied_bytes_proof_does_not_invoke_the_emitter(self):
        core, image, data, _ = self.subject()
        with patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("producer must not run")):
            self.prove(core, image, data, name="independent-producer")

    def test_wrong_shift_direction_is_refuted(self):
        core, image, data, _ = self.subject()
        offset, _ = self.shift_offset(image)
        self.assertEqual(image.text_bytes[offset:offset + 3], bytes.fromhex("48d3e0"))
        self.refute(core, self.mutate(image, data, offset, bytes.fromhex("48d3e8")), "wrong-direction")

    def test_removed_count_guard_is_refuted_at_the_complete_count(self):
        core, image, data, _ = self.subject()
        offset, guard = self.guard_offset(image)
        counterexample = self.refute(core, self.mutate(image, data, offset, b"\x90" * guard.size), "removed-guard")
        self.assertGreaterEqual(counterexample["abi_words"][1], 64)

    def test_equal_to_width_must_abort_in_both_shift_directions(self):
        for direction in ("shl", "shr"):
            core, image, data, _ = self.subject(direction)
            offset, _ = self.guard_offset(image)
            self.assertEqual(image.text_bytes[offset:offset + 2], bytes.fromhex("0f83"))
            counterexample = self.refute(core, self.mutate(image, data, offset, bytes.fromhex("0f87")),
                                        "equal-width-" + direction)
            self.assertEqual(counterexample["abi_words"][1], 64)

    def test_u8_guard_cannot_use_the_machine_width(self):
        core, image, data, _ = self.subject(typ="u8")
        instructions = decode(image.text_bytes, checked_shift_forms=True)
        rows = [(offset, row) for offset, row in instructions.items() if row.op == "imm" and row.args == (11, 8)]
        self.assertEqual(len(rows), 1)
        offset, instruction = rows[0]
        replacement = image.text_bytes[offset:offset + 2] + (64).to_bytes(8, "little")
        self.assertEqual(len(replacement), instruction.size)
        counterexample = self.refute(core, self.mutate(image, data, offset, replacement), "wrong-u8-guard")
        self.assertTrue(8 <= counterexample["abi_words"][1] & 255 < 64)

    def test_narrow_left_shift_result_must_be_truncated(self):
        core, image, data, _ = self.subject(typ="u8")
        offset, _ = self.shift_offset(image)
        instructions = decode(image.text_bytes, checked_shift_forms=True)
        functions = {row["name"]: row for row in _ELF(image.object_bytes, 1).symbols(".symtab")
                     if row["info"] & 15 == 2 and row["shndx"] != 0}
        self.assertEqual(set(functions), {"__hia_native_fn_0", "calculate"})
        body, wrapper = functions["__hia_native_fn_0"], functions["calculate"]
        self.assertTrue(body["value"] <= offset < body["value"] + body["size"])
        calls = [(at, row) for at, row in instructions.items()
                 if wrapper["value"] <= at < wrapper["value"] + wrapper["size"] and row.op == "call"]
        self.assertEqual(len(calls), 1)
        all_narrow = [(at, row) for at, row in instructions.items()
                      if row.op in {"shl", "shr"} and row.args == (0, 56)]
        body_result = [(at, row) for at, row in all_narrow
                       if offset < at < body["value"] + body["size"]]
        wrapper_result = [(at, row) for at, row in all_narrow
                          if calls[0][0] < at < wrapper["value"] + wrapper["size"]]
        wrapper_inputs = [(at, row) for at, row in all_narrow
                          if wrapper["value"] <= at < calls[0][0]]
        self.assertEqual([row.op for _, row in body_result], ["shl", "shr"])
        self.assertEqual([row.op for _, row in wrapper_result], ["shl", "shr"])
        self.assertEqual([row.op for _, row in wrapper_inputs], ["shl", "shr"] * 2)
        self.assertEqual(len(all_narrow), 8)
        # Remove both result normalizations while retaining both ABI input
        # normalizations and the complete checked-count guard.
        narrow = body_result + wrapper_result
        pair = [image.object_bytes, data]
        for at, row in narrow:
            for n, elf_kind in ((0, 1), (1, 3)):
                changed = bytearray(pair[n]); start = _ELF(pair[n], elf_kind).section(".text")["offset"]
                changed[start + at + row.size - 1] = 0
                pair[n] = bytes(changed)
        counterexample = self.refute(core, pair, "removed-u8-normalization")
        value, count = (word & 255 for word in counterexample["abi_words"])
        self.assertLess(count, 8)
        self.assertGreater(value << count, 255)

    def test_signed_shift_encoding_cannot_enter_the_unsigned_model(self):
        core, image, data, _ = self.subject("shr")
        offset, _ = self.shift_offset(image)
        with self.assertRaises(SafeCoreMachineRejected):
            validate_safe_core_artifact(core, *self.mutate(image, data, offset, bytes.fromhex("48d3f8")),
                                       profile_version=2, artifact_layout=CHECKED_SHIFT_LAYOUT)

    def test_typed_branch_edges_and_untaken_bad_count_are_preserved(self):
        params = [("a", "u16"), ("count", "u16"), ("choose", "bool")]
        doc = {"schema": "hepta.hia.program.v9", "module": "shift_cfg", "functions": [
            f("calculate", params, ["u16"], ["trap"], [
                b("entry", params, [], branch("choose", ("shift", "a", "count"), ("identity", "a"))),
                b("shift", [("sa", "u16"), ("sc", "u16")], [
                    i("int.shl.checked", ["sa", "sc"], [("result", "u16")])], jump("join", "result")),
                b("identity", [("ia", "u16")], [], jump("join", "ia")),
                b("join", [("answer", "u16")], [], ret("answer")),
            ])]}
        doc["functions"][0]["return_loans"] = [None]
        core = verify_program(doc); image = emit_program_machine(core)
        final = self.root / "cfg.so"
        compile_program_machine(image, program=core, output=final, linker="ld")
        self.prove(core, image, final.read_bytes(), name="typed-cfg")
        function = ctypes.CDLL(str(final)).calculate
        function.argtypes, function.restype = [ctypes.c_uint64] * 3, ctypes.c_uint64
        self.assertEqual(function(65535, 65535, 0), 65535)
        self.assertEqual(function(65535, 15, 1), 32768)
        self.assertEqual(execute_program(core, "calculate", [65535, 65535, False])["result"], 65535)

    def test_direct_builder_requires_fresh_core_equivalence_and_exact_shift_model(self):
        candidate = shift_document("shr", "u32", 9)
        original = deepcopy(candidate)
        original["functions"][0]["blocks"][0]["ops"] = [
            c("zero", "u32", 0), i("int.add.wrap", ["a", "zero"], [("equivalent", "u32")]),
            i("int.shr.checked", ["equivalent", "z"], [("r", "u32")]),
        ]
        path = self.root / "optimized.so"
        report = build_optimized_direct(original, candidate, path, kind="shared",
                                        machine_validation="safe-core-checked-shifts")
        self.assertEqual(report["verification"]["status"], "verified")
        self.assertEqual(report["machine_validation"]["profile"], CHECKED_SHIFT_ARTIFACT_PROFILE)
        self.assertEqual(report["binding"]["machine_validation"], "safe-core-checked-shifts")
        self.assertTrue(report["claims"]["independent_final_image_refinement_checked"])
        self.assertFalse(report["claims"]["backend_refinement_proved"])
        self.assertEqual(sha256(path.read_bytes()).hexdigest(), report["binding"]["artifact_sha256"])
        (self.root / "optimized-build.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")

    def test_old_selection_and_invalid_new_selections_do_not_publish(self):
        core, _, _, _ = self.subject()
        for label, options in (
            ("old", {"machine_validation": "safe-core", "kind": "shared"}),
            ("object", {"machine_validation": "safe-core-checked-shifts", "kind": "object"}),
            ("range", {"machine_validation": "safe-core-checked-shifts", "kind": "shared",
                       "foreign_buffer_exports": (("calculate", 1),)}),
        ):
            path = self.root / ("refused-" + label + ".so")
            with self.subTest(label=label), self.assertRaises(OptimizationRejected):
                build_optimized_direct(core, core, path, **options)
            self.assertFalse(path.exists())

    def test_prefix_verified_and_unknown_are_never_accepted_by_direct_builder(self):
        core, _, _, _ = self.subject()
        for status in ("prefix_verified", "unknown", "timeout", "rejected"):
            path = self.root / ("not-verified-" + status + ".so")
            with patch("hepta.hia_optimization.verify_optimization", return_value={"status": status, "reason": "not an ordinary proof"}):
                with self.assertRaisesRegex(OptimizationRejected, "E_HIA_OPT_NOT_VERIFIED"):
                    build_optimized_direct(core, core, path, kind="shared", machine_validation="safe-core-checked-shifts")
            self.assertFalse(path.exists())

    def test_incomplete_or_relabelled_machine_receipt_never_publishes(self):
        core, _, _, _ = self.subject()
        actual_validator = validate_safe_core_artifact
        for label, edit in (
            ("incomplete", lambda r: r.update(complete=False)),
            ("profile", lambda r: r.update(profile="other")),
            ("claims", lambda r: r["claims"].update(signed_shifts_proved=True)),
            ("missing-obligation", lambda r: r["obligations"].pop()),
            ("scope", lambda r: r["checked_shift_profile"].update(operations=0)),
        ):
            path = self.root / ("bad-receipt-" + label + ".so")

            def mutate_current_subject(*args, **kwargs):
                report = actual_validator(*args, **kwargs)
                edit(report)
                return report

            message = "incomplete final-image" if label == "incomplete" else "checked-shift scope"
            with patch("hepta.hia_safe_core.validate_safe_core_artifact", side_effect=mutate_current_subject):
                with self.subTest(label=label), self.assertRaisesRegex(OptimizationRejected, message):
                    build_optimized_direct(core, core, path, kind="shared", machine_validation="safe-core-checked-shifts")
            self.assertFalse(path.exists())

    def test_expired_final_identity_check_leaves_no_positive_claims(self):
        import hepta.hia_safe_core as checker
        core, image, data, _ = self.subject()
        original_identity, original_clock = checker._solver_identity, checker._Theory.check_time
        identities = []

        def identify(z):
            result = original_identity(z); identities.append(result); return result

        def deadline(theory):
            if len(identities) >= 2:
                raise SafeCoreRejected("controlled final-window deadline")
            original_clock(theory)

        with patch.object(checker, "_solver_identity", side_effect=identify), patch.object(checker._Theory, "check_time", deadline):
            with self.assertRaises(SafeCoreRejected) as caught:
                validate_safe_core_artifact(core, image.object_bytes, data,
                    profile_version=2, artifact_layout=CHECKED_SHIFT_LAYOUT)
        result = caught.exception.validation
        self.assertEqual(result["status"], "unknown")
        self.assertFalse(result["ok"] or result["complete"])
        self.assertEqual(result["claims"], {})


if __name__ == "__main__":
    unittest.main()
