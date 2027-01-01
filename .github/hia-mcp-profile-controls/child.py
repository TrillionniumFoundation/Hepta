"""One complete MCP author closure under the original owner; diagnostic only."""
import cProfile,importlib.metadata,io,json,marshal,sys,time,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
ROOT=Path(sys.argv[1]);OUT=Path(sys.argv[2]);OUT.mkdir(mode=0o700)
sys.path.insert(0,str(ROOT))
BEGAN=time.monotonic();PROFILE=cProfile.Profile()
report={'schema':'hepta.audit.mcp-author-profile.v1','status':'STARTED',
 'base':'57f980c0b889d24fc6235350b6d7b0fdf7f6a99c','qualification_seconds':180,
 'tests_completed':0,'claims':{'original110_qualified':False,'source_qualified':False,
 'cold_qualified':False,'native_qualified':False,'installation_qualified':False,
 'production_validation_removed':False,'cross_request_cache_added':False},
 'profile_scope':'fixed57 plus the two complete successful worklist leaves; original MCP APIs once each, all original shape checks and syscall adapter; writes projected to observation',
 'profile_observation':'cProfile is paused only for observer evidence writes; the original owner clock is never paused',
 'closure':[]}
original=None;observed=None;patched={};renders=[];outputs=[];shapes=[];phases=[];profile_ids={}
current_phase='imports';profiles=[]
def code_id(code):
 if code not in profile_ids:profile_ids[code]=len(profile_ids)
 return profile_ids[code]
def code_fields(code):
 if isinstance(code,str):return ['<builtin>',0,code]
 return [code.co_filename,code.co_firstlineno,code.co_name]
def checkpoint(label,with_edges=False):
 entries=PROFILE.getstats()
 for entry in entries:
  code_id(entry.code)
  for edge in entry.calls or ():code_id(edge.code)
 rows=[]
 for entry in entries:
  row=[code_id(entry.code),*code_fields(entry.code),entry.callcount,
       entry.reccallcount,entry.totaltime,entry.inlinetime]
  if with_edges:
   row.append([[code_id(edge.code),edge.callcount,edge.reccallcount,
                edge.totaltime,edge.inlinetime] for edge in entry.calls or ()])
  rows.append(row)
 rows.sort(key=lambda row:row[0])
 value={'schema':'hepta.audit.cprofile-cumulative-checkpoint.v1','label':label,
  'elapsed_seconds':time.monotonic()-BEGAN,'phase':current_phase,
  'render_started':len(renders),'render_completed':sum(x['state']=='COMPLETE' for x in renders),
  'columns':['id','file','line','function','calls','recursive_calls','cumulative_seconds','exclusive_seconds']
            +(['callees'] if with_edges else []),
  'rows':rows,'callees_included':with_edges,'profiling_overhead_not_subtracted':True}
 reference=put(OUT/'profiles'/(label+'.json'),wire(value));profiles.append(reference)
 return reference
def phase(label,callback):
 global current_phase
 current_phase=label
 PROFILE.disable()
 began=time.monotonic_ns()
 start=put(OUT/'phases'/(label+'.START.json'),wire({'label':label,'started_ns':began,
   'render_started':len(renders)}))
 before=len(renders);PROFILE.enable()
 try:return callback()
 finally:
  PROFILE.disable()
  row={'label':label,'start':start,'elapsed_ns':time.monotonic_ns()-began,
       'render_started':len(renders)-before,
       'render_completed':sum(x['state']=='COMPLETE' for x in renders[before:]),
       'profile':checkpoint('PHASE_'+label,True)}
  phases.append(row);put(OUT/'phases'/(label+'.COMPLETE.json'),wire(row))
