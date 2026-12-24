"""Exact source-bound pure arithmetic HIA B3 vs native C++/Rust, private fixture.

Only existing empty-effect u64 stock functions selected; comparison compilers
produce only independent reference functions/benchmark caller, never HIA code.
No production/default selection or broad performance claim.
"""
from pathlib import Path
from hashlib import sha256,file_digest
import json,os,platform,random,shutil,statistics,struct,subprocess,sys,time
HEAD='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04';CONTRACT='f2c57e3149d2b5f034aa798ef83269e48df419b3bb646ab551e773bae8c88091'
COLD='60d00fe3b1fcdd3a86fffd976d6062617a648fb2209bd7864850e8e4a8c88395';NESTED='26126624185158cf0e9ae6b0c5f209640dab0d69abf1e0c631e58f4662fa7226';B3='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
PINS={'select_stock.py':'88e29edb15837cac8a7b0467f9417e0aa5d8dba2ee1bb5b432605232ef3bdac1','reference.cpp':'78e47bbbd5044f5ddb253432da2f55b6fe455e741a26a9d3df0b89d4b7415f69','reference.rs':'12e6eae113a25ba7814f6e8ccf3dc281cb4b8a9537a1223d163789a6fa484b59','driver.cpp':'f07bec774cb1ea60cd891a58931e589c2eebeca8a75c3c7c50b598775aa4fd4f'}
SOURCE='33522e8849ad2ebf64f25d3c1b3edb89a76e8cba69cf1c7dde005fd561296111';CORE='94d42e3071799677aace072d60c60fdc6013540c34a1b4f62a1db43a2983a6e0';GXX='e6718f7e0c7d057c3ff77b550c603da9bc4030e3ede3c053705acce1293dbe4d';RUSTC='b53b780f77f952062f8ca8a3b70aef2390b1e45ad91939be94afdc9543026853';N=4096;ROUNDS=11;REPEATS=33;MASK=(1<<64)-1
EXPORTS=['sum_2','sum_8','affine17','branch_mix','edge_swap'];ARITY={'sum_2':2,'sum_8':8,'affine17':2,'branch_mix':2,'edge_swap':3}

def sha(x):return sha256(x).hexdigest()
def sha_file(p):
 with p.open('rb') as f:return file_digest(f,'sha256').hexdigest()
def need(x,m):
 if not x:raise RuntimeError(m)
def write(p,v):p.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
def sections(blob):
 off=struct.unpack_from('<Q',blob,40)[0];sz,num,si=struct.unpack_from('<HHH',blob,58);need(sz==64 and 0<si<num<=128 and off+sz*num<=len(blob),'bounded ELF section table')
 rows=[struct.unpack_from('<II4QII2Q',blob,off+i*sz) for i in range(num)];st=rows[si];names=blob[st[4]:st[4]+st[5]]
 return {names[z[0]:names.index(b'\0',z[0])].decode():z for z in rows}

def oracle(k,args):
 a,b=args[:2]
 if k=='sum_2':return (a+b)&MASK
 if k=='sum_8':return sum(args[:8])&MASK
 if k=='affine17':return (17*a+b)&MASK
 if k=='branch_mix':return ((a+b) if a<b else (a-b))&MASK
 if k=='edge_swap':return ((b*1000+a) if args[2]&1 else (a*1000+b))&MASK
 raise RuntimeError(k)

def make_inputs(d,core):
 from hepta.hia_program_runtime import execute_program
 rng=random.Random(0x1549B3);boundaries=(0,1,2,0xffffffff,1<<63,MASK-1,MASK,0x123456789abcdef0);rows={};checks=[]
 for k in EXPORTS:
  a=[]
  if k=='sum_8':
   for i in range(len(boundaries)*2):a.append([boundaries[(j+i)%len(boundaries)] for j in range(8)])
  else:
   for x in boundaries:
    for y in boundaries:
     v=[x,y]+([len(a)%64] if k=='edge_swap' else [])
     a.append(v)
   if k=='edge_swap':
    for n in (0,1,2,31,63,64,127,255,1024):a.append([MASK,1<<63,n])
  while len(a)<N:
   v=[rng.getrandbits(64) for _ in range(ARITY[k])]
   if k=='edge_swap':v[2]=rng.randrange(64)
   a.append(v)
  need(len(a)==N,'exact corpus size');expected=[oracle(k,v) for v in a]
  # Stock public VM on boundary plus deterministic independent random subset;
  # exhaustive physical native correctness follows for every row and engine.
  chosen=sorted(set(range(min(80,len(a))))|{128,256,512,1024,2048,4095})
  for i in chosen:need(execute_program(core,k,a[i])['result']==expected[i],('stock VM/independent oracle mismatch',k,i))
  raw=b''.join(struct.pack('<9Q',*(v+[0]*(8-len(v))),y) for v,y in zip(a,expected));(d/(k+'.bin')).write_bytes(raw)
  checksum=0
  for v in expected:checksum^=v
  rows[k]={'rows':len(a),'input_sha256':sha(raw),'expected_full_u64_checksum':str(checksum),'vm_calls':len(chosen),'argument_bits':[64]*ARITY[k],'max_loop_iterations':max(v[2] for v in a) if k=='edge_swap' else None,'all_expected_from_independent_wrapping_oracle':True}
 return rows

