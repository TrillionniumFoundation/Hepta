"""Run four complete modules and one original method through the strict gate.
The original modules and their native prerequisites are not replaced or
filtered. Complete natural IDs, start/stop events, failures and skips are
retained. This is a candidate component observation, not whole-product CI.
"""
from __future__ import annotations
import hashlib,json,os,stat,sys,time,traceback,unittest
from pathlib import Path
FIELDS=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
def require(value,message):
 if not value:raise ValueError(message)
def wire(value):return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def digest(raw):return hashlib.sha256(raw).hexdigest()
def stamp(st):return {k:getattr(st,k) for k in FIELDS}
def ordinary(path):
 a=path.lstat()
 require(stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid==os.geteuid() and not a.st_mode&0o022,"ordinary owned source")
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
 try:
  with os.fdopen(fd,"rb",closefd=False) as f:raw=f.read(a.st_size+1)
  require(len(raw)==a.st_size and stamp(a)==stamp(os.fstat(fd))==stamp(path.lstat()),"source changed during complete read")
 finally:os.close(fd)
 return raw,stamp(a)
def snapshot(root,expected):
 names=set();result={}
 for current,dirs,files in os.walk(root,followlinks=False):
  if Path(current)==root:dirs[:]=[name for name in dirs if name!=".git"]
  for name in dirs:require(not (Path(current)/name).is_symlink(),"source directory alias")
  for name in files:names.add((Path(current)/name).relative_to(root).as_posix())
 require(names=={r["path"] for r in expected},"complete source domain")
 for row in expected:
  raw,physical=ordinary(root/row["path"])
  h=hashlib.sha1();h.update(b"blob "+str(len(raw)).encode()+b"\0");h.update(raw)
  require(len(raw)==row["bytes"] and digest(raw)==row["sha256"] and h.hexdigest()==row["git_blob"],"complete source bytes")
  require(stat.S_IMODE(physical["st_mode"])==(0o755 if row["mode"]=="100755" else 0o644),"tracked source mode")
  result[row["path"]]={"bytes":len(raw),"sha256":digest(raw),"native9":physical}
 return result
def flat(suite):
 for item in suite:
  if isinstance(item,unittest.TestSuite):yield from flat(item)
  else:yield item
