"""Exact #1749 original planned native source rows through unchanged HIAA64M2."""
if not __debug__:raise SystemExit("qualification requires active assertions")
import gzip,hashlib,json,os,struct,subprocess,sys,shutil,select,time,resource,random,itertools
from pathlib import Path
from custody import source_guard,owner_guard
CORE,D,ROOT,OLD=map(lambda s:Path(s).resolve(),sys.argv[1:5])
identity=source_guard(CORE);assert D.is_dir()
sha=lambda b:hashlib.sha256(b).hexdigest()
here=CORE/'experiments/hia_a64_native_wide_pure_dag_20261224'
prior=CORE/'experiments/hia_arm64_native_named_multiexport_elf_20261224'
from plan import select_source,groups,wire,controls,fixture,exact_object
rows,cases,old=select_source(CORE)
chosen=groups(rows,cases);assert len(chosen)==45
for i,(name,family,al,part) in enumerate(chosen[:30]):
 prior_row=old['actual_native_serialized_object_rows'][i]
 assert name==prior_row['name'] and sha(wire(family,al,part))==prior_row['wire_sha256']
assert sha(wire(*chosen[30][1:]))==old['actual_first_unreleased_process']['wire_sha256']
for k,v in {'observe.c':'ec995f610a0ffcfb15159b2a8cef65daa98e493a01967cc0b60b65f79022f018','abi.S':'06f81b061752809e9937785a05c615eb4c866397c762642cb330c1f933dfe118','verify_link.py':'3587724308e3bc3ffb938093089503857e7107910f9974a7773bde1048cd5bab'}.items():assert sha((here/k).read_bytes())==v
usr=ROOT/'usr';cross=usr/'aarch64-linux-gnu';lib=cross/'lib';gcc=usr/'bin/aarch64-linux-gnu-gcc-14';ld=usr/'bin/aarch64-linux-gnu-ld';qemu=usr/'bin/qemu-aarch64'
observer=OLD/'observer'
pins={gcc:'fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131',ld:'bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a',qemu:'73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943',lib/'libc.so.6':'ce67859ef338d8558a7fd7cff9a1effe5677ff9f7eea90641a2c051c51fab7ac',lib/'ld-linux-aarch64.so.1':'393ca646b316f6cb31dc82dc72becff344bf6491458f98c07036fea73f1db55e',lib/'libc.a':'804402064b0766d3e379796ab1539081267fab63673f3585c21427a67867c812',usr/'lib/gcc-cross/aarch64-linux-gnu/14/libgcc.a':'60dbf748e1c310aa50300a33f30bf4ee070061071aee74a52cf115a7b8765e50',observer:'0ff5e251f21334b80f6371bc9a731bbfdf55e686b1c7b6360e4e75f86566840e'}
assert all(sha(k.read_bytes())==v for k,v in pins.items())
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct,compile_program_aarch64_direct
from hepta.hia_machine_aarch64_elf import write_elf_object
source=(prior/'arm64_named_multiexport.hepta').read_bytes();assert sha(source)=='ef2867ed23c40138330cc57f529192f5af55572f3632643e837efd006dc858b7'
p=assemble_program(source);assert p.sha256=='4a37e01e4571b303b97a455270f169c6152d5ba2de943611307e9b2a1e5fa3c7';owner_guard()
image=emit_program_aarch64_direct(p,foreign_buffer_exports=(('f0',1<<20),));assert image.sha256=='70b72eb9f4aa1667eec538081d0f4ec11f62b0e07be46f1312236049053eb7d4'
obj=D/'lowerer.o';compile_program_aarch64_direct(image,program=p,output=obj)
dso=D/'lowerer.so';vers=D/'exports.map';vers.write_text('{ global: f0; local: *; };\n')
build_env=dict(os.environ,LD_LIBRARY_PATH=str(usr/'lib/x86_64-linux-gnu'))
def run_build(command):
 z=subprocess.run(command,env=build_env,timeout=30,check=True,capture_output=True);assert not z.stdout and not z.stderr
