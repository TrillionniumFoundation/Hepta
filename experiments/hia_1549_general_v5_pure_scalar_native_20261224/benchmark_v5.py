"""Same exact #1549 current B3/native comparison objects and corpus; fresh physical timings."""
import hashlib,json,os,platform,statistics,struct,subprocess,sys,shutil
from pathlib import Path
H="50fa70272c8f5528172b644b21d3d5630890e451";T="7525e5bbc2edd81efe5c127950244954aa06df04";C="f2c57e3149d2b5f034aa798ef83269e48df419b3bb646ab551e773bae8c88091"
COLD="60d00fe3b1fcdd3a86fffd976d6062617a648fb2209bd7864850e8e4a8c88395";NESTED="26126624185158cf0e9ae6b0c5f209640dab0d69abf1e0c631e58f4662fa7226";B3="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
NAMES=("sum_8","edge_swap")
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
def exact_artifact(obj,so,exports,ld,source,label,q):
 from hepta.object_symbols import inspect_object_symbols
 from hepta.hia_agent_assembly import assemble_program
 from hepta.hia_program_native import build_program_machine
 raw=obj.read_bytes();s=inspect_object_symbols(raw,'ELF64',62);need(s['defined']==frozenset(exports) and s['undefined']==frozenset(('abort',)),'exact existing direct object export and abort import')
 c=assemble_program((source/'v5.hepta').read_bytes());need(c.sha256==q['projected_core_sha256'],'exact canonical source')
 plan=None if label=='direct_default' else json.loads((source/(label+'.plan.json')).read_bytes());cmd=[]
 r=build_program_machine(c,so,kind='shared',linker=str(ld),machine_plan=plan,command_log=cmd)
 need(r['ok'] and r['object_sha256']==sha(raw) and r['machine_plan_sha256']==q['rows'][label]['machine_plan_sha256'] and r['machine_text_sha256']==q['rows'][label]['machine_text_sha256'] and r['claims']['external_linker_used'] and not r['claims']['fallback_used'] and r['toolchain']['role']=='link_generated_object_only','normal exact same-source Direct shared linker')
 need(r['binary_inventory']['unresolved_imports']==['abort'] and set(r['binary_inventory']['dynamic_exports'])==set(exports),'exact linked ordinary scalar ABI')
 linked=so.read_bytes();o=sections(raw);l=sections(linked);ot=o['.text'];lt=l['.text'];text=raw[ot[4]:ot[4]+ot[5]];linkedtext=linked[lt[4]:lt[4]+lt[5]]
 need(len(text)==len(linkedtext),'complete exact linked text extent')
 def symbols(data,ss,st):
  names=data[st[4]:st[4]+st[5]];out=[]
  for i in range(ss[4],ss[4]+ss[5],24):
   n,info,other,si,v,z=struct.unpack_from('<IBBHQQ',data,i);out.append((names[n:names.index(b'\0',n)].decode(),v,si))
  return out
 syms=symbols(raw,o['.symtab'],o['.strtab']);dyn=symbols(linked,l['.dynsym'],l['.dynstr'])
 plt=l['.plt'];rp=l['.rela.plt'];need(plt[5]==32 and rp[5]==24,'one abort PLT entry')
 off,info,add=struct.unpack_from('<QQq',linked,rp[4]);need(info&0xffffffff==7 and dyn[info>>32][0]=='abort' and add==0,'sole dynamic abort relocation')
 pl=linked[plt[4]+16:plt[4]+32];need(pl[:2]==b'\xff\x25' and plt[3]+16+6+struct.unpack_from('<i',pl,2)[0]==off,'abort PLT targets exact relocation slot')
 rel=o['.rela.text'];need(rel[5]==96,'exact four text relocations');expect=bytearray(text);rows=[]
 for i in range(rel[4],rel[4]+rel[5],24):
  at,info,add=struct.unpack_from('<QQq',raw,i);name,v,si=syms[info>>32];need(info&0xffffffff==4 and add==-4 and text[at-1]==0xe8 and text[at:at+4]==bytes(4),'exact reviewed call relocation')
  if si==0:need(name=='abort','sole abort import');target=plt[3]+16
  else:need(name in ('__hia_native_fn_0','__hia_native_fn_1'),'local function only');target=lt[3]+v
  displacement=target+add-(lt[3]+at);expect[at:at+4]=struct.pack('<i',displacement)
  rows.append({'offset_within_text':at,'symbol':name,'type':'R_X86_64_PLT32','resolved_displacement':displacement})
 need(bytes(expect)==linkedtext and sorted(r['symbol'] for r in rows)==['__hia_native_fn_0','__hia_native_fn_1','abort','abort'],'all effective native text bytes match independent relocations')
 return {'object_sha256':sha(raw),'object_bytes':len(raw),'text_sha256':sha(text),'text_bytes':len(text),'linked_text_sha256':sha(linkedtext),'linked_sha256':sha(linked),'linked_bytes':len(linked),'four_relocations_independently_replayed':rows,'sole_dynamic_import':'abort','existing_unmodified_direct_linker_used':True}
