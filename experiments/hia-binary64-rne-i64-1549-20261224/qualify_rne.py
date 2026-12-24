#!/usr/bin/env python3
"""Exact HIA integer binary64 nearest-even conversion; Rust oracle separate."""
import argparse,collections,ctypes,gzip,hashlib,json,platform,random,resource,struct,subprocess,sys,zipfile
from pathlib import Path
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04'
SIGN=1<<63;FRAC=(1<<52)-1;MASK=(1<<64)-1;INF=0x7ff<<52
STATUS='binary64_rne_i64_status';VALUE='binary64_rne_i64_value'
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def require(ok,why):
    if not ok:raise ValueError(why)
def wire(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def git(r,*a):return subprocess.check_output(['git','-C',str(r),*a])
def oracle(bits):
    # Exact finite integer units of 2^-1074; signed result rounded once.
    e=(bits>>52)&2047;f=bits&FRAC
    if e==2047:return (1 if f else 2,0)
    n=f if e==0 else ((1<<52)|f)<<(e-1)
    denominator=1<<1074;q,r=divmod(n,denominator)
    if 2*r>denominator or (2*r==denominator and q&1):q+=1
    n=-q if bits&SIGN else q
    return (0,n) if -SIGN<=n<SIGN else (3,0)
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
        if name not in (STATUS,VALUE):continue
        require(name not in out and info&15==2 and sec<len(rows) and names[sec]=='.text' and size>0,'bad function symbol');t=rows[sec];require(t[3]<=val and val-t[3]+size<=t[5],'symbol outside text');out[name]=data(sec)[val-t[3]:val-t[3]+size]
    require(set(out)=={STATUS,VALUE},'exact two loaded public functions required');return out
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
    for name in ('__hia_native_fn_0','__hia_native_fn_1','__hia_native_fn_2',STATUS,VALUE):
        a,b=find(osyms,name),find(lsyms,name);require(a['section']==ot and b['section']==lt and a['value']==b['value']-base and a['size']==b['size'] and a['size']>0,'actual linked function layout differs '+name)
    pr=lnames.index('.rela.plt');prr=lrows[pr];require(prr[1]==4 and prr[5]==24 and prr[6]==lnames.index('.dynsym') and prr[9]==24,'exact one linked PLT relocation required');got,info,add=struct.unpack('<QQq',ldata(pr));require(info&0xffffffff==7 and add==0 and info>>32<len(dyn) and dyn[info>>32]['name']=='abort' and dyn[info>>32]['section']==0,'unexpected dynamic failure-stub import')
    gi=lnames.index('.got');require(lrows[gi][3]<=got and got+8<=lrows[gi][3]+lrows[gi][5],'PLT GOT target outside linked GOT');pl=lnames.index('.plt');plt=ldata(pl);pb=lrows[pl][3];require(len(plt)==32 and plt[16:18]==b'\xff\x25' and plt[22]==0x68 and plt[27]==0xe9,'unexpected stock x64 PLT encoding');abort_target=pb+16;require(abort_target+6+struct.unpack_from('<i',plt,18)[0]==got and struct.unpack_from('<I',plt,23)[0]==0 and abort_target+16+struct.unpack_from('<i',plt,28)[0]==pb,'actual PLT entry does not bind abort JUMP_SLOT')
    ri=onames.index('.rela.text');rv=orows[ri];require(rv[1]==4 and rv[5]==168 and rv[6]==onames.index('.symtab') and rv[7]==ot and rv[9]==24,'exact seven original text relocations required');patch=bytearray(old);affected=set();desc=[]
    for i in range(0,rv[5],24):
        off,info,add=struct.unpack_from('<QQq',odata(ri),i);idx=info>>32;require(info&0xffffffff==4 and idx<len(osyms) and add==-4 and 0<off<=len(old)-4 and old[off-1:off+4]==b'\xe8\0\0\0\0' and not set(range(off,off+4))&affected,'unexpected or overlapping original PLT32 CALL32 relocation');sym=osyms[idx];name=sym['name'];require(name in ('abort','__hia_native_fn_0','__hia_native_fn_1','__hia_native_fn_2'),'unexpected relocation target');target=abort_target if name=='abort' else base+sym['value'];require((name=='abort' and sym['section']==0) or (name!='abort' and sym['section']==ot),'unexpected original relocation definition');disp=target+add-(base+off);require(struct.unpack_from('<i',linked,off)[0]==disp and base+off+4+disp==target,'actual linked CALL target differs '+name);struct.pack_into('<i',patch,off,disp);affected.update(range(off,off+4));desc.append({'object_text_offset':off,'type':'R_X86_64_PLT32','symbol':name,'addend':add,'actual_disp32':disp,'target_linked_virtual_address':target})
    require(bytes(patch)==linked and len(affected)==28 and collections.Counter(d['symbol'] for d in desc)=={'abort':3,'__hia_native_fn_0':2,'__hia_native_fn_1':1,'__hia_native_fn_2':1},'linked text differs outside exact original relocation binding')
    return {'original_text':pin(old),'linked_text':pin(linked),'linked_text_virtual_address':base,'original_7_relocations':desc,'all_nonrelocation_bytes_exact':True,'abort_plt_target':abort_target,'abort_got_target':got,'abort_failure_stub_executed':False}
def child(req):
    cfg=json.loads(Path(req).read_bytes());resource.setrlimit(resource.RLIMIT_CPU,(20,20));resource.setrlimit(resource.RLIMIT_AS,(256<<20,256<<20));resource.setrlimit(resource.RLIMIT_NOFILE,(64,64))
    p=Path(cfg['shared']).resolve(strict=True);raw=p.read_bytes();require(pin(raw)==cfg['shared_pin'],'child image bytes differ');symbols=inspect_symbols(raw);lrows,lnames,ldata,lst=elf(raw,62,3);lt=lnames.index('.text');linked=ldata(lt);ent=next(v for v in symbol_table(lrows,lnames,ldata,lst,'.dynsym') if v['name']==STATUS);lib=ctypes.CDLL(str(p));fns={};meta={};base=None
    for name,res in ((STATUS,ctypes.c_uint32),(VALUE,ctypes.c_int64)):
        fn=getattr(lib,name);fn.argtypes=[ctypes.c_uint64];fn.restype=res;address=ctypes.cast(fn,ctypes.c_void_p).value;require(type(address) is int and address>0,'loaded function missing')
        payload=symbols[name];require(ctypes.string_at(address,len(payload))==payload and pin(payload)==cfg['symbols'][name],'loaded exact symbol differs')
        if name==STATUS:base=address-(ent['value']-lrows[lt][3]);require(ctypes.string_at(base,len(linked))==linked,'complete linked text before calls differs')
        perm=None
        for line in Path('/proc/self/maps').read_text().splitlines():
            fields=line.split(maxsplit=5);lo,hi=[int(x,16) for x in fields[0].split('-')]
            if lo<=address and address+len(payload)<=hi:perm=fields[1];break
        require(perm and perm[0]=='r' and perm[2]=='x' and perm[1]!='w','loaded symbol RX missing');fns[name]=(fn,address,payload);meta[name]={'loaded_symbol_pre_post':pin(payload),'mapping_permissions':perm}
    status,value=fns[STATUS][0],fns[VALUE][0]
    results=[(status(x),value(x)) for x in cfg['inputs']]
    require(p.read_bytes()==raw and ctypes.string_at(base,len(linked))==linked and all(ctypes.string_at(addr,len(payload))==payload for _,addr,payload in fns.values()),'native text changed')
    print(json.dumps({'results':results,'loaded_symbols_pre_post':meta,'loaded_entire_linked_text_pre_post':pin(linked),'linked_image_pre_post':pin(raw)},sort_keys=True,separators=(',',':')),flush=True)
def symbolic(checked,z,x):
    document=checked.as_dict();require(document['schema']=='hepta.hia.program.v8','primitive v8 required');functions={f['name']:f for f in document['functions']};require(set(functions)=={'round_pair',STATUS,VALUE},'exact three functions required');checks=[]
    def run(name,args,stack):
        fn=functions[name];require(name not in stack and len(fn['blocks'])==1 and fn['effects']==['trap'] and len(args)==len(fn['params'])==1 and fn['params'][0]['type']=='u64','unexpected pure CFG/call structure');b=fn['blocks'][0];require(b['id']==fn['entry'] and b['params']==fn['params'] and b['term']['op']=='ret','unexpected entry block/terminator');env={fn['params'][0]['name']:args[0]};widths={'u64':64,'u32':32,'i64':64};stack=stack+(name,)
        for node in b['ops']:
            op=node['op'];a=[env[v] for v in node['args']];outs=node['out'];attrs=node['attrs'];ts=[o['type'] for o in outs]
            if op=='call':
                require(name in (STATUS,VALUE) and attrs=={'function':'round_pair'} and ts==['u32','i64'],'unexpected actual private call shape');vv=run('round_pair',a,stack)
            elif op=='const':
                require(set(attrs)=={'value'} and len(outs)==1 and ts[0] in widths and type(attrs['value']) is int,'unexpected const');vv=[z.BitVecVal(attrs['value'],widths[ts[0]])]
            elif op=='int.cast':
                require(attrs=={'mode':'wrap'} and ts==['i64'] and a[0].size()==64,'only final same-width bitcast supported');vv=[a[0]]
            else:
                require(attrs=={} and len(outs)==1,'unknown pure op attrs/results')
                if op=='int.add.wrap':v=a[0]+a[1]
                elif op=='int.sub.wrap':v=a[0]-a[1]
                elif op=='bit.and':v=a[0]&a[1]
                elif op=='bit.or':v=a[0]|a[1]
                elif op=='int.shl.checked' or op=='int.shr.checked':
                    checks.append((name,outs[0]['name'],z.ULT(a[1],64)));v=a[0]<<a[1] if op=='int.shl.checked' else z.LShR(a[0],a[1])
                elif op=='bool.and':v=z.And(*a)
                elif op=='bool.or':v=z.Or(*a)
                elif op=='compare.eq':v=a[0]==a[1]
                elif op=='compare.ne':v=a[0]!=a[1]
                elif op=='compare.gt':v=z.UGT(a[0],a[1])
                elif op=='compare.ge':v=z.UGE(a[0],a[1])
                elif op=='compare.lt':v=z.ULT(a[0],a[1])
                elif op=='compare.le':v=z.ULE(a[0],a[1])
                elif op=='select':v=z.If(a[0],a[1],a[2])
                else:raise ValueError('unsupported actual verified Core opcode '+op)
                vv=[v]
            require(len(vv)==len(outs),'actual call output arity differs')
            for o,v in zip(outs,vv):
                t=o['type'];require((t=='bool' and z.is_bool(v)) or (t in widths and z.is_bv(v) and v.size()==widths[t]),'symbolic result sort differs');require(o['name'] not in env,'duplicate symbolic value');env[o['name']]=v
        values=[env[n] for n in b['term']['values']];require(len(values)==len(fn['returns']),'return arity')
        return values
    status,value=run('round_pair',[x],());helper_checks=tuple(checks);pub_s=run(STATUS,[x],())[0];pub_v=run(VALUE,[x],())[0];return (status,value,pub_s,pub_v,helper_checks,checks)
def reference_partition(z,x,e):
    # Independent fixed-exponent nearest-even formula using additive bias
    # half-unit minus one plus quotient parity, not candidate remainder test.
    frac=z.ZeroExt(12,z.Extract(51,0,x));neg=z.Extract(63,63,x)==1;q=lambda n:z.BitVecVal(n,32);zero=z.BitVecVal(0,64);sig=frac+z.BitVecVal(1<<52,64)
    if e=='small':return q(0),zero
    if e=='range':return q(3),zero
    if e=='special':return z.If(frac==0,q(2),q(1)),zero
    if e==1086:
        valid=z.And(neg,frac==0);return z.If(valid,q(0),q(3)),z.If(valid,z.BitVecVal(SIGN,64),zero)
    if 1022<=e<=1074:
        k=1075-e;half=1<<(k-1);quot=z.LShR(sig,k);mag=z.LShR(sig+z.BitVecVal(half-1,64)+(quot&1),k)
    elif 1075<=e<=1085:mag=sig<<(e-1075)
    else:raise ValueError('unexpected reference exponent partition')
    return q(0),z.If(neg,-mag,mag)
def proof(z,label,expr,expected,x):
    s=z.Solver();s.set(timeout=30000);s.add(expr);query=s.to_smt2();r=s.check();require(str(r)==expected,'source proof result differs '+label+': '+str(r));result={'name':label,'actual':str(r),'query_smt2':query,'query':pin(query.encode())}
    if expected=='sat':result['counterexample_bits']=s.model().eval(x,model_completion=True).as_long()
    return result
def s64(v):return v-(1<<64) if v&SIGN else v
def datasets():
    rng=random.Random(0x484941524e454936);mags=[0,1,2,(1<<51),FRAC-1,FRAC,1<<52,(1<<52)+1,0x3fdfffffffffffff,0x3fe0000000000000,0x3fe0000000000001,0x3fefffffffffffff,0x3ff0000000000000,0x3ff7ffffffffffff,0x3ff8000000000000,0x3ff8000000000001,0x4003ffffffffffff,0x4004000000000000,0x4004000000000001,0x400c000000000000,0x432fffffffffffff,0x4330000000000000,0x43dffffffffffffe,0x43dfffffffffffff,0x43e0000000000000,0x43e0000000000001,0x43e0000000000002,INF-1,INF,INF+1,INF+(1<<51),INF+(1<<51)+1,0x7fffffffffffffff];edges=[m|s for s in (0,SIGN) for m in mags];ties=[]
    for e in range(1022,1075):
        k=1075-e;half=1<<(k-1);q0=(1<<52)>>k
        for quot in (q0,q0+1,q0+2):
            for delta in (-1,0,1):
                sig=(quot<<k)+half+delta
                if 1<<52<=sig<1<<53:
                    for sign in (0,SIGN):ties.append(sign|(e<<52)|(sig-(1<<52)))
    strata=[s|(e<<52)|f for s in (0,SIGN) for e in range(2048) for f in (0,1,1<<51,FRAC)];randoms=[rng.getrandbits(64) for _ in range(16384)]
    return edges,ties,strata,randoms
def main():
    p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path);p.add_argument('--rustc',type=Path);p.add_argument('--z3-package',type=Path);p.add_argument('--output',type=Path);p.add_argument('--child',type=Path);a=p.parse_args()
    if a.child:child(a.child);return
    core=a.hepta.resolve(strict=True);zroot=a.z3_package.resolve(strict=True);rust=a.rustc.resolve(strict=True);out=a.output.absolute();require(out.parent.resolve(strict=True)==out.parent and not out.exists() and not out.is_relative_to(core),'fresh external output required');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact clean source required');require(platform.system()=='Linux' and platform.machine() in ('x86_64','amd64'),'actual x64 host needed')
    sys.path.insert(0,str(zroot));import z3 as z
    require(z.get_version_string()=='4.15.4' and Path(z.__file__).resolve().is_relative_to(zroot),'exact Z3 version required');libpin=pin((zroot/'z3/lib/libz3.so').read_bytes())
    version=subprocess.check_output([str(rust),'--version']).decode().strip();require(version.startswith('rustc 1.95.0 '),'pinned Rust required')
    sys.path.insert(0,str(core));from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import execute_program
    from hepta.hia_program_native import emit_program_machine,compile_program_machine
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
    from tools.check_hia_agent_schema_sources import _require_source_scope
    _require_source_scope();here=Path(__file__).resolve().parent;src=(here/'binary64_rne_i64.hepta').read_bytes();rs=(here/'reference.rs').read_bytes();checked=assemble_program(src);x=z.BitVec('binary64_input_bits',64);status,value,pubs,pubv,helper_checks,all_checks=symbolic(checked,z,x);exp=z.Extract(62,52,x);preds=[('small',z.ULT(exp,1022))]+[(e,exp==e) for e in range(1022,1087)]+[('range',z.And(z.UGE(exp,1087),z.ULE(exp,2046))),('special',exp==2047)];require(len(preds)==68 and len(helper_checks)==5 and len(all_checks)==15,'exact exponent/shift domain differs')
    proofs=[proof(z,'all_inputs_actual_checked_shift_counts_in_range',z.Not(z.And(*[v for _,_,v in helper_checks])),'unsat',x),proof(z,'public_status_and_value_exact_private_pair_projection',z.Or(pubs!=status,pubv!=value),'unsat',x),proof(z,'complete_disjoint_exponent_partition',z.Sum(*[z.If(pred,1,0) for _,pred in preds])!=1,'unsat',x)]
    for i,(e,pred) in enumerate(preds,1):
        if type(e) is int:
            # Exact fixed-exponent projection: free sign and all 52 fraction
            # bits remain symbolic. The preceding disjoint coverage proof
            # establishes this is the entire exponent branch, not sampling.
            branch_bits=z.Concat(z.BitVec('sign_e'+str(e),1),z.BitVecVal(e,11),z.BitVec('fraction_e'+str(e),52))
            bs,bv,_,_,_,_=symbolic(checked,z,branch_bits);rspec,vspec=reference_partition(z,branch_bits,e);condition=z.simplify(z.Or(bs!=rspec,bv!=vspec))
            record=proof(z,'partition_'+str(e)+'_all_sign_fraction_bits_status_and_value',condition,'unsat',branch_bits);record['exact_fixed_exponent_symbolic_projection']=e;proofs.append(record)
        else:
            rspec,vspec=reference_partition(z,x,e);proofs.append(proof(z,'partition_'+str(e)+'_all_sign_fraction_bits_status_and_value',z.And(pred,z.Or(status!=rspec,value!=vspec)),'unsat',x))
        if i%20==0:print('SOURCE_PROOF_PARTITIONS',i,'/',len(preds),flush=True)
    negative=[]
    for label,before,after,e in [
        ('wrong_ties_always_up',b'increment:bool = bool.or(above_half,tie_odd)',b'increment:bool = bool.or(above_half,at_half)',1022),
        ('wrong_negative_min_rejected',b'negative_limit:u64 = const() {"value":9223372036854775808}',b'negative_limit:u64 = const() {"value":9223372036854775807}',1086),
        ('wrong_special_nan_infinity_swap',b'special_status:u32 = select(has_fraction,nan_code,infinity_code)',b'special_status:u32 = select(has_fraction,infinity_code,nan_code)','special')]:
        require(src.count(before)==1,'mutation source seam differs');mut=src.replace(before,after,1);mc=assemble_program(mut);ms,mv,_,_,_,_=symbolic(mc,z,x);ref_s,ref_v=reference_partition(z,x,e);pred=next(p for k,p in preds if k==e);r=proof(z,label,z.And(pred,z.Or(ms!=ref_s,mv!=ref_v)),'sat',x);bits=r['counterexample_bits'];actual=(z.simplify(z.substitute(ms,(x,z.BitVecVal(bits,64)))).as_long(),s64(z.simplify(z.substitute(mv,(x,z.BitVecVal(bits,64)))).as_long()));want=oracle(bits);require(actual!=want,'mutant counterexample fails independent oracle');r.update(mutated_core=pin(mc.canonical_bytes),actual_symbolic_mutated_status_value=actual,independent_oracle_status_value=want,mutated_native_executed=False);negative.append(r)
    before=b'right_count:u64 = select(right_domain,right_unclamped,one)';after=b'right_count:u64 = select(right_domain,right_unclamped,right_unclamped)';require(src.count(before)==1,'shift mutation seam differs');mc=assemble_program(src.replace(before,after,1));_,_,_,_,mchecks,_=symbolic(mc,z,x);r=proof(z,'wrong_unclamped_shift_guard',z.Not(z.And(*[v for _,_,v in mchecks])),'sat',x);r.update(mutated_core=pin(mc.canonical_bytes),mutated_native_executed=False);negative.append(r)
    print('SOURCE_PROOFS',len(proofs),'UNSAT',len(negative),'SAT_MUTANT_CONTROLS',flush=True)
    edges,ties,strata,randoms=datasets();inputs=edges+ties+strata+randoms;want=[oracle(x) for x in inputs];literal=[(0,(0,0)),(SIGN,(0,0)),(0x3fe0000000000000,(0,0)),(SIGN|0x3fe0000000000000,(0,0)),(0x3ff8000000000000,(0,2)),(SIGN|0x3ff8000000000000,(0,-2)),(0x4004000000000000,(0,2)),(SIGN|0x4004000000000000,(0,-2)),(0x43dfffffffffffff,(0,SIGN-1024)),(SIGN|0x43e0000000000000,(0,-SIGN)),(0x43e0000000000000,(3,0)),(SIGN|0x43e0000000000001,(3,0)),(INF,(2,0)),(SIGN|INF,(2,0)),(INF+1,(1,0)),(SIGN|INF|FRAC,(1,0))];require(all(oracle(b)==v for b,v in literal),'literal independent oracle differs')
    # Both public wrappers independently exercised. No invalid input traps;
    # status/value is explicit deterministic output for all bit patterns.
    vm=[]
    for b in edges+ties+randoms[-128:]:
        ss=execute_program(checked,STATUS,[b]);vv=execute_program(checked,VALUE,[b]);require(ss['status']==vv['status']=='returned' and (ss['result'],vv['result'])==oracle(b),'actual public VM differs');vm.append((b,ss['result'],vv['result']))
    out.mkdir(mode=0o700);reference=out/'rust_reference';compile=subprocess.run([str(rust),'--edition=2024','-C','opt-level=2',str(here/'reference.rs'),'-o',str(reference)],capture_output=True,timeout=45);require(compile.returncode==0,'actual independent Rust reference compile failed '+compile.stderr.decode(errors='replace')[-300:]);input_bytes=b''.join(struct.pack('<Q',b) for b in inputs);rr=subprocess.run([str(reference)],input=input_bytes,capture_output=True,timeout=20);require(rr.returncode==0 and len(rr.stdout)==12*len(inputs),'actual Rust reference output extent differs');rust_rows=list(struct.iter_unpack('<Iq',rr.stdout));require(rust_rows==want,'actual Rust f64::round_ties_even and explicit range reference differs from independent integer oracle')
    image=emit_program_machine(checked);t,info=inspect_object(image.object_bytes,62);require(t==image.text_bytes and image.core_sha256==checked.sha256 and set(image.exports)=={STATUS,VALUE},'actual emitted x64 object differs');obj=out/'binary64_rne_i64.x86_64.o';shared=out/'binary64_rne_i64.x86_64.so';ol=[];sl=[];obj_receipt=compile_program_machine(image,program=checked,output=obj,kind='object',linker='/missing/no-linker',command_log=ol,timeout_seconds=20);require(obj.read_bytes()==image.object_bytes and not ol and obj_receipt['claims']['direct_machine_code'] and not obj_receipt['claims']['external_linker_used'] and all(not obj_receipt['claims'][k] for k in ('llvm_ir_used','llvm_codegen_used','assembler_used','rust_codegen_used','c_codegen_used','fallback_used')),'stock direct object claim differs');shared_receipt=compile_program_machine(image,program=checked,output=shared,kind='shared',linker='ld',command_log=sl,timeout_seconds=20);require(shared_receipt['claims']['external_linker_used'] and shared_receipt['claims']['direct_machine_code'] and not shared_receipt['claims']['assembler_used'] and not shared_receipt['claims']['llvm_codegen_used'],'stock linkage claims differ')
    binding=bind_linked_text(obj.read_bytes(),shared.read_bytes());symbols=inspect_symbols(shared.read_bytes());lrows,lnames,ldata,lst=elf(shared.read_bytes(),62,3);text_off=lrows[lnames.index('.text')][4];binding_negative=[]
    for label,off in [('wrong_nonrelocation_byte',text_off),('wrong_relocated_call_target',text_off+binding['original_7_relocations'][0]['object_text_offset'])]:
        changed=bytearray(shared.read_bytes());changed[off]^=1
        try:bind_linked_text(obj.read_bytes(),bytes(changed))
        except ValueError as e:binding_negative.append({'case':label,'actual_refusal':str(e),'mutated_native_executed':False})
        else:raise ValueError('linked text mutation unexpectedly bound')
    request=out/'PRIVATE_CHILD_INPUT.json';request.write_bytes(wire({'shared':str(shared.resolve()),'shared_pin':pin(shared.read_bytes()),'symbols':{k:pin(v) for k,v in symbols.items()},'inputs':inputs}));proc=subprocess.run([sys.executable,'-I','-B',str(Path(__file__).resolve()),'--child',str(request)],capture_output=True,timeout=30);require(proc.returncode==0,'actual x64 child failed '+proc.stderr.decode(errors='replace')[-350:]);observed=json.loads(proc.stdout);actual=[tuple(v) for v in observed['results']];require(actual==want==rust_rows and observed['loaded_entire_linked_text_pre_post']==binding['linked_text'],'actual HIA machine differs from both independent references');require(all(observed['loaded_symbols_pre_post'][k]['loaded_symbol_pre_post']==pin(v) for k,v in symbols.items()),'loaded symbols differ')
    arm=emit_program_aarch64_direct(checked);at,ai=inspect_object(arm.object_bytes,183);require(at==arm.text_bytes and arm.core_sha256==checked.sha256 and set(arm.exports)=={STATUS,VALUE},'actual A64 object differs');ap=out/'binary64_rne_i64.aarch64.o';ap.write_bytes(arm.object_bytes)
    archive=out/'MACHINE_ARTIFACTS.zip';members={obj.name:obj.read_bytes(),shared.name:shared.read_bytes(),ap.name:ap.read_bytes()}
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as zz:
        for name,b in sorted(members.items()):
            zi=zipfile.ZipInfo(name,(2026,12,24,0,0,0));zi.external_attr=0o100644<<16;zi.compress_type=zipfile.ZIP_DEFLATED;zz.writestr(zi,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(archive) as zz:require(zz.namelist()==sorted(members) and all(zz.read(k)==v for k,v in members.items()),'artifact archive byte readback differs')
    rows=[(b,s,v) for b,(s,v) in zip(inputs,actual)];def_rows=lambda values:pin(b''.join(struct.pack('<QIq',*r) for r in values));obj_receipt=dict(obj_receipt);shared_receipt=dict(shared_receipt);obj_receipt.pop('output');shared_receipt.pop('output')
    report={'schema':'hepta.audit.binary64-bitpattern-rne-i64-1549.v1','status':'ACTUAL_ALL_INPUT_SOURCE_PARTITION_PROOFS_AND_X64_RUST_INTEGER_ORACLE_PASS','exact_core':CORE,'exact_tree':TREE,'source':pin(src),'verified_core':pin(checked.canonical_bytes),'proof_solver_version':z.get_version_string(),'proof_solver_library':libpin,'rust_reference_source':pin(rs),'rust_version':version,'rust_compiler_file':pin(rust.read_bytes()),'actual_rust_reference_binary':pin(reference.read_bytes()),'actual_rust_input_bytes':pin(input_bytes),'actual_rust_reference_output_status_value_bytes':pin(rr.stdout),'status_codes':{'ok':0,'nan':1,'infinity':2,'out_of_range':3},'invalid_value_sentinel':0,'actual_core_operations':{f['name']:len(f['blocks'][0]['ops']) for f in checked.as_dict()['functions']},'actual_exponent_partitions':len(preds),'prior_generic_symbolic_partition_run_stopped_after_at_least_20_passed_for_solver_efficiency':True,'fixed_exponent_projection_preserves_all_sign_and_fraction_bits':True,'actual_checked_shift_sites':len(helper_checks),'actual_source_proof_queries':proofs,'actual_source_mutation_sat_controls':negative,'actual_rust_reference_rows':len(inputs),'actual_source_VM_pairs':len(vm),'actual_source_VM_wrapper_calls':2*len(vm),'actual_source_VM_rows':def_rows(vm),'actual_native_input_rows':len(rows),'actual_native_wrapper_calls':2*len(rows),'actual_native_rows':def_rows(rows),'row_encoding':'little-endian u64 bits, u32 status, i64 value','actual_complete_boundary_rows':rows[:len(edges)+len(ties)],'dataset_counts':{'explicit_boundary':len(edges),'ties_adjacent':len(ties),'all_exponent_fraction_strata':len(strata),'seeded_random':len(randoms)},'actual_status_distribution':dict(collections.Counter(s for s,v in actual)),'actual_literal_oracle_controls':literal,'actual_x64_object':pin(obj.read_bytes()),'actual_x64_object_structure':info,'actual_x64_stock_object_receipt_without_private_output':obj_receipt,'actual_x64_shared':pin(shared.read_bytes()),'actual_x64_stock_shared_receipt_without_private_output':shared_receipt,'actual_independent_linked_relocation_binding':binding,'actual_link_binding_negative_controls':binding_negative,'actual_loaded_entire_text_pre_post':observed['loaded_entire_linked_text_pre_post'],'actual_loaded_symbols_pre_post':observed['loaded_symbols_pre_post'],'actual_A64_object_only_not_executed':pin(ap.read_bytes()),'actual_A64_object_structure':ai,'actual_machine_archive':pin(archive.read_bytes()),'artifact_members':{k:pin(v) for k,v in members.items()},'typed_hia_FP_ABI':False,'rust_typed_FP_reference_only':True,'native_owner_install_or_production_executed':False,'native_mutated_code_executed':False,'whole_language_backend_refinement_proved':False}
    raw=wire(report);require(not any(s in raw for s in (b'/workspace/',b'/home/',b'/tmp/')),'unexpected private paths in report');zipped=gzip.compress(raw,compresslevel=9,mtime=0);(out/'ACTUAL_RNE_I64_REPORT.json.gz').write_bytes(zipped);summary={k:v for k,v in report.items() if k not in ('actual_complete_boundary_rows','actual_source_proof_queries','actual_source_mutation_sat_controls','actual_x64_stock_object_receipt_without_private_output','actual_x64_stock_shared_receipt_without_private_output')};summary.update({'actual_source_UNSAT_queries':len(proofs),'actual_source_SAT_mutants':len(negative),'actual_mutant_counterexamples':[{k:v for k,v in m.items() if k!='query_smt2'} for m in negative],'raw_report':pin(raw),'compressed_report':pin(zipped)});(out/'PUBLIC_SUMMARY.json').write_bytes(wire(summary));_require_source_scope();require(not git(core,'status','--short'),'source changed');print(json.dumps(summary,sort_keys=True),flush=True)
if __name__=='__main__':main()
