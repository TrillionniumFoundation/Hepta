"""Original focused unittest suites, explicit candidate uses true original globals."""
import argparse,concurrent.futures,hashlib,importlib.util,json,subprocess,sys,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from candidate import source_and_method
SUITES=("test_hia_program.py","test_hia_runtime_argument_snapshot.py","test_hia_runtime_policy_predecode.py")
def digest(x):return hashlib.sha256(x).hexdigest()
def write(p,x):
 with p.open("xb") as s:s.write(json.dumps(x,sort_keys=True,indent=2).encode()+b"\n")
class Result(unittest.TestResult):
 def __init__(self):super().__init__();self.rows=[]
 def addSuccess(self,test):super().addSuccess(test);self.rows.append([test.id(),"PASS"])
 def addFailure(self,test,err):super().addFailure(test,err);self.rows.append([test.id(),"FAIL",self._exc_info_to_string(err,test)])
 def addError(self,test,err):super().addError(test,err);self.rows.append([test.id(),"ERROR",self._exc_info_to_string(err,test)])
 def addSkip(self,test,reason):super().addSkip(test,reason);self.rows.append([test.id(),"SKIP",reason])
 def addExpectedFailure(self,test,err):super().addExpectedFailure(test,err);self.rows.append([test.id(),"EXPECTED_FAILURE"])
 def addUnexpectedSuccess(self,test):super().addUnexpectedSuccess(test);self.rows.append([test.id(),"UNEXPECTED_SUCCESS"])
def worker(a):
 sys.path.insert(0,str(a.root))
 from hepta import hia_program_runtime as runtime
 source,_=source_and_method(runtime)
 if a.arm=="candidate":
  local={}
  exec(compile(source,"<explicit-reference-vm-scalar-candidate>","exec"),vars(runtime),local)
  runtime._Machine.operation=local["operation"]
  assert runtime._Machine.operation.__globals__ is vars(runtime)
 suite=unittest.TestSuite();pins={}
 for name in SUITES:
  path=a.root/"tests"/name;pins[name]=digest(path.read_bytes())
  spec=importlib.util.spec_from_file_location(path.stem,path);module=importlib.util.module_from_spec(spec);sys.modules[path.stem]=module;spec.loader.exec_module(module)
  suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(module))
 result=Result();suite.run(result)
 write(a.out/"tests.json",{"arm":a.arm,"candidate_method_sha256":digest(source.encode()),"original_test_pins":pins,"count":result.testsRun,"ok":result.wasSuccessful(),"rows":result.rows})
 return 0 if result.wasSuccessful() else 1
def inner(a):
 def invoke(arm):
  p=a.out/arm;p.mkdir()
  command=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--root",str(a.root),"--out",str(p),"--arm",arm]
  with (p/"stdout.raw").open("xb") as out,(p/"stderr.raw").open("xb") as err:
   ret=subprocess.run(command,cwd=p,stdout=out,stderr=err,check=False)
  write(p/"worker.json",{"command":command,"returncode":ret.returncode})
  return ret.returncode
 with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:r=list(pool.map(invoke,("original","candidate")))
 return 0 if r==[0,0] else 1
def outer(a):
 sys.path.insert(0,str(a.root));from tools.hia_selfhost_process_owner import run_owned
 a.out.mkdir();cmd=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--root",str(a.root),"--out",str(a.out),"--inside"]
 r=run_owned(cmd,cwd=str(a.out),env={"PATH":"/usr/bin:/bin","HOME":str(a.out),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC"},stdout_path=a.out/"stdout.raw",stderr_path=a.out/"stderr.raw",receipt_path=a.out/"owner.json",qualification_seconds=180,cleanup_seconds=3)
 assert r["returncode"]==0 and r["cleanup"]["complete"],r
 x=json.loads((a.out/"original/tests.json").read_bytes());y=json.loads((a.out/"candidate/tests.json").read_bytes())
 assert x["ok"] and y["ok"] and {k:v for k,v in x.items() if k!="arm"}=={k:v for k,v in y.items() if k!="arm"}
 write(a.out/"qualification.json",{"status":"PASS_EXACT_ORIGINAL_TEST_RESULTS","test_count_per_arm":x["count"],"candidate_method_sha256":x["candidate_method_sha256"],"owner_sha256":digest((a.out/"owner.json").read_bytes()),"original_test_pins":x["original_test_pins"],"original_results_sha256":digest((a.out/"original/tests.json").read_bytes()),"candidate_results_sha256":digest((a.out/"candidate/tests.json").read_bytes()),"not_timing_evidence":True})
 print("PASS",x["count"],flush=True);return 0
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--root",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--arm",choices=("original","candidate"));p.add_argument("--inside",action="store_true");a=p.parse_args();a.root=a.root.resolve();a.out=a.out.resolve();raise SystemExit(worker(a) if a.arm else inner(a) if a.inside else outer(a))