def observe_tool(command,log,timeout=25):
 start=time.monotonic_ns();p=subprocess.run(command,capture_output=True,timeout=timeout);ns=time.monotonic_ns()-start
 log.with_suffix('.stdout').write_bytes(p.stdout);log.with_suffix('.stderr').write_bytes(p.stderr)
 need(p.returncode==0,('reference compiler/linker/harness failed',command[0],p.returncode,p.stderr[-512:].decode(errors='replace')))
 return {'returncode':p.returncode,'wall_elapsed_ns':ns,'stdout_sha256':sha(p.stdout),'stderr_sha256':sha(p.stderr)}

def link_audit(d,label,ld):
 from hepta.object_symbols import inspect_object_symbols
 obj=d/(label+'.o');raw=obj.read_bytes();need(raw[:16]==b'\x7fELF\x02\x01\x01'+bytes(9) and struct.unpack_from('<HHI',raw,16)==(1,62,1),'exact x64 ET_REL')
 symbols=inspect_object_symbols(raw,'ELF64',62);need(symbols['defined']==frozenset(EXPORTS) and not symbols['undefined'],'exact five defined symbols, no foreign imports')
 so=d/(label+'.so');link=observe_tool([str(ld),'-shared','--no-undefined','-z','noexecstack','-o',str(so),str(obj)],d/(label+'-link'))
 data=so.read_bytes();need(struct.unpack_from('<HHI',data,16)==(3,62,1) and obj.read_bytes()==raw,'exact linked dynamic library')
 osct=sections(raw);sct=sections(data);t=sct['.text'];linkedtext=data[t[4]:t[4]+t[5]];dyn=sct['.dynsym'];strings=sct['.dynstr'];nstr=data[strings[4]:strings[4]+strings[5]];sy={}
 for p in range(dyn[4],dyn[4]+dyn[5],24):
  n,info,other,si,val,size=struct.unpack_from('<IBBHQQ',data,p)
  if not n:continue
  name=nstr[n:nstr.index(b'\0',n)].decode();need(si!=0 and info&15==2 and size>0 and t[3]<=val<val+size<=t[3]+t[5],'exact dynamic scalar function')
  sy[name]={'entry':val,'symbol_bytes':size}
 need(set(sy)==set(EXPORTS) and not any(x[1] in (4,9) and x[5] for x in sct.values()) and not any(k in sct for k in ('.init','.fini','.init_array','.fini_array','.preinit_array')),'closed dynamic object')
 if label=='hia':
  ot=osct['.text'];need(raw[ot[4]:ot[4]+ot[5]]==linkedtext and not any(x[1] in (4,9) and x[5] for x in osct.values()),'actual HIA complete text exact, no relocs')
 return {'object_bytes':len(raw),'object_sha256':sha(raw),'linked_bytes':len(data),'linked_sha256':sha(data),'linked_text_bytes':len(linkedtext),'linked_text_sha256':sha(linkedtext),'symbols':sy,'imports':0,'link':link,'hia_text_byte_exact' : label=='hia'}

