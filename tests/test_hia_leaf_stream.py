"""Differential tests on non-benchmark constants, rejection paths and traps."""
import ctypes as ct
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import platform
import random
import shutil
import signal
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_leaf_indexed import indexed
from hepta.hia_leaf_stream import build_stream, emit_stream
from hepta.hia_machine_x64 import Code
from hepta.hia_program_native import build_program_machine, HIAProgramNativeRejected


SOURCE = (Path(__file__).resolve().parents[1] / "experiments/hia_state_workloads/tasks.hepta").read_text()
HIST, MARKER = SOURCE.split("fn json_marks")
HEADER = SOURCE.splitlines()[0] + "\n"
JSON = HEADER + "fn transform" + MARKER
MIX = JSON[:JSON.index("  plain:u32")].replace('{"value":2}', '{"value":7}') + """
  threshold:u8 = const() {"value":128}
  small:bool = compare.lt(byte,threshold)
  large:bool = bool.not(small)
  branch large high(src,buf,pos,byte,mode) low(src,buf,pos,byte)
block high(s:readbuf,d:mutbuf,i:usize,b:u8,st:u32)
  a:u8 = int.cast(st) {"mode":"wrap"}
  tag:u8 = bit.xor(b,a)
  prev:u32 = bit.not(st)
  mask:u32 = const() {"value":7}
  next_state:u32 = bit.and(prev,mask)
  jump put(s,d,i,tag,next_state)
block low(raw:readbuf,marks:mutbuf,at:usize,value:u8)
  c:u8 = const() {"value":226}
  mixed:u8 = int.add.wrap(value,c)
  reset:u32 = const() {"value":2}
  jump put(raw,marks,at,mixed,reset)
""" + JSON[JSON.index("block put"):]
MAP = HEADER + """fn transform(input:readbuf,result:mutbuf,seed:u32) -> (u32) effects(read,write,trap) entry(entry)
block entry(input:readbuf,result:mutbuf,seed:u32)
  n:usize = buffer.len(input)
  cap:usize = buffer.len(result)
  fit:bool = compare.eq(n,cap)
  first:usize = int.cast(seed) {"mode":"wrap"}
  branch fit scan(input,result,first) error()
block error()
  bad:u32 = const() {"value":8}
  ret(bad)
block scan(src:readbuf,dst:mutbuf,index:usize)
  len:usize = buffer.len(src)
  more:bool = compare.lt(index,len)
  branch more body(src,dst,index) done()
block body(raw:readbuf,out:mutbuf,at:usize)
  b:u8 = buffer.load(raw,at)
  mask:u8 = const() {"value":67}
  value:u8 = bit.xor(b,mask)
  _ = buffer.store(out,at,value)
  step:usize = const() {"value":1}
  advance:usize = int.add.checked(at,step)
  jump scan(raw,out,advance)
block done()
  ok:u32 = const() {"value":0}
  ret(ok)
end
"""
REQUIRE_X64 = (platform.system() == "Linux" and platform.machine() == "x86_64" and shutil.which("cc"))


def checked(text):
    return assemble_program(text, source_name="custom.hepta")


def program_info(text, name="transform"):
    image = emit_stream(checked(text), foreign_buffer_exports=((name, 1048576),), mode="tables")
    return json.loads(image.manifest)["functions"][name]


