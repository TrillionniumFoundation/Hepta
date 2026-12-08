import hashlib,json,os,pathlib,stat,subprocess,sys,time,traceback
base=pathlib.Path('/home/qian-qi/hia-audit-96e358051fdd-runtime-campaign')
out=base/'runtime-C4-upload-verify-profile-v1';out.mkdir(mode=0o700);(out/'tmp').mkdir(mode=0o700)
if sys.version_info[:3]!=(3,12,14) or not sys.flags.isolated or not sys.dont_write_bytecode:raise ValueError('actual isolated Python3.12.14 -B required')
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def read(path):
 first=path.lstat();fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NONBLOCK)
 stamp=lambda x:(x.st_dev,x.st_ino,x.st_mode,x.st_nlink,x.st_size,x.st_mtime_ns,x.st_ctime_ns)
 with os.fdopen(fd,'rb') as stream:
  a=os.fstat(stream.fileno())
  if not stat.S_ISREG(a.st_mode) or a.st_nlink!=1 or stamp(a)!=stamp(first):raise ValueError('independent ordinary fixed file required')
  raw=stream.read(a.st_size+1);b=os.fstat(stream.fileno())
 if len(raw)!=first.st_size or stamp(first)!=stamp(b) or stamp(first)!=stamp(path.lstat()):raise ValueError('fixed file changed')
 return raw
