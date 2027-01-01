"""One Core lowering author diagnostic under original180+3 and whole570; no qualification transfer."""
import json,os,sys,time,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
BEGAN=time.monotonic();input_path=Path(sys.argv[1]);input_raw,input_ref=read(input_path);cfg=json.loads(input_raw)
OUT=Path(cfg['output']);OUT.mkdir(mode=0o700);ROOT=Path(cfg['root'])
report={'schema':'hepta.audit.core-lowering-author-profile-owner.v1','status':'STARTED',
 'base':cfg['base'],'tree':cfg['tree'],'input':input_ref,'qualification_seconds':180,'cleanup_seconds':3,
 'whole_seconds':570,'observational_instrumentation':True,'qualification_inherited':False,
 'source_author_complete_gate_qualified':False,'source_qualified':False,'cold_qualified':False,
 'native_qualified':False,'installation_qualified':False,'closure':[]}
source_before=None;git_before=None;tools_before=None;prefix_before=None;site_before=None
held={str(input_path):input_ref};returned=None;planned=None
def hold(ref):
 raw=admitted(ref);held[ref['path']]=ref;return raw
try:
 require(cfg['base']=='57f980c0b889d24fc6235350b6d7b0fdf7f6a99c' and cfg['tree']=='1c305c2af06c0e9c057631790dc94132f3fe6643','fixed source identity')
 require(cfg['component_only'] is True and cfg['qualification_seconds']==180 and cfg['cleanup_seconds']==3 and cfg['whole_seconds']==570,'unchanged requested bounds')
 source_before=json.loads(hold(cfg['source']));git_before=json.loads(hold(cfg['git']))
 require(snapshot(ROOT,True)==source_before and len(source_before)==7197 and sum(x['bytes'] for x in source_before.values())==293387028==cfg['expected_source_bytes'],'full source before')
 require(snapshot(ROOT/'.git')==git_before,'full Git before')
 tools_before=json.loads(hold(cfg['tools']))
 prefix_before=json.loads(hold(cfg['prefix_files']));site_before=json.loads(hold(cfg['site_files']))
 require(snapshot(Path(cfg['prefix']))==prefix_before and snapshot(Path(cfg['site']))==site_before,'complete private tool domains before')
 for name,reference in tools_before.items():require(read(Path(name))[1]==reference,'actual tool before')
 preparation=json.loads(hold(cfg['preparation']));require(preparation['status']=='READY_CORE_LOWERING_PROFILE_OBSERVATION' and preparation['closure']==[],'preparation')
 for reference in cfg['held'].values():hold(reference)
 require(preparation['candidate_relation']==cfg['candidate_relation'],'candidate origin relation')
 hold(cfg['candidate_relation'])
 for name in ('child','common','run'):hold(cfg[name])
 owner=load_module('fixed57_component_owner',ROOT/'tools/hia_selfhost_process_owner.py')
 require(read(ROOT/'tools/hia_selfhost_process_owner.py')[1]['sha256']=='415fc329ce3feae64dc6d3dc10aa1863a992d7b6ac1e83bc0df6a4fbaf72ceea','original owner implementation')
 events=OUT/'commands';environment=dict(cfg['environment'])
 require(environment['HOME']==os.environ['HOME'],'real HOME')
 require(not any(k in environment for k in ('LD_LIBRARY_PATH','PYTHONPATH','PYTHONHOME','PKG_CONFIG_PATH')),'unreviewed environment field')
 argv=[sys.executable,'-I','-B',cfg['child']['path'],str(ROOT),str(events)]
 report['invocation']={'argv':argv,'env':environment,'cwd':str(ROOT)}
 returned=owner.run_owned(argv,cwd=ROOT,env=environment,stdout_path=OUT/'stdout.bin',stderr_path=OUT/'stderr.bin',
  receipt_path=OUT/'owner.json',qualification_seconds=180,cleanup_seconds=3)
 report['returned']=put(OUT/'RETURNED.json',wire(returned))
 receipt_raw,receipt_ref=read(OUT/'owner.json');receipt=json.loads(receipt_raw)
 request_raw,request_ref=read(OUT/'owner.json.request.json');request=json.loads(request_raw)
 report['owner_files']={name:read(OUT/name)[1] for name in ('owner.json','owner.json.request.json','owner.json.stdout.log','owner.json.stderr.log','stdout.bin','stderr.bin','RETURNED.json')}
 require(set(returned)==set(receipt)|{'supervisor_returncode','receipt_sha256'} and all(returned[k]==v for k,v in receipt.items()),'raw receipt and returned domain')
 require(returned['receipt_sha256']==sha(receipt_raw) and returned['request_sha256']==sha(request_raw),'raw owner hashes')
 require(request['command']==argv and request['cwd']==str(ROOT) and request['env']==environment and request['qualification_seconds']==180 and request['cleanup_seconds']==3,'actual original owner request')
 require(request['deadline_ns']==request['started_ns']+180_000_000_000,'single original absolute deadline')
 cleanup=returned['cleanup']
 require(cleanup['complete'] and cleanup['observed_echild'] and not cleanup['remaining_direct_children'] and not cleanup['errors'] and not cleanup['deadline_exceeded'],'original owner closure')
 require(not returned['event_overflow'] and not returned['interrupted_signals'],'owner observation complete')
 report['owner']=returned;report['original_component_owner_result']={'status':returned['status'],'returncode':returned['returncode'],'timed_out':returned['timed_out']}
 require(returned['status']=='OWNED_PROCESS_COMPLETED' and returned['returncode']==0
         and returned['supervisor_returncode']==0 and not returned['timed_out'],'actual component owner failed')
 result_raw,result_ref=read(events/'RESULT.json');result=json.loads(result_raw)
 require(result['status']=='PASS_CORE_LOWERING_PROFILE_OBSERVATION' and result['closure']==[]
         and result['tests_completed']==0 and result['groups_completed']==1
         and result['render_started']==result['render_completed']==33
         and result['outputs_completed']==34 and result['compaction_calls']==33
         and result['production_calls']=={'compact_authoring_cfg':33,'fold_authoring_constants':0,
          'total_scalar_functions':33,'verify_program':132,'document':33,
          'generated':1,'render_assembly':33}
         and result['elapsed_seconds']<=180,'complete Core lowering profile observation')
 report['component_result']=result_ref
 report['tests_completed']=result['tests_completed']
 report['author_groups']=result['phases']
 report['compaction_calls']=result['compaction_calls']
 report['outputs_completed']=result['outputs_completed']
 report['production_calls']=result['production_calls']
 report['profile']=result['profile'];report['raw_profile']=result['raw_profile']
 report['diagnostic_only']=True
 report['status']='PASS_CORE_LOWERING_PROFILE_OBSERVATION'
