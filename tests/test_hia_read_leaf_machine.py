"""Opt-in leaf machine admission, permutation, ABI and native trap controls."""
from copy import deepcopy
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import platform
import shutil
import signal
import subprocess
import sys
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_machine_plan import MACHINE_V5, MachinePlanRejected, validate_plan
from hepta.hia_program_native import emit_program_machine
from hepta import hia_read_leaf_machine as leaf
from tools.qualify_hia_machine_registers import explicit_plan

NATIVE = platform.system() == "Linux" and platform.machine() == "x86_64" and shutil.which("ld")
EXPORTS = (("probe", 256),)
HEADER = """hia-asm.v1 hepta.hia.program.v9 leaf
fn probe(data:readbuf) -> (u32) effects(read,trap) entry(entry)
block entry(data:readbuf)
"""
BODY = """  zero:usize = const() {"value":0}
  first:u8 = buffer.load(data,zero)
  word:u64 = buffer.load.u64.le(data,zero)
  bits:u64 = int.cast(first) {"mode":"wrap"}
  shifted:u64 = int.shr.checked(word,bits)
  inverse:u64 = bit.not(shifted)
  low:u32 = int.cast(inverse) {"mode":"wrap"}
  mask:u32 = const() {"value":4294967295}
  answer:u32 = bit.xor(low,mask)
  ret(answer)
end
"""
LOOP = """  extent:usize = buffer.len(data)
  n:u32 = int.cast(extent) {"mode":"wrap"}
  a:u32 = const() {"value":2}
  b:u32 = const() {"value":5}
  c:u32 = const() {"value":7}
  jump cycle(a,b,c,n)
block cycle(x:u32,y:u32,z:u32,left:u32)
  one:u32 = const() {"value":1}
  more:bool = compare.ge(left,one)
  remaining:u32 = int.sub.wrap(left,one)
  branch more cycle(y,z,x,remaining) finish(x,y,z)
block finish(i:u32,j:u32,k:u32)
  base:u32 = const() {"value":256}
  high:u32 = int.mul.wrap(i,base)
  both:u32 = int.add.wrap(high,j)
  raised:u32 = int.mul.wrap(both,base)
  total:u32 = int.add.wrap(raised,k)
  ret(total)
end
"""


def choices(program, saved=None, extra=None, ties=(), compact=True):
    base = explicit_plan(program, {"probe": saved or {}}, select="cmov_scalar",
                         layout=compact, compact=compact)
    return {"schema": leaf.SCHEMA, "base": dict(base, schema=MACHINE_V5),
            "transient_registers": extra or {}, "in_place": list(ties)}


def emit(program, plan):
    return leaf.emit_read_leaf_machine(program, plan=plan, foreign_buffer_exports=EXPORTS)


def arithmetic_plan(program):
    return choices(program, {"bits": "r13", "shifted": "rbx", "low": "r14", "mask": "r15"},
                   {"first": "r8", "word": "rsi", "inverse": "rdi", "answer": "r9"},
                   ("bits", "shifted", "inverse", "low", "answer"))


