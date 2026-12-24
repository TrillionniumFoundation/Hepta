"""Independent decoded v2 variants, actual arithmetic and loaded ABI."""
from pathlib import Path
import ctypes
import json
import os
import random
import shutil
import subprocess
import tempfile
import unittest

from tests.test_hia_x64_constant_division_plan import core, plan as v1_plan
from hepta.hia_x64_constant_division_plan import (
    emit_unverified_constant_division_object,
)
from hepta.hia_x64_constant_division_validation import (
    ConstantDivisionRejected, validate_constant_division_object,
)
from hepta.hia_x64_constant_division_v2_plan import (
    PLAN_SCHEMA, emit_unverified_constant_division_v2_object,
    build_verified_constant_division_v2_object,
)
from hepta.hia_x64_constant_division_v2_validation import validate_constant_division_v2_object
from hepta.hia_x64_scalar_leaf_module_validation import bind_x64_leaf_module_object

MAX = (1 << 64) - 1
SPECS = (
    (2, "power_shift", None, 1), (4, "power_shift", None, 2),
    (32, "power_shift", None, 5), (1 << 63, "power_shift", None, 63),
    (7, "mulhi_add_shift", 2635249153387078803, 2),
    (14, "mulhi_add_shift", 2635249153387078803, 3),
    (19, "mulhi_add_shift", 12621456471485482685, 4),
    (31, "mulhi_add_shift", 595056260442243601, 4),
    (63, "mulhi_add_shift", 292805461487453201, 5),
    (65535, "mulhi_add_shift", 281479271743490, 15),
)


def plan(c, d, variant, magic, shift):
    p = {"schema": PLAN_SCHEMA, "core_sha256": c.sha256, "function": "divide",
         "divisor": d, "variant": variant, "shift": shift}
    if magic is not None:
        p["magic"] = magic
    return json.dumps(p).encode()


class ConstantDivisionV2PlanTests(unittest.TestCase):
    def test_all_input_actual_supplied_object_each_variant(self):
        for d, v, m, s in SPECS:
            with self.subTest(divisor=d, variant=v):
                c = core(d); q=plan(c,d,v,m,s)
                obj = emit_unverified_constant_division_v2_object(c,machine_plan=q)
                report = validate_constant_division_v2_object(c.canonical_bytes,obj["object_bytes"])
                self.assertTrue(report["ok"])
                self.assertEqual([x["result"] for x in report["obligations"]],["sat","unsat","unsat"])
                self.assertEqual(report["decoded_variant"],v)
                self.assertEqual(report["decoded_magic"],m)
                self.assertEqual(report["decoded_shift"],s)
                self.assertEqual(len(obj["text_bytes"]),8 if m is None else 28)
                self.assertFalse(report["scope"]["execution_authorized"])

    def test_wrong_valid_encoded_plans_refuted_atomically(self):
        cases=((4,"power_shift",None,1),(7,"mulhi_add_shift",2635249153387078802,2),
               (7,"mulhi_add_shift",2635249153387078803,3))
        for d,v,m,s in cases:
            with self.subTest(divisor=d,variant=v),tempfile.TemporaryDirectory() as folder:
                c=core(d);q=plan(c,d,v,m,s)
                obj=emit_unverified_constant_division_v2_object(c,machine_plan=q)
                r=validate_constant_division_v2_object(c.canonical_bytes,obj["object_bytes"])
                self.assertFalse(r["ok"])
                self.assertEqual(r["obligations"][-1]["result"],"sat")
                self.assertIn("counterexample",r["obligations"][-1])
                out=Path(folder)/"leaf.o"
                with self.assertRaises(ConstantDivisionRejected):
                    build_verified_constant_division_v2_object(c,out,machine_plan=q)
                self.assertFalse(out.exists())

    def test_v1_profile_does_not_silently_admit_v2_or_inverse(self):
        c=core(10)
        old=emit_unverified_constant_division_object(c,machine_plan=v1_plan(c,10,14757395258967641293,3))
        with self.assertRaises(ValueError):
            validate_constant_division_v2_object(c.canonical_bytes,old["object_bytes"])
        c=core(7)
        new=emit_unverified_constant_division_v2_object(c,machine_plan=plan(c,7,"mulhi_add_shift",2635249153387078803,2))
        with self.assertRaises(ValueError):
            validate_constant_division_object(c.canonical_bytes,new["object_bytes"])

    def test_structural_and_manifest_boundary(self):
        c=core(7)
        q=plan(c,7,"mulhi_add_shift",2635249153387078803,2)
        obj=emit_unverified_constant_division_v2_object(c,machine_plan=q)["object_bytes"]
        text,binding=bind_x64_leaf_module_object(obj,("divide",))
        start=obj.index(text)
        for i,x in ((12,0xe6),(15,0xd6),(18,0xee),(22,0x39),(26,64),(27,0x90)):
            bad=obj[:start+i]+bytes([x])+obj[start+i+1:]
            with self.subTest(at=i),self.assertRaises(ValueError):
                validate_constant_division_v2_object(c.canonical_bytes,bad)
        for invalid in (plan(c,7,"power_shift",1,2),plan(c,7,"mulhi_add_shift",None,2),
                        plan(c,7,"mulhi_add_shift",0,2),plan(c,7,"power_shift",None,65)):
            with tempfile.TemporaryDirectory() as folder,self.assertRaises(ValueError):
                out=Path(folder)/"bad.o"
                try:build_verified_constant_division_v2_object(c,out,machine_plan=invalid)
                finally:self.assertFalse(out.exists())

    @unittest.skipUnless(shutil.which("cc") and os.uname().machine=="x86_64","actual Linux x64 linker required")
    def test_loaded_actual_equal_source_for_ten_divisors(self):
        rng=random.Random(1427)
        values=[0,1,2,3,4,5,6,7,8,9,10,MAX,MAX-1,MAX-2,MAX>>1,1<<63]
        values += [rng.getrandbits(64) for _ in range(4096)]
        for d,v,m,s in SPECS:
            with self.subTest(divisor=d),tempfile.TemporaryDirectory() as folder:
                c=core(d);q=plan(c,d,v,m,s);obj=Path(folder)/"leaf.o"
                r=build_verified_constant_division_v2_object(c,obj,machine_plan=q)
                self.assertEqual(r["status"],"verified_object_published_not_executed")
                so=Path(folder)/"leaf.so"
                subprocess.run(["cc","-shared","-o",str(so),str(obj)],check=True,capture_output=True)
                lib=ctypes.CDLL(str(so));f=lib.divide
                f.argtypes=[ctypes.c_uint64];f.restype=ctypes.c_uint64
                text,_=bind_x64_leaf_module_object(obj.read_bytes(),("divide",))
                self.assertEqual(ctypes.string_at(ctypes.cast(f,ctypes.c_void_p).value,len(text)),text)
                self.assertEqual([f(x) for x in values],[x//d for x in values])

if __name__=="__main__":
    unittest.main()
