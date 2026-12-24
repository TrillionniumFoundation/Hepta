"""Bounded private native comparison of four exact pure scalar descriptor sources.

Fresh matching-current original HIA B3 compiles the original raw assembly.
GNU ld links the actual closed object; no C/LLVM/Rust/Python machine codegen.
Timing includes Python ctypes dispatch, and is not a universal target optimizer claim.
"""
from pathlib import Path
from hashlib import sha256
import ctypes,_ctypes,json,os,platform,random,shutil,statistics,struct,subprocess,sys,time
from contextlib import ExitStack
PINS={'incumbent':'c66b6bb83bdfe6dea50c5e7499e0f7eb437aa56a84b80367ac0e070f6e721143','balanced16':'2fec4d9d01e1310516f7ea6a1a016fd37d50c64248c4e28573b3fe108b7e4dec','balanced8':'33d37f350be41c665c34daa8ba7cc84b2c447e0153479ecb81e1b87b5d7f5569','balanced4':'173206320c5162797a96ff1e7565ed7f40461bf21d39fa3658f515d1cb72f66d'}
DESC='985e18331e9cbf836fdda4872fc88c7f1dca25077be874b1b85d51509b16e4c8';EXPORTS=('source_plan_byte_length','source_plan_word_count','source_plan_word')
def sha(x):return sha256(x).hexdigest()
def need(x,m):
 if not x:raise RuntimeError(m)
def sections(blob):
 off=struct.unpack_from('<Q',blob,40)[0];sz,num,si=struct.unpack_from('<HHH',blob,58);need(sz==64 and 0<si<num<=128 and off+sz*num<=len(blob),'bounded ELF sections')
 rows=[struct.unpack_from('<II4QII2Q',blob,off+i*sz) for i in range(num)];st=rows[si];names=blob[st[4]:st[4]+st[5]]
 return {names[z[0]:names.index(b'\0',z[0])].decode():z for z in rows}
def exact_link(d,label,obj,compiler_sha):
 from hepta.object_symbols import inspect_object_symbols
 need(obj[:16]==b'\x7fELF\x02\x01\x01'+bytes(9) and struct.unpack_from('<HHI',obj,16)==(1,62,1),'actual ET_REL')
 symbols=inspect_object_symbols(obj,'ELF64',62);need(symbols['defined']==frozenset(EXPORTS) and not symbols['undefined'],'exact pure scalar public exports and no imports')
 osct=sections(obj);t=osct['.text'];text=obj[t[4]:t[4]+t[5]];need(t[2]&6==6 and len(text)==t[5] and not any(x[1] in (4,9) and x[5] for x in osct.values()),'closed no-relocs object')
 p=d/(label+'.o');so=d/(label+'.so');p.write_bytes(obj)
 ld=Path('/usr/bin/ld').resolve(strict=True);ld_sha=sha(ld.read_bytes());cp=subprocess.run([str(ld),'-shared','--no-undefined','-z','noexecstack','-o',str(so),str(p)],capture_output=True,check=True,timeout=20)
 linked=so.read_bytes();need(not cp.stdout and not cp.stderr and p.read_bytes()==obj and sha(ld.read_bytes())==ld_sha and struct.unpack_from('<HHI',linked,16)==(3,62,1),'link actual native object only')
 sct=sections(linked);t=sct['.text'];need(linked[t[4]:t[4]+t[5]]==text and not any(x[1] in (4,9) and x[5] for x in sct.values()) and not any(k in sct for k in ('.init','.fini','.init_array','.fini_array','.preinit_array')),'entire exact linked text and no startup/relocation')
 dyn=sct['.dynsym'];strings=sct['.dynstr'];nstr=linked[strings[4]:strings[4]+strings[5]];sy={}
 for i in range(dyn[4],dyn[4]+dyn[5],24):
  n,info,other,si,val,size=struct.unpack_from('<IBBHQQ',linked,i)
  if not n:continue
  name=nstr[n:nstr.index(b'\0',n)].decode();need(si!=0 and info&15==2 and size>0 and t[3]<=val<val+size<=t[3]+t[5],'exact function symbol');sy[name]=(val,size)
 need(set(sy)==set(EXPORTS),'exact dynamic symbols')
 return {'obj_bytes':len(obj),'obj_sha256':sha(obj),'linked_bytes':len(linked),'linked_sha256':sha(linked),'text_bytes':len(text),'text_sha256':sha(text),'linker_sha256':ld_sha,'compiler_sha256':compiler_sha,'imports':0,'relocations':0},linked,text,t[3],sy

