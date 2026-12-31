"""Bounded component controls and exact public-author output comparison."""
import copy,hashlib,importlib,json,os,sys,time,traceback,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
ROOT=Path(sys.argv[1]);OUT=Path(sys.argv[2]);OUT.mkdir(mode=0o700)
sys.path.insert(0,str(ROOT))
BEGAN=time.monotonic()
report={'schema':'hepta.audit.authoring-cfg-index-component.v1','status':'STARTED',
 'base':'57f980c0b889d24fc6235350b6d7b0fdf7f6a99c','qualification_seconds':180,
 'claims':{'original_110_qualified':False,'cold_qualified':False,'native_qualified':False,
           'cross_request_cache_added':False},'closure':[]}
def compact_wire(value):
 return (json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)+'\n').encode()
def stored_document(raw):
 path=OUT/'documents'/('objects/'+sha(raw)+'.json')
 if path.exists():
  actual,ref=read(path);require(actual==raw,'evidence dedup differs');return ref
 return put(path,raw)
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
  super().startTest(test)
 def stopTest(self,test):
  key=test.id();started=self.active.pop(key)
  self.rows.append({'id':key,'started_ns':started,'ended_ns':time.monotonic_ns()})
  super().stopTest(test)
original=None;observed=None;patched={};calls=[];outputs=[];groups=[]
current_group=None
try:
 import importlib.metadata
 require({n:importlib.metadata.version(n) for n in ('jsonschema','z3-solver')}==
         {'jsonschema':'4.26.0','z3-solver':'4.15.4.0'},'dependency versions')
 modules=('tests.test_hia_authoring_cfg','tests.test_hia_authoring_cfg_cli',
          'tests.test_hia_authoring_cfg_review')
 loader=unittest.TestLoader();suite=loader.loadTestsFromNames(modules)
 ids=[test.id() for test in flatten(suite)]
 require(not loader.errors and len(ids)==36 and len(ids)==len(set(ids)),
         'complete retained 27 plus new 9 method discovery')
 require(sum('.AuthoringCompactionIndexTests.' in name for name in ids)==9,'retained index controls missing')
 require(sum('.AuthoringLivenessWorklistTests.' in name for name in ids)==9,'new liveness controls missing')
 report['discovery']=put(OUT/'DISCOVERY.json',wire({'modules':modules,'methods':ids,'count':len(ids)}))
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
 from tools import generate_hia_selfhost as author
 from tests.test_hia_authoring_cfg import _compact_reference,_COMPACT_REFERENCE_SOURCE
 from hepta.hia_program import verify_program
 from hepta.hia_agent_assembly import render_assembly
 require(sha(_COMPACT_REFERENCE_SOURCE.encode())==
         'f5ede999ce9a0db6ab188249128c7dcd639fd6086d72995792213050bd6d2d20','complete old oracle')
 original=author.compact_authoring_cfg
 def observed(document):
  ordinal=len(calls);input_raw=compact_wire(document)
  input_ref=stored_document(input_raw)
  start={'ordinal':ordinal,'group':current_group,'module':document.get('module'),
         'input':input_ref,'legacy_document_oracle_executed':False}
  folder=OUT/'calls'/('%04d'%ordinal)
  start_ref=put(folder/'START.json',wire(start))
  row={**start,'start':start_ref,'state':'STARTED'};calls.append(row)
  began=time.monotonic_ns();candidate=original(document)
  elapsed=time.monotonic_ns()-began
  require(compact_wire(document)==input_raw,'actual author input mutated')
  candidate_raw=compact_wire(candidate)
  verified=verify_program(candidate)
  row.update(state='COMPLETE',candidate=stored_document(candidate_raw),
             candidate_elapsed_ns=elapsed,
             canonical_bytes=len(verified.canonical_bytes),canonical_sha256=sha(verified.canonical_bytes),
             functions=len(document['functions']),
             blocks_before=sum(len(f['blocks']) for f in document['functions']),
             blocks_after=sum(len(f['blocks']) for f in candidate['functions']))
  put(folder/'COMPLETE.json',wire(row))
  return candidate
 for name,module in tuple(sys.modules.items()):
  if getattr(module,'compact_authoring_cfg',None) is original:
   filename=getattr(module,'__file__',None)
   require(filename is not None and Path(filename).resolve(strict=True).is_relative_to(ROOT),
           'external alias of production compactor')
   patched[name]=module
   module.compact_authoring_cfg=observed
 require(author.compact_authoring_cfg is observed,'actual author hook missing')
 def compare_output(logical,path):
  actual,actual_ref=read(path);expected,expected_ref=read(ROOT/logical)
  require(actual==expected,'public authored bytes differ: '+logical)
  item={'group':current_group,'logical':logical,'generated':actual_ref,'tracked':expected_ref,
        'full_bytes_equal':True}
  outputs.append(item);return item
 def collect_units(module,stem,metadata_name):
  folder=OUT/'authors'/current_group;folder.mkdir(mode=0o700,parents=True)
  products=folder/'products';metadata=folder/'ABI.json'
  expected=json.loads(read(ROOT/metadata_name)[0])
  logical_names=[stem+'_pool',*expected['units']]
  require(len(logical_names)==len(set(logical_names)),'duplicate unit names')
  produced=module.write(products,metadata)
  expected_paths={str(products/(name+'.hepta')) for name in logical_names}
  require(len(produced)==len(expected_paths) and set(produced)==expected_paths,
          'complete public unit return domain differs')
  require(set(snapshot(products))=={name+'.hepta' for name in logical_names},
          'complete public unit output directory differs')
  for name in logical_names:compare_output('examples/hia_bootstrap/'+name+'.hepta',products/(name+'.hepta'))
  compare_output(metadata_name,metadata)
 def run_group(label,callback):
  global current_group
  current_group=label;before=len(calls);output_before=len(outputs);began=time.monotonic_ns()
  marker=put(OUT/'authors'/(label+'.START.json'),wire({'label':label,'started_ns':began}))
  callback()
  row={'label':label,'start':marker,'elapsed_ns':time.monotonic_ns()-began,
       'compaction_calls':len(calls)-before,'outputs':outputs[output_before:]}
  groups.append(row);put(OUT/'authors'/(label+'.COMPLETE.json'),wire(row))
  current_group=None
 from tools import generate_hia_core_lowering as lowering
 from tools import generate_hia_machine_object as machine
 from tools import generate_hia_agent_schema as schema
 run_group('core-lowering',lambda:collect_units(lowering,'core_lowering','docs/HIA_CORE_LOWERING_ABI.json'))
 def schema_profiles():
  profiles=(('input',schema.SOURCE),('response',schema.RESPONSE_SOURCE),
            ('verify',schema.VERIFY_RESPONSE_SOURCE),('payload',schema.PAYLOAD_SOURCE),
            ('plan',schema.PLAN_SOURCE))
  require(len({p for _,p in profiles})==5,'complete schema output domain')
  for profile,path in profiles:
   logical=path.relative_to(ROOT).as_posix()
   raw=render_assembly(schema.document(profile=profile)).encode()
   target=OUT/'authors'/current_group/path.name;put(target,raw);compare_output(logical,target)
 run_group('agent-schema',schema_profiles)
 run_group('machine-object',lambda:collect_units(machine,'machine_object','docs/HIA_MACHINE_OBJECT_ABI.json'))
 def mcp_sources():
  from tools import hia_mcp_author_closure as closure
  result,roles=closure.current_component_sources()
  require(len(roles)==64 and roles==closure.ROLE_PATHS and len(result)==62,'complete 64 role map')
  extra=closure.current_supplemental_sources()
  require(set(extra)=={'examples/hia_bootstrap/mcp_service_http_session.hepta'}
          and not set(extra)&set(result),'complete supplemental domain')
  all_sources={**result,**extra}
  require(len(all_sources)==63,'complete MCP source output count')
  for logical,raw in all_sources.items():
   target=OUT/'authors'/current_group/logical;put(target,raw);compare_output(logical,target)
  put(OUT/'authors'/current_group/'ROLES.json',wire(roles))
 run_group('mcp64-and-http',mcp_sources)
 require(len(groups)==4 and all(row['compaction_calls']>0 for row in groups),'actual author coverage')
 require(calls and all(row['state']=='COMPLETE' for row in calls),'incomplete old/new comparison')
 report['author_groups']=groups;report['outputs']=outputs
 report['compaction_calls']=len(calls)
 report['reference_elapsed_ns']=None
 report['reference_execution_scope']='complete fixed57 function retained as the oracle for index and liveness controls; public authored outputs compared to complete published fixed57 bytes'
 report['candidate_elapsed_ns']=sum(row['candidate_elapsed_ns'] for row in calls)
 report['all_calls']=put(OUT/'COMPACTION_CALLS.json',wire(calls))
 report['status']='PASS_COMPACTOR_COMPONENT'
except BaseException:
 report['status']='FAIL_COMPACTOR_COMPONENT';report['error']=traceback.format_exc()
 raise
finally:
 if observed is not None:
  for name,module in tuple(sys.modules.items()):
   if getattr(module,'compact_authoring_cfg',None) is observed:
    module.compact_authoring_cfg=original
  for name,module in patched.items():
   if getattr(module,'compact_authoring_cfg',None) is not original:
    report['closure'].append({'alias_not_restored':name})
 report['groups_completed']=len(groups);report['calls_started']=len(calls)
 report['calls_completed']=sum(row['state']=='COMPLETE' for row in calls)
 report['outputs_completed']=len(outputs);report['elapsed_seconds']=time.monotonic()-BEGAN
 if report['closure'] or report['elapsed_seconds']>180:report['status']='FAIL_COMPACTOR_COMPONENT_CLOSURE'
 put(OUT/'RESULT.json',wire(report))
 print(json.dumps({'status':report['status'],'tests':report.get('tests_completed'),
                   'calls':len(calls),'outputs':len(outputs),'elapsed_seconds':report['elapsed_seconds']},sort_keys=True))
require(report['status']=='PASS_COMPACTOR_COMPONENT' and time.monotonic()-BEGAN<=180,'component final deadline')
