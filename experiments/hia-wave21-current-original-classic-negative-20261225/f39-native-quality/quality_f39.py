"""Explicit bounded f39 developer regression; no timing or current admission."""
import hashlib,json,os,struct,sys,subprocess
from pathlib import Path
R=Path(__file__).resolve().parent
W=R.parent.parent
S=W/'hia-wave21-native-ingress-layout-joint/source'
H=W/'hia-wave17-recovered'
B=H/'recovered-historical-B3.image.bin'
C=H/'2017-cold.json'
O=R.parent/'wave19-scalar-diagnostic/inputs/native-observer.elf'
def h(b):return hashlib.sha256(b).hexdigest()
def j(path,value):path.write_text(json.dumps(value,sort_keys=True,indent=2)+'\n')
def execute(d):
 sys.path.insert(0,str(S))
 from hepta.hia_agent_assembly import assemble_program
 from hepta import hia_program_runtime as vm
 from tools import hia_selfhost_native_observer as no
 assert h(B.read_bytes())=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
 code=O.read_bytes();assert h(C.read_bytes()).startswith('17173c25') and h(code).startswith('830b80e8')
 hist=H/'historical-source'
 check=subprocess.run([sys.executable,'-I','-S','-B','-c','import sys,json,hashlib;from pathlib import Path;sys.path.insert(0,sys.argv[1]);from tools.build_hia_json_preflight import admit_cold_build; r=admit_cold_build(Path(sys.argv[2]).read_bytes(),Path(sys.argv[3]).read_bytes());print(json.dumps(r,sort_keys=True))',str(hist),str(B),str(C)],cwd=hist,capture_output=True,check=True)
 (d/'historical-admission.sources.json').write_bytes(check.stdout); assert not check.stderr
 sources={k:(R/'generated'/f'{k}-fixture.hepta').read_bytes() for k in ('old','new')}
 programs={k:assemble_program(v) for k,v in sources.items()}
 def native(label,img,src,cap,n,fill):
  initial=b'\xa5'*cap
  with no.shared_output(initial,True) as fd:
   req=no.frame(img,src,cap,n,fill,fd)
   p=no.execute(code,req,cwd=d,output_fd=fd)
   shared=no.read_capture(fd,cap)
  raw=p.stdout
  (d/(label+'.response.bin')).write_bytes(raw)
  (d/(label+'.stderr.bin')).write_bytes(p.stderr)
  row={'request_sha256':h(req),'image_sha256':h(img),'source_sha256':h(src),'capacity':cap,'workspace_size':n,'fill':fill,'returncode':p.returncode,'response_sha256':h(raw),'shared_sha256':h(shared),'stderr_sha256':h(p.stderr)}
  if p.returncode==0:
   assert len(raw)==24+len(src)+cap+n and raw[:8]==b'HIAOBR02' and not p.stderr
   status,elapsed=struct.unpack_from('<2Q',raw,8)
   assert raw[24:24+len(src)]==src and shared==raw[24+len(src):24+len(src)+cap]
   work=raw[24+len(src)+cap:]
   row.update(status=status,output_sha256=h(shared),workspace_sha256=h(work),source_unchanged=True)
  else:
   status=None;work=None
   assert p.returncode==-4 and not raw and shared==initial,(label,row,p.stderr)
  j(d/(label+'.receipt.json'),row)
  assert O.read_bytes()==code
  return status,shared,work
 def compile(label,img,src):
  status,out,work=native(label,img,src,1<<20,1<<20,0)
  assert type(status)==int and 0 < status <= 1<<20,(label,status)
  binary=out[:status];(d/(label+'.image.bin')).write_bytes(binary)
  return binary,(status,out,work)
 base=B.read_bytes()
 imgs={k:compile('build-'+k,base,v)[0] for k,v in sources.items()}
 results=[]
 cases=[(n,at,f) for n in range(17) for at in list(range(n+3))+[2**64-1,2**64-2] for f in (0,165,255)]
 cases += [(1048576,at,f) for at in (0,1,3,7,8,1048568,1048569,1048572,1048573,1048576,2**64-1) for f in (165,)]
 for i,(n,at,fill) in enumerate(cases):
  src=struct.pack('<Q',at); initial=b'\xa5'*8; expected=None if at>n or n-at<4 else int.from_bytes(bytes([fill])*4,'little')
  a=[]
  for k in ('old','new'):
   st,out,work=native(f'helper-{i:04d}-{k}',imgs[k],src,8,n,fill)
   assert (st,out,work)==((0,struct.pack('<Q',expected),bytes([fill])*n) if expected is not None else (None,initial,None)),(i,k,st)
   roots=[vm._Owner(-1,bytearray(src)),vm._Owner(-2,bytearray(initial)),vm._Owner(-3,bytearray((j*37+fill)%256 for j in range(n)))]
   prior=bytes(roots[2].data)
   m=vm._Machine(programs[k],10_000_000,16*1024**2,None,256)
   try:
    value=m.invoke(m.functions['f0'],[vm._View(roots[0],False),vm._View(roots[1],True),vm._View(roots[2],True)])
    err=None
   except vm.HIAProgramTrap as e:value=None;err=(e.code,str(e))
   outv=bytes(roots[1].data)
   assert bytes(roots[0].data)==src and bytes(roots[2].data)==prior
   if expected is not None:assert value==[0] and err is None and outv==struct.pack('<Q',int.from_bytes(prior[at:at+4],'little'))
   else:assert value is None and err[0]=='bounds' and outv==initial
   a.append([value,err,h(outv),h(prior)])
  assert a[0]==a[1]
  results.append({'n':n,'at':at,'fill':fill,'vm':a[0],'native_return':expected is not None})
 j(d/'helper-matrix.json',results)
 candidate=(R/'generated/candidate.hepta').read_bytes(); original=(S/'examples/hia_bootstrap/selfhost.hepta').read_bytes()
 c1,q1=compile('C1',base,candidate);c2,q2=compile('C2',c1,candidate);c3,q3=compile('C3',c2,candidate)
 assert c1==c2==c3 and q1==q2==q3
 corpus={'original-selfhost':original,**{p.name:(p/'input.bin').read_bytes() for p in sorted((R/'inputs').iterdir()) if p.is_dir() and (p/'input.bin').is_file()}}
 comparisons={}
 for name,src in corpus.items():
  a=native('original-'+name,base,src,1<<20,1<<20,0)
  b=native('candidate-'+name,c3,src,1<<20,1<<20,0)
  assert a==b,(name,a[0],b[0])
  if name=='original-selfhost':assert a[1][:a[0]]==base
  comparisons[name]={'source_sha256':h(src),'status':a[0],'output_sha256':h(a[1]),'workspace_sha256':h(a[2]) if a[2] else None}
 j(d/'result.json',{'status':'PASS','helper_pairs':len(cases),'helper_trap_pairs':sum(not x['native_return'] for x in results),'source_sha256':h(candidate),'C1_C2_C3_image_sha256':h(c3),'C1_C2_C3_complete_output_workspace_equal':True,'comparisons':comparisons,'historical_only_admission':True,'timing_claim':False,'default_changed':False})
if __name__=='__main__':
 d=Path(sys.argv[1]).resolve()
 if len(sys.argv)>2:execute(d)
 else:
  d.mkdir()
  sys.path.insert(0,str(S))
  from tools.hia_selfhost_process_owner import run_owned
  receipt=run_owned([sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),str(d),'inside'],cwd=str(d),env={'PATH':'/usr/bin:/bin','HOME':str(d),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'},stdout_path=d/'stdout.raw',stderr_path=d/'stderr.raw',receipt_path=d/'owner.json',qualification_seconds=180,cleanup_seconds=3)
  print(receipt['returncode'],receipt['cleanup'],flush=True)
