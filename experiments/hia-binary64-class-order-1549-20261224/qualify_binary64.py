#!/usr/bin/env python3
"""Exact HIA bitpattern classification/comparison; stock x64 scalar calls, no FP ABI."""
import argparse,collections,ctypes,gzip,hashlib,json,os,platform,random,resource,struct,subprocess,sys
from pathlib import Path
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04'
SIGN=1<<63;FRAC=(1<<52)-1;INF=0x7ff<<52;MASK=(1<<64)-1
CLASS='binary64_classify';ORDER='binary64_partial_order'
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def require(ok,why):
    if not ok:raise ValueError(why)
def wire(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def git(r,*a):return subprocess.check_output(['git','-C',str(r),*a])
def decode_bits(x):
    # Independent exact signed integer units of 2^-1074. No FP operations.
    e=(x>>52)&2047;f=x&FRAC;neg=bool(x&SIGN)
    if e==2047:return (4 if f else 3,None if f else (-1 if neg else 1))
    if e==0:return (0 if f==0 else 1,-f if neg else f)
    m=((1<<52)|f)<<(e-1);return (2,-m if neg else m)
def oracle_class(x):return decode_bits(x)[0]
def oracle_order(a,b):
    ca,va=decode_bits(a);cb,vb=decode_bits(b)
    if ca==4 or cb==4:return 3
    if ca==3:
        if cb==3:return 0 if va<vb else 2 if va>vb else 1
        return 0 if va<0 else 2
    if cb==3:return 2 if vb<0 else 0
    return 0 if va<vb else 2 if va>vb else 1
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
        if name not in (CLASS,ORDER):continue
        require(name not in out and info&15==2 and sec<len(rows) and names[sec]=='.text' and size>0,'bad function symbol');t=rows[sec];require(t[3]<=val and val-t[3]+size<=t[5],'symbol outside text');out[name]=data(sec)[val-t[3]:val-t[3]+size]
    require(set(out)=={CLASS,ORDER},'exact two loaded public functions required');return out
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
    for name in ('__hia_native_fn_0','__hia_native_fn_1',CLASS,ORDER):
        a,b=find(osyms,name),find(lsyms,name);require(a['section']==ot and b['section']==lt and a['value']==b['value']-base and a['size']==b['size'] and a['size']>0,'actual linked function layout differs '+name)
    pr=lnames.index('.rela.plt');prr=lrows[pr];require(prr[1]==4 and prr[5]==24 and prr[6]==lnames.index('.dynsym') and prr[9]==24,'exact one linked PLT relocation required');got,info,add=struct.unpack('<QQq',ldata(pr));require(info&0xffffffff==7 and add==0 and info>>32<len(dyn) and dyn[info>>32]['name']=='abort' and dyn[info>>32]['section']==0,'unexpected dynamic failure-stub import')
    gi=lnames.index('.got');require(lrows[gi][3]<=got and got+8<=lrows[gi][3]+lrows[gi][5],'PLT GOT target outside linked GOT');pl=lnames.index('.plt');plt=ldata(pl);pb=lrows[pl][3];require(len(plt)==32 and plt[16:18]==b'\xff\x25' and plt[22]==0x68 and plt[27]==0xe9,'unexpected stock x64 PLT encoding');abort_target=pb+16;require(abort_target+6+struct.unpack_from('<i',plt,18)[0]==got and struct.unpack_from('<I',plt,23)[0]==0 and abort_target+16+struct.unpack_from('<i',plt,28)[0]==pb,'actual PLT entry does not bind abort JUMP_SLOT')
    ri=onames.index('.rela.text');rv=orows[ri];require(rv[1]==4 and rv[5]==96 and rv[6]==onames.index('.symtab') and rv[7]==ot and rv[9]==24,'exact four original text relocations required');patch=bytearray(old);affected=set();desc=[]
    for i in range(0,rv[5],24):
        off,info,add=struct.unpack_from('<QQq',odata(ri),i);idx=info>>32;require(info&0xffffffff==4 and idx<len(osyms) and add==-4 and 0<off<=len(old)-4 and old[off-1:off+4]==b'\xe8\0\0\0\0' and not set(range(off,off+4))&affected,'unexpected or overlapping original PLT32 CALL32 relocation');sym=osyms[idx];name=sym['name'];require(name in ('abort','__hia_native_fn_0','__hia_native_fn_1'),'unexpected relocation target');target=abort_target if name=='abort' else base+sym['value'];require((name=='abort' and sym['section']==0) or (name!='abort' and sym['section']==ot),'unexpected original relocation definition');disp=target+add-(base+off);require(struct.unpack_from('<i',linked,off)[0]==disp and base+off+4+disp==target,'actual linked CALL target differs '+name);struct.pack_into('<i',patch,off,disp);affected.update(range(off,off+4));desc.append({'object_text_offset':off,'type':'R_X86_64_PLT32','symbol':name,'addend':add,'actual_disp32':disp,'target_linked_virtual_address':target})
    require(bytes(patch)==linked and len(affected)==16 and collections.Counter(d['symbol'] for d in desc)=={'abort':2,'__hia_native_fn_0':1,'__hia_native_fn_1':1},'linked text differs outside exact original relocation binding')
    return {'original_text':pin(old),'linked_text':pin(linked),'linked_text_virtual_address':base,'original_4_relocations':desc,'all_nonrelocation_bytes_exact':True,'abort_plt_target':abort_target,'abort_got_target':got,'abort_failure_stub_executed':False}
def child(req):
    cfg=json.loads(Path(req).read_bytes());resource.setrlimit(resource.RLIMIT_CPU,(12,12));resource.setrlimit(resource.RLIMIT_AS,(256<<20,256<<20));resource.setrlimit(resource.RLIMIT_NOFILE,(64,64))
    p=Path(cfg['shared']).resolve(strict=True);raw=p.read_bytes();require(pin(raw)==cfg['shared_pin'],'child linked object bytes differ');symbols=inspect_symbols(raw);lib=ctypes.CDLL(str(p));fns={};meta={};lrows,lnames,ldata,lst=elf(raw,62,3);lt=lnames.index('.text');ent=next(v for v in symbol_table(lrows,lnames,ldata,lst,'.dynsym') if v['name']==CLASS);linked_text=ldata(lt);loaded_base=None
    for name,narg in ((CLASS,1),(ORDER,2)):
        fn=getattr(lib,name);fn.argtypes=[ctypes.c_uint64]*narg;fn.restype=ctypes.c_uint32;pointer=ctypes.cast(fn,ctypes.c_void_p).value;require(type(pointer) is int and pointer>0,'actual symbol address missing')
        payload=symbols[name];
        if name==CLASS:loaded_base=pointer-(ent['value']-lrows[lt][3]);require(ctypes.string_at(loaded_base,len(linked_text))==linked_text,'actual entire loaded linked text differs before calls')
        require(ctypes.string_at(pointer,len(payload))==payload and pin(payload)==cfg['symbols'][name],'actual loaded bytes differ');perm=None
        for line in Path('/proc/self/maps').read_text().splitlines():
            fields=line.split(maxsplit=5);lo,hi=[int(x,16) for x in fields[0].split('-')]
            if lo<=pointer and pointer+len(payload)<=hi:perm=fields[1];break
        require(perm is not None and perm[0]=='r' and perm[2]=='x' and perm[1]!='w','loaded text not readonly executable');fns[name]=(fn,pointer,payload);meta[name]={'loaded_symbol_pre_post':pin(payload),'mapping_permissions':perm}
    c=[fns[CLASS][0](x) for x in cfg['classification_inputs']];o=[fns[ORDER][0](a,b) for a,b in cfg['order_inputs']]
    require(all(ctypes.string_at(ptr,len(payload))==payload for _,ptr,payload in fns.values()) and p.read_bytes()==raw and ctypes.string_at(loaded_base,len(linked_text))==linked_text,'native execution changed loaded/source image');print(json.dumps({'class_results':c,'order_results':o,'actual_loaded_symbol_bytes_pre_post':meta,'actual_linked_image_pre_post':pin(raw),'actual_loaded_entire_linked_text_pre_post':pin(linked_text)},sort_keys=True,separators=(',',':')),flush=True)
def symbolic(verified,z):
    # Closed actual verified Core interpreter: no independently hand-transcribed
    # candidate expressions, no CFG/calls/resources/FP instructions permitted.
    document=verified.as_dict();require(document['schema']=='hepta.hia.program.v8','exact primitive v8 required');functions={}
    for fn in document['functions']:
        require(fn['name'] in (CLASS,ORDER) and not fn['effects'] and len(fn['blocks'])==1 and fn['returns']==['u32'],'unexpected function interface');block=fn['blocks'][0];require(block['id']==fn['entry'] and block['params']==fn['params'] and block['term']['op']=='ret' and len(block['term']['values'])==1,'unexpected CFG/interface')
        params=[z.BitVec(fn['name']+'_'+p['name'],64) for p in fn['params']];require(all(p['type']=='u64' for p in fn['params']),'unsigned bitpattern parameters required');env={p['name']:v for p,v in zip(fn['params'],params)}
        for node in block['ops']:
            op=node['op'];a=[env[k] for k in node['args']];require(len(node['out'])==1,'one explicit pure result required');o=node['out'][0];t=o['type'];attrs=node['attrs']
            if op=='const':
                require(not a and set(attrs)=={'value'} and t in ('u32','u64') and type(attrs['value']) is int,'exact unsigned constant required');v=z.BitVecVal(attrs['value'],32 if t=='u32' else 64)
            else:
                require(attrs=={},'unexpected attrs on symbolic pure opcode')
                if op=='bit.and':v=a[0]&a[1]
                elif op=='bit.xor':v=a[0]^a[1]
                elif op=='bit.not':v=~a[0]
                elif op=='bool.and':v=z.And(*a)
                elif op=='bool.or':v=z.Or(*a)
                elif op=='compare.eq':v=a[0]==a[1]
                elif op=='compare.ne':v=a[0]!=a[1]
                elif op=='compare.lt':v=z.ULT(a[0],a[1])
                elif op=='compare.gt':v=z.UGT(a[0],a[1])
                elif op=='select':v=z.If(a[0],a[1],a[2])
                else:raise ValueError('unexpected actual Core opcode '+op)
            require((t=='bool' and z.is_bool(v)) or (t in ('u32','u64') and z.is_bv(v) and v.size()==int(t[1:])),'symbolic sort mismatch');require(o['name'] not in env,'duplicate result');env[o['name']]=v
        result=env[block['term']['values'][0]];require(z.is_bv(result) and result.size()==32,'u32 result required');functions[fn['name']]=(params,result,len(block['ops']))
    require(set(functions)=={CLASS,ORDER},'complete verified exports required');return functions
def field_class(x,z):
    e=z.Extract(62,52,x);f=z.Extract(51,0,x);q=lambda n:z.BitVecVal(n,32)
    return z.If(e==0,z.If(f==0,q(0),q(1)),z.If(e==2047,z.If(f==0,q(3),q(4)),q(2)))
def field_order(a,b,z):
    q=lambda n:z.BitVecVal(n,32);ea,eb=z.Extract(62,52,a),z.Extract(62,52,b);fa,fb=z.Extract(51,0,a),z.Extract(51,0,b);sa,sb=z.Extract(63,63,a),z.Extract(63,63,b);ma,mb=z.Concat(ea,fa),z.Concat(eb,fb)
    na,nb=z.And(ea==2047,fa!=0),z.And(eb==2047,fb!=0)
    equal=z.Or(z.And(ma==0,mb==0),z.And(sa==sb,ma==mb))
    lower=z.If(sa!=sb,sa==1,z.If(sa==1,z.UGT(ma,mb),z.ULT(ma,mb)))
    return z.If(z.Or(na,nb),q(3),z.If(equal,q(1),z.If(lower,q(0),q(2))))
def fp_class(a,z):
    x=z.fpBVToFP(a,z.Float64());q=lambda n:z.BitVecVal(n,32)
    return z.If(z.fpIsNaN(x),q(4),z.If(z.fpIsInf(x),q(3),z.If(z.fpIsZero(x),q(0),z.If(z.fpIsSubnormal(x),q(1),q(2)))))
def fp_order(a,b,z):
    x,y=z.fpBVToFP(a,z.Float64()),z.fpBVToFP(b,z.Float64());q=lambda n:z.BitVecVal(n,32)
    return z.If(z.Or(z.fpIsNaN(x),z.fpIsNaN(y)),q(3),z.If(z.fpEQ(x,y),q(1),z.If(z.fpLT(x,y),q(0),q(2))))
def proof_query(z,label,expr,expect,variables):
    s=z.Solver();s.set(timeout=30000);s.add(expr);query=s.to_smt2();r=s.check();require(str(r)==expect,'actual proof result differs '+label+': '+str(r));out={'name':label,'expected':expect,'actual':str(r),'query_smt2':query,'query_sha256':pin(query.encode())}
    if expect=='sat':out['counterexample_arguments']=[s.model().eval(v,model_completion=True).as_long() for v in variables]
    return out
def boundaries():
    # All distinct signs and critical magnitude classes, including signaling
    # and quiet NaN payloads. Integers only; never decode to host floating ABI.
    mags=[0,1,2,3,(1<<51)-1,1<<51,FRAC-1,FRAC,1<<52,(1<<52)+1,0x3fefffffffffffff,0x3ff0000000000000,0x3ff0000000000001,0x4000000000000000,INF-2,INF-1,INF,INF+1,INF+2,INF+(1<<51)-1,INF+(1<<51),INF+(1<<51)+1,((1<<63)-1)]
    return [m|sign for sign in (0,SIGN) for m in mags]
def datasets():
    rng=random.Random(0x48494142494e3634);edges=boundaries();fractions=(0,1,1<<51,FRAC);c=edges+[sign|(e<<52)|f for sign in (0,SIGN) for e in range(2048) for f in fractions]+[rng.getrandbits(64) for _ in range(8192)]
    p=[(a,b) for a in edges for b in edges]
    p += [(sign|(e<<52)|1,sign|(e<<52)|2) for sign in (0,SIGN) for e in range(2048)]
    p += [(x,x) for x in edges]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(16384)]
    return edges,c,p
