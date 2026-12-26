"""Finite v9 borrowed-word64 direct calls checked against actual supplied ELF.

Builds supply test data only. The validator cannot call the compiler/linker,
and no generated machine code is loaded or run. VM comparisons are independent
finite source-model controls, not the all-input proof oracle.
"""
from __future__ import annotations
import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import z3
import hepta.hia_program_native as native

from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_program_native import compile_program_machine, emit_program_machine
from hepta.hia_safe_core import (
    ARTIFACT_OBLIGATIONS, SafeCoreRejected, WORD64_CALL_ARTIFACT_PROFILE,
    WORD64_CALL_LAYOUT, WIDTHS_V2, _Theory, _word64_call_profile,
    validate_safe_core_artifact,
)
from hepta.hia_safe_core_elf import _ELF, SafeCoreELFRejected, bind_scalar_calls_artifact
from hepta.hia_safe_core_x64 import decode, SafeCoreMachineRejected
from tests.test_hia_program import b, branch, c, f, i, ret
from tools.check_hia_safe_core import check, main


def document(kind="load", order="be", read_order="le", depth=2):
    mutable = kind != "load"
    loan = "mutbuf" if mutable else "readbuf"
    params = [("buffer", loan), ("offset", "usize")]
    if mutable:
        params.append(("value", "u64"))
    if kind != "store":
        if kind == "overlap":
            params.append(("read_offset", "usize"))
        params.append(("expected", "u64"))
    names = [name for name, _ in params]
    functions = []
    for number in range(depth):
        name = "entry" if number == 0 else "helper" + str(number)
        if number < depth - 1:
            ops = [i("call", names, [("answer", "u32")], function="helper" + str(number + 1))]
        else:
            ops = []
            if mutable:
                ops.append(i("buffer.store.u64." + order, ["buffer", "offset", "value"]))
            if kind != "store":
                read_offset = "read_offset" if kind == "overlap" else "offset"
                ops.extend([
                    i("buffer.load.u64." + (order if kind == "load" else read_order),
                      ["buffer", read_offset], [("loaded", "u64")]),
                    i("compare.eq", ["loaded", "expected"], [("equal", "bool")]),
                    c("yes", "u32", 1), c("no", "u32", 0),
                    i("select", ["equal", "yes", "no"], [("answer", "u32")])])
            else:
                ops.append(c("answer", "u32", 0))
        effects = (["write"] if mutable else []) + (["read"] if kind != "store" else []) + ["trap"]
        functions.append(f(name, params, ["u32"], effects, [b("entry", params, ops, ret("answer"))]))
    return {"schema": "hepta.hia.program.v9", "module": "word64_calls", "functions": functions}


def repeated_document():
    params = [("buffer", "readbuf"), ("offset", "usize"), ("expected", "u64")]
    helper_params = [("view", "readbuf"), ("index", "usize")]
    ops = [i("call", ["buffer", "offset"], [("a", "u64")], function="big"),
           i("call", ["buffer", "offset"], [("b", "u64")], function="big"),
           i("call", ["buffer", "offset"], [("c", "u64")], function="little"),
           i("compare.eq", ["a", "expected"], [("equal", "bool")]),
           c("yes", "u32", 1), c("no", "u32", 0),
           i("select", ["equal", "yes", "no"], [("answer", "u32")])]
    functions = [f("entry", params, ["u32"], ["read", "trap"], [b("entry", params, ops, ret("answer"))])]
    for name, order in (("big", "be"), ("little", "le")):
        functions.append(f(name, helper_params, ["u64"], ["read", "trap"],
            [b("entry", helper_params,
               [i("buffer.load.u64." + order, ["view", "index"], [("word", "u64")])], ret("word"))]))
    return {"schema": "hepta.hia.program.v9", "module": "repeated_word_calls", "functions": functions}


