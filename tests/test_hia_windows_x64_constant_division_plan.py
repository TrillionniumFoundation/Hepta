"""Exact Win64 RCX/REX/COFF v1/v2 object and proof adversarial controls."""
import json,struct,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from tests.test_hia_x64_constant_division_plan import core
from hepta.hia_windows_x64_constant_division_plan import PLAN_SCHEMAS,emit_unverified_windows_x64_constant_division_object,build_verified_windows_x64_constant_division_object
from hepta.hia_windows_x64_constant_division_validation import TARGET,validate_windows_x64_constant_division_object
from hepta.hia_windows_x64_scalar_validation import bind_windows_x64_scalar_object,validate_windows_x64_scalar_object
from hepta.hia_arm64_constant_division_validation import Arm64ConstantDivisionRejected
from experiments.hia_win64_constant_division_20261224.qualify import SPECS,values,corpus,bind_pe


def plan(c,version,d,variant,magic,shift,target=TARGET):
 p={'schema':PLAN_SCHEMAS[version],'target':target,'core_sha256':c.sha256,'function':'divide','divisor':d,'shift':shift}
 if version==2:p['variant']=variant
 if magic is not None:p['magic']=magic
 return json.dumps(p).encode()


class WindowsConstantDivisionPlanTests(unittest.TestCase):
 def test_all_actual_closed_coff_v1_v2_supplied_object_proofs(self):
  for version,d,v,m,s in SPECS:
   with self.subTest(version=version,divisor=d),tempfile.TemporaryDirectory() as folder:
    c=core(d);dest=Path(folder)/'leaf.obj';r=build_verified_windows_x64_constant_division_object(c,dest,target=TARGET,version=version,machine_plan=plan(c,version,d,v,m,s))
    proof=validate_windows_x64_constant_division_object(c.canonical_bytes,dest.read_bytes(),target=TARGET,version=version)
    self.assertEqual(r['proof'],proof);self.assertTrue(proof['ok']);self.assertEqual([x['result'] for x in proof['obligations']],['sat','unsat','unsat'])
    self.assertEqual((proof['decoded_variant'],proof['decoded_magic_u64_decimal'],proof['decoded_shift']),(v,str(m) if m is not None else None,s))
    self.assertEqual(proof['abi']['integer_argument_register'],'RCX');self.assertEqual(proof['abi']['result_register'],'RAX');self.assertTrue(proof['abi']['xmm6_to_xmm15_untouched'])
    self.assertFalse(proof['scope']['producer_used']);self.assertFalse(proof['scope']['plan_used']);self.assertFalse(proof['scope']['native_windows_execution_observed'])
    self.assertEqual(r['text_bytes'],21 if version==1 else 8 if m is None else 28)
    self.assertEqual(list(struct.iter_unpack('<QQ',corpus(version,d))),[(n,n//d) for n in values(version,d)])
 def test_valid_encoding_wrong_math_refuses_create_only_publication(self):
  cases=((1,10,'mulhi_shift',14757395258967641292,3),(1,10,'mulhi_shift',14757395258967641293,4),(2,4,'power_shift',None,1),
         (2,7,'mulhi_add_shift',2635249153387078802,2),(2,7,'mulhi_add_shift',2635249153387078803,3),
         (2,9223372036854775807,'mulhi_add_shift',2,62),(2,18446744073709551615,'mulhi_add_shift',1,63))
  for version,d,v,m,s in cases:
   with self.subTest(version=version,divisor=d,magic=m,shift=s),tempfile.TemporaryDirectory() as folder:
    c=core(d);p=plan(c,version,d,v,m,s);obj=emit_unverified_windows_x64_constant_division_object(c,target=TARGET,version=version,machine_plan=p)
    proof=validate_windows_x64_constant_division_object(c.canonical_bytes,obj['object_bytes'],target=TARGET,version=version)
    self.assertFalse(proof['ok']);self.assertEqual(proof['obligations'][-1]['result'],'sat');n=int(proof['obligations'][-1]['counterexample']);hi=(n*m)>>64 if m is not None else 0
    observed=n>>s if m is None else hi>>s if version==1 else (hi+((n-hi)>>1))>>s;self.assertNotEqual(observed,n//d)
    dest=Path(folder)/'refuse.obj'
    with self.assertRaises(Arm64ConstantDivisionRejected):build_verified_windows_x64_constant_division_object(c,dest,target=TARGET,version=version,machine_plan=p)
    self.assertFalse(dest.exists())
 def test_strict_machine_coff_target_version_and_old_profile_boundaries(self):
  c=core(7);p=plan(c,2,7,'mulhi_add_shift',2635249153387078803,2);obj=emit_unverified_windows_x64_constant_division_object(c,target=TARGET,version=2,machine_plan=p)['object_bytes']
  text,b=bind_windows_x64_scalar_object(obj,export='divide');off=b['exports']['divide']['file_offset']
  for index,new in ((12,0xe7),(15,0xd7),(18,0xef),(22,0x3a),(26,64),(27,0x90)):
   bad=obj[:off+index]+bytes((new,))+obj[off+index+1:]
   with self.subTest(index=index),self.assertRaises(ValueError):validate_windows_x64_constant_division_object(c.canonical_bytes,bad,target=TARGET,version=2)
  for index in (0,2,4,12,16,18,20,36,40,44,52,56,len(obj)-1):
   bad=obj[:index]+bytes((obj[index]^1,))+obj[index+1:]
   with self.subTest(header=index),self.assertRaises(ValueError):validate_windows_x64_constant_division_object(c.canonical_bytes,bad,target=TARGET,version=2)
  with self.assertRaises(ValueError):validate_windows_x64_constant_division_object(c.canonical_bytes,obj,target='x86_64-linux-gnu',version=2)
  with self.assertRaises(ValueError):validate_windows_x64_constant_division_object(c.canonical_bytes,obj,target=TARGET,version=1)
  self.assertFalse(validate_windows_x64_scalar_object(c.canonical_bytes,obj)['ok'])
  c=core(10);p=plan(c,1,10,'mulhi_shift',14757395258967641293,3);obj=emit_unverified_windows_x64_constant_division_object(c,target=TARGET,version=1,machine_plan=p)['object_bytes']
  with self.assertRaises(ValueError):validate_windows_x64_constant_division_object(c.canonical_bytes,obj,target=TARGET,version=2)
  # Explicit SysV input register mutation is never accepted by the Win64 decoder.
  bad=obj[:72]+b'\xe7'+obj[73:]
  with self.assertRaises(ValueError):validate_windows_x64_constant_division_object(c.canonical_bytes,bad,target=TARGET,version=1)
 def test_exact_plan_source_owner_path_refusals(self):
  c=core(7);valid=plan(c,2,7,'mulhi_add_shift',2635249153387078803,2)
  with tempfile.TemporaryDirectory() as folder:
   dest=Path(folder)/'exact.obj'
   for p in (plan(c,2,7,'power_shift',1,2),plan(c,2,7,'mulhi_add_shift',None,2),plan(c,2,7,'mulhi_add_shift',0,2),plan(c,2,7,'mulhi_add_shift',True,2),
       plan(c,2,7,'mulhi_add_shift',1<<64,2),plan(c,2,7,'power_shift',None,64),plan(c,2,7,'mulhi_add_shift',2635249153387078803,2,'linux'),
       plan(core(14),2,14,'mulhi_add_shift',2635249153387078803,3),plan(c,1,7,'mulhi_shift',2635249153387078803,2)):
    with self.assertRaises(ValueError):build_verified_windows_x64_constant_division_object(c,dest,target=TARGET,version=2,machine_plan=p)
    self.assertFalse(dest.exists())
   with patch.dict('os.environ',{'HEPTA_HIA_TEST_MANIFEST':'selected'}),self.assertRaises(ValueError):emit_unverified_windows_x64_constant_division_object(c,target=TARGET,version=2,machine_plan=valid)
   for d in (0,1):
    with self.assertRaises(ValueError):build_verified_windows_x64_constant_division_object(core(d),dest,target=TARGET,version=2,machine_plan=plan(core(d),2,d,'power_shift',None,0))
   dest.write_bytes(b'original')
   with self.assertRaises(ValueError):build_verified_windows_x64_constant_division_object(c,dest,target=TARGET,version=2,machine_plan=valid)
   self.assertEqual(dest.read_bytes(),b'original');dest.unlink();dest.symlink_to(Path(folder)/'missing')
   with self.assertRaises(ValueError):build_verified_windows_x64_constant_division_object(c,dest,target=TARGET,version=2,machine_plan=valid)
   self.assertTrue(dest.is_symlink())

if __name__=='__main__':unittest.main()
