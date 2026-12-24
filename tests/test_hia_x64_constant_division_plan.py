"""Actual supplied object proof, create-only publication and loaded integer ABI."""
from pathlib import Path
import ctypes
import json
import os
import random
import shutil
import subprocess
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_x64_constant_division_plan import (
    PLAN_SCHEMA, build_verified_constant_division_object, emit_unverified_constant_division_object
)
from hepta.hia_x64_constant_division_validation import (
    ConstantDivisionRejected, validate_constant_division_object
)
from hepta.hia_x64_scalar_leaf_module_validation import bind_x64_leaf_module_object

Q = (1 << 64) - 1


def core(divisor):
    return assemble_program(f"""hia-asm.v1 hepta.hia.program.v8 constant_division
fn divide(v0:u64) -> (u64) effects(trap) entry(b0)
block b0(v0:u64)
  v1:u64 = const() {{"value":{divisor}}}
  v2:u64 = int.div.checked(v0,v1)
  ret(v2)
end
""")


def plan(program, divisor, magic, shift):
    return json.dumps({"schema": PLAN_SCHEMA, "core_sha256": program.sha256,
        "function": "divide", "divisor": divisor, "magic": magic, "shift": shift}).encode()


class ConstantDivisionPlanTests(unittest.TestCase):
    def test_actual_five_constant_divisors_and_independent_machine_validation(self):
        specs = ((2, 1 << 63, 0), (3, 12297829382473034411, 1),
                 (5, 14757395258967641293, 2), (10, 14757395258967641293, 3),
                 (16, 1 << 63, 3))
        for d, m, s in specs:
            with self.subTest(divisor=d):
                p = core(d); supplied = plan(p, d, m, s)
                out = emit_unverified_constant_division_object(p, machine_plan=supplied)
                r = validate_constant_division_object(p.canonical_bytes, out["object_bytes"])
                self.assertTrue(r["ok"])
                self.assertEqual([x["result"] for x in r["obligations"]], ["sat", "unsat", "unsat"])
                self.assertEqual((r["decoded_magic"], r["decoded_shift"], r["divisor"]), (m, s, d))
                self.assertFalse(r["scope"]["execution_authorized"])
                self.assertFalse(r["scope"]["producer_used"])
                self.assertEqual(len(out["text_bytes"]), 21)

    def test_legally_encoded_wrong_formula_is_refuted_no_publication(self):
        p = core(10)
        with tempfile.TemporaryDirectory() as directory:
            for i, (m, s) in enumerate(((14757395258967641292, 3), (14757395258967641293, 4))):
                with self.subTest(magic=m, shift=s):
                    supplied = plan(p, 10, m, s)
                    result = emit_unverified_constant_division_object(p, machine_plan=supplied)
                    proof = validate_constant_division_object(p.canonical_bytes, result["object_bytes"])
                    self.assertFalse(proof["ok"])
                    self.assertEqual(proof["obligations"][-1]["result"], "sat")
                    self.assertIn("counterexample", proof["obligations"][-1])
                    dest = Path(directory) / str(i)
                    with self.assertRaises(ConstantDivisionRejected):
                        build_verified_constant_division_object(p, dest, machine_plan=supplied)
                    self.assertFalse(dest.exists())

    def test_scope_invalid_program_plan_and_existing_output_refused(self):
        p = core(10)
        with tempfile.TemporaryDirectory() as directory:
            dest = Path(directory) / "proof.o"
            for pp, supplied in ((core(0), plan(core(0), 0, 1, 0)),
                                 (core(1), plan(core(1), 1, 1, 0)),
                                 (p, plan(core(5), 5, 14757395258967641293, 2)),
                                 (p, plan(p, 10, 0, 3)),
                                 (p, plan(p, 10, 14757395258967641293, 64))):
                with self.subTest(supplied=supplied):
                    with self.assertRaises(ValueError):
                        build_verified_constant_division_object(pp, dest, machine_plan=supplied)
                    self.assertFalse(dest.exists())
            supplied = plan(p, 10, 14757395258967641293, 3)
            dest.write_bytes(b"original")
            with self.assertRaises(ConstantDivisionRejected):
                build_verified_constant_division_object(p, dest, machine_plan=supplied)
            self.assertEqual(dest.read_bytes(), b"original")
            dest.unlink()
            target = Path(directory) / "target"
            dest.symlink_to(target)
            with self.assertRaises(ConstantDivisionRejected):
                build_verified_constant_division_object(p, dest, machine_plan=supplied)
            self.assertTrue(dest.is_symlink())
            self.assertFalse(target.exists())

    def test_actual_object_structural_mutations_refused(self):
        p = core(10)
        obj = emit_unverified_constant_division_object(
            p, machine_plan=plan(p, 10, 14757395258967641293, 3))["object_bytes"]
        text, binding = bind_x64_leaf_module_object(obj, ("divide",))
        offset = obj.index(text)
        self.assertEqual(offset, 64)
        for i, x in ((0, 0x90), (12, 0xe6), (15, 0xc0), (19, 64), (20, 0x90)):
            bad = obj[:offset+i] + bytes((x,)) + obj[offset+i+1:]
            with self.subTest(i=i):
                with self.assertRaises(ValueError):
                    validate_constant_division_object(p.canonical_bytes, bad)

    @unittest.skipUnless(shutil.which("cc") and os.uname().machine == "x86_64", "actual Linux x64 linker required")
    def test_actual_link_loaded_text_and_abi_for_five_divisors(self):
        specs = ((2, 1 << 63, 0), (3, 12297829382473034411, 1),
                 (5, 14757395258967641293, 2), (10, 14757395258967641293, 3),
                 (16, 1 << 63, 3))
        rng = random.Random(1423)
        values = [0, 1, 2, 3, 9, 10, 11, Q, Q-1, Q-2, Q-6, 1<<63, (1<<63)-1]
        values += [rng.getrandbits(64) for _ in range(4096)]
        for d,m,s in specs:
            with self.subTest(divisor=d), tempfile.TemporaryDirectory() as directory:
                p=core(d);supplied=plan(p,d,m,s)
                obj=Path(directory)/"leaf.o"
                receipt=build_verified_constant_division_object(p,obj,machine_plan=supplied)
                self.assertEqual(receipt["status"],"verified_object_published_not_executed")
                shared=Path(directory)/"leaf.so"
                subprocess.run(["cc","-shared","-o",str(shared),str(obj)],check=True,capture_output=True)
                lib=ctypes.CDLL(str(shared));f=lib.divide
                f.argtypes=[ctypes.c_uint64];f.restype=ctypes.c_uint64
                expected,_=bind_x64_leaf_module_object(obj.read_bytes(),("divide",))
                self.assertEqual(ctypes.string_at(ctypes.cast(f,ctypes.c_void_p).value,len(expected)),expected)
                self.assertEqual([f(x) for x in values],[x//d for x in values])

if __name__ == "__main__":
    unittest.main()
