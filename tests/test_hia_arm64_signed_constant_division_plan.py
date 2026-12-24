"""Positive-only signed checked divide, exact native bytes and all-input proof controls."""
import json,struct,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import execute_program,HIAProgramTrap
from hepta.hia_arm64_signed_constant_division_plan import PLAN_SCHEMA,emit_unverified_arm64_signed_constant_division_object,build_verified_arm64_signed_constant_division_object
from hepta.hia_arm64_signed_constant_division_validation import validate_arm64_signed_constant_division_object
from hepta.hia_arm64_constant_division_validation import Arm64ConstantDivisionRejected,validate_arm64_constant_division_object
from hepta.hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
from hepta.hia_arm64_constant_division_plan import emit_unverified_arm64_constant_division_object
from tests.test_hia_x64_constant_division_plan import core as unsigned_core
from tests.test_hia_arm64_constant_division_plan import plan as unsigned_plan,TARGETS
from experiments.hia_arm64_signed_constant_division_20261224.qualify import SPECS,values,oracle,expected_cases,MIN,MAX


def core(d):
 return assemble_program(f'''hia-asm.v1 hepta.hia.program.v8 signed_constant_division
fn signed_divide(v0:i64) -> (i64) effects(trap) entry(b0)
block b0(v0:i64)
  v1:i64 = const() {{"value":{d}}}
  v2:i64 = int.div.checked(v0,v1)
  ret(v2)
end
''')

def plan(c,d,v,m,s,b,target):
 p={'schema':PLAN_SCHEMA,'target':target,'core_sha256':c.sha256,'function':'signed_divide','divisor':d,'variant':v}
 if m is not None:p['magic']=m
 if s is not None:p['shift']=s
 if b is not None:p['bias_shift']=b
 return json.dumps(p).encode()


