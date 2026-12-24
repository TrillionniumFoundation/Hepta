"""Actual exact B3 per-module and monolithic stock raw pure scalar input test."""
import hashlib,json,os,platform,struct,subprocess,sys,shutil,ctypes,random
from pathlib import Path
H="50fa70272c8f5528172b644b21d3d5630890e451";T="7525e5bbc2edd81efe5c127950244954aa06df04";C="f2c57e3149d2b5f034aa798ef83269e48df419b3bb646ab551e773bae8c88091"
COLD="60d00fe3b1fcdd3a86fffd976d6062617a648fb2209bd7864850e8e4a8c88395";NESTED="26126624185158cf0e9ae6b0c5f209640dab0d69abf1e0c631e58f4662fa7226";B3="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False))
def need(x,m):
 if not x:raise ValueError(m)
def sections(raw):
 shoff=struct.unpack_from('<Q',raw,40)[0];size,num,stridx=struct.unpack_from('<HHH',raw,58);need(size==64 and 0<stridx<num,'ELF sections')
 rows=[struct.unpack_from('<IIQQQQIIQQ',raw,shoff+x*size) for x in range(num)];ss=rows[stridx];names=raw[ss[4]:ss[4]+ss[5]]
 return {names[r[0]:names.index(b'\0',r[0])].decode():r for r in rows}
