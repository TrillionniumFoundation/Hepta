"""Independent source/VM controls for complete supplied-byte leaf binding.

The original LEAF_LAYOUT checker remains an independent fixture oracle.
Only the explicitly named native class below may report native semantic proof;
Core VM observations do not grant cold, installed or execution qualification.
"""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
import ctypes
import json
import os
import sys
from hashlib import sha256
from pathlib import Path
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import _Machine, _Owner, _View
from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT, bind_scalar_leaf_artifact
from hepta.hia_safe_core_elf import _ELF, _elf_hash
from hepta import hia_safe_core_x64_decode_native as decoder_wire
from tools import generate_hia_safe_core_leaf_binder as author
from tests.test_hia_scalar_leaf_linker_native import operation_fixture

ROOT = Path(__file__).resolve().parents[1]
PROGRAMS = {}
FIXTURES = {}


def vm(path, payload, capacity, workspace, seed=None):
    if path not in PROGRAMS:
        PROGRAMS[path] = assemble_program((ROOT / path).read_bytes())
    checked = PROGRAMS[path]
    source = _Owner(-1, bytearray(payload))
    output = _Owner(-2, bytearray(b"\xa5" * capacity))
    scratch = _Owner(-3, bytearray(b"\x5a" * workspace) if seed is None else bytearray(seed))
    before = bytes(output.data), bytes(scratch.data)
    machine = _Machine(checked, 50000000, 64 << 20, None, 256)
    result = machine.invoke(checked.as_dict()["functions"][0], [
        _View(source, False), _View(output, True), _View(scratch, True)])[0]
    if bytes(source.data) != payload:
        raise AssertionError("HIA owner changed read-only bytes")
    return result, bytes(output.data), bytes(scratch.data), before


def build(operation="int.add.wrap"):
    if operation not in FIXTURES:
        frame, core = operation_fixture(operation)
        count, obj, _, _ = vm("examples/hia_bootstrap/scalar_leaf_native.hepta", frame, 4096, 4096)
        if not 64 <= count <= 4096:
            raise AssertionError("fixture producer refused")
        obj = obj[:count]
        count, final, _, _ = vm("examples/hia_bootstrap/scalar_leaf_shared.hepta", obj, 16384, 4096)
        if not 64 <= count <= 16384:
            raise AssertionError("fixture linker refused")
        FIXTURES[operation] = core, obj, final[:count]
    return FIXTURES[operation]


def request(obj, final, export=b"calculate"):
    return struct.pack("<4Q256s", author.REQUEST, len(obj), len(final), len(export), export) + obj + final


def changed(raw, at, value, size=8):
    result = bytearray(raw)
    result[at:at + size] = value.to_bytes(size, "little")
    return bytes(result)


def decoded(text):
    seed = bytearray(decoder_wire.WORKSPACE + 8)
    struct.pack_into("<3Q", seed, decoder_wire.DECODE_FRAME_OFFSET,
                     decoder_wire.MACHINE_VALUES_REQUEST, 0, 1)
    count, raw, _, _ = vm("examples/hia_bootstrap/safe_core_x64_decode.hepta", text,
                         32 + min(len(text), decoder_wire.MAX_INSTRUCTIONS) * 48, len(seed), seed)
    if count < 32 or struct.unpack_from("<3Q", raw) != (decoder_wire.MACHINE_VALUES_REQUEST, 0, 1):
        raise AssertionError("actual HIA decoder refused the fixture")
    return raw[:count]


def policy(text, frame, immediate=False):
    return struct.pack("<4Q", author.POLICY_REQUEST, len(text), len(frame), int(immediate)) + text + frame