class AdmissionTests(unittest.TestCase):
    def setUp(self):
        self.program = assemble_program(HEADER+BODY)
        self.plan = arithmetic_plan(self.program)

    def test_distinct_profile_detached_plan_and_unchanged_v5(self):
        frozen = deepcopy(self.plan)
        ordinary = emit_program_machine(self.program, machine_plan=self.plan["base"],
                                        foreign_buffer_exports=EXPORTS)
        with self.assertRaises(MachinePlanRejected):
            validate_plan(self.program, self.plan)
        candidate = emit(self.program, self.plan)
        self.assertNotEqual(candidate.profile, ordinary.profile)
        self.assertEqual(self.plan, frozen)
        self.assertEqual(candidate.function_frames, ordinary.function_frames)
        self.assertEqual(candidate.canonical_object_sha256, ordinary.sha256)
        self.assertEqual(candidate.sha256, sha256(candidate.object_bytes).hexdigest())
        self.assertEqual(candidate, emit(self.program, deepcopy(frozen)))
        self.assertEqual(ordinary, emit_program_machine(self.program, machine_plan=frozen["base"],
                                                        foreign_buffer_exports=EXPORTS))

    def test_reject_extensions_bad_lifetimes_and_invalid_ties(self):
        changes = [{"schema": "future"}, {"code": "90"}, {"transient_registers": {"data": "r8"}},
                   {"transient_registers": {"word": "r10"}}, {"transient_registers": {"absent": "r9"}},
                   {"transient_registers": {"zero": "rdi"}}, {"transient_registers": {"bits": "rsi"}},
                   {"transient_registers": {"first": "r8", "word": "r8"}},
                   {"in_place": ["first"]}, {"in_place": ["word"]}, {"in_place": ["nonexistent"]},
                   {"in_place": ["low", "low"]}, {"in_place": True}]
        for change in changes:
            with self.subTest(change=change), self.assertRaises(MachinePlanRejected):
                emit(self.program, {**self.plan, **change})
        for key in self.plan:
            with self.subTest(key=key), self.assertRaises(MachinePlanRejected):
                emit(self.program, {k: v for k, v in self.plan.items() if k != key})
        another = assemble_program(HEADER+BODY.replace('{"value":0}', '{"value":1}'))
        with self.assertRaisesRegex(ValueError, "different Core"):
            emit(another, self.plan)
        with self.assertRaises(ValueError):
            leaf.emit_read_leaf_machine(self.program, plan=self.plan, foreign_buffer_exports=())
        with self.assertRaises(ValueError):
            emit(self.program.as_dict(), self.plan)

    def test_dead_writes_live_source_reuse_and_unsupported_ops(self):
        dead = assemble_program(HEADER+BODY.replace("  word:u64", "  unused:usize = buffer.len(data)\n  word:u64"))
        with self.assertRaisesRegex(MachinePlanRejected, "interfering"):
            emit(dead, choices(dead, extra={"first": "rsi", "unused": "rsi"}))
        live = assemble_program(HEADER+BODY.replace("bit.not(shifted)", "bit.xor(shifted,word)"))
        with self.assertRaisesRegex(MachinePlanRejected, "final use"):
            emit(live, arithmetic_plan(live))
        unsupported = assemble_program(HEADER+BODY.replace("bit.xor(low,mask)", "int.add.checked(low,mask)"))
        with self.assertRaisesRegex(MachinePlanRejected, "unsupported operation"):
            emit(unsupported, choices(unsupported))
        with self.assertRaisesRegex(MachinePlanRejected, "requires wrapping casts"):
            checked = assemble_program(HEADER+BODY.replace('"wrap"', '"checked"'))
            emit(checked, choices(checked))

    def test_plain_data_only_and_terminal_uses_are_live(self):
        class Custom(dict):
            pass
        with self.assertRaises(ValueError):
            emit(self.program, Custom(self.plan))
        with self.assertRaises(ValueError):
            emit(self.program, dict(self.plan, transient_registers=Custom()))
        checked = assemble_program(HEADER+LOOP.replace("cycle(y,z,x,remaining)", "cycle(y,z,x,left)"))
        with self.assertRaisesRegex(MachinePlanRejected, "final use"):
            emit(checked, choices(checked, extra={"left": "rdi", "remaining": "rsi"}, ties=("remaining",)))
        with self.assertRaisesRegex(MachinePlanRejected, "interfering"):
            emit(checked, choices(checked, extra={"x": "r8", "z": "r8"}))

    def test_all_permutations_with_stack_fanout_and_literal(self):
        places = [("reg", r) for r in ("r8", "r9", "rbx", "rdi")] + [("slot", i) for i in (-8, -16, -24)]
        for order in permutations(places):
            pairs = list(zip(places, order)) + [(("slot", -32), order[0]), (("reg", "r12"), ("literal", 7))]
            states = {loc: i+100 for i, loc in enumerate(places)}
            states[("literal", 7)] = 7
            expected = {dest: states[src] for dest, src in pairs}
            for dest, src in leaf._copies(pairs):
                states[dest] = states[src]
            self.assertEqual(expected, {dest: states[dest] for dest in expected})


CHILD = """import ctypes,json,resource,sys
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
f=ctypes.CDLL(sys.argv[1]).probe
f.argtypes=[ctypes.c_char_p,ctypes.c_uint64]
f.restype=ctypes.c_uint64
results=[f(raw,len(raw)) for raw in map(bytes.fromhex,json.load(sys.stdin))]
results.extend((f(None,0) if sys.argv[2]=='loop' else 0, f(None,1), f(None,257)))
print(json.dumps(results))
"""


