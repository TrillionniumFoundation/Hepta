import cProfile,hashlib,io,json,pathlib,pstats,sys,time,traceback,types
base=pathlib.Path('/home/qian-qi/hia-audit-96e358051fdd-runtime-campaign')
scope=base/'runtime-C4-upload-verify-profile-v1'
gate=base/'runtime-main-convergence-controls-C4-v1'
source=gate/'hia-retained-writer.workflow207';output=gate/'hia-retained-writer.public190'
path=source/'tests/hia_native/historical_public58/upload_projection.py'
raw=path.read_bytes()
if len(raw)!=17822 or hashlib.sha256(raw).hexdigest()!='7659c2644f8601a3d72da08fc34095196fcd73343e09b34a5fe4ac910bc3d526':raise ValueError('fixed original upload reader changed')
module=types.ModuleType('diagnostic_original_upload');module.__file__=str(path)
exec(compile(raw,str(path),'exec',dont_inherit=True),module.__dict__)
profile=cProfile.Profile();started=time.monotonic();result={'scope':'one original upload.verify call with cProfile overhead; no whole gate or product qualification','passed':False}
try:
 result['value']=profile.runcall(module.verify,source,output)
 result['passed']=result['value']['status']=='UPLOAD_SOURCE_PROJECTION_VERIFIED'
except BaseException as error:
 result['error']={'type':type(error).__name__,'message':str(error),'traceback':traceback.format_exc()}
finally:
 profile.disable();result['elapsed_seconds_with_profiling']=time.monotonic()-started
 profile.dump_stats(scope/'PROFILE.pstats')
 stream=io.StringIO();stats=pstats.Stats(profile,stream=stream);stats.sort_stats('cumulative').print_stats(70);stats.sort_stats('tottime').print_stats(50)
 (scope/'PROFILE.txt').write_text(stream.getvalue())
 (scope/'CALL_RESULT.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps(result,sort_keys=True))
raise SystemExit(0 if result['passed'] else 1)
