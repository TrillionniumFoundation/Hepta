"""Bounded normal source writer/check and full portable Core admission; no native calls."""
from pathlib import Path
import ast,contextlib,hashlib,io,json,os,signal,stat,sys,time,traceback
P=Path(__file__).resolve().parent;S=P/'source';OUT=P/'source-attempt003';INPUTS_PIN={'bytes': 59684, 'sha256': 'c760de094b81407aaddea610dc13cb2f408fce525bdaf1d3d9367c32887cad0d', 'git_blob': 'babdc8b4ecd51f1898deb9176f7ffcf235ae6bd1'}

def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def capture(p):
 p=Path(p);a=p.lstat();assert stat.S_ISREG(a.st_mode) and a.st_nlink==1 and not any(x.is_symlink() for x in [p,*p.parents]);b=p.read_bytes();z=p.lstat();ks=('st_dev','st_ino','st_mode','st_nlink','st_size','st_mtime_ns','st_ctime_ns');assert all(getattr(a,k)==getattr(z,k) for k in ks);return {'pin':pin(b),'physical':{k:getattr(a,k) for k in ks}}
def save(name,b):
 p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(b)
 p.chmod(0o600);return pin(b)
def main():
 start=time.monotonic_ns();OUT.mkdir(mode=0o700);raw=(P/'SOURCE_INPUTS003.json').read_bytes();assert pin(raw)==INPUTS_PIN;config=json.loads(raw);paths=[Path(x['path']) for x in config['inputs']]+[Path(__file__).resolve(),P/'SOURCE_INPUTS003.json'];before={str(p):capture(p) for p in paths}
 for x in config['inputs']:assert before[x['path']]['pin']==x['pin']
 assert not any(k.startswith('HEPTA_HIA_') for k in os.environ)
 sys.path.insert(0,str(S));sys.dont_write_bytecode=True;events=[]
 def audit(event,args):
  if event in ('subprocess.Popen','os.system','os.exec','os.posix_spawn','os.fork'):events.append(event);raise RuntimeError('source observation forbids process creation')
 sys.addaudithook(audit)
 def alarm(sig,frame):raise TimeoutError('source observation exceeded original 180 seconds')
 old=signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,180);primary=None
 result={'schema':'hepta.native-budgeted-projector.source-observation.v1','passed':False,'calls':[],'products':{},'native_calls':0,'vm_calls':0,'normal_component_production':False,'whole_core_verifier_ported':False}
 try:
  from tools import generate_hia_native_budgeted_core_projector as author
  from hepta import hia_default_native_pin,hia_native_helpers
  from hepta.hia_agent_assembly import assemble_program
  assert hia_default_native_pin.RELEASE_PIN is None and hia_native_helpers._SCOPE_OWNER is None
  target=S/author.SOURCE_PATH;assert not target.exists()
  def call(label,args):
   stdout,stderr=io.StringIO(),io.StringIO();begin=time.monotonic_ns();oldargv=sys.argv[:];code=None
   try:
    sys.argv=[str(S/'tools/generate_hia_native_budgeted_core_projector.py'),*args]
    with contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):author.main();code=0
   finally:
    sys.argv=oldargv;result['calls'].append({'label':label,'args':args,'returncode':code,'elapsed_ns':time.monotonic_ns()-begin,'stdout':save(label+'.stdout',stdout.getvalue().encode()),'stderr':save(label+'.stderr',stderr.getvalue().encode())})
   assert code==0 and stderr.getvalue()==''
  call('generate',[]);generated=capture(target);call('check',['--check']);assert capture(target)==generated
  checked=assemble_program(target.read_bytes());core=checked.as_dict();assert checked.structured_bytes is None
  result['products']['projector.hepta']=save('projector.hepta',target.read_bytes());result['products']['projector.core.json']=save('projector.core.json',checked.canonical_bytes)
  program=author.source_program().encode();result['products']['AUTHOR_PROGRAM.py']=save('AUTHOR_PROGRAM.py',program)
  shape=[]
  for f in core['functions']:
   values={x['name'] for b in f['blocks'] for x in [*b['params'],*(v for op in b['ops'] for v in op['out'])]}
   shape.append({'name':f['name'],'blocks':len(f['blocks']),'operations':sum(len(b['ops']) for b in f['blocks']),'values':len(values),'max_edge':max([len(b['params']) for b in f['blocks']]+[0])})
  count={'functions':len(shape),'blocks':sum(r['blocks'] for r in shape),'operations':sum(r['operations'] for r in shape),'max_values':max(r['values'] for r in shape),'max_edge':max(r['max_edge'] for r in shape)};result['shape']=count;result['products']['SHAPE.json']=save('SHAPE.json',(json.dumps(shape,sort_keys=True,indent=2)+'\n').encode())
  assert count['functions']<=128 and count['blocks']<=1536 and count['operations']<=8192 and count['max_values']<=2048 and count['max_edge']<=16
  original=ast.parse(author.frontend.source_program()).body;actual={n.name:n for n in ast.parse(program).body};first=next(i for i,n in enumerate(original) if n.name=='decode_json');keep={'kind','count','child','field','shape','same','text_is','emit','render_fragment','append_string','hex_digit','next_node','key_less','sort_object'};same=[n for n in original[:first] if n.name in keep]+original[first:]
  assert all(ast.dump(n,include_attributes=False)==ast.dump(actual[n.name],include_attributes=False) for n in same)
  result['original_json_helpers_full_ast_equal']=[n.name for n in same];result['generated']=generated;result['passed']=True
 except BaseException as e:
  primary=e;result['error']=type(e).__name__+': '+str(e);save('error.traceback',traceback.format_exc().encode())
 finally:
  signal.setitimer(signal.ITIMER_REAL,0);signal.signal(signal.SIGALRM,old)
  try:
   after={str(p):capture(p) for p in paths};loaded=sorted({str(Path(m.__file__).resolve()) for m in list(sys.modules.values()) if getattr(m,'__file__',None) and str(Path(m.__file__).resolve()).startswith(str(S)+'/')});unexpected=sorted(set(loaded)-{str(p) for p in paths})
   result.update(before=before,after=after,all_inputs_unchanged=before==after,loaded_project_files=loaded,unexpected_project_files=unexpected,forbidden_events=events,elapsed_ns=time.monotonic_ns()-start,python_version=sys.version)
   if before!=after or events or unexpected:result['passed']=False
  except BaseException as e:result['passed']=False;result['final_error']=repr(e)
  save('RESULT.json',(json.dumps(result,sort_keys=True,indent=2)+'\n').encode());print(json.dumps({k:v for k,v in result.items() if k not in ('before','after','loaded_project_files','generated')},sort_keys=True))
 if primary is not None:raise primary
 assert result['passed']
if __name__=='__main__':main()
