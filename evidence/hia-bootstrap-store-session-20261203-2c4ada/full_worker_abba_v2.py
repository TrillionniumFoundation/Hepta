import os,sys,pathlib,json,hashlib,stat,time,importlib.util,traceback,subprocess,statistics
os.umask(0o077)
ROOT=pathlib.Path('/home/qian-qi/HeptaRuntimeTasks/hia-bootstrap-store-session-20261203-2c4ada-v1')
OUT=ROOT/'full-worker-abba-v2';OUT.mkdir(mode=0o700);(OUT/'calls').mkdir(mode=0o700)
payload=json.loads(sys.stdin.buffer.read());observer=payload['observer'].encode();plan_raw=payload['plan'].encode();reader_raw=payload['reader'].encode()
assert hashlib.sha256(observer).hexdigest()==sys.argv[-2] and hashlib.sha256(plan_raw).hexdigest()==sys.argv[-1]
(OUT/'observer.py').write_bytes(observer);(OUT/'PLAN.json').write_bytes(plan_raw);(OUT/'original-result-reader.py').write_bytes(reader_raw)
assert hashlib.sha1(b'blob '+str(len(reader_raw)).encode()+b'\0'+reader_raw).hexdigest()=='b55fb35ec0124a89d81ed447dfd9b2de413eb3b9'
BASE=pathlib.Path('/home/qian-qi/HeptaRuntimeTasks/hia-E-bootstrap-mcp-component-20261203-2c4ada-v1')
hp=BASE/'hia_e_worker_bootstrap_entry_component.py';helper_raw=hp.read_bytes();assert hashlib.sha256(helper_raw).hexdigest()=='51166edccbec513783dbcbf3611761634edd2c4f2d72e4e70779810f5f635c1b'
(OUT/'owned-observer.py').write_bytes(helper_raw);spec=importlib.util.spec_from_file_location('owned',OUT/'owned-observer.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
spec=importlib.util.spec_from_file_location('reader',OUT/'original-result-reader.py');v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
PLAN=h.strict_json(plan_raw)
REPORT={'schema':'hia.bootstrap-store-session.full-worker-abba.v2','status':'HOLD','passed':False,'plan':h.pin(plan_raw),'observer':h.pin(observer),'captured':{},'calls':[],'performance_samples':[],'normal_source_qualified':False,'common_campaign_qualified':False,'mcp_600000ms_qualified':False,'cold_180_plus_3_qualified':False,'automatic_retry':False}
START=time.monotonic()
def capture(path,expected=None):
 b,row=h.exact(path,expected) if expected else h.read(path)
 old=REPORT['captured'].get(str(path))
 assert old is None or old==row,('changed during preflight',str(path))
 REPORT['captured'][str(path)]=row
 return b
def snapshot(path):
 rows=[]
 q=path.lstat();assert stat.S_ISDIR(q.st_mode) and stat.S_IMODE(q.st_mode)==0o700 and q.st_uid==os.geteuid()
 for p in sorted(path.rglob('*')):
  s=p.lstat();assert s.st_uid==os.geteuid() and not p.is_symlink()
  if stat.S_ISDIR(s.st_mode):assert stat.S_IMODE(s.st_mode)==0o700
  else:
   assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and not s.st_mode&0o022
   raw,row=h.read(p);rows.append({'path':p.relative_to(path).as_posix(),'mode':stat.S_IMODE(s.st_mode),**h.pin(raw),'identity':row['stat']})
 return rows
try:
 assert PLAN['order']==['A','B','B','A'] and PLAN['work_limit_seconds']==120 and PLAN['cleanup_limit_seconds']==3
 assert PLAN['source_commit']=='11c9ddb3cb57cc339a2252a766077cb2efcd8618'
 freeze=h.strict_json(capture(ROOT/'source-freeze-v1/REPORT.json','aca1d399d830f639128e439c9e4d4561e748b2a7970d19eecbf60613d03b9cc5'))
 assert freeze['passed'] is True and len(freeze['files'])==8
 for row in freeze['files']:
  raw=capture(ROOT/'source'/row['path'],row['sha256']);assert len(raw)==row['bytes']
  assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['git_blob']
 prep=h.strict_json(capture(ROOT/'full-entry-preparation-v2/REPORT.json'));assert prep['passed'] is True and prep['inputs_unchanged'] is True
 installations={'A':BASE/'preparation-v2/private/native-installation','B':pathlib.Path(prep['candidate']['installation'])}
 oldphase=h.strict_json(capture(BASE/'worker-phase-diagnosis-v2/REPORT.json'))
 oldargs=oldphase['calls'][1]['call']['arguments'];pivot=oldargs.index('--')
 assert oldargs[pivot+1]==str(installations['A']/'hia-agent-worker')
 templateargs=oldargs[pivot+2:]
 assert templateargs[:5]==['-B','-E','-s','-m','hepta.hia_agent_worker']
 wire=capture(ROOT/'full-entry-native-session-v2/calls/fresh-state-describe/stdin.raw',PLAN['input_sha256'])
 assert len(wire)==PLAN['input_bytes'];request=h.strict_json(wire);canonical=dict(request);del canonical['request_sha256']
 assert hashlib.sha256(h.encoded(canonical)).hexdigest()==request['request_sha256']
 expected_output=capture(ROOT/'full-entry-native-session-v2/calls/fresh-state-describe/stdout.raw',PLAN['output_sha256']);assert len(expected_output)==PLAN['output_bytes']
 # Resolve the unchanged normal inventory author, then authenticate every actual
 # role against both exact normal capsules. No subset or cached authorization.
 sys.path.insert(0,str(ROOT/'source'))
 for rel in ['tools/generate_hia_worker_evaluate_launcher.py','tools/generate_hia_worker_flow_packer.py']:
  capture(ROOT/'source'/rel)
 from tools.generate_hia_worker_evaluate_launcher import inventory
 names=inventory();assert len(names)==168 and len(set(names))==168
 entries={};identities=None;role_sets={};manifest_sets={};capsules={}
 for arm,installation in installations.items():
  declared=PLAN['baseline' if arm=='A' else 'candidate']
  entry=capture(installation/'hia-agent-worker',declared['entry_sha256']);assert len(entry)==declared['entry_bytes'];entries[arm]=entry
  config,parts=h.sections(entry);ids=h.strict_json(parts[5])
  if identities is None:identities=ids
  assert ids==identities==prep['identities']
  assert capture(installation/'worker.json',ids['native_helpers_sha256'])==parts[1]
  capsule=capture(installation/'evaluate-full-worker-capsule.bin')
  assert h.words(parts[3])==['evaluate-full-worker-capsule.bin',hashlib.sha256(capsule).hexdigest()]
  capsules[arm]=capsule
  rows,sections=h.capsule_parts(capsule);role_sets[arm]={}
  release=installation/'store'/h.PACKAGE
  for (ordinal,size,digest),name in zip(rows,names):
   data=capture(release/name,digest.hex());assert len(data)==size
   role_sets[arm][name]=h.pin(data)
  assert len(role_sets[arm])==168 and sum(x['bytes'] for x in role_sets[arm].values())==declared['role_bytes']
  files={}
  for path in sorted(release.iterdir()):
   data=capture(path);files[path.name]={'mode':stat.S_IMODE(path.lstat().st_mode),**h.pin(data)}
  assert len(files)==364
  manifest_sets[arm]=files
  assert capture(release/'hia-agent-evaluate-full-launcher')==parts[4]
 assert sorted(n for n in names if role_sets['A'][n]!=role_sets['B'][n])==sorted(PLAN['authority_delta'])
 assert set(manifest_sets['A'])==set(manifest_sets['B'])
 assert sorted(n for n in manifest_sets['A'] if manifest_sets['A'][n]!=manifest_sets['B'][n])==sorted(PLAN['authority_delta'])
 REPORT['roles']={'count':168,'baseline':role_sets['A'],'candidate':role_sets['B'],'changed':PLAN['authority_delta'],'all_installed_files':manifest_sets}
 catalog=h.strict_json(capture(ROOT/'source/docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json',identities['catalog_sha256']))
 tools=[x for x in catalog['tools'] if x['name']=='hia_describe'];assert len(tools)==1
 validator=v.jsonschema.Draft202012Validator(tools[0]['outputSchema']);v.WIRE=PLAN['input_sha256']
 original_state=ROOT/PLAN['state_template'];original_rows=snapshot(original_state);assert len(original_rows)==PLAN['state_template_regular_files']
 for row in original_rows:capture(original_state/row['path'],row['sha256'])
 states=[]
 for index,arm in enumerate(PLAN['order']):
  target=OUT/('state-%02d-%s'%(index+1,arm));target.mkdir(mode=0o700)
  for path in sorted(original_state.rglob('*')):
   info=path.lstat();dest=target/path.relative_to(original_state)
   if stat.S_ISDIR(info.st_mode):dest.mkdir(mode=0o700)
   else:h.write(dest,capture(path),stat.S_IMODE(info.st_mode))
  copied=snapshot(target)
  assert [{k:r[k] for k in ('path','mode','bytes','sha256')} for r in copied]==[{k:r[k] for k in ('path','mode','bytes','sha256')} for r in original_rows]
  states.append(target);h.save(OUT/('STATE-%02d-BEFORE.json'%(index+1)),copied)
 h.save(OUT/'ORIGINAL-STATE-FILES.json',original_rows)
 REPORT['prepared_seconds']=time.monotonic()-START
 REPORT['host']={'uname':list(os.uname()),'cpuinfo_sha256':hashlib.sha256(pathlib.Path('/proc/cpuinfo').read_bytes()).hexdigest(),'loadavg':pathlib.Path('/proc/loadavg').read_text()}
 REPORT['input']=h.pin(wire);REPORT['expected_output']=h.pin(expected_output)
 h.save(OUT/'PREFLIGHT.json',REPORT)
 print(json.dumps({'phase':'preflight-complete','plan':REPORT['plan'],'prepared_seconds':REPORT['prepared_seconds'],'state_copies':4,'roles_per_arm':168,'original_120_plus_3':True}),flush=True)
 for index,(arm,state) in enumerate(zip(PLAN['order'],states),1):
  args=list(templateargs)
  for flag,value in [('--state-root',str(state)),('--native-helpers-manifest',str(installations[arm]/'worker.json'))]:
   assert args.count(flag)==1;args[args.index(flag)+1]=value
  # Each original full native Worker executes once, with the original complete
  # input and installed entry. No tracer, retry or adaptive selection.
  raw,process=h.run_owned(entries[arm],args,wire,OUT/'calls'/('%02d-%s'%(index,arm)),installed_path=installations[arm]/'hia-agent-worker')
  value=h.strict_json(raw);manifest_ref=v.validate_result(h,value,process,request,identities,validator,raw)
  assert raw==expected_output,'full Worker response differs from the completed original'
  state_rows=snapshot(state);namespace=(state/'store/namespace.bin').read_bytes();assert len(namespace)==16 and namespace==(original_state/'store/namespace.bin').read_bytes()
  manifest_raw=(state/'artifacts'/manifest_ref['sha256']).read_bytes();assert hashlib.sha256(manifest_raw).hexdigest()==manifest_ref['sha256']
  manifest=h.strict_json(manifest_raw);assert manifest['schema']=='hepta.hia.agent.manifest.v1' and manifest['installation']==identities and manifest['catalog_sha256']==identities['catalog_sha256']
  refs=[*manifest['resources'].values(),*manifest['profile_manifests'].values()];assert len(refs)==26
  for ref in refs:
   b,row=h.exact(state/'artifacts'/ref['sha256'],ref['sha256'])
  assert (state/'store/wal.data').stat().st_size>0
  h.save(OUT/('STATE-%02d-AFTER.json'%index),state_rows)
  sample={'slot':index,'arm':arm,'call':process,'response':h.pin(raw),'state_files':len(state_rows),'manifest_references':26,'namespace_sha256':hashlib.sha256(namespace).hexdigest()}
  REPORT['calls'].append(sample);REPORT['performance_samples'].append({'slot':index,'arm':arm,'work_seconds':process['work_seconds'],'cleanup_seconds':process['cleanup_seconds']})
  h.save(OUT/'REPORT.partial.json',REPORT)
  print(json.dumps({'phase':'sample-complete','slot':index,'arm':arm,'work_seconds':process['work_seconds'],'cleanup_seconds':process['cleanup_seconds'],'response':h.pin(raw)}),flush=True)
 for path,before in REPORT['captured'].items():
  _,after=h.read(path);assert after==before,path
 assert snapshot(original_state)==original_rows
 values={arm:[x['work_seconds'] for x in REPORT['performance_samples'] if x['arm']==arm] for arm in ('A','B')}
 assert len(REPORT['calls'])==4 and all(len(x)==2 for x in values.values())
 amean=statistics.mean(values['A']);bmean=statistics.mean(values['B'])
 REPORT['summary']={'A':values['A'],'B':values['B'],'A_mean_seconds':amean,'B_mean_seconds':bmean,'relative_mean_reduction':(amean-bmean)/amean,'interpretation':'Two samples per arm on this host, no inference that the common MCP or cold budget is qualified.'}
 REPORT.update(status='PASS',passed=True,inputs_unchanged=True,source_state_unchanged=True)
except BaseException as e:
 REPORT['error']={'type':type(e).__name__,'message':str(e),'traceback':traceback.format_exc()}
finally:
 REPORT['wall_seconds']=time.monotonic()-START;h.save(OUT/'REPORT.json',REPORT)
 print(json.dumps({k:REPORT.get(k) for k in ('status','passed','error','performance_samples','summary','prepared_seconds','wall_seconds')},sort_keys=True),flush=True)
sys.exit(0 if REPORT['passed'] else 1)
