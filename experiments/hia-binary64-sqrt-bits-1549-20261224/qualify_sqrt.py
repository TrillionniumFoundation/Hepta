#!/usr/bin/env python3
"""Actual finite and canonical-special HIA bitpattern square root, independent Rust+integer oracle."""
import argparse,collections,ctypes,gzip,hashlib,json,math,platform,random,resource,struct,subprocess,sys,zipfile
from pathlib import Path
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04'
S=1<<63;F=(1<<52)-1;INF=0x7ff<<52;NAN=INF|(1<<51);MASK=(1<<64)-1
EXPORTS=('binary64_sqrt_bits',)
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def require(ok,why):
    if not ok:raise ValueError(why)
def wire(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def git(r,*a):return subprocess.check_output(['git','-C',str(r),*a])
def oracle(a):
    mag=a&(S-1)
    if mag>INF or (a&S and mag!=0):return NAN
    if mag==0 or mag==INF:return a
    # Independent exact integer square root at the final binary64 quantum.
    # No input normalization, no 56-bit restoring algorithm or jam.
    e=mag>>52;f=mag&F;m=f if not e else (1<<52)|f;scale=-1074 if not e else e-1075
    top=scale+m.bit_length()-1;power=top//2-52;shift=scale-2*power
    require(shift>=0,'exact nonnegative radicand shift')
    n=m<<shift;q=math.isqrt(n);require(q*q<=n<(q+1)*(q+1),'independent isqrt floor')
    # Compare exact squared distances to the output midpoint. Since 4*n
    # is divisible by four and (2*q+1)^2 is odd, no exact sqrt tie occurs.
    midpoint=(2*q+1)**2
    if 4*n>midpoint or (4*n==midpoint and q&1):q+=1
    if q==1<<53:q>>=1;power+=1
    exponent=power+1075
    require(1<=exponent<=2046 and 1<<52<=q<1<<53,'finite positive sqrt always normal')
    return exponent<<52|q&F
def elf(raw,machine,etype):
    require(len(raw)>=64 and raw[:6]==b'\x7fELF\x02\x01' and struct.unpack_from('<2H',raw,16)==(etype,machine),'ELF header mismatch');sh=struct.unpack_from('<Q',raw,40)[0];ent,num,sti=struct.unpack_from('<3H',raw,58);require(ent==64 and 0<sti<num<4096 and sh+ent*num<=len(raw),'ELF extent');rows=[struct.unpack_from('<IIQQQQIIQQ',raw,sh+i*ent) for i in range(num)]
    def data(i):
        v=rows[i];require(v[4]+v[5]<=len(raw),'ELF data extent');return raw[v[4]:v[4]+v[5]]
    def st(table,off):
        require(0<=off<len(table),'string offset');end=table.find(b'\0',off);require(end>=off,'string terminator');return table[off:end].decode('ascii')
    names=[st(data(sti),v[0]) for v in rows];require(names.count('.text')==1,'unique text required');i=names.index('.text');v=rows[i];require(v[2]&4 and not v[2]&1 and v[5]>0,'nonwritable executable text required');return rows,names,data,st
def inspect_object(raw,machine):
    rows,names,data,st=elf(raw,machine,1);text=data(names.index('.text'));return text,{'ELF_type':'ET_REL','machine':machine,'text':pin(text),'section_count':len(rows),'relocation_section_bytes':sum(v[5] for v in rows if v[1] in (4,9))}
def inspect_symbols(raw):
    rows,names,data,st=elf(raw,62,3);require(names.count('.dynsym')==1,'dynsym missing');sid=names.index('.dynsym');s=rows[sid];require(s[9]==24 and s[5]%24==0 and 0<s[6]<len(rows),'dynsym extent');strings=data(s[6]);symdata=data(sid);out={}
    for off in range(0,len(symdata),24):
        n,info,other,sec,val,size=struct.unpack_from('<IBBHQQ',symdata,off);name=st(strings,n) if n else ''
        if name not in EXPORTS:continue
        require(name not in out and info&15==2 and sec<len(rows) and names[sec]=='.text' and size>0,'bad function symbol');t=rows[sec];require(t[3]<=val and val-t[3]+size<=t[5],'symbol outside text');out[name]=data(sec)[val-t[3]:val-t[3]+size]
    require(set(out)==set(EXPORTS),'exact one loaded public function required');return out
def symbol_table(rows,names,data,st,table):
    sid=names.index(table);s=rows[sid];require(s[9]==24 and s[5]%24==0 and 0<s[6]<len(rows),'symbol table extent');strings=data(s[6]);raw=data(sid);return [{'name':st(strings,n) if n else '', 'info':info,'section':sec,'value':val,'size':size} for n,info,other,sec,val,size in (struct.unpack_from('<IBBHQQ',raw,off) for off in range(0,len(raw),24))]
def bind_linked_text(obj,shared):
    # Bind every linked text byte to exact direct object including explicitly
    # reviewed original PLT32 relocations. Independently decode local targets
    # and the single ordinary libc abort failure-stub PLT/GOT binding.
    orows,onames,odata,ost=elf(obj,62,1);lrows,lnames,ldata,lst=elf(shared,62,3);ot=onames.index('.text');lt=lnames.index('.text');old=odata(ot);linked=ldata(lt);base=lrows[lt][3];require(len(old)==len(linked),'text extent changed by linker')
    osyms=symbol_table(orows,onames,odata,ost,'.symtab');lsyms=symbol_table(lrows,lnames,ldata,lst,'.symtab');dyn=symbol_table(lrows,lnames,ldata,lst,'.dynsym')
    def find(rows,name):
        found=[v for v in rows if v['name']==name];require(len(found)==1,'symbol missing/duplicate '+name);return found[0]
    locals_set={v['name'] for v in osyms if v['name'].startswith('__hia_native_fn_')};require(locals_set and len(locals_set)==len([v for v in osyms if v['name'].startswith('__hia_native_fn_')]),'exact unique original private symbols');
    for name in sorted(locals_set|set(EXPORTS)):
        a,b=find(osyms,name),find(lsyms,name);require(a['section']==ot and b['section']==lt and a['value']==b['value']-base and a['size']==b['size'] and a['size']>0,'actual linked function layout differs '+name)
    pr=lnames.index('.rela.plt');prr=lrows[pr];require(prr[1]==4 and prr[5]==24 and prr[6]==lnames.index('.dynsym') and prr[9]==24,'exact one linked PLT relocation required');got,info,add=struct.unpack('<QQq',ldata(pr));require(info&0xffffffff==7 and add==0 and info>>32<len(dyn) and dyn[info>>32]['name']=='abort' and dyn[info>>32]['section']==0,'unexpected dynamic failure-stub import')
    gi=lnames.index('.got');require(lrows[gi][3]<=got and got+8<=lrows[gi][3]+lrows[gi][5],'PLT GOT target outside linked GOT');pl=lnames.index('.plt');plt=ldata(pl);pb=lrows[pl][3];require(len(plt)==32 and plt[16:18]==b'\xff\x25' and plt[22]==0x68 and plt[27]==0xe9,'unexpected stock x64 PLT encoding');abort_target=pb+16;require(abort_target+6+struct.unpack_from('<i',plt,18)[0]==got and struct.unpack_from('<I',plt,23)[0]==0 and abort_target+16+struct.unpack_from('<i',plt,28)[0]==pb,'actual PLT entry does not bind abort JUMP_SLOT')
    ri=onames.index('.rela.text');rv=orows[ri];require(rv[1]==4 and rv[5]>0 and rv[5]%24==0 and rv[6]==onames.index('.symtab') and rv[7]==ot and rv[9]==24,'complete original text relocations required');patch=bytearray(old);affected=set();desc=[]
    for i in range(0,rv[5],24):
        off,info,add=struct.unpack_from('<QQq',odata(ri),i);idx=info>>32;require(info&0xffffffff==4 and idx<len(osyms) and add==-4 and 0<off<=len(old)-4 and old[off-1:off+4]==b'\xe8\0\0\0\0' and not set(range(off,off+4))&affected,'unexpected or overlapping original PLT32 CALL32 relocation');sym=osyms[idx];name=sym['name'];require(name in locals_set|{'abort'},'unexpected relocation target');target=abort_target if name=='abort' else base+sym['value'];require((name=='abort' and sym['section']==0) or (name!='abort' and sym['section']==ot),'unexpected original relocation definition');disp=target+add-(base+off);require(struct.unpack_from('<i',linked,off)[0]==disp and base+off+4+disp==target,'actual linked CALL target differs '+name);struct.pack_into('<i',patch,off,disp);affected.update(range(off,off+4));desc.append({'object_text_offset':off,'type':'R_X86_64_PLT32','symbol':name,'addend':add,'actual_disp32':disp,'target_linked_virtual_address':target})
    require(bytes(patch)==linked and len(affected)==4*len(desc) and any(d['symbol']=='abort' for d in desc),'linked text differs outside exact original relocation binding')
    return {'original_text':pin(old),'linked_text':pin(linked),'linked_text_virtual_address':base,'original_relocations':desc,'all_nonrelocation_bytes_exact':True,'abort_plt_target':abort_target,'abort_got_target':got,'abort_failure_stub_executed':False}
def child(req):
    cfg=json.loads(Path(req).read_bytes());resource.setrlimit(resource.RLIMIT_CPU,(60,60));resource.setrlimit(resource.RLIMIT_AS,(384<<20,384<<20));resource.setrlimit(resource.RLIMIT_NOFILE,(64,64));p=Path(cfg['shared']).resolve(strict=True);raw=p.read_bytes();require(pin(raw)==cfg['shared_pin'],'child shared bytes differ');symbols=inspect_symbols(raw);lrows,lnames,ldata,lst=elf(raw,62,3);lt=lnames.index('.text');linked=ldata(lt);entry=next(v for v in symbol_table(lrows,lnames,ldata,lst,'.dynsym') if v['name']==EXPORTS[0]);lib=ctypes.CDLL(str(p));fns={};meta={};base=None
    for n in EXPORTS:
        fn=getattr(lib,n);fn.argtypes=[ctypes.c_uint64];fn.restype=ctypes.c_uint64;ptr=ctypes.cast(fn,ctypes.c_void_p).value;require(type(ptr) is int and ptr>0,'loaded function missing');payload=symbols[n];require(ctypes.string_at(ptr,len(payload))==payload and pin(payload)==cfg['symbols'][n],'loaded exact symbol differs')
        if n==EXPORTS[0]:base=ptr-(entry['value']-lrows[lt][3]);require(ctypes.string_at(base,len(linked))==linked,'entire loaded linked text differs')
        perm=None
        for line in Path('/proc/self/maps').read_text().splitlines():
            fields=line.split(maxsplit=5);lo,hi=[int(v,16) for v in fields[0].split('-')]
            if lo<=ptr and ptr+len(payload)<=hi:perm=fields[1];break
        require(perm and perm[0]=='r' and perm[2]=='x' and perm[1]!='w','loaded RX mapping required');fns[n]=(fn,ptr,payload);meta[n]={'loaded_symbol_pre_post':pin(payload),'mapping_permissions':perm}
    sqrt=fns[EXPORTS[0]][0];results=[sqrt(a) for a in cfg['inputs']];require(p.read_bytes()==raw and ctypes.string_at(base,len(linked))==linked and all(ctypes.string_at(ptr,len(payload))==payload for _,ptr,payload in fns.values()),'loaded text changed')
    print(json.dumps({'results':results,'loaded_symbols_pre_post':meta,'loaded_entire_linked_text_pre_post':pin(linked)},sort_keys=True,separators=(',',':')),flush=True)
def datasets():
    rng=random.Random(59242);H=1<<52
    mags=[0,1,2,3,F-1,F,1<<52,(1<<52)+1,0x3fefffffffffffff,0x3ff0000000000000,0x3ff0000000000001,0x3ff8000000000000,0x4000000000000000,INF-2,INF-1,INF,INF+1,INF|(1<<51),(1<<63)-1]
    edge=[x|s for s in (0,S) for x in mags]
    strat=[]
    for e in range(2047):
        for f in [0,1,2,3,F-3,F-2,F-1,F,H//2-1,H//2,H//2+1]+[rng.getrandbits(52) for _ in range(16)]:
            strat.extend(((e<<52)|f|s) for s in (0,S))
    # Integer squared output-midpoint projected to nearest representable
    # input mantissas, with adjacent values across every normal exponent.
    mid=[]
    split=math.isqrt(1<<105)
    for e in range(1,2047):
        odd=(e-1023)&1;lo,hi=(split,2*H) if odd else (H,split)
        for q in [lo+1,lo+2,hi-3,hi-2,(lo+hi)//2,rng.randrange(lo+1,hi-1)]:
            m=(2*q+1)**2>>(54+odd)
            for d in (-1,0,1,2):
                if H<=m+d<2*H:
                    mid.extend((e<<52|(m+d-H)|s) for s in (0,S))
    sub=[]
    for k in range(52):
        for v in ((1<<k)-1,1<<k,(1<<k)+1,(1<<k)|rng.getrandbits(k)):
            if 0<v<=F:sub.extend(v|s for s in (0,S))
    randoms=[rng.getrandbits(64) for _ in range(65536)]
    return [('all_signed_boundaries',edge),('all_exponent_fraction_and_sign_strata',strat),('all_normal_exponent_squared_output_midpoint_neighbors',mid),('all_subnormal_leading_bit_positions',sub),('seeded_random',randoms)]
def main():
    p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path);p.add_argument('--rustc',type=Path);p.add_argument('--output',type=Path);p.add_argument('--child',type=Path);a=p.parse_args()
    if a.child:child(a.child);return
    core=a.hepta.resolve(strict=True);rust=a.rustc.resolve(strict=True);out=a.output.absolute();here=Path(__file__).resolve().parent;require(out.parent.resolve(strict=True)==out.parent and not out.exists() and not out.is_relative_to(core),'fresh external output required');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact clean stock source required');require(platform.system()=='Linux' and platform.machine() in ('x86_64','amd64'),'actual x64 host required');version=subprocess.check_output([str(rust),'--version']).decode().strip();require(version.startswith('rustc 1.95.0 '),'exact Rust compiler version')
    sys.path.insert(0,str(core));from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import execute_program
    from hepta.hia_program_native import emit_program_machine,compile_program_machine
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
    from tools.check_hia_agent_schema_sources import _require_source_scope
    _require_source_scope();src=(here/'binary64_sqrt.hepta').read_bytes();checked=assemble_program(src);proofraw=gzip.decompress((here/'ACTUAL_SOURCE_PROOFS.json.gz').read_bytes());proof=json.loads(proofraw);require(proof['verified_core']==pin(checked.canonical_bytes) and len(proof['actual_UNSAT_queries'])==19 and all(q['actual']=='unsat' for q in proof['actual_UNSAT_queries']),'actual exact source proof differs')
    mutants=[]
    for label,before,after,x in [
        ('wrong_square_root_remainder_sticky_lost',b'jam:u64 = bit.or(dq,sticky)',b'jam:u64 = bit.or(dq,zero_done)',0x3ff781ef5c8cc1ab),
        ('wrong_invalid_nan_as_infinity',b'qnan:u64 = const() {"value":9221120237041090560}',b'qnan:u64 = const() {"value":9218868437227405312}',0xbff0000000000000),
        ('wrong_signed_zero_return',b'block original(oa:u64)\n  ret(oa)',b'block original(oa:u64)\n  lost_sign:u64 = const() {"value":0}\n  ret(lost_sign)',S),
        ('wrong_square_root_iteration_count',b'iterations:u64 = const() {"value":56}',b'iterations:u64 = const() {"value":55}',0x3ff0000000000000),
        ('wrong_parity',b'odd:u64 = bit.xor(parity,one)',b'odd:u64 = bit.and(parity,one)',0x4000000000000000),
        ('wrong_root_trial_factor',b'q4:u64 = int.shl.checked(sq,two)',b'q4:u64 = int.shl.checked(sq,one_step)',0x4000000000000000),
        ('wrong_output_exponent_bias',b'exp_bias:u64 = const() {"value":480}',b'exp_bias:u64 = const() {"value":481}',0x3ff0000000000000)]:
        require(src.count(before)==1,'mutant seam mismatch');m=assemble_program(src.replace(before,after,1));v=execute_program(m,EXPORTS[0],[x])['result'];w=oracle(x);require(v!=w,'actual source mutant negative not detected '+label);mutants.append({'case':label,'actual_VM_mutant_result':v,'independent_oracle':w,'inputs':[x],'mutated_verified_core':pin(m.canonical_bytes),'mutated_machine_executed':False})
    groups=datasets();inputs=[p for _,v in groups for p in v];wanted=[oracle(p) for p in inputs];out.mkdir(mode=0o700)
    rust_ref=here/'reference.rs';exe=out/'rust_reference';build=subprocess.run([str(rust),'--edition=2024','-C','opt-level=2',str(rust_ref),'-o',str(exe)],capture_output=True,timeout=45);require(build.returncode==0,'actual separate Rust compile failed '+build.stderr.decode(errors='replace')[-300:]);input_bytes=b''.join(struct.pack('<Q',p) for p in inputs);r=subprocess.run([str(exe)],input=input_bytes,capture_output=True,timeout=40);require(r.returncode==0 and len(r.stdout)==8*len(inputs),'actual Rust result extent differs');rust_rows=[v[0] for v in struct.iter_unpack('<Q',r.stdout)];require(rust_rows==wanted,'actual independent Rust + exact integer oracle differs');print('ACTUAL_RUST_INDEPENDENT_ROWS',len(inputs),'PASS',flush=True)
    # Complete edge Cartesian + representative all exponent/tie/cancellation
    # rows, enough to exercise the actual stock source before native.
    vm_inputs=groups[0][1]+groups[1][1][::257]+groups[2][1][::257]+groups[3][1]+groups[4][1][-128:];vm=[]
    for a0 in vm_inputs:
        ac=execute_program(checked,EXPORTS[0],[a0]);require(ac['status']=='returned' and ac['result']==oracle(a0),'actual stock VM differs '+str(a0));vm.append((a0,ac['result']))
    print('ACTUAL_VM_INPUT_ROWS',len(vm),'PASS',flush=True)
    image=emit_program_machine(checked);text,info=inspect_object(image.object_bytes,62);require(text==image.text_bytes and image.core_sha256==checked.sha256 and set(image.exports)==set(EXPORTS),'actual x64 object differs');obj=out/'binary64_sqrt.x86_64.o';shared=out/'binary64_sqrt.x86_64.so';ol=[];sl=[];rr=compile_program_machine(image,program=checked,output=obj,kind='object',linker='/missing/no-linker',command_log=ol,timeout_seconds=20);require(obj.read_bytes()==image.object_bytes and not ol and rr['claims']['direct_machine_code'] and not rr['claims']['external_linker_used'] and all(not rr['claims'][k] for k in ('llvm_ir_used','llvm_codegen_used','assembler_used','rust_codegen_used','c_codegen_used','fallback_used')),'stock object claims differ');sr=compile_program_machine(image,program=checked,output=shared,kind='shared',linker='ld',command_log=sl,timeout_seconds=20);require(sr['claims']['direct_machine_code'] and sr['claims']['external_linker_used'] and not sr['claims']['assembler_used'],'stock shared claim differs');binding=bind_linked_text(obj.read_bytes(),shared.read_bytes());symbols=inspect_symbols(shared.read_bytes());negative=[]
    lrows,lnames,ldata,lst=elf(shared.read_bytes(),62,3);textoff=lrows[lnames.index('.text')][4]
    for label,offset in [('wrong_nonrelocation_byte',textoff),('wrong_relocated_call_target',textoff+binding['original_relocations'][0]['object_text_offset'])]:
        changed=bytearray(shared.read_bytes());changed[offset]^=1
        try:bind_linked_text(obj.read_bytes(),bytes(changed))
        except ValueError as e:negative.append({'case':label,'actual_refusal':str(e),'mutant_executed':False})
        else:raise ValueError('linked mutation unexpectedly bound')
    request=out/'PRIVATE_CHILD_INPUT.json';request.write_bytes(wire({'shared':str(shared.resolve()),'shared_pin':pin(shared.read_bytes()),'symbols':{k:pin(v) for k,v in symbols.items()},'inputs':inputs}));proc=subprocess.run([sys.executable,'-I','-B',str(Path(__file__).resolve()),'--child',str(request)],capture_output=True,timeout=75);require(proc.returncode==0,'actual isolated x64 scalar execution failed:'+proc.stderr.decode(errors='replace')[-400:]);observed=json.loads(proc.stdout);actual=observed['results'];require(actual==wanted==rust_rows and observed['loaded_entire_linked_text_pre_post']==binding['linked_text'],'actual machine result differs independent exact reference')
    arm=emit_program_aarch64_direct(checked);at,ai=inspect_object(arm.object_bytes,183);require(at==arm.text_bytes and arm.core_sha256==checked.sha256 and set(arm.exports)==set(EXPORTS),'actual A64 emission mismatch');ap=out/'binary64_sqrt.aarch64.o';ap.write_bytes(arm.object_bytes)
    archive=out/'MACHINE_ARTIFACTS.zip';members={obj.name:obj.read_bytes(),shared.name:shared.read_bytes(),ap.name:ap.read_bytes()}
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as zz:
        for n,v in sorted(members.items()):
            zi=zipfile.ZipInfo(n,(2026,12,24,0,0,0));zi.external_attr=0o100644<<16;zi.compress_type=zipfile.ZIP_DEFLATED;zz.writestr(zi,v,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(archive) as zz:require(zz.namelist()==sorted(members) and all(zz.read(k)==v for k,v in members.items()),'actual machine archive differs')
    rows=[(a,v) for a,v in zip(inputs,actual)];packed=lambda rows:pin(b''.join(struct.pack('<2Q',*r) for r in rows))
    report={'schema':'hepta.audit.binary64-sqrt-pure-bits-1549.v1','status':'ACTUAL_SOURCE_OBLIGATIONS_AND_X64_RUST_INTEGER_ORACLE_SQRT_PASS','exact_core':CORE,'exact_tree':TREE,'source':pin(src),'verified_core':pin(checked.canonical_bytes),'actual_source_proofs_report':pin(proofraw),'actual_source_UNSAT_obligations':19,'actual_source_VM_mutation_controls':mutants,'Rust_reference_source':pin(rust_ref.read_bytes()),'rust_version':version,'actual_rust_reference_binary':pin(exe.read_bytes()),'actual_rust_reference_input':pin(input_bytes),'actual_rust_reference_output':pin(r.stdout),'actual_Rust_reference_inputs':len(inputs),'actual_dataset_counts':{k:len(v) for k,v in groups},'actual_VM_inputs':len(vm),'actual_VM_calls':len(vm),'actual_VM_rows':packed(vm),'actual_native_inputs':len(rows),'actual_native_scalar_calls':len(rows),'actual_native_rows':packed(rows),'row_encoding':'little-endian u64 a, u64 sqrt_result','actual_complete_signed_boundary_rows':rows[:len(groups[0][1])],'actual_x64_object':pin(obj.read_bytes()),'actual_x64_structure':info,'actual_x64_linked_shared':pin(shared.read_bytes()),'actual_independent_link_binding':binding,'actual_link_binding_negative_controls':negative,'actual_loaded_entire_linked_text_pre_post':observed['loaded_entire_linked_text_pre_post'],'actual_loaded_symbols_pre_post':observed['loaded_symbols_pre_post'],'actual_A64_object_only_not_executed':pin(ap.read_bytes()),'actual_A64_structure':ai,'actual_archive':pin(archive.read_bytes()),'artifact_members':{k:pin(v) for k,v in members.items()},'canonical_NaN_policy':'positive quiet canonical 0x7ff8000000000000 for any NaN input or negative nonzero input; no payload/sign/signaling propagation or exception flags','rounding':'nearest ties to even; signed zero preserved; positive finite including subnormal inputs produce normal finite outputs; no finite sqrt overflow or underflow','HIA_typed_FP_ABI':False,'owner_or_install_executed':False,'universal_backend_refinement_proved':False}
    raw=wire(report);require(not any(x in raw for x in (b'/workspace/',b'/home/',b'/tmp/')),'private paths in report');zipped=gzip.compress(raw,compresslevel=9,mtime=0);(out/'ACTUAL_SQRT_REPORT.json.gz').write_bytes(zipped);summary={k:v for k,v in report.items() if k not in ('actual_complete_signed_boundary_rows','actual_independent_link_binding')};summary['raw_report']=pin(raw);summary['compressed_report']=pin(zipped);summary['actual_link_relocation_count']=len(binding['original_relocations']);(out/'PUBLIC_SUMMARY.json').write_bytes(wire(summary));_require_source_scope();require(not git(core,'status','--short'),'source changed');print(json.dumps(summary,sort_keys=True),flush=True)
if __name__=='__main__':main()
