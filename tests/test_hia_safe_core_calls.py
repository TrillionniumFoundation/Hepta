"""Real supplied-byte call proofs, refusal controls and live Linux mappings.

The fixture uses the direct reference emitter and executes the retained HIA
shared linker in its Core VM. They are untrusted producers to this checker.
This is not a same-package native-MCP qualification or a producer benchmark.
"""
from __future__ import annotations

from copy import deepcopy
import ctypes
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_program import verify_program
from hepta.hia_program_native import emit_program_machine
from hepta.hia_safe_core import validate_safe_core_artifact, SafeCoreRejected
from hepta.hia_safe_core_calls import validate_call_artifact, CallProofRejected
from hepta.hia_safe_core_calls_elf import bind_call_artifact, CallELF, CallELFRejected
from hepta.hia_safe_core_calls_loaded import validate_loaded_call_artifact
from hepta.hia_safe_core_x64 import _reference_decode


ROOT = Path(__file__).resolve().parents[1]
OBSERVATIONS = []
QUERY_SERIAL = 0


def retained_queries(label):
    """Keep exact SMT inputs when the qualification owner supplies a directory."""
    global QUERY_SERIAL
    directory = os.environ.get("HEPTA_CALL_PROOF_QUERIES")
    if directory is None:
        return None
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=True)
    result = root / (str(QUERY_SERIAL).zfill(3) + "-" + label)
    QUERY_SERIAL += 1
    return result


def call_program(*, typ="u8", repeated=False, compensated=False, nested=False):
    params = [{"name": "x", "type": typ}]
    def op(name, args, out, **attrs):
        return {"op": name, "args": args, "out": [{"name": out, "type": typ}], "attrs": attrs}
    def fn(name, ops, result):
        return {"name": name, "params": deepcopy(params), "returns": [typ], "effects": [],
                "entry": "entry", "blocks": [{"id": "entry", "params": deepcopy(params),
                                             "ops": ops, "term": {"op": "ret", "values": [result]}}]}
    caller = [op("call", ["x"], "first", function="calculate")]
    result = "first"
    if repeated:
        caller.append(op("call", ["first"], "answer", function="calculate"))
        result = "answer"
    if compensated:
        caller += [op("const", [], "one", value=1), op("int.sub.wrap", [result, "one"], "compensated")]
        result = "compensated"
    if nested:
        caller.append(op("call", [result], "answer", function="double"))
        result = "answer"
    callee = [op("const", [], "increment", value=8 if compensated else 7),
              op("int.add.wrap", ["x", "increment"], "answer")]
    functions = [fn("transform", caller, result), fn("calculate", callee, "answer")]
    if nested:
        # Also calls calculate; the same real callee has two distinct callers.
        functions.append(fn("double", [op("call", ["x"], "first", function="calculate"),
                                        op("int.add.wrap", ["first", "first"], "answer")], "answer"))
    return {"schema": "hepta.hia.program.v7", "module": "call_proof_fixture",
            "functions": functions, "exports": ["transform"]}


_LINKER = None


def link_actual_HIA_vm(raw):
    global _LINKER
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    if _LINKER is None:
        _LINKER = assemble_program((ROOT / "examples/hia_bootstrap/elf_shared_linker.hepta").read_bytes())
    machine = _Machine(_LINKER, 10000000, 32 << 20, None, 256)
    owners = [_Owner(-1, bytearray(raw)), _Owner(-2, bytearray(128 << 10)),
              _Owner(-3, bytearray(1 << 20))]
    function = next(fn for fn in _LINKER.as_dict()["functions"] if fn["name"] == "f0")
    status = machine.invoke(function, [_View(owners[0], False), _View(owners[1], True), _View(owners[2], True)])[0]
    if not 0 < status < len(owners[1].data):
        raise ValueError("actual retained HIA linker refused: " + str(status))
    return bytes(owners[1].data[:status])


def build(document):
    checked = verify_program(document)
    image = emit_program_machine(checked)
    return image.object_bytes, link_actual_HIA_vm(image.object_bytes)


def patch_text(obj, final, at, before, after):
    """Alter actual machine bytes consistently; the checker must analyze them."""
    if len(before) != len(after):
        raise ValueError("mutation must retain function and file extents")
    object_text, final_text = CallELF(obj, 1).section(".text"), CallELF(final, 3).section(".text")
    assert object_text["data"][at:at + len(before)] == before
    assert final_text["data"][at:at + len(before)] == before
    left, right = bytearray(obj), bytearray(final)
    left[object_text["offset"] + at:object_text["offset"] + at + len(before)] = after
    right[final_text["offset"] + at:final_text["offset"] + at + len(before)] = after
    return bytes(left), bytes(right)


