"""Complete original boundary suites and interleaved natural-document traversal observations."""
import ast,importlib.metadata,json,sys,time,traceback,types,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
ROOT=Path(sys.argv[1]);OUT=Path(sys.argv[2]);BASELINE=Path(sys.argv[3])
OUT.mkdir(mode=0o700);sys.path.insert(0,str(ROOT));BEGAN=time.monotonic()
report={'schema':'hepta.audit.json-traversal-controls.v1','status':'STARTED','closure':[],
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
  self.active[key]=time.monotonic_ns();super().startTest(test)
 def stopTest(self,test):
  key=test.id();started=self.active.pop(key)
  row={'id':key,'started_ns':started,'ended_ns':time.monotonic_ns()}
  self.rows.append(row);put(OUT/'tests'/('%04d.COMPLETE.json'%(len(self.rows)-1)),wire(row))
  super().stopTest(test)
try:
 require({n:importlib.metadata.version(n) for n in ('jsonschema','z3-solver')}==
         {'jsonschema':'4.26.0','z3-solver':'4.15.4.0'},'dependency versions')
 modules=('tests.test_hia_structure_traversal','tests.test_hia_inmemory_json_budget',
          'tests.test_hia_bounded_mutable_snapshot','tests.test_hia_bounded_input_utf8',
          'tests.test_hia_program')
 loader=unittest.TestLoader();suite=loader.loadTestsFromNames(modules)
 ids=[test.id() for test in flatten(suite)]
 require(not loader.errors and len(ids)==74 and len(ids)==len(set(ids)),
         'complete original63 plus new11 method discovery')
 expected=(21,8,8,6,31)
 require(tuple(sum(name.startswith(module+'.') for name in ids) for module in modules)==expected,
         'original per-suite method domain')
 report['discovery']=put(OUT/'DISCOVERY.json',wire({'modules':modules,'methods':ids,'count':len(ids),
       'original_methods':63,'new_methods':11,'original_deterministic_corpus':2400}))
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
 from hepta import hia_program as core
 from hepta.hia_agent_assembly import assemble_program
 from tools import hia_mcp_author_closure as closure
 baseline_raw,baseline_ref=read(BASELINE)
 require(len(baseline_raw)==51838 and sha(baseline_raw)==
         '84951a11452e34dc4f704b09a5f23124664eb2b11dc372364620540754900675',
         'complete immutable fixed57 baseline source')
 tree=ast.parse(baseline_raw);names=('_structure','_bounded_detached_snapshot')
 nodes=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in names]
 require(len(nodes)==2 and {node.name for node in nodes}==set(names),'two complete baseline functions')
 namespace={}
 exec(compile(ast.Module(body=nodes,type_ignores=[]),str(BASELINE),'exec',dont_inherit=True),namespace)
 baseline_functions={name:types.FunctionType(namespace[name].__code__,core.__dict__) for name in names}
 report['baseline']=baseline_ref
 domains=[]
 for label,stem,metadata,expected_count in (
  ('core-lowering','core_lowering','docs/HIA_CORE_LOWERING_ABI.json',33),
  ('machine-object','machine_object','docs/HIA_MACHINE_OBJECT_ABI.json',13)):
  raw,reference=read(ROOT/metadata);abi=json.loads(raw)
  paths=['examples/hia_bootstrap/'+name+'.hepta' for name in [stem+'_pool',*abi['units']]]
  require(len(paths)==len(set(paths))==expected_count,'complete natural ABI document domain')
  domains.append((label,paths,reference))
 schema_paths=['examples/hia_bootstrap/'+name+'.hepta' for name in (
   'agent_schema','agent_response_schema','agent_verify_response_schema','agent_payload_schema','agent_plan_schema')]
 domains.insert(1,('agent-schema',schema_paths,None))
 require(len(closure.ROLE_PATHS)==64 and len(set(closure.ROLE_PATHS.values()))==62,
         'complete natural role source map')
 mcp_paths=list(dict.fromkeys(closure.ROLE_PATHS.values()))+[
         'examples/hia_bootstrap/mcp_service_http_session.hepta']
 require(len(mcp_paths)==len(set(mcp_paths))==63,'complete natural MCP document domain')
 domains.append(('mcp64-and-http',mcp_paths,read(ROOT/'tools/hia_mcp_author_closure.py')[1]))
 require([len(paths) for _,paths,_ in domains]==[33,5,13,63]
         and sum(len(paths) for _,paths,_ in domains)==114,'all four natural document groups')
 report['domain']=put(OUT/'NATURAL_DOCUMENT_DOMAIN.json',wire([
         {'group':label,'paths':paths,'origin':origin} for label,paths,origin in domains]))
 for group,paths,origin in domains:
  for logical in paths:
   ordinal=len(documents);folder=OUT/'documents'/('%04d'%ordinal)
   source,source_ref=read(ROOT/logical)
   row={'ordinal':ordinal,'group':group,'logical':logical,'source':source_ref,'state':'STARTED',
        'order':'A-B-B-A','input_captured_once_with_full_verify':True,'calls':[]}
   put(folder/'START.json',wire(row));documents.append(row)
   checked=assemble_program(source);document=checked.as_dict();frozen=canonical(document)
   require(frozen==checked.canonical_bytes,'natural document full canonical wire')
   canonical_path=OUT/'canonical'/(sha(frozen)+'.json')
   if canonical_path.exists():
    raw,canonical_ref=read(canonical_path);require(raw==frozen,'canonical evidence collision')
   else:canonical_ref=put(canonical_path,frozen)
   row['canonical']=canonical_ref
   for name in names:
    baseline=baseline_functions[name];current=getattr(core,name);reference_result=None
    for index,(variant,function) in enumerate((('A',baseline),('B',current),('B',current),('A',baseline))):
     require(canonical(document)==frozen,'natural input changed before traversal')
     began=time.perf_counter_ns();value=function(document);elapsed=time.perf_counter_ns()-began
     require(canonical(document)==frozen,'natural input changed during traversal')
     if name=='_structure':
      require(type(value) is int and value==len(frozen),'complete canonical byte count differs')
      observed={'canonical_bytes':value}
     else:
      detached=canonical(value);require(detached==frozen,'complete detached tree differs')
      require(value is not document,'snapshot reused the caller root')
      observed={'bytes':len(detached),'sha256':sha(detached)}
     if index==0:reference_result=observed
     else:require(observed==reference_result,'baseline/current traversal output differs')
     call={'function':name,'variant':variant,'abba_index':index,'elapsed_ns':elapsed,
           'result':observed,'input_sha256':sha(frozen)}
     row['calls'].append(call);direct_calls.append({'document':ordinal,**call})
     put(folder/(name+'.%d.%s.json'%(index,variant)),wire(call))
   row.update(state='COMPLETE',input_unchanged=True,complete_results_equal=True)
   put(folder/'COMPLETE.json',wire(row))
 require(len(documents)==114 and all(row['state']=='COMPLETE' for row in documents)
         and len(direct_calls)==912,'complete two-function ABBA coverage')
 report['documents_completed']=len(documents)
 report['direct_call_counts']={name:{variant:sum(row['function']==name and row['variant']==variant
                                      for row in direct_calls) for variant in ('A','B')} for name in names}
 require(all(counts=={'A':228,'B':228} for counts in report['direct_call_counts'].values()),
         'exact interleaved baseline/current call counts')
 report['timing_totals_ns']={name:{variant:sum(row['elapsed_ns'] for row in direct_calls
                          if row['function']==name and row['variant']==variant)
                          for variant in ('A','B')} for name in names}
 report['status']='PASS_JSON_TRAVERSAL_CONTROLS'
except BaseException:
 report['status']='FAIL_JSON_TRAVERSAL_CONTROLS';report['error']=traceback.format_exc()
 raise
finally:
 report['documents_started']=len(documents)
 report['documents_completed']=sum(row['state']=='COMPLETE' for row in documents)
 report['direct_calls_completed']=len(direct_calls)
 report['documents']=put(OUT/'DOCUMENTS.json',wire(documents))
 report['direct_calls']=put(OUT/'DIRECT_CALLS.json',wire(direct_calls))
 report['elapsed_seconds']=time.monotonic()-BEGAN
 if report['closure'] or report['elapsed_seconds']>180:report['status']='FAIL_JSON_TRAVERSAL_CONTROLS_CLOSURE'
 put(OUT/'RESULT.json',wire(report))
 print(json.dumps({'status':report['status'],'tests':report['tests_completed'],
       'documents':report['documents_completed'],'calls':len(direct_calls),
       'elapsed_seconds':report['elapsed_seconds'],'performance_threshold':None},sort_keys=True))
require(report['status']=='PASS_JSON_TRAVERSAL_CONTROLS' and time.monotonic()-BEGAN<=180,
        'boundary component final deadline')
