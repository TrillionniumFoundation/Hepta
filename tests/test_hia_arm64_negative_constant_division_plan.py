"""Negative denominator exact quotient and independently decoded checked MIN/-1 exception."""
import json,struct,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from tests.test_hia_arm64_signed_constant_division_plan import core,plan as positive_plan,TARGETS
from hepta.hia_program_runtime import execute_program,HIAProgramTrap
from hepta.hia_arm64_negative_constant_division_plan import PLAN_SCHEMA,emit_unverified_arm64_negative_constant_division_object,build_verified_arm64_negative_constant_division_object
from hepta.hia_arm64_negative_constant_division_validation import validate_arm64_negative_constant_division_object,BRK_IMMEDIATE
from hepta.hia_arm64_signed_constant_division_plan import emit_unverified_arm64_signed_constant_division_object
from hepta.hia_arm64_signed_constant_division_validation import validate_arm64_signed_constant_division_object
from hepta.hia_arm64_scalar_module_validation import bind_arm64_scalar_module_object
from hepta.hia_arm64_constant_division_validation import Arm64ConstantDivisionRejected
from experiments.hia_arm64_negative_constant_division_20261224.qualify import SPECS,values,oracle,expected_cases,MIN,MAX

def plan(c,d,v,m,s,b,target):
 p={'schema':PLAN_SCHEMA,'target':target,'core_sha256':c.sha256,'function':'signed_divide','divisor':d,'variant':v}
 if m is not None:p['magic']=m
 if s is not None:p['shift']=s
 if b is not None:p['bias_shift']=b
 return json.dumps(p).encode()