class Word64CallProfileTests(unittest.TestCase):
    def test_source_profile_is_explicit_finite_and_preserves_old_refusals(self):
        core = verify_program(document())
        fn, _, metadata = _word64_call_profile(core, (("entry", 32),))
        self.assertEqual(fn["name"], "entry")
        self.assertEqual(metadata["expanded_calls"], 1)
        self.assertEqual(metadata["borrowed_transfers"], [{
            "caller": "entry", "callee": "helper1",
            "borrowed_arguments": [{"parameter": 0, "type": "readbuf", "entry_range": "word64_call_input_0"}]}])
        for manifest in ((), [["entry", 32]], (("entry", True),), (("entry", 0),),
                         (("entry", 1 << 21),), (("missing", 32),), (("helper1", 32), ("entry", 32))):
            with self.subTest(manifest=manifest), self.assertRaises(SafeCoreRejected):
                _word64_call_profile(core, manifest)

    def test_recursion_branching_unreachable_and_five_functions_remain_unsupported(self):
        cases = []
        recursive = document()
        recursive["functions"][1]["blocks"][0]["ops"].insert(0,
            i("call", ["buffer", "offset", "expected"], [("again", "u32")], function="entry"))
        cases.append(recursive)
        cases.append(document(depth=5))
        dead = document()
        dead["functions"].append(copy.deepcopy(dead["functions"][-1]))
        dead["functions"][-1]["name"] = "unreachable"
        cases.append(dead)
        branching = document()
        helper = branching["functions"][1]
        params = helper["params"]
        helper["blocks"] = [
            b("entry", [(p["name"], p["type"]) for p in params],
              [c("yes", "bool", True)], branch("yes", ("left", *[p["name"] for p in params]),
                                               ("right", *[p["name"] for p in params]))),
            copy.deepcopy(helper["blocks"][0]), copy.deepcopy(helper["blocks"][0])]
        helper["blocks"][1]["id"] = "left"
        helper["blocks"][2]["id"] = "right"
        for block in helper["blocks"][1:]:
            definitions = block["params"] + [value for op in block["ops"] for value in op["out"]]
            names = {value["name"]: block["id"] + "_" + value["name"] for value in definitions}
            for value in block["params"]:
                value["name"] = names[value["name"]]
            for op in block["ops"]:
                op["args"] = [names[name] for name in op["args"]]
                for value in op["out"]:
                    value["name"] = names[value["name"]]
            block["term"]["values"] = [names[name] for name in block["term"]["values"]]
        cases.append(branching)
        for number, doc in enumerate(cases):
            with self.subTest(case=number), self.assertRaises(SafeCoreRejected):
                _word64_call_profile(verify_program(doc), (("entry", 32),))

    def test_signed_owned_reborrow_and_v8_word_memory_are_not_in_the_profile(self):
        # These are source-profile restrictions, even when ordinary Core can
        # represent the feature. No version number bypasses them.
        signed = document("store", "le")
        for fn in signed["functions"]:
            fn["params"].append({"name": "signed", "type": "i32"})
            fn["blocks"][0]["params"].append({"name": "signed", "type": "i32"})
        signed["functions"][0]["blocks"][0]["ops"][0]["args"].append("signed")
        with self.assertRaises(SafeCoreRejected):
            _word64_call_profile(verify_program(signed), (("entry", 32),))
        owned = document()
        leaf = owned["functions"][-1]
        leaf["effects"].append("alloc")
        leaf["blocks"][0]["ops"] = [c("size", "usize", 8),
            i("buffer.new", ["size"], [("owned", "buffer")]),
            i("owner.drop", ["owned"]), *leaf["blocks"][0]["ops"]]
        owned["functions"][0]["effects"].append("alloc")
        with self.assertRaises(SafeCoreRejected):
            _word64_call_profile(verify_program(owned), (("entry", 32),))
        reborrow = document("store")
        for fn in reborrow["functions"]:
            fn["effects"] = ["read", "write", "trap"]
        leaf = reborrow["functions"][-1]
        leaf["blocks"][0]["ops"] = [i("borrow.read", ["buffer"], [("loan", "readbuf")]),
            i("buffer.load.u64.le", ["loan", "offset"], [("ignored", "u64")]),
            i("loan.end", ["loan"]), *leaf["blocks"][0]["ops"]]
        with self.assertRaises(SafeCoreRejected):
            _word64_call_profile(verify_program(reborrow), (("entry", 32),))
        v8 = document()
        v8["schema"] = "hepta.hia.program.v8"
        with self.assertRaises(HIAProgramRejected):
            verify_program(v8)

    def test_argument_word_range_and_expansion_limits_are_real(self):
        wide = document("overlap")
        for fn in wide["functions"]:
            fn["params"].append({"name": "extra", "type": "u64"})
            fn["blocks"][0]["params"].append({"name": "extra", "type": "u64"})
        wide["functions"][0]["blocks"][0]["ops"][0]["args"].append("extra")
        with self.assertRaisesRegex(SafeCoreRejected, "six words"):
            _word64_call_profile(verify_program(wide), (("entry", 32),))
        doc = document(depth=4)
        for fn in doc["functions"][:-1]:
            original = fn["blocks"][0]["ops"][0]
            fn["blocks"][0]["ops"] = [
                {**copy.deepcopy(original), "out": [{"name": "value" + str(n), "type": "u32"}]}
                for n in range(9)]
            fn["blocks"][0]["term"] = ret("value8")
        with self.assertRaisesRegex(SafeCoreRejected, "expansion budget|expanded operation budget"):
            _word64_call_profile(verify_program(doc), (("entry", 32),))

    def test_hygienic_source_expansion_matches_the_independent_core_vm(self):
        from hepta.hia_program_runtime import _Machine, _View, HIAProgramTrap
        doc = document("overlap", "be", "le", depth=4)
        # Deliberately collide authored names with the expansion's output names.
        for fn in doc["functions"]:
            old, new = "offset", "word64_call_value_1"
            for p in fn["params"] + fn["blocks"][0]["params"]:
                if p["name"] == old:
                    p["name"] = new
            for op in fn["blocks"][0]["ops"]:
                op["args"] = [new if arg == old else arg for arg in op["args"]]
        checked = verify_program(doc)
        fn, blocks, metadata = _word64_call_profile(checked, (("entry", 32),))
        self.assertEqual(metadata["expanded_calls"], 3)
        original = bytes(range(24))
        samples = [(0, 0), (1, 5), (8, 9), (16, 16), (17, 0), ((1 << 64) - 1, 0), (0, 17)]
        for offset, read_offset in samples:
            machine = _Machine(checked, 10000, 64, None, 16)
            owner = machine.new_owner(bytearray(original))
            view = _View(owner, True)
            value, expected = 0x0102030405060708, 0
            args = [view, offset, value, read_offset, expected]
            try:
                vm_value = machine.invoke(machine.functions["entry"], args)[0]
                vm_abort = False
            except HIAProgramTrap:
                vm_value, vm_abort = 0, True
            theory = _Theory(z3, 15000, widths=WIDTHS_V2)
            theory.arguments(fn)
            coverage, abort, result, memory = theory.merge(theory.reference(fn, blocks, 32))
            ptr = 0x100000
            substitutions = [(word, theory.bv(v)) for word, v in zip(
                theory.words, [ptr, len(original), offset, value, read_offset, expected])]
            concrete_memory = z3.K(z3.BitVecSort(64, theory.ctx), z3.BitVecVal(0, 8, ctx=theory.ctx))
            for n, byte in enumerate(original):
                concrete_memory = z3.Store(concrete_memory, theory.bv(ptr + n),
                                           z3.BitVecVal(byte, 8, ctx=theory.ctx))
            substitutions.append((theory.memory, concrete_memory))
            observe = lambda term: z3.simplify(z3.substitute(term, *substitutions))
            with self.subTest(offset=offset, read_offset=read_offset):
                self.assertTrue(z3.is_true(observe(coverage)))
                self.assertEqual(z3.is_true(observe(abort)), vm_abort)
                if not vm_abort:
                    self.assertEqual(observe(result).as_long(), vm_value)
                observed_bytes = bytes(observe(z3.Select(memory, theory.bv(ptr + n))).as_long()
                                       for n in range(len(original)))
                self.assertEqual(observed_bytes, bytes(owner.data))


