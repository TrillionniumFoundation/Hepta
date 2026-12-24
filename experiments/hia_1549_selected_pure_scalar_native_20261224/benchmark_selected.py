"""Same exact #1549 current B3/native comparison objects and corpus; fresh physical timings."""
import hashlib,json,os,platform,statistics,struct,subprocess,sys,shutil
from pathlib import Path
H="50fa70272c8f5528172b644b21d3d5630890e451";T="7525e5bbc2edd81efe5c127950244954aa06df04";C="f2c57e3149d2b5f034aa798ef83269e48df419b3bb646ab551e773bae8c88091"
COLD="60d00fe3b1fcdd3a86fffd976d6062617a648fb2209bd7864850e8e4a8c88395";NESTED="26126624185158cf0e9ae6b0c5f209640dab0d69abf1e0c631e58f4662fa7226";B3="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
NAMES=("sum_2","affine17","branch_mix")
def sha(b):return hashlib.sha256(b).hexdigest()
def dump(path,o):path.write_text(json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False))
def filehash(p):return sha(p.read_bytes())
def need(x,m):
 if not x:raise ValueError(m)
def sections(raw):
 shoff=struct.unpack_from('<Q',raw,40)[0];size,num,stridx=struct.unpack_from('<HHH',raw,58);need(size==64 and 0<stridx<num,'ELF sections')
 rows=[struct.unpack_from('<IIQQQQIIQQ',raw,shoff+x*size) for x in range(num)]
 ss=rows[stridx];names=raw[ss[4]:ss[4]+ss[5]]
 return {names[r[0]:names.index(b'\0',r[0])].decode():r for r in rows}
def exact_artifact(obj,so,exports,ld):
 from hepta.object_symbols import inspect_object_symbols
 raw=obj.read_bytes();s=inspect_object_symbols(raw,'ELF64',62);need(s['defined']==frozenset(exports) and not s['undefined'],'exact exported object')
 subprocess.run([str(ld),'-shared','--no-undefined','-z','noexecstack','-o',str(so),str(obj)],check=True,timeout=25,capture_output=True)
 linked=so.read_bytes();o=sections(raw);l=sections(linked);ot=o['.text'];lt=l['.text'];text=raw[ot[4]:ot[4]+ot[5]];need(text==linked[lt[4]:lt[4]+lt[5]],'no linked text change')
 need(not any(s[1] in (4,9) and s[5] for s in l.values()) and not any(k in l for k in ('.init','.fini','.init_array','.fini_array','.preinit_array')),'closed selected shared file')
 return {'object_sha256':sha(raw),'object_bytes':len(raw),'text_sha256':sha(text),'text_bytes':len(text),'linked_sha256':sha(linked),'linked_bytes':len(linked),'no_text_change':True}
