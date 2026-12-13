"""Native call/frame/Core/CNF proofs with hosted semantic entries disabled.

Fixture construction stays explicit: reference emitter plus the actual retained
HIA linker in its VM. After construction, a profile guard makes entry into the
replaced hosted machine/Core interpreter a hard failure. Run this suite with
system Python -I -S and the four source-bound native manifests; no skips.
"""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
import ctypes
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys
import unittest

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_cnf_native import selected_cnf
from hepta.hia_safe_core_call_binder_native import selected_call_binder
from hepta.hia_safe_core_calls import _profile, CallProofRejected
from hepta.hia_safe_core_calls_elf import CallELF, bind_call_artifact
from hepta.hia_safe_core_call_projector_native import (
    SOURCE, selected_call_projector, machine_call_frame, FUNCTION_ROW,
)
from hepta.hia_safe_core_calls_native import validate_native_call_artifact
from hepta.hia_safe_core_calls_loaded import validate_loaded_call_artifact
from hepta.hia_safe_core_x64 import _reference_decode
from hepta.hia_safe_core_x64_decode_native import selected_safe_core_x64_decode, OPERATION_IDS
from tests.test_hia_safe_core_calls import call_program, build, patch_text
from tools.generate_hia_safe_core_call_projector import document


ROOT = Path(__file__).resolve().parents[1]
RESULTS = []
SERIAL = 0


@contextmanager
def disabled_hosted_semantics():
    previous = sys.getprofile()
    trips, native_entries = [], [0]
    def guard(frame, event, argument):
        if event != "call":
            return
        module, name = frame.f_globals.get("__name__", ""), frame.f_code.co_qualname
        forbidden = (
            module.startswith("z3")
            or module == "hepta.hia_safe_core_calls_elf"
            or module == "hepta.hia_safe_core_x64"
                and name in ("_reference_decode", "Executor.run", "Executor._instruction_step")
            or module == "hepta.hia_safe_core_calls"
                and name in ("CallTheory.evaluate", "CallExecutor.run", "CallExecutor._instruction_step")
            or module == "hepta.hia_program_runtime"
                and name in ("execute_program", "_Machine.invoke")
        )
        if forbidden:
            trips.append(module + "." + name)
            raise AssertionError("replaced hosted semantic implementation is disabled: " + trips[-1])
        if module == "hepta.hia_json_preflight_native" and "_checked_default_entry" in name:
            native_entries[0] += 1
    sys.setprofile(guard)
    try:
        yield {"trips": trips, "native_adapter_entries": native_entries}
    finally:
        sys.setprofile(previous)


def output_path(label):
    global SERIAL
    directory = os.environ.get("HEPTA_NATIVE_CALL_TEST_OUTPUT")
    if not directory:
        raise RuntimeError("fresh HEPTA_NATIVE_CALL_TEST_OUTPUT is required; no silent evidence discard")
    root = Path(directory)
    root.mkdir(parents=True, exist_ok=True)
    result = root / (str(SERIAL).zfill(3) + "-" + label)
    SERIAL += 1
    return result


def save(label, report):
    RESULTS.append({"case": label, "report": report})
    directory = Path(os.environ["HEPTA_NATIVE_CALL_TEST_OUTPUT"])
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "observations.json").write_text(json.dumps({
        "schema": "hepta.hia.native-call-component-tests.v1",
        "producer": "DIRECT_REFERENCE_EMITTER_AND_ACTUAL_HIA_LINKER_VM",
        "installed_native_MCP_qualified": False, "observations": RESULTS,
    }, sort_keys=True, indent=2) + "\n")


def branch_program():
    program = call_program()
    for function in program["functions"]:
        function["effects"] = ["trap"]
    program["functions"][1]["blocks"] = [
        {"id": "entry", "params": [{"name": "x", "type": "u8"}], "ops": [
            {"op": "const", "args": [], "out": [{"name": "limit", "type": "u8"}], "attrs": {"value": 128}},
            {"op": "compare.lt", "args": ["x", "limit"], "out": [{"name": "safe", "type": "bool"}], "attrs": {}}
        ], "term": {"op": "branch", "cond": "safe", "then": {"target": "success", "args": ["x"]},
                    "else": {"target": "fail", "args": []}}},
        {"id": "success", "params": [{"name": "input", "type": "u8"}], "ops": [
            {"op": "const", "args": [], "out": [{"name": "seven", "type": "u8"}], "attrs": {"value": 7}},
            {"op": "int.add.wrap", "args": ["input", "seven"], "out": [{"name": "answer", "type": "u8"}], "attrs": {}}
        ], "term": {"op": "ret", "values": ["answer"]}},
        {"id": "fail", "params": [], "ops": [], "term": {"op": "trap", "code": "user"}},
    ]
    return program


class NativeCallProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.decoder, cls.projector, cls.cnf, cls.binder = (
            selected_safe_core_x64_decode(), selected_call_projector(), selected_cnf(), selected_call_binder())
        if any(value is None for value in (cls.decoder, cls.projector, cls.cnf, cls.binder)):
            raise RuntimeError("all four source-bound native components are mandatory; tests do not skip")
        cls.program = call_program()
        cls.obj, cls.final = build(cls.program)
        cls.binding = bind_call_artifact(cls.obj, cls.final, ("transform", "calculate"), "transform")
        # The old decoder only locates untrusted mutation fixtures here. It is
        # disabled during every proof; the native decoder reads the changed bytes.
        cls.instructions = _reference_decode(cls.binding["text"])

    def prove(self, program=None, obj=None, final=None, label=None):
        with disabled_hosted_semantics() as guard:
            try:
                report = validate_native_call_artifact(
                    self.program if program is None else program,
                    self.obj if obj is None else obj, self.final if final is None else final,
                    export="transform", decoder=self.decoder, projector=self.projector, cnf=self.cnf, binder=self.binder,
                    query_directory=output_path(label or self._testMethodName))
            except CallProofRejected as error:
                if error.validation is not None:
                    save((label or self._testMethodName) + "-refusal", {
                        "message": str(error), "validation": error.validation,
                        "counterexample": error.counterexample, "disabled_hosted_entries": guard["trips"]})
                raise
        self.assertEqual(guard["trips"], [])
        self.assertGreater(guard["native_adapter_entries"][0], 0)
        self.assertTrue(report["ok"] and report["complete"])
        self.assertFalse(report["hosted_solver_used"] or report["hosted_machine_executor_used"]
                         or report["hosted_ELF_parser_used"])
        self.assertFalse(report["finite_input_enumeration_used"])
        self.assertFalse(report["claims"]["installed_native_service_qualified"])
        self.assertTrue(all(row["expected"] == row["result"]
                            and row["native_cnf"]["method"] == "native_hia_core_circuit"
                            for row in report["obligations"]))
        save(label or self._testMethodName, {"validation": report,
             "disabled_hosted_entries": guard["trips"], "native_adapter_entries": guard["native_adapter_entries"][0],
             "z3_modules_loaded": [key for key in sys.modules if key == "z3" or key.startswith("z3.")]})
        return report

    def inside(self, symbol):
        span = self.binding["functions"][symbol]
        return {pc: row for pc, row in self.instructions.items()
                if span["value"] <= pc < span["value"] + span["size"]}

    def test_source_matches_the_reviewed_HIA_authoring(self):
        self.assertEqual(SOURCE.read_text(), render_assembly(document()))

    def test_every_function_and_wrapper_uses_original_five_native_obligations(self):
        result = self.prove()
        self.assertEqual(result["status"], "native_smt_validated")
        self.assertEqual(len(result["functions"]), 3)
        self.assertEqual(len(result["obligations"]), 15)
        self.assertFalse(any(key == "z3" or key.startswith("z3.") for key in sys.modules))

    def test_repeated_nested_and_unsigned_widths_use_native_proofs(self):
        for options, label in (({"repeated": True}, "repeated"), ({"nested": True}, "nested"),
                               ({"typ": "u16"}, "u16"), ({"typ": "u32"}, "u32"), ({"typ": "u64"}, "u64")):
            with self.subTest(case=label):
                program = call_program(**options)
                obj, final = build(program)
                report = self.prove(program, obj, final, label=label)
                self.assertEqual(len(report["obligations"]), 5 * (len(program["functions"]) + 1))

    def test_callee_branch_abort_and_wrong_abort_boundary(self):
        program = branch_program()
        obj, final = build(program)
        self.prove(program, obj, final, label="callee-return-and-abort")
        binding = bind_call_artifact(obj, final, ("transform", "calculate"), "transform")
        span = binding["functions"]["__hia_native_fn_1"]
        code = _reference_decode(binding["text"])
        pc = next(pc for pc, row in code.items() if span["value"] <= pc < span["value"] + span["size"]
                  and row.op == "imm" and row.args == (0, 128))
        changed = patch_text(obj, final, pc + 2, (128).to_bytes(8, "little"), (129).to_bytes(8, "little"))
        with self.assertRaises(CallProofRejected) as caught:
            self.prove(program, changed[0], changed[1], label="wrong-callee-abort-boundary")
        self.assertEqual(caught.exception.validation["status"], "refuted")
        self.assertEqual(caught.exception.counterexample["symbol"], "__hia_native_fn_1")

    def test_wrong_private_return_and_compensating_caller_are_native_SAT_refutations(self):
        pc = next(pc for pc, row in self.inside("__hia_native_fn_1").items()
                  if row.op == "imm" and row.args == (0, 7))
        changed = patch_text(self.obj, self.final, pc + 2, (7).to_bytes(8, "little"), (8).to_bytes(8, "little"))
        for label, pair in (("wrong-private-return", changed), ("compensating-caller", build(call_program(compensated=True)))):
            with self.subTest(case=label), self.assertRaises(CallProofRejected) as caught:
                self.prove(obj=pair[0], final=pair[1], label=label)
            self.assertEqual(caught.exception.validation["status"], "refuted")
            self.assertEqual(caught.exception.counterexample["symbol"], "__hia_native_fn_1")
            self.assertEqual(caught.exception.counterexample["obligation"], "core_to_final_image_return_abort_and_caller_bytes")

    def test_wrong_target_is_rejected_after_consistent_relocation_binding(self):
        obj = CallELF(self.obj, 1)
        symbols, section = obj.symbols(".symtab"), obj.section(".rela.text")
        target_index = next(index for index, row in enumerate(symbols) if row["name"] == "__hia_native_fn_0")
        record = next(row for row in self.binding["binding"]["relocations"] if row["symbol"] == "__hia_native_fn_1")
        at = next(at for at in range(0, section["size"], 24)
                  if struct.unpack_from("<Q", section["data"], at)[0] == record["offset"])
        left, right = bytearray(self.obj), bytearray(self.final)
        struct.pack_into("<Q", left, section["offset"] + at + 8, (target_index << 32) | 4)
        struct.pack_into("<i", right, self.binding["binding"]["linked_text_file_offset"] + record["offset"],
                         -record["offset"] - 4)
        bind_call_artifact(bytes(left), bytes(right), ("transform", "calculate"), "transform")
        with self.assertRaisesRegex(CallProofRejected, "native actual machine/frame projection refused"):
            self.prove(obj=bytes(left), final=bytes(right), label="wrong-native-call-target")

    def test_return_slot_saved_register_alignment_and_vector_authority_refuse(self):
        private = self.inside("__hia_native_fn_1")
        pc, row = next((pc, row) for pc, row in private.items() if row.op == "store" and row.args == (5, -8, 6))
        at = pc + row.size - 4
        cases = [("return-slot-write", patch_text(self.obj, self.final, at, struct.pack("<i", -8), struct.pack("<i", 8)))]
        pc = next(pc for pc, row in private.items() if row.op == "imm" and row.args == (0, 7))
        cases.append(("clobbered-RBX", patch_text(self.obj, self.final, pc + 1, b"\xb8", b"\xbb")))
        pc, row = next((pc, row) for pc, row in self.inside("__hia_native_fn_0").items()
                       if row.op == "immediate_alu" and row.args[:2] == ("sub", 4))
        extent = 4 if self.binding["text"][pc + 1] == 0x81 else 1
        at = pc + row.size - extent
        cases.append(("misaligned-call", patch_text(self.obj, self.final, at,
            self.binding["text"][at:at + extent], (row.args[2] + 8).to_bytes(extent, "little", signed=True))))
        for label, pair in cases:
            with self.subTest(case=label), self.assertRaisesRegex(CallProofRejected, "native actual machine/frame projection refused"):
                self.prove(obj=pair[0], final=pair[1], label=label)
        program = call_program(typ="u64")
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
        with self.assertRaisesRegex(CallProofRejected, "native actual machine/frame projection refused"):
            self.prove(program, changed[0], changed[1], label="return-slot-input-alias")

    def test_source_recursion_machine_cycle_and_malformed_native_frames_refuse(self):
        recursive = deepcopy(self.program)
        recursive["functions"][1]["blocks"][0]["ops"] = [{
            "op": "call", "args": ["x"], "out": [{"name": "answer", "type": "u8"}],
            "attrs": {"function": "calculate"}}]
        with self.assertRaises(ValueError):
            self.prove(program=recursive, label="source-recursion")
        pc, row = next((pc, row) for pc, row in self.inside("__hia_native_fn_1").items() if row.op == "jmp")
        changed = patch_text(self.obj, self.final, pc + 1, self.binding["text"][pc + 1:pc + 5], struct.pack("<i", -5))
        with self.assertRaisesRegex(CallProofRejected, "native actual machine/frame projection refused"):
            self.prove(obj=changed[0], final=changed[1], label="machine-cycle")
        _, functions, edges, _ = _profile(self.program, "transform")
        frame, count = machine_call_frame(self.decoder, self.binding, functions, edges, "transform")
        meta = 32 + count * 48
        for at, value in ((0, 0), (meta, 2), (meta + 16, 3), (meta + 24, 1),
                          (meta + 32 + 32, 7), (meta + 32 + 80 + 8, 0)):
            changed = bytearray(frame)
            struct.pack_into("<Q", changed, at, value)
            with self.subTest(offset=at), disabled_hosted_semantics():
                self.assertIsNone(self.projector.project(bytes(changed)))
        save("source-recursion-machine-cycle-and-frame-refusals", {"native_bad_frames": 6,
            "source_recursion_refused_by_hosted_Core_admission": True, "mutated_product_code_executed": False})

    def test_native_executed_operand_register_bounds_refuse(self):
        _, functions, edges, _ = _profile(self.program, "transform")
        with disabled_hosted_semantics():
            binding = self.binder.bind(self.obj, self.final, tuple(functions), "transform")
            frame, count = machine_call_frame(self.decoder, binding, functions, edges, "transform")
        rows = [struct.unpack_from("<6Q", frame, 32 + index * 48) for index in range(count)]
        mutations = [("imm-destination", "imm", 3, 16),
                     ("store-base", "store", 3, 16), ("store-value", "store", 5, 16),
                     ("load-destination", "load", 3, 16), ("load-base", "load", 4, 16),
                     ("lea-base", "lea", 4, 16), ("mov-source", "mov", 4, 16),
                     ("immediate-alu-destination", "immediate_alu", 4, 16),
                     ("push-register", "push", 3, 16),
                     ("unknown-instruction", "imm", 1, 65535)]
        for label, operation, field, value in mutations:
            index = next(index for index, row in enumerate(rows) if row[1] == OPERATION_IDS[operation])
            changed = bytearray(frame)
            struct.pack_into("<Q", changed, 32 + index * 48 + field * 8, value)
            with self.subTest(case=label), disabled_hosted_semantics() as guard:
                self.assertIsNone(self.projector.project(bytes(changed)))
            save("native-operand-refusal-" + label, {"request_sha256": sha256(changed).hexdigest(),
                 "native_operand_range_refused": True, "disabled_hosted_entries": guard["trips"],
                 "arbitrary_third_party_frame_authority_granted": False})

    def test_fresh_native_proof_actual_all_callees_and_COW_tamper_refusal(self):
        self.prove(label="before-native-load")
        descriptor = os.memfd_create("hia-native-call-proof", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
        try:
            os.write(descriptor, self.final)
            fcntl.fcntl(descriptor, getattr(fcntl, "F_ADD_SEALS", 1033), 15)
            library = ctypes.CDLL("/proc/self/fd/" + str(descriptor), mode=os.RTLD_LOCAL | os.RTLD_NOW)
            entry = library.transform
            entry.argtypes, entry.restype = [ctypes.c_uint8], ctypes.c_uint8
            with disabled_hosted_semantics() as guard:
                before = validate_loaded_call_artifact(self.program, self.obj, self.final, descriptor, entry,
                    export="transform", native=True, query_directory=output_path("native-loaded-before"))
                self.assertEqual([int(entry(x)) for x in range(256)], [(x + 7) & 255 for x in range(256)])
                after = validate_loaded_call_artifact(self.program, self.obj, self.final, descriptor, entry,
                    export="transform", native=True, query_directory=output_path("native-loaded-after"))
            self.assertEqual(before["status"], "native_smt_validated_loaded")
            self.assertEqual(len(before["loaded_binding"]["functions"]), 3)
            self.assertEqual(before["loaded_binding"]["functions"], after["loaded_binding"]["functions"])
            self.assertEqual(guard["trips"], [])
            save("fresh-native-proof-and-actual-loaded-callees", {"before": before, "after": after,
                 "actual_ABI_executions": 256, "finite_executions_are_not_the_semantic_proof": True,
                 "disabled_hosted_entries": guard["trips"]})
            pc = next(pc for pc, row in self.inside("__hia_native_fn_1").items()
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
                with disabled_hosted_semantics(), self.assertRaisesRegex(CallProofRejected, "actual executable bytes differ"):
                    validate_loaded_call_artifact(self.program, self.obj, self.final, descriptor, entry,
                        export="transform", native=True, query_directory=output_path("native-loaded-tamper"))
            finally:
                self.assertEqual(libc.mprotect(page, os.sysconf("SC_PAGESIZE"), 3), 0)
                ctypes.memmove(address, b"\x07", 1)
                self.assertEqual(libc.mprotect(page, os.sysconf("SC_PAGESIZE"), 5), 0)
            save("native-fresh-file-proof-still-refuses-private-COW", {
                "sealed_file_sha256": sha256(os.pread(descriptor, len(self.final), 0)).hexdigest(),
                "actual_private_callee_mutation_refused": True, "mutated_product_code_executed": False})
        finally:
            os.close(descriptor)


if __name__ == "__main__":
    unittest.main()
