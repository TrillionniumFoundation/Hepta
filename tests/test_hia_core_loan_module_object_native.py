"""Actual native HCL1 producer admission, ownership and output-atomicity checks.

The explicitly supplied build must come from the unchanged qualified compiler.
No host assembler, alternate renderer, stub producer or skipped native path exists.
"""
from __future__ import annotations

import ast
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_core_loan_module_object_native import (
    NativeCoreLoanModuleObject, ObjectImageSelection, module_packet, typed_symbol, LIMIT, ELF_FLAGS, SCHEMA,
)
from hepta import hia_core_loan_module_object_native as native_module
from tools import generate_hia_core_loan_module_object as generator
from tools import generate_hia_selfhost as original

OBSERVATIONS = []
SCALARS = ((1, "u64"), (2, "usize"), (3, "u32"), (4, "u8"), (5, "bool"),
           (10, "u16"), (11, "i64"), (12, "isize"), (13, "i32"),
           (14, "i8"), (15, "i16"))


def assembly(module, functions):
    return ("hia-asm.v1 hepta.hia.program.v8 " + module + "\n" + functions).encode("ascii")


def identity(module="sample", kind="u64"):
    return assembly(module, "fn identity(x:" + kind + ") -> (" + kind
                    + ") effects() entry(start)\nblock start(x:" + kind
                    + ")\n  ret(x)\nend\n")


def constant(module="sample"):
    return assembly(module, 'fn run() -> (u64) effects() entry(start)\n'
                    'block start()\n  value:u64 = const() {"value":7}\n'
                    '  ret(value)\nend\n')


def literal_slot_body(slot, value):
    # Native parser assigns compact slots by first textual occurrence; a
    # numeric-looking identifier alone is not a real high SSA slot.
    lines = []
    if slot:
        lines.append('  v0:u64 = const() {"value":1}')
        lines.extend(f'  v{i}:u64 = int.add.wrap(v0,v0)' for i in range(1,slot))
    lines.append(f'  v{slot}:u64 = const() {{"value":{value}}}')
    return "\n".join(lines) + "\n"


def literal_slot_fixture(slot, value):
    return assembly("literal_fixture", "fn run() -> (u64) effects() entry(b0)\nblock b0()\n"
                    + literal_slot_body(slot, value) + f"  ret(v{slot})\nend\n")


def literal_import_fixture():
    return assembly("caller", "fn run() -> (u64) effects() entry(b0)\nblock b0()\n"
                    + literal_slot_body(2,42)
                    + '  v200:u64 = call(v2) {"function":"remote"}\n  ret(v200)\nend\n')


def word(wire, offset, value):
    changed = bytearray(wire)
    struct.pack_into("<Q", changed, offset, value)
    return bytes(changed)


