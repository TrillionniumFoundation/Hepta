"""Exact current B3 algorithmic source transformation comparison; safe tiny loop count only."""
import hashlib,json,os,platform,random,shutil,statistics,struct,subprocess,sys
from pathlib import Path
HEAD='0af7a975d998181bc655f9894766007a959dafed';TREE='66bc07ab69ce3603e3169a3a990239963f96ae95';CONTRACT='78460021a63201321aa96fa08d0fc6848a09243c896e67d86616e99f35876ad0';COLD='63798720c4cc7a513b6afb8386b9801e3d4a5e39726dfa9793d5e3928aacee0e';NESTED='88630ea3d24b0146bdded8f1f0b1997ca805a283ff8826260ddf7abec870d105';B3='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
MASK=(1<<64)-1;NAMES=('hia_original','hia_parity_branch','hia_parity_select','cpp_loop','cpp_parity','rust_loop','rust_parity')
SRC={'hia_original':'original','hia_parity_branch':'parity_branch','hia_parity_select':'parity_select'}
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def need(x,m):
 if not x:raise ValueError(m)
def oracle(a,b,n):return ((b*1000+a) if n&1 else (a*1000+b))&MASK
def make_inputs(d):
 rng=random.Random(0x1616);small=[(a,b,n) for a in (0,1,MASK,1<<63) for b in (0,1,MASK,1<<63) for n in (0,1,2,3,4,31,32,63)]
 small +=[(rng.getrandbits(64),rng.getrandbits(64),rng.randrange(64)) for _ in range(4096-len(small))]
 extreme=[(rng.getrandbits(64),rng.getrandbits(64),n) for n in (1<<63,(1<<63)+1,MASK-1,MASK) for _ in range(64)]
 extreme +=[(rng.getrandbits(64),rng.getrandbits(64),rng.getrandbits(64)) for _ in range(1024-len(extreme))]
 out={}
 for label,cases in [('small',small),('extreme',extreme)]:
  raw=b''.join(struct.pack('<4Q',a,b,n,oracle(a,b,n)) for a,b,n in cases);(d/(label+'.bin')).write_bytes(raw);x=0
  for a,b,n in cases:x^=oracle(a,b,n)
  out[label]={'rows':len(cases),'sha256':sha(raw),'checksum':str(x),'max_n':max(n for _,_,n in cases),'original_loop_executed':label=='small'}
 return out
def sections(raw):
 shoff=struct.unpack_from('<Q',raw,40)[0];size,num,stridx=struct.unpack_from('<HHH',raw,58);need(size==64 and 0<stridx<num,'ELF sections');rs=[struct.unpack_from('<IIQQQQIIQQ',raw,shoff+x*size) for x in range(num)];ss=rs[stridx];names=raw[ss[4]:ss[4]+ss[5]]
 return {names[r[0]:names.index(b'\0',r[0])].decode():r for r in rs}
def link(d,name,ld):
 from hepta.object_symbols import inspect_object_symbols
 obj=d/(name+'.o');raw=obj.read_bytes();s=inspect_object_symbols(raw,'ELF64',62);need(s['defined']==frozenset(('edge_swap',)) and not s['undefined'],'exact native export/no foreign import')
 so=d/(name+'.so');subprocess.run([str(ld),'-shared','--no-undefined','-z','noexecstack','-o',str(so),str(obj)],check=True,capture_output=True,timeout=25)
 linked=so.read_bytes();o=sections(raw);l=sections(linked);exec_sections=[(k,z) for k,z in o.items() if z[2]&4 and z[5]];need(len(exec_sections)==1 and not any(z[1] in (4,9) and z[5] for z in o.values()),'sole exact nonempty reference/native executable section, no relocs');section_name,ot=exec_sections[0];lt=l['.text'];text=raw[ot[4]:ot[4]+ot[5]];need(text==linked[lt[4]:lt[4]+lt[5]] and not any(z[1] in (4,9) and z[5] for z in l.values()),'whole native linked text exact')
 return {'object_sha256':sha(raw),'object_bytes':len(raw),'linked_sha256':sha(linked),'linked_bytes':len(linked),'text_sha256':sha(text),'text_bytes':len(text),'original_executable_section':section_name}
