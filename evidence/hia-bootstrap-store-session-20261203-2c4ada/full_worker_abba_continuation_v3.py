import os,sys,pathlib,json,hashlib,stat,time,importlib.util,traceback,statistics
os.umask(0o077)
ROOT=pathlib.Path('/home/qian-qi/HeptaRuntimeTasks/hia-bootstrap-store-session-20261203-2c4ada-v1')
OLD=ROOT/'full-worker-abba-v2';OUT=ROOT/'full-worker-abba-v3-continuation';OUT.mkdir(mode=0o700);(OUT/'calls').mkdir(mode=0o700)
payload=json.loads(sys.stdin.buffer.read());observer=payload['observer'].encode();planraw=payload['plan'].encode()
assert hashlib.sha256(observer).hexdigest()==sys.argv[-2] and hashlib.sha256(planraw).hexdigest()==sys.argv[-1]
(OUT/'observer.py').write_bytes(observer);(OUT/'PLAN.json').write_bytes(planraw)
helperraw=(OLD/'owned-observer.py').read_bytes();assert hashlib.sha256(helperraw).hexdigest()=='51166edccbec513783dbcbf3611761634edd2c4f2d72e4e70779810f5f635c1b'
(OUT/'owned-observer.py').write_bytes(helperraw);spec=importlib.util.spec_from_file_location('owned',OUT/'owned-observer.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
readerraw=(OLD/'original-result-reader.py').read_bytes();assert hashlib.sha1(b'blob '+str(len(readerraw)).encode()+b'\0'+readerraw).hexdigest()=='b55fb35ec0124a89d81ed447dfd9b2de413eb3b9'
(OUT/'original-result-reader.py').write_bytes(readerraw);spec=importlib.util.spec_from_file_location('reader',OUT/'original-result-reader.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
PLAN=h.strict_json(planraw);START=time.monotonic();START_NS=time.time_ns()
REPORT={'schema':'hia.bootstrap-store-session.full-worker-abba-continuation.v3','status':'HOLD','passed':False,'captured':{},'calls':[],'performance_samples':[],'new_native_worker_calls':0,'reused_native_worker_calls':0,'normal_source_qualified':False,'common_campaign_qualified':False,'cold_180_plus_3_qualified':False,'mcp_600000ms_qualified':False,'original_aggregate_owner_passed':False,'uninterrupted_abba':False,'plan':h.pin(planraw),'observer':h.pin(observer)}
def capture(path,digest=None):
 raw,row=h.exact(path,digest) if digest else h.read(path)
 if str(path) in REPORT['captured']:assert REPORT['captured'][str(path)]==row,path
 REPORT['captured'][str(path)]=row;return raw
def snapshot(path):
 rows=[];q=path.lstat();assert stat.S_ISDIR(q.st_mode) and stat.S_IMODE(q.st_mode)==0o700 and q.st_uid==os.geteuid()
 for p in sorted(path.rglob('*')):
  s=p.lstat();assert s.st_uid==os.geteuid() and not p.is_symlink()
  if stat.S_ISDIR(s.st_mode):assert stat.S_IMODE(s.st_mode)==0o700
  else:
   assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and not s.st_mode&0o022
   raw,row=h.read(p);rows.append({'path':p.relative_to(path).as_posix(),'mode':stat.S_IMODE(s.st_mode),**h.pin(raw),'identity':row['stat']})
 return rows
def check_result(raw,process,state):
 value=h.strict_json(raw);ref=v.validate_result(h,value,process,request,identities,validator,raw)
 assert raw==expected_output
 state_rows=snapshot(state);namespace=(state/'store/namespace.bin').read_bytes();assert len(namespace)==16 and namespace==original_namespace
 manifestraw=(state/'artifacts'/ref['sha256']).read_bytes();assert hashlib.sha256(manifestraw).hexdigest()==ref['sha256']
 manifest=h.strict_json(manifestraw);assert manifest['schema']=='hepta.hia.agent.manifest.v1' and manifest['installation']==identities and manifest['catalog_sha256']==identities['catalog_sha256']
 refs=[*manifest['resources'].values(),*manifest['profile_manifests'].values()];assert len(refs)==26
 for artifact in refs:h.exact(state/'artifacts'/artifact['sha256'],artifact['sha256'])
 assert (state/'store/wal.data').stat().st_size>0
 return state_rows
try:
 assert PLAN['order']==['A','B','B','A'] and PLAN['continuation']['native_slots']==[3,4] and PLAN['continuation']['reuse_slots']==[1,2]
 assert PLAN['work_limit_seconds']==120 and PLAN['cleanup_limit_seconds']==3
 oldraw=capture(OLD/'REPORT.json',PLAN['continuation']['prior_report']['sha256']);assert len(oldraw)==651820;previous=h.strict_json(oldraw)
 assert previous['status']=='HOLD' and previous['passed'] is False and previous['error']['type']=='FileExistsError' and 'REPORT.partial.json' in previous['error']['message']
 assert len(previous['calls'])==len(previous['performance_samples'])==2 and [x['arm'] for x in previous['calls']]==['A','B']
 assert {p.name for p in (OLD/'calls').iterdir()}=={'01-A','02-B'}
 oldplan=h.strict_json(capture(OLD/'PLAN.json','b1812038487df1c729542a41c1d12ce882dd0ca7ca54dfd35535e0683bfcc83a'))
 assert oldplan['order']==PLAN['order'] and oldplan['source_commit']==PLAN['source_commit']
 for path,row in previous['captured'].items():
  raw=capture(path,row['sha256']);assert REPORT['captured'][path]==row,path
 prep=h.strict_json(capture(ROOT/'full-entry-preparation-v2/REPORT.json'));assert prep['passed'] is True and prep['inputs_unchanged'] is True
 BASE=pathlib.Path('/home/qian-qi/HeptaRuntimeTasks/hia-E-bootstrap-mcp-component-20261203-2c4ada-v1')
 installations={'A':BASE/'preparation-v2/private/native-installation','B':pathlib.Path(prep['candidate']['installation'])};entries={}
 identities=prep['identities'];names=list(previous['roles']['baseline']);assert len(names)==168
 for arm,installation in installations.items():
  declared=PLAN['baseline' if arm=='A' else 'candidate']
  image=capture(installation/'hia-agent-worker',declared['entry_sha256']);assert len(image)==declared['entry_bytes'];entries[arm]=image
  cfg,parts=h.sections(image);assert h.strict_json(parts[5])==identities
  capsule=capture(installation/'evaluate-full-worker-capsule.bin');assert h.words(parts[3])==['evaluate-full-worker-capsule.bin',hashlib.sha256(capsule).hexdigest()]
  assert capture(installation/'worker.json',identities['native_helpers_sha256'])==parts[1]
  rows,_=h.capsule_parts(capsule);assert len(rows)==168
  authority=previous['roles']['baseline' if arm=='A' else 'candidate'];assert sum(x['bytes'] for x in authority.values())==declared['role_bytes']
  # Normal named inventory is read from the unchanged exact source; JSON object
  # sorting is never treated as native ordinal order.
  sys.path.insert(0,str(ROOT/'source'))
  from tools.generate_hia_worker_evaluate_launcher import inventory
  native_names=inventory();assert len(native_names)==168 and set(native_names)==set(authority)
  for (ordinal,size,digest),name in zip(rows,native_names):
   value=capture(installation/'store'/h.PACKAGE/name,digest.hex());assert h.pin(value)==authority[name] and len(value)==size
 catalog=h.strict_json(capture(ROOT/'source/docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json',identities['catalog_sha256']))
 tool=[x for x in catalog['tools'] if x['name']=='hia_describe'];assert len(tool)==1
 validator=v.jsonschema.Draft202012Validator(tool[0]['outputSchema']);v.WIRE=PLAN['input_sha256']
 wire=capture(ROOT/'full-entry-native-session-v2/calls/fresh-state-describe/stdin.raw',PLAN['input_sha256']);assert len(wire)==350
 request=h.strict_json(wire);canonical=dict(request);del canonical['request_sha256'];assert hashlib.sha256(h.encoded(canonical)).hexdigest()==request['request_sha256']
 expected_output=capture(ROOT/'full-entry-native-session-v2/calls/fresh-state-describe/stdout.raw',PLAN['output_sha256']);assert len(expected_output)==1616
 original_state=ROOT/PLAN['state_template'];original_rows=snapshot(original_state);assert len(original_rows)==69
 original_namespace=capture(original_state/'store/namespace.bin')
 REPORT['previous_original_report']=h.pin(oldraw)
 REPORT['observer_pause']={'last_completed_process_file_mtime_ns':(OLD/'calls/02-B/process.json').stat().st_mtime_ns,'held_observer_report_mtime_ns':(OLD/'REPORT.json').stat().st_mtime_ns,'continuation_preflight_start_unix_ns':START_NS,'scope':'Fixed samples retained across observer-only pause. No completed native slot is repeated; original owner remains HOLD.'}
 for slot,row in enumerate(previous['calls'],1):
  arm=PLAN['order'][slot-1];folder=OLD/'calls'/('%02d-%s'%(slot,arm));pin=PLAN['continuation']['prior_processes'][slot-1]
  rawprocess=capture(folder/'process.json',pin['sha256']);assert len(rawprocess)==pin['bytes'];process=h.strict_json(rawprocess);assert process==row['call']
  assert process['work_seconds']==pin['work_seconds'] and process['cleanup_seconds']==pin['cleanup_seconds']
  assert capture(folder/'stdin.raw')==wire and capture(folder/'stderr.raw')==b''
  raw=capture(folder/'stdout.raw',PLAN['output_sha256']);state=OLD/('state-%02d-%s'%(slot,arm));state_rows=check_result(raw,process,state)
  saved=h.strict_json(capture(OLD/('STATE-%02d-AFTER.json'%slot)));assert saved==state_rows
  REPORT['calls'].append({**row,'origin':'prior completed immutable slot','call_directory':str(folder),'state_directory':str(state)})
  REPORT['performance_samples'].append(previous['performance_samples'][slot-1]);REPORT['reused_native_worker_calls']+=1
  for state_row in state_rows:capture(state/state_row['path'],state_row['sha256'])
 for slot in (3,4):
  arm=PLAN['order'][slot-1];target=OUT/('state-%02d-%s'%(slot,arm));target.mkdir(mode=0o700)
  for path in sorted(original_state.rglob('*')):
   info=path.lstat();dest=target/path.relative_to(original_state)
   if stat.S_ISDIR(info.st_mode):dest.mkdir(mode=0o700)
   else:h.write(dest,capture(path),stat.S_IMODE(info.st_mode))
  copied=snapshot(target);assert [{k:r[k] for k in ('path','mode','bytes','sha256')} for r in copied]==[{k:r[k] for k in ('path','mode','bytes','sha256')} for r in original_rows]
  h.save(OUT/('STATE-%02d-BEFORE.json'%slot),copied)
 REPORT['prepared_seconds']=time.monotonic()-START
 REPORT['host']={'uname':list(os.uname()),'loadavg':pathlib.Path('/proc/loadavg').read_text()}
 h.save(OUT/'PREFLIGHT.json',REPORT)
 print(json.dumps({'phase':'continuation-preflight-complete','reused_slots':2,'new_slots':[3,4],'prepared_seconds':REPORT['prepared_seconds']}),flush=True)
 templateargs=list(previous['calls'][0]['call']['arguments'])
 for slot in (3,4):
  arm=PLAN['order'][slot-1];state=OUT/('state-%02d-%s'%(slot,arm));args=list(templateargs)
  for flag,value in [('--state-root',str(state)),('--native-helpers-manifest',str(installations[arm]/'worker.json'))]:
   assert args.count(flag)==1;args[args.index(flag)+1]=value
  if slot==3:
   REPORT['observer_pause']['remaining_slot3_start_unix_ns']=time.time_ns()
   REPORT['observer_pause']['wall_gap_since_original_report_ns']=REPORT['observer_pause']['remaining_slot3_start_unix_ns']-REPORT['observer_pause']['held_observer_report_mtime_ns']
  REPORT['new_native_worker_calls']+=1
  raw,process=h.run_owned(entries[arm],args,wire,OUT/'calls'/('%02d-%s'%(slot,arm)),installed_path=installations[arm]/'hia-agent-worker')
  state_rows=check_result(raw,process,state);h.save(OUT/('STATE-%02d-AFTER.json'%slot),state_rows)
  REPORT['calls'].append({'slot':slot,'arm':arm,'call':process,'response':h.pin(raw),'state_files':len(state_rows),'manifest_references':26,'namespace_sha256':hashlib.sha256(original_namespace).hexdigest(),'origin':'new unfinished original slot','call_directory':str(OUT/'calls'/('%02d-%s'%(slot,arm))),'state_directory':str(state)})
  REPORT['performance_samples'].append({'slot':slot,'arm':arm,'work_seconds':process['work_seconds'],'cleanup_seconds':process['cleanup_seconds']})
  h.save(OUT/('CHECKPOINT-%02d.json'%slot),REPORT)
  print(json.dumps({'phase':'sample-complete','slot':slot,'arm':arm,'work_seconds':process['work_seconds'],'cleanup_seconds':process['cleanup_seconds'],'response':h.pin(raw)}),flush=True)
 for path,row in REPORT['captured'].items():_,after=h.read(path);assert after==row,path
 assert snapshot(original_state)==original_rows
 values={arm:[x['work_seconds'] for x in REPORT['performance_samples'] if x['arm']==arm] for arm in ('A','B')}
 assert len(REPORT['calls'])==4 and REPORT['new_native_worker_calls']==REPORT['reused_native_worker_calls']==2 and all(len(x)==2 for x in values.values())
 a=statistics.mean(values['A']);b=statistics.mean(values['B'])
 REPORT['summary']={'A':values['A'],'B':values['B'],'A_mean_seconds':a,'B_mean_seconds':b,'relative_mean_reduction':(a-b)/a,'interpretation':'Interrupted fixed-order ABBA, two retained samples per arm; original aggregate owner stays HOLD. Not common MCP or cold qualification.'}
 REPORT['cost_scope']={'original_observer_wall_seconds':previous['wall_seconds'],'original_preparation_seconds':previous['prepared_seconds'],'continuation_preparation_seconds':REPORT['prepared_seconds'],'native_work_seconds_all_four':sum(x['work_seconds'] for x in REPORT['performance_samples']),'wall_from_original_job_creation_seconds':(time.time_ns()/1000000-PLAN['continuation']['prior_job_created_unix_ms'])/1000,'original_aggregate_owner_stays_HOLD':True}
 REPORT.update(status='PASS',passed=True,inputs_unchanged=True,source_state_unchanged=True,fixed_sequence_complete=True)
except BaseException as e:REPORT['error']={'type':type(e).__name__,'message':str(e),'traceback':traceback.format_exc()}
finally:
 REPORT['wall_seconds']=time.monotonic()-START;h.save(OUT/'REPORT.json',REPORT)
 print(json.dumps({k:REPORT.get(k) for k in ('status','passed','error','performance_samples','summary','observer_pause','cost_scope','new_native_worker_calls','reused_native_worker_calls','wall_seconds')},sort_keys=True),flush=True)
sys.exit(0 if REPORT['passed'] else 1)