def child(root,repo,out,compiler,cold,nested,toolchain):
 from select_stock import selection
 from tools.qualify_hia_selfhost import invoke
 from tools.build_hia_json_preflight import current_sources
 cr=compiler.read_bytes();d=out/'candidate';d.mkdir(mode=0o700);raw,core,selected,_=selection(repo);need(sha(raw)==SOURCE and core.sha256==CORE,'exact chosen stock projection pins');(d/'stock.hepta').write_bytes(raw);write(d/'source-selection.json',selected)
 n=json.loads(nested);prior_rows=[]
 for x in n['explicit_export_observations']:
  if x.get('case')=='original-exports-scalar':
   c=x['compilation'];a=x['native'];need(c['source_sha256']==selected['stock_original_explicit_export_assembly_sha256'] and c['artifact_sha256']==B3 and a['status']=='SCALAR_EXPORT_OBSERVATIONS_RETURNED','exact prior original scalar export receipt');prior_rows.extend({'function':z['function'],'value':str(z['value'])} for z in a['observations'] if z['function'] in ('sum_2','sum_8'))
 need({z['function'] for z in prior_rows}=={'sum_2','sum_8'},'prior original native scalar exports')
 rec,output=invoke(d,'actual-stock-raw-source',compiler,raw);need(rec['status']=='returned' and rec['abi_status']==0 and rec['source_unchanged'] and rec['artifact_sha256']==B3 and rec['forbidden_compiler_modules_loaded']==[],'actual fresh B3 no host codegen')
 native={'status':rec['core_u32'],'native_elapsed_ns':rec['native_elapsed_ns'],'source_unchanged':True,'native_compiler_sha256':B3,'source_sha256':sha(raw),'forbidden_compiler_modules_loaded':[],'workspace_header':rec['workspace_header']}
 if rec['core_u32'] in (0xffffffff,0xfffffffe):
  need(rec['output_unchanged'],'actual atomic native source refusal');native['output_unchanged']=True
  write(d/'report.json',{'status':'ACTUAL_FRESH_B3_STOCK_PROJECTION_REFUSED','source_selection':selected,'native':native,'comparison_executed':False,'production_activated':False});return
 size=rec['core_u32'];need(0<size<=len(output) and output[size:]==b'\xa5'*(len(output)-size),'exact emitted HIA object and unchanged output tail');(d/'hia.o').write_bytes(output[:size]);native['produced_bytes']=size;native['produced_sha256']=sha(output[:size]);native['host_codegen_used_for_HIA']=False
 source=root/'pure-arithmetic-benchmark-inputs';g=Path(toolchain['gxx']);rust=Path(toolchain['rustc']);ld=Path('/usr/bin/ld').resolve(strict=True)
 need(sha_file(g)==GXX and sha_file(rust)==RUSTC,'exact existing comparison toolchains')
 gflags=['-std=c++17','-O3','-march=x86-64','-mtune=generic','-fPIC','-fno-exceptions','-fno-rtti','-fno-asynchronous-unwind-tables','-fno-unwind-tables','-c']
 rflags=['--edition=2024','--crate-type=lib','--emit=obj','-C','opt-level=3','-C','target-cpu=x86-64','-C','relocation-model=pic','-C','panic=abort','-C','codegen-units=1','-C','force-unwind-tables=no','-C','overflow-checks=no']
 cpp=observe_tool([str(g),*gflags,str(source/'reference.cpp'),'-o',str(d/'cpp.o')],d/'cpp-compile');rr=observe_tool([str(rust),*rflags,str(source/'reference.rs'),'-o',str(d/'rust.o')],d/'rust-compile')
 artifacts={k:link_audit(d,k,ld) for k in ('hia','cpp','rust')}
 # Independent caller compiled by C++ only as benchmark harness, not HIA codegen.
 driver_flags=['-std=c++17','-O2','-march=x86-64','-mtune=generic','-fno-exceptions','-fno-rtti'];driver=observe_tool([str(g),*driver_flags,str(source/'driver.cpp'),'-ldl','-o',str(d/'driver')],d/'driver-compile')
 inputs=d/'inputs';inputs.mkdir();corpus=make_inputs(inputs,core);run=observe_tool([str(d/'driver'),str(d/'hia.so'),str(d/'cpp.so'),str(d/'rust.so'),str(inputs)],d/'actual-native-driver',timeout=90)
 obs=json.loads((d/'actual-native-driver.stdout').read_bytes());need(obs['correctness_calls']==5*3*N and obs['rows_per_fixture']==N and obs['rounds']==ROUNDS and obs['calls_per_round']==N*REPEATS and len(obs['observations'])==5*3*ROUNDS,'actual identical native ABI coverage')
 grouped={k:{e:[] for e in ('hia','cpp','rust')} for k in EXPORTS}
 for z in obs['observations']:
  k=z['fixture'];e=z['engine'];need(z['checksum']==corpus[k]['expected_full_u64_checksum'] and z['cpu_ns']>0 and z['wall_ns']>0,'timed actual exact scalar checksum');grouped[k][e].append(z)
 summary={}
 for k,arms in grouped.items():
  for e,rows in arms.items():need([x['round'] for x in rows]==list(range(ROUNDS)),'paired repetition order')
  count=N*REPEATS;summary[k]={e:{'median_cpu_ns_per_call':statistics.median(z['cpu_ns'] for z in rows)/count,'median_wall_ns_per_call':statistics.median(z['wall_ns'] for z in rows)/count,'min_cpu_ns_per_call':min(z['cpu_ns'] for z in rows)/count,'max_cpu_ns_per_call':max(z['cpu_ns'] for z in rows)/count} for e,rows in arms.items()}
  summary[k]['HIA_speedup_vs_cpp']=statistics.median(b['cpu_ns']/a['cpu_ns'] for a,b in zip(arms['hia'],arms['cpp']));summary[k]['HIA_speedup_vs_rust']=statistics.median(b['cpu_ns']/a['cpu_ns'] for a,b in zip(arms['hia'],arms['rust']));summary[k]['HIA_cpu_wins_vs_cpp']=sum(a['cpu_ns']<b['cpu_ns'] for a,b in zip(arms['hia'],arms['cpp']));summary[k]['HIA_cpu_wins_vs_rust']=sum(a['cpu_ns']<b['cpu_ns'] for a,b in zip(arms['hia'],arms['rust']))
 # Exact artifact/source/target bytes retained across actual benchmark.
 for k,v in artifacts.items():need(sha_file(d/(k+'.o'))==v['object_sha256'] and sha_file(d/(k+'.so'))==v['linked_sha256'],'unchanged actual native target bytes')
 need(sha_file(g)==GXX and sha_file(rust)==RUSTC and compiler.read_bytes()==cr and (root/'cold.json').read_bytes()==cold and Path(json.loads(cold)['nested_report']).read_bytes()==nested and current_sources()==json.loads(cold)['source_manifest'],'immutable current source/compiler/toolchain custody')
 report={'schema':'hepta.audit.stock-pure-arithmetic-native-comparison.v1','status':'ACTUAL_MATCHING_B3_CPP_RUST_NATIVE_ARITHMETIC_COMPARISON','source_commit':HEAD,'source_tree':TREE,'source_contract_sha256':CONTRACT,'cold_report_sha256':COLD,'nested_report_sha256':NESTED,'fresh_B3_sha256':B3,'source_selection':selected,'prior_original_scalar_export_observations':prior_rows,'native_B3':native,'source_harness_sha256':PINS,'reference_toolchains':{'cpp_version':subprocess.run([str(g),'--version'],capture_output=True,text=True,check=True,timeout=10).stdout.splitlines()[0],'cpp_executable_sha256':GXX,'cpp_flags':gflags,'cpp_compile':cpp,'rust_version':subprocess.run([str(rust),'--version'],capture_output=True,text=True,check=True,timeout=10).stdout.strip(),'rust_executable_sha256':RUSTC,'rust_flags':rflags,'rust_compile':rr,'linker_sha256':sha_file(ld),'driver_flags':driver_flags,'driver_compile':driver,'driver_sha256':sha_file(d/'driver'),'actual_driver_receipt':run},'artifacts':artifacts,'corpus':corpus,'actual_native_correctness_calls':obs['correctness_calls'],'actual_timed_calls':len(obs['observations'])*obs['calls_per_round'],'timing_observations':obs,'timing_summary':summary,'timing_scope':'native C++ independent dynamic SysV full-u64 caller and identical fixed inputs, process CPU/wall including identical function pointer calling loop; not ctypes; physical workload varies','whole_language_correctness_proved':False,'default_or_production_changed':False}
 write(d/'report.json',report)