def child(root,repo,out,compiler,cold,nr,toolchain):
 from tools.qualify_hia_selfhost import invoke
 from tools.build_hia_json_preflight import current_sources
 from hepta.hia_agent_assembly import assemble_program
 source=root/'parity-inputs';d=out/'candidate';d.mkdir(mode=0o700);qraw=(source/'qualification.json').read_bytes();q=json.loads(qraw)
 need(sha(qraw)==PROOF_SHA and len(q['SMT_obligations'])==7 and all(z['actual']==z['expected'] for z in q['SMT_obligations']) and not q['native_execution_observed'],'exact local source-level proof fixture')
 native={}
 for label,k in SRC.items():
  raw=(source/(k+'.hepta')).read_bytes();c=assemble_program(raw);need(sha(raw)==q['source_candidate_rows'][k]['source_sha256'] and c.sha256==q['source_candidate_rows'][k]['core_sha256'],'exact source proof identity')
  rec,output=invoke(d,label,compiler,raw);need(rec['status']=='returned' and rec['abi_status']==0 and rec['source_unchanged'] and rec['artifact_sha256']==B3 and rec['forbidden_compiler_modules_loaded']==[],'actual current native source call')
  size=rec['core_u32'];row={'source_sha256':sha(raw),'core_sha256':c.sha256,'core_u32':size,'native_elapsed_ns':rec['native_elapsed_ns'],'workspace_header':rec['workspace_header'],'source_unchanged':True,'actual_B3_sha256':B3}
  if size in (0xffffffff,0xfffffffe):
   need(rec['output_unchanged'] and output==b'\xa5'*len(output),'actual atomic refusal');row['refused']=True
  else:
   need(0<size<=len(output) and output[size:]==b'\xa5'*(len(output)-size),'exact buffer tail');(d/(label+'.o')).write_bytes(output[:size]);row.update(refused=False,object_sha256=sha(output[:size]),object_bytes=size)
  native[label]=row
 result={'source_commit':HEAD,'source_tree':TREE,'source_contract_sha256':CONTRACT,'cold_sha256':COLD,'nested_sha256':NESTED,'current_B3_sha256':B3,'source_proof_sha256':sha(qraw),'native_compiler_cases':native,'source_algorithm_transformation':True,'whole_machine_refinement_proved':False,'production_activated':False}
 if any(z['refused'] for z in native.values()):
  result.update(status='ACTUAL_PARITY_SOURCE_NATIVE_PROFILE_REFUSAL',comparison_executed=False);(d/'report.json').write_bytes(wire(result));return
 g=Path(toolchain['gxx']);rust=Path(toolchain['rustc']);ld=Path('/usr/bin/ld').resolve(strict=True)
 need(sha(g.read_bytes())==toolchain['gxx_sha256']=='e6718f7e0c7d057c3ff77b550c603da9bc4030e3ede3c053705acce1293dbe4d' and sha(rust.read_bytes())==toolchain['rustc_sha256']=='b53b780f77f952062f8ca8a3b70aef2390b1e45ad91939be94afdc9543026853','exact existing physical reference compilers')
 gflags=['-std=c++17','-O3','-march=x86-64','-mtune=generic','-fPIC','-fno-exceptions','-fno-rtti','-fno-asynchronous-unwind-tables','-fno-unwind-tables','-c'];rflags=['--edition=2024','--crate-type=lib','--emit=obj','-C','opt-level=3','-C','target-cpu=x86-64','-C','relocation-model=pic','-C','panic=abort','-C','codegen-units=1','-C','force-unwind-tables=no','-C','overflow-checks=no']
 for k in ('cpp_loop','cpp_parity','rust_loop','rust_parity'):
  cc,flags,ext=(g,gflags,'.cpp') if k.startswith('cpp') else (rust,rflags,'.rs')
  subprocess.run([str(cc),*flags,str(source/(k+ext)),'-o',str(d/(k+'.o'))],check=True,capture_output=True,timeout=30)
 artifacts={k:link(d,k,ld) for k in NAMES}
 driverflags=['-std=c++17','-O2','-march=x86-64','-mtune=generic','-fno-exceptions','-fno-rtti']
 subprocess.run([str(g),*driverflags,str(source/'driver.cpp'),'-ldl','-o',str(d/'driver')],check=True,capture_output=True,timeout=30)
 corpus=make_inputs(d);p=subprocess.run([str(d/'driver'),*[str(d/(k+'.so')) for k in NAMES],str(d/'small.bin'),str(d/'extreme.bin')],check=True,capture_output=True,timeout=90);need(not p.stderr,'actual reference comparison stderr')
 (d/'driver-observations.json').write_bytes(p.stdout);obs=json.loads(p.stdout);need(obs['correctness_calls']==32768 and len(obs['observations'])==121,'exact complete correctness and timing rows')
 summary={}
 for group,labels in [('small',NAMES),('extreme',('hia_parity_branch','hia_parity_select','cpp_parity','rust_parity'))]:
  gr={k:[z for z in obs['observations'] if z['group']==group and z['engine']==k] for k in labels}
  for k,rows in gr.items():need(len(rows)==11 and all(z['round']==i and z['checksum']==corpus[group]['checksum'] and z['calls']==corpus[group]['rows']*33 for i,z in enumerate(rows)),'exact all timed checksum/rounds')
  sx={k:{'median_cpu_ns_per_call':statistics.median(z['cpu_ns']/z['calls'] for z in rows),'min_cpu_ns_per_call':min(z['cpu_ns']/z['calls'] for z in rows),'max_cpu_ns_per_call':max(z['cpu_ns']/z['calls'] for z in rows)} for k,rows in gr.items()}
  comparisons=[('hia_parity_branch','cpp_parity'),('hia_parity_branch','rust_parity'),('hia_parity_select','cpp_parity'),('hia_parity_select','rust_parity'),('hia_parity_select','hia_parity_branch')]
  if group=='small':comparisons.extend([('hia_parity_branch','hia_original'),('hia_parity_select','hia_original'),('cpp_parity','cpp_loop'),('rust_parity','rust_loop'),('hia_original','cpp_loop'),('hia_original','rust_loop')])
  for a,b in comparisons:sx[a+'_vs_'+b]={'paired_median_speedup':statistics.median(y['cpu_ns']/x['cpu_ns'] for x,y in zip(gr[a],gr[b])),'paired_wins':sum(x['cpu_ns']<y['cpu_ns'] for x,y in zip(gr[a],gr[b]))}
  summary[group]=sx
 for k,v in artifacts.items():need(sha((d/(k+'.o')).read_bytes())==v['object_sha256'] and sha((d/(k+'.so')).read_bytes())==v['linked_sha256'],'unchanged exact physical target')
 need(current_sources()==json.loads(cold)['source_manifest'] and sha(compiler.read_bytes())==B3,'current source and compiler exact')
 result.update(status='ACTUAL_CURRENT_B3_SOURCE_PARITY_ALGORITHM_CPP_RUST_COMPARISON',reference_toolchains={'gxx_sha256':sha(g.read_bytes()),'rustc_sha256':sha(rust.read_bytes()),'linker_sha256':sha(ld.read_bytes()),'gxx_flags':gflags,'rustc_flags':rflags,'driver_flags':driverflags},source_hashes={k:sha((source/k).read_bytes()) for k in ('cpp_loop.cpp','cpp_parity.cpp','rust_loop.rs','rust_parity.rs','driver.cpp')},artifacts=artifacts,corpus=corpus,correctness_calls=obs['correctness_calls'],timed_calls=sum(z['calls'] for z in obs['observations']),timing_observations=obs,timing_summary=summary,driver_sha256=sha((d/'driver').read_bytes()),original_loop_extreme_counts_never_executed=True,implicit_optimizer_claim=False,comparison_executed=True)
 (d/'report.json').write_bytes(wire(result))
