"""One independent 180+3 observation; retained timeout is not refresh qualification."""
import json,os,sys,time,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
BEGAN=time.monotonic();input_path=Path(sys.argv[1]);input_raw,input_ref=read(input_path);cfg=json.loads(input_raw)
OUT=Path(cfg['output']);OUT.mkdir(mode=0o700);ROOT=Path(cfg['root'])
report={'schema':'hepta.audit.fixed57-maintenance-performance-observation.v1','status':'STARTED',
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
 require(cfg['performance_observation_only'] is True and cfg['qualification_seconds']==180 and cfg['cleanup_seconds']==3 and cfg['whole_seconds']==570,'unchanged requested bounds')
 source_before=json.loads(hold(cfg['source']));git_before=json.loads(hold(cfg['git']))
 require(snapshot(ROOT,True)==source_before and len(source_before)==7197 and sum(x['bytes'] for x in source_before.values())==293360988,'full source before')
 require(snapshot(ROOT/'.git')==git_before,'full Git before')
 tools_before=json.loads(hold(cfg['tools']))
 prefix_before=json.loads(hold(cfg['prefix_files']));site_before=json.loads(hold(cfg['site_files']))
 require(snapshot(Path(cfg['prefix']))==prefix_before and snapshot(Path(cfg['site']))==site_before,'complete private tool domains before')
 for name,reference in tools_before.items():require(read(Path(name))[1]==reference,'actual tool before')
 preparation=json.loads(hold(cfg['preparation']));require(preparation['status']=='READY_OBSERVATION_ONLY' and preparation['closure']==[],'preparation')
 for reference in cfg['held'].values():hold(reference)
 for name in ('observer','common','run'):hold(cfg[name])
 owner=load_module('fixed57_performance_owner',ROOT/'tools/hia_selfhost_process_owner.py')
 require(read(ROOT/'tools/hia_selfhost_process_owner.py')[1]['sha256']=='415fc329ce3feae64dc6d3dc10aa1863a992d7b6ac1e83bc0df6a4fbaf72ceea','original owner implementation')
 events=OUT/'commands';environment=dict(cfg['environment'])
 require(environment['HOME']==os.environ['HOME'],'real HOME')
 require(not any(k in environment for k in ('LD_LIBRARY_PATH','PYTHONPATH','PYTHONHOME','PKG_CONFIG_PATH')),'unreviewed environment field')
 argv=[sys.executable,'-I','-B',cfg['observer']['path'],str(ROOT),str(events)]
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
 report['owner']=returned;report['original_refresh_result']={'status':returned['status'],'returncode':returned['returncode'],'timed_out':returned['timed_out']}
 command_path=events/'MAINTENANCE_COMMANDS.json'
 if command_path.exists():
  command_raw,command_ref=read(command_path);planned=json.loads(command_raw);report['planned_commands']=command_ref
  require(len(planned['commands'])==110,'complete planned author domain')
 calls=[];report['calls']=calls
 for i in range(110):
  folder=events/('%03d'%i)
  if not folder.exists():continue
  start_path=folder/'START.json'
  if not start_path.exists():
   calls.append({'ordinal':i,'state':'no_durable_start_record','files':snapshot(folder)})
   continue
  start_raw,start_ref=read(start_path)
  try:start=json.loads(start_raw)
  except ValueError:
   calls.append({'ordinal':i,'state':'incomplete_start_metadata','raw':start_ref});continue
  require(planned is not None and start['ordinal']==i and start['label']==planned['commands'][i]['label'] and start['arguments']==planned['commands'][i]['arguments'],'observed command order')
  item={'ordinal':i,'label':start['label'],'start':start_ref,'state':'entered_not_returned',
   'stdout':None,'stderr':None,'actual_spawn_inferred':False};calls.append(item)
  completed=folder/'COMPLETE.json'
  if completed.exists():
   data,ref=read(completed);value=json.loads(data)
   require(value['ordinal']==i and value['label']==start['label'] and value['start']==start_ref,'complete record relation')
   require(value['elapsed_ns']==value['run_returned_ns']-value['run_started_ns']>=0,'actual subprocess duration')
   require(value['entry_persistence_ns']==value['run_started_ns']-start['call_entered_ns']>=0,'instrumentation cost relation')
   hold(value['stdout']);hold(value['stderr'])
   item.update(state='returned',complete=ref,elapsed_ns=value['elapsed_ns'],
    entry_persistence_ns=value['entry_persistence_ns'],returncode=value['returncode'],
    stdout=value['stdout'],stderr=value['stderr'])
  elif (folder/'EXCEPTION.json').exists():
   item.update(state='raised',exception=read(folder/'EXCEPTION.json')[1])
 report['dependency_probes']=[]
 for folder in sorted(events.glob('dependency-*')):
  record={'directory':str(folder),'files':snapshot(folder)};report['dependency_probes'].append(record)
  complete=folder/'COMPLETE.json'
  if complete.exists():
   value=json.loads(read(complete)[0]);hold(value['stdout']);hold(value['stderr'])
   require(value['elapsed_ns']==value['run_returned_ns']-value['run_started_ns']>=0,'dependency timing relation')
   record['complete']=value
 report['entered_calls']=sum(x['state'] in ('entered_not_returned','returned','raised') for x in calls)
 report['returned_calls']=sum(x['state']=='returned' for x in calls)
 report['incomplete_calls']=[x['ordinal'] for x in calls if x['state']!='returned']
 report['completed_subprocess_elapsed_ns']=sum(x.get('elapsed_ns',0) for x in calls)
 report['entry_logging_elapsed_ns']=sum(x.get('entry_persistence_ns',0) for x in calls)
 report['missing_incomplete_streams']='An owner-killed subprocess.run did not return its PIPE buffers. No empty or complete stream is asserted for that call.'
 report['status']='OBSERVED_ORIGINAL_REFRESH_TIMEOUT' if returned['timed_out'] else ('OBSERVED_ORIGINAL_REFRESH_RETURN' if returned['returncode']==0 else 'OBSERVED_ORIGINAL_REFRESH_FAILURE')
except BaseException:
 report['status']='FAIL_PERFORMANCE_OBSERVATION';report['error']=traceback.format_exc()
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
 if report['closure'] or report['elapsed_seconds']>570:report['status']='FAIL_PERFORMANCE_OBSERVATION_CLOSURE'
 report['observation_valid']=report['status'].startswith('OBSERVED_')
 reference=put(OUT/'REPORT.json',wire(report))
 print(json.dumps({'status':report['status'],'report':reference,'entered_calls':report.get('entered_calls'),
  'returned_calls':report.get('returned_calls'),'elapsed_seconds':report['elapsed_seconds'],'qualification':False},sort_keys=True))
final_elapsed=time.monotonic()-BEGAN
final_valid=report['observation_valid'] and final_elapsed<=570
put(OUT/'EXIT.json',wire({'observation_valid':final_valid,'elapsed_seconds':final_elapsed,
 'whole_seconds':570,'report':reference,'qualification':False}))
raise SystemExit(0 if final_valid and time.monotonic()-BEGAN<=570 else 1)
