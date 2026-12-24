"""Exact #1433 ten explicit plans and three full-width boundary add-back plans."""
import json,struct,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from tests.test_hia_x64_constant_division_plan import core
from tests.test_hia_arm64_constant_division_plan import TARGETS,plan as v1_plan
from hepta.hia_arm64_constant_division_plan import emit_unverified_arm64_constant_division_object
from hepta.hia_arm64_constant_division_validation import Arm64ConstantDivisionRejected,validate_arm64_constant_division_object
from hepta.hia_arm64_constant_division_v2_plan import PLAN_SCHEMA,emit_unverified_arm64_constant_division_v2_object,build_verified_arm64_constant_division_v2_object
from hepta.hia_arm64_constant_division_v2_validation import validate_arm64_constant_division_v2_object
from hepta.hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
from experiments.hia_arm64_constant_division_v2_20261224.qualify import SPECS,ORIGINAL_SPECS,EXTRA_SPECS,original_values,values,expected_cases,Q


def plan(c,d,v,m,s,target):
    p={'schema':PLAN_SCHEMA,'target':target,'core_sha256':c.sha256,'function':'divide','divisor':d,'variant':v,'shift':s}
    if m is not None:p['magic']=m
    return json.dumps(p).encode()


class Arm64ConstantDivisionV2Tests(unittest.TestCase):
    def test_each_original_and_full_width_plan_both_targets(self):
        for target in TARGETS:
            for d,v,m,s in SPECS:
                with self.subTest(target=target,divisor=d),tempfile.TemporaryDirectory() as folder:
                    c=core(d);p=plan(c,d,v,m,s,target);path=Path(folder)/'leaf.o'
                    receipt=build_verified_arm64_constant_division_v2_object(c,path,target=target,machine_plan=p)
                    proof=validate_arm64_constant_division_v2_object(c.canonical_bytes,path.read_bytes(),target=target)
                    self.assertTrue(proof['ok']);self.assertEqual(proof,receipt['proof'])
                    self.assertEqual([x['result'] for x in proof['obligations']],['sat','unsat','unsat'])
                    self.assertEqual((proof['decoded_variant'],proof['decoded_magic'],proof['decoded_shift']),(v,m,s))
                    self.assertEqual(proof['abi']['gpr_writes'],[0] if m is None else [0,9,10]);self.assertTrue(proof['abi']['nzcv_preserved'])
                    self.assertFalse(proof['scope']['producer_used']);self.assertFalse(proof['scope']['plan_used'])
                    chunks=0 if m is None else sum(bool((m>>(16*i))&0xffff) for i in range(4))
                    self.assertEqual(receipt['text_bytes'],8 if m is None else 4*(chunks+5))
    def test_legally_encoded_wrong_plans_refuted_without_publication(self):
        cases=((4,'power_shift',None,1),(7,'mulhi_add_shift',2635249153387078802,2),
               (7,'mulhi_add_shift',2635249153387078803,3),(9223372036854775807,'mulhi_add_shift',2,62),
               (18446744073709551615,'mulhi_add_shift',1,63))
        for target in TARGETS:
            for d,v,m,s in cases:
                with self.subTest(target=target,divisor=d,magic=m,shift=s),tempfile.TemporaryDirectory() as folder:
                    c=core(d);p=plan(c,d,v,m,s,target);obj=emit_unverified_arm64_constant_division_v2_object(c,target=target,machine_plan=p)
                    proof=validate_arm64_constant_division_v2_object(c.canonical_bytes,obj['object_bytes'],target=target)
                    self.assertFalse(proof['ok']);self.assertEqual(proof['obligations'][-1]['result'],'sat')
                    n=int(proof['obligations'][-1]['counterexample']);h=0 if m is None else (n*m)>>64
                    got=n>>s if m is None else (h+((n-h)>>1))>>s;self.assertNotEqual(got,n//d)
                    dest=Path(folder)/'refuse.o'
                    with self.assertRaises(Arm64ConstantDivisionRejected):build_verified_arm64_constant_division_v2_object(c,dest,target=target,machine_plan=p)
                    self.assertFalse(dest.exists())
    def test_v1_and_v2_disjoint_and_structure_refused(self):
        for target in TARGETS:
            c=core(10);v1=emit_unverified_arm64_constant_division_object(c,target=target,machine_plan=v1_plan(c,10,14757395258967641293,3,target))
            with self.assertRaises(ValueError):validate_arm64_constant_division_v2_object(c.canonical_bytes,v1['object_bytes'],target=target)
            c=core(7);p=plan(c,7,'mulhi_add_shift',2635249153387078803,2,target)
            v2=emit_unverified_arm64_constant_division_v2_object(c,target=target,machine_plan=p);obj=v2['object_bytes']
            with self.assertRaises(ValueError):validate_arm64_constant_division_object(c.canonical_bytes,obj,target=target)
            text,binding=bind_arm64_scalar_module_object(obj,('divide',),target);off=binding['text_file_offset'];n=len(text)//4
            controls=((0,1),(n-5,1),(n-4,1<<29),(n-3,1<<22),(n-3,1<<10),(n-2,1),(n-1,1<<5))
            for index,change in controls:
                with self.subTest(target=target,index=index,change=change),self.assertRaises(ValueError):
                    word=struct.unpack_from('<I',obj,off+4*index)[0]^change
                    mutant=obj[:off+4*index]+struct.pack('<I',word)+obj[off+4*index+4:]
                    validate_arm64_constant_division_v2_object(c.canonical_bytes,mutant,target=target)
            with self.assertRaises(ValueError):validate_arm64_constant_division_v2_object(c.canonical_bytes,obj,target=TARGETS[1-TARGETS.index(target)])
    def test_plan_source_target_selection_new_path_and_literal_scope(self):
        c=core(7);target=TARGETS[0];valid=plan(c,7,'mulhi_add_shift',2635249153387078803,2,target)
        with tempfile.TemporaryDirectory() as folder:
            dest=Path(folder)/'leaf.o'
            for p in (plan(c,7,'power_shift',1,2,target),plan(c,7,'mulhi_add_shift',None,2,target),plan(c,7,'mulhi_add_shift',0,2,target),
                      plan(c,7,'power_shift',None,64,target),plan(c,7,'mulhi_add_shift',True,2,target),plan(c,7,'mulhi_add_shift',1<<64,2,target),
                      plan(c,7,'mulhi_add_shift',2635249153387078803,2,TARGETS[1]),plan(core(14),14,'mulhi_add_shift',2635249153387078803,3,target)):
                with self.subTest(plan=p),self.assertRaises(ValueError):build_verified_arm64_constant_division_v2_object(c,dest,target=target,machine_plan=p)
                self.assertFalse(dest.exists())
            for d in (0,1):
                with self.assertRaises(ValueError):build_verified_arm64_constant_division_v2_object(core(d),dest,target=target,machine_plan=plan(core(d),d,'power_shift',None,0,target))
            with patch.dict('os.environ',{'HEPTA_HIA_TEST_MANIFEST':'selected'}),self.assertRaises(ValueError):emit_unverified_arm64_constant_division_v2_object(c,target=target,machine_plan=valid)
            dest.write_bytes(b'original')
            with self.assertRaises(ValueError):build_verified_arm64_constant_division_v2_object(c,dest,target=target,machine_plan=valid)
            self.assertEqual(dest.read_bytes(),b'original');dest.unlink();dest.symlink_to(Path(folder)/'missing')
            with self.assertRaises(ValueError):build_verified_arm64_constant_division_v2_object(c,dest,target=target,machine_plan=valid)
            self.assertTrue(dest.is_symlink())
    def test_original_corpus_and_extra_high_divisor_boundaries(self):
        self.assertEqual(len(original_values()),4112);self.assertEqual(len(ORIGINAL_SPECS),10);self.assertEqual(len(EXTRA_SPECS),3)
        for d,variant,magic,s in SPECS:
            with self.subTest(divisor=d):
                rows=values(d);self.assertEqual(rows[:4112],original_values())
                self.assertIn(d,rows);self.assertIn(d-1,rows)
                if d<Q:self.assertIn(d+1,rows)
                self.assertEqual(list(struct.iter_unpack('<QQ',expected_cases(d))),[(n,n//d) for n in rows])
                if d in (9223372036854775807,100000000000000003):
                    p,r=divmod(1<<(64+s),d);self.assertGreaterEqual(d-r,1<<s)
                    self.assertEqual((2*p+(2*r//d)+1)&Q,magic)

if __name__=='__main__':unittest.main()
