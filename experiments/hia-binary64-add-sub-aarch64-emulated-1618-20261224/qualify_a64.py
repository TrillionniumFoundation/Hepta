#!/usr/bin/env python3
"""Actual exact #1618 add/sub AArch64 object code run by capped Debian QEMU user mode."""
import argparse,collections,gzip,hashlib,io,json,os,resource,selectors,shutil,struct,subprocess,sys,zipfile
from pathlib import Path
CORE='50fa70272c8f5528172b644b21d3d5630890e451';FULL='28a9dccc03e08b52e19c42bedc703e229663528f';TREE='c5a2bb7c21e8d523974e17dd1ed25e6d76376f1b';PREFIX='experiments/hia-binary64-add-sub-bits-1549-20261224/'
OBJ_SHA='ef81cbb64d8a5b9bdcb58e0b5d42e43b481fb24a9c661e5a0b85058e0341464d'
QEMU_SHA='73cc2584f119f9e74c85c0a8549dbb6fd104ae3897a06a7500797f9e5b4d0943'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def require(ok,why):
    if not ok:raise ValueError(why)
def wire(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def git(r,*a):return subprocess.check_output(['git','-C',str(r),*a])
class ELF:
    def __init__(self,b,kind):
        self.b=b;require(b[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<HH',b,16)==(kind,183),'ELF64 ARM64 type mismatch');shoff=struct.unpack_from('<Q',b,40)[0];ss,num,names=struct.unpack_from('<HHH',b,58);require(ss==64 and 0<names<num<4096 and shoff+ss*num<=len(b),'ELF section table extent');self.secs=[struct.unpack_from('<II4QII2Q',b,shoff+i*ss) for i in range(num)];st=self.data(self.secs[names]);self.by={self.string(st,s[0]):s for s in self.secs};sym=self.by['.symtab'];names=self.data(self.secs[sym[6]]);require(sym[9]==24 and sym[5]%24==0,'symtab extent');self.syms=[(self.string(names,n),info,sh,val,size) for n,info,vis,sh,val,size in struct.iter_unpack('<IBBHQQ',self.data(sym))];self.defs={n:(val,size,sh) for n,info,sh,val,size in self.syms if sh and info&15==2 and size}
    @staticmethod
    def string(b,n):
        require(0<=n<len(b),'string offset');end=b.find(b'\0',n);require(end>=n,'unterminated string');return b[n:end].decode()
    def data(self,s):
        require(s[4]+s[5]<=len(self.b),'section extends outside ELF');return self.b[s[4]:s[4]+s[5]]
    def file_at(self,addr,n):
        valid=[s[4]+addr-s[3] for s in self.secs if s[3]<=addr and addr+n<=s[3]+s[5] and s[1]!=8 and s[2]&2]
        require(len(valid)==1,'linked text file extent ambiguous');return valid[0]
def bind(objbytes,exebytes):
    obj=ELF(objbytes,1);exe=ELF(exebytes,2);text=obj.data(obj.by['.text']);require(len(text)%4==0 and pin(objbytes)['sha256']==OBJ_SHA,'exact actual original object required');anchor='binary64_add_bits';symoff=obj.defs[anchor][0];base=exe.defs[anchor][0]-symoff;file_off=exe.file_at(base,len(text));linked=exe.b[file_off:file_off+len(text)];require(all(n in exe.defs and exe.defs[n][0]-base==val and exe.defs[n][1]==size for n,(val,size,_) in obj.defs.items()),'linked exact original local/public function spans differ')
    a=bytearray(linked);rels=list(struct.iter_unpack('<QQq',obj.data(obj.by['.rela.text'])));internal=external=0;seen=set();records=[]
    for off,info,add in rels:
        require(info&0xffffffff==283 and add==0 and 0<=off<len(text)-3 and off%4==0 and off not in seen and text[off:off+4]==bytes([0,0,0,0x94]),'unexpected original CALL26 relocation');seen.add(off);require(info>>32<len(obj.syms),'original symbol index out of range');n=obj.syms[info>>32][0];word=struct.unpack_from('<I',linked,off)[0];require(word>>26==37,'linked CALL26 not BL');imm=word&0x3ffffff
        if imm&(1<<25):imm-=1<<26
        target=base+off+imm*4;require(n in exe.defs and target==exe.defs[n][0],'linked actual CALL26 target differs '+n)
        if n in obj.defs:internal+=1
        else:require(n=='abort','unexpected external function');external+=1
        a[off:off+4]=text[off:off+4];records.append({'offset':off,'symbol':n,'linked_target':target,'actual_imm26':imm})
    require(bytes(a)==text and internal+external==len(rels),'linked nonrelocation bytes differ');phoff=struct.unpack_from('<Q',exe.b,32)[0];ps,pn=struct.unpack_from('<HH',exe.b,54);require(ps==56 and phoff+ps*pn<=len(exe.b),'program table extent');ph=[struct.unpack_from('<II6Q',exe.b,phoff+i*ps) for i in range(pn)];require(not any(t==1 and flags&3==3 for t,flags,*_ in ph) and any(t==0x6474e551 and not flags&1 for t,flags,*_ in ph),'RWX segment or executable stack');return {'object':pin(obj.b),'linked_executable':pin(exe.b),'linked_text':pin(linked),'original_text':pin(text),'linked_text_file_offset':file_off,'linked_text_virtual_base':base,'anchor_symbol_offset':symoff,'all_exact_function_spans':len(obj.defs),'all_nonrelocation_text_bytes_equal':True,'relocation_count':len(rels),'internal_CALL26':internal,'external_abort_CALL26':external,'original_CALL26_records':records,'no_rwx':True,'nonexec_stack':True}
def main():
    p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path,required=True);p.add_argument('--full-experiment',type=Path,required=True);p.add_argument('--reference',type=Path,required=True);p.add_argument('--toolcache',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();core=a.hepta.resolve(strict=True);full=a.full_experiment.resolve(strict=True);ref=a.reference.resolve(strict=True);cache=a.toolcache.resolve(strict=True);out=a.output.absolute();require(out.parent.resolve(strict=True)==out.parent and not out.exists() and not out.is_relative_to(core),'fresh output required');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and not git(core,'status','--short') and git(core,'rev-parse',FULL+'^{tree}').decode().strip()==TREE,'exact clean #1549 and immutable #1618 evidence required');require(shutil.disk_usage(out.parent).free>=int(3.5*(1<<30)),'disk headroom below 3.5 GiB')
    source=(full/'binary64_add_sub.hepta').read_bytes();require(source==git(core,'show',FULL+':'+PREFIX+'binary64_add_sub.hepta'),'exact published source differs');prior_raw=gzip.decompress(git(core,'show',FULL+':'+PREFIX+'ACTUAL_ADD_SUB_REPORT.json.gz'));prior=json.loads(prior_raw);require(pin(prior_raw)['sha256']=='6b58911367e3fd4fbe0888041c2146f99382d2c9c6c97031ec4647eb7987225a' and pin(ref.read_bytes())==prior['actual_rust_reference_binary'],'exact prior actual original reference executable differs')
    helper=full/'qualify_add_sub.py';require(helper.read_bytes()==git(core,'show',FULL+':'+PREFIX+'qualify_add_sub.py'),'exact prior fixture/reference helper differs');sys.path.insert(0,str(full));from qualify_add_sub import datasets,oracle_pair
    sys.path.insert(0,str(core));from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
    from tools.check_hia_agent_schema_sources import _require_source_scope
    _require_source_scope();checked=assemble_program(source);require(pin(checked.canonical_bytes)==prior['verified_core'],'exact verified full Core differs');arm=emit_program_aarch64_direct(checked);require(pin(arm.object_bytes)==prior['actual_A64_object_only_not_executed'] and pin(arm.object_bytes)['sha256']==OBJ_SHA,'actual stock replay object mismatch')
    archive=git(core,'show',FULL+':'+PREFIX+'MACHINE_ARTIFACTS.zip')
    with zipfile.ZipFile(io.BytesIO(archive)) as z:require(z.read('binary64_add_sub.aarch64.o')==arm.object_bytes,'actual prior archive A64 object differs')
    vals=[x for _,v in datasets() for x in v];input_bytes=b''.join(struct.pack('<QQ',*pair) for pair in vals);require(pin(input_bytes)==prior['actual_rust_reference_input'],'exact original Rust input differs');observed=subprocess.run([str(ref)],input=input_bytes,capture_output=True,timeout=60);require(observed.returncode==0 and pin(observed.stdout)==prior['actual_rust_reference_output'],'exact original Rust reference rerun differs');original=list(struct.iter_unpack('<QQ',observed.stdout));require(original==[oracle_pair(*p) for p in vals],'independent integer reference differs');trace={'input':pin(input_bytes),'actual_Rust_reference_output':pin(observed.stdout)};rows=b''.join(struct.pack('<4Q',*pair,*r) for pair,r in zip(vals,original));require(pin(rows)==prior['actual_native_rows'] and len(vals)==285036,'exact original x64 and Rust comparison dataset differs')
    out.mkdir(mode=0o700);obj=out/'full.aarch64.o';obj.write_bytes(arm.object_bytes);fixture=out/'fixtures.bin';fixture.write_bytes(b'HIA64ADD'+struct.pack('<Q',len(vals))+rows)
    root=cache/'root';usr=root/'usr';cross=usr/'aarch64-linux-gnu';lib=cross/'lib';gcc=usr/'bin/aarch64-linux-gnu-gcc-14';ld=usr/'bin/aarch64-linux-gnu-ld.bfd';qemu=usr/'bin/qemu-aarch64';pins={gcc:'fb743ca27a77466c91da66047eec879a615993feaabd860aaf3750e7b222b131',ld:'bdb57a3334f460af5921b65de134f128642325a2087ff716dafd0adbfcc0778a',lib/'libc.a':'804402064b0766d3e379796ab1539081267fab63673f3585c21427a67867c812',usr/'lib/gcc-cross/aarch64-linux-gnu/14/libgcc.a':'60dbf748e1c310aa50300a33f30bf4ee070061071aee74a52cf115a7b8765e50',qemu:QEMU_SHA};require(all(pin(p.read_bytes())['sha256']==v for p,v in pins.items()),'exact authorized prior official toolchain pins differ')
    packages=json.loads((cache/'package-identities.json').read_bytes())
    for n,d in packages.items():
        file=cache/'downloads'/Path(d['Filename']).name;require(file.stat().st_size==int(d['Size']) and pin(file.read_bytes())['sha256']==d['SHA256'],'original package payload pin differs '+n)
    observer=Path(__file__).resolve().with_name('observer.c');exe=out/'observer';env=dict(os.environ,LD_LIBRARY_PATH=str(usr/'lib/x86_64-linux-gnu'))
    cmd=[str(gcc),'--sysroot='+str(root),'-B',str(cross/'bin')+'/','-B',str(usr/'lib/gcc-cross/aarch64-linux-gnu/14')+'/','-isystem',str(cross/'include'),'-L',str(lib),'-O2','-static','-Wall','-Wextra','-Werror','-Wl,-z,noexecstack,--no-relax',str(observer),str(obj),'-o',str(exe)]
    build=subprocess.run(cmd,env=env,capture_output=True,timeout=40);require(build.returncode==0 and not build.stdout and not build.stderr,'actual static observer compile/link failed '+build.stderr.decode(errors='replace')[-400:]);binding=bind(obj.read_bytes(),exe.read_bytes());require(binding['original_text']==prior['actual_A64_structure']['text'],'actual linked object text pin differs')
    # Independently reject a changed nonrelocation byte and changed CALL26
    # immediate; neither changed executable is written or run.
    negatives=[]
    for label,offset in [('wrong_nonrelocation_byte',binding['linked_text_file_offset']),('wrong_CALL26_target',binding['linked_text_file_offset']+binding['original_CALL26_records'][0]['offset'])]:
        mutated=bytearray(exe.read_bytes());mutated[offset]^=1
        try:bind(obj.read_bytes(),bytes(mutated))
        except ValueError as e:negatives.append({'case':label,'actual_refusal':str(e),'mutated_guest_executed':False})
        else:raise ValueError('actual A64 linkage mutation unexpectedly accepted')
    caps=[(resource.RLIMIT_CPU,30,'Max cpu time'),(resource.RLIMIT_AS,256<<20,'Max address space'),(resource.RLIMIT_STACK,8<<20,'Max stack size'),(resource.RLIMIT_FSIZE,16<<20,'Max file size'),(resource.RLIMIT_NOFILE,32,'Max open files'),(resource.RLIMIT_CORE,0,'Max core file size')]
    def setup():
        for k,n,_ in caps:resource.setrlimit(k,(n,n))
    def check_host(pid):
        lines=Path(f'/proc/{pid}/limits').read_text().splitlines();res={}
        for _,n,name in caps:
            row=next(x for x in lines if x.startswith(name));tail=row[len(name):].split();require(tail[0]==tail[1]==str(n),'actual host cap mismatch '+name);res[name]=[int(tail[0]),int(tail[1])]
        return res
    run=[str(qemu),'-cpu','max',str(exe),str(fixture),str(binding['linked_text_file_offset']),str(binding['linked_text']['bytes']),str(binding['anchor_symbol_offset'])];env={k:v for k,v in os.environ.items() if not k.startswith(('QEMU_','LD_'))};proc=subprocess.Popen(run,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=env,preexec_fn=setup)
    try:
        selector=selectors.DefaultSelector();selector.register(proc.stdout,selectors.EVENT_READ);require(selector.select(20),'guest readiness timeout');ready=proc.stdout.readline();require(ready==b'READY exact guest caps\n','guest did not verify exact caps');actual_caps=check_host(proc.pid);stdout,stderr=proc.communicate(b'Y',timeout=60);require(proc.returncode==0 and not stderr,'actual A64 guest failed '+stderr.decode(errors='replace')[-400:]);expected=b'PASS rows=285036 native_calls=570072 full_loaded_text_equal=1\n';require(stdout==expected,'actual emulated count differs')
    finally:
        if proc.poll() is None:proc.kill();proc.wait(timeout=5)
    require(pin(exe.read_bytes())==binding['linked_executable'] and pin(obj.read_bytes())==binding['object'],'actual guest input images changed');_require_source_scope();require(not git(core,'status','--short'),'source changed')
    report={'schema':'hepta.audit.binary64-add-sub-linux-aarch64-emulated-1618.v1','status':'ACTUAL_EXACT_A64_GUEST_ADD_SUB_RUST_DIFFERENTIAL_PASS','exact_hepta_source':CORE,'exact_full_evidence_commit':FULL,'exact_full_evidence_tree':TREE,'actual_source':pin(source),'actual_verified_core':pin(checked.canonical_bytes),'actual_prior_full_report':pin(prior_raw),'exact_prior_A64_object_reemitted_and_archive_equal':True,'exact_prior_Rust_reference_trace':trace,'exact_prior_x64_and_Rust_packed_rows':pin(rows),'actual_fixture':pin(fixture.read_bytes()),'actual_emulated_A64_rows':285036,'actual_emulated_A64_scalar_calls':570072,'actual_static_link_binding':binding,'actual_link_binding_negative_controls':negatives,'actual_host_and_guest_caps':actual_caps,'actual_guest_stdout':(ready+stdout).decode(),'actual_guest_stderr_bytes':len(stderr),'actual_guest_exit':proc.returncode,'actual_compiler_tool_pins':{str(p.relative_to(root)):v for p,v in pins.items()},'actual_existing_verified_toolchain_package_pins':{k:v['SHA256'] for k,v in packages.items()},'observer_source':pin(observer.read_bytes()),'actual_QEMU_version':subprocess.check_output([str(qemu),'--version']).decode().splitlines()[0],'actual_host_ISA':'x86_64','actual_guest_ISA':'Linux AArch64 under QEMU user mode','physical_device_execution':False,'installed_runtime_route':False,'production_or_owner_execution':False,'universal_backend_refinement_proved':False}
    raw=wire(report);(out/'ACTUAL_A64_EMULATED.json').write_bytes(raw);print(json.dumps({k:v for k,v in report.items() if k!='actual_static_link_binding'},sort_keys=True),flush=True)
if __name__=='__main__':main()