class LeafBinderSourceTests(unittest.TestCase):
    def test_actual_graph_matches_author_and_unchanged_compiler_bounds(self):
        document = author.document()
        self.assertEqual((ROOT / author.SOURCE_PATH).read_bytes(), render_assembly(document).encode())
        self.assertLessEqual(len(document["functions"]), 128)
        self.assertLessEqual(sum(len(f["blocks"]) for f in document["functions"]), 1536)
        self.assertLessEqual(sum(len(b["ops"]) for f in document["functions"] for b in f["blocks"]), 8192)
        for function in document["functions"]:
            self.assertLessEqual(len(function["blocks"]), 256)
            for block in function["blocks"]:
                self.assertLessEqual(sum(2 if p["type"] in ("readbuf", "mutbuf") else 1
                                         for p in block["params"]), 16)
            definitions = [p["name"] for b in function["blocks"] for p in b["params"]]
            definitions += [p["name"] for b in function["blocks"] for op in b["ops"] for p in op["out"]]
            self.assertLess(max(int(name[1:]) for name in definitions), 2048)
        self.assertEqual(LEAF_LAYOUT, "hia.safe-core.pure-u8-scalar-leaf.elf.x86_64.v1")

    def test_new_api_requires_all_exact_native_owners_and_explicit_leaf_profile(self):
        from hepta.hia_safe_core import SafeCoreRejected
        from hepta.hia_safe_core_leaf_native import validate_native_leaf_artifact
        with self.assertRaisesRegex(SafeCoreRejected, "all source-bound native leaf component types"):
            validate_native_leaf_artifact({}, b"", b"", decoder=object(), cnf=object(), binder=object())
        for options in ({"artifact_layout": ""}, {"scalar_instruction_profile": "automatic"},
                        {"timeout_ms": 99}, {"timeout_ms": 60001}, {"timeout_ms": True}):
            with self.subTest(options=options), self.assertRaises(SafeCoreRejected):
                validate_native_leaf_artifact({}, b"", b"", **options)


class LeafBinderVMTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core, cls.obj, cls.final = build()
        cls.reference = bind_scalar_leaf_artifact(cls.obj, cls.final, "calculate")

    def observe(self, payload, capacity=author.OUTPUT, workspace=author.WORKSPACE):
        return vm(author.SOURCE_PATH, payload, capacity, workspace)

    def bind(self, obj=None, final=None):
        obj = self.obj if obj is None else obj
        final = self.final if final is None else final
        count, raw, _, before = self.observe(request(obj, final), author.OUTPUT, author.WORKSPACE)
        self.assertGreaterEqual(count, 64)
        self.assertEqual(raw[count:], before[0][count:])
        expected = bind_scalar_leaf_artifact(obj, final, "calculate")
        self.assertEqual(struct.unpack_from("<8Q", raw), (
            author.REPLY, expected["binding"]["linked_text_file_offset"], expected["text_vaddr"],
            len(expected["text"]), 0, *expected["binding"]["effective_relro_vaddr"], 0))
        self.assertEqual(raw[64:count], expected["text"])
        return expected

    def refuse(self, raw, *, capacity=author.OUTPUT, workspace=author.WORKSPACE):
        result, output, scratch, before = self.observe(raw, capacity, workspace)
        self.assertEqual(result, 0)
        self.assertEqual(output, before[0])
        if capacity != author.OUTPUT or workspace != author.WORKSPACE:
            self.assertEqual(scratch, before[1])

    def test_complete_binding_and_actual_decoder_accept_all_original_leaf_operations(self):
        for operation in ("identity", "const", "int.add.wrap", "int.sub.wrap", "int.mul.wrap",
                          "bit.and", "bit.or", "bit.xor", "bit.not"):
            with self.subTest(operation=operation):
                _core, obj, final = build(operation)
                value = self.bind(obj, final)
                frame = decoded(value["text"])
                count, raw, _, before = self.observe(policy(value["text"], frame),
                                            author.OUTPUT, author.WORKSPACE)
                self.assertEqual(count, 64)
                self.assertEqual(struct.unpack_from("<8Q", raw), (
                    author.POLICY_REPLY, (len(frame) - 32) // 48, len(value["text"]), 0, 0, 0, 0, 0))
                self.assertEqual(raw[count:], before[0][count:])

    def test_section_order_and_actual_lookup_variants_are_not_producer_fingerprints(self):
        final = bytearray(self.final)
        table = struct.unpack_from("<Q", final, 40)[0]
        first, second = bytes(final[table + 64:table + 128]), bytes(final[table + 128:table + 192])
        final[table + 64:table + 128], final[table + 128:table + 192] = second, first
        self.bind(final=bytes(final))
        obj = bytearray(self.obj)
        table = struct.unpack_from("<Q", obj, 40)[0]
        left, right = bytes(obj[table + 128:table + 192]), bytes(obj[table + 320:table + 384])
        obj[table + 128:table + 192], obj[table + 320:table + 384] = right, left
        struct.pack_into("<H", obj, 62, 2)
        self.bind(obj=bytes(obj))
        final = bytearray(self.final)
        elf = _ELF(bytes(final), 3)
        row = elf.section(".hash")
        words = [0, 0, 0, 0]
        words[_elf_hash("calculate") % 2] = 1
        struct.pack_into("<6I", final, row["offset"], 2, 2, *words)
        table = struct.unpack_from("<Q", final, 40)[0]
        struct.pack_into("<Q", final, table + row["index"] * 64 + 32, 24)
        self.bind(final=bytes(final))

    def test_request_extents_names_reserves_and_buffers_refuse_without_output(self):
        good = request(self.obj, self.final)
        cases = [b"", good[:7], good[:287], good[:-1], good + b"\0"]
        cases += [changed(good, offset, value) for offset, value in (
            (0, 0), (8, 0), (8, 8 * 1024 * 1024 + 1), (8, (1 << 64) - 1),
            (16, 0), (16, (1 << 64) - 1), (24, 0), (24, 257))]
        cases += [changed(good, offset, value, 1) for offset, value in ((32, 49), (33, 0), (41, 1), (40, 255))]
        for index, raw in enumerate(cases):
            with self.subTest(case=index):
                self.refuse(raw)
        for capacity, workspace in ((0, author.WORKSPACE), (author.OUTPUT - 1, author.WORKSPACE),
                                    (author.OUTPUT, 0), (author.OUTPUT, author.WORKSPACE - 1),
                                    (author.OUTPUT + 1, author.WORKSPACE)):
            self.refuse(good, capacity=capacity, workspace=workspace)

    def test_complete_elf_headers_sections_symbols_and_text_are_bound(self):
        pairs = []
        for kind, original in ((1, self.obj), (3, self.final)):
            for offset, value, size in ((0, 0, 8), (8, 1, 8), (16, 2, 2), (18, 183, 2),
                                        (20, 2, 4), (24, 1, 8), (40, len(original), 8),
                                        (48, 1, 4), (52, 63, 2), (58, 63, 2), (60, 1, 2), (62, 0, 2)):
                bad = changed(original, offset, value, size)
                pairs.append((bad, self.final) if kind == 1 else (self.obj, bad))
            elf = _ELF(original, kind)
            table = struct.unpack_from("<Q", original, 40)[0]
            for row in elf.sections[1:]:
                for field, value, size in ((4, 8, 4), (8, row["flags"] ^ 1, 8), (24, len(original) + 1, 8)):
                    bad = changed(original, table + row["index"] * 64 + field, value, size)
                    pairs.append((bad, self.final) if kind == 1 else (self.obj, bad))
            symbols = elf.section(".symtab")["offset"]
            for at, value in ((symbols, 1), (symbols + 48 + 4, 16), (symbols + 48 + 8, 1)):
                bad = changed(original, at, value, 1 if at == symbols + 52 else 8)
                pairs.append((bad, self.final) if kind == 1 else (self.obj, bad))
            offset = elf.section(".text")["offset"]
            bad = changed(original, offset, original[offset] ^ 1, 1)
            pairs.append((bad, self.final) if kind == 1 else (self.obj, bad))
        for index, (obj, final) in enumerate(pairs):
            with self.subTest(case=index):
                self.refuse(request(obj, final))
                with self.assertRaises(ValueError):
                    bind_scalar_leaf_artifact(obj, final, "calculate")

    def test_every_loader_authority_and_zero_relocation_inventory_is_closed(self):
        elf = _ELF(self.final, 3)
        dynamic = elf.section(".dynamic")["offset"]
        cases = [(120 + 4, 7, 4), (120 + 32, 1, 8), (120 + 40, 1, 8),
                 (400 + 32, 143, 8), (400 + 40, 143, 8), (344, 1, 4),
                 (456 + 8, 0, 4), (496, (1 << 64) - 1, 8), (508, 0, 4),
                 (540, 16, 1), (544, 4097, 8), (dynamic, 1, 8)]
        for index in range(8):
            cases.append((dynamic + index * 16 + 8, 0, 8))
        cases.append((dynamic + 8 * 16 + 8, 1, 8))
        for index, (at, value, size) in enumerate(cases):
            with self.subTest(case=index):
                bad = changed(self.final, at, value, size)
                self.refuse(request(self.obj, bad))
                with self.assertRaises(ValueError):
                    bind_scalar_leaf_artifact(self.obj, bad, "calculate")
        obj = _ELF(self.obj, 1)
        table = struct.unpack_from("<Q", self.obj, 40)[0]
        at = table + obj.section(".rela.text")["index"] * 64
        for field, value in ((32, 24), (40, 0), (44, 0), (56, 0)):
            self.refuse(request(changed(self.obj, at + field, value, 4 if field in (40, 44) else 8), self.final))

    def test_policy_checks_every_row_and_full_rax_terminal_without_semantic_shortcuts(self):
        text = self.reference["text"]
        frame = decoded(text)
        count = (len(frame) - 32) // 48
        cases = [frame[:-1], frame + b"\0", changed(frame, 0, 0),
                 changed(frame, 8, 1), changed(frame, 16, 2), changed(frame, 24, 2)]
        for row in range(count - 2):
            at = 32 + row * 48
            cases += [changed(frame, at, (1 << 64) - 1), changed(frame, at + 16, 0),
                      changed(frame, at + 8, decoder_wire.OPERATION_IDS["call"]),
                      changed(frame, at + 24, 16)]
        final_and = 32 + (count - 2) * 48
        last = 32 + (count - 1) * 48
        cases += [changed(frame, final_and + 24, 0), changed(frame, final_and + 32, 1),
                  changed(frame, final_and + 40, 254), changed(frame, last + 8, decoder_wire.OPERATION_IDS["nop"]),
                  changed(frame, last + 24, 1)]
        for index, raw in enumerate(cases):
            with self.subTest(case=index):
                self.refuse(policy(text, raw))
        self.refuse(changed(policy(text, frame), 24, 2))

    def test_consistent_wrong_machine_bytes_bind_but_do_not_become_semantic_proof(self):
        frame, _core = operation_fixture("int.add.wrap")
        wrong_frame = changed(frame, 64 + 32, 4)
        count, obj, _, _ = vm("examples/hia_bootstrap/scalar_leaf_native.hepta", wrong_frame, 4096, 4096)
        obj = obj[:count]
        count, final, _, _ = vm("examples/hia_bootstrap/scalar_leaf_shared.hepta", obj, 16384, 4096)
        final = final[:count]
        actual = self.bind(obj, final)
        self.assertNotEqual(actual["text"], self.reference["text"])
        framed = decoded(actual["text"])
        count, _raw, _, _ = self.observe(policy(actual["text"], framed), author.OUTPUT, author.WORKSPACE)
        self.assertEqual(count, 64)
        self.assertNotIn("all_input_refinement", actual)


NATIVE_RESULTS = []
NATIVE_SERIAL = 0


@contextmanager
def disabled_hosted_semantics():
    previous = sys.getprofile()
    trips, native_entries = [], [0]
    def guard(frame, event, argument):
        if event != "call":
            return
        module, name = frame.f_globals.get("__name__", ""), frame.f_code.co_qualname
        forbidden = (
            module == "z3" or module.startswith("z3.")
            or module in ("hepta.hia_safe_core_leaf_elf", "hepta.hia_safe_core_elf",
                          "hepta.elf_shared_abi")
            or module == "hepta.hia_safe_core_x64"
                and (name == "_reference_decode" or name.startswith("Executor."))
            or module == "hepta.hia_safe_core" and name.startswith("_Theory.")
            or module == "hepta.hia_program_runtime"
                and (name == "execute_program" or name.startswith("_Machine."))
            or module.startswith("tools.generate_hia_scalar_leaf")
            or module in ("hepta.hia_scalar_leaf", "hepta.hia_scalar_leaf_native")
        )
        if forbidden:
            trips.append(module + "." + name)
            raise AssertionError("hosted semantic implementation is disabled: " + trips[-1])
        if module == "hepta.hia_json_preflight_native" and "_checked_default_entry" in name:
            native_entries[0] += 1
    sys.setprofile(guard)
    try:
        yield {"trips": trips, "native_adapter_entries": native_entries}
    finally:
        sys.setprofile(previous)


def native_output_path(label):
    global NATIVE_SERIAL
    value = os.environ.get("HEPTA_NATIVE_LEAF_TEST_OUTPUT")
    if not value:
        raise RuntimeError("fresh HEPTA_NATIVE_LEAF_TEST_OUTPUT required; no silent evidence discard")
    directory = Path(value)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / (str(NATIVE_SERIAL).zfill(3) + "-" + label)
    NATIVE_SERIAL += 1
    return path


def save_native(label, report):
    NATIVE_RESULTS.append({"case": label, "report": report})
    directory = Path(os.environ["HEPTA_NATIVE_LEAF_TEST_OUTPUT"])
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "observations.json").write_text(json.dumps({
        "schema": "hepta.hia.native-leaf-component-tests.v1",
        "observations": NATIVE_RESULTS, "whole_current_qualification": False,
        "installed_service_qualified": False, "loading_or_execution_authorized": False,
    }, sort_keys=True, indent=2) + "\n")


def patch_text_pair(obj, final, pc, replacement):
    values = []
    for raw, kind in ((obj, 1), (final, 3)):
        offset = _ELF(raw, kind).section(".text")["offset"] + pc
        altered = bytearray(raw)
        altered[offset:offset + len(replacement)] = replacement
        values.append(bytes(altered))
    return tuple(values)


def object_with_text(original, text):
    """Independent untrusted fixture serialization, outside every proof guard."""
    elf = _ELF(original, 1)
    def contents(name):
        section = elf.section(name)
        return original[section["offset"]:section["offset"] + section["size"]]
    symbols = bytearray(contents(".symtab"))
    struct.pack_into("<Q", symbols, 64, len(text))
    strings, names = contents(".strtab"), contents(".shstrtab")
    symbols_at = (64 + len(text) + 7) // 8 * 8
    strings_at, names_at = symbols_at + len(symbols), symbols_at + len(symbols) + len(strings)
    stack_at = names_at + len(names)
    table_at = (stack_at + 7) // 8 * 8
    original_table = struct.unpack_from("<Q", original, 40)[0]
    table = bytearray(original[original_table:original_table + 7 * 64])
    for index, offset in ((1, 64), (2, symbols_at), (3, symbols_at),
                          (4, strings_at), (5, names_at), (6, stack_at)):
        struct.pack_into("<Q", table, index * 64 + 24, offset)
    struct.pack_into("<Q", table, 64 + 32, len(text))
    header = bytearray(original[:64])
    struct.pack_into("<Q", header, 40, table_at)
    result = bytes(header) + text
    result += bytes(symbols_at - len(result)) + bytes(symbols) + strings + names
    result += bytes(table_at - len(result)) + bytes(table)
    count, linked, _, _ = vm("examples/hia_bootstrap/scalar_leaf_shared.hepta", result, 16384, 4096)
    if not 64 <= count <= 16384:
        raise AssertionError("actual HIA linker refused independently varied text fixture")
    final = linked[:count]
    bind_scalar_leaf_artifact(result, final, "calculate")
    return result, final


class NativeLeafBinderTests(LeafBinderVMTests):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from hepta.hia_safe_core_leaf_binder_native import selected_leaf_binder, NativeLeafELFBinder
        cls.binder = selected_leaf_binder()
        if type(cls.binder) is not NativeLeafELFBinder:
            raise RuntimeError("source-bound native leaf binder is mandatory; tests do not skip")

    def observe(self, payload, capacity=author.OUTPUT, workspace=author.WORKSPACE):
        source = ctypes.create_string_buffer(payload, max(1, len(payload)) + 64)
        output = ctypes.create_string_buffer(bytes([0xa5]) * (capacity + 64), capacity + 64)
        scratch = ctypes.create_string_buffer(bytes([0x5a]) * (workspace + 64), workspace + 64)
        before = bytes(source), bytes(output), bytes(scratch)
        with disabled_hosted_semantics() as observed:
            result = self.binder._checked_default_entry(
                source, len(payload), output, capacity, scratch, workspace)
        self.assertEqual(observed["trips"], [])
        self.assertGreater(observed["native_adapter_entries"][0], 0)
        self.assertEqual(bytes(source), before[0])
        self.assertEqual(bytes(output)[capacity:], before[1][capacity:])
        self.assertEqual(bytes(scratch)[workspace:], before[2][workspace:])
        return result, bytes(output)[:capacity], bytes(scratch)[:workspace], (
            before[1][:capacity], before[2][:workspace])


class NativeLeafProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from hepta.hia_cnf_native import NativeCnf, selected_cnf
        from hepta.hia_safe_core_leaf_binder_native import NativeLeafELFBinder, selected_leaf_binder
        cls.binder = selected_leaf_binder()
        cls.decoder = decoder_wire.selected_safe_core_x64_decode()
        cls.cnf = selected_cnf()
        if (type(cls.binder) is not NativeLeafELFBinder
                or type(cls.decoder) is not decoder_wire.NativeSafeCoreX64Decode or type(cls.cnf) is not NativeCnf):
            raise RuntimeError("all three source-bound native owners are mandatory; tests do not skip")
        cls.core, cls.obj, cls.final = build()
        cls.reference = bind_scalar_leaf_artifact(cls.obj, cls.final, "calculate")

    def prove(self, program=None, obj=None, final=None, *, label=None, **options):
        from hepta.hia_safe_core import SafeCoreRejected, ARTIFACT_OBLIGATIONS
        from hepta.hia_safe_core_leaf_native import validate_native_leaf_artifact
        name = label or self._testMethodName
        try:
            with disabled_hosted_semantics() as observed:
                report = validate_native_leaf_artifact(
                    self.core if program is None else program,
                    self.obj if obj is None else obj, self.final if final is None else final,
                    decoder=self.decoder, cnf=self.cnf, binder=self.binder,
                    query_directory=native_output_path(name), **options)
        except SafeCoreRejected as error:
            self.assertEqual(observed["trips"], [])
            save_native(name + "-refusal", {"message": str(error), "validation": error.validation,
                        "counterexample": error.counterexample, "disabled_hosted_entries": observed["trips"],
                        "native_adapter_entries": observed["native_adapter_entries"][0]})
            raise
        self.assertEqual(observed["trips"], [])
        self.assertGreater(observed["native_adapter_entries"][0], 0)
        self.assertTrue(report["ok"] and report["complete"])
        self.assertEqual(report["status"], "native_smt_validated")
        self.assertEqual([(row["name"], row["result"]) for row in report["obligations"]],
                         list(ARTIFACT_OBLIGATIONS))
        self.assertTrue(all(row["native_cnf"]["method"] == "native_hia_core_circuit"
                            and "assignments_checked" not in row["native_cnf"]
                            for row in report["obligations"]))
        for key in ("hosted_solver_used", "hosted_machine_executor_used", "hosted_ELF_parser_used",
                    "producer_reemission_used", "producer_summary_consumed", "finite_input_enumeration_used"):
            self.assertIs(report[key], False)
        for key in ("whole_language_soundness_proved", "execution_authority_granted",
                    "installed_native_service_qualified", "loaded_bytes_observed"):
            self.assertIs(report["claims"][key], False)
        self.assertTrue(all(report["claims"][key] for key in (
            "all_input_refinement", "full_RAX_normalized", "no_calls_imports_or_relocations")))
        z3 = [name for name in sys.modules if name == "z3" or name.startswith("z3.")]
        self.assertEqual(z3, [])
        save_native(name, {"validation": report, "disabled_hosted_entries": observed["trips"],
                          "native_adapter_entries": observed["native_adapter_entries"][0],
                          "z3_modules_loaded": z3})
        return report

    def test_original_nine_operations_discharge_all_five_obligations_natively(self):
        for operation in ("identity", "const", "int.add.wrap", "int.sub.wrap", "int.mul.wrap",
                          "bit.and", "bit.or", "bit.xor", "bit.not"):
            with self.subTest(operation=operation):
                core, obj, final = build(operation)
                independent = bind_scalar_leaf_artifact(obj, final, "calculate")
                report = self.prove(core, obj, final, label="operation-" + operation)
                self.assertEqual(report["image_binding"], independent["binding"])

    def test_both_wrong_core_and_consistently_wrong_machine_are_native_sat_refuted(self):
        from hepta.hia_safe_core import SafeCoreRejected
        wrong = deepcopy(self.core)
        wrong["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = 4
        frame, _ = operation_fixture("int.add.wrap")
        frame = changed(frame, 64 + 32, 4)
        count, obj, _, _ = vm("examples/hia_bootstrap/scalar_leaf_native.hepta", frame, 4096, 4096)
        obj = obj[:count]
        count, final, _, _ = vm("examples/hia_bootstrap/scalar_leaf_shared.hepta", obj, 16384, 4096)
        final = final[:count]
        bind_scalar_leaf_artifact(obj, final, "calculate")
        for label, core, object_bytes, final_bytes in (
                ("wrong-core", wrong, self.obj, self.final),
                ("wrong-actual-bytes", self.core, obj, final)):
            with self.subTest(case=label), self.assertRaises(SafeCoreRejected) as caught:
                self.prove(core, object_bytes, final_bytes, label=label)
            error = caught.exception
            self.assertEqual(error.validation["status"], "refuted")
            self.assertFalse(error.validation["ok"])
            row = error.validation["obligations"][-1]
            self.assertEqual(row["result"], "sat")
            self.assertEqual(row["name"], "core_to_final_image_return_abort_and_caller_bytes")
            self.assertEqual(row["native_cnf"]["method"], "native_hia_core_circuit")
            self.assertNotIn("assignments_checked", row["native_cnf"])
            self.assertEqual(len(error.counterexample["abi_words"]), 1)
            self.assertIs(type(error.counterexample["abi_words"][0]), int)

    def test_noncanonical_code_and_explicit_immediate_profile_preserve_decoder_boundary(self):
        from hepta.hia_safe_core import SafeCoreRejected, LEAF_IMMEDIATE_POLICY
        frame = decoded(self.reference["text"])
        rows = [struct.unpack_from("<6Q", frame, at) for at in range(32, len(frame), 48)]
        pc, _, size, destination, source, _ = next(
            row for row in rows if row[1] == decoder_wire.OPERATION_IDS["mov"] and row[2] == 3)
        alternate = bytes((0x48 | ((destination >> 3) << 2) | (source >> 3),
                           0x8b, 0xc0 | ((destination & 7) << 3) | (source & 7)))
        if alternate == self.reference["text"][pc:pc + size]:
            alternate = bytes((0x48 | ((source >> 3) << 2) | (destination >> 3),
                               0x89, 0xc0 | ((source & 7) << 3) | (destination & 7)))
        self.assertNotEqual(alternate, self.reference["text"][pc:pc + size])
        obj, final = patch_text_pair(self.obj, self.final, pc, alternate)
        # Opcode 8B with a register source is outside this retained native
        # decoder profile. Preserve its refusal instead of widening the ISA.
        with self.assertRaisesRegex(SafeCoreRejected, "native instruction decode refused"):
            self.prove(obj=obj, final=final, label="unreviewed-register-move-opcode")
        # A distinct, admitted program uses RCX, which the producer does not
        # allocate for these leaves. The proof must read and model these bytes.
        text = bytes.fromhex("4889f848b903000000000000004801c84881e0ff000000c3")
        obj, final = object_with_text(self.obj, text)
        self.assertNotEqual(text, self.reference["text"])
        self.prove(obj=obj, final=final, label="noncanonical-register-allocation")
        obj, final = object_with_text(self.obj, bytes.fromhex("4889f84883c0034881e0ff000000c3"))
        with self.assertRaisesRegex(SafeCoreRejected, "native complete leaf instruction policy refused"):
            self.prove(obj=obj, final=final, label="body-immediate-needs-explicit-profile")
        self.prove(obj=obj, final=final, label="explicit-body-immediate",
                   scalar_instruction_profile=LEAF_IMMEDIATE_POLICY)

    def test_actual_machine_policy_and_core_scope_refusals_do_not_fall_back(self):
        from hepta.hia_safe_core import SafeCoreRejected
        text = self.reference["text"]
        end = text.rfind(bytes.fromhex("4881e0ff000000c3"))
        self.assertGreaterEqual(end, 0)
        for label, pc, replacement in (
                ("full-rax-footer", end + 3, bytes.fromhex("ff010000")),
                ("unreviewed-unused-nop", 0, bytes.fromhex("909090"))):
            with self.subTest(case=label):
                obj, final = patch_text_pair(self.obj, self.final, pc, replacement)
                bind_scalar_leaf_artifact(obj, final, "calculate")
                with self.assertRaisesRegex(SafeCoreRejected, "native complete leaf instruction policy refused"):
                    self.prove(obj=obj, final=final, label=label)
        wrong = deepcopy(self.core)
        fn = wrong["functions"][0]
        fn["params"][0]["type"] = fn["blocks"][0]["params"][0]["type"] = "u16"
        fn["returns"] = ["u16"]
        for op in fn["blocks"][0]["ops"]:
            op["out"][0]["type"] = "u16"
        with self.assertRaises(SafeCoreRejected):
            self.prove(wrong, label="unadmitted-core-width")

    def test_original_entry_still_refuses_native_leaf_and_unbound_images_are_not_admitted(self):
        from hepta import hia_safe_core as core
        from hepta.hia_safe_core_leaf_native import validate_native_leaf_artifact
        with disabled_hosted_semantics() as observed:
            with self.assertRaisesRegex(core.SafeCoreRejected, "closed scalar layouts require an explicit native decoder/proof profile"):
                core.validate_safe_core_artifact(self.core, self.obj, self.final, artifact_layout=LEAF_LAYOUT)
            for key in ("binder", "decoder", "cnf"):
                options = {"binder": self.binder, "decoder": self.decoder, "cnf": self.cnf}
                options[key] = object()
                with self.assertRaisesRegex(core.SafeCoreRejected, "all source-bound native leaf component types"):
                    validate_native_leaf_artifact(self.core, self.obj, self.final, **options)
            # A real native mapping whose source was not admitted is still insufficient.
            image_type = type(self.binder)
            directory = Path(os.environ["HEPTA_HIA_SAFE_CORE_LEAF_BINDER_MANIFEST"]).parent
            candidates = [p for p in directory.iterdir()
                          if p.is_file() and sha256(p.read_bytes()).hexdigest() == self.binder.image_sha256]
            self.assertEqual(len(candidates), 1)
            unbound = image_type(candidates[0].read_bytes(), self.binder.image_sha256)
            try:
                with self.assertRaisesRegex(core.SafeCoreRejected, "native image is not bound to the exact current source"):
                    validate_native_leaf_artifact(self.core, self.obj, self.final,
                                                  binder=unbound, decoder=self.decoder, cnf=self.cnf)
            finally:
                unbound._mapping.close()
        self.assertEqual(observed["trips"], [])