def main():
    par=argparse.ArgumentParser();par.add_argument('--hepta',type=Path);par.add_argument('--z3-package',type=Path);par.add_argument('--output',type=Path);par.add_argument('--child',type=Path);a=par.parse_args()
    if a.child:child(a.child);return
    core=a.hepta.resolve(strict=True);zroot=a.z3_package.resolve(strict=True);out=a.output.absolute();require(out.parent.resolve(strict=True)==out.parent and not out.exists() and not out.is_relative_to(core),'fresh external output required');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact clean Core required');require(platform.system()=='Linux' and platform.machine() in ('x86_64','amd64'),'actual Linux x64 host required')
    sys.path.insert(0,str(zroot));import z3 as z
    require(z.get_version_string()=='4.15.4' and Path(z.__file__).resolve().is_relative_to(zroot),'exact independently supplied Z3 4.15.4 required');solverlib=zroot/'z3/lib/libz3.so';require(solverlib.is_file(),'solver library missing');solver_pin=pin(solverlib.read_bytes())
    sys.path.insert(0,str(core));from hepta.hia_agent_assembly import assemble_program,HIAAssemblyRejected
    from hepta.hia_program_runtime import execute_program
    from hepta.hia_program_native import emit_program_machine,compile_program_machine
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
    from tools.check_hia_agent_schema_sources import _require_source_scope
    _require_source_scope();src=Path(__file__).with_name('binary64_class_order.hepta').read_bytes();checked=assemble_program(src);f=symbolic(checked,z);(x,),cx,nc=f[CLASS];(left,right),order,no=f[ORDER];q=lambda n:z.BitVecVal(n,32);swapped=z.substitute(order,(left,right),(right,left));reverse=z.If(order==q(0),q(2),z.If(order==q(2),q(0),order))
    proof=[proof_query(z,'all_u64_classification_matches_independent_exponent_fraction_bitfields',cx!=field_class(x,z),'unsat',[x]),proof_query(z,'all_u64_classification_matches_IEEE_FPA_class_predicates',cx!=fp_class(x,z),'unsat',[x]),proof_query(z,'all_pairs_partial_order_matches_independent_signed_magnitude_bitfields',order!=field_order(left,right,z),'unsat',[left,right]),proof_query(z,'all_pairs_partial_order_matches_IEEE_FPA_comparison',order!=fp_order(left,right,z),'unsat',[left,right]),proof_query(z,'all_pairs_reversal_preserves_unordered_and_equal',swapped!=reverse,'unsat',[left,right]),proof_query(z,'all_pairs_unordered_iff_any_class_NaN',(order==q(3))!=z.Or(field_class(left,z)==q(4),field_class(right,z)==q(4)),'unsat',[left,right]),proof_query(z,'signed_zeros_equal',z.And(z.Extract(62,0,left)==0,z.Extract(62,0,right)==0,order!=q(1)),'unsat',[left,right])]
    negatives=[]
    for label,before,after,name in [('class_subnormal_wrong_code',b'subnormal_class:u32 = const() {"value":1}',b'subnormal_class:u32 = const() {"value":2}',CLASS),('order_loses_signed_zero_equality',b'equal:bool = bool.or(same_bits,both_zero)',b'equal:bool = bool.or(same_bits,same_bits)',ORDER),('order_nan_guard_ignored',b'result:u32 = select(unordered,unordered_code,ordered_result)',b'result:u32 = select(unordered,ordered_result,ordered_result)',ORDER),('order_negative_key_incorrect',b'left_neg_key:u64 = bit.not(left)',b'left_neg_key:u64 = bit.xor(left,sign_mask)',ORDER)]:
        require(src.count(before)==1,'mutation seam differs');mutated=src.replace(before,after,1);mchecked=assemble_program(mutated);mf=symbolic(mchecked,z);args,actual,_=mf[name];ref=field_class(args[0],z) if name==CLASS else field_order(*args,z);r=proof_query(z,label,actual!=ref,'sat',args);model=r['counterexample_arguments'];actual_eval=z.simplify(z.substitute(actual,*[(arg,z.BitVecVal(v,64)) for arg,v in zip(args,model)])).as_long();wanted=oracle_class(model[0]) if name==CLASS else oracle_order(*model);require(actual_eval!=wanted,'actual proof counterexample fails independent exact integer oracle');r.update(mutated_source=pin(mutated),mutated_verified_core=pin(mchecked.canonical_bytes),actual_symbolic_mutant_result=actual_eval,independent_oracle_result=wanted,mutated_machine_executed=False);negatives.append(r)
    # Keep observed typed FP absence separate; this candidate is u64, not f64.
    typed_refusals=[]
    for typ in ('f32','f64','vec4f32'):
        bad=f'hia-asm.v1 hepta.hia.program.v8 typed_fp_probe\nexports(probe)\nfn probe(x:{typ}) -> ({typ}) effects() entry(start)\nblock start(x:{typ})\n  ret(x)\nend\n'
        try:assemble_program(bad.encode())
        except HIAAssemblyRejected as e:require(e.code=='E_HIA_TYPE','unexpected typed FP refusal');typed_refusals.append({'type':typ,'actual_refusal':str(e)})
        else:raise ValueError('typed FP unexpectedly admitted')
    print('SOURCE_PROOFS',len(proof),'UNSAT',len(negatives),'SAT_CONTROL',flush=True)
    edges,cinputs,pinputs=datasets();class_wanted=[oracle_class(x) for x in cinputs];order_wanted=[oracle_order(*p) for p in pinputs];literal=[(0,SIGN,1),(SIGN,0,1),(0,1,0),(SIGN|1,0,0),(INF,INF,1),(SIGN|INF,INF,0),(INF,INF-1,2),(SIGN|INF,SIGN|(INF-1),0),(INF+1,0,3),(0,SIGN|INF|1,3),(INF+(1<<51),INF+(1<<51),3),(SIGN|INF|FRAC,SIGN|INF|FRAC,3)]
    require(all(oracle_order(a,b)==v for a,b,v in literal),'literal independent edge semantics mismatch')
    class_vm=[];order_vm=[]
    for x0 in edges+cinputs[-128:]:
        r=execute_program(checked,CLASS,[x0]);require(r['status']=='returned' and r['result']==oracle_class(x0),'actual stock VM classification differs');class_vm.append((x0,r['result']))
    for a0,b0 in [(x,y) for x in edges for y in edges]+pinputs[-256:]:
        r=execute_program(checked,ORDER,[a0,b0]);require(r['status']=='returned' and r['result']==oracle_order(a0,b0),'actual stock VM order differs');order_vm.append((a0,b0,r['result']))
    out.mkdir(mode=0o700);image=emit_program_machine(checked);text,desc=inspect_object(image.object_bytes,62);require(text==image.text_bytes and image.core_sha256==checked.sha256 and set(image.exports)=={CLASS,ORDER},'exact emitted x64 object differs');obj=out/'binary64_class_order.x86_64.o';shared=out/'binary64_class_order.x86_64.so';ol=[];sl=[]
    rr=compile_program_machine(image,program=checked,output=obj,kind='object',linker='/missing/no-linker',command_log=ol,timeout_seconds=20);require(obj.read_bytes()==image.object_bytes and not ol and rr['claims']['direct_machine_code'] and not rr['claims']['external_linker_used'] and all(rr['claims'][k] is False for k in ('llvm_ir_used','llvm_codegen_used','assembler_used','rust_codegen_used','c_codegen_used','fallback_used')),'stock x64 direct object claims differ')
    sr=compile_program_machine(image,program=checked,output=shared,kind='shared',linker='ld',command_log=sl,timeout_seconds=20);require(sr['claims']['external_linker_used'] and sr['claims']['direct_machine_code'] and not sr['claims']['assembler_used'] and not sr['claims']['llvm_codegen_used'],'wrong shared linkage claims');symbols=inspect_symbols(shared.read_bytes());binding=bind_linked_text(obj.read_bytes(),shared.read_bytes());binding_negatives=[]
    lrows,lnames,ldata,lst=elf(shared.read_bytes(),62,3);text_off=lrows[lnames.index('.text')][4]
    for label,offset in [('wrong_nonrelocation_byte',text_off),('wrong_relocated_call_target',text_off+binding['original_4_relocations'][0]['object_text_offset'])]:
        mutated=bytearray(shared.read_bytes());mutated[offset]^=1
        try:bind_linked_text(obj.read_bytes(),bytes(mutated))
        except ValueError as e:binding_negatives.append({'case':label,'actual_refusal':str(e),'mutated_native_executed':False})
        else:raise ValueError('linked byte binding negative control accepted')
    request=out/'PRIVATE_CHILD_INPUT.json';request.write_bytes(wire({'shared':str(shared.resolve()),'shared_pin':pin(shared.read_bytes()),'symbols':{k:pin(v) for k,v in symbols.items()},'classification_inputs':cinputs,'order_inputs':pinputs}));proc=subprocess.run([sys.executable,'-I','-B',str(Path(__file__).resolve()),'--child',str(request)],capture_output=True,timeout=30);require(proc.returncode==0,'isolated actual x64 child failed:'+proc.stderr.decode(errors='replace')[-400:]);observed=json.loads(proc.stdout);require(observed['class_results']==class_wanted and observed['order_results']==order_wanted,'actual x64 integer-register machine result differs from independent exact bitpattern oracle')
    require(all(observed['actual_loaded_symbol_bytes_pre_post'][k]['loaded_symbol_pre_post']==pin(v) for k,v in symbols.items()) and observed['actual_loaded_entire_linked_text_pre_post']==binding['linked_text'],'actual loaded image receipt differs')
    arm=emit_program_aarch64_direct(checked);at,ad=inspect_object(arm.object_bytes,183);require(at==arm.text_bytes and arm.core_sha256==checked.sha256 and set(arm.exports)=={CLASS,ORDER},'actual stock A64 object differs');ap=out/'binary64_class_order.aarch64.o';ap.write_bytes(arm.object_bytes)
    def rows_pin(rows,fmt):return pin(b''.join(struct.pack(fmt,*r) for r in rows))
    cm=list(zip(cinputs,observed['class_results']));om=[(a,b,v) for (a,b),v in zip(pinputs,observed['order_results'])];require(cm[:len(edges)]==[(x,oracle_class(x)) for x in edges] and om[:len(edges)**2]==[(a,b,oracle_order(a,b)) for a in edges for b in edges],'actual boundary prefix differs')
    rr=dict(rr);sr=dict(sr);rr.pop('output');sr.pop('output')
    report={'schema':'hepta.audit.binary64-bitpattern-classification-partial-order-1549.v1','status':'ACTUAL_SOURCE_PROOFS_AND_X64_INTEGER_REGISTER_NATIVE_ORACLE_PASS','exact_core':CORE,'exact_tree':TREE,'source':pin(src),'verified_core':pin(checked.canonical_bytes),'actual_ops':{CLASS:nc,ORDER:no},'abi':{'argument_types':'u64 integer-register bitpatterns','result_type':'u32 codes','class_codes':{'zero':0,'subnormal':1,'normal':2,'infinity':3,'nan':4},'order_codes':{'less':0,'equal':1,'greater':2,'unordered':3},'typed_FP_ABI':False},'solver_version':z.get_version_string(),'solver_library':solver_pin,'actual_source_proof_queries':proof,'actual_symbolic_mutant_sat_controls':negatives,'original_typed_fp_refusals':typed_refusals,'actual_source_vm_classification_calls':len(class_vm),'actual_source_vm_order_calls':len(order_vm),'actual_source_vm_classification_rows':rows_pin(class_vm,'<QI'),'actual_source_vm_order_rows':rows_pin(order_vm,'<QQI'),'actual_positive_machine_classification_calls':len(cm),'actual_positive_machine_order_calls':len(om),'class_row_encoding':'little endian u64 bits/u32 result','order_row_encoding':'little endian u64 left/u64 right/u32 result','actual_native_classification_rows':rows_pin(cm,'<QI'),'actual_native_order_rows':rows_pin(om,'<QQI'),'class_result_counts':dict(collections.Counter(observed['class_results'])),'order_result_counts':dict(collections.Counter(observed['order_results'])),'actual_complete_edge_classification_rows':cm[:len(edges)],'actual_complete_edge_order_rows':om[:len(edges)**2],'independent_literal_oracle_controls':literal,'actual_x64_object':pin(obj.read_bytes()),'actual_x64_object_structure':desc,'actual_x64_object_receipt_without_private_path':rr,'actual_x64_shared':pin(shared.read_bytes()),'actual_x64_shared_receipt_without_private_path':sr,'actual_loaded_symbols_pre_post':observed['actual_loaded_symbol_bytes_pre_post'],'actual_linked_image_pre_post':observed['actual_linked_image_pre_post'],'actual_loaded_entire_linked_text_pre_post':observed['actual_loaded_entire_linked_text_pre_post'],'independent_original_relocation_binding':binding,'independent_relocation_binding_negative_controls':binding_negatives,'earlier_naive_linked_text_substring_check_refused_due_to_original_relocations':True,'actual_linux_aarch64_object_not_executed':pin(ap.read_bytes()),'actual_linux_aarch64_structure':ad,'actual_native_mutated_code_executed':False,'actual_fp_machine_instruction_or_f64_ABI_executed':False,'production_activated':False,'whole_language_backend_refinement_proved':False}
    raw=wire(report);require(not any(s in raw for s in (b'/workspace/',b'/home/',b'/tmp/')),'unexpected private receipt path');(out/'ACTUAL_BINARY64_CLASS_ORDER.json').write_bytes(raw);zipped=gzip.compress(raw,compresslevel=9,mtime=0);(out/'ACTUAL_BINARY64_CLASS_ORDER.json.gz').write_bytes(zipped);summary={k:v for k,v in report.items() if k not in ('actual_complete_edge_order_rows','actual_complete_edge_classification_rows','actual_source_proof_queries','actual_symbolic_mutant_sat_controls','actual_x64_object_receipt_without_private_path','actual_x64_shared_receipt_without_private_path')};summary.update({'actual_source_proofs':[{'name':q['name'],'actual':q['actual'],'query_sha256':q['query_sha256']} for q in proof],'actual_mutation_controls':[{'name':q['name'],'actual':q['actual'],'counterexample_arguments':q['counterexample_arguments'],'actual_symbolic_mutant_result':q['actual_symbolic_mutant_result'],'independent_oracle_result':q['independent_oracle_result']} for q in negatives],'raw_report':pin(raw),'compressed_report':pin(zipped)});(out/'PUBLIC_SUMMARY.json').write_bytes(wire(summary));_require_source_scope();require(not git(core,'status','--short'),'source changed');print(json.dumps(summary,sort_keys=True),flush=True)
if __name__=='__main__':main()