def child(root,repo,out,compiler,cold,nested):
 from tools.qualify_hia_selfhost import invoke
 from hepta.object_symbols import inspect_object_symbols
 from tools.build_hia_json_preflight import current_sources
 import generate_fixture as gen
 d=out/'candidate';d.mkdir(mode=0o700);fixture=d/'fixture';old=sys.argv;sys.argv=['generate_fixture',str(fixture)]
 try:gen.main()
 finally:sys.argv=old
 q=json.loads((fixture/'fixture.json').read_bytes());need(sha((fixture/'fixture.json').read_bytes())==FIXTURE_SHA,'exact independent synthetic fixture identity')
 rows={};objects=[]
 for ix,v in enumerate(q['modules']+[dict(q['combined'],name='combined')]):
  name=v['name'];raw=(fixture/(name+'.hepta')).read_bytes();need(sha(raw)==v['source_sha256'],'exact stock raw source')
  rec,output=invoke(d,name,compiler,raw);need(rec['status']=='returned' and rec['abi_status']==0 and rec['source_unchanged'] and rec['artifact_sha256']==B3 and rec['forbidden_compiler_modules_loaded']==[],'actual native B3 call')
  size=rec['core_u32'];row={'source_sha256':sha(raw),'source_bytes':len(raw),'core_sha256':v['core_sha256'],'functions':v['functions'],'operations':v['operations'],'core_u32':size,'native_elapsed_ns':rec['native_elapsed_ns'],'source_unchanged':rec['source_unchanged'],'workspace_header':rec['workspace_header'],'actual_native_output_full_sha256':sha(output),'forbidden_compiler_modules_loaded':[]}
  if size in (0xffffffff,0xfffffffe):
   need(rec['output_unchanged'] and output==b'\xa5'*len(output),'actual native refusal atomic')
   row['refused']=True;row['output_unchanged']=True
  else:
   need(0<size<=len(output) and output[size:]==b'\xa5'*(len(output)-size),'actual object payload/tail')
   p=d/(name+'.o');p.write_bytes(output[:size]);rawobj=p.read_bytes();sy=inspect_object_symbols(rawobj,'ELF64',62);expected=[n for m in range(gen.M) for n in gen.names(m)][:v['functions']] if name not in ('mod0','mod1','mod2') else gen.names(ix)
   need(sy['defined']==frozenset(expected) and not sy['undefined'],'exact public pure stock B3 symbol inventory')
   s=sections(rawobj);t=s['.text'];text=rawobj[t[4]:t[4]+t[5]]
   need(not any(z[1] in (4,9) and z[5] for z in s.values()),'B3 pure scalar ET_REL no relocs')
   row.update({'refused':False,'object_sha256':sha(rawobj),'object_bytes':len(rawobj),'text_sha256':sha(text),'text_bytes':len(text),'symbols':expected})
   if name in ('mod0','mod1','mod2'):objects.append(p)
  rows[name]=row
 # Preserve every actual stock refusal separately. Never treat a host fallback as B3.
 need(len(objects)==3 and rows['combined']['refused'],'all separate modules and combined refusal expected')
 ld=Path('/usr/bin/ld').resolve(strict=True);so=d/'aggregate.so'
 subprocess.run([str(ld),'-shared','--no-undefined','-z','noexecstack','-o',str(so),*[str(z) for z in objects]],check=True,timeout=30,capture_output=True)
 linked=so.read_bytes();st=sections(linked);lt=st['.text'];text=linked[lt[4]:lt[4]+lt[5]]
 need(not any(z[1] in (4,9) and z[5] for z in st.values()),'no linked relocations')
 actual=[];end=0
 for p in objects:
  data=p.read_bytes();osct=sections(data);ot=osct['.text'];chunk=data[ot[4]:ot[4]+ot[5]]
  at=text.find(chunk,end);need(at>=end and text.count(chunk)==1,'exact nonoverlapping complete original module text')
  actual.append({'module':p.stem,'linked_text_offset':at,'bytes':len(chunk),'sha256':sha(chunk)});end=at+len(chunk)
 # Exact independent native target symbols plus complete u8 input/output oracle.
 ds=st['.dynsym'];dt=st['.dynstr'];namestr=linked[dt[4]:dt[4]+dt[5]];sym={}
 for at in range(ds[4],ds[4]+ds[5],24):
  n,info,other,si,val,size=struct.unpack_from('<IBBHQQ',linked,at)
  if not n:continue
  nm=namestr[n:namestr.index(b'\0',n)].decode();need(si and info&15==2 and size>0,'native aggregate scalar symbol');sym[nm]=(val,size)
 expected={n for m in range(gen.M) for n in gen.names(m)};need(set(sym)==expected,'exact aggregate exported 72 symbols')
 for m,r in enumerate(actual):
  need(all(lt[3]+r['linked_text_offset']<=sym[n][0]<sym[n][0]+sym[n][1]<=lt[3]+r['linked_text_offset']+r['bytes'] for n in gen.names(m)),'exact linked public symbol placement')
 lib=ctypes.CDLL(str(so),mode=os.RTLD_NOW|os.RTLD_LOCAL);rng=random.Random(0x1549);calls=0;matched=[]
 for m in range(gen.M):
  for f,nm in enumerate(gen.names(m)):
   fn=getattr(lib,nm);fn.argtypes=[ctypes.c_uint8]*(m+1);fn.restype=ctypes.c_uint8
   cases=[tuple([a]*(m+1)) for a in range(256)] if m==0 else [tuple(rng.randrange(256) for _ in range(m+1)) for _ in range(256)]
   cases+= [tuple([a]*(m+1)) for a in (0,1,127,128,254,255)]
   for args in cases:
    want=gen.oracle(m,f,args);got=fn(*args);need(got==want,('full u8 native oracle mismatch',nm,args,want,got));calls+=1
   matched.append({'symbol':nm,'arity':m+1,'calls':len(cases)})
 need(current_sources()==json.loads(cold)['source_manifest'] and sha(compiler.read_bytes())==B3 and sha((root/'cold.json').read_bytes())==COLD,'unchanged exact current source/compiler')
 report={'status':'ACTUAL_MATCHING_B3_SYNTHETIC_SCALAR_CAPACITY_AND_DISJOINT_OBJECT_LINK','source_commit':H,'source_tree':T,'source_contract_sha256':C,'cold_sha256':COLD,'nested_sha256':NESTED,'B3_sha256':B3,'fixture':q,'native_cases':rows,'aggregate_link':{'linker_sha256':sha(ld.read_bytes()),'linked_bytes':len(linked),'linked_sha256':sha(linked),'linked_text_bytes':len(text),'linked_text_sha256':sha(text),'complete_module_text_placements':actual,'exact_symbols':72,'external_GNU_ld_linkage':True,'cross_module_native_HIA_calls':False},'aggregate_correctness_calls':calls,'observations':matched,'whole_selfhost_qualified':False,'production_activated':False}
 dump(d/'report.json',report)