def main():
 root=Path(sys.argv[1]).resolve(strict=True);old=Path(sys.argv[2]).resolve(strict=True);mode=sys.argv[3];repo=root/'checkout';sys.path.insert(0,str(repo));out=root/'edge-parity-native'
 from tools.build_hia_json_preflight import admit_cold_build,current_sources
 from tools.hia_selfhost_process_owner import run_owned
 cold=(root/'cold.json').read_bytes();c=json.loads(cold);np=Path(c['nested_report']).resolve(strict=True);nr=np.read_bytes();n=json.loads(nr);compiler=Path(n['generations'][-1]['produced_image']).resolve(strict=True)
 need(sha(cold)==COLD and sha(nr)==NESTED and sha(compiler.read_bytes())==B3 and c['status']=='COLD_SELFHOST_REPLAY_PASS' and all(c['checks'].values()) and n['status']=='SELF_HOSTED_FIXED_CORE_PASS' and all(n['checks'].values()) and len(c['source_manifest'])==2454 and sha((repo/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())==CONTRACT,'current fresh #1616 source gate')
 members=admit_cold_build(compiler.read_bytes(),cold);need(members==n['source_manifest'],'exact current source')
 toolchain=json.loads((old/'pure-arithmetic-benchmark-inputs/toolchains.json').read_bytes())
 if mode=='child':return child(root,repo,out,compiler,cold,nr,toolchain)
 def git(*a):return subprocess.run(['/usr/bin/git','-C',str(repo),*a],check=True,capture_output=True,timeout=20).stdout
 need(git('rev-parse','HEAD','HEAD^{tree}').decode().splitlines()==[HEAD,TREE] and not git('status','--porcelain=v1','--untracked-files=all'),'exact clean current source')
 m=int(next(z.split()[1] for z in Path('/proc/meminfo').read_text().splitlines() if z.startswith('MemAvailable:')))*1024;cg=next(z.split(':',2)[2] for z in Path('/proc/self/cgroup').read_text().splitlines() if z.startswith('0::'));g=Path('/sys/fs/cgroup')/cg.lstrip('/');cur=int((g/'memory.current').read_text());mx=(g/'memory.max').read_text().strip();cpu=(g/'cpu.max').read_text().split();res={'memory_available_bytes':m,'disk_available_bytes':shutil.disk_usage(root).free,'load':os.getloadavg()[0],'cgroup_current_bytes':cur,'cgroup_memory_max':mx,'cgroup_cpu_max':cpu}
 need(platform.machine()=='x86_64' and sys.version_info[:3]==(3,14,4) and m>=12*1024**3 and res['disk_available_bytes']>=30*1024**3 and res['load']<=24 and cur<=3*1024**3 and mx!='max' and int(mx)<=4*1024**3 and cpu[0]!='max' and int(cpu[0])<=4*int(cpu[1]),('original physical gate',res))
 out.mkdir(mode=0o700);tmp=out/'tmp';tmp.mkdir(mode=0o700);(out/'preflight.json').write_bytes(wire(res));env={'PATH':'/usr/bin:/bin','HOME':str(tmp),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONDONTWRITEBYTECODE':'1'}
 owner=run_owned([sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),str(root),str(old),'child'],cwd=out,env=env,stdout_path=out/'stdout.log',stderr_path=out/'stderr.log',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
 need(owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and owner['exit_observed_before_deadline'] and owner['cleanup']['complete'] and owner['cleanup']['observed_echild'] and not owner['timed_out'],'actual original bounded experiment failed preserve')
 r=(out/'candidate/report.json').read_bytes();x=json.loads(r);need(current_sources()==members,'source preserved')
 print(json.dumps({'report_sha256':sha(r),'result':x,'resources':res,'owner_status':owner['status'],'owner_cleanup_ns':owner['cleanup']['elapsed_ns']},sort_keys=True))
PROOF_SHA='0608815e5765f1df3b582815fa114af7faa73b75fccd1035e797d3d2a9ac9b27'
if __name__=='__main__':main()