def main():
 root=Path(sys.argv[1]).resolve(strict=True);mode=sys.argv[2];repo=root/'checkout';out=root/'pure-arithmetic-native-comparison';sys.path.insert(0,str(repo))
 from tools.build_hia_json_preflight import admit_cold_build,current_sources
 from tools.hia_selfhost_process_owner import run_owned
 source=root/'pure-arithmetic-benchmark-inputs';need(all(sha_file(source/k)==v for k,v in PINS.items()),'exact selected benchmark source pins')
 toolchain=json.loads((source/'toolchains.json').read_bytes());need(sha_file(Path(toolchain['gxx']))==GXX and sha_file(Path(toolchain['rustc']))==RUSTC,'exact installed reference toolchains')
 cold=(root/'cold.json').read_bytes();c=json.loads(cold);np=Path(c['nested_report']).resolve(strict=True);nr=np.read_bytes();n=json.loads(nr);compiler=Path(n['generations'][-1]['produced_image']).resolve(strict=True)
 need(sha(cold)==COLD and sha(nr)==NESTED and sha(compiler.read_bytes())==B3 and np.is_relative_to(root/'cold.cold') and compiler.is_relative_to(root/'cold.cold') and n['status']=='SELF_HOSTED_FIXED_CORE_PASS' and len(n['checks'])>=5149 and all(x is True for x in n['checks'].values()) and len(c['checks'])==11 and all(x is True for x in c['checks'].values()) and c['qualification_wall_limit_seconds']==180 and c['cleanup_wall_limit_seconds']==3 and sha((repo/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())==CONTRACT,'exact #1549 newly generated original cold B3')
 members=admit_cold_build(compiler.read_bytes(),cold);need(members==n['source_manifest'],'matching full source map')
 if mode=='child':return child(root,repo,out,compiler,cold,nr,toolchain)
 def git(*args):return subprocess.run(['/usr/bin/git','-C',str(repo),*args],capture_output=True,check=True,timeout=20,env={'PATH':'/usr/bin:/bin','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_LFS_SKIP_SMUDGE':'1','LANG':'C.UTF-8'}).stdout
 need(git('rev-parse','HEAD','HEAD^{tree}').decode().splitlines()==[HEAD,TREE] and not git('status','--porcelain=v1','--untracked-files=all'),'exact immutable checkout')
 m=int(next(z.split()[1] for z in Path('/proc/meminfo').read_text().splitlines() if z.startswith('MemAvailable:')))*1024;cg=next(z.split(':',2)[2] for z in Path('/proc/self/cgroup').read_text().splitlines() if z.startswith('0::'));group=Path('/sys/fs/cgroup')/cg.lstrip('/');cur=int((group/'memory.current').read_text());max_mem=(group/'memory.max').read_text().strip();cpu=(group/'cpu.max').read_text().split();res={'memory_available_bytes':m,'disk_available_bytes':shutil.disk_usage(root).free,'load':os.getloadavg()[0],'cgroup_current_bytes':cur,'cgroup_memory_max':max_mem,'cgroup_cpu_max':cpu};need(platform.machine()=='x86_64' and sys.version_info[:3]==(3,14,4) and m>=12*1024**3 and res['disk_available_bytes']>=30*1024**3 and res['load']<=24 and cur<=3*1024**3 and max_mem!='max' and int(max_mem)<=4*1024**3 and cpu[0]!='max' and int(cpu[0])<=4*int(cpu[1]),('original physical resource gate',res))
 out.mkdir(mode=0o700);tmp=out/'tmp';tmp.mkdir(mode=0o700);write(out/'launch-preflight.json',res);env={'PATH':'/usr/bin:/bin','HOME':str(tmp),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONDONTWRITEBYTECODE':'1'}
 command=[sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),str(root),'child'];owner=run_owned(command,cwd=out,env=env,stdout_path=out/'stdout.log',stderr_path=out/'stderr.log',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
 need(owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and owner['exit_observed_before_deadline'] is True and owner['cleanup']['complete'] is True and owner['cleanup']['observed_echild'] is True and owner['timed_out'] is False,'actual bounded owner failed; preserve negative')
 raw=(out/'candidate/report.json').read_bytes();x=json.loads(raw);need(current_sources()==members,'exact source map unchanged');print(json.dumps({'status':x['status'],'report_sha256':sha(raw),'resources':res,'owner_status':owner['status'],'owner_cleanup_ns':owner['cleanup']['elapsed_ns'],'correctness_calls':x.get('actual_native_correctness_calls'),'timed_calls':x.get('actual_timed_calls'),'summary':x.get('timing_summary'),'native_B3':x.get('native_B3',x.get('native'))},sort_keys=True))
if __name__=='__main__':
 sys.path.insert(0,str(Path(__file__).resolve().parent));main()