class SignedConstantDivisionTests(unittest.TestCase):
 def test_complete_supplied_objects_and_all_signed_input_proof_both_targets(self):
  for target in TARGETS:
   for d,v,m,s,b in SPECS:
    with self.subTest(target=target,divisor=d),tempfile.TemporaryDirectory() as folder:
     c=core(d);dest=Path(folder)/'leaf.o';receipt=build_verified_arm64_signed_constant_division_object(c,dest,target=target,machine_plan=plan(c,d,v,m,s,b,target));proof=validate_arm64_signed_constant_division_object(c.canonical_bytes,dest.read_bytes(),target=target)
     self.assertTrue(proof['ok']);self.assertEqual(proof,receipt['proof']);self.assertEqual([o['result'] for o in proof['obligations']],['sat','sat']+['unsat']*(4 if v.startswith('abs_') else 2))
     self.assertEqual((proof['decoded_variant'],proof['decoded_magic_u64_decimal'],proof['decoded_shift'],proof['decoded_bias_shift']),(v,str(m) if m is not None else None,s,b))
     self.assertFalse(proof['scope']['producer_used']);self.assertFalse(proof['scope']['plan_used']);self.assertTrue(proof['abi']['nzcv_preserved']);self.assertEqual(proof['abi']['memory_accesses'],0)
     self.assertIn(MIN,values(d));self.assertIn(-d,values(d));self.assertIn(-d+1,values(d));self.assertIn(d,values(d));self.assertIn(d-1,values(d));self.assertEqual(list(struct.iter_unpack('<qq',expected_cases(d))),[(n,oracle(n,d)) for n in values(d)])
 def test_legal_wrong_rounding_shift_magic_refuted_before_publication(self):
  cases=((2,'identity',None,None,None),(2,'power_bias_shift',None,1,62),(4,'power_bias_shift',None,1,62),(3,'abs_mulhi_shift',12297829382473034410,1,None),
         (7,'abs_mulhi_add_shift',2635249153387078802,2,None),(7,'abs_mulhi_add_shift',2635249153387078803,3,None))
  for target in TARGETS:
   for d,v,m,s,b in cases:
    with self.subTest(target=target,d=d,variant=v,shift=s,bias=b),tempfile.TemporaryDirectory() as folder:
     c=core(d);p=plan(c,d,v,m,s,b,target);obj=emit_unverified_arm64_signed_constant_division_object(c,target=target,machine_plan=p);r=validate_arm64_signed_constant_division_object(c.canonical_bytes,obj['object_bytes'],target=target)
     self.assertFalse(r['ok']);self.assertEqual(r['obligations'][-1]['result'],'sat');n=int(r['obligations'][-1]['counterexample_signed_decimal']);q=abs(n);hi=0 if m is None else (q*m)>>64
     if v=='identity':observed=n
     elif v=='power_bias_shift':observed=(n+(((1<<64)-1)>>b if n<0 else 0))>>s
     else:
      quotient=hi>>s if v=='abs_mulhi_shift' else (hi+((q-hi)>>1))>>s;observed=-quotient if n<0 else quotient
     self.assertNotEqual(observed,oracle(n,d));dest=Path(folder)/'refused.o'
     with self.assertRaises(Arm64ConstantDivisionRejected):build_verified_arm64_signed_constant_division_object(c,dest,target=target,machine_plan=p)
     self.assertFalse(dest.exists())
 def test_negative_and_zero_denominator_refusal_and_original_min_minus_one_trap(self):
  for d in (-1,-2,0,MIN):
   c=core(d)
   for target in TARGETS:
    with tempfile.TemporaryDirectory() as folder:
     dest=Path(folder)/'refused.o';p=plan(c,d,'identity',None,None,None,target)
     with self.assertRaisesRegex(ValueError,'positive nonzero signed divisor only'):build_verified_arm64_signed_constant_division_object(c,dest,target=target,machine_plan=p)
     self.assertFalse(dest.exists())
  with self.assertRaisesRegex(HIAProgramTrap,'signed minimum divided by minus one'):execute_program(core(-1),'signed_divide',[MIN])
  with self.assertRaisesRegex(HIAProgramTrap,'integer divisor is zero'):execute_program(core(0),'signed_divide',[MIN])
  self.assertEqual(execute_program(core(1),'signed_divide',[MIN])['result'],MIN)
  self.assertEqual(execute_program(core(3),'signed_divide',[-7])['result'],-2)
 def test_actual_structural_mutations_unsigned_profile_target_and_plan_boundary(self):
  for target in TARGETS:
   c=core(7);p=plan(c,7,'abs_mulhi_add_shift',2635249153387078803,2,None,target);obj=emit_unverified_arm64_signed_constant_division_object(c,target=target,machine_plan=p)['object_bytes'];text,binding=bind_arm64_scalar_module_object(obj,('signed_divide',),target);at=binding['text_file_offset'];n=len(text)//4
   for index,mask in ((0,1),(1,1<<5),(2,1<<29),(3,1),(n-7,1),(n-6,1<<29),(n-5,1<<22),(n-4,1),(n-3,1),(n-2,1<<29),(n-1,1<<5)):
    with self.subTest(target=target,index=index),self.assertRaises(ValueError):
     w=struct.unpack_from('<I',obj,at+4*index)[0]^mask;bad=obj[:at+4*index]+struct.pack('<I',w)+obj[at+4*index+4:];validate_arm64_signed_constant_division_object(c.canonical_bytes,bad,target=target)
   with self.assertRaises(ValueError):validate_arm64_signed_constant_division_object(c.canonical_bytes,obj,target=TARGETS[1-TARGETS.index(target)])
   with self.assertRaises(ValueError):validate_arm64_constant_division_object(c.canonical_bytes,obj,target=target)
   u=unsigned_core(10);unsigned=emit_unverified_arm64_constant_division_object(u,target=target,machine_plan=unsigned_plan(u,10,14757395258967641293,3,target))
   with self.assertRaises(ValueError):validate_arm64_signed_constant_division_object(u.canonical_bytes,unsigned['object_bytes'],target=target)
   with patch.dict('os.environ',{'HEPTA_HIA_TEST_MANIFEST':'selected'}),self.assertRaises(ValueError):emit_unverified_arm64_signed_constant_division_object(c,target=target,machine_plan=p)
  c=core(2);target=TARGETS[0];correct=plan(c,2,'power_bias_shift',None,1,63,target);obj=emit_unverified_arm64_signed_constant_division_object(c,target=target,machine_plan=correct)['object_bytes'];text,binding=bind_arm64_scalar_module_object(obj,('signed_divide',),target);at=binding['text_file_offset']
  # Replace arithmetic final shift with logical shift (not signed truncation).
  w=struct.unpack_from('<I',obj,at+12)[0]^0x40000000;bad=obj[:at+12]+struct.pack('<I',w)+obj[at+16:]
  with self.assertRaises(ValueError):validate_arm64_signed_constant_division_object(c.canonical_bytes,bad,target=target)
  with tempfile.TemporaryDirectory() as folder:
   dest=Path(folder)/'leaf.o'
   for p in (plan(c,2,'power_bias_shift',None,0,63,target),plan(c,2,'power_bias_shift',None,1,64,target),plan(c,2,'power_bias_shift',1,1,63,target),plan(c,2,'abs_mulhi_shift',0,0,None,target),plan(c,2,'abs_mulhi_shift',1<<64,0,None,target),plan(c,2,'identity',None,None,None,TARGETS[1])):
    with self.assertRaises(ValueError):build_verified_arm64_signed_constant_division_object(c,dest,target=target,machine_plan=p)
    self.assertFalse(dest.exists())
   dest.write_bytes(b'original');
   with self.assertRaises(ValueError):build_verified_arm64_signed_constant_division_object(c,dest,target=target,machine_plan=correct)
   self.assertEqual(dest.read_bytes(),b'original');dest.unlink();dest.symlink_to(Path(folder)/'missing')
   with self.assertRaises(ValueError):build_verified_arm64_signed_constant_division_object(c,dest,target=target,machine_plan=correct)
   self.assertTrue(dest.is_symlink())

if __name__=='__main__':unittest.main()