helper=base/'runtime-main-convergence-author-C4/.github/scripts/hia_runtime_compatibility_controls.py'
helper_raw=read(helper)
if pin(helper_raw)!={'bytes':23412,'sha256':'c82c3170b66aca09d82f13f8181035779d0d735ac93a35c63ec7a8901c5059fe'}:raise ValueError('fixed reviewed owner and source capture changed')
ns={'__name__':'fixed_C4_diagnostic_owner','__file__':str(helper)}
exec(compile(helper_raw,str(helper),'exec',dont_inherit=True),ns)
runner="import cProfile,hashlib,io,json,pathlib,pstats,sys,time,traceback,types\nbase=pathlib.Path('/home/qian-qi/hia-audit-96e358051fdd-runtime-campaign')\nscope=base/'runtime-C4-upload-verify-profile-v1'\ngate=base/'runtime-main-convergence-controls-C4-v1'\nsource=gate/'hia-retained-writer.workflow207';output=gate/'hia-retained-writer.public190'\npath=source/'tests/hia_native/historical_public58/upload_projection.py'\nraw=path.read_bytes()\nif len(raw)!=17822 or hashlib.sha256(raw).hexdigest()!='7659c2644f8601a3d72da08fc34095196fcd73343e09b34a5fe4ac910bc3d526':raise ValueError('fixed original upload reader changed')\nmodule=types.ModuleType('diagnostic_original_upload');module.__file__=str(path)\nexec(compile(raw,str(path),'exec',dont_inherit=True),module.__dict__)\nprofile=cProfile.Profile();started=time.monotonic();result={'scope':'one original upload.verify call with cProfile overhead; no whole gate or product qualification','passed':False}\ntry:\n result['value']=profile.runcall(module.verify,source,output)\n result['passed']=result['value']['status']=='UPLOAD_SOURCE_PROJECTION_VERIFIED'\nexcept BaseException as error:\n result['error']={'type':type(error).__name__,'message':str(error),'traceback':traceback.format_exc()}\nfinally:\n profile.disable();result['elapsed_seconds_with_profiling']=time.monotonic()-started\n profile.dump_stats(scope/'PROFILE.pstats')\n stream=io.StringIO();stats=pstats.Stats(profile,stream=stream);stats.sort_stats('cumulative').print_stats(70);stats.sort_stats('tottime').print_stats(50)\n (scope/'PROFILE.txt').write_text(stream.getvalue())\n (scope/'CALL_RESULT.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\\n')\nprint(json.dumps(result,sort_keys=True))\nraise SystemExit(0 if result['passed'] else 1)\n"
runner_path=out/'RUNNER.py'
with runner_path.open('x') as stream:stream.write(runner)
gate=base/'runtime-main-convergence-controls-C4-v1'
roots={'source':gate/'hia-retained-writer.workflow207','output':gate/'hia-retained-writer.public190'}
counts={'source':(26344,1060717299),'output':(26339,1073845214)}
report={'schema':'hia.audit.fixed-writer-upload-verify-profile.v1','status':'RUNNING','C4_commit':'4371867822580d8e845ae98cf628c92586314727','original_gate_passed':False,'current_product_qualified':False,'whole_writer_executed':False,'diagnostic_scope':'one unchanged upload.verify on the two existing C4 historical data roots; cProfile overhead retained','budget_seconds':180,'python':sys.version,'helper':pin(helper_raw),'runner':pin(runner.encode()),'inputs':{},'started_ns':time.time_ns()}
def save():(out/'RESULT.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
captured={};owner=ns['WorkflowProcessOwner']();error=None
try:
 for label,root in roots.items():
  captured[label]=ns['source_capture'](root)
  summary=(len(captured[label]['files']),sum(x['bytes'] for x in captured[label]['files'].values()))
  if summary!=counts[label]:raise ValueError('fixed historical input extent changed: '+label)
  report['inputs'][label]={'path':str(root),'files':summary[0],'bytes':summary[1]}
 raw=(json.dumps(captured,sort_keys=True,separators=(',',':'))+'\n').encode()
 (out/'INPUTS.json').write_bytes(raw);report['source_inputs']=pin(raw)
 args=[sys.executable,'-I','-B',str(runner_path)]
 row={'label':'original_upload_verify_profile','args':args};report['command']=row;save()
 started=time.monotonic()
 env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(out/'tmp'),GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0')
 with (out/'CALL.log').open('xb') as stream:ns['run_owned_workflow_step'](owner,args,cwd=base,env=env,stdout=stream,stderr=subprocess.STDOUT,deadline=started+180,row=row)
 report['call_elapsed_seconds']=time.monotonic()-started
 result=json.loads(read(out/'CALL_RESULT.json'))
 if row.get('exit_code')!=0 or result.get('passed') is not True:raise ValueError('complete original verify call failed')
 report['call_result']=result;report['status']='DIAGNOSTIC_COMPLETE'
except BaseException as caught:
 error=caught;report['status']='DIAGNOSTIC_FAILED';report['error']={'type':type(caught).__name__,'message':str(caught),'traceback':traceback.format_exc()}
finally:
 report['process_cleanup_before_source_reread']=owner.finish()
 try:
  for label,root in roots.items():
   if label not in captured or ns['source_capture'](root)!=captured[label]:raise ValueError('historical diagnostic input changed: '+label)
  if read(helper)!=helper_raw or read(runner_path)!=runner.encode():raise ValueError('diagnostic owner/runner bytes changed')
  report['all_historical_input_bytes_modes_physical_identity_unchanged']=True
 except BaseException as caught:
  report['status']='DIAGNOSTIC_FAILED';report['terminal_source_error']={'type':type(caught).__name__,'message':str(caught)}
 report['terminal_process_ownership']=owner.finish()
 for name in ('CALL.log','CALL_RESULT.json','PROFILE.txt','PROFILE.pstats','INPUTS.json','RUNNER.py'):
  path=out/name
  if path.exists():report.setdefault('artifacts',{})[name]=pin(read(path))
 for key in ('process_cleanup_before_source_reread','terminal_process_ownership'):
  if not report[key]['complete'] or report[key]['live_children_killed']:report['status']='DIAGNOSTIC_FAILED'
 report['completed_ns']=time.time_ns();save()
print(json.dumps({'status':report['status'],'result':pin(read(out/'RESULT.json')),'call_elapsed_seconds':report.get('call_elapsed_seconds'),'error':report.get('error')},sort_keys=True))
raise SystemExit(0 if report['status']=='DIAGNOSTIC_COMPLETE' else 1)