except BaseException:
 report['status']='FAIL_CORE_LOWERING_PROFILE_OBSERVATION';report['error']=traceback.format_exc()
finally:
 for label,root0,before0,skip0 in (
  ('source',ROOT,source_before,True),('git',ROOT/'.git',git_before,False),
  ('python_prefix',Path(cfg['prefix']),prefix_before,False),('dependency_site',Path(cfg['site']),site_before,False)):
  if before0 is None:continue
  try:
   after=snapshot(root0,skip0);report[label+'_after']=put(OUT/(label.upper()+'_AFTER.json'),wire(after))
   if after!=before0:report['closure'].append(label+' changed')
  except BaseException as error:report['closure'].append({label:repr(error)})
 if tools_before is not None:
  try:
   after={name:read(Path(name))[1] for name in tools_before};report['tools_after']=put(OUT/'TOOLS_AFTER.json',wire(after))
   if after!=tools_before:report['closure'].append('tools changed')
  except BaseException as error:report['closure'].append({'tools':repr(error)})
 for name,reference in cfg['aliases'].items():
  try:
   pp=Path(name);now={'lstat':stamp(pp.lstat()),'resolved':str(pp.resolve(strict=True)),'link':os.readlink(pp) if pp.is_symlink() else None}
   if now!=reference:report['closure'].append({'alias_changed':name})
  except BaseException as error:report['closure'].append({'alias':name,'error':repr(error)})
 for name,reference in held.items():
  try:
   if read(Path(name))[1]!=reference:report['closure'].append({'input_changed':name})
  except BaseException as error:report['closure'].append({'input':name,'error':repr(error)})
 report['elapsed_seconds']=time.monotonic()-BEGAN
 if report['closure'] or report['elapsed_seconds']>570:report['status']='FAIL_CORE_LOWERING_PROFILE_OBSERVATION_CLOSURE'
 report['component_valid']=report['status']=='PASS_CORE_LOWERING_PROFILE_OBSERVATION'
 reference=put(OUT/'REPORT.json',wire(report))
 print(json.dumps({'status':report['status'],'report':reference,'tests_completed':report.get('tests_completed'),
  'compaction_calls':report.get('compaction_calls'),'elapsed_seconds':report['elapsed_seconds'],'qualification':False},sort_keys=True))
final_elapsed=time.monotonic()-BEGAN
final_valid=report['component_valid'] and final_elapsed<=570
put(OUT/'EXIT.json',wire({'component_valid':final_valid,'elapsed_seconds':final_elapsed,
 'whole_seconds':570,'report':reference,'qualification':False}))
raise SystemExit(0 if final_valid and time.monotonic()-BEGAN<=570 else 1)
