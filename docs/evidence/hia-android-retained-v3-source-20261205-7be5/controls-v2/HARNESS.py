import ast,hashlib,json,os,pathlib,subprocess,sys,time
base=pathlib.Path('/home/qq/hia-mobile-retained-v3-7be5-20261205');repo=base/'source';payload=json.load(sys.stdin)
evidence=base/'controls-v2';evidence.mkdir(mode=0o700,exist_ok=False)
(evidence/'HARNESS.py').write_text(payload['harness'])
for name,text in payload['files'].items():
 p=repo/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text);p.chmod(0o644)
 if p.suffix=='.py':ast.parse(text)
paths=list(payload['parent_files'])+list(payload['files'])
paths.remove('tests/test_hia_android_retained_publication.py')
rows={}
for name in sorted(set(paths)):
 p=repo/name;p.chmod(0o644);b=p.read_bytes();rows[name]={'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest(),'mode':0o644}
manifest={'schema':'hepta.hia.android-retained-v3-device-source.v1','parent_source':'229b08c005f2e6bb27138f703eeea210fcb91273','parent_manifest_sha256':'06f4c25aa578bf7e39622ea28221af2cb2b854484b169b3117e5cecb70e250b0','files':rows}
(repo/'examples/hia_android_aarch64/listener_v3/RETAINED_DEVICE_SOURCE_PINS.json').write_text(json.dumps(manifest,sort_keys=True,separators=(',',':'))+'\n')
(repo/'examples/hia_android_aarch64/listener_v3/RETAINED_DEVICE_SOURCE_PINS.json').chmod(0o644)
before={name:{'bytes':len((repo/name).read_bytes()),'sha256':hashlib.sha256((repo/name).read_bytes()).hexdigest()} for name in payload['files']}
command=[sys.executable,'-B',str(repo/'tests/test_hia_android_retained_publication.py')]
environment={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','HIA_RETAINED_V3_CONTROL_EVIDENCE':str(evidence),'HIA_RETAINED_V3_FAILED_GATE':'/home/qq/hia-mobile-7be5-20261205/listener-v3-229b08-input-v1/qualification-v1','HIA_RETAINED_V3_FAILED_OWNER':'/home/qq/.local/state/hepta-runtime-mac-worker/jobs/1a2470d81d0-e37d-10a33'}
started=time.monotonic_ns();result=subprocess.run(command,cwd=repo,env=environment,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
(evidence/'stdout.log').write_bytes(result.stdout);(evidence/'stderr.log').write_bytes(result.stderr)
after={name:{'bytes':len((repo/name).read_bytes()),'sha256':hashlib.sha256((repo/name).read_bytes()).hexdigest()} for name in payload['files']}
record={'schema':'hepta.hia.android-retained-v3-development-controls.v1','host':'ai395','command':command,'source_before':before,'source_after':after,'started_ns':started,'ended_ns':time.monotonic_ns(),'returncode':result.returncode,'stdout':{'bytes':len(result.stdout),'sha256':hashlib.sha256(result.stdout).hexdigest()},'stderr':{'bytes':len(result.stderr),'sha256':hashlib.sha256(result.stderr).hexdigest()},'new_ADB_calls':0,'new_TCP_calls':0,'new_native_business_calls':0,'model_calls':0,'device_qualified':False,'whole_prior_fail_reclassified':False}
(evidence/'RESULT.json').write_text(json.dumps(record,sort_keys=True,indent=2)+'\n')
print(json.dumps(record));print(result.stderr.decode())
raise SystemExit(result.returncode)