class ShapeTests(unittest.TestCase):
    @unittest.skipUnless(REQUIRE_X64 and shutil.which("objcopy"), "GNU assembler comparison")
    def test_independent_indexed_encoding(self):
        code = Code()
        asm = [".text"]
        regs = ["rax", "rdi", "rbx", "r8", "r9", "r10", "r11", "r12", "r13", "r14", "r15", "rsi", "rcx", "rdx"]
        low = ["al", "dil", "bl", *(f"r{i}b" for i in range(8, 16)), "sil", "cl", "dl"]
        for i, base in enumerate(regs):
            for j, index in enumerate(regs):
                for scale in (1, 2, 4, 8):
                    k = (i+j+scale) % len(regs)
                    dst, byte = regs[k], low[k]
                    mem = f"(%{base},%{index},{scale})"
                    for op, source in (
                            ("read8", f"movzbq {mem},%{dst}"), ("read16", f"movzwq {mem},%{dst}"),
                            ("read64", f"movq {mem},%{dst}"), ("write8", f"movb %{byte},{mem}"),
                            ("write64", f"movq %{dst},{mem}"), ("address", f"leaq {mem},%{dst}"),
                            ("add64", f"addq $127,{mem}")):
                        indexed(code, op, 127 if op == "add64" else dst, base, index, scale)
                        # GNU as normally omits the optional 0x40 prefix for
                        # AL/BL/CL/DL with two legacy address registers.
                        legacy = {"rax", "rbx", "rcx", "rdx", "rdi", "rsi"}
                        if op == "write8" and byte in {"al", "bl", "cl", "dl"} and {base, index} <= legacy:
                            source = "rex " + source
                        asm.append(source)
                    if scale == 1:
                        for lane in range(1, 8):
                            indexed(code, "read8", dst, base, index, 1, lane)
                            asm.append(f"movzbq {lane}{mem},%{dst}")
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["cc", "-x", "assembler", "-c", "-o", "oracle.o", "-"], check=True, cwd=tmp,
                           input="\n".join(asm)+"\n", text=True, timeout=45)
            subprocess.run(["objcopy", "-O", "binary", "-j", ".text", "oracle.o", "oracle.bin"],
                           check=True, cwd=tmp, timeout=30)
            self.assertEqual((Path(tmp) / "oracle.bin").read_bytes(), code.finalize()[0])

    def test_rejected_indexed_inputs(self):
        for args in (("add64", 128, "r8", "r9", 8), ("add64", -1, "r8", "r9", 8),
                     ("read8", "rax", "rsi", "rsp", 1), ("read16", "rsp", "rdi", "r10", 4),
                     ("read64", "r10", "rbx", "r9", 3), ("write8", "r8", "rbx", "r11", True),
                     ("read8", "rax", "rsi", "rdi", 1, 8), ("read8", "rax", "rsi", "rdi", 2, 1)):
            with self.assertRaises(HIAProgramNativeRejected):
                indexed(Code(), *args)

    def test_dynamic_table_and_unrepresented_cases(self):
        original = program_info(JSON)
        self.assertEqual(original["stats"]["table_rows"], 1024)
        changed = JSON.replace('q:u8 = const() {"value":34}', 'q:u8 = const() {"value":39}')
        self.assertNotEqual(original["tables"][0]["sha256"], program_info(changed)["tables"][0]["sha256"])
        for old, new in (
            ('one:u32 = const() {"value":1}', 'one:u32 = const() {"value":256}'),
            ('slash:u8 = const() {"value":92}', 'slash:u8 = int.cast(i) {"mode":"wrap"}'),
            ('token:u8 = select(closing,end_mark,no_mark)',
             'token:u8 = select(closing,end_mark,no_mark)\n  _ = buffer.store(d,i,token)'),
            ('end_mark:u8 = const() {"value":2}', 'end_mark:u8 = int.add.checked(b,b)'),
        ):
            self.assertIn(old, JSON)
            self.assertEqual(program_info(JSON.replace(old, new))["tables"], [])

    def test_restrict_folds(self):
        for text in (HIST.replace('one:u64 = const() {"value":1}', 'one:u64 = const() {"value":128}'),
                     HIST.replace("int.add.wrap(previous,one)", "int.add.checked(previous,one)"),
                     HIST.replace("int.add.wrap(previous,one)", "int.sub.wrap(previous,one)"),
                     HIST.replace('{"value":2048}', '{"value":2047}')):
            self.assertNotIn("memory_adds", program_info(text, "histogram")["stats"])
        text = HIST.replace('width:usize = const() {"value":8}', 'width:usize = const() {"value":3}')
        self.assertNotIn("scaled_offsets", program_info(text, "histogram")["stats"])

    def test_unroll_requires_unit_stride_and_proven_index(self):
        self.assertEqual(program_info(MAP)["stats"]["unrolled_loops"], 1)
        for text in (MAP.replace('{"value":1}', '{"value":2}'),
                     MAP.replace('compare.eq(n,cap)', 'compare.le(n,cap)'),
                     MAP.replace('bit.xor(b,mask)', 'int.cast(at) {"mode":"wrap"}'),
                     MAP.replace('compare.lt(index,len)', 'compare.le(index,len)')):
            self.assertNotIn("unrolled_loops", program_info(text)["stats"])

    def test_reject_bad_mode_and_abi(self):
        p = checked(JSON)
        for mode, exports in (("auto", (("transform", 4096),)), ("flow", ()),
                              ("tables", (("transform", 0),)), ("tables", (("missing", 1),))):
            with self.assertRaises(ValueError):
                emit_stream(p, mode=mode, foreign_buffer_exports=exports)
        with patch.dict(os.environ, {"HEPTA_HIA_CORE_EMITTER_MANIFEST": "other"}):
            with self.assertRaises(ValueError):
                emit_stream(p, mode="tables", foreign_buffer_exports=(("transform", 4096),))


