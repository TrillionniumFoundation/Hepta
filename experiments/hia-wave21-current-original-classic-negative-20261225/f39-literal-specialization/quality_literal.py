"""Explicit literal-end candidate bounded native/VM quality, no timing score."""
import hashlib,json,os,re,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;R=HERE.parent;W=R.parent.parent
S=W/'hia-wave21-native-ingress-layout-joint/source';H=W/'hia-wave17-recovered';B=H/'recovered-historical-B3.image.bin';C=H/'2017-cold.json';O=R.parent/'wave19-scalar-diagnostic/inputs/native-observer.elf'
def h(b):return hashlib.sha256(b).hexdigest()
def j(p,v):p.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
def inner(d):
 sys.path[:0]=[str(S),str(HERE)];from author_literal import OFFSETS
 from hepta.hia_agent_assembly import assemble_program
 from hepta import hia_program_runtime as vm
 from tools import hia_selfhost_native_observer as no
 base=B.read_bytes();observer=O.read_bytes();assert h(base)=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96' and h(observer).startswith('830b80e8') and h(C.read_bytes()).startswith('17173c25')
 hist=H/'historical-source';p=subprocess.run([sys.executable,'-I','-S','-B','-c','import sys,json;from pathlib import Path;sys.path.insert(0,sys.argv[1]);from tools.build_hia_json_preflight import admit_cold_build;print(json.dumps(admit_cold_build(Path(sys.argv[2]).read_bytes(),Path(sys.argv[3]).read_bytes()),sort_keys=True))',str(hist),str(B),str(C)],cwd=hist,capture_output=True,check=True)
 assert not p.stderr;(d/'historical-admission.sources.json').write_bytes(p.stdout)
 original=(S/'examples/hia_bootstrap/selfhost.hepta').read_bytes();candidate=(HERE/'generated/candidate.hepta').read_bytes();assert h(original).startswith('30381e13') and h(candidate)=='08798fdb6174c4f08de577e3974be3c02392d743af629c2c7a7b4cdfd8d8fdc5'
 old=(R/'generated/old-fixture.hepta').read_bytes();oldbody=re.search(rb'(?ms)^fn f1\(.*?^end\n',old).group(0)
 f39=re.search(rb'(?ms)^fn f39\(.*?^end\n',candidate).group(0);assert f39.replace(b'fn f39(',b'fn f1(',1)==oldbody
 f126=re.search(rb'(?ms)^fn f126\(.*?^end\n',candidate).group(0);assert f126.count(b'"function":"f39"')==1
 f2=f126.replace(b'fn f126(',b'fn f2(',1).replace(b'"function":"f39"',b'"function":"f1"')
 wrap=b'''hia-asm.v1 hepta.hia.program.v9 selfhost
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = const() {"value":0}
  v4:u64 = buffer.load.u64.le(v0,v3)
  v5:u64 = const() {"value":8}
  v6:u64 = int.add.wrap(v4,v5)
  v7:u64 = call(v2,v6) {"function":"f2"}
  _ = buffer.store.u64.le(v1,v3,v7)
  v8:u32 = const() {"value":0}
  ret(v8)
end
'''
 new=wrap+oldbody+f2;fixtures={'old':old,'new':new};progs={k:assemble_program(v) for k,v in fixtures.items()}
 for k,v in fixtures.items():(d/(k+'-fixture.hepta')).write_bytes(v)
 def native(label,img,src,cap,n,fill):
  initial=b'\xa5'*cap
  with no.shared_output(initial,True) as fd:
   req=no.frame(img,src,cap,n,fill,fd);p=no.execute(observer,req,cwd=d,output_fd=fd);shared=no.read_capture(fd,cap)
  raw=p.stdout;(d/(label+'.response.bin')).write_bytes(raw);(d/(label+'.stderr.bin')).write_bytes(p.stderr)
  row={'request_sha256':h(req),'image_sha256':h(img),'source_sha256':h(src),'capacity':cap,'workspace_size':n,'fill':fill,'returncode':p.returncode,'response_sha256':h(raw),'shared_sha256':h(shared),'stderr_sha256':h(p.stderr)}
  if p.returncode==0:
   assert len(raw)==24+len(src)+cap+n and raw[:8]==b'HIAOBR02' and not p.stderr
   status,elapsed=struct.unpack_from('<2Q',raw,8);assert raw[24:24+len(src)]==src and shared==raw[24+len(src):24+len(src)+cap]
   work=raw[24+len(src)+cap:];row.update(status=status,output_sha256=h(shared),workspace_sha256=h(work),source_unchanged=True)
  else:
   status=None;work=None;assert p.returncode==-4 and not raw and shared==initial,(label,row,p.stderr)
  j(d/(label+'.receipt.json'),row);assert O.read_bytes()==observer
  return status,shared,work
 def compile(label,img,src):
  status,out,work=native(label,img,src,1<<20,1<<20,0);assert type(status)==int and 0<status<=1<<20,(label,status);v=out[:status];(d/(label+'.image.bin')).write_bytes(v);return v,(status,out,work)
 imgs={k:compile('build-'+k,base,v)[0] for k,v in fixtures.items()}
 rows=[]
 cases=[(a,n,f) for a in OFFSETS for n in sorted(set([0,max(0,a-1),a]+[a+i for i in range(1,10)])) for f in (0,165,255)]
 cases += [(a,1048576,165) for a in OFFSETS]
 for i,(at,n,fill) in enumerate(cases):
  src=struct.pack('<Q',at);initial=b'\xa5'*8;expected=None if at>n or n-at<4 else int.from_bytes(bytes([fill])*4,'little');a=[]
  for k in ('old','new'):
   st,out,work=native(f'helper-{i:04d}-{k}',imgs[k],src,8,n,fill)
   assert (st,out,work)==((0,struct.pack('<Q',expected),bytes([fill])*n) if expected is not None else (None,initial,None))
   roots=[vm._Owner(-1,bytearray(src)),vm._Owner(-2,bytearray(initial)),vm._Owner(-3,bytearray((j*37+fill)%256 for j in range(n)))];prior=bytes(roots[2].data)
   m=vm._Machine(progs[k],10_000_000,16*1024**2,None,256)
   try:value=m.invoke(m.functions['f0'],[vm._View(roots[0],False),vm._View(roots[1],True),vm._View(roots[2],True)]);err=None
   except vm.HIAProgramTrap as e:value=None;err=(e.code,str(e))
   outv=bytes(roots[1].data);assert bytes(roots[0].data)==src and bytes(roots[2].data)==prior
   if expected is not None:assert value==[0] and err is None and outv==struct.pack('<Q',int.from_bytes(prior[at:at+4],'little'))
   else:assert value is None and err[0]=='bounds' and outv==initial
   a.append([value,err,h(outv),h(prior)])
  assert a[0]==a[1];rows.append({'at':at,'n':n,'fill':fill,'native_return':expected is not None,'vm':a[0]})
 j(d/'helper-matrix.json',rows)
 c1,q1=compile('C1',base,candidate);c2,q2=compile('C2',c1,candidate);c3,q3=compile('C3',c2,candidate);assert c1==c2==c3 and q1==q2==q3
 # Dynamic sites target original f39, whose exact old helper image must be reproduced.
 dyn=compile('candidate-dynamic-helper',c3,old)[0];assert dyn==imgs['old']
 dynamic=[]
 for i,(at,n) in enumerate([(0,0),(0,3),(0,4),(1,5),(1,8),(7,10),(7,11),(8,16),(2**64-1,16),(2**64-2,16),(2**64-3,0)]):
  src=struct.pack('<Q',at);a=native(f'dynamic-{i:02d}-old',imgs['old'],src,8,n,165);b=native(f'dynamic-{i:02d}-new',dyn,src,8,n,165);assert a==b;dynamic.append({'at':at,'n':n,'returned':a[0] is not None})
 j(d/'dynamic-matrix.json',dynamic)
 corpus=R/'timing-corpus';f=json.loads((corpus/'prereg.json').read_bytes());assert h((corpus/'prereg.json').read_bytes()).startswith('8ea3eef0')
 comparisons=[]
 for row in f['cases']:
  label=row['label'];files={s:(corpus/(label+s)).read_bytes() for s in row['files']}
  for s,b in files.items():assert h(b)==row['files'][s]['sha256']
  src=files['.input.bin'];prior=files['.output.bin'];receipt=json.loads(files['.receipt.json']);cap=row['capacity'];n=row['workspace_size'];fill=row['fill']
  a=native('original-'+label,base,src,cap,n,fill);b=native('candidate-'+label,c3,src,cap,n,fill);assert a==b and a[0]==row['status_u64'] and a[1]==prior
  assert {k:int.from_bytes(a[2][int(k):int(k)+8],'little') for k in receipt['workspace_header']}==receipt['workspace_header']
  comparisons.append({'label':label,'status':a[0],'source_sha256':h(src),'output_sha256':h(a[1]),'workspace_sha256':h(a[2]),'refused':row['refused']})
 j(d/'result.json',{'status':'PASS','literal_pairs':len(rows),'literal_trap_pairs':sum(not x['native_return'] for x in rows),'dynamic_original_helper_pairs':len(dynamic),'candidate_recurrence_complete_output_workspace_equal':True,'candidate_image_sha256':h(c3),'candidate_source_sha256':h(candidate),'comparisons':comparisons,'exact_prior_compiler_pairs':len(comparisons),'prior_refusals_exact':sum(x['refused'] for x in comparisons),'historical_only_admission':True,'timing_claim':False,'default_changed':False})
if __name__=='__main__':
 d=Path(sys.argv[1]).resolve()
 if len(sys.argv)>2:inner(d)
 else:
  d.mkdir();sys.path.insert(0,str(S));from tools.hia_selfhost_process_owner import run_owned
  r=run_owned([sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),str(d),'inside'],cwd=str(d),env={'PATH':'/usr/bin:/bin','HOME':str(d),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'},stdout_path=d/'stdout.raw',stderr_path=d/'stderr.raw',receipt_path=d/'owner.json',qualification_seconds=180,cleanup_seconds=3)
  print(r['returncode'],r['cleanup'])