run_build([str(ld),'-shared','-z','defs','-z','noexecstack','-z','relro','-z','now','--version-script',str(vers),'-soname','lowerer.so','-rpath-link',str(lib),str(obj),str(lib/'libc.so.6'),'-o',str(dso)])
assert sha(dso.read_bytes())=='bb91b61a9e621bb1f8a72a4f11ff7fbd408ac5b5d3bbff010d68d57f95263526'
caps=[(resource.RLIMIT_CPU,10,'Max cpu time'),(resource.RLIMIT_AS,256<<20,'Max address space'),(resource.RLIMIT_STACK,8<<20,'Max stack size'),(resource.RLIMIT_FSIZE,16<<20,'Max file size'),(resource.RLIMIT_NOFILE,32,'Max open files'),(resource.RLIMIT_CORE,0,'Max core file size')]
def setup():
 for k,n,_ in caps:resource.setrlimit(k,(n,n))
def execute(command,ready,name):
 assert shutil.disk_usage(D).free>=int(3.5*(1<<30))
 start=time.monotonic();proc=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))},preexec_fn=setup);line=b'';checks=None;released=False
 try:
  while len(line)<len(ready):
   wait=start+5-time.monotonic()
   if wait<=0 or not select.select([proc.stdout],[],[],wait)[0]:break
   b=os.read(proc.stdout.fileno(),1)
   if not b:break
   line+=b
   if not ready.startswith(line):break
  if line==ready:
   lines=Path(f'/proc/{proc.pid}/limits').read_text().splitlines();checks={}
   for _,n,k in caps:
    row=next(x for x in lines if x.startswith(k));tail=row[len(k):].split();assert tail[:2]==[str(n),str(n)];checks[k]=[n,n]
   released=True
  out,err=proc.communicate(b'Y' if released else b'',timeout=max(.1,start+20-time.monotonic()))
 except (subprocess.TimeoutExpired,FileNotFoundError,StopIteration):
  proc.kill();out,err=proc.communicate(timeout=5)
 finally:
  if proc.poll() is None:proc.kill();proc.wait(timeout=5)
 (D/(name+'.stdout')).write_bytes(line+out);(D/(name+'.stderr')).write_bytes(err)
 rec={'host_caps':checks,'terminal_exit':proc.returncode,'actual_ready':line==ready,'released':released,'stdout':(line+out).decode(errors='replace'),'stderr_sha256':sha(err),'stderr':err.decode(errors='replace')}
 (D/(name+'.gate.json')).write_text(json.dumps(rec,sort_keys=True,indent=2)+'\n')
 if proc.returncode!=0 or not released or err:raise SystemExit('terminal first original gate refusal; no retry: '+name+' '+str(rec))
 return out,rec
def invoke(name,data,expect,cap=4104,wcap=8):
 folder=D/name;folder.mkdir();s=folder/'input';o=folder/'output';w=folder/'workspace';s.write_bytes(data)
 command=[str(qemu),'-cpu','max','-L',str(cross),'-E','LD_LIBRARY_PATH=/lib',str(observer),str(dso),str(s),str(o),str(w),str(cap),str(wcap),'90','165',str(lib/'libc.so.6')]
 out,rec=execute(command,b'ORIGINAL_RESOURCE_GATES_READY\n',name);r=json.loads(out);b=o.read_bytes();ws=w.read_bytes();assert len(b)==cap and len(ws)==wcap
 assert r['abi_status']==0 and r['actual_abi_guards'] and r['source_unchanged'] and r['loaded_hia_glibc_before_after'] and r['actual_original_numeric_process_bounds'] and s.read_bytes()==data
 if expect is None:assert r['core_u32']==4294967293 and b==bytes([165])*cap and ws==bytes([90])*wcap
 else:
  wanted=struct.pack('<Q',len(expect))+expect;assert r['core_u32']==0 and b==wanted+b'\xa5'*(cap-len(wanted)) and ws==struct.pack('<Q',len(wanted))
 rec.update(input_sha256=sha(data),output_sha256=sha(b),workspace_sha256=sha(ws),status=r['core_u32'],guest=r,output_cap=cap,workspace_cap=wcap)
 return b[8:8+len(expect)] if expect is not None else None,rec
