"""One complete Core lowering author under the original owner; diagnostic only."""
import cProfile,importlib.metadata,io,json,marshal,sys,time,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
ROOT=Path(sys.argv[1]);OUT=Path(sys.argv[2]);OUT.mkdir(mode=0o700)
sys.path.insert(0,str(ROOT))
BEGAN=time.monotonic();PROFILE=cProfile.Profile()
report={'schema':'hepta.audit.core-lowering-author-profile.v1','status':'STARTED',
 'base':'57f980c0b889d24fc6235350b6d7b0fdf7f6a99c','qualification_seconds':180,
 'tests_completed':0,'claims':{'original110_qualified':False,'source_qualified':False,
 'cold_qualified':False,'native_qualified':False,'installation_qualified':False,
 'production_validation_removed':False,'cross_request_cache_added':False},
 'profile_scope':'fixed57 plus the two complete successful worklist leaves; original core_lowering.write once, complete 33 documents and 34 outputs; only destination paths projected to observation',
 'profile_observation':'cProfile is paused only for observer evidence writes; the original owner clock is never paused',
 'closure':[]}
original=None;observed=None;patched={};renders=[];outputs=[];phases=[];profile_ids={}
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
 from tools import generate_hia_core_lowering as core
 from hepta import hia_program as program
 abi_raw,abi_ref=read(ROOT/'docs/HIA_CORE_LOWERING_ABI.json')
 expected_abi=json.loads(abi_raw)
 names=['core_lowering_pool',*expected_abi['units']]
 require(len(names)==33 and len(set(names))==33
         and all(type(name) is str and '/' not in name and name.startswith('core_lowering_')
                 for name in names),'complete original lowering output domain')
 products=OUT/'products';metadata=products/'HIA_CORE_LOWERING_ABI.json'
 def original_author():
  return core.write(products,metadata)
 generated_paths=phase('author-write',original_author)
 require(generated_paths==[str(products/(name+'.hepta')) for name in names],
         'original complete returned unit paths and order')
 for name in names:
  logical='examples/hia_bootstrap/'+name+'.hepta'
  raw,generated=read(products/(name+'.hepta'))
  expected,expected_ref=read(ROOT/logical)
  require(raw==expected,'complete lowering output differs: '+logical)
  matching=[row for row in renders if row['state']=='COMPLETE'
            and row['module']==name and row['output']['bytes']==len(raw)
            and row['output']['sha256']==sha(raw)]
  require(len(matching)==1 and admitted(matching[0]['output'])==raw,
          'one complete original render per lowering source')
  item={'logical':logical,'generated':generated,'tracked':expected_ref,
        'full_bytes_equal':True,'render_ordinal':matching[0]['ordinal']}
  outputs.append(item)
  put(OUT/'comparisons'/('%04d.COMPLETE.json'%(len(outputs)-1)),wire(item))
 metadata_raw,metadata_ref=read(metadata)
 require(metadata_raw==abi_raw,'complete lowering ABI bytes differ')
 outputs.append({'logical':'docs/HIA_CORE_LOWERING_ABI.json','generated':metadata_ref,
                 'tracked':abi_ref,'full_bytes_equal':True})
 put(OUT/'comparisons'/'0033.COMPLETE.json',wire(outputs[-1]))
 require(set(snapshot(products))=={name+'.hepta' for name in names}|{'HIA_CORE_LOWERING_ABI.json'},
         'complete generated file domain has extra or missing output')
 report['unit_names']=names
 report['original_maintenance_command']=['-m','tools.generate_hia_core_lowering']
 report['actual_public_call']={'function':'tools.generate_hia_core_lowering.write',
                              'output':str(products),'metadata':str(metadata)}
 PROFILE.disable();current_phase='completed'
 require(len(renders)==33 and all(row['state']=='COMPLETE' for row in renders)
         and len(outputs)==34,'complete natural canonical renderer and output coverage')
 stats=PROFILE.getstats()
 count=lambda code:sum(entry.callcount for entry in stats if entry.code is code)
 report['production_calls']={'compact_authoring_cfg':count(author.compact_authoring_cfg.__code__),
                            'fold_authoring_constants':count(author.fold_authoring_constants.__code__),
                            'total_scalar_functions':count(author.total_scalar_functions.__code__),
                            'verify_program':count(program.verify_program.__code__),
                            'document':count(core.document.__code__),
                            'generated':count(core.generated.__code__),
                            'render_assembly':count(original.__code__)}
 require(report['production_calls']=={'compact_authoring_cfg':33,'fold_authoring_constants':0,
          'total_scalar_functions':33,'verify_program':132,'document':33,
          'generated':1,'render_assembly':33},'complete original production call domain')
 report['profile']=checkpoint('FINAL',True)
 PROFILE.create_stats();buffer=io.BytesIO();marshal.dump(PROFILE.stats,buffer)
 report['raw_profile']=put(OUT/'PROFILE.pstats',buffer.getvalue())
 report['status']='PASS_CORE_LOWERING_PROFILE_OBSERVATION'
except BaseException:
 report['status']='FAIL_CORE_LOWERING_PROFILE_OBSERVATION';report['error']=traceback.format_exc()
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
 report['outputs_completed']=len(outputs);report['compaction_calls']=report.get('production_calls',{}).get('compact_authoring_cfg',0)
 report['renders']=put(OUT/'RENDERS.json',wire(renders));report['outputs']=put(OUT/'OUTPUTS.json',wire(outputs))
 report['profiles']=profiles;report['elapsed_seconds']=time.monotonic()-BEGAN
 if report['closure'] or report['elapsed_seconds']>180:report['status']='FAIL_CORE_LOWERING_PROFILE_OBSERVATION_CLOSURE'
 put(OUT/'RESULT.json',wire(report))
 print(json.dumps({'status':report['status'],'render_started':len(renders),
  'render_completed':report['render_completed'],'outputs':len(outputs),
  'elapsed_seconds':report['elapsed_seconds'],'diagnostic_only':True},sort_keys=True))
require(report['status']=='PASS_CORE_LOWERING_PROFILE_OBSERVATION' and time.monotonic()-BEGAN<=180,
        'profile observation final original deadline')
