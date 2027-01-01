"""Real inert POSIX shell argument-roundtrip controls for the captured Device.shell.
No adb, SSH, APK, Android device or project code is executed.
"""
import ast,hashlib,json,os,shlex,signal,subprocess,sys,tempfile,types,unittest
from pathlib import Path
ROOT=Path('/tmp/hia-core-c7-android-preparation-a79e-r1')
MODE=sys.argv[1];SOURCE=ROOT/('device.py' if MODE=='before' else 'device_shell_fixed.py')
RAW=SOURCE.read_bytes();TREE=ast.parse(RAW)
CLASS=next(n for n in TREE.body if isinstance(n,ast.ClassDef) and n.name=='Device')
SHELL=next(n for n in CLASS.body if isinstance(n,ast.FunctionDef) and n.name=='shell')
NS={'shlex':shlex};exec(compile(ast.Module(body=[SHELL],type_ignores=[]),str(SOURCE),'exec'),NS)
CAPTURE=ROOT/'ARG_CAPTURE.py'
ORIGINALS=[]
class ShellArgvControls(unittest.TestCase):
 def perform(self,args,**kw):
  calls=[]
  def adb_call(*actual,**kwargs):
   self.assertEqual(actual[0],'shell');calls.append({'argv':list(actual),'kwargs':kwargs})
   command=' '.join(actual[1:])
   proc=subprocess.Popen(['/bin/sh','-c',command],stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True,env={'PATH':'/usr/bin:/bin','HOME':'/literal-controlled-home','LANG':'C','LC_ALL':'C'})
   timed=False
   try:out,err=proc.communicate(timeout=3)
   except subprocess.TimeoutExpired:
    timed=True;os.killpg(proc.pid,signal.SIGKILL);out,err=proc.communicate(timeout=3)
   try:os.killpg(proc.pid,0)
   except ProcessLookupError:gone=True
   else:gone=False
   try:os.waitpid(proc.pid,os.WNOHANG)
   except ChildProcessError:echild=True
   else:echild=False
   ORIGINALS.append({'case':self.id(),'command':command,'argv':list(actual),'kwargs':kwargs,'pid':proc.pid,'returncode':proc.returncode,'stdout':out.decode(),'stderr':err.decode(),'timed_out':timed,'group_absent':gone,'ECHILD':echild})
   self.assertFalse(timed);self.assertTrue(gone);self.assertTrue(echild)
   return proc.returncode,out.decode(),err.decode()
  obj=types.SimpleNamespace(adb_call=adb_call)
  result=NS['shell'](obj,*args,**kw)
  self.assertEqual(len(calls),1);self.assertEqual(calls[0]['kwargs'],kw)
  return result
 def roundtrip(self,values):
  rc,out,err=self.perform([sys.executable,'-I','-B',str(CAPTURE),*values],timeout=25,mutation=False,label='roundtrip')
  self.assertEqual(rc,0);self.assertEqual(err,'');self.assertEqual(json.loads(out),values)
 def test_empty_argument(self):self.roundtrip([''])
 def test_whitespace_argument(self):self.roundtrip(['two words'])
 def test_single_quote_argument(self):self.roundtrip(["left'right"])
 def test_pipe_is_literal_argument(self):self.roundtrip(['left|right'])
 def test_dollar_is_literal_argument(self):self.roundtrip(['price$HOME'])
 def test_newline_is_literal_argument(self):self.roundtrip(['line1\nline2'])
 def test_combined_argument_order(self):self.roundtrip(['','','two words',"one'two",'|','$HOME','line1\nline2','plain'])
 def test_original_stat_format_reaches_real_stat_unchanged(self):
  with tempfile.TemporaryDirectory(prefix='hia-argv-',dir=ROOT) as folder:
   st=Path(folder).stat()
   rc,out,err=self.perform(['/usr/bin/stat','-c','%F|%u|%a|%i|%d',folder],timeout=25,mutation=False,label='stat')
   self.assertEqual(rc,0);self.assertEqual(err,'')
   self.assertEqual(out.strip().split('|'),['directory',str(st.st_uid),'700',str(st.st_ino),str(st.st_dev)])
 def test_keyword_contract_is_delegated(self):
  rc,out,err=self.perform([sys.executable,'-I','-B',str(CAPTURE),'one'],timeout=90,mutation=True,label='unchanged-protocol')
  self.assertEqual((rc,err),(0,''));self.assertEqual(json.loads(out),['one'])
suite=unittest.defaultTestLoader.loadTestsFromTestCase(ShellArgvControls)
ids=[x.id() for x in suite]
result=unittest.TextTestRunner(verbosity=2).run(suite)
record={'schema':'hepta.audit.android-Device-shell-posix-argv-controls.v1','mode':MODE,'metadata_only':True,'actual_adb_device_or_project_calls':0,'actual_inert_shell_children':len(ORIGINALS),'source':{'path':str(SOURCE),'bytes':len(RAW),'sha256':hashlib.sha256(RAW).hexdigest()},'python':sys.version,'ids':ids,'testsRun':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'skips':len(result.skipped),'originals':ORIGINALS}
(ROOT/('SHELL_'+MODE.upper()+'.json')).write_text(json.dumps(record,sort_keys=True,indent=2)+'\n')
print(json.dumps({k:v for k,v in record.items()if k!='originals'},sort_keys=True))
sys.exit(0 if result.wasSuccessful() and not result.skipped else 1)