reports=[]
for i,(name,family,al,part) in enumerate(chosen):
 text=b''.join(q[2] for q in part);defs=[];off=0
 for c,rs,body,*_ in part:defs.append({'name':c['export_name'],'offset':off,'size':len(body),'global':True});off+=len(body)
 ref=write_elf_object(text,defs,[],text_alignment=al)
 obj,rec=invoke('serialize_'+name,wire(family,al,part),ref);meta=exact_object(obj,al,part);(D/(name+'.o')).write_bytes(obj);(D/(name+'.fixture')).write_bytes(fixture(part))
 if i<30:assert meta==old['actual_native_serialized_object_rows'][i]['actual_object'] and rec['output_sha256']==old['actual_native_serialized_object_rows'][i]['output_sha256']
 reports.append({'name':name,'family':family,'alignment':al,'actual_source_names':[c['name'] for c,*_ in part],'actual_export_names':[c['export_name'] for c,*_ in part],'actual_object':meta,'serializer':rec,'fixture_sha256':sha(fixture(part))});print('serialize',name,'PASS',flush=True)
repeats=[]
for name,family,al,part in (chosen[0],chosen[-1],chosen[len(chosen)//2]):
 obj,rec=invoke('repeat_'+name,wire(family,al,part),(D/(name+'.o')).read_bytes());repeats.append({'name':name,'receipt':rec})
refuses=[]
for label,body,cap,wcap in controls():
 _,rec=invoke('refuse_'+label,body,None,cap,wcap);refuses.append({'name':label,'receipt':rec})
for row,(name,family,al,part) in zip(reports,chosen):
 target=D/(name+'.o');exe=D/(name+'.observer');header=D/(name+'.h');fp=D/(name+'.fixture')
 ns=[c['export_name'] for c,*_ in part];header.write_text(''.join('extern uint64_t '+n+'(uint64_t,uint64_t);\n' for n in ns)+'static const leaf_fn funcs[]={'+','.join(ns)+'};\n')
 run_build([str(gcc),'--sysroot='+str(ROOT),'-B',str(cross/'bin')+'/','-B',str(usr/'lib/gcc-cross/aarch64-linux-gnu/14')+'/','-isystem',str(cross/'include'),'-L',str(lib),'-O2','-static','-Wall','-Wextra','-Werror','-Wl,-z,noexecstack,--no-relax','-I'+str(D),f'-DSUBJECT_HEADER="{name}.h"',str(here/'observe.c'),str(here/'abi.S'),str(target),'-o',str(exe)])
 linkfile=D/(name+'.link.json');z=subprocess.run([sys.executable,'-B',str(here/'verify_link.py'),str(target),str(exe),str(linkfile),sha(target.read_bytes()),ns[0]],capture_output=True,check=True,timeout=15);assert not z.stderr
 link=json.loads(linkfile.read_bytes());assert link['relocations']==0 and link['all_exact_function_spans']==len(part)
 count=57*len(part);out,rec=execute([str(qemu),'-cpu','max',str(exe),str(fp),str(link['linked_text_file_offset']),str(link['text_bytes']),str(link['tree_symbol_offset']),str(count)],b'READY exact guest caps\n','target_'+name);assert out==f'PASS rows={count} native_calls={count} full_loaded_text_equal=1 ABI=1\n'.encode()
 row.update(link=link,target=rec,actual_target_calls=count);print('target',name,count,'PASS',flush=True)
assert all(sha(k.read_bytes())==v for k,v in pins.items());assert source_guard(CORE)==identity
(D/'REPORT.json').write_text(json.dumps({'source_identity':identity,'original_M2_source_commit':'e616d484f5731822b462fe8ee5663325d8226461','original_M2_source_blob':'56a0a0f81879626758e81ec34f13c7f56f670d30','original_partial_receipt_sha256':sha((prior/'evidence/partial-readback.json').read_bytes()),'original_partial_first_unreleased':old['actual_first_unreleased_process'],'current_full_structural_parent_proof_rows':len(rows),'source_container_sha256':sha(source),'core_container_sha256':p.sha256,'actual_container_object_sha256':image.sha256,'actual_container_dso_sha256':sha(dso.read_bytes()),'actual_objects':reports,'actual_atomic_refusals':refuses,'actual_repeats':repeats,'actual_target_calls':sum(r['actual_target_calls'] for r in reports),'physical':False,'production':False},sort_keys=True,indent=2)+'\n')
