"""Run the original strict gate over complete natural source/native classes."""
import importlib.metadata,json,sys,time,traceback,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
ROOT=Path(sys.argv[1]);OUT=Path(sys.argv[2]);STAGE=sys.argv[3]
OUT.mkdir(mode=0o700);sys.path.insert(0,str(ROOT));BEGAN=time.monotonic()
GROUPS={
 'source':(('tests.test_hia_optimization_scalar_cfg.ModernScalarOptimizationTests',),(13,),11),
 'native':(('tests.test_hia_optimization_scalar_cfg.OptimizedDirectBuildTests',
            'tests.test_hia_optimization_scalar_cfg.OptimizedDirectScalarCallBuildTests',
            'tests.test_hia_optimization_scalar_cfg.OptimizedDirectWord64CallBuildTests'),(6,8,9),21),
}
report={'schema':'hepta.audit.direct-proof-consumer-tests.v1','status':'STARTED',
 'stage':STAGE,'qualification_seconds':180,'cleanup_seconds':3,'closure':[],
 'tests_completed':0,'ordinary_source_qualified':False,'cold_qualified':False,
 'whole_language_proved':False,'default_solver_and_linker_budgets_changed':False}
results=[];result=None;original_resultclass=unittest.TextTestRunner.resultclass
def flatten(suite):
 for item in suite:
  if isinstance(item,unittest.TestSuite):yield from flatten(item)
  else:yield item
class Result(original_resultclass):
 def __init__(self,*args,**kwargs):
  super().__init__(*args,**kwargs);self.started=[];self.rows=[];self.active={}
  results.append(self)
 def startTest(self,test):
  name=test.id();require(name not in self.started,'duplicate natural test')
  self.started.append(name);self.active[name]=time.monotonic_ns()
  put(OUT/'tests'/('%04d.START.json'%(len(self.started)-1)),
      wire({'id':name,'started_ns':self.active[name]}))
  super().startTest(test)
 def stopTest(self,test):
  name=test.id();start=self.active.pop(name)
  row={'id':name,'started_ns':start,'ended_ns':time.monotonic_ns()}
  self.rows.append(row);put(OUT/'tests'/('%04d.COMPLETE.json'%(len(self.rows)-1)),wire(row))
  super().stopTest(test)
 def addError(self,test,error):
  super().addError(test,error)
  put(OUT/'anomalies'/('error-%04d.json'%len(self.errors)),
      wire({'id':test.id(),'traceback':self.errors[-1][1]}))
 def addFailure(self,test,error):
  super().addFailure(test,error)
  put(OUT/'anomalies'/('failure-%04d.json'%len(self.failures)),
      wire({'id':test.id(),'traceback':self.failures[-1][1]}))
try:
 require(STAGE in GROUPS,'closed source/native role')
 require({n:importlib.metadata.version(n) for n in ('jsonschema','z3-solver')}==
         {'jsonschema':'4.26.0','z3-solver':'4.15.4.0'},'original dependency versions')
 names,counts,original=GROUPS[STAGE]
 loader=unittest.TestLoader();suite=loader.loadTestsFromNames(names)
 ids=[test.id() for test in flatten(suite)]
 require(not loader.errors and len(ids)==sum(counts) and len(ids)==len(set(ids)),
         'complete nonempty natural discovery')
 require(tuple(sum(name.startswith(prefix+'.') for name in ids) for prefix in names)==counts,
         'exact original and added method domain')
 report['discovery']=put(OUT/'DISCOVERY.json',wire({'classes':names,'methods':ids,
  'expected_counts':counts,'original_methods':original,'added_methods':len(ids)-original}))
 from tools import run_hia_unittest_gate as gate
 report['strict_gate']=read(ROOT/'tools/run_hia_unittest_gate.py')[1]
 try:
  unittest.TextTestRunner.resultclass=Result
  accepted=gate.run_suite(suite,stream=sys.stderr)
 finally:
  unittest.TextTestRunner.resultclass=original_resultclass
 require(len(results)==1,'exact original strict gate runner')
 result=results[0]
 observations={'discovered':ids,'started':result.started,
  'completed':[row['id'] for row in result.rows],'records':result.rows,
  'tests_run':result.testsRun,'failures':[(t.id(),e) for t,e in result.failures],
  'errors':[(t.id(),e) for t,e in result.errors],
  'skips':[(t.id(),e) for t,e in result.skipped],
  'expected_failures':[(t.id(),e) for t,e in result.expectedFailures],
  'unexpected_successes':[t.id() for t in result.unexpectedSuccesses],
  'strict_gate_accepted':accepted}
 report['tests']=put(OUT/'TESTS.json',wire(observations))
 require(accepted is True and gate.complete_result(result,len(ids)) is True
         and not result.active and result.started==ids
         and observations['completed']==ids,'original strict zero-anomaly gate')
 report['tests_completed']=result.testsRun
 report['status']='PASS_DIRECT_PROOF_CONSUMER_TESTS'
except BaseException:
 report['status']='FAIL_DIRECT_PROOF_CONSUMER_TESTS';report['error']=traceback.format_exc()
finally:
 if unittest.TextTestRunner.resultclass is not original_resultclass:
  unittest.TextTestRunner.resultclass=original_resultclass
 if unittest.TextTestRunner.resultclass is not original_resultclass:
  report['closure'].append('test observer not restored')
 report['elapsed_seconds']=time.monotonic()-BEGAN
 if report['closure'] or report['elapsed_seconds']>180:report['status']='FAIL_DIRECT_PROOF_CONSUMER_TESTS_CLOSURE'
 ref=put(OUT/'RESULT.json',wire(report))
 print(json.dumps({'status':report['status'],'stage':STAGE,'tests_completed':report['tests_completed'],
  'result':ref,'elapsed_seconds':report['elapsed_seconds']},sort_keys=True))
raise SystemExit(0 if report['status']=='PASS_DIRECT_PROOF_CONSUMER_TESTS'
                 and time.monotonic()-BEGAN<=180 else 1)