class NegativeConstantDivisionTests(unittest.TestCase):
 def test_every_supplied_object_and_complete_signed_input_proof(self):
  for target in TARGETS:
   for d,v,m,s,b in SPECS:
    with self.subTest(target=target,divisor=d),tempfile.TemporaryDirectory() as folder:
     c=core(d);dest=Path(folder)/'leaf.o';r=build_verified_arm64_negative_constant_division_object(c,dest,target=target,machine_plan=plan(c,d,v,m,s,b,target));proof=validate_arm64_negative_constant_division_object(c.canonical_bytes,dest.read_bytes(),target=target)
     self.assertTrue(proof['ok']);self.assertEqual(proof,r['proof']);self.assertTrue(all(o['result']==o['expected'] for o in proof['obligations']))
     self.assertEqual((proof['decoded_variant'],proof['decoded_magic_u64_decimal'],proof['decoded_shift'],proof['decoded_bias_shift']),(v,str(m) if m is not None else None,s,b))
     self.assertEqual(proof['abi']['trap_site_offset'],20 if d==-1 else None);self.assertTrue(proof['abi']['nzcv_preserved']);self.assertFalse(proof['scope']['producer_used']);self.assertFalse(proof['scope']['plan_used'])
     self.assertEqual(MIN in values(d),d!=-1);self.assertIn(d,values(d) if d!=-1 else values(d));self.assertEqual(list(struct.iter_unpack('<qq',expected_cases(d))),[(n,oracle(n,d)) for n in values(d)])
     if d==-1:self.assertEqual(proof['abi']['trap_brk_immediate'],BRK_IMMEDIATE);self.assertEqual(proof['abi']['control_paths'],2)
 def test_legal_wrong_bias_shift_magic_are_sat_refuted(self):
  cases=((-2,'negated_power_bias_shift',None,1,62),(-4,'negated_power_bias_shift',None,1,62),(MIN,'negated_power_bias_shift',None,62,2),
         (-3,'negated_abs_mulhi_shift',12297829382473034410,1,None),(-7,'negated_abs_mulhi_add_shift',2635249153387078802,2,None),(-7,'negated_abs_mulhi_add_shift',2635249153387078803,3,None))
  for target in TARGETS:
   for d,v,m,s,b in cases:
    with self.subTest(target=target,divisor=d,variant=v,shift=s,bias=b),tempfile.TemporaryDirectory() as folder:
     c=core(d);p=plan(c,d,v,m,s,b,target);obj=emit_unverified_arm64_negative_constant_division_object(c,target=target,machine_plan=p);proof=validate_arm64_negative_constant_division_object(c.canonical_bytes,obj['object_bytes'],target=target)
     self.assertFalse(proof['ok']);self.assertEqual(proof['obligations'][-1]['result'],'sat');n=int(proof['obligations'][-1]['counterexample_signed_decimal']);a=abs(n)
     if v=='negated_power_bias_shift':observed=-((n+(((1<<64)-1)>>b if n<0 else 0))>>s)
     else:
      hi=(a*m)>>64;q=hi>>s if v=='negated_abs_mulhi_shift' else (hi+((a-hi)>>1))>>s;observed=q if n<0 else -q
     self.assertNotEqual(observed,oracle(n,d));dest=Path(folder)/'refused.o'
     with self.assertRaises(Arm64ConstantDivisionRejected):build_verified_arm64_negative_constant_division_object(c,dest,target=target,machine_plan=p)
     self.assertFalse(dest.exists())
 def test_checked_minus_one_trap_target_guard_and_native_mutants_refused(self):
  for target in TARGETS:
   c=core(-1);p=plan(c,-1,'checked_negate_minus_one',None,None,None,target);obj=emit_unverified_arm64_negative_constant_division_object(c,target=target,machine_plan=p)['object_bytes'];text,binding=bind_arm64_scalar_module_object(obj,('signed_divide',),target);at=binding['text_file_offset']
   # Wrong literal, EOR register, CBZ Rt, CBZ target normal return, CBNZ,
   # NEG flag-setting bit, missing RET, wrong BRK immediate, missing BRK.
   for index,new in ((0,0xd2f00029),(1,0xca090008),(2,0xb4000068),(2,0xb4000049),(2,0xb5000069),(3,0xeb0003e0),(4,0xd503201f),(5,0xd4200000),(5,0xd65f03c0)):
    with self.subTest(target=target,index=index,word=new),self.assertRaises(ValueError):
     bad=obj[:at+4*index]+struct.pack('<I',new)+obj[at+4*index+4:];validate_arm64_negative_constant_division_object(c.canonical_bytes,bad,target=target)
   with self.assertRaises(ValueError):validate_arm64_negative_constant_division_object(core(-2).canonical_bytes,obj,target=target)
   with self.assertRaises(ValueError):emit_unverified_arm64_negative_constant_division_object(c,target=target,machine_plan=plan(c,-1,'negated_power_bias_shift',None,1,63,target))
  with self.assertRaisesRegex(HIAProgramTrap,'signed minimum divided by minus one'):execute_program(core(-1),'signed_divide',[MIN])
  self.assertEqual(execute_program(core(-1),'signed_divide',[MIN+1])['result'],MAX)
  self.assertEqual(execute_program(core(MIN),'signed_divide',[MIN])['result'],1)
  self.assertEqual(execute_program(core(-3),'signed_divide',[7])['result'],-2)
  self.assertEqual(execute_program(core(-3),'signed_divide',[-7])['result'],2)
 def test_zero_positive_and_old_positive_signed_profile_mutually_refused(self):
  for target in TARGETS:
   for d in (0,1,2,MAX):
    c=core(d)
    with tempfile.TemporaryDirectory() as folder:
     dest=Path(folder)/'refused.o';p=plan(c,d,'checked_negate_minus_one',None,None,None,target)
     with self.assertRaisesRegex(ValueError,'negative signed nonzero divisor only'):build_verified_arm64_negative_constant_division_object(c,dest,target=target,machine_plan=p)
     self.assertFalse(dest.exists())
   c=core(2);obj=emit_unverified_arm64_signed_constant_division_object(c,target=target,machine_plan=positive_plan(c,2,'power_bias_shift',None,1,63,target))['object_bytes']
   with self.assertRaises(ValueError):validate_arm64_negative_constant_division_object(c.canonical_bytes,obj,target=target)
   c=core(-2);obj=emit_unverified_arm64_negative_constant_division_object(c,target=target,machine_plan=plan(c,-2,'negated_power_bias_shift',None,1,63,target))['object_bytes']
   with self.assertRaises(ValueError):validate_arm64_signed_constant_division_object(c.canonical_bytes,obj,target=target)
   with self.assertRaises(ValueError):validate_arm64_negative_constant_division_object(c.canonical_bytes,obj,target=TARGETS[1-TARGETS.index(target)])
  with self.assertRaisesRegex(HIAProgramTrap,'integer divisor is zero'):execute_program(core(0),'signed_divide',[MIN])
 def test_complete_nontrap_decoder_and_create_only_plan_controls(self):
  for target in TARGETS:
   c=core(-7);p=plan(c,-7,'negated_abs_mulhi_add_shift',2635249153387078803,2,None,target);obj=emit_unverified_arm64_negative_constant_division_object(c,target=target,machine_plan=p)['object_bytes'];text,binding=bind_arm64_scalar_module_object(obj,('signed_divide',),target);at=binding['text_file_offset'];n=len(text)//4
   for index,change in ((0,1),(1,1<<5),(2,1<<29),(3,1),(n-8,1),(n-7,1<<29),(n-6,1<<22),(n-5,1),(n-4,1),(n-3,1<<29),(n-2,1<<29),(n-1,1<<5)):
    with self.subTest(target=target,index=index),self.assertRaises(ValueError):
     word=struct.unpack_from('<I',obj,at+4*index)[0]^change;bad=obj[:at+4*index]+struct.pack('<I',word)+obj[at+4*index+4:];validate_arm64_negative_constant_division_object(c.canonical_bytes,bad,target=target)
   with patch.dict('os.environ',{'HEPTA_HIA_TEST_MANIFEST':'selected'}),self.assertRaises(ValueError):emit_unverified_arm64_negative_constant_division_object(c,target=target,machine_plan=p)
  c=core(-2);target=TARGETS[0];valid=plan(c,-2,'negated_power_bias_shift',None,1,63,target)
  with tempfile.TemporaryDirectory() as folder:
   dest=Path(folder)/'leaf.o'
   for p in (plan(c,-2,'checked_negate_minus_one',None,None,None,target),plan(c,-2,'negated_power_bias_shift',None,0,63,target),plan(c,-2,'negated_power_bias_shift',None,1,64,target),plan(c,-2,'negated_power_bias_shift',1,1,63,target),plan(c,-2,'negated_abs_mulhi_shift',0,0,None,target),plan(c,-2,'negated_abs_mulhi_shift',1<<64,0,None,target)):
    with self.assertRaises(ValueError):build_verified_arm64_negative_constant_division_object(c,dest,target=target,machine_plan=p)
    self.assertFalse(dest.exists())
   dest.write_bytes(b'original')
   with self.assertRaises(ValueError):build_verified_arm64_negative_constant_division_object(c,dest,target=target,machine_plan=valid)
   self.assertEqual(dest.read_bytes(),b'original');dest.unlink();dest.symlink_to(Path(folder)/'missing')
   with self.assertRaises(ValueError):build_verified_arm64_negative_constant_division_object(c,dest,target=target,machine_plan=valid)
   self.assertTrue(dest.is_symlink())

if __name__=='__main__':unittest.main()
