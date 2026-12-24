"""PE/parser/host refusal controls only; synthetic rows never denote actual Windows."""
import json,platform,struct,tempfile,unittest
from pathlib import Path
from experiments.hia_win64_constant_division_20261224 import qualify as q
from tools.qualify_hia_windows_x64_constant_division import prepare,verify_inputs,qualify,windows_native_commands
from tests.test_hia_windows_x64_constant_division_plan import core,plan,TARGET
from hepta.hia_windows_x64_constant_division_plan import emit_unverified_windows_x64_constant_division_object
from hepta.hia_windows_x64_scalar_validation import bind_windows_x64_scalar_object


def synthetic_pe(text):
 data=bytearray(0x600);data[:2]=b'MZ';struct.pack_into('<I',data,0x3c,0x80);data[0x80:0x84]=b'PE\0\0'
 struct.pack_into('<HHIIIHH',data,0x84,0x8664,2,0,0,0,240,2);opt=0x98;struct.pack_into('<H',data,opt,0x20b);struct.pack_into('<I',data,opt+108,16);struct.pack_into('<II',data,opt+112,0x2000,0x200)
 sec=opt+240;struct.pack_into('<8sIIIIIIHHI',data,sec,b'.text',0x200,0x1000,0x200,0x200,0,0,0,0,0x60000020)
 struct.pack_into('<8sIIIIIIHHI',data,sec+40,b'.edata',0x200,0x2000,0x200,0x400,0,0,0,0,0x40000040)
 struct.pack_into('<IIHHIIIIIII',data,0x400,0,0,0,0,0,1,1,1,0x2040,0x2060,0x2080)
 data[0x200:0x200+len(text)]=text;struct.pack_into('<I',data,0x440,0x1000);struct.pack_into('<I',data,0x460,0x2090);struct.pack_into('<H',data,0x480,0);data[0x490:0x497]=b'divide\0';return bytes(data)