def main():
 root=Path(sys.argv[1]).resolve(strict=True);mode=sys.argv[2];repo=root/'checkout';sys.path.insert(0,str(repo))
 from tools.build_hia_json_preflight import admit_cold_build,current_sources
 from tools.hia_selfhost_process_owner import run_owned
 source=root/'v5-scalar-inputs';old=root/'pure-arithmetic-native-comparison'/'candidate';out=root/'v5-scalar-comparison';prior=json.loads((source/'prior-pins.json').read_bytes());q=json.loads((source/'qualification.json').read_bytes())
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
  for k,exp in [(k,NAMES) for k in ('direct_default','v5_caller','v5_wide')]:
   raw=(source/(k+'.o')).read_bytes();need(sha(raw)==q['rows'][k]['object_sha256'],'independently proof-gated exact selected object')
   (d/(k+'.o')).write_bytes(raw);a[k]=exact_artifact(d/(k+'.o'),d/(k+'.so'),exp,ld,source,k,q)
   need(a[k]['object_sha256']==q['rows'][k]['object_sha256'] and a[k]['text_sha256']==q['rows'][k]['machine_text_sha256'],'exact independent text')
  inputs=d/'inputs';inputs.mkdir()
  for k in NAMES:
   p=old/'inputs'/(k+'.bin');need(filehash(p)==prior['corpus'][k]['input_sha256'],'exact same old corpus');shutil.copyfile(p,inputs/p.name);need(filehash(inputs/p.name)==prior['corpus'][k]['input_sha256'],'same corpus copy')
  subprocess.run([str(g),*prior['reference_toolchains']['driver_flags'],str(source/'driver.cpp'),'-ldl','-o',str(d/'driver')],check=True,timeout=25,capture_output=True)
  p=subprocess.run([str(d/'driver'),*[str(d/(k+'.so')) for k in ('hia','cpp','rust','direct_default','v5_caller','v5_wide')],str(inputs)],check=True,timeout=90,capture_output=True)
  need(not p.stderr,'native driver stderr');(d/'actual-native-driver.stdout').write_bytes(p.stdout);obs=json.loads(p.stdout)
  need(obs['correctness_calls']==12*4096 and obs['rounds']==11 and obs['calls_per_round']==33*4096 and len(obs['observations'])==12*11,'actual comparison coverage')
  summary={}
  for k in NAMES:
   gr={e:[z for z in obs['observations'] if z['fixture']==k and z['engine']==e] for e in ('hia','cpp','rust','direct_default','v5_caller','v5_wide')}
   for e,rr in gr.items():need(len(rr)==11 and all(z['round']==i and z['checksum']==prior['corpus'][k]['expected_full_u64_checksum'] for i,z in enumerate(rr)),'all exact comparison rounds')
   s={e:{'median_cpu_ns_per_call':statistics.median(z['cpu_ns'] for z in rr)/obs['calls_per_round'],'min_cpu_ns_per_call':min(z['cpu_ns'] for z in rr)/obs['calls_per_round'],'max_cpu_ns_per_call':max(z['cpu_ns'] for z in rr)/obs['calls_per_round']} for e,rr in gr.items()}
   for chosen in ('v5_caller','v5_wide'):
    for alt in ('hia','cpp','rust','direct_default'):
     s[chosen+'_vs_'+alt]={'paired_median_speedup':statistics.median(b['cpu_ns']/a0['cpu_ns'] for a0,b in zip(gr[chosen],gr[alt])),'cpu_wins':sum(a0['cpu_ns']<b['cpu_ns'] for a0,b in zip(gr[chosen],gr[alt]))}
   summary[k]=s
  for k,v in a.items():need(filehash(d/(k+'.o'))==v['object_sha256'] and filehash(d/(k+'.so'))==v['linked_sha256'],'unchanged physical artifacts')
  need(current_sources()==members and filehash(compiler)==B3 and filehash(root/'cold.json')==COLD and filehash(np)==NESTED,'same source and original compiler custody')
  report={'status':'ACTUAL_GENERAL_DIRECT_V5_VS_MATCHING_CURRENT_B3_CPP_RUST_NATIVE_COMPARISON','source_commit':H,'source_tree':T,'source_contract_sha256':C,'cold_report_sha256':COLD,'nested_report_sha256':NESTED,'B3_sha256':B3,'prior_exact_comparison_report_sha256':prior['prior_report_sha256'],'qualification_sha256':filehash(source/'qualification.json'),'artifacts':a,'corpus':prior['corpus'],'driver_sha256':filehash(d/'driver'),'driver_source_sha256':filehash(source/'driver.cpp'),'correctness_calls':obs['correctness_calls'],'timed_calls':len(obs['observations'])*obs['calls_per_round'],'timing_observations':obs,'summary':summary,'plan_strategy':'caller-only and wider checked register assignments; both retained','same_prior_native_objects_and_inputs_fresh_timings':True,'selected_candidate_host_direct_not_B3':True,'production_activated':False,'whole_language_proved':False}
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
