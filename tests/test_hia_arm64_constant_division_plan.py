"""Exact #1427 canonical source; independent direct ARM64 object controls."""
import json, struct, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_arm64_constant_division_plan import (PLAN_SCHEMA,build_verified_arm64_constant_division_object,
    emit_unverified_arm64_constant_division_object)
from hepta.hia_arm64_constant_division_validation import (Arm64ConstantDivisionRejected,validate_arm64_constant_division_object)
from hepta.hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
from tests.test_hia_x64_constant_division_plan import core as original_core

SPECS=((2,1<<63,0),(3,12297829382473034411,1),(5,14757395258967641293,2),(10,14757395258967641293,3),(16,1<<63,3))
TARGETS=("arm64-apple-macos13","aarch64-linux-android")

def plan(program,divisor,magic,shift,target):
    return json.dumps({"schema":PLAN_SCHEMA,"target":target,"core_sha256":program.sha256,"function":"divide",
                       "divisor":divisor,"magic":magic,"shift":shift}).encode()

class Arm64ConstantDivisionPlanTests(unittest.TestCase):
    def test_five_original_canonical_core_both_target_objects(self):
        for target in TARGETS:
            for d,m,s in SPECS:
                with self.subTest(target=target,divisor=d),tempfile.TemporaryDirectory() as tmp:
                    program=original_core(d); path=Path(tmp)/"exact.o"
                    receipt=build_verified_arm64_constant_division_object(program,path,target=target,machine_plan=plan(program,d,m,s,target))
                    proof=validate_arm64_constant_division_object(program.canonical_bytes,path.read_bytes(),target=target)
                    self.assertTrue(proof["ok"]); self.assertEqual(proof,receipt["proof"])
                    self.assertEqual(proof["core_sha256"],program.sha256)
                    self.assertEqual([x["result"] for x in proof["obligations"]],["sat","unsat","unsat"])
                    self.assertEqual((proof["decoded_magic"],proof["decoded_shift"]),(m,s))
                    self.assertEqual(proof["abi"]["gpr_writes"],[0,9]); self.assertEqual(proof["abi"]["memory_accesses"],0)
                    self.assertFalse(proof["scope"]["plan_used"]);self.assertFalse(proof["scope"]["producer_used"])
                    self.assertEqual(receipt["text_bytes"],16 if d in (2,16) else 28)
    def test_legally_encoded_false_formula_never_published(self):
        for target in TARGETS:
            p=original_core(10)
            for m,s in ((14757395258967641292,3),(14757395258967641293,4)):
                with self.subTest(target=target,magic=m,shift=s),tempfile.TemporaryDirectory() as tmp:
                    supplied=plan(p,10,m,s,target)
                    result=emit_unverified_arm64_constant_division_object(p,target=target,machine_plan=supplied)
                    proof=validate_arm64_constant_division_object(p.canonical_bytes,result["object_bytes"],target=target)
                    self.assertFalse(proof["ok"]);self.assertEqual(proof["obligations"][-1]["result"],"sat")
                    n=int(proof["obligations"][-1]["counterexample"]);self.assertNotEqual(((n*m)>>64)>>s,n//10)
                    dest=Path(tmp)/"refuse.o"
                    with self.assertRaises(Arm64ConstantDivisionRejected):
                        build_verified_arm64_constant_division_object(p,dest,target=target,machine_plan=supplied)
                    self.assertFalse(dest.exists())
    def test_actual_structural_corruption_and_cross_target_refused(self):
        p=original_core(10)
        for target in TARGETS:
            obj=emit_unverified_arm64_constant_division_object(p,target=target,machine_plan=plan(p,10,14757395258967641293,3,target))["object_bytes"]
            text,binding=bind_arm64_scalar_module_object(obj,("divide",),target);at=binding["text_file_offset"]
            for index,change in ((0,1),(1,1<<21),(4,1<<16),(5,1),(6,1<<5),(0,1<<31)):
                with self.subTest(target=target,index=index,change=change):
                    word=struct.unpack_from("<I",obj,at+4*index)[0]^change
                    mutant=obj[:at+4*index]+struct.pack("<I",word)+obj[at+4*index+4:]
                    with self.assertRaises(ValueError):validate_arm64_constant_division_object(p.canonical_bytes,mutant,target=target)
            other=TARGETS[1-TARGETS.index(target)]
            with self.assertRaises(ValueError):validate_arm64_constant_division_object(p.canonical_bytes,obj,target=other)
    def test_invalid_source_target_plan_path_and_native_selection(self):
        p=original_core(10);target=TARGETS[0]
        valid=plan(p,10,14757395258967641293,3,target)
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"exact.o"
            for program,supplied in ((original_core(0),plan(original_core(0),0,1,0,target)),(original_core(1),plan(original_core(1),1,1,0,target)),
                    (p,plan(p,10,0,0,target)),(p,plan(p,10,1,64,target)),(p,plan(p,10,True,0,target)),(p,plan(p,10,1,0,TARGETS[1])),
                    (p,plan(original_core(5),5,14757395258967641293,2,target))):
                with self.subTest(supplied=supplied):
                    with self.assertRaises(ValueError):build_verified_arm64_constant_division_object(program,dest,target=target,machine_plan=supplied)
                    self.assertFalse(dest.exists())
            with self.assertRaises(ValueError):build_verified_arm64_constant_division_object(p,dest,target="aarch64-linux-gnu",machine_plan=valid)
            with patch.dict("os.environ",{"HEPTA_HIA_TEST_MANIFEST":"selected"}):
                with self.assertRaises(ValueError):emit_unverified_arm64_constant_division_object(p,target=target,machine_plan=valid)
            dest.write_bytes(b"retained")
            with self.assertRaises(ValueError):build_verified_arm64_constant_division_object(p,dest,target=target,machine_plan=valid)
            self.assertEqual(dest.read_bytes(),b"retained");dest.unlink();dest.symlink_to(Path(tmp)/"missing")
            with self.assertRaises(ValueError):build_verified_arm64_constant_division_object(p,dest,target=target,machine_plan=valid)
            self.assertTrue(dest.is_symlink())

if __name__=="__main__":unittest.main()