def main(data):
 require(data["schema"]=="hepta.audit.current-derived-candidate-controls.v1" and data["ready"] is True,"ready candidate controls")
 require(sys.version_info[:3]==(3,14,10),"actual exact Python3.14.10")
 require(data["qualification_seconds"]==180 and data["cleanup_seconds"]==3,"original component owner contract")
 root=Path(data["source"]);out=Path(data["output"])
 require(root.is_absolute() and root.resolve(strict=True)==root and not out.exists() and
         out.parent.resolve(strict=True)==out.parent,"canonical independent source/output")
 out.mkdir(mode=0o700);start=time.monotonic_ns()
 report={"schema":"hepta.audit.current-derived-candidate-controls-result.v1","status":"FAIL",
  "head":data["head"],"modules":data["modules"],"discovered":[],"started":[],"completed":[],
  "closure":[],"failure":None,"scope":"four complete modules plus one original method; real native cases retain their original prerequisite",
  "whole_product_qualification":False,"python":sys.version}
 before=None;saved_resultclass=None;results=[];passed=False
 events=(out/"EVENTS.jsonl").open("x",encoding="utf-8")
 def event(kind,**values):
  events.write(json.dumps({"event":kind,"monotonic_ns":time.monotonic_ns(),**values},sort_keys=True,allow_nan=False)+"\n")
  events.flush()
 try:
  rows_raw=Path(data["expected_rows"]["path"]).read_bytes()
  require(len(rows_raw)==data["expected_rows"]["bytes"] and digest(rows_raw)==data["expected_rows"]["sha256"],"full generated source rows")
  rows=json.loads(rows_raw);before=snapshot(root,rows);(out/"SOURCE_BEFORE.json").write_bytes(wire(before))
  require(data["modules"]==["tests.test_hia_optimization","tests.test_hia_optimization_contract",
          "tests.test_hia_module_interface","tests.test_hia_agent_module_selfhost",
          "tests.test_hia_complete_pipeline_agent.CompletePipelineAgentSourceTests.test_public_profiles_and_twelve_caller_schemas_are_preserved"],"four complete original modules and one complete original method")
  require(len(data["expected_ids"])==100 and len(set(data["expected_ids"]))==100,"explicit complete natural 100 IDs")
  gate_raw,_=ordinary(root/"tools/run_hia_unittest_gate.py")
  require(digest(gate_raw)==data["gate_sha256"],"unchanged original strict gate")
  sys.path.insert(0,str(root))
  loader=unittest.defaultTestLoader
  suite=loader.loadTestsFromNames(data["modules"])
  ids=[test.id() for test in flat(suite)];report["discovered"]=ids
  require(not loader.errors and ids==data["expected_ids"] and suite.countTestCases()==100,"complete natural discovery and order")
  from tools.run_hia_unittest_gate import run_suite
  saved_resultclass=unittest.TextTestRunner.resultclass
  class Observe(saved_resultclass):
   def __init__(self,*args,**kwargs):
    super().__init__(*args,**kwargs);results.append(self)
   def startTest(self,test):
    report["started"].append(test.id());event("test-start",id=test.id());super().startTest(test)
   def stopTest(self,test):
    try:super().stopTest(test)
    finally:report["completed"].append(test.id());event("test-stop",id=test.id())
   def addError(self,test,error):
    super().addError(test,error);event("test-error",id=test.id(),traceback=self.errors[-1][1])
   def addFailure(self,test,error):
    super().addFailure(test,error);event("test-failure",id=test.id(),traceback=self.failures[-1][1])
   def addSubTest(self,test,subtest,error):
    super().addSubTest(test,subtest,error)
    if error is not None:event("subtest-error",id=test.id(),subtest=str(subtest),traceback="".join(traceback.format_exception(*error)))
  unittest.TextTestRunner.resultclass=Observe
  try:passed=run_suite(suite)
  finally:unittest.TextTestRunner.resultclass=saved_resultclass
  require(len(results)==1,"one original strict gate result")
  result=results[0]
  report["result"]={"testsRun":result.testsRun,
   "errors":[{"id":t.id(),"traceback":v} for t,v in result.errors],
   "failures":[{"id":t.id(),"traceback":v} for t,v in result.failures],
   "skipped":[{"id":t.id(),"reason":v} for t,v in result.skipped],
   "expectedFailures":[{"id":t.id(),"traceback":v} for t,v in result.expectedFailures],
   "unexpectedSuccesses":[t.id() for t in result.unexpectedSuccesses]}
  require(report["started"]==report["completed"]==ids,"complete original start/stop ID order")
 except BaseException:report["failure"]=traceback.format_exc();passed=False
 finally:
  if saved_resultclass is not None:unittest.TextTestRunner.resultclass=saved_resultclass
  if before is not None:
   try:
    after=snapshot(root,rows);(out/"SOURCE_AFTER.json").write_bytes(wire(after));require(after==before,"candidate source changed")
   except BaseException:report["closure"].append(traceback.format_exc())
  report["elapsed_seconds"]=(time.monotonic_ns()-start)/1e9
  report["status"]="PASS" if passed and not report["closure"] and report["failure"] is None and report["elapsed_seconds"]<180 else "FAIL"
  events.close();(out/"REPORT.json").write_bytes(wire(report))
  print(json.dumps({"status":report["status"],"testsRun":report.get("result",{}).get("testsRun"),
                   "elapsed_seconds":report["elapsed_seconds"],"output":str(out),"closure":report["closure"]},sort_keys=True),flush=True)
 return 0 if report["status"]=="PASS" else 1
if __name__=="__main__":
 with Path(sys.argv[1]).open() as f:data=json.load(f)
 raise SystemExit(main(data))