def main():
 root=Path(sys.argv[1]).resolve(strict=True);mode=sys.argv[2];repo=root/'checkout';sys.path.insert(0,str(repo))
 from tools.build_hia_json_preflight import admit_cold_build,current_sources
 from tools.hia_selfhost_process_owner import run_owned
 source=root/'selected-scalar-inputs';old=root/'pure-arithmetic-native-comparison'/'candidate';out=root/'selected-scalar-comparison';prior=json.loads((source/'prior-pins.json').read_bytes());q=json.loads((source/'qualification.json').read_bytes())
 tc=json.loads((root/'pure-arithmetic-benchmark-inputs/toolchains.json').read_bytes());g=Path(tc['gxx']);ld=Path('/usr/bin/ld').resolve(strict=True)
 need(filehash(g)==prior['reference_toolchains']['cpp_executable_sha256'] and filehash(ld)==prior['reference_toolchains']['linker_sha256'],'same toolchain')
 cold=(root/'cold.json').read_bytes();c=json.loads(cold);np=Path(c['nested_report']).resolve(strict=True);nr=np.read_bytes();n=json.loads(nr);compiler=Path(n['generations'][-1]['produced_image']).resolve(strict=True)
 need(sha(cold)==COLD and sha(nr)==NESTED and filehash(compiler)==B3 and np.is_relative_to(root/'cold.cold') and compiler.is_relative_to(root/'cold.cold') and n['status']=='SELF_HOSTED_FIXED_CORE_PASS' and all(x is True for x in n['checks'].values()) and len(n['checks'])>=5149 and len(c['checks'])==11 and all(x is True for x in c['checks'].values()) and c['qualification_wall_limit_seconds']==180 and c['cleanup_wall_limit_seconds']==3 and filehash(repo/'docs/HIA_SELFHOST_CORE_SUPPORT.json')==C,'exact current cold source and native B3')
 members=admit_cold_build(compiler.read_bytes(),cold);need(members==n['source_manifest'],'exact matching source')
 if mode=='child':
  d=out/'candidate';d.mkdir(mode=0o700);a={}
  for k,v in prior['artifacts'].items():
   for ext,field in [('.o','object_sha256'),('.so','linked_sha256')]:
    need(filehash(old/(k+ext))==v[field],'original actual comparator changed')
    shutil.copyfile(old/(k+ext),d/(k+ext))
    need(filehash(d/(k+ext))==v[field],'exact comparator copy')
   a[k]=v
  for k,exp in [('affine',('sum_2','affine17')),('cmov',('branch_mix',)),('branch',('branch_mix',))]:
   raw=(source/(k+'.o')).read_bytes();need(sha(raw)==q['rows'][k]['object_sha256'],'independently proof-gated exact selected object')
   (d/(k+'.o')).write_bytes(raw);a[k]=exact_artifact(d/(k+'.o'),d/(k+'.so'),exp,ld)
   need(a[k]['object_sha256']==q['rows'][k]['object_sha256'] and a[k]['text_sha256']==q['rows'][k]['text_sha256'],'exact independent text')
  inputs=d/'inputs';inputs.mkdir()
  for k in NAMES:
   p=old/'inputs'/(k+'.bin');need(filehash(p)==prior['corpus'][k]['input_sha256'],'exact same old corpus');shutil.copyfile(p,inputs/p.name);need(filehash(inputs/p.name)==prior['corpus'][k]['input_sha256'],'same corpus copy')
  subprocess.run([str(g),*prior['reference_toolchains']['driver_flags'],str(source/'driver.cpp'),'-ldl','-o',str(d/'driver')],check=True,timeout=25,capture_output=True)
  p=subprocess.run([str(d/'driver'),*[str(d/(k+'.so')) for k in ('hia','cpp','rust','affine','cmov','branch')],str(inputs)],check=True,timeout=90,capture_output=True)
  need(not p.stderr,'native driver stderr');(d/'actual-native-driver.stdout').write_bytes(p.stdout);obs=json.loads(p.stdout)
  need(obs['correctness_calls']==13*4096 and obs['rounds']==11 and obs['calls_per_round']==33*4096 and len(obs['observations'])==13*11,'actual comparison coverage')
  summary={}
  for k in NAMES:
   gr={e:[z for z in obs['observations'] if z['fixture']==k and z['engine']==e] for e in ('hia','cpp','rust','selected')+(('branch_alternative',) if k=='branch_mix' else ())}
   for e,rr in gr.items():need(len(rr)==11 and all(z['round']==i and z['checksum']==prior['corpus'][k]['expected_full_u64_checksum'] for i,z in enumerate(rr)),'all exact comparison rounds')
   s={e:{'median_cpu_ns_per_call':statistics.median(z['cpu_ns'] for z in rr)/obs['calls_per_round'],'min_cpu_ns_per_call':min(z['cpu_ns'] for z in rr)/obs['calls_per_round'],'max_cpu_ns_per_call':max(z['cpu_ns'] for z in rr)/obs['calls_per_round']} for e,rr in gr.items()}
   for alt in ('hia','cpp','rust')+(('branch_alternative',) if k=='branch_mix' else ()):
    s['selected_vs_'+alt]={'paired_median_speedup':statistics.median(b['cpu_ns']/a0['cpu_ns'] for a0,b in zip(gr['selected'],gr[alt])),'selected_cpu_wins':sum(a0['cpu_ns']<b['cpu_ns'] for a0,b in zip(gr['selected'],gr[alt]))}
   summary[k]=s
  for k,v in a.items():need(filehash(d/(k+'.o'))==v['object_sha256'] and filehash(d/(k+'.so'))==v['linked_sha256'],'unchanged physical artifacts')
  need(current_sources()==members and filehash(compiler)==B3 and filehash(root/'cold.json')==COLD and filehash(np)==NESTED,'same source and original compiler custody')
  report={'status':'ACTUAL_SELECTED_DIRECT_VS_MATCHING_CURRENT_B3_CPP_RUST_NATIVE_COMPARISON','source_commit':H,'source_tree':T,'source_contract_sha256':C,'cold_report_sha256':COLD,'nested_report_sha256':NESTED,'B3_sha256':B3,'prior_exact_comparison_report_sha256':prior['prior_report_sha256'],'qualification_sha256':filehash(source/'qualification.json'),'artifacts':a,'corpus':prior['corpus'],'driver_sha256':filehash(d/'driver'),'driver_source_sha256':filehash(source/'driver.cpp'),'correctness_calls':obs['correctness_calls'],'timed_calls':len(obs['observations'])*obs['calls_per_round'],'timing_observations':obs,'summary':summary,'selected_branch_strategy':'CMOV selected a priori for mixed fixture; explicit branch alternative retained','same_prior_native_objects_and_inputs_fresh_timings':True,'selected_candidate_host_direct_not_B3':True,'production_activated':False,'whole_language_proved':False}
  dump(d/'report.json',report);return
 def git(*args):return subprocess.run(['/usr/bin/git','-C',str(repo),*args],check=True,capture_output=True,timeout=20).stdout
 need(git('rev-parse','HEAD','HEAD^{tree}').decode().splitlines()==[H,T] and not git('status','--porcelain=v1','--untracked-files=all'),'exact current source')
 m=int(next(z.split()[1] for z in Path('/proc/meminfo').read_text().splitlines() if z.startswith('MemAvailable:')))*1024;cg=next(z.split(':',2)[2] for z in Path('/proc/self/cgroup').read_text().splitlines() if z.startswith('0::'));group=Path('/sys/fs/cgroup')/cg.lstrip('/');cur=int((group/'memory.current').read_text());max_mem=(group/'memory.max').read_text().strip();cpu=(group/'cpu.max').read_text().split();res={'memory_available_bytes':m,'disk_available_bytes':shutil.disk_usage(root).free,'load':os.getloadavg()[0],'cgroup_current_bytes':cur,'cgroup_memory_max':max_mem,'cgroup_cpu_max':cpu}
 need(platform.machine()=='x86_64' and sys.version_info[:3]==(3,14,4) and m>=12*1024**3 and res['disk_available_bytes']>=30*1024**3 and res['load']<=24 and cur<=3*1024**3 and max_mem!='max' and int(max_mem)<=4*1024**3 and cpu[0]!='max' and int(cpu[0])<=4*int(cpu[1]),('original physical gate',res))
 out.mkdir(mode=0o700);tmp=out/'tmp';tmp.mkdir(mode=0o700);dump(out/'launch-preflight.json',res)
 env={'PATH':'/usr/bin:/bin','HOME':str(tmp),'TMPDIR':str(tmp),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','PYTHONDONTWRITEBYTECODE':'1'}
 owner=run_owned([sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),str(root),'child'],cwd=out,env=env,stdout_path=out/'stdout.log',stderr_path=out/'stderr.log',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
 need(owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and owner['exit_observed_before_deadline'] is True and owner['cleanup']['complete'] is True and owner['cleanup']['observed_echild'] is True and owner['timed_out'] is False,'actual bounded process failed; preserve')
 raw=(out/'candidate/report.json').read_bytes();report=json.loads(raw);need(current_sources()==members,'unchanged exact source')
 print(json.dumps({'status':report['status'],'report_sha256':sha(raw),'resources':res,'owner_status':owner['status'],'owner_cleanup_ns':owner['cleanup']['elapsed_ns'],'correctness_calls':report['correctness_calls'],'timed_calls':report['timed_calls'],'summary':report['summary']},sort_keys=True))
if __name__=='__main__':main()
