"""Real HIA object/link execution and strict typed-boundary rejection tests.

Malformed objects are private negative fixtures and are never executed.
Production fixtures require a matching complete-source cold report; explicit
development mode records its qualified compiler without claiming a new cold run.
"""
from __future__ import annotations
import ast
import copy
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import _parse_assembly_document, render_assembly
from hepta.hia_program import verify_program
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_core_loan_module_object_native import (
    NativeCoreLoanModuleObject, ObjectImageSelection, module_packet, typed_symbol,
)
from hepta.hia_core_loan_module_linker_native import (
    NativeCoreLoanModuleLinker, LinkerImageSelection, link_packet, linked_descriptor,
    SCHEMA, WORKSPACE_BYTES, OUTPUT_LIMIT,
)
from hepta import hia_core_loan_module_linker_native as native_module
from tools import generate_hia_core_loan_module_linker as generator
from tools import generate_hia_core_loan_module_object as object_generator
from tools import generate_hia_elf_linker as legacy
from tools import generate_hia_selfhost as original
from tools.hia_selfhost_limits import MODULE_MAX_INSTRUCTIONS

OBSERVATIONS = []
NATIVE_BUILD_OPTIONS = {}
EXECUTIONS = []
INVALID, NO_SPACE = 0xffffffff, 0xfffffffe
SCALARS = ((1, "u64"), (2, "usize"), (3, "u32"), (4, "u8"), (5, "bool"),
           (10, "u16"), (11, "i64"), (12, "isize"), (13, "i32"),
           (14, "i8"), (15, "i16"))

def assembly(module, body):
    return ("hia-asm.v1 hepta.hia.program.v8 " + module + "\n" + body.rstrip("\n") + "\n").encode("ascii")

PROVIDER = assembly("provider", '''fn copy_value(src:readbuf,dst:mutbuf,index:usize) -> (u64) effects(read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,index:usize)
  value:u8 = buffer.load(src,index)
  _ = buffer.store(dst,index,value)
  result:u64 = int.cast(value) {"mode":"wrap"}
  ret(result)
end
''')
CONSUMER = assembly("consumer", '''fn run(src:readbuf,dst:mutbuf) -> (u64) effects(alloc,read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf)
  size:usize = buffer.len(src)
  owner:buffer = buffer.new(size)
  temporary:mutbuf = borrow.mut(owner)
  index:usize = const() {"value":0}
  first:u64 = call(src,temporary,index) {"function":"remote_copy"}
  zero:u8 = const() {"value":0}
  _ = buffer.fill(temporary,zero)
  _ = loan.end(temporary)
  _ = owner.drop(owner)
  result:u64 = call(src,dst,index) {"function":"remote_copy"}
  ret(result)
end
''')
FILTER = assembly("filter", '''fn run(src:readbuf,dst:mutbuf,scratch:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,scratch:mutbuf)
  size:usize = buffer.len(src)
  capacity:usize = buffer.len(dst)
  fits:bool = compare.le(size,capacity)
  branch fits setup(src,dst,size) short()
block setup(setup_input:readbuf,setup_output:mutbuf,setup_size:usize)
  zero:usize = const() {"value":0}
  jump loop(setup_input,setup_output,setup_size,zero)
block loop(loop_input:readbuf,loop_output:mutbuf,loop_size:usize,loop_index:usize)
  more:bool = compare.lt(loop_index,loop_size)
  branch more copy(loop_input,loop_output,loop_size,loop_index) done(loop_size)
block copy(copy_input:readbuf,copy_output:mutbuf,copy_size:usize,copy_index:usize)
  value:u64 = call(copy_input,copy_output,copy_index) {"function":"remote_copy"}
  one:usize = const() {"value":1}
  next:usize = int.add.wrap(copy_index,one)
  jump loop(copy_input,copy_output,copy_size,next)
block done(done_size:usize)
  result:u32 = int.cast(done_size) {"mode":"wrap"}
  ret(result)
block short()
  short_result:u32 = const() {"value":4294967294}
  ret(short_result)
end
''')

def replace_bytes(raw, offset, replacement):
    changed = bytearray(raw)
    changed[offset:offset + len(replacement)] = replacement
    return bytes(changed)

def word(raw, offset, value, form="<Q"):
    return replace_bytes(raw, offset, struct.pack(form, value))