class Word64CallArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        retained = os.environ.get("HIA_WORD64_CALL_EVIDENCE")
        if retained:
            cls.root = Path(retained)
            cls.root.mkdir(parents=False, exist_ok=False)
        else:
            tmp = tempfile.TemporaryDirectory(prefix="hia-word64-calls-")
            cls.addClassCleanup(tmp.cleanup)
            cls.root = Path(tmp.name)
        cls.cache = {}

    def artifact(self, name, doc):
        if name not in self.cache:
            core = verify_program(doc)
            image = emit_program_machine(core, foreign_buffer_exports=(("entry", 32),))
            directory = self.root / ("build-" + name)
            directory.mkdir()
            final = directory / "candidate.so"
            commands = []
            compile_program_machine(image, program=core, output=final, linker="ld", command_log=commands)
            (directory / "core.json").write_bytes(core.canonical_bytes)
            (directory / "candidate.o").write_bytes(image.object_bytes)
            (directory / "link.json").write_text(json.dumps(commands, sort_keys=True, indent=2) + "\n")
            self.cache[name] = core, image, final.read_bytes()
        return self.cache[name]

    def validate(self, core, obj, final, name, *, expected="smt_validated"):
        directory = self.root / name
        directory.mkdir()
        (directory / "core.json").write_bytes(core.canonical_bytes)
        (directory / "candidate.o").write_bytes(obj)
        (directory / "candidate.so").write_bytes(final)
        with patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("producer invoked")), \
                patch("hepta.hia_program_native.compile_program_machine", side_effect=AssertionError("linker invoked")):
            try:
                report = validate_safe_core_artifact(
                    core, obj, final, profile_version=3, artifact_layout=WORD64_CALL_LAYOUT,
                    foreign_buffer_exports=(("entry", 32),), timeout_ms=60000,
                    query_directory=directory / "queries")
            except SafeCoreRejected as error:
                if expected != "refuted":
                    raise
                self.assertIsNotNone(error.counterexample)
                report = error.validation
                (directory / "counterexample.json").write_text(json.dumps(error.counterexample, indent=2) + "\n")
        (directory / "validation.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
        self.assertEqual(report["status"], expected)
        self.assertEqual(report["profile"], WORD64_CALL_ARTIFACT_PROFILE)
        self.assertEqual(report["subject"]["core_sha256"], core.sha256)
        self.assertEqual(report["subject"]["object_sha256"], sha256(obj).hexdigest())
        self.assertEqual(report["subject"]["final_image_sha256"], sha256(final).hexdigest())
        self.assertEqual(report["subject"]["artifact_layout"], WORD64_CALL_LAYOUT)
        self.assertFalse(report["checker"]["producer_reemission_used"])
        self.assertEqual(report["image_binding"]["final_image_sha256"], sha256(final).hexdigest())
        if expected == "smt_validated":
            self.assertEqual([(r["name"], r["result"]) for r in report["obligations"]],
                             list(ARTIFACT_OBLIGATIONS))
            self.assertTrue(report["complete"])
            self.assertTrue(report["claims"]["same_borrowed_range_across_calls_checked"])
            self.assertFalse(report["claims"]["recursive_calls_proved"])
            self.assertFalse(report["claims"]["returned_borrowed_values_proved"])
            self.assertFalse(report["claims"]["whole_language_soundness_proved"])
            self.assertFalse(report["claims"]["serialized_receipt_authorizes_execution"])
        else:
            self.assertFalse(report["complete"])
            self.assertEqual(report["claims"], {})
            self.assertEqual(report["obligations"][-1]["result"], "sat")
        return report

    def mutate_pair(self, image, final, offset, replacement):
        result = []
        for raw, kind in ((image.object_bytes, 1), (final, 3)):
            elf = _ELF(raw, kind)
            changed = bytearray(raw)
            start = elf.section(".text")["offset"] + offset
            changed[start:start + len(replacement)] = replacement
            result.append(bytes(changed))
        return result

    def function_instructions(self, image, symbol):
        elf = _ELF(image.object_bytes, 1)
        row = next(row for row in elf.symbols(".symtab") if row["name"] == symbol)
        return [(at, ins) for at, ins in decode(image.text_bytes, word_memory_forms=True).items()
                if row["value"] <= at < row["value"] + row["size"]]

    def test_all_four_word_operations_prove_on_actual_nested_calls(self):
        for kind in ("load", "store"):
            for order in ("le", "be"):
                name = kind + "-" + order
                core, image, final = self.artifact(name, document(kind, order))
                self.validate(core, image.object_bytes, final, "proof-" + name)

    def test_four_functions_entry_last_and_repeated_calls_are_not_name_order_assumptions(self):
        doc = document("overlap", "be", "le", depth=4)
        doc["functions"].reverse()
        core, image, final = self.artifact("depth", doc)
        proof = self.validate(core, image.object_bytes, final, "proof-depth")
        self.assertEqual(proof["word64_call_profile"]["functions"], ["helper3", "helper2", "helper1", "entry"])
        self.assertEqual(proof["word64_call_profile"]["expanded_calls"], 3)
        core, image, final = self.artifact("repeat", repeated_document())
        proof = self.validate(core, image.object_bytes, final, "proof-repeat")
        self.assertEqual(proof["word64_call_profile"]["expanded_calls"], 3)

    def test_mutable_loan_passed_readonly_keeps_prior_store_and_exact_range(self):
        doc = repeated_document()
        entry = doc["functions"][0]
        for p in (entry["params"][0], entry["blocks"][0]["params"][0]):
            p["type"] = "mutbuf"
        entry["effects"] = ["read", "write", "trap"]
        entry["blocks"][0]["ops"][:0] = [
            i("buffer.store.u64.be", ["buffer", "offset", "expected"])]
        core, image, final = self.artifact("mut-to-read", doc)
        self.validate(core, image.object_bytes, final, "proof-mut-to-read")

    def test_original_profiles_and_wrong_explicit_version_stay_closed(self):
        core, image, final = self.artifact("closed", document())
        for version in (1, 2, 3):
            with self.subTest(default=version), self.assertRaises(SafeCoreRejected):
                validate_safe_core_artifact(core, image.object_bytes, final, profile_version=version,
                                           foreign_buffer_exports=(("entry", 32),))
        for version in (1, 2, True, "3"):
            with self.subTest(explicit=version), self.assertRaises(SafeCoreRejected):
                validate_safe_core_artifact(core, image.object_bytes, final, profile_version=version,
                    artifact_layout=WORD64_CALL_LAYOUT, foreign_buffer_exports=(("entry", 32),))
        with self.assertRaisesRegex(SafeCoreRejected, "without borrowed ranges"):
            validate_safe_core_artifact(core, image.object_bytes, final, profile_version=2,
                artifact_layout="hia.scalar-calls.elf.v1", foreign_buffer_exports=(("entry", 32),))

    def test_wrong_callee_with_consistent_object_and_final_relocations_is_refuted(self):
        core, image, final = self.artifact("wrong-callee", repeated_document())
        obj = _ELF(image.object_bytes, 1)
        symbols = obj.symbols(".symtab")
        source = next(n for n, row in enumerate(symbols) if row["name"] == "__hia_native_fn_1")
        replacement = next(n for n, row in enumerate(symbols) if row["name"] == "__hia_native_fn_2")
        rel = obj.section(".rela.text")
        changed_obj, changed_final = bytearray(image.object_bytes), bytearray(final)
        final_text = _ELF(final, 3).section(".text")
        count = 0
        for at in range(0, rel["size"], 24):
            offset, info, _ = struct.unpack_from("<QQq", rel["data"], at)
            if info >> 32 == source:
                struct.pack_into("<Q", changed_obj, rel["offset"] + at + 8, replacement << 32 | 4)
                target = symbols[replacement]["value"]
                struct.pack_into("<i", changed_final, final_text["offset"] + offset, target - offset - 4)
                count += 1
                break
        self.assertEqual(count, 1)
        pair = bytes(changed_obj), bytes(changed_final)
        bind_scalar_calls_artifact(*pair, "entry", 3)
        proof = self.validate(core, *pair, "refute-wrong-callee", expected="refuted")
        self.assertEqual(proof["obligations"][-1]["name"], "core_to_final_image_return_abort_and_caller_bytes")

    def test_callee_pointer_length_transfer_cannot_be_conflated(self):
        core, image, final = self.artifact("loan-transfer", document())
        rows = [(at, ins) for at, ins in self.function_instructions(image, "__hia_native_fn_1")
                if ins.op == "load" and ins.args == (0, 7, 8)]
        self.assertEqual(len(rows), 1)
        at, ins = rows[0]
        raw = image.text_bytes[at:at + ins.size]
        self.assertEqual(len(raw), 7)
        pair = self.mutate_pair(image, final, at, raw[:3] + struct.pack("<i", 0))
        bind_scalar_calls_artifact(*pair, "entry", 2)
        proof = self.validate(core, *pair, "refute-loan-length", expected="refuted")
        self.assertIn(proof["obligations"][-1]["name"], {
            "machine_memory_access_bounds", "core_to_final_image_return_abort_and_caller_bytes"})

    def test_return_abi_result_destination_is_independently_checked(self):
        core, image, final = self.artifact("result-abi", document())
        rows = [(at, ins) for at, ins in self.function_instructions(image, "__hia_native_fn_1")
                if ins.op == "store" and ins.args == (10, 0, 0)]
        self.assertEqual(len(rows), 1)
        at, ins = rows[0]
        raw = image.text_bytes[at:at + ins.size]
        pair = self.mutate_pair(image, final, at, raw[:3] + struct.pack("<i", 8))
        bind_scalar_calls_artifact(*pair, "entry", 2)
        self.validate(core, *pair, "refute-result-abi", expected="refuted")

    def test_callee_word_byte_order_is_semantically_refuted(self):
        for kind in ("load", "store"):
            core, image, final = self.artifact("wrong-order-" + kind, document(kind, "be"))
            rows = [(at, ins) for at, ins in self.function_instructions(image, "__hia_native_fn_1")
                    if ins.op == "bswap"]
            self.assertEqual(len(rows), 1)
            at, ins = rows[0]
            pair = self.mutate_pair(image, final, at, b"\x90" * ins.size)
            proof = self.validate(core, *pair, "refute-byte-order-" + kind, expected="refuted")
            self.assertEqual(proof["obligations"][-1]["name"], "core_to_final_image_return_abort_and_caller_bytes")

    def test_nested_complete_bounds_are_required_before_any_store(self):
        core, image, final = self.artifact("bounds", document("store", "le", depth=4))
        rows = [(at, ins) for at, ins in self.function_instructions(image, "__hia_native_fn_3")
                if ins.op == "imm" and ins.args == (11, 8)]
        self.assertEqual(len(rows), 1)
        at, ins = rows[0]
        raw = image.text_bytes[at:at + ins.size]
        pair = self.mutate_pair(image, final, at, raw[:-8] + (1).to_bytes(8, "little"))
        proof = self.validate(core, *pair, "refute-short-bound", expected="refuted")
        self.assertEqual(proof["obligations"][-1]["name"], "machine_memory_access_bounds")

    def test_prior_store_survives_later_callee_abort_and_failed_store_is_atomic(self):
        doc = document("store", "be", depth=2)
        entry = doc["functions"][0]
        for p in (entry["params"], entry["blocks"][0]["params"]):
            p.append({"name": "later_offset", "type": "usize"})
        entry["blocks"][0]["ops"] = [
            i("buffer.store.u64.le", ["buffer", "offset", "value"]),
            i("call", ["buffer", "later_offset", "value"], [("answer", "u32")], function="helper1")]
        core, image, final = self.artifact("first-store-later-abort", doc)
        proof = self.validate(core, image.object_bytes, final, "proof-first-store-later-abort")
        self.assertTrue(proof["claims"]["preceding_caller_bytes_preserved_on_callee_abort"])
        rows = self.function_instructions(image, "__hia_native_fn_1")
        guard = next((at, ins) for at, ins in rows if ins.op == "imm" and ins.args == (11, 8))
        at, ins = guard
        raw = image.text_bytes[at:at + ins.size]
        # A stricter callee bound returns/aborts differently while all actual
        # executed accesses remain within the one range.
        pair = self.mutate_pair(image, final, at, raw[:-8] + (9).to_bytes(8, "little"))
        report = self.validate(core, *pair, "refute-late-abort-bytes", expected="refuted")
        self.assertEqual(report["obligations"][-1]["name"], "core_to_final_image_return_abort_and_caller_bytes")

    def test_readonly_callee_cannot_write_even_when_every_hash_is_recomputed(self):
        core, image, final = self.artifact("read-only", document("load", "le"))
        rows = [(at, ins) for at, ins in self.function_instructions(image, "__hia_native_fn_1")
                if ins.op == "load" and ins.args == (0, 0, 0)]
        self.assertEqual(len(rows), 1)
        at, ins = rows[0]
        raw = image.text_bytes[at:at + ins.size]
        self.assertEqual(raw[:2], b"\x48\x8b")
        pair = self.mutate_pair(image, final, at, b"\x48\x89" + raw[2:])
        proof = self.validate(core, *pair, "refute-readonly-write", expected="refuted")
        self.assertEqual(proof["obligations"][-1]["name"], "machine_memory_access_bounds")

    def test_joint_machine_recursion_and_unbound_final_mutations_are_rejected(self):
        core, image, final = self.artifact("recursion", repeated_document())
        obj = _ELF(image.object_bytes, 1)
        symbols, rel = obj.symbols(".symtab"), obj.section(".rela.text")
        root = next(n for n, r in enumerate(symbols) if r["name"] == "__hia_native_fn_0")
        helper = next(n for n, r in enumerate(symbols) if r["name"] == "__hia_native_fn_1")
        changed_obj, changed_final = bytearray(image.object_bytes), bytearray(final)
        target_text = _ELF(final, 3).section(".text")
        for at in range(0, rel["size"], 24):
            offset, info, _ = struct.unpack_from("<QQq", rel["data"], at)
            if info >> 32 == helper:
                struct.pack_into("<Q", changed_obj, rel["offset"] + at + 8, root << 32 | 4)
                struct.pack_into("<i", changed_final, target_text["offset"] + offset,
                                 symbols[root]["value"] - offset - 4)
                break
        # A second unchanged big call preserves the complete ELF inventory.
        # The actual relocated machine call now recurses into the active entry.
        bind_scalar_calls_artifact(bytes(changed_obj), bytes(changed_final), "entry", 3)
        with self.assertRaisesRegex(SafeCoreMachineRejected, "recursive machine call"):
            validate_safe_core_artifact(core, bytes(changed_obj), bytes(changed_final),
                profile_version=3, artifact_layout=WORD64_CALL_LAYOUT,
                foreign_buffer_exports=(("entry", 32),), timeout_ms=15000)
        at = next(at for at, ins in self.function_instructions(image, "__hia_native_fn_1") if ins.op == "bswap")
        unbound = bytearray(final)
        text = _ELF(final, 3).section(".text")
        unbound[text["offset"] + at] = 0x90
        with self.assertRaises(SafeCoreELFRejected):
            validate_safe_core_artifact(core, image.object_bytes, bytes(unbound),
                profile_version=3, artifact_layout=WORD64_CALL_LAYOUT, foreign_buffer_exports=(("entry", 32),))

    def test_exact_entry_manifest_is_required_by_public_checker(self):
        doc = document()
        doc["functions"].reverse()
        core, image, final = self.artifact("public", doc)
        inputs = self.root / "build-public"
        failed = check(inputs / "core.json", inputs / "candidate.o", inputs / "candidate.so",
                       self.root / "public-no-entry", profile_version=3,
                       artifact_layout=WORD64_CALL_LAYOUT, foreign_extent=32)
        self.assertFalse(failed["ok"])
        passed = check(inputs / "core.json", inputs / "candidate.o", inputs / "candidate.so",
                       self.root / "public-entry", profile_version=3,
                       artifact_layout=WORD64_CALL_LAYOUT, foreign_extent=32, entry_symbol="entry")
        self.assertTrue(passed["ok"], passed)
        self.assertEqual(passed["validation"]["subject"]["entry_symbol"], "entry")
        self.assertFalse(passed["compiler_invoked"])
        self.assertFalse(passed["native_execution_observed"])
        wrong = check(inputs / "core.json", inputs / "candidate.o", inputs / "candidate.so",
                      self.root / "public-wrong-entry", profile_version=3,
                      artifact_layout=WORD64_CALL_LAYOUT, foreign_extent=32, entry_symbol="missing")
        self.assertFalse(wrong["ok"])
        with patch("tools.check_hia_safe_core.check", return_value={
            "ok": True, "status": "input-routing-only", "inputs": {}, "elapsed_seconds": 0}) as routed:
            self.assertEqual(main(["--source", "s", "--object", "o", "--image", "i", "--output", str(self.root / "unused"),
                                   "--profile-version", "3", "--artifact-layout", WORD64_CALL_LAYOUT,
                                   "--foreign-extent", "32", "--entry-symbol", "entry"]), 0)
            self.assertEqual(routed.call_args.kwargs["entry_symbol"], "entry")


    def test_readonly_callee_identical_writeback_is_not_a_read_permission(self):
        doc = document("load", "le")
        entry = doc["functions"][0]
        entry["params"][0]["type"] = "mutbuf"
        entry["blocks"][0]["params"][0]["type"] = "mutbuf"
        original = native._Function.operation
        def extra_write(emitter, ins):
            original(emitter, ins)
            if emitter.fn["name"] == "helper1" and ins["op"] == "buffer.load.u64.le":
                emitter.load(ins["args"][0], "rdi")
                emitter.load(ins["args"][1], "rcx")
                emitter.c.add("rdi", "rcx")
                emitter.load(ins["out"][0]["name"], "rax")
                emitter.c.store("rdi", 0, "rax")
        with patch.object(native._Function, "operation", extra_write):
            core, image, final = self.artifact("readonly-writeback", doc)
        bind_scalar_calls_artifact(image.object_bytes, final, "entry", 2)
        report = self.validate(core, image.object_bytes, final, "refute-readonly-writeback", expected="refuted")
        self.assertEqual(report["obligations"][-1]["name"], "machine_memory_access_bounds")

    def test_unused_callee_loan_must_still_receive_the_original_pointer(self):
        doc = document("load", "le")
        entry, helper = doc["functions"]
        entry["blocks"][0]["ops"].insert(0,
            i("buffer.load.u64.le", ["buffer", "offset"], [("before_call", "u64")]))
        helper["blocks"][0]["ops"] = [c("answer", "u32", 0)]
        helper["effects"] = []
        original = native._Function.operation
        def wrong_loan(emitter, ins):
            if emitter.fn["name"] == "entry" and ins["op"] == "call":
                original_load = emitter.load
                def load(name, reg="rax", word=0):
                    if name == "buffer" and word == 0:
                        emitter.c.mov_imm(reg, 0)
                    else:
                        original_load(name, reg, word)
                with patch.object(emitter, "load", load):
                    original(emitter, ins)
            else:
                original(emitter, ins)
        with patch.object(native._Function, "operation", wrong_loan):
            core, image, final = self.artifact("unused-wrong-loan", doc)
        bind_scalar_calls_artifact(image.object_bytes, final, "entry", 2)
        report = self.validate(core, image.object_bytes, final, "refute-unused-wrong-loan", expected="refuted")
        self.assertEqual(report["obligations"][-1]["name"], "sysv_stack_alignment_and_preservation")

    def test_callee_cannot_write_even_identical_caller_argument_bytes(self):
        original = native._Function.operation
        def input_writeback(emitter, ins):
            original(emitter, ins)
            if emitter.fn["name"] == "helper1" and ins["op"] == "buffer.load.u64.le":
                emitter.c.load("rax", "rdi", 0)
                emitter.c.store("rdi", 0, "rax")
        with patch.object(native._Function, "operation", input_writeback):
            core, image, final = self.artifact("caller-input-writeback", document("load", "le"))
        bind_scalar_calls_artifact(image.object_bytes, final, "entry", 2)
        report = self.validate(core, image.object_bytes, final, "refute-caller-input-writeback", expected="refuted")
        self.assertEqual(report["obligations"][-1]["name"], "machine_memory_access_bounds")

    def test_callee_saved_registers_must_hold_before_the_parent_repairs_them(self):
        original = native._Function.operation
        def hidden_clobber(emitter, ins):
            parent = emitter.fn["name"] == "entry" and ins["op"] == "call"
            if parent:
                emitter.c.push("rbx")
                emitter.c.push("rbx")
            original(emitter, ins)
            if parent:
                emitter.c.pop("rbx")
                emitter.c.pop("rbx")
            elif emitter.fn["name"] == "helper1" and ins["op"] == "buffer.load.u64.le":
                emitter.c.mov_imm("rbx", 17)
        with patch.object(native._Function, "operation", hidden_clobber):
            core, image, final = self.artifact("callee-hidden-clobber", document("load", "le"))
        bind_scalar_calls_artifact(image.object_bytes, final, "entry", 2)
        report = self.validate(core, image.object_bytes, final, "refute-callee-hidden-clobber", expected="refuted")
        self.assertEqual(report["obligations"][-1]["name"], "sysv_stack_alignment_and_preservation")

    def test_actual_callee_loan_position_and_length_word_are_checked(self):
        doc = document("load", "le")
        helper = doc["functions"][1]
        helper["params"] = helper["params"][1:] + helper["params"][:1]
        helper["blocks"][0]["params"] = helper["blocks"][0]["params"][1:] + helper["blocks"][0]["params"][:1]
        args = doc["functions"][0]["blocks"][0]["ops"][0]["args"]
        args[:] = args[1:] + args[:1]
        core, image, final = self.artifact("loan-last", doc)
        proof = self.validate(core, image.object_bytes, final, "proof-loan-last")
        contracts = proof["image_binding"]["word64_call_contracts"]
        callee = next(row for row in contracts if row["source_function"] == "helper1")
        self.assertEqual((callee["loan_word"], callee["loan_type"]), (2, "readbuf"))
        original = native._Function.operation
        def wrong_length(emitter, ins):
            if emitter.fn["name"] == "entry" and ins["op"] == "call":
                original_load = emitter.load
                def load(name, reg="rax", word=0):
                    if name == "buffer" and word == 1:
                        emitter.c.mov_imm(reg, 0)
                    else:
                        original_load(name, reg, word)
                with patch.object(emitter, "load", load):
                    original(emitter, ins)
            else:
                original(emitter, ins)
        with patch.object(native._Function, "operation", wrong_length):
            core, image, final = self.artifact("loan-last-wrong-length", doc)
        bind_scalar_calls_artifact(image.object_bytes, final, "entry", 2)
        report = self.validate(core, image.object_bytes, final, "refute-loan-last-wrong-length", expected="refuted")
        self.assertEqual(report["obligations"][-1]["name"], "sysv_stack_alignment_and_preservation")


if __name__ == "__main__":
    unittest.main()
