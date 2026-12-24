"""Explicit original 5113-case observer candidate; no default or gate change."""
import argparse,hashlib,importlib.util,json,os,resource,subprocess,sys,tarfile,time,math
from pathlib import Path

def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def dump(p,x):p.write_text(json.dumps(x,sort_keys=True,indent=2)+'\n')
def load(p):return json.loads(p.read_bytes())
def require(ok,m):
 if not ok:raise ValueError(m)
def file_sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1<<20),b''):h.update(b)
 return h.hexdigest()
def normalize(x):
 y=dict(x);y['cases']=[{k:v for k,v in z.items() if k!='native_elapsed_ns'} for z in x['cases']];return y

def exact_inputs(a):
 p=a.output/'inputs';p.mkdir();images=p/'images';images.mkdir();pins={};archive_sha=file_sha(a.archive)
 require(archive_sha=='dceaba04f7cfea8bb474d7e1a0e71d1cc0f34511a1404530da5a8d0792cb9e72','exact original persistent keyword raw archive')
 wanted={'initialization/observer-request.json':'original-request.json','initialization/observations.json':'original-observations.json','initialization/qualification.json':'original-qualification.json','initialization/observer.stdout':'original-observer.stdout','initialization/observer.stderr':'original-observer.stderr'}
 candidates={}
 with tarfile.open(a.archive,'r|gz') as t:
  for m in t:
   if not m.isfile():continue
   parts=Path(m.name).parts
   for tail,out in wanted.items():
    if m.name==tail or m.name.endswith('/'+tail):
     require(out not in pins,'duplicate original archived input');raw=t.extractfile(m).read();(p/out).write_bytes(raw);pins[out]={'member':m.name,'sha256':sha(raw),'size':len(raw)};break
   else:
    if (parts[-1] in {'B3-'+k+'.image.bin' for k in ('initializer','semantic','packer','bundle')} or ('initialization' in parts and parts[-1] in {'probe-'+k+'-'+str(i)+'.image.bin' for k in ('old','table') for i in (0,3)})):
     raw=t.extractfile(m).read();h=sha(raw);(images/h).write_bytes(raw);candidates.setdefault(h,[]).append(m.name)
 require(set(pins)==set(wanted.values()),'exact original observer request/result/qualification/stdout/stderr present')
 require(pins['original-observations.json']['sha256']=='1691ca97031dd0e05c98b21f942513e8584ca9b05180d9325ce58f07473e3a32','original actual observation immutable hash')
 require(pins['original-qualification.json']['sha256']=='f7577afdcb5aee8a1819608b76f52d7eb0383eedbe821b5c3fd85f73b073164d','original actual initialization qualification immutable hash')
 q=load(p/'original-qualification.json');req=load(p/'original-request.json');observed=load(p/'original-observations.json');require(q['status']=='PASS' and all(q['checks'].values()) and q['observer_cases']==len(req['cases'])==len(observed['cases'])==5113,'original exact initialization admitted 5113 cases')
 require(q['observer_source_sha256']==file_sha(a.original),'exact original observer child source SHA')
 require(observed['image_sha256']=={k:v['sha256'] for k,v in req['images'].items()},'actual original observer loaded image inventory')
 raw=a.baseline.read_bytes();h=sha(raw);require(h=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96','exact prior admitted flat B3');(images/h).write_bytes(raw);candidates.setdefault(h,[]).append('independent_exact_1953_classic_B3')
 for k,v in req['images'].items():
  h=v['sha256'];require(h in candidates and file_sha(images/h)==h,'exact originally requested image absent '+k)
 require(all(c['id']==r['id'] and c['image']==r['image'] and sha(bytes.fromhex(c['source_hex']))==r['input_sha256'] for c,r in zip(req['cases'],observed['cases'],strict=True)),'actual original all fixture inputs/results order hashed')
 dump(p/'input-custody.json',{'archive_sha256':archive_sha,'original_inputs':pins,'images':{k:{'old_path':v['path'],'sha256':v['sha256'],'original_archive_members':candidates[v['sha256']]} for k,v in req['images'].items()},'original_observer_sha256':file_sha(a.original),'candidate_observer_sha256':file_sha(a.candidate),'original_semantic_sha256':sha(enc(normalize(observed))),'original_actual_qualification':q})
 return p,req,observed

def module(path,name):
 q=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(q);q.loader.exec_module(m);return m

def controls(a):
 old,new=module(a.original,'original_keyword_observer'),module(a.candidate,'candidate_keyword_observer');n=0;checks=0
 for size in (old.LIMIT-1,old.LIMIT,old.LIMIT+64):
  # Exhaustive all fill bytes at each permitted workspace size, fresh original and candidate.
  for fill in range(256):
   source=b'' if fill%2 else b'abc\x00';cap=0 if fill%3==0 else 17
   x=old.buffers(source,cap,fill,size);y=new.buffers(source,cap,fill,size)
   require(all(i.raw==j.raw for i,j in zip(x,y,strict=True)) and x[2].raw==bytes([fill])*size,'full actual fresh allocation mismatch');n+=1
   # Mutate one actual byte in each of the two independent workspaces; verify full snapshots not narrowed.
   before=x[2].raw;at=(0,old.TABLE_START-1,old.TABLE_START,old.TABLE_END-1,old.TABLE_END,size-1, min(old.LIMIT,size-1))[fill%7];value=bytes([(fill+1)&255]);x[2][at]=value;y[2][at]=value;after=x[2].raw;require(after==y[2].raw,'actual full mutated snapshot mismatch')
   require((before[:old.TABLE_START]==after[:old.TABLE_START])==after.startswith(before[:old.TABLE_START]),'prefix equality mismatch');require((before[old.TABLE_END:]==after[old.TABLE_END:])==after.endswith(before[old.TABLE_END:]),'suffix equality mismatch');require((before[old.LIMIT:]==after[old.LIMIT:])==after.endswith(before[old.LIMIT:]),'required tail equality mismatch');checks+=3
 def error(m,source,cap,fill,size):
  try:m.buffers(source,cap,fill,size)
  except BaseException as e:return type(e).__name__,str(e)
  return None
 invalid=[(b'',1,x,old.LIMIT) for x in (0.0,1.0,-1,256,'0',None)]+[(b'',1,0,x) for x in (old.LIMIT-2,old.LIMIT+1,float(old.LIMIT),'1048576')]+[(b'',x,0,old.LIMIT) for x in (-1,old.LIMIT+2,1.0)]+[(b'x'*(old.LIMIT+2),0,0,old.LIMIT)]
 for args in invalid:require(error(old,*args)==error(new,*args) and error(old,*args) is not None,'actual invalid allocation error order/value differs')
 for fill in (True,False):
  x=old.buffers(b'',0,fill,old.LIMIT);y=new.buffers(b'',0,fill,old.LIMIT);require(all(i.raw==j.raw for i,j in zip(x,y,strict=True)),'exact boolean fill fallback mismatch')
 dump(a.output/'actual-buffer-controls.json',{'complete_fresh_allocation_pairs':n,'actual_full_snapshot_mutations':n,'prefix_suffix_tail_comparisons':checks,'invalid_same_error_pairs':len(invalid),'boolean_fallback_pairs':2,'status':'PASS'})

def timed(a,inputs,req,old):
 out=a.output/'arms';out.mkdir();expected=normalize(old);rows=[];before={k:file_sha(inputs/'images'/v['sha256']) for k,v in req['images'].items()}
 for i,side in enumerate(('original','candidate','candidate','original','candidate','original','original','candidate')):
  d=out/f'{i}-{side}';d.mkdir();q={**req,'images':{k:{**v,'path':str(inputs/'images'/v['sha256'])} for k,v in req['images'].items()},'output':str(d/'observations.json')};dump(d/'request.json',q)
  require(q['cases']==req['cases'] and all(v['sha256']==req['images'][k]['sha256'] for k,v in q['images'].items()),'exact original case/request semantic pin')
  source=a.original if side=='original' else a.candidate
  t=time.monotonic_ns();r0=resource.getrusage(resource.RUSAGE_CHILDREN);r=subprocess.run([sys.executable,'-I','-S','-B',str(source),str(d/'request.json')],cwd=d,capture_output=True,timeout=20);r1=resource.getrusage(resource.RUSAGE_CHILDREN);wall=time.monotonic_ns()-t;cpu=round(((r1.ru_utime+r1.ru_stime)-(r0.ru_utime+r0.ru_stime))*1e9)
  (d/'stdout.log').write_bytes(r.stdout);(d/'stderr.log').write_bytes(r.stderr);require(r.returncode==0,'original bounded observer refusal terminal; no retry')
  start_compare=time.monotonic_ns();v=load(d/'observations.json');stdout=json.loads(r.stdout)
  require(stdout['status']=='OBSERVED' and stdout['cases']==len(v['cases'])==5113 and stdout['output_sha256']==file_sha(d/'observations.json'),'actual original stdout/output custody')
  require(normalize(v)==expected,'actual full fresh observer per-case non-timing result differs from original historical actual')
  require(before=={k:file_sha(inputs/'images'/w['sha256']) for k,w in req['images'].items()},'exact native image bytes changed')
  rows.append({'arm':i,'side':side,'wall_ns':wall,'cpu_ns':cpu,'native_elapsed_ns':sum(z['native_elapsed_ns'] for z in v['cases']),'comparison_ns':time.monotonic_ns()-start_compare,'raw_observation_sha256':file_sha(d/'observations.json'),'semantic_sha256':sha(enc(normalize(v))),'request_sha256':file_sha(d/'request.json'),'child_sha256':file_sha(source)})
  dump(d/'receipt.json',rows[-1])
 pairs=[]
 for i,j in ((0,1),(3,2),(5,4),(6,7)):
  x,y=rows[i],rows[j];pairs.append({'original_arm':i,'candidate_arm':j,'saved_wall_ns':x['wall_ns']-y['wall_ns'],'wall_ratio':y['wall_ns']/x['wall_ns'],'cpu_ratio':y['cpu_ns']/x['cpu_ns']})
 geom=lambda k:math.exp(sum(math.log(p[k]) for p in pairs)/len(pairs));wall,cpu=geom('wall_ratio'),geom('cpu_ratio');positive=all(x['saved_wall_ns']>=500_000_000 for x in pairs) and wall<=.85 and cpu<=.85
 dump(a.output/'result.json',{'status':'SCOPED_EXACT_ORIGINAL_INITIALIZER_OBSERVER_PASS','pairs':pairs,'arms':rows,'geometric_wall_ratio':wall,'geometric_cpu_ratio':cpu,'predeclared':'all four paired child wall saves >=0.500s, geometric wall and CPU ratios <=0.85, all exact original actual non-timing fields','scoped_robust_positive':positive,'original_full_keyword_qualified':False,'default_changed':False,'authority':'DENY_ALL'})

def main():
 p=argparse.ArgumentParser()
 for k in ('root','archive','baseline','original','candidate','output'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--child',action='store_true');a=p.parse_args()
 for k in ('root','archive','baseline','original','candidate','output'):setattr(a,k,getattr(a,k).resolve())
 require(file_sha(a.original)=='7d961d24b051b0886a434c7f242328750c61171f367709653cf047217aa75951' and file_sha(a.candidate)=='40684c20d852810e7b7f6594df93238fd0c855bdcb05aab3f6f489036ad66729','exact original and candidate source identity')
 require((a.root/'tools/hia_selfhost_keyword_child.py').read_bytes()==a.original.read_bytes(),'exact frozen original source not changed')
 if a.child:
  inputs,req,old=exact_inputs(a);controls(a);timed(a,inputs,req,old);return
 sys.path.insert(0,str(a.root));from tools.hia_selfhost_process_owner import run_owned
 a.output.mkdir();tmp=a.output/'tmp';tmp.mkdir();cmd=[sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'--child']
 for k in ('root','archive','baseline','original','candidate','output'):cmd.extend(['--'+k,str(getattr(a,k))])
 owner=run_owned(cmd,cwd=a.output,env={'PATH':'/usr/bin:/bin','HOME':str(tmp),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'},stdout_path=a.output/'stdout.log',stderr_path=a.output/'stderr.log',receipt_path=a.output/'owner.json',qualification_seconds=180,cleanup_seconds=3)
 q=a.output/'result.json';ok=owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and owner['cleanup']['complete'] and owner['cleanup']['observed_echild'] and q.is_file()
 dump(a.output/'qualification.json',{'status':'SCOPED_EXACT_ORIGINAL_INITIALIZER_OBSERVER_PASS' if ok else 'REFUSED_OR_INCOMPLETE','owner':owner,'report_sha256':file_sha(q) if q.is_file() else None,'authority':'DENY_ALL'});require(ok,'bounded original observer experiment refused; preserve')
if __name__=='__main__':main()