class HostedConstantDivisionControls(unittest.TestCase):
 def setUp(self):
  c=core(4);out=emit_unverified_windows_x64_constant_division_object(c,target=TARGET,version=2,machine_plan=plan(c,2,4,'power_shift',None,2));self.text,_=bind_windows_x64_scalar_object(out['object_bytes'],export='divide');self.pe=synthetic_pe(self.text)
 def test_pe_unique_exact_export_and_mutations(self):
  r=q.bind_pe(self.pe,self.text);self.assertEqual(r['rva'],0x1000);self.assertEqual(r['size'],8)
  for at in (0,0x80,0x84,0x98,0x108,0x200,0x414,0x440,0x460,0x480,0x490):
   with self.subTest(offset=at),self.assertRaises(ValueError):q.bind_pe(self.pe[:at]+bytes([self.pe[at]^1])+self.pe[at+1:],self.text)
  for off,value in ((0x98+240+36,0xe0000020),(0x440,0x2000),(0x414,2)):
   data=bytearray(self.pe);struct.pack_into('<I',data,off,value)
   with self.assertRaises(ValueError):q.bind_pe(bytes(data),self.text)
 def test_synthetic_observation_parser_windows_requires_exact_pe_and_scope(self):
  pe=q.bind_pe(self.pe,self.text);ns=q.values(2,4)
  lines=['HOST native_windows_amd64',f'MAP before 8 {self.text.hex()} RVA 1000 MEM_IMAGE PAGE_EXECUTE_READ']+[f'ROW {i} {n:016x} {n//4:016x} GPR_RSP_HOME_XMM6_15_DF_MXCSR_X87' for i,n in enumerate(ns)]+[f'MAP after 8 {self.text.hex()} RVA 1000 MEM_IMAGE PAGE_EXECUTE_READ',f'PASS 2 4 {len(ns)} native_windows_amd64']
  raw=('\n'.join(lines)+'\n').encode();self.assertEqual(q.verify_raw(raw,2,4,self.text,host='native_windows_amd64',pe=pe)['actual_calls'],len(ns))
  with self.assertRaises(ValueError):q.verify_raw(raw,2,4,self.text,host='native_windows_amd64')
  for bad in (raw.replace(b'RVA 1000',b'RVA 1001',1),raw.replace(b'PAGE_EXECUTE_READ',b'PAGE_EXECUTE_READWRITE',1),raw.replace(b'ROW 0 ',b'ROW 1 ',1),raw.replace(b'GPR_RSP_HOME_XMM6_15_DF_MXCSR_X87',b'GPR',1),raw+b'extra\n'):
   with self.assertRaises(ValueError):q.verify_raw(bad,2,4,self.text,host='native_windows_amd64',pe=pe)
 @unittest.skipUnless(platform.system()=='Linux' and platform.machine()=='x86_64','Linux bundle preparation only')
 def test_exact_proof_bundle_and_tamper_refusal(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d);source={'commit':'a'*40,'tree':'b'*40};m=prepare(root,source);self.assertEqual(m['expected_cases'],74158);self.assertFalse(m['native_windows_execution_observed']);verify_inputs(root,source)
   p=root/'leaf00.obj';b=p.read_bytes();p.write_bytes(b+b'\0')
   with self.assertRaises(ValueError):verify_inputs(root,source,reprove=False)
   p.write_bytes(b);p=root/'leaf00.cases.bin';b=p.read_bytes();p.write_bytes(b[:-1]+bytes([b[-1]^1]))
   with self.assertRaises(ValueError):verify_inputs(root,source,reprove=False)
 @unittest.skipUnless(platform.system()!='Windows','non-Windows host refusal')
 def test_linux_cannot_claim_native_windows(self):
  with self.assertRaisesRegex(ValueError,'actual requested host required'):qualify(Path('.'),Path('.'),{},mode='windows')
 def test_msvc_compile_is_observer_only_and_original_coff_link_only(self):
  work=Path('isolated');caller=work/'observer.obj';original=Path('proof-bundle')/'direct.obj';exe=work/'observer.exe'
  compile_cmd,link_cmd=windows_native_commands('cl.exe','link.exe',work,caller,original,exe)
  self.assertEqual(compile_cmd[0],'cl.exe');self.assertIn('/c',compile_cmd);self.assertNotIn(original,compile_cmd);self.assertNotIn(caller,compile_cmd)
  self.assertEqual(sum(1 for x in compile_cmd if isinstance(x,Path) and x.suffix=='.c'),1)
  self.assertEqual(link_cmd[0],'link.exe');self.assertIn('/MACHINE:X64',link_cmd);self.assertIn('/EXPORT:divide',link_cmd)
  self.assertEqual(link_cmd.count(original),1);self.assertIn(caller,link_cmd);self.assertIn(work/'driver.obj',link_cmd)
 def test_separate_workflow_and_observer_contract_static_shape(self):
  root=Path(__file__).resolve().parents[1];w=(root/'.github/workflows/hia-windows-x64-coff-constant-division.yml').read_text();self.assertIn('runs-on: windows-2025',w);self.assertIn('needs: prepare-coff',w);self.assertIn('contents: read',w);self.assertIn('persist-credentials: false',w);self.assertIn('z3-solver==4.15.4.0',w);self.assertNotIn('write-all',w)
  a=(root/'experiments/hia_win64_constant_division_20261224/observe_windows.asm').read_text();self.assertEqual(a.count('.pushreg '),8);self.assertEqual(a.count('.savexmm128 '),10);self.assertEqual(a.count('call r11'),1)
  driver=(root/'experiments/hia_win64_constant_division_20261224/driver.c').read_text()
  for marker in ('IsWow64Process2','IMAGE_FILE_MACHINE_AMD64','MEM_IMAGE','PAGE_EXECUTE_READ','GetProcAddress','mprotect','caller home-space','Win64 XMM6..15'):self.assertIn(marker,driver)
if __name__=='__main__':unittest.main()