@unittest.skipUnless(REQUIRE_X64, "physical Linux x86-64")
class NativeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name).resolve()
        self.serial = 0

    def compare(self, text, name="transform"):
        program = checked(text)
        exports = ((name, 1048576),)
        implementations = []
        for mode in ("ordinary", "flow", "tables"):
            self.serial += 1
            path = self.folder / f"target-{self.serial}.so"
            if mode == "ordinary":
                build_program_machine(program, path, foreign_buffer_exports=exports)
            else:
                record = build_stream(program, path, mode=mode, foreign_buffer_exports=exports)
                self.assertEqual(record["artifact_sha256"], sha256(path.read_bytes()).hexdigest())
            fn = getattr(ct.CDLL(str(path)), name)
            fn.argtypes = ct.c_void_p, ct.c_size_t, ct.c_void_p, ct.c_size_t, ct.c_uint32
            fn.restype = ct.c_uint64
            implementations.append(fn)
        return implementations

    def test_full_transition_domain_and_slow_path(self):
        text = JSON.replace('max:u32 = const() {"value":2}', 'max:u32 = const() {"value":7}')
        for literal in (0, 39, 129, 255):
            variant = text.replace('{"value":34}', '{"value":' + str(literal) + '}')
            funcs = self.compare(variant)
            for state in range(8):
                for byte in range(256):
                    raw = bytes([byte])
                    answers = []
                    for fn in funcs:
                        out = ct.create_string_buffer(b"XXX")
                        result = fn(raw, 1, ct.addressof(out)+1, 1, state)
                        answers.append((out.raw, result))
                    self.assertEqual(len(set(answers)), 1)

    def test_arbitrary_starts_and_partial_groups(self):
        funcs = self.compare(MAP)
        for n in (*range(40), 255, 256, 257, 8191, 8192, 8193):
            data = bytes(i & 255 for i in range(n))
            for start in (*range(12), n, n+1, 2**32-1):
                expected = b"X"*(1+min(n, start)) + bytes(x ^ 67 for x in data[start:]) + b"X"
                for fn in funcs:
                    out = ct.create_string_buffer(b"X"*(n+2), n+2)
                    self.assertEqual(fn(data, n, ct.addressof(out)+1, n, start), 0)
                    self.assertEqual(out.raw, expected)

    def test_transition_crosses_guard_both_ways(self):
        self.assertEqual(program_info(MIX)["stats"]["table_rows"], 1024)
        funcs = self.compare(MIX)
        rng = random.Random(396)
        for start in range(8):
            raw = rng.randbytes(16387)
            expected = bytearray()
            state = start
            for value in raw:
                if value >= 128:
                    expected.append(value ^ state)
                    state = ~state & 7
                else:
                    expected.append((value + 226) & 255)
                    state = 2
            for fn in funcs:
                out = ct.create_string_buffer(len(raw))
                self.assertEqual(fn(raw, len(raw), out, len(raw), start), state)
                self.assertEqual(out.raw, expected)

    def test_wrap_unaligned_and_mutated_scale(self):
        rng = random.Random(174)
        for step, amount in ((1, 1), (2, 2), (3, 3), (4, 127), (8, 128), (8, 1)):
            text = HIST.replace('one:u64 = const() {"value":1}', 'one:u64 = const() {"value":' +
                                str(amount) + '}').replace('{"value":8}\n  offset:usize',
                                                          '{"value":' + str(step) + '}\n  offset:usize')
            funcs = self.compare(text.replace("histogram", "update"), "update")
            for offset in range(1, 9):
                raw = rng.randbytes(8193)
                answers = []
                for fn in funcs:
                    target = ct.create_string_buffer(b"\xff"*2064)
                    self.assertEqual(fn(raw, len(raw), ct.addressof(target)+offset, 2048, 0), 0)
                    answers.append(target.raw)
                self.assertEqual(len(set(answers)), 1)

    def trap(self, fn, raw, size, expected):
        import resource
        with mmap.mmap(-1, 4096) as buf:
            address = ct.addressof(ct.c_char.from_buffer(buf))
            pid = os.fork()
            if pid == 0:
                resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
                os.dup2(os.open(os.devnull, os.O_WRONLY), 2)
                signal.alarm(5)
                fn(raw, len(raw), address, size, 0)
                os._exit(1)
            _, status = os.waitpid(pid, 0)
            self.assertEqual(os.waitstatus_to_exitcode(status), -signal.SIGABRT)
            self.assertEqual(buf[:len(expected)], expected)

    def test_trap_prefix_survives(self):
        text = JSON.replace("bool.and(size_ok,seed_ok)", "bool.or(size_ok,seed_ok)")
        for fn in self.compare(text):
            self.trap(fn, b"[{", 1, b"[\0")

    def test_unrolled_trap_order_each_lane_and_tail(self):
        text = MAP.replace("bit.xor(b,mask)", "int.add.checked(b,mask)")
        self.assertEqual(program_info(text)["stats"]["unrolled_loops"], 1)
        funcs = self.compare(text)
        for pos in range(19):
            raw = bytes(pos) + b"\xbd" + bytes(18-pos)
            for fn in funcs:
                self.trap(fn, raw, 19, b"C"*pos + bytes(20-pos))

    def test_no_replace_and_late_failure(self):
        p = checked(JSON)
        out = self.folder / "current.so"
        opts = dict(mode="tables", foreign_buffer_exports=(("transform", 2048),))
        with patch("hepta.hia_program_native.verify_published", side_effect=ValueError("late")):
            with self.assertRaisesRegex(ValueError, "late"):
                build_stream(p, out, **opts)
        self.assertFalse(out.exists())
        out.write_bytes(b"old")
        with self.assertRaises(ValueError):
            build_stream(p, out, **opts)
        self.assertEqual(out.read_bytes(), b"old")