def main():
 r=Path(sys.argv[1]).resolve(strict=True);head=sys.argv[2];tree=sys.argv[3];contract=sys.argv[4];mode=sys.argv[5];repo=r/'checkout';out=r/'balanced-resource-comparison';sys.path.insert(0,str(repo))
 from generate_balanced import source
 from check_balanced import shape
 from tools.build_hia_json_preflight import admit_cold_build,current_sources
 from tools.qualify_hia_selfhost import invoke
 from tools.hia_selfhost_process_owner import run_owned
 from hepta.hia_program_selfhost import _sealed_executable
 from hepta.native_mapping_identity import verify_loaded_symbols
 cold=(r/'cold.json').read_bytes();c=json.loads(cold);np=Path(c['nested_report']).resolve(strict=True);nr=np.read_bytes();n=json.loads(nr);compiler=Path(n['generations'][-1]['produced_image']).resolve(strict=True);cr=compiler.read_bytes();members=admit_cold_build(cr,cold)
 need(np.is_relative_to(r/'cold.cold') and compiler.is_relative_to(r/'cold.cold') and sha(nr)==c['nested_report_sha256'] and n['status']=='SELF_HOSTED_FIXED_CORE_PASS' and len(n['checks'])>=5149 and all(v is True for v in n['checks'].values()) and n['source_manifest']==members and c['qualification_wall_limit_seconds']==180 and c['cleanup_wall_limit_seconds']==3 and sha((repo/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())==contract,'fresh exact current full cold receipt')
 descriptor_path=repo/'docs/HIA_SELECTED_MACHINE_PLAN_SOURCE_PROFILES.json';desc=descriptor_path.read_bytes();inc=repo/'experiments/hia_selected_plan_native_resource_20261224/selected_plan_native_resource_segmented.hepta';incumbent=inc.read_bytes();need(sha(desc)==DESC and sha(incumbent)==PINS['incumbent'],'exact source-owned resource data and incumbent')
 candidates={'incumbent':incumbent,**{f'balanced{x}':source(desc,x) for x in (16,8,4)}};need(all(sha(v)==PINS[k] for k,v in candidates.items()),'exact previously structurally verified variant source bytes')
 if mode=='child':
  d=out/'candidate';d.mkdir(mode=0o700);observations={};linked={};words=[int.from_bytes(desc[i:i+8].ljust(8,b'\0'),'little') for i in range(0,len(desc),8)]
  for label,src in candidates.items():
   core,expected,source_proof=shape(src,desc);need(words==expected,'independent source equivalence');(d/(label+'.hepta')).write_bytes(src)
   rec,output=invoke(d,label,compiler,src);need(rec['status']=='returned' and rec['source_unchanged'] and rec['artifact_sha256']==sha(cr) and rec['forbidden_compiler_modules_loaded']==[] and rec['abi_status']==0,'actual fresh B3 invocation')
   row={'source_proof':source_proof,'native_compile_status':rec['core_u32'],'native_compile_elapsed_ns':rec['native_elapsed_ns'],'native_compile_workspace_header':rec['workspace_header'],'source_unchanged':True,'host_codegen_used':False,'actual_native_calls':0}
   if rec['core_u32'] in (0xffffffff,0xfffffffe):
    need(rec['output_unchanged'], 'atomic native refusal');row['native_refusal']=True
   else:
    size=rec['core_u32'];need(0<size<=len(output) and output[size:]==b'\xa5'*(len(output)-size),'native exact output/tail');obj=output[:size];artifact,*rest=exact_link(d,label,obj,sha(cr));row['artifact']=artifact;row['native_refusal']=False;linked[label]=rest
   observations[label]=row;(d/'progress.json').write_text(json.dumps(observations,sort_keys=True,indent=2)+'\n')
  need('incumbent' in linked,'incumbent actual native acceptance')
  with ExitStack() as stack:
   loaded={};U=ctypes.c_uint64;invalid=[1070,1071,1<<32,1<<63,(1<<64)-1]
   for label,(data,text,va,sy) in linked.items():
    fd,_=_sealed_executable(data);stack.callback(os.close,fd);need(os.pread(fd,len(data)+1,0)==data,'sealed actual bytes')
    lib=ctypes.CDLL('/proc/self/fd/'+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);stack.callback(_ctypes.dlclose,lib._handle);fs={x:getattr(lib,x) for x in EXPORTS};verify_loaded_symbols(fd,fs)
    for k,f in fs.items():f.argtypes=[U] if k==EXPORTS[2] else [];f.restype=U
    base=ctypes.cast(fs[EXPORTS[2]],ctypes.c_void_p).value-sy[EXPORTS[2]][0];need(all(ctypes.cast(fs[k],ctypes.c_void_p).value==base+sy[k][0] for k in fs) and ctypes.string_at(base+va,len(text))==text,'whole exact live text')
    need(fs[EXPORTS[0]]()==len(desc) and fs[EXPORTS[1]]()==len(words),'actual native lengths');got=[fs[EXPORTS[2]](i) for i in range(len(words))];need(got==words and [fs[EXPORTS[2]](i) for i in invalid]==[0]*5,'actual native words/bounds')
    raw=b''.join(x.to_bytes(8,'little') for x in got)[:len(desc)];need(raw==desc,'all resource bytes');observations[label]['actual_native_calls']=len(words)+7;observations[label]['actual_resource_sha256']=sha(raw);loaded[label]=(fs[EXPORTS[2]],fd,data,text,base+va)
   # Same deterministic input sequence, paired rotated arm order, explicit host
   # ctypes elapsed CPU+wall (not isolated processor cycles or universal claim).
   rng=random.Random(816205);rounds=9;count=32768;valid=[rng.randrange(len(words)) for _ in range(count)];mixed=[valid[i] if i%4 else invalid[(i//4)%len(invalid)] for i in range(count)];timing={}
   for workload,indices in [('uniform_valid',valid),('quarter_invalid',mixed)]:
    samples={k:[] for k in loaded};expect=0
    for i in indices:expect^=words[i] if i<len(words) else 0
    for f,*_ in loaded.values():
     for i in indices[:1024]:f(i)
    names=list(loaded)
    for round_idx in range(rounds):
     order=names[round_idx%len(names):]+names[:round_idx%len(names)]
     if round_idx%2:order=list(reversed(order))
     for label in order:
      f=loaded[label][0];v=0;start=time.perf_counter_ns();cpu0=time.process_time_ns()
      for i in indices:v^=f(i)
      cpu=time.process_time_ns()-cpu0;wall=time.perf_counter_ns()-start;need(v==expect,'timed exact output checksum')
      samples[label].append({'round':round_idx,'cpu_ns':cpu,'wall_ns':wall})
    timing[workload]={'calls_per_arm':rounds*count,'calls_per_round':count,'rounds':rounds,'input_sequence_sha256':sha(b''.join(i.to_bytes(8,'little') for i in indices)),'expected_checksum':str(expect),'arm_samples':samples,'summary':{label:{'median_cpu_ns_per_call':statistics.median(x['cpu_ns'] for x in rows)/count,'median_wall_ns_per_call':statistics.median(x['wall_ns'] for x in rows)/count,'paired_cpu_speedup_vs_incumbent':statistics.median(samples['incumbent'][i]['cpu_ns']/rows[i]['cpu_ns'] for i in range(rounds)),'wins_vs_incumbent':sum(samples['incumbent'][i]['cpu_ns']>rows[i]['cpu_ns'] for i in range(rounds))} for label,rows in samples.items()}}
   for label,(f,fd,data,text,address) in loaded.items():need(ctypes.string_at(address,len(text))==text and os.pread(fd,len(data)+1,0)==data,'exact live bytes after all timing')
  need(compiler.read_bytes()==cr and (r/'cold.json').read_bytes()==cold and np.read_bytes()==nr and current_sources()==members and descriptor_path.read_bytes()==desc and inc.read_bytes()==incumbent,'complete source/build custody')
  final={'schema':'hepta.audit.balanced-resource-native-comparison.v1','status':'ACTUAL_NATIVE_BOUNDED_COMPARISON_COMPLETE','source_commit':head,'source_tree':tree,'source_contract_sha256':contract,'cold_report_sha256':sha(cold),'nested_report_sha256':sha(nr),'fresh_B3_sha256':sha(cr),'descriptor_sha256':sha(desc),'observations':observations,'timing':timing,'timing_scope':'paired rotating host ctypes end-to-end CPU and wall nanoseconds, actual native target calls; not isolated instruction cycles','production_activated':False,'installed_resource':False,'all_machine_refinement_proved_for_alternates':False}
  (d/'report.json').write_text(json.dumps(final,sort_keys=True,indent=2)+'\n')
 else:
  # Fresh resources immediately before owner; same original qualification and cleanup windows.
  def git(*args):return subprocess.run(['/usr/bin/git','-C',str(repo),*args],capture_output=True,check=True,timeout=20,env={'PATH':'/usr/bin:/bin','GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null','GIT_LFS_SKIP_SMUDGE':'1','LANG':'C.UTF-8'}).stdout
  need(git('rev-parse','HEAD','HEAD^{tree}').decode().splitlines()==[head,tree] and not git('status','--porcelain=v1','--untracked-files=all'),'exact frozen checkout')
  m=int(next(z.split()[1] for z in Path('/proc/meminfo').read_text().splitlines() if z.startswith('MemAvailable:')))*1024;cg=next(z.split(':',2)[2] for z in Path('/proc/self/cgroup').read_text().splitlines() if z.startswith('0::'));group=Path('/sys/fs/cgroup')/cg.lstrip('/');cur=int((group/'memory.current').read_text());max_mem=(group/'memory.max').read_text().strip();cpu=(group/'cpu.max').read_text().split();res={'memory_available_bytes':m,'disk_available_bytes':shutil.disk_usage(r).free,'load':os.getloadavg()[0],'cgroup_current_bytes':cur,'cgroup_memory_max':max_mem,'cgroup_cpu_max':cpu};need(platform.machine()=='x86_64' and sys.version_info[:3]==(3,14,4) and m>=12*1024**3 and res['disk_available_bytes']>=30*1024**3 and res['load']<=24 and cur<=3*1024**3 and max_mem!='max' and int(max_mem)<=4*1024**3 and cpu[0]!='max' and int(cpu[0])<=4*int(cpu[1]),('original physical resource bound',res))
  out.mkdir(mode=0o700);tmp=out/'tmp';tmp.mkdir(mode=0o700);(out/'preflight.json').write_text(json.dumps(res,sort_keys=True)+'\n');env={'PATH':'/usr/bin:/bin','HOME':str(tmp),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONDONTWRITEBYTECODE':'1'}
  command=[sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),str(r),head,tree,contract,'child'];owner=run_owned(command,cwd=out,env=env,stdout_path=out/'stdout.log',stderr_path=out/'stderr.log',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
  need(owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and owner['exit_observed_before_deadline'] is True and owner['cleanup']['complete'] is True and owner['cleanup']['observed_echild'] is True and owner['timed_out'] is False,'bounded actual owner failed; preserve evidence')
  report=(out/'candidate/report.json').read_bytes();x=json.loads(report);need(x['status']=='ACTUAL_NATIVE_BOUNDED_COMPARISON_COMPLETE' and current_sources()==members,'fresh complete native report')
  print(json.dumps({'status':x['status'],'report_sha256':sha(report),'source_commit':head,'accepted':{k:v['actual_native_calls'] for k,v in x['observations'].items()},'timing':{k:v['summary'] for k,v in x['timing'].items()},'owner_status':owner['status'],'owner_cleanup_ns':owner['cleanup']['elapsed_ns'],'resources':res},sort_keys=True))
if __name__=='__main__':
 # Isolated Python scripts do not receive their own parent on sys.path.
 sys.path.insert(0,str(Path(__file__).resolve().parent))
 main()