def main():
 root=Path(sys.argv[1]).resolve(strict=True);mode=sys.argv[2];repo=root/'checkout';sys.path[:0]=[str(repo),str(Path(__file__).resolve().parent)];out=root/'scalar-capacity-stock'
 from tools.build_hia_json_preflight import admit_cold_build,current_sources
 from tools.hia_selfhost_process_owner import run_owned
 cold=(root/'cold.json').read_bytes();c=json.loads(cold);np=Path(c['nested_report']).resolve(strict=True);nr=np.read_bytes();n=json.loads(nr);compiler=Path(n['generations'][-1]['produced_image']).resolve(strict=True)
 need(sha(cold)==COLD and sha(nr)==NESTED and sha(compiler.read_bytes())==B3 and np.is_relative_to(root/'cold.cold') and compiler.is_relative_to(root/'cold.cold') and n['status']=='SELF_HOSTED_FIXED_CORE_PASS' and all(x is True for x in n['checks'].values()) and len(n['checks'])>=5149 and len(c['checks'])==11 and all(x is True for x in c['checks'].values()) and c['qualification_wall_limit_seconds']==180 and c['cleanup_wall_limit_seconds']==3 and sha((repo/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())==C,'exact source current fresh B3')
 members=admit_cold_build(compiler.read_bytes(),cold);need(members==n['source_manifest'],'exact current admission')
 if mode=='child':return child(root,repo,out,compiler,cold,nr)
 def git(*args):return subprocess.run(['/usr/bin/git','-C',str(repo),*args],check=True,capture_output=True,timeout=20).stdout
 need(git('rev-parse','HEAD','HEAD^{tree}').decode().splitlines()==[H,T] and not git('status','--porcelain=v1','--untracked-files=all'),'exact current source')
 m=int(next(z.split()[1] for z in Path('/proc/meminfo').read_text().splitlines() if z.startswith('MemAvailable:')))*1024;cg=next(z.split(':',2)[2] for z in Path('/proc/self/cgroup').read_text().splitlines() if z.startswith('0::'));group=Path('/sys/fs/cgroup')/cg.lstrip('/');cur=int((group/'memory.current').read_text());mx=(group/'memory.max').read_text().strip();cpu=(group/'cpu.max').read_text().split();res={'memory_available_bytes':m,'disk_available_bytes':shutil.disk_usage(root).free,'load':os.getloadavg()[0],'cgroup_current_bytes':cur,'cgroup_memory_max':mx,'cgroup_cpu_max':cpu}
 need(platform.machine()=='x86_64' and sys.version_info[:3]==(3,14,4) and m>=12*1024**3 and res['disk_available_bytes']>=30*1024**3 and res['load']<=24 and cur<=3*1024**3 and mx!='max' and int(mx)<=4*1024**3 and cpu[0]!='max' and int(cpu[0])<=4*int(cpu[1]),('original physical gate',res))
 out.mkdir(mode=0o700);tmp=out/'tmp';tmp.mkdir(mode=0o700);dump(out/'preflight.json',res)
 env={'PATH':'/usr/bin:/bin','HOME':str(tmp),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONDONTWRITEBYTECODE':'1'}
 owner=run_owned([sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),str(root),'child'],cwd=out,env=env,stdout_path=out/'stdout.log',stderr_path=out/'stderr.log',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
 need(owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and owner['exit_observed_before_deadline'] is True and owner['cleanup']['complete'] and owner['cleanup']['observed_echild'] and not owner['timed_out'],'actual original bounded process failed; preserve')
 r=(out/'candidate/report.json').read_bytes();x=json.loads(r);need(current_sources()==members,'current source unchanged')
 print(json.dumps({'status':x['status'],'report_sha256':sha(r),'resources':res,'owner_status':owner['status'],'owner_cleanup_ns':owner['cleanup']['elapsed_ns'],'native_cases':x['native_cases'],'aggregate_link':x['aggregate_link'],'aggregate_correctness_calls':x['aggregate_correctness_calls']},sort_keys=True))
FIXTURE_SHA='60e8691a69e68fae3e627090cd6af260f30a3fdf3703b03cd6006374a2fb62ae'
if __name__=='__main__':main()