def save(name, report):
    OBSERVATIONS.append({"case": name, "report": report})
    path = os.environ.get("HEPTA_CALL_PROOF_OBSERVATIONS")
    if path:
        target = Path(path)
        target.write_text(json.dumps({"schema": "hepta.hia.call-proof-test-observations.v1",
            "producer": "DIRECT_REFERENCE_EMITTER_AND_ACTUAL_HIA_LINKER_VM",
            "installed_native_MCP_qualified": False, "observations": OBSERVATIONS},
            sort_keys=True, indent=2) + "\n")


class PureCallProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = call_program()
        cls.object, cls.image = build(cls.program)
        cls.binding = bind_call_artifact(cls.object, cls.image, ("transform", "calculate"), "transform")
        cls.code = _reference_decode(cls.binding["text"])

    def prove(self, program=None, obj=None, final=None, **options):
        if "query_directory" not in options:
            options["query_directory"] = retained_queries(self._testMethodName)
        return validate_call_artifact(self.program if program is None else program,
            self.object if obj is None else obj, self.image if final is None else final,
            export="transform", **options)

    def inside(self, symbol):
        span = self.binding["functions"][symbol]
        return {pc: row for pc, row in self.code.items()
                if span["value"] <= pc < span["value"] + span["size"]}

    def test_every_actual_callee_and_public_wrapper_gets_all_original_obligations(self):
        with tempfile.TemporaryDirectory() as directory:
            queries = retained_queries("all-original-obligations") or Path(directory) / "queries"
            report = self.prove(query_directory=queries)
            self.assertTrue(report["ok"] and report["complete"])
            self.assertEqual(report["status"], "smt_validated")
            self.assertEqual({row["symbol"] for row in report["functions"]},
                             {"__hia_native_fn_0", "__hia_native_fn_1", "transform"})
            self.assertEqual(len(report["obligations"]), 15)
            self.assertTrue(all(row["expected"] == row["result"] for row in report["obligations"]))
            for row in report["obligations"]:
                raw = (queries / row["query_file"]).read_bytes()
                self.assertEqual(sha256(raw).hexdigest(), row["query_sha256"])
            self.assertFalse(report["producer_reemission_used"])
            self.assertFalse(report["producer_summary_consumed"])
            self.assertFalse(report["finite_input_enumeration_used"])
            self.assertFalse(report["claims"]["execution_authority_granted"])
            self.assertFalse(report["claims"]["installed_native_service_qualified"])
            save("two_functions_and_public_wrapper", report)

    def test_repeated_and_nested_acyclic_calls_do_not_share_a_visited_bitmap(self):
        for options in ({"repeated": True}, {"nested": True}):
            program = call_program(**options)
            obj, final = build(program)
            result = self.prove(program, obj, final)
            self.assertTrue(result["ok"])
            self.assertGreater(max(row["machine_calls"] for row in result["functions"]), 1)
            self.assertEqual(len(result["functions"]), len(program["functions"]) + 1)
            save("nested" if options.get("nested") else "repeated", result)

    def test_unsigned_widths_are_proved_for_all_typed_words(self):
        for typ in ("u16", "u32", "u64"):
            program = call_program(typ=typ)
            obj, final = build(program)
            report = self.prove(program, obj, final)
            self.assertTrue(report["ok"])
            self.assertEqual(len(report["obligations"]), 15)
            save(typ + "_all_input", report)

    def test_callee_branch_and_abort_paths_are_proved_for_every_input(self):
        program = call_program()
        for function in program["functions"]:
            function["effects"] = ["trap"]
        callee = program["functions"][1]
        callee["blocks"] = [
            {"id": "entry", "params": [{"name": "x", "type": "u8"}], "ops": [
                {"op": "const", "args": [], "out": [{"name": "limit", "type": "u8"}], "attrs": {"value": 128}},
                {"op": "compare.lt", "args": ["x", "limit"], "out": [{"name": "safe", "type": "bool"}], "attrs": {}}
            ], "term": {"op": "branch", "cond": "safe",
                        "then": {"target": "return_value", "args": ["x"]},
                        "else": {"target": "fail", "args": []}}},
            {"id": "return_value", "params": [{"name": "input", "type": "u8"}], "ops": [
                {"op": "const", "args": [], "out": [{"name": "seven", "type": "u8"}], "attrs": {"value": 7}},
                {"op": "int.add.wrap", "args": ["input", "seven"], "out": [{"name": "result", "type": "u8"}], "attrs": {}}
            ], "term": {"op": "ret", "values": ["result"]}},
            {"id": "fail", "params": [], "ops": [], "term": {"op": "trap", "code": "user"}},
        ]
        obj, final = build(program)
        report = self.prove(program, obj, final)
        self.assertTrue(report["ok"])
        self.assertEqual(len(report["obligations"]), 15)
        self.assertTrue(all(row["machine_paths"] >= 2 for row in report["functions"]))
        save("callee_conditional_return_and_abort_all_input", report)
        binding = bind_call_artifact(obj, final, ("transform", "calculate"), "transform")
        span = binding["functions"]["__hia_native_fn_1"]
        pc = next(pc for pc, row in _reference_decode(binding["text"]).items()
                  if span["value"] <= pc < span["value"] + span["size"]
                  and row.op == "imm" and row.args == (0, 128))
        changed = patch_text(obj, final, pc + 2, (128).to_bytes(8, "little"), (129).to_bytes(8, "little"))
        with self.assertRaises(CallProofRejected) as caught:
            self.prove(program, changed[0], changed[1])
        self.assertEqual(caught.exception.counterexample["obligation"], "core_to_final_image_return_abort_and_caller_bytes")
        save("callee_wrong_abort_boundary_refuted_without_execution", caught.exception.validation)

    def test_call_input_vector_cannot_alias_an_active_return_address(self):
        program = call_program(typ="u64")
        # The callee ignores its input, so root result equality alone would
        # conceal reading a return-address slot as an ordinary ABI vector.
        program["functions"][1]["blocks"][0]["ops"] = [
            {"op": "const", "args": [], "out": [{"name": "answer", "type": "u64"}], "attrs": {"value": 7}}]
        obj, final = build(program)
        binding = bind_call_artifact(obj, final, ("transform", "calculate"), "transform")
        span = binding["functions"]["__hia_native_fn_0"]
        pc, row = next((pc, row) for pc, row in _reference_decode(binding["text"]).items()
                       if span["value"] <= pc < span["value"] + span["size"]
                       and row.op == "lea" and row.args[:2] == (7, 5))
        at = pc + row.size - 4
        changed = patch_text(obj, final, at, binding["text"][at:at + 4], struct.pack("<i", 8))
        with self.assertRaisesRegex(CallProofRejected, "active return-address slot"):
            self.prove(program, changed[0], changed[1])
        save("callee_input_return_slot_alias_refused", {"actual_bytes_mutated": True,
             "mutated_native_code_executed": False, "source_result_ignores_input": True})

    def test_semantic_checker_does_not_call_producer_encoder_or_linker(self):
        message = AssertionError("producer must not participate in independent proof")
        with patch("hepta.hia_program_native.emit_program_machine", side_effect=message), \
             patch("hepta.hia_program_native.compile_program_machine", side_effect=message), \
             patch("hepta.hia_machine_elf.write_elf_object", side_effect=message):
            self.assertTrue(self.prove()["ok"])

    def test_wrong_callee_return_is_refuted_even_with_consistent_object_and_final_bytes(self):
        pc, _ = next((pc, row) for pc, row in self.inside("__hia_native_fn_1").items()
                     if row.op == "imm" and row.args == (0, 7))
        before = self.binding["text"][pc + 2:pc + 10]
        changed = patch_text(self.object, self.image, pc + 2, before, (8).to_bytes(8, "little"))
        with self.assertRaises(CallProofRejected) as caught:
            self.prove(obj=changed[0], final=changed[1])
        self.assertEqual(caught.exception.validation["status"], "refuted")
        self.assertEqual(caught.exception.counterexample["symbol"], "__hia_native_fn_1")
        self.assertEqual(caught.exception.counterexample["obligation"], "core_to_final_image_return_abort_and_caller_bytes")
        save("wrong_return_refuted_without_execution", caught.exception.validation)

    def test_compensating_caller_cannot_hide_an_incorrect_private_function(self):
        alternate = call_program(compensated=True)
        obj, final = build(alternate)
        # The public arithmetic is still (x+8)-1 == x+7. Every callee must
        # nevertheless satisfy ITS original Core semantics, not just the root.
        with self.assertRaises(CallProofRejected) as caught:
            self.prove(obj=obj, final=final)
        self.assertEqual(caught.exception.counterexample["symbol"], "__hia_native_fn_1")
        save("compensated_public_result_still_refuses_wrong_private_function", caught.exception.validation)

    def test_wrong_call_target_is_refused_after_complete_relocation_binding(self):
        obj = CallELF(self.object, 1)
        symbols, rel = obj.symbols(".symtab"), obj.section(".rela.text")
        replacement = next(i for i, row in enumerate(symbols) if row["name"] == "__hia_native_fn_0")
        record = next(row for row in self.binding["binding"]["relocations"] if row["symbol"] == "__hia_native_fn_1")
        at = next(at for at in range(0, rel["size"], 24)
                  if struct.unpack_from("<Q", rel["data"], at)[0] == record["offset"])
        bad_object, bad_image = bytearray(self.object), bytearray(self.image)
        struct.pack_into("<Q", bad_object, rel["offset"] + at + 8, (replacement << 32) | 4)
        target = self.binding["functions"]["__hia_native_fn_0"]["value"]
        struct.pack_into("<i", bad_image, self.binding["binding"]["linked_text_file_offset"] + record["offset"],
                         target - record["offset"] - 4)
        # Text/relocation binding itself is exact; independent call authority
        # must still refuse the redirected recursive/wrong function.
        bind_call_artifact(bytes(bad_object), bytes(bad_image), ("transform", "calculate"), "transform")
        with self.assertRaisesRegex(CallProofRejected, "call targets"):
            self.prove(obj=bytes(bad_object), final=bytes(bad_image))

    def test_return_address_write_and_callee_saved_clobber_are_refused(self):
        private = self.inside("__hia_native_fn_1")
        pc, row = next((pc, row) for pc, row in private.items() if row.op == "store" and row.args == (5, -8, 6))
        at = pc + row.size - 4
        changed = patch_text(self.object, self.image, at, self.binding["text"][at:at + 4], struct.pack("<i", 8))
        with self.assertRaises(CallProofRejected) as memory:
            self.prove(obj=changed[0], final=changed[1])
        self.assertEqual(memory.exception.counterexample["obligation"], "machine_memory_access_bounds")
        pc, _ = next((pc, row) for pc, row in private.items() if row.op == "imm" and row.args == (0, 7))
        changed = patch_text(self.object, self.image, pc + 1, b"\xb8", b"\xbb")
        with self.assertRaises(CallProofRejected) as saved:
            self.prove(obj=changed[0], final=changed[1])
        self.assertEqual(saved.exception.counterexample["obligation"], "sysv_stack_alignment_and_preservation")
        save("return_address_write_refused", memory.exception.validation)
        save("callee_saved_register_clobber_refused", saved.exception.validation)

    def test_actual_call_stack_alignment_is_proved(self):
        pc, row = next((pc, row) for pc, row in self.inside("__hia_native_fn_0").items()
                       if row.op == "immediate_alu" and row.args[:2] == ("sub", 4))
        extent = 4 if self.binding["text"][pc + 1] == 0x81 else 1
        at = pc + row.size - extent
        before = self.binding["text"][at:at + extent]
        after = (row.args[2] + 8).to_bytes(extent, "little", signed=True)
        changed = patch_text(self.object, self.image, at, before, after)
        with self.assertRaises(CallProofRejected) as caught:
            self.prove(obj=changed[0], final=changed[1])
        self.assertEqual(caught.exception.counterexample["obligation"], "sysv_stack_alignment_and_preservation")
        save("misaligned_actual_call_stack_refuted", caught.exception.validation)

    def test_recursive_core_and_machine_cycles_remain_outside_the_profile(self):
        recursive = deepcopy(self.program)
        recursive["functions"][1]["blocks"][0]["ops"] = [{
            "op": "call", "args": ["x"], "out": [{"name": "answer", "type": "u8"}],
            "attrs": {"function": "calculate"}}]
        with self.assertRaises(ValueError):
            self.prove(program=recursive)
        pc, row = next((pc, row) for pc, row in self.inside("__hia_native_fn_1").items() if row.op == "jmp")
        at = pc + 1
        changed = patch_text(self.object, self.image, at, self.binding["text"][at:at + 4], struct.pack("<i", -5))
        with self.assertRaisesRegex(CallProofRejected, "cycle"):
            self.prove(obj=changed[0], final=changed[1])

    def test_loader_hook_wrong_extent_and_writable_text_remain_refusals(self):
        final = CallELF(self.image, 3)
        header = struct.unpack_from("<Q", self.image, 40)[0]
        for at, raw in (
            (120 + 4, struct.pack("<I", 7)),
            (header + final.section(".text")["index"] * 64 + 32, struct.pack("<Q", len(self.binding["text"]) + 1)),
            (final.section(".dynamic")["offset"] + 6 * 16, struct.pack("<Q", 25)),
        ):
            damaged = bytearray(self.image)
            damaged[at:at + len(raw)] = raw
            with self.subTest(at=at), self.assertRaises(ValueError):
                self.prove(final=bytes(damaged))

    def test_old_single_function_profile_is_not_widened(self):
        with self.assertRaisesRegex(SafeCoreRejected, "exactly one"):
            validate_safe_core_artifact(self.program, self.object, self.image)

    def test_actual_sealed_callees_and_full_PT_LOAD_match_before_and_after_ABI(self):
        # Establish proof before loading. All negative machine fixtures above
        # are only analyzed and never made executable.
        self.assertTrue(self.prove()["ok"])
        descriptor = os.memfd_create("hia-pure-call-proof", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
        try:
            os.write(descriptor, self.image)
            fcntl.fcntl(descriptor, getattr(fcntl, "F_ADD_SEALS", 1033), 15)
            library = ctypes.CDLL("/proc/self/fd/" + str(descriptor), mode=os.RTLD_LOCAL | os.RTLD_NOW)
            entry = library.transform
            entry.argtypes = [ctypes.c_uint8]
            entry.restype = ctypes.c_uint8
            before = validate_loaded_call_artifact(self.program, self.object, self.image, descriptor, entry, export="transform",
                query_directory=retained_queries("actual-loaded-proof"))
            self.assertTrue(before["validation"]["claims"]["loaded_bytes_observed"])
            self.assertEqual(len(before["loaded_binding"]["functions"]), 3)
            self.assertFalse(before["native_function_invoked"])
            self.assertEqual([int(entry(x)) for x in range(256)], [(x + 7) & 255 for x in range(256)])
            after = validate_loaded_call_artifact(self.program, self.object, self.image, descriptor, entry, export="transform",
                    query_directory=retained_queries("actual-loaded-proof"))
            self.assertEqual(before["loaded_binding"]["functions"], after["loaded_binding"]["functions"])
            save("actual_Linux_sealed_callees_and_256_ABI", {
                "before": before, "after": after, "actual_ABI_executions": 256,
                "finite_execution_is_not_the_semantic_proof": True})
            # A private mapping change leaves the sealed file intact. Do not
            # invoke the altered code. A fresh proof of FILE bytes is still
            # insufficient unless the actual callee memory is observed.
            callee = next(row for row in after["loaded_binding"]["functions"] if row["symbol"] == "__hia_native_fn_1")
            pc, _ = next((pc, row) for pc, row in self.inside("__hia_native_fn_1").items()
                         if row.op == "imm" and row.args == (0, 7))
            address = after["loaded_binding"]["load_bias"] + self.binding["text_vaddr"] + pc + 2
            page = address & -os.sysconf("SC_PAGESIZE")
            libc = ctypes.CDLL("libc.so.6")
            libc.mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
            libc.mprotect.restype = ctypes.c_int
            self.assertEqual(libc.mprotect(page, os.sysconf("SC_PAGESIZE"), 3), 0)
            try:
                ctypes.memmove(address, b"\x08", 1)
            finally:
                self.assertEqual(libc.mprotect(page, os.sysconf("SC_PAGESIZE"), 5), 0)
            try:
                with self.assertRaisesRegex(CallProofRejected, "actual executable bytes differ"):
                    validate_loaded_call_artifact(self.program, self.object, self.image, descriptor, entry, export="transform",
                    query_directory=retained_queries("actual-loaded-proof"))
            finally:
                self.assertEqual(libc.mprotect(page, os.sysconf("SC_PAGESIZE"), 3), 0)
                ctypes.memmove(address, b"\x07", 1)
                self.assertEqual(libc.mprotect(page, os.sysconf("SC_PAGESIZE"), 5), 0)
            save("sealed_file_unchanged_private_callee_mutation_refused", {
                "sealed_image_sha256": sha256(os.pread(descriptor, len(self.image), 0)).hexdigest(),
                "mutated_native_code_executed": False, "actual_callee_mutation_refused": True})
        finally:
            os.close(descriptor)


if __name__ == "__main__":
    unittest.main()