try:
 require({n:importlib.metadata.version(n) for n in ('jsonschema','z3-solver')}==
         {'jsonschema':'4.26.0','z3-solver':'4.15.4.0'},'dependency versions')
 PROFILE.enable()
 from hepta import hia_agent_assembly as assembly
 from tools import generate_hia_selfhost as author
 original=assembly.render_assembly
 def observed(document):
  ordinal=len(renders);module=document.get('module') if isinstance(document,dict) else type(document).__name__
  PROFILE.disable()
  folder=OUT/'renders'/('%04d'%ordinal)
  row={'ordinal':ordinal,'phase':current_phase,'module':module,'state':'STARTED'}
  row['start']=put(folder/'START.json',wire(row));renders.append(row)
  began=time.monotonic_ns();PROFILE.enable()
  try:
   rendered=original(document)
  except BaseException:
   PROFILE.disable()
   row.update(state='FAILED',elapsed_ns=time.monotonic_ns()-began,error=traceback.format_exc())
   row['profile']=checkpoint('%04d'%ordinal,True)
   put(folder/'COMPLETE.json',wire(row))
   PROFILE.enable()
   raise
  PROFILE.disable()
  row.update(state='COMPLETE',elapsed_ns=time.monotonic_ns()-began)
  require(isinstance(rendered,str),'original rendered text required')
  row['output']=put(folder/'OUTPUT.hepta',rendered.encode())
  row['profile']=checkpoint('%04d'%ordinal)
  put(folder/'COMPLETE.json',wire(row))
  PROFILE.enable()
  return rendered
 for name,module in tuple(sys.modules.items()):
  if getattr(module,'render_assembly',None) is original:
   filename=getattr(module,'__file__',None)
   require(filename is not None and Path(filename).resolve(strict=True).is_relative_to(ROOT),
           'external alias of canonical renderer')
   patched[name]=module;module.render_assembly=observed
 require(assembly.render_assembly is observed,'canonical renderer observation missing')
 from tools import hia_mcp_author_closure as closure
 sources,roles=phase('component',closure.current_component_sources)
 require(len(roles)==64 and roles==closure.ROLE_PATHS and len(sources)==62,
         'complete original 64-role 62-source component domain')
 extra=phase('http',closure.current_supplemental_sources)
 require(set(extra)=={'examples/hia_bootstrap/mcp_service_http_session.hepta'}
         and not set(extra)&set(sources),'complete supplemental domain')
 all_sources={**sources,**extra};require(len(all_sources)==63,'complete MCP output count')
 from tools.qualify_hia_mcp_author_closure import shape
 from tools import generate_hia_mcp_request_audit as audit
 def shaped_outputs():
  for logical,raw in sorted(all_sources.items()):
   require(type(raw) is bytes,'complete authored bytes required')
   began=time.monotonic_ns()
   measured=shape(raw)
   elapsed=time.monotonic_ns()-began
   PROFILE.disable()
   expected,expected_ref=read(ROOT/logical)
   require(raw==expected,'complete public authored bytes differ: '+logical)
   generated=put(OUT/'generated'/logical,raw)
   matching=[row for row in renders if row['state']=='COMPLETE'
             and row['output']['bytes']==len(raw) and row['output']['sha256']==sha(raw)]
   require(matching and any(admitted(row['output'])==raw for row in matching),
           'complete returned source was not observed at the original renderer')
   item={'logical':logical,'generated':generated,'tracked':expected_ref,
         'full_bytes_equal':True,'render_ordinals':[row['ordinal'] for row in matching]}
   outputs.append(item)
   shape_record={'logical':logical,'ordinal':len(shapes),'elapsed_ns':elapsed,
                 'shape':measured,'output':item,'elapsed_seconds':time.monotonic()-BEGAN}
   shapes.append(shape_record)
   put(OUT/'shapes'/('%04d.COMPLETE.json'%shape_record['ordinal']),wire(shape_record))
   PROFILE.enable()
 phase('shape',shaped_outputs)
 def adapter_output():
  raw=audit.adapter_source().encode()
  PROFILE.disable()
  logical='tools/hia_mcp_request_audit_syscalls.S'
  expected,expected_ref=read(ROOT/logical)
  require(raw==expected,'complete syscall adapter differs')
  generated=put(OUT/'generated'/logical,raw)
  report['adapter']={'logical':logical,'generated':generated,'tracked':expected_ref,'full_bytes_equal':True}
  PROFILE.enable()
 phase('adapter',adapter_output)
 PROFILE.disable();current_phase='completed'
 put(OUT/'ROLES.json',wire(roles))
 require(len(renders)==126 and all(row['state']=='COMPLETE' for row in renders)
         and len(shapes)==63 and len(outputs)==63,
         'complete natural canonical renderer and original shape coverage')
 stats=PROFILE.getstats()
 count=lambda code:sum(entry.callcount for entry in stats if entry.code is code)
 report['production_calls']={'compact_authoring_cfg':count(author.compact_authoring_cfg.__code__),
                            'fold_authoring_constants':count(author.fold_authoring_constants.__code__),
                            'render_assembly':count(original.__code__)}
 require(report['production_calls']['compact_authoring_cfg']==63
         and report['production_calls']['render_assembly']==126,
         'complete original production call domain')
 report['profile']=checkpoint('FINAL',True)
 PROFILE.create_stats();buffer=io.BytesIO();marshal.dump(PROFILE.stats,buffer)
 report['raw_profile']=put(OUT/'PROFILE.pstats',buffer.getvalue())
 report['status']='PASS_MCP_PROFILE_OBSERVATION'
except BaseException:
 report['status']='FAIL_MCP_PROFILE_OBSERVATION';report['error']=traceback.format_exc()
 raise
finally:
 PROFILE.disable()
 if observed is not None:
  for name,module in tuple(sys.modules.items()):
   if getattr(module,'render_assembly',None) is observed:module.render_assembly=original
  for name,module in patched.items():
   if getattr(module,'render_assembly',None) is not original:report['closure'].append({'alias_not_restored':name})
 if 'profile' not in report:
  try:report['failed_profile']=checkpoint('FAILED_FINAL',True)
  except BaseException as error:report['closure'].append({'profile_error':repr(error)})
 report['phases']=phases;report['groups_completed']=len(phases)
 report['render_started']=len(renders);report['render_completed']=sum(x['state']=='COMPLETE' for x in renders)
 report['shape_completed']=len(shapes);report['outputs_completed']=len(outputs);report['compaction_calls']=report.get('production_calls',{}).get('compact_authoring_cfg',0)
 report['renders']=put(OUT/'RENDERS.json',wire(renders));report['outputs']=put(OUT/'OUTPUTS.json',wire(outputs))
 report['profiles']=profiles;report['elapsed_seconds']=time.monotonic()-BEGAN
 if report['closure'] or report['elapsed_seconds']>180:report['status']='FAIL_MCP_PROFILE_OBSERVATION_CLOSURE'
 put(OUT/'RESULT.json',wire(report))
 print(json.dumps({'status':report['status'],'render_started':len(renders),
  'render_completed':report['render_completed'],'outputs':len(outputs),
  'elapsed_seconds':report['elapsed_seconds'],'diagnostic_only':True},sort_keys=True))
require(report['status']=='PASS_MCP_PROFILE_OBSERVATION' and time.monotonic()-BEGAN<=180,
        'profile observation final original deadline')