@unittest.skipUnless(NATIVE, "Linux x86-64 and GNU ld required")
class NativeTests(unittest.TestCase):
    def observe(self, program, plan, data, mode="arithmetic"):
        image = emit(program, plan)
        with tempfile.TemporaryDirectory() as root:
            obj = Path(root)/"leaf.o"
            out = Path(root)/"leaf.so"
            obj.write_bytes(image.object_bytes)
            subprocess.run(["ld", "-shared", "-z", "noexecstack", str(obj), "-o", str(out)],
                           check=True, timeout=20)
            result = subprocess.run([sys.executable, "-I", "-B", "-c", CHILD, str(out), mode],
                                    input=json.dumps([raw.hex() for raw in data]).encode(), capture_output=True,
                                    timeout=20, cwd=root)
            if mode == "trap":
                self.assertEqual(result.returncode, -signal.SIGABRT, result.stderr)
                return
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)

    def test_live_registers_dirty_high_bits_shift_and_load_bounds(self):
        checked = assemble_program(HEADER+BODY)
        controls = [bytes([shift])+bytes([0xff, 0x80, 0x19, 0x7f, 0xaa, 0xd0, 0xfa]) for shift in range(64)]
        expected = [(int.from_bytes(raw, "little") >> raw[0]) & 0xffffffff for raw in controls]
        for plan in (arithmetic_plan(checked), choices(checked, compact=False)):
            self.assertEqual(self.observe(checked, plan, controls), expected+[0, 2 << 32, 1 << 32])
            for raw in (b"", b"x"*7, b"\x40"+bytes(7), b"\xff"+bytes(7)):
                self.observe(checked, plan, [raw], "trap")

    def test_unsigned_masks_narrow_wrap_and_cmov_for_every_byte(self):
        source = HEADER+"""  zero:usize = const() {"value":0}
  ch:u8 = buffer.load(data,zero)
  mul:u8 = const() {"value":128}
  product:u8 = int.mul.wrap(ch,mul)
  raised:u8 = int.add.wrap(product,ch)
  pick:bool = compare.gt(raised,mul)
  other:bool = bool.not(pick)
  wide:u64 = int.cast(raised) {"mode":"wrap"}
  high:u64 = const() {"value":2147483648}
  field:u64 = bit.or(wide,high)
  choice:u64 = select(other,wide,field)
  result:u32 = int.cast(choice) {"mode":"wrap"}
  ret(result)
end
"""
        checked = assemble_program(source)
        items = [bytes([v]) for v in range(256)]
        narrowed = [(v*129) % 256 for v in range(256)]
        expected = [v + ((1 << 31) if v > 128 else 0) for v in narrowed]
        placements = {"ch": "r8", "product": "r9", "pick": "rdi", "other": "rsi", "result": "r9"}
        for high in ({}, {"high": "r12"}):
            plan = choices(checked, {"raised": "rbx", "wide": "r13", "field": "r14",
                                     "choice": "r15", **high}, placements, ("raised", "wide", "result"))
            self.assertEqual(self.observe(checked, plan, items), expected+[0, 2 << 32, 1 << 32])

    def test_literal_out_of_range_does_not_silently_mask_the_shift(self):
        source = HEADER+BODY.replace('bits:u64 = int.cast(first) {"mode":"wrap"}',
                                     'bits:u64 = const() {"value":64}')
        checked = assemble_program(source)
        self.observe(checked, choices(checked), [bytes(8)], "trap")

    def test_register_stack_cycles_and_repeated_calls(self):
        checked = assemble_program(HEADER+LOOP)
        controls = [bytes(i) for i in range(257)]
        expected = [int.from_bytes((bytes([2, 5, 7])*2)[i%3:i%3+3], "big") for i in range(257)]
        for saved, extra in (({}, {}), ({"x": "rbx"}, {"y": "rdi"}),
                             ({"x": "rbx", "z": "r13"}, {"y": "rdi", "left": "r8", "remaining": "r9"})):
            plan = choices(checked, saved, extra, ["remaining"] if "left" in extra else [])
            self.assertEqual(self.observe(checked, plan, controls, "loop"), expected+[expected[0], 2 << 32, 1 << 32])


if __name__ == "__main__":
    unittest.main()