def object_rows(raw):
    shoff = struct.unpack_from("<Q", raw, 40)[0]
    count = struct.unpack_from("<H", raw, 60)[0]
    assert count == 7
    sections = [struct.unpack_from("<II4QII2Q", raw, shoff + i * 64) for i in range(count)]
    text, symtab, strings, rela = (sections[i] for i in (1, 2, 3, 6))
    symbols = []
    for i in range(symtab[5] // 24):
        name, info, other, section, value, size = struct.unpack_from("<IBBHQQ", raw, symtab[4] + i * 24)
        start = strings[4] + name
        label = raw[start:raw.index(0, start)]
        symbols.append(dict(name=label, info=info, other=other, section=section, value=value, size=size))
    relocs = [struct.unpack_from("<QQq", raw, rela[4] + i * 24) for i in range(rela[5] // 24)]
    return raw[text[4]:text[4] + text[5]], symbols, relocs


class CoreLoanModuleObjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        development = os.environ.get('HEPTA_CORE_LOAN_OBJECT_BUILD')
        cold = os.environ.get('HEPTA_HIA_CORE_LOAN_OBJECT_COLD_REPORT')
        fixture = os.environ.get('HEPTA_HIA_CORE_LOAN_OBJECT_FIXTURE_EVIDENCE')
        cls.retained = []
        cls.selection = None
        if development:
            if cold or fixture:
                raise RuntimeError('Development prototype and full-source cold modes are exclusive')
            cls.mode = 'EXPLICIT_EXTERNAL_PROTOTYPE_DEVELOPMENT'
            cls.build_path = Path(development)
        else:
            if not cold or not fixture:
                raise RuntimeError('Matching complete-source cold and fresh object fixture evidence are required')
            from tools.build_hia_core_loan_module_object import build
            from tools.build_hia_json_preflight import admit_cold_build
            folder = Path(fixture).absolute()
            if folder.exists() or folder.is_symlink() or folder.parent.resolve() != folder.parent:
                raise RuntimeError('A fresh ordinary object fixture directory is required')
            cold_path = Path(cold).absolute()
            cold_raw = cold_path.read_bytes()
            nested_path = Path(json.loads(cold_raw)['nested_report'])
            nested_raw = nested_path.read_bytes()
            compiler = Path(json.loads(nested_raw)['generations'][-1]['produced_image'])
            compiler_raw = compiler.read_bytes()
            cls.source_map = admit_cold_build(compiler_raw, cold_raw)
            folder.mkdir(mode=0o700)
            manifest = build(folder / 'object', compiler, cold_path)
            cls.selection = ObjectImageSelection(str(manifest), sha256(manifest.read_bytes()).hexdigest())
            cls.retained = [(cold_path, cold_raw), (nested_path, nested_raw), (compiler, compiler_raw)]
            cls.mode = 'MATCHING_COMPLETE_SOURCE_COLD'
            cls.build_path = manifest.parent / 'build.json'
        cls.build_raw = cls.build_path.read_bytes()
        cls.build = json.loads(cls.build_raw)
        b = cls.build
        if development:
            assert b['status'] == 'NATIVE_PROTOTYPE_BUILT'
            assert b['qualified_compiler_commit'] == '29ce89eda8ecfaf914f458db23f361bee2314cf7'
            assert b['compiler_sha256'] == '31d464eb02a3ae42ddbefdacad0a9aa78a09a291aee3d43021665340b2e474f9'
            assert b['qualified_compiler_source_count'] == 1138
            assert b['fallback_used'] is False and b['prototype_full_qualification_claimed'] is False
        else:
            assert b['status'] == 'NATIVE_CANDIDATE_BUILT'
            assert b['source_manifest'] == cls.source_map
            assert b['host_codegen_used'] is False and b['production_activated'] is False
        assert b['compiler_limits_changed'] is False
        receipt = b["native_compile_receipt"]
        assert receipt["status"] == "returned" and receipt["abi_status"] == 0
        assert receipt["source_unchanged"] is True
        assert receipt["forbidden_compiler_modules_loaded"] == []
        assert receipt["limits"]["output_capacity"] == LIMIT
        assert receipt["limits"]["workspace_bytes"] == LIMIT
        cls.image_path = Path(receipt["produced_image"])
        cls.image_raw = cls.image_path.read_bytes()
        assert sha256(cls.image_raw).hexdigest() == receipt["produced_sha256"]
        assert len(cls.image_raw) == receipt["produced_bytes"] == receipt["core_u32"]
        cls.source_path = Path(b['prototype_source']) if development else generator.SOURCE_PATH
        cls.source_raw = cls.source_path.read_bytes()
        assert cls.source_path.resolve() == generator.SOURCE_PATH.resolve()
        expected_source = b['prototype_source_sha256'] if development else b['manifest']['source_sha256']
        assert sha256(cls.source_raw).hexdigest() == expected_source == receipt['source_sha256']
        cls.producer = (NativeCoreLoanModuleObject(cls.image_raw, receipt['produced_sha256'])
                        if development else cls.selection)

    @classmethod
    def tearDownClass(cls):
        assert cls.image_path.read_bytes() == cls.image_raw
        assert cls.source_path.read_bytes() == cls.source_raw
        assert cls.build_path.read_bytes() == cls.build_raw
        for path, raw in cls.retained:
            assert path.read_bytes() == raw
        if cls.selection is not None:
            from tools.build_hia_json_preflight import current_sources
            assert current_sources() == cls.source_map
            cls.selection.check()

    def observe(self, packet, accepted, label="", producer=None):
        row = (self.producer if producer is None else producer).diagnostic(packet)
        OBSERVATIONS.append(dict(test=self.id(), label=label,
                                 **{key: value for key, value in row.items() if key != "object"}))
        self.assertTrue(row["source_unchanged"])
        if accepted:
            self.assertGreaterEqual(row["result"], 64, row)
            self.assertLessEqual(row["result"], LIMIT, row)
            self.assertEqual(row["reason"], 0, row)
            self.assertIsNotNone(row["object"], row)
            self.assertEqual(struct.unpack_from("<I", row["object"], 48)[0], ELF_FLAGS)
        else:
            self.assertEqual(row["result"], 0xffffffff, row)
            self.assertIsNone(row["object"], row)
            self.assertTrue(row["output_unchanged"], row)
        return row["object"]

    def test_generated_source_keeps_original_safety_kernel_and_limits(self):
        document = generator.document()
        self.assertEqual(render_assembly(document).encode(), self.source_raw)
        blocks = [b for f in document["functions"] for b in f["blocks"]]
        self.assertEqual((len(document["functions"]), len(blocks),
                          sum(len(b["ops"]) for b in blocks)), (120, 1448, 7643))
        self.assertLessEqual(len(document["functions"]), 128)
        self.assertLessEqual(len(blocks), 1536)
        self.assertEqual(original.MAX_INSTRUCTIONS, 8192)
        self.assertLessEqual(sum(len(b["ops"]) for b in blocks), 8192)
        self.assertLessEqual(max(len(b["params"]) for b in blocks), 16)
        old = {n.name: n for n in ast.parse(original.source_program()).body}
        new = {n.name: n for n in ast.parse(generator.source_program()).body}
        retained = ("parse_function", "parse_params", "parse_block", "args", "edge",
                    "instruction", "operation", "check_graph", "check_calls",
                    "loan_live", "loan_access", "loan_ancestor", "loan_operation",
                    "loan_produce", "loan_borrow", "loan_finish", "loan_call",
                    "loan_incoming", "loan_argument", "loan_transfer", "owner_free",
                    "owner_produce", "owner_consume", "owner_call_consume",
                    "owned_read_outputs", "owned_define_outputs", "owned_move_buffer",
                    "owned_allocate_libc", "owned_drop_libc", "owned_instruction",
                    "read_return_loans", "returned_loan", "returned_consume",
                    "call_loan", "return_results", "call_results")
        for name in retained:
            with self.subTest(function=name):
                self.assertEqual(ast.dump(new[name], include_attributes=False),
                                 ast.dump(old[name], include_attributes=False))

    def test_literal_slots_do_not_overlap_private_module_tables(self):
        self.assertEqual(generator.MBASE, 1010448)
        self.assertEqual(generator.WRAPPERS + 128 * 16, 1017872)
        self.assertLessEqual(generator.WRAPPERS + 128 * 16, original.LITERAL_VALUES)
        for slot, value in ((0,42), (130,42), (130,(1<<64)-1), (134,42)):
            with self.subTest(slot=slot, value=value):
                source = literal_slot_fixture(slot,value)
                obj = self.observe(module_packet("literal_fixture",source,
                    exports=[("run","run")]),True,"literal-slot")
                text,symbols,relocs = object_rows(obj)
                self.assertIn(typed_symbol("literal_fixture","run",[],1,0),
                              [s["name"] for s in symbols if s["info"] == 18 and s["section"] == 1])
                self.assertEqual(relocs,[])
        source = literal_import_fixture()
        obj = self.observe(module_packet("caller",source,
            [("remote","other","echo",[1],1,0)], [("run","run")]),True,"literal-import-slot")
        text,symbols,relocs = object_rows(obj)
        self.assertEqual(len(relocs),1)
        offset,info,addend = relocs[0]
        self.assertEqual((info & 0xffffffff,addend,text[offset-1]),(4,-4,232))
        self.assertEqual(symbols[info>>32]["name"],typed_symbol("other","echo",[1],1,0))

    def test_current_v9_inputs_cannot_expand_the_explicit_v8_object_profile(self):
        self.observe(module_packet("sample", identity().replace(
            b"hepta.hia.program.v8", b"hepta.hia.program.v9"),
            exports=[("identity", "identity")]), False, "v9-header")
        for operation in ("buffer.load.u64.le", "buffer.load.u64.be",
                          "buffer.store.u64.le", "buffer.store.u64.be"):
            if operation.startswith("buffer.load"):
                statement = "  result:u64 = " + operation + "(source,index)\n  ret(result)\n"
            else:
                statement = "  _ = " + operation + "(target,index,value)\n  ret(value)\n"
            source = assembly("word", "fn run(source:readbuf,target:mutbuf,index:usize,value:u64) -> (u64) effects(read,write,trap) entry(start)\n"
                              "block start(source:readbuf,target:mutbuf,index:usize,value:u64)\n"
                              + statement + "end\n")
            self.observe(module_packet("word", source, exports=[("run", "run")]),
                         False, operation)

    def test_every_scalar_boundary_and_exact_public_wrapper(self):
        for code, kind in SCALARS:
            with self.subTest(kind=kind):
                obj = self.observe(module_packet("sample", identity(kind=kind),
                                                exports=[("identity", "copy")]), True, kind)
                text, symbols, relocs = object_rows(obj)
                defined = [s for s in symbols if s["info"] == 18 and s["section"] == 1]
                self.assertEqual(len(defined), 1)
                s = defined[0]
                self.assertEqual(s["name"], typed_symbol("sample", "copy", [code], code, 0))
                self.assertEqual(s["size"], 13)
                wrapper = text[s["value"]:s["value"] + s["size"]]
                self.assertEqual(wrapper[:5], bytes.fromhex("554889e5e8"))
                self.assertEqual(wrapper[9:], bytes.fromhex("c931c0c3"))
                target = s["value"] + 9 + struct.unpack_from("<i", wrapper, 5)[0]
                self.assertGreaterEqual(target, 0)
                self.assertLess(target, s["value"])
                self.assertEqual(relocs, [])
        self.observe(module_packet("sample", constant(), exports=[("run", "run")]), True, "zero-arg scalar")

    def test_void_result_and_actual_external_call_relocation(self):
        src = assembly("consumer", 'fn run() -> () effects() entry(start)\n'
                       'block start()\n  _ = call() {"function":"remote"}\n  ret()\nend\n')
        obj = self.observe(module_packet("consumer", src,
                          [("remote", "provider", "noop", [], 0, 0)], [("run", "run")]), True)
        text, symbols, relocs = object_rows(obj)
        self.assertEqual(len(relocs), 1)
        at, info, addend = relocs[0]
        self.assertEqual((info & 0xffffffff, addend), (4, -4))
        self.assertEqual(text[at - 1], 0xe8)
        self.assertEqual(symbols[info >> 32]["name"], typed_symbol("provider", "noop", [], 0, 0))
        self.assertEqual(symbols[info >> 32]["section"], 0)
        self.assertIn(typed_symbol("consumer", "run", [], 0, 0), [s["name"] for s in symbols])
        self.observe(module_packet("consumer", assembly("consumer",
                     "fn noop() -> () effects() entry(start)\nblock start()\n  ret()\nend\n"),
                     exports=[("noop", "noop")]), True, "zero-arg void")

    def test_cfg_internal_owner_and_borrowed_cross_module_calls(self):
        src = assembly("consumer", '''fn run(src:readbuf,dst:mutbuf,condition:bool) -> (u64) effects(alloc,read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,condition:bool)
  branch condition yes(src,dst) no(src,dst)
block yes(source:readbuf,target:mutbuf)
  size:usize = buffer.len(source)
  owner:buffer = buffer.new(size)
  temporary:mutbuf = borrow.mut(owner)
  index:usize = const() {"value":0}
  first:u64 = call(source,temporary,index) {"function":"remote"}
  zero:u8 = const() {"value":0}
  _ = buffer.fill(temporary,zero)
  _ = loan.end(temporary)
  _ = owner.drop(owner)
  value:u64 = call(source,target,index) {"function":"remote"}
  ret(value)
block no(unused_source:readbuf,unused_target:mutbuf)
  empty:u64 = const() {"value":0}
  ret(empty)
end
''')
        obj = self.observe(module_packet("consumer", src,
                          [("remote", "provider", "copy", [6, 7, 2], 1, 14)],
                          [("run", "run")]), True)
        text, symbols, relocs = object_rows(obj)
        self.assertEqual(len(relocs), 2)
        expected = typed_symbol("provider", "copy", [6, 7, 2], 1, 14)
        self.assertEqual([s["name"] for s in symbols if s["info"] == 18 and s["section"] == 0], [expected])
        for at, info, addend in relocs:
            self.assertEqual((info & 0xffffffff, addend), (4, -4))
            self.assertEqual(text[at - 1], 0xe8)
            self.assertEqual(symbols[info >> 32]["name"], expected)
        self.assertGreaterEqual(text.count(b"\x0f\x05"), 2)
        self.assertNotIn(b"calloc", obj)
        self.assertNotIn(b"free\x00", obj)

    def test_malformed_wire_refuses_atomically(self):
        wire = module_packet("sample", constant(), exports=[("run", "run")])
        mutations = [("empty", b""), ("short header", wire[:63]),
                     ("truncated", wire[:-1]), ("trailing", wire + b"\x00")]
        mutations += [(name, word(wire, at, value)) for name, at, value in [
            ("magic", 0, 0), ("version", 8, 2), ("empty module", 16, 0),
            ("module bound", 16, 129), ("import count", 24, 129),
            ("no exports", 32, 0), ("export count", 32, 129),
            ("zero source", 40, 0), ("source bound", 40, LIMIT + 1),
            ("reserved zero", 48, 1), ("reserved one", 56, 1)]]
        for name, wire in mutations:
            with self.subTest(case=name):
                self.observe(wire, False, name)

    def test_forbidden_boundary_types_and_unused_declaration_slots(self):
        src = assembly("sample", 'fn run(x:u64) -> (u64) effects() entry(start)\n'
                       'block start(x:u64)\n  value:u64 = call(x) {"function":"remote"}\n'
                       '  ret(value)\nend\n')
        wire = module_packet("sample", src, [("remote", "provider", "copy", [1], 1, 0)],
                             [("run", "run")])
        at = 64 + len("sample")
        mutations = [(name, word(wire, at + relative, value)) for name, relative, value in [
            ("owned param", 40, 8), ("chain param", 40, 9), ("unit param", 40, 16),
            ("read result", 32, 6), ("mutable result", 32, 7), ("owned result", 32, 8),
            ("chain result", 32, 9), ("unit result", 32, 16), ("effect bit", 168, 16),
            ("arity seventeen", 24, 17), ("unused type slot", 48, 1)]]
        mutations.append(("self import", module_packet("sample", src,
                          [("remote", "sample", "copy", [1], 1, 0)], [("run", "run")])))
        for name, invalid in mutations:
            with self.subTest(case=name):
                self.observe(invalid, False, name)

    def test_argument_result_effect_and_arity_checks_use_original_calls(self):
        src = assembly("sample", 'fn run(x:u64) -> (u64) effects() entry(start)\n'
                       'block start(x:u64)\n  value:u64 = call(x) {"function":"remote"}\n'
                       '  ret(value)\nend\n')
        for name, parameters, result, effects, accepted in [
            ("matching", [1], 1, 0, True), ("argument", [3], 1, 0, False),
            ("result", [1], 3, 0, False), ("effects", [1], 1, 8, False),
            ("missing argument", [1, 1], 1, 0, False), ("extra argument", [], 1, 0, False),
            ("missing result", [1], 0, 0, False)]:
            with self.subTest(case=name):
                self.observe(module_packet("sample", src,
                             [("remote", "provider", "copy", parameters, result, effects)],
                             [("run", "run")]), accepted, name)

    def test_original_owner_drop_and_mutable_alias_obligations(self):
        missing_drop = assembly("sample", '''fn run() -> (u64) effects(alloc,trap) entry(start)
block start()
  size:usize = const() {"value":1}
  owner:buffer = buffer.new(size)
  result:u64 = const() {"value":0}
  ret(result)
end
''')
        self.observe(module_packet("sample", missing_drop, exports=[("run", "run")]), False, "missing owner drop")
        for loan, code, effects, accepted in [("mutbuf", 7, "read,write,trap", False),
                                               ("readbuf", 6, "read", True)]:
            src = assembly("sample", "fn run(view:" + loan + ") -> () effects(" + effects + ") entry(start)\n"
                           "block start(view:" + loan + ")\n"
                           '  _ = call(view,view) {"function":"remote"}\n  ret()\nend\n')
            self.observe(module_packet("sample", src,
                         [("remote", "provider", "both", [code, code], 0, 14 if code == 7 else 2)],
                         [("run", "run")]), accepted, loan + " repeated alias")

    def test_owned_result_parameter_and_chain_cannot_cross_boundary(self):
        cases = [
            ("owned parameter", assembly("sample", "fn run(owner:buffer) -> () effects(alloc,trap) entry(start)\n"
             "block start(owner:buffer)\n  _ = owner.drop(owner)\n  ret()\nend\n")),
            ("owned result", assembly("sample", 'fn run() -> (buffer) effects(alloc,trap) entry(start)\n'
             'block start()\n  size:usize = const() {"value":1}\n  owner:buffer = buffer.new(size)\n'
             '  ret(owner)\nend\n')),
            ("chain", assembly("sample", "fn run(owner:chain) -> () effects(alloc,read,write,trap) entry(start)\n"
             "block start(owner:chain)\n  _ = owner.drop(owner)\n  ret()\nend\n")),
        ]
        for name, src in cases:
            with self.subTest(case=name):
                self.observe(module_packet("sample", src, exports=[("run", "run")]), False, name)

    def test_module_name_and_export_import_identity_are_unambiguous(self):
        cases = [
            ("module label", module_packet("wrong", constant(), exports=[("run", "run")])),
            ("missing export", module_packet("sample", constant(), exports=[("missing", "run")])),
            ("one body exported twice", module_packet("sample", constant(), exports=[("run", "a"), ("run", "b")])),
            ("duplicate import alias", module_packet("sample", constant(),
             [("remote", "one", "f", [], 0, 0), ("remote", "two", "f", [], 0, 0)], [("run", "run")])),
            ("import local collision", module_packet("sample", constant(),
             [("run", "one", "f", [], 0, 0)], [("run", "run")])),
        ]
        for name, wire in cases:
            with self.subTest(case=name):
                self.observe(wire, False, name)

    def test_typed_symbol_exact_bound_for_exports_and_imports(self):
        length = 128 - len(typed_symbol("m", "x", [], 1, 0)) + 1
        name = "x" * length
        self.assertEqual(len(typed_symbol("m", name, [], 1, 0)), 128)
        obj = self.observe(module_packet("m", constant("m"), exports=[("run", name)]), True, "export 128")
        self.assertIn(typed_symbol("m", name, [], 1, 0), [s["name"] for s in object_rows(obj)[1]])
        self.observe(module_packet("m", constant("m"), exports=[("run", name + "x")]), False, "export 129")
        self.observe(module_packet("m", constant("m"),
                     [("remote", "p", name, [], 1, 0)], [("run", "run")]), True, "import 128")
        self.observe(module_packet("m", constant("m"),
                     [("remote", "p", name + "x", [], 1, 0)], [("run", "run")]), False, "import 129")

    def test_sixteen_parameters_and_old_exports_are_separate_profiles(self):
        for count, accepted in [(16, True), (17, False)]:
            parameters = ",".join("x" + str(i) + ":u64" for i in range(count))
            src = assembly("sample", "fn run(" + parameters + ") -> (u64) effects() entry(start)\n"
                           "block start(" + parameters + ")\n  ret(x0)\nend\n")
            self.observe(module_packet("sample", src, exports=[("run", "run")]), accepted, str(count))
        src = constant().replace(b"sample\n", b"sample\nexports(run)\n", 1)
        self.observe(module_packet("sample", src, exports=[("run", "run")]), False, "old exports")

    def test_original_byte_capacity_guards_preserve_all_output_bytes(self):
        wire = module_packet('sample', constant(), exports=[('run', 'run')])
        native = self.producer.native if isinstance(self.producer, ObjectImageSelection) else self.producer
        cases = [(64, LIMIT, wire, 0xfffffffe), (64, LIMIT - 1, wire, 0xfffffffe),
                 (LIMIT + 1, LIMIT, wire, 0xfffffffe),
                 (64, LIMIT, wire + bytes(LIMIT + 1 - len(wire)), 0xffffffff)]
        for output_size, workspace_size, packet, expected in cases:
            with self.subTest(output=output_size, workspace=workspace_size, source=len(packet)):
                source = ctypes.create_string_buffer(packet, len(packet))
                sentinel = b'\xa5' * output_size
                output = ctypes.create_string_buffer(sentinel, output_size)
                workspace = ctypes.create_string_buffer(b'\x5a' * workspace_size, workspace_size)
                result = native._entry(source, len(packet), output, output_size, workspace, workspace_size)
                self.assertEqual(result, expected)
                self.assertEqual(source.raw, packet)
                self.assertEqual(output.raw, sentinel)
                if workspace_size < LIMIT:
                    self.assertEqual(workspace.raw, b'\x5a' * workspace_size)
                OBSERVATIONS.append({'test': self.id(), 'label': 'raw capacity guard',
                                     'result': result, 'source_unchanged': True, 'output_unchanged': True,
                                     'input_bytes': len(packet), 'input_sha256': sha256(packet).hexdigest(),
                                     'output_capacity': output_size, 'workspace_capacity': workspace_size})

    def test_strict_manifest_source_image_custody_and_warm_cache_drift(self):
        with tempfile.TemporaryDirectory(prefix='hia-core-loan-object-custody-') as temporary:
            root = Path(temporary)
            source = root / 'source.hepta'; source.write_bytes(self.source_raw)
            image = root / 'image.bin'; image.write_bytes(self.image_raw)
            manifest = root / 'manifest.json'
            compiler_hash = self.build.get('compiler_sha256', self.build.get('manifest', {}).get('compiler_sha256'))
            good = {'schema': SCHEMA, 'source_sha256': sha256(self.source_raw).hexdigest(),
                    'image_path': 'image.bin', 'image_sha256': sha256(self.image_raw).hexdigest(),
                    'compiler_sha256': compiler_hash}
            def publish(value):
                raw = json.dumps(value, sort_keys=True).encode()
                manifest.write_bytes(raw)
                return sha256(raw).hexdigest()
            digest = publish(good)
            with patch.object(native_module, 'SOURCE', source):
                selected = ObjectImageSelection(str(manifest), digest)
                self.observe(module_packet('sample', constant(), exports=[('run', 'run')]),
                             True, 'strict selected capsule actual call', selected)
                with self.assertRaises(ValueError):
                    ObjectImageSelection(str(manifest), '0' * 64)
                for field, value in [('schema', 'wrong'), ('source_sha256', '0' * 64),
                                     ('image_sha256', '0' * 64), ('compiler_sha256', 'not-a-digest'),
                                     ('image_path', '../image.bin'), ('image_path', True), ('unknown', 0)]:
                    bad = dict(good); bad[field] = value
                    with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                        ObjectImageSelection(str(manifest), publish(bad))
                duplicate = json.dumps(good)[:-1] + ',"schema":' + json.dumps(SCHEMA) + '}'
                manifest.write_text(duplicate)
                with self.assertRaises(ValueError):
                    ObjectImageSelection(str(manifest), sha256(manifest.read_bytes()).hexdigest())
                digest = publish(good)
                selected = ObjectImageSelection(str(manifest), digest)
                source.write_bytes(self.source_raw + b'\n')
                with self.assertRaises(ValueError): selected.check()
                with self.assertRaises(ValueError): ObjectImageSelection(str(manifest), digest)
                source.write_bytes(self.source_raw)
                selected = ObjectImageSelection(str(manifest), digest)
                image.write_bytes(bytes([self.image_raw[0] ^ 1]) + self.image_raw[1:])
                with self.assertRaises(ValueError): selected.check()
                with self.assertRaises(ValueError): ObjectImageSelection(str(manifest), digest)


if __name__ == "__main__":
    unittest.main(verbosity=2)