def object_rows(raw):
    """Inspect private test fixtures only; this is not product admission."""
    shoff = struct.unpack_from("<Q", raw, 40)[0]
    count = struct.unpack_from("<H", raw, 60)[0]
    sections = [struct.unpack_from("<II4QII2Q", raw, shoff + i * 64) for i in range(count)]
    text, symtab, strings, rela = (sections[i] for i in (1, 2, 3, 6))
    symbols = []
    for i in range(symtab[5] // 24):
        at = symtab[4] + i * 24
        name, info, other, section, value, size = struct.unpack_from("<IBBHQQ", raw, at)
        start = strings[4] + name
        label = raw[start:raw.index(0, start)]
        symbols.append(dict(at=at, name_at=start, name=label, info=info, other=other,
                            section=section, value=value, size=size))
    return dict(shoff=shoff, sections=sections, text=text, symbols=symbols, rela=rela)

def public(raw):
    return next(s for s in object_rows(raw)["symbols"] if s["info"] == 18 and s["section"] == 1)

def imported(raw):
    return next(s for s in object_rows(raw)["symbols"] if s["info"] == 18 and s["section"] == 0)

class CoreLoanModuleLinkerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = tempfile.TemporaryDirectory(prefix="hepta-core-loan-link-tests-")
        cls.retained = []
        cls.objects = {}
        cls.sources = {}
        development = os.environ.get("HEPTA_CORE_LOAN_LINKER_DEVELOPMENT")
        cold = os.environ.get("HEPTA_HIA_CORE_LOAN_LINKER_COLD_REPORT")
        fixture = os.environ.get("HEPTA_HIA_CORE_LOAN_LINKER_FIXTURE_EVIDENCE")
        if development:
            if cold or fixture:
                raise RuntimeError("Development and complete-source cold modes are exclusive")
            path = Path(development)
            raw = path.read_bytes()
            cls.retained.append((path, raw))
            evidence = json.loads(raw)
            assert evidence["status"] == "EXPLICIT_EXTERNAL_PROTOTYPE_DEVELOPMENT"
            assert evidence["compiler_commit"] == "29ce89eda8ecfaf914f458db23f361bee2314cf7"
            assert evidence["compiler_sha256"] == "31d464eb02a3ae42ddbefdacad0a9aa78a09a291aee3d43021665340b2e474f9"
            assert evidence["full_cold_qualification"] is False
            cls.compiler_hash = evidence["compiler_sha256"]
            for name, factory, source in (
                    ("producer", NativeCoreLoanModuleObject, object_generator.SOURCE_PATH),
                    ("linker", NativeCoreLoanModuleLinker, generator.SOURCE_PATH)):
                item = evidence[name]
                image_path = Path(item["image_path"])
                image = image_path.read_bytes()
                source_raw = source.read_bytes()
                assert sha256(image).hexdigest() == item["image_sha256"]
                assert sha256(source_raw).hexdigest() == item["source_sha256"]
                receipt = item["native_compile_receipt"]
                assert receipt["status"] == "returned" and receipt["abi_status"] == 0
                assert receipt["source_unchanged"] is True
                assert receipt["forbidden_compiler_modules_loaded"] == []
                assert receipt["limits"]["output_capacity"] == 1048576
                assert receipt["limits"]["workspace_bytes"] == 1048576
                assert receipt["limits"]["stack_bytes"] == 8388608
                assert receipt["limits"]["cpu_seconds"] == 10
                assert receipt["source_sha256"] == item["source_sha256"]
                assert receipt["artifact_sha256"] == cls.compiler_hash
                assert len(image) == receipt["core_u32"]
                cls.retained.extend(((image_path, image), (source, source_raw)))
                setattr(cls, name, factory(image, item["image_sha256"]))
                if name == "linker":
                    cls.image_raw, cls.source_raw = image, source_raw
            cls.selections = ()
            cls.mode = evidence["status"]
        else:
            if not cold or not fixture:
                raise RuntimeError("Matching complete-source cold and fresh linker fixture evidence required")
            from tools.build_hia_core_loan_module_object import build as build_object
            from tools.build_hia_core_loan_module_linker import build as build_linker
            from tools.build_hia_json_preflight import admit_cold_build
            folder = Path(fixture).absolute()
            if folder.exists() or folder.is_symlink() or folder.parent.resolve() != folder.parent:
                raise RuntimeError("A fresh ordinary linker fixture directory is required")
            cold_path = Path(cold).absolute()
            cold_raw = cold_path.read_bytes()
            nested_path = Path(json.loads(cold_raw)["nested_report"])
            nested_raw = nested_path.read_bytes()
            compiler = Path(json.loads(nested_raw)["generations"][-1]["produced_image"])
            compiler_raw = compiler.read_bytes()
            cls.source_map = admit_cold_build(compiler_raw, cold_raw)
            cls.compiler_hash = sha256(compiler_raw).hexdigest()
            folder.mkdir(mode=0o700)
            opath = build_object(folder / "object", compiler, cold_path, **NATIVE_BUILD_OPTIONS)
            lpath = build_linker(folder / "linker", compiler, cold_path, **NATIVE_BUILD_OPTIONS)
            cls.producer = ObjectImageSelection(str(opath), sha256(opath.read_bytes()).hexdigest())
            cls.linker = LinkerImageSelection(str(lpath), sha256(lpath.read_bytes()).hexdigest())
            cls.selections = (cls.producer, cls.linker)
            cls.image_raw = Path(dict(cls.linker.identity)["image_path"]).read_bytes()
            cls.source_raw = generator.SOURCE_PATH.read_bytes()
            cls.retained.extend(((cold_path, cold_raw), (nested_path, nested_raw), (compiler, compiler_raw)))
            cls.mode = "MATCHING_COMPLETE_SOURCE_COLD"
        cls.provider = cls.make_object("provider", PROVIDER, exports=[("copy_value", "copy")])
        imports = [("remote_copy", "provider", "copy", (6, 7, 2), 1, 14)]
        cls.consumer = cls.make_object("consumer", CONSUMER, imports, [("run", "run")])
        cls.filter = cls.make_object("filter", FILTER, imports, [("run", "run")])
        cls.entry = typed_symbol("consumer", "run", (6, 7), 1, 15)
        cls.filter_entry = typed_symbol("filter", "run", (6, 7, 7), 3, 14)

    @classmethod
    def tearDownClass(cls):
        for path, raw in cls.retained:
            assert path.read_bytes() == raw, str(path)
        for selection in cls.selections:
            selection.check()
        if cls.selections:
            from tools.build_hia_json_preflight import current_sources
            assert current_sources() == cls.source_map
        cls.folder.cleanup()

    @classmethod
    def make_object(cls, module, source, imports=(), exports=()):
        packet = module_packet(module, source, imports, exports)
        row = cls.producer.diagnostic(packet)
        OBSERVATIONS.append(dict(stage="producer", module=module,
                                 **{k: v for k, v in row.items() if k != "object"}))
        if row["object"] is None:
            raise AssertionError(row)
        cls.sources[module] = (source, tuple(imports), tuple(exports))
        cls.objects[module] = row["object"]
        return row["object"]

    def closed_core(self, modules):
        """Verify original complete Core before executing accepted fixtures."""
        functions = []
        exports = {}
        for module in modules:
            for local, external in self.sources[module][2]:
                exports[module, external] = module + "_" + local
        for module in modules:
            source, imports, _ = self.sources[module]
            document = copy.deepcopy(_parse_assembly_document(source))
            names = {f["name"]: module + "_" + f["name"] for f in document["functions"]}
            names.update({alias: exports[target, name] for alias, target, name, *_ in imports})
            for function in document["functions"]:
                function["name"] = names[function["name"]]
                for block in function["blocks"]:
                    for op in block["ops"]:
                        if op["op"] == "call":
                            op["attrs"]["function"] = names[op["attrs"]["function"]]
                functions.append(function)
        verified = verify_program(dict(schema="hepta.hia.program.v8", module="linker_fixture", functions=functions))
        return verified.sha256

    def observe(self, objects=None, entry=None, *, packet=None, mode="callable", result=None, **caps):
        if packet is None:
            packet = link_packet(objects or (self.provider, self.consumer), entry or self.entry, mode=mode)
        row = self.linker.diagnostic(packet, **caps)
        OBSERVATIONS.append(dict(stage="linker", test=self.id(),
                                 **{k: v for k, v in row.items() if k != "payload"}))
        self.assertTrue(row["source_unchanged"])
        if result is None:
            self.assertGreaterEqual(row["result"], 512, row)
            self.assertLessEqual(row["result"], OUTPUT_LIMIT, row)
            self.assertIsNotNone(row["payload"], row)
        else:
            self.assertEqual(row["result"], result, row)
            self.assertTrue(row["output_unchanged"], row)
            self.assertIsNone(row["payload"])
        return row

    def callable(self, payload):
        descriptor = linked_descriptor(payload, mode="callable")
        image = payload[:descriptor["image_bytes"]]
        loaded = NativeHiaJsonImage(image, sha256(image).hexdigest())
        base = ctypes.cast(loaded._entry, ctypes.c_void_p).value
        call = ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_void_p, ctypes.c_void_p)(base + descriptor["entry_offset"])
        return loaded, call, descriptor

    def executable(self, payload, label):
        descriptor = linked_descriptor(payload, mode="stdio")
        path = Path(self.folder.name) / label
        path.write_bytes(payload[:descriptor["image_bytes"]])
        path.chmod(0o700)
        return path


    def test_generated_source_preserves_compiler_and_original_linker(self):
        document = generator.document()
        self.assertEqual(render_assembly(document).encode(), self.source_raw)
        blocks = [b for f in document["functions"] for b in f["blocks"]]
        self.assertEqual((len(document["functions"]), len(blocks),
                          sum(len(b["ops"]) for b in blocks)), (32, 588, 2704))
        self.assertEqual(MODULE_MAX_INSTRUCTIONS, 8192)
        self.assertLessEqual(max(len(b["params"]) for b in blocks), 16)
        self.assertEqual((native_module.WIRE_LIMIT, native_module.OUTPUT_LIMIT, native_module.WORKSPACE_BYTES),
                         (legacy.WIRE_LIMIT, legacy.OUTPUT_LIMIT, legacy.WORKSPACE_BYTES))
        old = {n.name: n for n in ast.parse(legacy.SOURCE.replace("MAGIC", str(legacy.MAGIC))).body}
        new = {n.name: n for n in ast.parse(generator.source_program()).body}
        for name in ("symbols", "common_storage", "global_find", "relocations", "string_size",
                     "property_note", "aligned", "within", "uint",
                     "get", "put", "write", "copy_bytes"):
            with self.subTest(function=name):
                self.assertEqual(ast.dump(old[name], include_attributes=False),
                                 ast.dump(new[name], include_attributes=False))

    def test_callable_owner_across_two_real_modules(self):
        core_hash = self.closed_core(("provider", "consumer"))
        payload = self.observe()["payload"]
        loaded, call, desc = self.callable(payload)
        self.assertEqual((desc["parameters"], desc["result"], desc["effects"]), ((6, 7), 1, 15))
        self.assertFalse(desc["storage_authority_established"])
        self.assertEqual(payload[232:234], b"\x0f\x0b")
        for value in range(256):
            inp = ctypes.create_string_buffer(bytes([value]) + b"abcdefgh")
            out = ctypes.create_string_buffer(b"\xa5" * 9)
            slots = (ctypes.c_uint64 * 4)(ctypes.addressof(inp), 9, ctypes.addressof(out), 9)
            result = (ctypes.c_uint64 * 2)(0xdeadbeef, 0xa5a5a5a5)
            self.assertEqual(call(slots, result), 0)
            self.assertEqual(tuple(result), (value, 0xa5a5a5a5))
            self.assertEqual(inp.raw[:9], bytes([value]) + b"abcdefgh")
            self.assertEqual(out.raw[:9], bytes([value]) + b"\xa5" * 8)
        EXECUTIONS.append(dict(test=self.id(), calls=256, core_sha256=core_hash,
                               image_sha256=sha256(payload[:desc["image_bytes"]]).hexdigest()))
        self.observe(objects=(self.consumer, self.provider))


    def test_every_scalar_signed_bool_and_void_boundary(self):
        for code, kind in SCALARS:
            module = "scalar" + str(code)
            source = assembly(module, "fn identity(x:" + kind + ") -> (" + kind
                              + ") effects() entry(start)\nblock start(x:" + kind + ")\n  ret(x)\nend\n")
            obj = self.make_object(module, source, exports=[("identity", "identity")])
            caller = "caller" + str(code)
            source = assembly(caller, "fn run(x:" + kind + ") -> (" + kind + ") effects() entry(start)\n"
                              "block start(x:" + kind + ")\n  y:" + kind
                              + ' = call(x) {"function":"remote"}\n  ret(y)\nend\n')
            consumer = self.make_object(caller, source,
                                       [("remote", module, "identity", (code,), code, 0)], [("run", "run")])
            core_hash = self.closed_core((module, caller))
            row = self.observe((obj, consumer), typed_symbol(caller, "run", (code,), code, 0))
            loaded, call, descriptor = self.callable(row["payload"])
            bits = {1:64,2:64,3:32,4:8,5:1,10:16,11:64,12:64,13:32,14:8,15:16}[code]
            values = (0, 1, (1 << bits) - 1)
            for value in values:
                slots = (ctypes.c_uint64 * 2)(value, 0xa5a5a5a5)
                result = (ctypes.c_uint64 * 2)(0xdeadbeef, 0xa5a5a5a5)
                self.assertEqual(call(slots, result), 0)
                self.assertEqual(result[0] & ((1 << bits) - 1), value)
                self.assertEqual(result[1], 0xa5a5a5a5)
                self.assertEqual(tuple(slots), (value, 0xa5a5a5a5))
            EXECUTIONS.append(dict(test=self.id(), scalar=kind, calls=len(values), core_sha256=core_hash))
        noop = self.make_object("noop", assembly("noop",
            "fn noop() -> () effects() entry(start)\nblock start()\n  ret()\nend\n"), exports=[("noop","noop")])
        caller = self.make_object("voidcaller", assembly("voidcaller",
            'fn run() -> () effects() entry(start)\nblock start()\n  _ = call() {"function":"remote"}\n  ret()\nend\n'),
            [("remote","noop","noop",(),0,0)], [("run","run")])
        self.closed_core(("noop","voidcaller"))
        row = self.observe((noop,caller), typed_symbol("voidcaller","run",(),0,0))
        loaded, call, desc = self.callable(row["payload"])
        slots = (ctypes.c_uint64 * 2)(0,0)
        result = (ctypes.c_uint64 * 2)(0xa5a5a5a5,0xa5a5a5a5)
        self.assertEqual(call(slots,result),0)
        self.assertEqual(tuple(result),(0xa5a5a5a5,0xa5a5a5a5))
        EXECUTIONS.append(dict(test=self.id(),scalar="void",calls=1))


    def test_all_sixteen_slots_and_sixty_four_modules(self):
        params = ",".join("x"+str(i)+":u64" for i in range(16))
        src = assembly("sixteen", "fn pick("+params+") -> (u64) effects() entry(start)\nblock start("
                       +params+")\n  ret(x15)\nend\n")
        obj = self.make_object("sixteen",src,exports=[("pick","pick")])
        self.closed_core(("sixteen",))
        row = self.observe((obj,),typed_symbol("sixteen","pick",(1,)*16,1,0))
        loaded, call, _ = self.callable(row["payload"])
        slots = (ctypes.c_uint64 * 32)(*[v for i in range(16) for v in (i*17,0xa5a5a5a5)])
        result = (ctypes.c_uint64 * 2)(0,0xa5a5a5a5)
        self.assertEqual(call(slots,result),0)
        self.assertEqual(tuple(result),(255,0xa5a5a5a5))
        parts=[]
        for i in range(64):
            module="m"+str(i)
            src=assembly(module,'fn run() -> (u64) effects() entry(start)\nblock start()\n'
                         '  value:u64 = const() {"value":'+str(i)+'}\n  ret(value)\nend\n')
            parts.append(self.make_object(module,src,exports=[("run","run")]))
        self.closed_core(tuple("m"+str(i) for i in range(64)))
        row=self.observe(parts,typed_symbol("m63","run",(),1,0))
        loaded, call, desc=self.callable(row["payload"])
        result=(ctypes.c_uint64*2)(0,0xa5a5a5a5)
        self.assertEqual(call(slots,result),0)
        self.assertEqual(tuple(result),(63,0xa5a5a5a5))
        self.assertEqual(desc["object_index"],63)
        self.observe(packet=link_packet(parts+[parts[0]],typed_symbol("m63","run",(),1,0)),result=INVALID)
        EXECUTIONS.append(dict(test=self.id(),calls=2,modules=64))


    def test_stdio_three_slot_abi_binary_maximum_and_process_codes(self):
        core_hash=self.closed_core(("provider","filter"))
        row=self.observe((self.provider,self.filter),self.filter_entry,mode="stdio")
        executable=self.executable(row["payload"],"copy-filter")
        for data in (b"",b"\0",b"hello\n",bytes(range(256)),bytes(range(256))*256,bytes(range(256))*4096):
            result=subprocess.run([str(executable)],input=data,capture_output=True,timeout=10)
            self.assertEqual((result.returncode,result.stdout,result.stderr),(0,data,b""))
            EXECUTIONS.append(dict(test=self.id(),input_bytes=len(data),returncode=result.returncode,
                                   stdout_sha256=sha256(result.stdout).hexdigest(),core_sha256=core_hash))
        for args,data,expected in ((["extra"],b"",64),([],b"x"*1048577,3)):
            result=subprocess.run([str(executable),*args],input=data,capture_output=True,timeout=10)
            self.assertEqual((result.returncode,result.stdout,result.stderr),(expected,b"",b""))
            EXECUTIONS.append(dict(test=self.id(),input_bytes=len(data),returncode=result.returncode))
        for value,expected in ((0xffffffff,2),(0xfffffffe,3),(1048577,3),(0,0)):
            module="status"+str(expected)+str(value)
            src=assembly(module,'fn run(src:readbuf,dst:mutbuf,scratch:mutbuf) -> (u32) effects() entry(start)\n'
                'block start(src:readbuf,dst:mutbuf,scratch:mutbuf)\n  value:u32 = const() {"value":'
                +str(value)+'}\n  ret(value)\nend\n')
            obj=self.make_object(module,src,exports=[("run","run")])
            self.closed_core((module,))
            row=self.observe((obj,),typed_symbol(module,"run",(6,7,7),3,0),mode="stdio")
            path=self.executable(row["payload"],module)
            result=subprocess.run([str(path)],input=b"",capture_output=True,timeout=10)
            self.assertEqual((result.returncode,result.stdout,result.stderr),(expected,b"",b""))
            EXECUTIONS.append(dict(test=self.id(),entry_result=value,returncode=result.returncode))

    def test_stdio_io_errors_do_not_publish_output(self):
        self.closed_core(("provider","filter"))
        row=self.observe((self.provider,self.filter),self.filter_entry,mode="stdio")
        path=self.executable(row["payload"],"io-filter")
        descriptor=os.open(self.folder.name,os.O_RDONLY)
        try:
            result=subprocess.run([str(path)],stdin=descriptor,capture_output=True,timeout=10)
        finally:
            os.close(descriptor)
        self.assertEqual((result.returncode,result.stdout,result.stderr),(4,b"",b""))
        with open("/dev/full","wb") as full:
            result=subprocess.run([str(path)],input=b"payload",stdout=full,stderr=subprocess.PIPE,timeout=10)
        self.assertEqual((result.returncode,result.stderr),(4,b""))
        EXECUTIONS.append(dict(test=self.id(),processes=2,returncodes=[4,4]))


    def test_wire_and_stdio_entry_refuse_atomically(self):
        packet=link_packet((self.provider,self.consumer),self.entry)
        cases=[b"",packet[:31],packet[:-1],packet+b"\0",
               word(packet,0,0),word(packet,8,0),word(packet,8,65),
               word(packet,16,0),word(packet,16,129),word(packet,24,0),word(packet,24,2),
               word(packet,32+len(self.entry),63),word(packet,32+len(self.entry),2**64-1)]
        for i,wire in enumerate(cases):
            with self.subTest(case=i):
                self.observe(packet=wire,result=INVALID)
        self.observe(mode="stdio",result=INVALID)
        for name in (typed_symbol("filter","run",(6,7,7),1,14),
                     typed_symbol("filter","run",(6,7,6),3,14),
                     typed_symbol("filter","missing",(6,7,7),3,14)):
            self.observe((self.provider,self.filter),name,mode="stdio",result=INVALID)

    def test_typed_symbol_identity_and_canonical_fields(self):
        reference=imported(self.consumer)
        original_name=reference["name"]
        replacements=(
            original_name.replace(b"p03060702",b"p03060703"),
            original_name.replace(b"p03060702",b"p03080702"),
            original_name.replace(b"p03060702",b"p03090702"),
            original_name.replace(b"p03060702",b"p03000702"),
            original_name.replace(b"p03060702",b"p11060702"),
            original_name.replace(b"r01e0e",b"r00e0e"),
            original_name.replace(b"r01e0e",b"r06e0e"),
            original_name.replace(b"r01e0e",b"r10e0e"),
            original_name.replace(b"r01e0e",b"r01e0d"),
            original_name.replace(b"r01e0e",b"r01e10"),
            original_name.replace(b"r01e0e",b"r01e0E"),
            original_name.replace(b"provider",b"1rovider"),
            original_name.replace(b"copy",b"cop/"),
            original_name.replace(b"loan_v1",b"loan_v2"),
        )
        for name in replacements:
            self.assertEqual(len(name),len(original_name))
            changed=replace_bytes(self.consumer,reference["name_at"],name)
            with self.subTest(symbol=name):
                self.observe((self.provider,changed),result=INVALID)
        self.observe((self.consumer,),result=INVALID)
        self.observe((self.provider,self.consumer,self.provider),result=INVALID)

    def test_distinct_definitions_with_one_module_namespace_refuse(self):
        source=assembly("duplicate",'fn run() -> (u64) effects() entry(start)\n'
                        'block start()\n  value:u64 = const() {"value":1}\n  ret(value)\nend\n')
        left=self.make_object("duplicate",source,exports=[("run","left")])
        row=self.producer.diagnostic(module_packet("duplicate",source,exports=[("run","right")]))
        OBSERVATIONS.append(dict(stage="producer",module="duplicate",
                                 **{k:v for k,v in row.items() if k!="object"}))
        self.assertIsNotNone(row["object"])
        self.observe((left,row["object"]),typed_symbol("duplicate","left",(),1,0),result=INVALID)

    def test_module_cycle_self_import_and_missing_target_refuse(self):
        body='fn run() -> (u64) effects() entry(start)\nblock start()\n  value:u64 = call() {"function":"remote"}\n  ret(value)\nend\n'
        a=self.make_object("cyclea",assembly("cyclea",body),
                           [("remote","cycleb","run",(),1,0)],[("run","run")])
        b=self.make_object("cycleb",assembly("cycleb",body),
                           [("remote","cyclea","run",(),1,0)],[("run","run")])
        self.observe((a,b),typed_symbol("cyclea","run",(),1,0),result=INVALID)
        ref=imported(a)
        c=replace_bytes(a,ref["name_at"],ref["name"].replace(b"cycleb",b"cyclea"))
        self.observe((c,),typed_symbol("cyclea","run",(),1,0),result=INVALID)
        self.observe((a,),typed_symbol("cyclea","run",(),1,0),result=INVALID)


    def test_elf_flags_bindings_sections_and_extents_refuse(self):
        rows=object_rows(self.provider)
        definition=public(self.provider)
        sh=rows["shoff"]
        changes=[
            word(self.provider,48,0,"<I"),
            replace_bytes(self.provider,definition["at"]+4,b"\x22"),
            replace_bytes(self.provider,definition["at"]+4,b"\x11"),
            replace_bytes(self.provider,definition["at"]+5,b"\x04"),
            word(self.provider,definition["at"]+6,65521,"<H"),
            word(self.provider,definition["at"]+6,65522,"<H"),
            word(self.provider,sh+64+8,3),
            word(self.provider,sh+64+4,8,"<I"),
            word(self.provider,sh+64+24,len(self.provider)+1),
            word(self.provider,sh+64+32,2**64-1),
            word(self.provider,sh+64+48,3),
            word(self.provider,40,2**64-1),
            word(self.provider,60,4097,"<H"),
        ]
        for i,obj in enumerate(changes):
            with self.subTest(case=i):
                self.observe((obj,self.consumer),result=INVALID)

    def test_wrapper_extent_target_and_exact_bytes_refuse(self):
        rows=object_rows(self.provider)
        symbol=public(self.provider)
        wrapper=rows["text"][4]+symbol["value"]
        changes=[
            word(self.provider,symbol["at"]+16,12),
            word(self.provider,symbol["at"]+16,14),
            replace_bytes(self.provider,wrapper,b"\x90"),
            replace_bytes(self.provider,wrapper+4,b"\x90"),
            replace_bytes(self.provider,wrapper+9,bytes.fromhex("31c0c9c3")),
            word(self.provider,wrapper+5,0,"<i"),
            word(self.provider,wrapper+5,-9,"<i"),
            word(self.provider,wrapper+5,-2**31,"<i"),
            word(self.provider,wrapper+5,2**31-1,"<i"),
            replace_bytes(self.provider,rows["text"][4],b"\x90"),
        ]
        for i,obj in enumerate(changes):
            with self.subTest(case=i):
                self.observe((obj,self.consumer),result=INVALID)

    def test_relocation_kind_site_symbol_addend_and_overlap_refuse(self):
        rows=object_rows(self.consumer)
        at=rows["rela"][4]
        self.assertEqual(rows["rela"][5],48)
        offset,info,addend=struct.unpack_from("<QQq",self.consumer,at)
        changes=[
            word(self.consumer,at+8,(info&0xffffffff00000000)|k) for k in (0,1,2,10,11)
        ]+[
            word(self.consumer,at+16,-3,"<q"),
            word(self.consumer,at+16,0,"<q"),
            word(self.consumer,at,0),
            word(self.consumer,at,rows["text"][5]-3),
            word(self.consumer,at+8,4),
            word(self.consumer,at+8,(32768<<32)|4),
            replace_bytes(self.consumer,rows["text"][4]+offset-1,b"\x90"),
            word(self.consumer,at+24,offset),
            word(self.consumer,at+24,offset+1),
        ]
        for i,obj in enumerate(changes):
            with self.subTest(case=i):
                self.observe((self.provider,obj),result=INVALID)

    def test_capacity_refusal_and_exact_publication_extent(self):
        payload=self.observe()["payload"]
        for size in (0,1,len(payload)-256,len(payload)-1):
            self.observe(result=NO_SPACE,output_capacity=size)
        self.observe(result=NO_SPACE,workspace_size=WORKSPACE_BYTES-1)
        self.observe(result=NO_SPACE,workspace_size=0)
        row=self.observe(output_capacity=len(payload))
        self.assertEqual(row["payload"],payload)
        self.assertEqual(self.observe()["payload"],payload)


    def test_selected_manifest_source_image_and_warm_cache_custody(self):
        with tempfile.TemporaryDirectory(prefix="hia-core-loan-link-custody-") as temporary:
            root=Path(temporary)
            source=root/"source.hepta";source.write_bytes(self.source_raw)
            image=root/"image.bin";image.write_bytes(self.image_raw)
            manifest=root/"manifest.json"
            good=dict(schema=SCHEMA,source_sha256=sha256(self.source_raw).hexdigest(),
                      image_path="image.bin",image_sha256=sha256(self.image_raw).hexdigest(),
                      compiler_sha256=self.compiler_hash)
            def publish(value):
                raw=json.dumps(value,sort_keys=True).encode()
                manifest.write_bytes(raw)
                return sha256(raw).hexdigest()
            digest=publish(good)
            packet=link_packet((self.provider,self.consumer),self.entry)
            with patch.object(native_module,"SOURCE",source):
                selected=LinkerImageSelection(str(manifest),digest)
                row=selected.diagnostic(packet)
                OBSERVATIONS.append(dict(stage="linker",test=self.id(),
                                         **{k:v for k,v in row.items() if k!="payload"}))
                self.assertEqual(row["payload"],self.observe()["payload"])
                with self.assertRaises(ValueError):
                    LinkerImageSelection(str(manifest),"0"*64)
                for field,value in (("schema","wrong"),("source_sha256","0"*64),
                                    ("image_sha256","0"*64),("compiler_sha256","bad"),
                                    ("image_path","../image.bin"),("image_path",True),("unknown",0)):
                    bad=dict(good);bad[field]=value
                    with self.subTest(field=field,value=value),self.assertRaises(ValueError):
                        LinkerImageSelection(str(manifest),publish(bad))
                duplicate=json.dumps(good)[:-1]+',"schema":'+json.dumps(SCHEMA)+'}'
                manifest.write_text(duplicate)
                with self.assertRaises(ValueError):
                    LinkerImageSelection(str(manifest),sha256(manifest.read_bytes()).hexdigest())
                digest=publish(good)
                selected=LinkerImageSelection(str(manifest),digest)
                source.write_bytes(self.source_raw+b"\n")
                with self.assertRaises(ValueError):selected.check()
                with self.assertRaises(ValueError):selected.diagnostic(packet)
                with self.assertRaises(ValueError):LinkerImageSelection(str(manifest),digest)
                source.write_bytes(self.source_raw)
                selected=LinkerImageSelection(str(manifest),digest)
                image.write_bytes(bytes([self.image_raw[0]^1])+self.image_raw[1:])
                with self.assertRaises(ValueError):selected.check()
                with self.assertRaises(ValueError):LinkerImageSelection(str(manifest),digest)
                image.write_bytes(self.image_raw)
                selected=LinkerImageSelection(str(manifest),digest)
                manifest.write_bytes(manifest.read_bytes()+b" ")
                with self.assertRaises(ValueError):selected.check()

    def test_transport_descriptor_checks_do_not_confer_ownership(self):
        payload=self.observe()["payload"]
        start=len(payload)-256
        for field,value in ((1,0),(2,0),(3,0),(5,12),(6,0),(7,2**64-1),
                            (8,17),(9,8),(10,6),(11,16),(12,8),(14,1),
                            (28,0),(29,64),(30,255),(31,32768)):
            with self.subTest(field=field),self.assertRaises(ValueError):
                linked_descriptor(word(payload,start+field*8,value),mode="callable")
        with self.assertRaises(ValueError):linked_descriptor(payload,mode="stdio")
        with self.assertRaises(ValueError):linked_descriptor(payload[:-1],mode="callable")
        with self.assertRaises(ValueError):link_packet((self.provider,),self.entry,mode="ambient")
        with self.assertRaises(TypeError):link_packet((bytearray(self.provider),),self.entry)
        with self.assertRaises(ValueError):self.linker.diagnostic(b"x"*(8*1048576+1))
        with self.assertRaises(ValueError):self.linker.diagnostic(b"",workspace_size=-1)

if __name__ == "__main__":
    unittest.main(verbosity=2)
