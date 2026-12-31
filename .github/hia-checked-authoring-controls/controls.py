"""Complete original authoring suites plus ten checked-exit controls; no repeated author replay."""
import ast,importlib.metadata,json,sys,time,traceback,types,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
ROOT=Path(sys.argv[1]);OUT=Path(sys.argv[2]);BASELINE=Path(sys.argv[3])
OUT.mkdir(mode=0o700);sys.path.insert(0,str(ROOT));BEGAN=time.monotonic()
report={'schema':'hepta.audit.checked-authoring-exit-controls.v1','status':'STARTED','closure':[],
 'qualification_seconds':180,'cleanup_seconds':3,'tests_completed':0,'documents_completed':0,
 'observational_timings_only':True,'performance_threshold':None,'source110_qualified':False,
 'native_qualified':False,'cross_request_cache_added':False}
documents=[];direct_calls=[];result=None
def canonical(value):
 return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode('utf-8')
def flatten(suite):
 for item in suite:
  if isinstance(item,unittest.TestSuite):yield from flatten(item)
  else:yield item
class Result(unittest.TextTestResult):
 def __init__(self,*args,**kwargs):
  super().__init__(*args,**kwargs);self.rows=[];self.active={}
 def startTest(self,test):
  key=test.id();require(key not in self.active,'duplicate test start')
  self.active[key]=time.monotonic_ns()
  put(OUT/'tests'/('%04d.START.json'%len(self.rows)),wire({'id':key,'started_ns':self.active[key]}))
  super().startTest(test)
 def stopTest(self,test):
  key=test.id();started=self.active.pop(key)
  row={'id':key,'started_ns':started,'ended_ns':time.monotonic_ns()}
  self.rows.append(row);put(OUT/'tests'/('%04d.COMPLETE.json'%(len(self.rows)-1)),wire(row))
  super().stopTest(test)
try:
 require({n:importlib.metadata.version(n) for n in ('jsonschema','z3-solver')}==
         {'jsonschema':'4.26.0','z3-solver':'4.15.4.0'},'dependency versions')
 modules=('tests.test_hia_authoring_cfg','tests.test_hia_authoring_cfg_cli',
          'tests.test_hia_authoring_cfg_review')
 loader=unittest.TestLoader();suite=loader.loadTestsFromNames(modules)
 ids=[test.id() for test in flatten(suite)]
 require(not loader.errors and len(ids)==46 and len(ids)==len(set(ids)),
         'complete original36 plus new10 method discovery')
 expected=(38,4,4)
 require(tuple(sum(name.startswith(module+'.') for name in ids) for module in modules)==expected,
         'original per-suite method domain')
 report['discovery']=put(OUT/'DISCOVERY.json',wire({'modules':modules,'methods':ids,'count':len(ids),
       'original_methods':36,'new_methods':10,'original_deterministic_corpus':1536}))
 result=unittest.TextTestRunner(stream=sys.stderr,verbosity=2,resultclass=Result).run(suite)
 report['tests']=put(OUT/'TESTS.json',wire({'discovered':ids,'started':len(result.rows)+len(result.active),
  'completed':len(result.rows),'records':result.rows,'tests_run':result.testsRun,
  'failures':[(test.id(),detail) for test,detail in result.failures],
  'errors':[(test.id(),detail) for test,detail in result.errors],
  'skips':[(test.id(),reason) for test,reason in result.skipped],
  'expected_failures':[(test.id(),detail) for test,detail in result.expectedFailures],
  'unexpected_successes':[test.id() for test in result.unexpectedSuccesses]}))
 require(result.wasSuccessful() and not result.skipped and not result.expectedFailures
         and not result.unexpectedSuccesses and not result.active
         and result.testsRun==len(ids)==len(result.rows),'complete zero-skip source controls')
 report['tests_completed']=result.testsRun
 report['status']='PASS_CHECKED_AUTHORING_EXIT_CONTROLS'
except BaseException:
 report['status']='FAIL_CHECKED_AUTHORING_EXIT_CONTROLS';report['error']=traceback.format_exc()
 raise
finally:
 report['elapsed_seconds']=time.monotonic()-BEGAN
 report['author_groups_executed']=0
 report['native_executions']=0
 if report['closure'] or report['elapsed_seconds']>180:report['status']='FAIL_CHECKED_AUTHORING_EXIT_CONTROLS_CLOSURE'
 put(OUT/'RESULT.json',wire(report))
 print(json.dumps({'status':report['status'],'tests':report['tests_completed'],
       'elapsed_seconds':report['elapsed_seconds'],'performance_threshold':None},sort_keys=True))
require(report['status']=='PASS_CHECKED_AUTHORING_EXIT_CONTROLS' and time.monotonic()-BEGAN<=180,
        'source control final deadline')
