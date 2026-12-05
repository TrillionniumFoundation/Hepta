import hashlib,json,os,pathlib,subprocess,sys,time
base=pathlib.Path('/home/qq/hia-mobile-retained-v3-followup-7be5-20261205');p=json.load(sys.stdin)
out=base/'cli-summary-controls-v1';out.mkdir(mode=0o700,exist_ok=False);empty=out/'deliberately-empty-failed-prefix';empty.mkdir(mode=0o700)
(out/'HARNESS.py').write_text(p['harness'])
rows=[]
for label in ('original-411b','fixed-json'):
 args=list(p['old_argv']);args[args.index('--failed-gate')+1]=str(empty)
 args[args.index('--episode')+1]='readonly-cli-'+label
 folder=out/(label+'-output');args[args.index('--output')+1]=str(folder)
 if label=='fixed-json':
  args[2]=p['new_source']+'/tools/qualify_hia_android_listener_retained_v3.py'
  args[args.index('--source-manifest')+1]=p['new_source']+'/examples/hia_android_aarch64/listener_v3/RETAINED_DEVICE_SOURCE_PINS.json'
  args[args.index('--source-manifest-sha256')+1]=p['new_manifest_sha256']
 command=[sys.executable,*args];started=time.monotonic_ns()
 result=subprocess.run(command,cwd='/tmp',stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=58)
 (out/(label+'.stdout')).write_bytes(result.stdout);(out/(label+'.stderr')).write_bytes(result.stderr)
 raw=(folder/'RESULT.json').read_bytes();body=json.loads(raw)
 assert result.returncode==1 and body['status']=='FAIL' and not body['commands'] and not body['lan_exchanges']
 assert body['error']=='ValueError: complete fixed 283-file failed prefix'
 if label=='original-411b':assert b"NameError: name 'json' is not defined." in result.stderr
 else:
  assert b'NameError' not in result.stderr
  summary=json.loads(result.stdout.splitlines()[-1]);assert summary['status']=='FAIL' and summary['command_count']==0 and summary['lan_connections']==0
  assert summary['old_sequence_24']=='UNKNOWN' and not any(summary['claims'].values())
 rows.append({'label':label,'command':command,'returncode':result.returncode,'started_ns':started,'ended_ns':time.monotonic_ns(),'stdout':{'bytes':len(result.stdout),'sha256':hashlib.sha256(result.stdout).hexdigest()},'stderr':{'bytes':len(result.stderr),'sha256':hashlib.sha256(result.stderr).hexdigest()},'original_body_report':{'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()},'expected_admission_failure':body['error'],'new_ADB_calls':0,'new_TCP_calls':0})
report={'schema':'hepta.hia.android-real-cli-terminal-summary-controls.v1','status':'PASS_DEVELOPMENT_CLI_SUMMARY_CONTROLS','controls':rows,'deliberately_absent_prefix_before_device_selection':True,'real_original_and_fixed_isolated_CLI_processes':True,'original_actual_device_owner_reclassified':False,'new_ADB_calls':0,'new_TCP_calls':0,'new_native_business_calls':0,'model_calls':0}
(out/'RESULT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps(report,sort_keys=True))
