"""Four complete public author groups,101 checked render exits and all63 canonical MCP shapes."""
import copy,hashlib,importlib,json,os,sys,time,traceback,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
ROOT=Path(sys.argv[1]);OUT=Path(sys.argv[2]);OUT.mkdir(mode=0o700)
sys.path.insert(0,str(ROOT))
BEGAN=time.monotonic()
report={'schema':'hepta.audit.checked-authoring-exit-authors.v1','status':'STARTED',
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
mcp_payloads={};shape_results=[];assembly_verify_original=None;assembly=None
paired_output=False;checked_origins={};render_inputs=[];schema_results=[]
render_original=None;render_observed=None;render_patched={}
schema=None;schema_result_original=None;schema_result_observed=None
try:
 import importlib.metadata
 require({n:importlib.metadata.version(n) for n in ('jsonschema','z3-solver')}==
         {'jsonschema':'4.26.0','z3-solver':'4.15.4.0'},'dependency versions')
 report['tests_completed']=0
 from tools import generate_hia_selfhost as author
 from tests.test_hia_authoring_cfg import _compact_reference,_COMPACT_REFERENCE_SOURCE
 from hepta.hia_program import VerifiedProgram,verify_program
 from hepta.hia_agent_assembly import render_assembly
 require(sha(_COMPACT_REFERENCE_SOURCE.encode())==
         'f5ede999ce9a0db6ab188249128c7dcd639fd6086d72995792213050bd6d2d20','complete old oracle')
 pair_exit=getattr(author,'_compact_authoring_cfg_result',None)
 paired_output=pair_exit is not None
 original=pair_exit if paired_output else author.compact_authoring_cfg
 def observed(document):
  ordinal=len(calls);input_raw=compact_wire(document)
  input_ref=stored_document(input_raw)
  start={'ordinal':ordinal,'group':current_group,'module':document.get('module'),
         'input':input_ref,'legacy_document_oracle_executed':False}
  folder=OUT/'calls'/('%04d'%ordinal)
  start_ref=put(folder/'START.json',wire(start))
  row={**start,'start':start_ref,'state':'STARTED'};calls.append(row)
  began=time.monotonic_ns();actual=original(document)
  if paired_output:
   require(type(actual) is tuple and len(actual)==2,'complete compaction result pair')
   candidate,checked=actual
  else:candidate,checked=actual,None
  elapsed=time.monotonic_ns()-began
  require(compact_wire(document)==input_raw,'actual author input mutated')
  candidate_raw=compact_wire(candidate)
  verified=verify_program(candidate)
  if paired_output:
   require(type(checked) is VerifiedProgram and checked.structured_bytes is None
           and checked.canonical_bytes==candidate_raw[:-1]==verified.canonical_bytes,
           'actual final checked bytes and full result dictionary differ')
   checked_origins[id(checked)]=(checked,{'kind':'compaction','ordinal':ordinal})
  row.update(state='COMPLETE',pair_exit_observed=paired_output,candidate=stored_document(candidate_raw),
             candidate_elapsed_ns=elapsed,
             canonical_bytes=len(verified.canonical_bytes),canonical_sha256=sha(verified.canonical_bytes),
             functions=len(document['functions']),
             blocks_before=sum(len(f['blocks']) for f in document['functions']),
             blocks_after=sum(len(f['blocks']) for f in candidate['functions']))
  put(folder/'COMPLETE.json',wire(row))
  return actual
 if paired_output:
  author._compact_authoring_cfg_result=observed
  require(author._compact_authoring_cfg_result is observed,'actual shared result hook missing')
 else:
  for name,module in tuple(sys.modules.items()):
   if getattr(module,'compact_authoring_cfg',None) is original:
    filename=getattr(module,'__file__',None)
    require(filename is not None and Path(filename).resolve(strict=True).is_relative_to(ROOT),
            'external alias of production compactor')
    patched[name]=module;module.compact_authoring_cfg=observed
  require(author.compact_authoring_cfg is observed,'actual old wrapper hook missing')

 # Observe actual arguments at the unchanged renderer boundary. This table is
 # evidence only: no entry supplies a program or bypasses any renderer check.
 from hepta import hia_agent_assembly as assembly
 render_original=assembly.render_assembly
 def render_observed(value):
  kind='checked' if type(value) is VerifiedProgram else 'dict' if type(value) is dict else 'other'
  row=None
  if current_group is not None:
   require(kind!='other','unexpected actual author render representation')
   row={'ordinal':len(render_inputs),'group':current_group,'kind':kind,'state':'STARTED'}
   if kind=='checked':
    entry=checked_origins.get(id(value))
    require(entry is not None and entry[0] is value,'checked render input is not an actual retained author result')
    row['origin']=entry[1]
    row['canonical_bytes']=len(value.canonical_bytes);row['canonical_sha256']=sha(value.canonical_bytes)
   render_inputs.append(row)
   put(OUT/'render-inputs'/('%04d.START.json'%row['ordinal']),wire(row))
  began=time.monotonic_ns();rendered=render_original(value)
  if row is not None:
   encoded=rendered.encode()
   row.update(state='COMPLETE',elapsed_ns=time.monotonic_ns()-began,
              rendered_bytes=len(encoded),rendered_sha256=sha(encoded))
   put(OUT/'render-inputs'/('%04d.COMPLETE.json'%row['ordinal']),wire(row))
  return rendered
 render_assembly=render_observed
 for name,module in tuple(sys.modules.items()):
  if getattr(module,'render_assembly',None) is render_original:
   filename=getattr(module,'__file__',None)
   require(filename is not None and Path(filename).resolve(strict=True).is_relative_to(ROOT),
           'external alias of original renderer')
   render_patched[name]=module;module.render_assembly=render_observed
 require(assembly.render_assembly is render_observed,'actual renderer hook missing')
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

 schema_result_original=schema._renumber_schema_values_result
 def schema_result_observed(document):
  actual=schema_result_original(document)
  require(type(actual) is tuple and len(actual)==2 and type(actual[0]) is dict
          and type(actual[1]) is VerifiedProgram and actual[1].structured_bytes is None,
          'complete actual schema final-result pair')
  result,checked=actual
  row={'ordinal':len(schema_results),'group':current_group,'module':result['module'],
       'canonical_bytes':len(checked.canonical_bytes),'canonical_sha256':sha(checked.canonical_bytes)}
  schema_results.append(row)
  checked_origins[id(checked)]=(checked,{'kind':'schema-final-renumber','ordinal':row['ordinal']})
  put(OUT/'schema-results'/('%04d.json'%row['ordinal']),wire(row))
  return actual
 schema._renumber_schema_values_result=schema_result_observed
 run_group('core-lowering',lambda:collect_units(lowering,'core_lowering','docs/HIA_CORE_LOWERING_ABI.json'))
 def schema_profiles():
  profiles=(('input',schema.SOURCE),('response',schema.RESPONSE_SOURCE),
            ('verify',schema.VERIFY_RESPONSE_SOURCE),('payload',schema.PAYLOAD_SOURCE),
            ('plan',schema.PLAN_SOURCE))
  require(len({p for _,p in profiles})==5,'complete schema output domain')
  for profile,path in profiles:
   logical=path.relative_to(ROOT).as_posix()
   raw=render_assembly(schema.checked_document(profile=profile)).encode()
   target=OUT/'authors'/current_group/path.name;put(target,raw);compare_output(logical,target)
 run_group('agent-schema',schema_profiles)
 run_group('machine-object',lambda:collect_units(machine,'machine_object','docs/HIA_MACHINE_OBJECT_ABI.json'))
 def mcp_sources():
  global mcp_payloads
  from tools import hia_mcp_author_closure as closure
  result,roles=closure.current_component_sources()
  require(len(roles)==64 and roles==closure.ROLE_PATHS and len(result)==62,'complete 64 role map')
  extra=closure.current_supplemental_sources()
  require(set(extra)=={'examples/hia_bootstrap/mcp_service_http_session.hepta'}
          and not set(extra)&set(result),'complete supplemental domain')
  all_sources={**result,**extra}
  mcp_payloads=dict(all_sources)
  require(len(all_sources)==63,'complete MCP source output count')
  for logical,raw in all_sources.items():
   target=OUT/'authors'/current_group/logical;put(target,raw);compare_output(logical,target)
  put(OUT/'authors'/current_group/'ROLES.json',wire(roles))
 run_group('mcp64-and-http',mcp_sources)
 require(len(groups)==4 and [row['compaction_calls'] for row in groups]==[33,5,13,63]
         and [len(row['outputs']) for row in groups]==[34,5,14,63]
         and len(calls)==114 and len(outputs)==116,'complete actual author coverage')

 require(len(render_inputs)==114 and all(row['state']=='COMPLETE' for row in render_inputs),
         'every real author render input must complete exactly once')
 render_counts={label:{kind:sum(row['group']==label and row['kind']==kind for row in render_inputs)
                       for kind in ('dict','checked')}
                for label in ('core-lowering','agent-schema','machine-object','mcp64-and-http')}
 require(render_counts=={'core-lowering':{'dict':0,'checked':33},
                         'agent-schema':{'dict':0,'checked':5},
                         'machine-object':{'dict':0,'checked':13},
                         'mcp64-and-http':{'dict':13,'checked':50}},
         'only the101 selected render edges may change representation')
 require(len(schema_results)==6 and all(row['pair_exit_observed'] for row in calls),
         'actual final-result pair observation is incomplete')
 report['render_inputs']=put(OUT/'RENDER_INPUTS.json',wire(render_inputs))
 report['render_input_counts']=render_counts
 report['schema_final_results']=put(OUT/'SCHEMA_FINAL_RESULTS.json',wire(schema_results))
 report['checked_render_inputs']=101;report['unchanged_dictionary_render_inputs']=13
 from hepta import hia_agent_assembly as assembly
 from tools import qualify_hia_mcp_author_closure as mcp_qualifier
 assembly_verify_original=assembly.verify_program
 verify_results=[]
 def shape_verify(*args,**kwargs):
  checked=assembly_verify_original(*args,**kwargs)
  verify_results.append(checked)
  return checked
 assembly.verify_program=shape_verify
 try:
  for ordinal,(logical,raw) in enumerate(mcp_payloads.items()):
   folder=OUT/'mcp-shapes'/('%04d'%ordinal)
   start={'ordinal':ordinal,'logical':logical,'input_bytes':len(raw),'input_sha256':sha(raw),
          'state':'STARTED','whole_mcp_stage_qualified':False}
   put(folder/'START.json',wire(start));shape_results.append(start)
   before=len(verify_results);began=time.monotonic_ns()
   value=mcp_qualifier.shape(raw)
   elapsed=time.monotonic_ns()-began;checks=verify_results[before:]
   require(len(checks)==3,'shape must retain all three complete verifier calls')
   require(all(item.canonical_bytes==checks[0].canonical_bytes for item in checks),
           'canonical bytes changed within shape')
   document=checks[0].as_dict();blocks=[block for function in document['functions'] for block in function['blocks']]
   expected={'schema':document['schema'],'functions':len(document['functions']),
             'blocks':len(blocks),'operations':sum(len(block['ops']) for block in blocks)}
   require(value==expected,'complete shape object differs')
   start.update(state='COMPLETE',elapsed_ns=elapsed,shape=value,
     verifier_calls=len(checks),canonical_bytes=len(checks[0].canonical_bytes),
     canonical_sha256=sha(checks[0].canonical_bytes),full_roundtrip_equal=True)
   put(folder/'COMPLETE.json',wire(start))
  require(len(shape_results)==63 and len(verify_results)==189
          and all(row['state']=='COMPLETE' for row in shape_results),'complete63 MCP shapes')
 finally:
  assembly.verify_program=assembly_verify_original
 require(assembly.verify_program is assembly_verify_original,'verifier observer not restored')
 report['mcp_shapes']=put(OUT/'MCP_SHAPES.json',wire(shape_results))
 report['shape_verify_calls']=len(verify_results)
 report['shape_elapsed_ns']=sum(row['elapsed_ns'] for row in shape_results)
 report['whole_mcp_stage_qualified']=False
 require(calls and all(row['state']=='COMPLETE' for row in calls),'incomplete old/new comparison')
 report['author_groups']=groups;report['outputs']=outputs
 report['compaction_calls']=len(calls)
 report['reference_elapsed_ns']=None
 report['reference_execution_scope']='all116 public authored outputs compared to complete published fixed57 bytes; the complete original36 plus10 source controls run in a separate original180 owner; no repeated author or ABBA execution'
 report['candidate_elapsed_ns']=sum(row['candidate_elapsed_ns'] for row in calls)
 report['all_calls']=put(OUT/'COMPACTION_CALLS.json',wire(calls))
 report['status']='PASS_CHECKED_AUTHORING_EXIT_AUTHORS'
except BaseException:
 report['status']='FAIL_CHECKED_AUTHORING_EXIT_AUTHORS';report['error']=traceback.format_exc()
 raise
finally:
 if assembly is not None and assembly_verify_original is not None:
  if assembly.verify_program is not assembly_verify_original:
   assembly.verify_program=assembly_verify_original
   report['closure'].append('verifier observer required late restoration')
 if schema is not None and schema_result_original is not None:
  if schema._renumber_schema_values_result is not schema_result_observed:
   report['closure'].append('schema observer unexpectedly changed')
  schema._renumber_schema_values_result=schema_result_original
 if render_observed is not None:
  for name,module in tuple(sys.modules.items()):
   if getattr(module,'render_assembly',None) is render_observed:
    module.render_assembly=render_original
  for name,module in render_patched.items():
   if getattr(module,'render_assembly',None) is not render_original:
    report['closure'].append({'renderer_alias_not_restored':name})
 if observed is not None:
  if paired_output:
   if author._compact_authoring_cfg_result is not observed:
    report['closure'].append('shared compaction observer unexpectedly changed')
   author._compact_authoring_cfg_result=original
  else:
   for name,module in tuple(sys.modules.items()):
    if getattr(module,'compact_authoring_cfg',None) is observed:
     module.compact_authoring_cfg=original
   for name,module in patched.items():
    if getattr(module,'compact_authoring_cfg',None) is not original:
     report['closure'].append({'alias_not_restored':name})
 report['groups_completed']=len(groups);report['calls_started']=len(calls)
 report['calls_completed']=sum(row['state']=='COMPLETE' for row in calls)
 report['outputs_completed']=len(outputs)
 report['mcp_shapes_started']=len(shape_results);report['mcp_shapes_completed']=sum(row['state']=='COMPLETE' for row in shape_results)
 report['elapsed_seconds']=time.monotonic()-BEGAN
 if report['closure'] or report['elapsed_seconds']>180:report['status']='FAIL_CHECKED_AUTHORING_EXIT_AUTHORS_CLOSURE'
 put(OUT/'RESULT.json',wire(report))
 print(json.dumps({'status':report['status'],'tests':report.get('tests_completed'),
                   'calls':len(calls),'outputs':len(outputs),'elapsed_seconds':report['elapsed_seconds']},sort_keys=True))
require(report['status']=='PASS_CHECKED_AUTHORING_EXIT_AUTHORS' and time.monotonic()-BEGAN<=180,'component final deadline')
