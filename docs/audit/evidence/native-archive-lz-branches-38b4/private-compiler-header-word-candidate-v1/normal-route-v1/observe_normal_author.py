"""Observe the independent normal author generate/check without native calls."""
from pathlib import Path
import contextlib,hashlib,io,json,os,sys,time,traceback
P=Path(__file__).resolve().parent
S=P/'normal-author-source';OUT=P/'normal-author-attempt001'
INPUTS={'bytes':36577,'git_blob':'02d839427f0a68ae41c325fc7a83b8271ca15f92','sha256':'8b290c0fb611bb915099ad55a62ebff1ef5f1694f13d049cf8d3012b8381949b'}
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def capture(path):
 st=path.lstat();assert path.is_file() and not path.is_symlink()
 return {'pin':pin(path.read_bytes()),'physical':{k:getattr(st,k) for k in ('st_dev','st_ino','st_nlink','st_size','st_mode','st_mtime_ns','st_ctime_ns')}}
def save(name,raw):
 with (OUT/name).open('xb') as stream:stream.write(raw)
 os.chmod(OUT/name,0o600)
 return pin(raw)
def main():
 start=time.monotonic_ns();OUT.mkdir(mode=0o700)
 inputs_raw=(P/'NORMAL_AUTHOR_INPUTS.json').read_bytes();assert pin(inputs_raw)==INPUTS
 config=json.loads(inputs_raw);assert len(config['inputs'])==86
 paths=[Path(r['path']) for r in config['inputs']]+[Path(__file__).resolve(),P/'NORMAL_AUTHOR_INPUTS.json']
 before={str(p):capture(p) for p in paths}
 for row in config['inputs']:assert before[row['path']]['pin']==row['pin']
 target=Path(config['new_output']);assert not target.exists()
 assert not any(k.startswith('HEPTA_HIA_') for k in os.environ)
 sys.path.insert(0,str(S));sys.dont_write_bytecode=True
 events=[]
 def audit(event,args):
  if event in {'subprocess.Popen','os.system','os.exec','os.posix_spawn','os.fork'}:
   events.append(event);raise RuntimeError('normal source author observation forbids process creation')
 sys.addaudithook(audit)
 result={'schema':'hepta.audit.private-header-normal-author.v1','passed':False,'native_product_calls':0,
 'vm_calls':0,'external_assembler_calls':0,'old_default_source_changed':False,'calls':[],'products':{}}
 primary=None
 try:
  from tools import generate_hia_private_header_compiler as author
  from hepta.hia_agent_assembly import assemble_program
  from hepta import hia_default_native_pin,hia_native_helpers
  assert hia_default_native_pin.RELEASE_PIN is None and hia_native_helpers._SCOPE_OWNER is None
  for name,argv in [('generate',[]),('check',['--check'])]:
   stdout,stderr=io.StringIO(),io.StringIO();at=time.monotonic_ns()
   try:
    with contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):code=author.main(argv)
   finally:
    result['products'][name+'.stdout']=save(name+'.stdout',stdout.getvalue().encode())
    result['products'][name+'.stderr']=save(name+'.stderr',stderr.getvalue().encode())
   result['calls'].append({'name':name,'argv':argv,'returncode':code,'elapsed_ns':time.monotonic_ns()-at,
    'stdout':result['products'][name+'.stdout'],'stderr':result['products'][name+'.stderr']})
   assert code==0 and stderr.getvalue()==''
   output=target.read_bytes()
   golden=Path('/tmp/hia-native-frame-opt-001/private-state/render-observation-001/candidate.hepta').read_bytes()
   assert output==golden
   report=json.loads(stdout.getvalue())
   assert report['pin']==pin(output) and report['functions']==128 and report['blocks']==1527 and report['operations']==8187
   assert report['default_source_changed'] is False and report['native_calls']==0
   if name=='generate':
    generated_capture=capture(target)
    result['products']['generated.hepta']=save('generated.hepta',output)
   else:assert capture(target)==generated_capture
  admitted=assemble_program(target.read_bytes())
  assert pin(admitted.canonical_bytes)=={'bytes':1190239,'git_blob':'4411ae7de7fb94ac192cdb5e07f388fd7016caa5','sha256':'a9920787af573ecae4ae11030d4a1c3f4de08c641cf738e1447dfdfda6b79ff6'}
  result['products']['generated.canonical.core.json']=save('generated.canonical.core.json',admitted.canonical_bytes)
  result.update({'passed':True,'output':generated_capture,'complete_golden_hia_equal':True,
   'complete_portable_core_equal':True,'normal_generate_and_check_both_zero':True})
 except BaseException as exc:
  primary=exc;result['error']=type(exc).__name__+': '+str(exc)
  save('error.traceback',traceback.format_exc().encode())
 finally:
  try:
   after={str(p):capture(p) for p in paths}
   loaded=sorted({str(Path(m.__file__).resolve()) for m in list(sys.modules.values()) if getattr(m,'__file__',None) and str(Path(m.__file__).resolve()).startswith(str(S)+'/')})
   allowed={r['path'] for r in config['inputs'] if r['path'].startswith(str(S)+'/')}
   result.update({'before':before,'after':after,'all_retained_inputs_unchanged':before==after,
    'loaded_project_files':loaded,'unexpected_project_files':sorted(set(loaded)-allowed),'forbidden_events':events,
    'elapsed_ns':time.monotonic_ns()-start,'python_version':sys.version})
   if before!=after or events or result['unexpected_project_files']:result['passed']=False
  except BaseException as exc:
   result['passed']=False;result['final_readback_error']=type(exc).__name__+': '+str(exc)
   if primary is None:primary=exc
  save('RESULT.json',(json.dumps(result,sort_keys=True,indent=2)+'\n').encode())
  print(json.dumps({k:v for k,v in result.items() if k not in ('before','after','loaded_project_files')},sort_keys=True))
 if primary is not None:raise primary
 assert result['passed']
if __name__=='__main__':main()
