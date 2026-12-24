#!/usr/bin/env python3
"""Actual finite binary64 HIA compact JSON length and original Rust differential."""
import argparse,collections,ctypes,gzip,hashlib,json,platform,random,resource,shutil,struct,subprocess,sys,zipfile
from pathlib import Path
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04';SIGN=1<<63;FRAC=(1<<52)-1;INF=0x7ff<<52;MASK=(1<<64)-1
EXPORTS=('decimal_sig','decimal_exp','decimal_last','decimal_has_last','json_finite_length')
RUNTIME='85b924cbff58002735a45a6c1c91338e5e89731f';RUNTIME_RAW_SHA='ebf19ac953a9118a087c028702413e88b4346c92d62193c18ed4e04746cbea80'
ZMIJ_SHA='0bdb8cd6a8835af08b5ca60956df283732f1b5aa940c750b1ec5dc78bf245b61'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def require(ok,why):
    if not ok:raise ValueError(why)
def wire(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def git(r,*a):return subprocess.check_output(['git','-C',str(r),*a])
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
    require(set(out)==set(EXPORTS),'exact two loaded public functions required');return out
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
    types=(ctypes.c_uint64,ctypes.c_int64,ctypes.c_uint64,ctypes.c_uint8,ctypes.c_uint32)
    for name,t in zip(EXPORTS,types):
        fn=getattr(lib,name);fn.argtypes=[ctypes.c_uint64];fn.restype=t;addr=ctypes.cast(fn,ctypes.c_void_p).value;require(type(addr) is int and addr>0,'loaded function missing');payload=symbols[name];require(ctypes.string_at(addr,len(payload))==payload and pin(payload)==cfg['symbols'][name],'loaded symbol differs')
        if name==EXPORTS[0]:base=addr-(entry['value']-lrows[lt][3]);require(ctypes.string_at(base,len(linked))==linked,'complete loaded linked text differs')
        perm=None
        for line in Path('/proc/self/maps').read_text().splitlines():
            fields=line.split(maxsplit=5);lo,hi=[int(v,16) for v in fields[0].split('-')]
            if lo<=addr and addr+len(payload)<=hi:perm=fields[1];break
        require(perm and perm[0]=='r' and perm[2]=='x' and perm[1]!='w','loaded symbol RX differs');fns[name]=(fn,addr,payload);meta[name]={'loaded_symbol_pre_post':pin(payload),'mapping_permissions':perm}
    results=[tuple(fns[n][0](b) for n in EXPORTS) for b in cfg['inputs']]
    require(p.read_bytes()==raw and ctypes.string_at(base,len(linked))==linked and all(ctypes.string_at(addr,len(payload))==payload for _,addr,payload in fns.values()),'loaded text changed')
    print(json.dumps({'actual':results,'loaded_symbols_pre_post':meta,'loaded_entire_linked_text_pre_post':pin(linked)},sort_keys=True,separators=(',',':')),flush=True)
def pow10_k(k):
    n=10**max(k,0);d=10**max(-k,0);e=n.bit_length()-d.bit_length()
    if (n<d<<e if e>=0 else (n<<(-e))<d):e-=1
    shift=127-e;t=(n<<shift)//d if shift>=0 else n//(d<<(-shift));return t,e
def floor_log10(n,d):
    k=len(str(n))-len(str(d))
    def ge(k):return n>=d*10**k if k>=0 else n*10**(-k)>=d
    if not ge(k):k-=1
    require(ge(k) and not ge(k+1),'independent rational floor log10 failure');return k
def domain_audit():
    # Independent integer log/exponent and arithmetic bound checks over every
    # possible normal exponent/regular flag, plus complete subnormal exponent.
    counts=collections.Counter();ks=[];shifts=[];max_integral=0;min_integral=1<<60;powtab={k:pow10_k(k) for k in range(-293,325)}
    def parameters(raw,regular):
        b=raw-1075;d=(b*315653-(0 if regular else 131072))>>20;k=-d-1;powvalue,pow_e=powtab[k];s=b+((k*217707)>>16)+7
        n=2**max(b,0);den=2**max(-b,0)
        if not regular:n*=3;den*=4
        require(d==floor_log10(n,den) and ((k*217707)>>16)==pow_e,'biased logarithm differs from exact rational floor');require(3<=s<=7 and (not regular or s<=6),'original shift domain differs');require(0<=7-s<64 and (FRAC|(1<<52))<<s<1<<64,'half/scaled shift exceeds exact width');return d,k,s,powvalue
    for raw in range(1,2047):
        for regular in (False,True):
            d,k,s,pv=parameters(raw,regular);ks.append(k);shifts.append(s);counts['regular' if regular else 'nonregular']+=1
            mn=(1<<52)+int(regular);mx=(1<<53)-1 if regular else 1<<52;lo=(pv*(mn<<s))>>134;hi=((pv*(mx<<s))>>134)+1
            require(0<lo<=hi<10**16,'normal sig bound failed');min_integral=min(min_integral,lo);max_integral=max(max_integral,hi)
    d,k,s,pv=parameters(1,True);lower_frac_three=(pv*(3<<s))>>134;sub_upper_integral=((pv*(FRAC<<s))>>134)+1;require(lower_frac_three>=1 and sub_upper_integral*10+10<10**17 and sub_upper_integral*10+10<1<<62,'subnormal normalization product bound fails')
    return {'actual_independent_exact_rational_exponent_flag_rows':sum(counts.values()),'rows_by_regular_flag':dict(counts),'pow10_lookup_range':[min(ks),max(ks)],'scaled_shift_range':[min(shifts),max(shifts)],'normal_integral_lower_bound':min_integral,'normal_integral_upper_bound':max_integral,'subnormal_original_integral_lower_bound_for_frac_at_least_three':lower_frac_three,'subnormal_pre_normalization_integer_upper_bound':sub_upper_integral*10+10,'subnormal_final_significand_below_1e16_after_div10':True,'initial_overstrict_pre_normalization_1e16_bound_refused_actual_original_can_reach_2_2e16':True,'normalization_grows_positive_integer_by_10_until_1e15_at_most_15_steps':True,'trailing_decimal_zero_divisibility_count_bounded_by_16_for_positive_sig_lt_1e16':True,'first_two_subnormal_fractions_required_in_actual_native_fixture':True}
def independent_model(bits,table):
    sign=bits>>63;raw=(bits>>52)&2047;frac=bits&FRAC
    if raw==2047:return (0,0,0,0,0xffffffff)
    if raw==0 and frac==0:return (0,0,0,0,3+sign)
    reg=(raw==0 or frac!=0);m=frac if raw==0 else frac|(1<<52);e=max(1,raw)-1075;d=(e*315653-(0 if reg else 131072))>>20;k=-d-1;s=e+((k*217707)>>16)+7;p=table[k]* (m<<s) # independent arbitrary-precision full product
    h=p>>128;lo=(p>>64)&MASK;integral=h>>6;fractional=((h<<58)|(lo>>6))&MASK;half=(table[k]>>64)>>(7-s)
    if reg:half+=1-(m&1)
    up=fractional+half>MASK;down=(half if reg else half>>1)>fractional;integral+=int(up)
    if reg:digit=2 if fractional==(1<<62) else (fractional*10+(1<<63)+6)>>64
    else:digit=max((fractional*10+(1<<63)-1)>>64,((((fractional-(half>>1))&MASK)*10+MASK)>>64))
    has=not(up or down)
    if raw==0:
        ds=integral*10+(digit if has else 0);require(ds>0,'independent subnormal numerator zero');steps=0
        while ds<10**15:ds*=10;d-=1;steps+=1;require(steps<=15,'subnormal normalization exceeds arithmetic bound')
        integral,digit=divmod(ds,10);has=digit!=0
    require(0<integral<10**16,'independent significand outside exact length derivation');extra=integral>=10**15;de=d+15+int(extra);tz=len(str(integral))-len(str(integral).rstrip('0'));digits=int(extra)+(17 if has else 16-tz)-1
    if -5<=de<=15:
        body=de+3 if digits-1<=de else digits+1 if de>=0 else 1-de+digits
    else:body=digits+int(digits>1)+2+len(str(abs(de)))
    return integral,d,digit,int(has),body+sign
def datasets():
    rng=random.Random(0x4849415a4d494a31);mags=[0,1,2,3,4,5,9,10,FRAC-1,FRAC,1<<52,(1<<52)+1,0x3fb999999999999a,0x3fefffffffffffff,0x3ff0000000000000,0x3ff0000000000001,0x3ff8000000000000,0x4000000000000000,0x4330000000000000,0x43e0000000000000,INF-2,INF-1,INF,INF+1,INF+(1<<51),0x7fffffffffffffff];edges=[m|s for s in (0,SIGN) for m in mags];powers=[]
    for e in range(1,2047):
        center=e<<52
        for s in (0,SIGN):powers += [s|(center-1),s|center,s|(center+1)]
    strata=[s|(e<<52)|f for s in (0,SIGN) for e in range(2047) for f in (0,1,1<<51,FRAC)];dec_boundary=[]
    for e in range(-324,309):
        y=float('1e'+str(e));b=struct.unpack('<Q',struct.pack('<d',y))[0]
        if b<INF:
            for adj in (-1,0,1):
                if 0<=b+adj<INF:
                    for s in (0,SIGN):dec_boundary.append(s|(b+adj))
    randoms=[rng.getrandbits(64) for _ in range(32768)];subnorm=[s|rng.randrange(1,1<<52) for s in (0,SIGN) for _ in range(2048)]
    return [('explicit_boundary',edges),('all_normal_exponent_adjacent_power',powers),('all_exponent_fraction_strata',strata),('decimal_notation_power_neighbors',dec_boundary),('seeded_random',randoms),('targeted_subnormals',subnorm)]
def prepare_reference(core_runtime,rust,deps,zmijsrc,here,out):
    rdir=out/'rust-reference';rdir.mkdir(mode=0o700);orig=zmijsrc/'lib.rs';source=orig.read_bytes();require(pin(source)['sha256']==ZMIJ_SHA,'original zmij pin differs')
    support={}
    for name,sha in [('traits.rs','c88b2b8282b423cd925f1999e2de9b03cef4d5d4d17b035d20c0708a5692a935'),('stdarch_x86.rs','b19b4c54f0c08c92f96d18c152f796d85cc17f9e6195f3e7d5612f05f28836fb')]:
        data=(zmijsrc/name).read_bytes();require(pin(data)['sha256']==sha,'exact upstream support source mismatch');(rdir/name).write_bytes(data);support[name]=pin(data)
    adapter=(here/'observe_zmij.rs').read_bytes();(rdir/'lib.rs').write_bytes(source+b'\n'+adapter);require((rdir/'lib.rs').read_bytes()[:len(source)]==source,'upstream observer source preimage changed');rlib=rdir/'libzmij_observed.rlib';a=subprocess.run([str(rust),'--crate-name','zmij_observed','--crate-type','rlib','--edition=2021','-C','opt-level=2',str(rdir/'lib.rs'),'-o',str(rlib)],capture_output=True,timeout=60);require(a.returncode==0,'actual original-source observer compile failed '+a.stderr.decode(errors='replace')[-600:])
    runtime_source=git(core_runtime,'show',RUNTIME+':src/utils/json_size.rs');require(pin(runtime_source)['sha256']==RUNTIME_RAW_SHA,'exact original Runtime count writer source differs')
    main=(here/'reference_main.rs').read_bytes();(rdir/'reference.rs').write_bytes(runtime_source+b'\n'+main);require((rdir/'reference.rs').read_bytes()[:len(runtime_source)]==runtime_source,'original Runtime writer source changed')
    serde=deps/'libserde-118c52b665721634.rlib';sj=deps/'libserde_json-8849f628d43092a6.rlib';require(pin(serde.read_bytes())['sha256']=='d536a503f11129ba186aaf8ed93720e0f504a10586241b80ab2f9018d98ff301' and pin(sj.read_bytes())['sha256']=='7ca749603d0c4b13be281380ccabd789dc1f16771b40e0422c81bfb822bdf9a4','exact original serde dependencies differ');fp=deps.parent/'.fingerprint/serde_json-8849f628d43092a6/lib-serde_json.json';f=json.loads(fp.read_bytes());require(json.loads(f['features'])==['alloc','default','float_roundtrip','raw_value','std'],'original serde_json features differ');require('zmij' in [d[1] for d in f['deps']],'original serde_json dependency differs')
    ref=rdir/'reference';b=subprocess.run([str(rust),'--edition=2021','-C','opt-level=2','-L','dependency='+str(deps),'--extern','serde='+str(serde),'--extern','serde_json='+str(sj),'--extern','zmij_observed='+str(rlib),str(rdir/'reference.rs'),'-o',str(ref)],capture_output=True,timeout=60);require(b.returncode==0,'actual exact Runtime writer compile failed '+b.stderr.decode(errors='replace')[-600:])
    return ref,{'rust_version':subprocess.check_output([str(rust),'--version']).decode().strip(),'rust_compiler':pin(rust.read_bytes()),'original_zmij_1_0_23_source':pin(source),'original_zmij_support_sources':support,'append_only_observer_source':pin(adapter),'actual_augmented_observer_source':pin((rdir/'lib.rs').read_bytes()),'actual_observer_rlib':pin(rlib.read_bytes()),'original_runtime_commit':RUNTIME,'original_runtime_json_size_source':pin(runtime_source),'append_only_reference_main_source':pin(main),'actual_augmented_runtime_reference_source':pin((rdir/'reference.rs').read_bytes()),'actual_reference_executable':pin(ref.read_bytes()),'actual_serde_rlib':pin(serde.read_bytes()),'actual_serde_json_1_0_151_rlib':pin(sj.read_bytes()),'actual_serde_json_features':json.loads(f['features']),'both_original_source_prefixes_exact':True,'observer_original_to_decimal_not_replaced':True}
def read_reference(ref,vals):
    buffer=b''.join(struct.pack('<Q',x) for x in vals);p=subprocess.run([str(ref)],input=buffer,capture_output=True,timeout=60);require(p.returncode==0,'actual original Rust reference failed '+p.stderr.decode(errors='replace')[-450:]);at=0;rows=[];strings=[]
    for x in vals:
        require(at+30<=len(p.stdout),'Rust ref input row truncated');sig,e,digit,has,n,nb=struct.unpack_from('<QqQBIB',p.stdout,at);at+=30;require(at+nb<=len(p.stdout),'Rust reference output row extent');s=p.stdout[at:at+nb];at+=nb;require((n==0xffffffff and nb==0) or (n==nb and nb>0),'original actual compact writer byte count mismatch');rows.append((sig,e,digit,has,n));strings.append(s)
    require(at==len(p.stdout),'Rust ref trailing output bytes');return rows,strings,{'input':pin(buffer),'actual_original_Rust_output':pin(p.stdout)}
def main():
    p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path);p.add_argument('--runtime',type=Path);p.add_argument('--rustc',type=Path);p.add_argument('--deps',type=Path);p.add_argument('--zmij-src',type=Path);p.add_argument('--limbs',type=Path);p.add_argument('--output',type=Path);p.add_argument('--child',type=Path);a=p.parse_args()
    if a.child:child(a.child);return
    core=a.hepta.resolve(strict=True);runtime=a.runtime.resolve(strict=True);rust=a.rustc.resolve(strict=True);deps=a.deps.resolve(strict=True);zmijsrc=a.zmij_src.resolve(strict=True);here=Path(__file__).resolve().parent;out=a.output.absolute();require(out.parent.resolve(strict=True)==out.parent and not out.exists() and not out.is_relative_to(core) and not out.is_relative_to(runtime),'fresh external output required');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact clean source required');require(platform.system()=='Linux' and platform.machine() in ('x86_64','amd64'),'actual x64 host required')
    sys.path.insert(0,str(here));from generate_full import build
    sys.path.insert(0,str(core));from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import execute_program
    from hepta.hia_program_native import emit_program_machine,compile_program_machine
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
    from tools.check_hia_agent_schema_sources import _require_source_scope
    _require_source_scope();source=build(a.limbs,here/'decimal_suffix.inc');require(source==(here/'binary64_json_finite_length.hepta').read_bytes(),'exact full generated source mismatch');checked=assemble_program(source);bounds=domain_audit();print('EXACT_INTEGER_DOMAIN_AUDIT',bounds,flush=True);table={k:pow10_k(k)[0] for k in range(-293,325)};groups=datasets();vals=[x for _,v in groups for x in v];wanted=[independent_model(x,table) for x in vals];out.mkdir(mode=0o700)
    ref,refinfo=prepare_reference(runtime,rust,deps,zmijsrc,here,out);original,strings,reference_trace=read_reference(ref,vals)
    mismatch=[(i,vals[i],wanted[i],original[i],strings[i].decode()) for i in range(len(vals)) if wanted[i]!=original[i]]
    if mismatch:
        (out/'FIRST_DIFFERENTIAL_FAILURES.json').write_bytes(wire(mismatch[:50]));raise ValueError('independent integer model vs exact upstream writer/decomposition mismatch '+str(mismatch[:4]))
    print('ACTUAL_RUST_ORIGINAL_DIFFERENTIAL_ROWS',len(vals),'PASS',flush=True)
    vm_vals=groups[0][1]+groups[3][1][::16]+groups[4][1][-128:]+groups[5][1][-64:];vm=[]
    for x in vm_vals:
        results=[]
        for name in EXPORTS:
            r=execute_program(checked,name,[x]);require(r['status']=='returned','actual stock source VM trapped');results.append(int(r['result']))
        require(tuple(results)==independent_model(x,table),'actual stock source VM differs '+hex(x));vm.append((x,*results))
    print('ACTUAL_VM_ROWS',len(vm_vals),'PASS',flush=True)
    old=json.loads((here/'ORIGINAL_AGENT_FORMAT_COMPARISON.json').read_bytes());require(old['different_length']>=3 and old['different_bytes']>=3,'existing Agent formatter actual distinction evidence missing');old_reference_rows=[]
    for row in old['rows']:
        n=independent_model(row['bits'],table)[4];require(n==row['exact_Rust_Value_compact_count'],'existing formatter comparison differs from new serde length model');old_reference_rows.append({'bits':row['bits'],'new_length':n,'existing_agent_length':row['original_agent_formatter_source_VM_count']})
    im=emit_program_machine(checked);text,info=inspect_object(im.object_bytes,62);require(text==im.text_bytes and im.core_sha256==checked.sha256 and set(im.exports)==set(EXPORTS),'exact emitted x64 object differs');obj=out/'binary64_json_finite_length.x86_64.o';shared=out/'binary64_json_finite_length.x86_64.so';ol=[];sl=[];rr=compile_program_machine(im,program=checked,output=obj,kind='object',linker='/missing/no-linker',command_log=ol,timeout_seconds=20);require(obj.read_bytes()==im.object_bytes and not ol and rr['claims']['direct_machine_code'] and not rr['claims']['external_linker_used'] and all(not rr['claims'][k] for k in ('llvm_ir_used','llvm_codegen_used','assembler_used','rust_codegen_used','c_codegen_used','fallback_used')),'stock direct object claims differ');sr=compile_program_machine(im,program=checked,output=shared,kind='shared',linker='ld',command_log=sl,timeout_seconds=20);require(sr['claims']['direct_machine_code'] and sr['claims']['external_linker_used'] and not sr['claims']['assembler_used'],'stock linker claims differ')
    binding=bind_linked_text(obj.read_bytes(),shared.read_bytes());symbols=inspect_symbols(shared.read_bytes());req=out/'PRIVATE_CHILD_INPUT.json';req.write_bytes(wire({'shared':str(shared.resolve()),'shared_pin':pin(shared.read_bytes()),'symbols':{k:pin(v) for k,v in symbols.items()},'inputs':vals}));actual=subprocess.run([sys.executable,'-I','-B',str(Path(__file__).resolve()),'--child',str(req)],capture_output=True,timeout=75);require(actual.returncode==0,'isolated actual x64 scalar child failed '+actual.stderr.decode(errors='replace')[-450:]);observed=json.loads(actual.stdout);native=[tuple(r) for r in observed['actual']]
    mismatch=[(i,vals[i],wanted[i],native[i],original[i],strings[i].decode()) for i in range(len(vals)) if wanted[i]!=native[i]]
    if mismatch:
        (out/'FIRST_NATIVE_DIFFERENTIAL_FAILURES.json').write_bytes(wire(mismatch[:50]));raise ValueError('actual x64 machine vs exact oracle mismatch '+str(mismatch[:4]))
    require(native==wanted==original and observed['loaded_entire_linked_text_pre_post']==binding['linked_text'],'actual bound machine differential mismatch');require(all(observed['loaded_symbols_pre_post'][n]['loaded_symbol_pre_post']==pin(v) for n,v in symbols.items()),'loaded symbol binding mismatch')
    arm=emit_program_aarch64_direct(checked);at,ai=inspect_object(arm.object_bytes,183);require(at==arm.text_bytes and arm.core_sha256==checked.sha256 and set(arm.exports)==set(EXPORTS),'actual A64 object differs');ap=out/'binary64_json_finite_length.aarch64.o';ap.write_bytes(arm.object_bytes)
    archive=out/'MACHINE_ARTIFACTS.zip';members={obj.name:obj.read_bytes(),shared.name:shared.read_bytes(),ap.name:ap.read_bytes()}
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as zz:
        for n,b in sorted(members.items()):
            zi=zipfile.ZipInfo(n,(2026,12,24,0,0,0));zi.external_attr=0o100644<<16;zi.compress_type=zipfile.ZIP_DEFLATED;zz.writestr(zi,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(archive) as zz:require(zz.namelist()==sorted(members) and all(zz.read(k)==v for k,v in members.items()),'artifact archive members differ')
    packed=lambda rows:pin(b''.join(struct.pack('<QQqQBI',*r) for r in rows));all_rows=[(x,*r) for x,r in zip(vals,native)];finite=sum(v[4]!=0xffffffff for v in native)
    report={'schema':'hepta.audit.binary64-full-finite-serde-json-length-1549.v1','status':'ACTUAL_COMPLETE_FINITE_ALGORITHM_RUST_DECOMPOSITION_WRITER_AND_X64_DIFFERENTIAL_PASS','exact_core':CORE,'exact_tree':TREE,'source':pin(source),'verified_core':pin(checked.canonical_bytes),'operations':sum(len(b['ops']) for f in checked.as_dict()['functions'] for b in f['blocks']),'functions':len(checked.as_dict()['functions']),'stage1_exact_limb_source':pin(a.limbs.read_bytes()),'actual_initial_SSA_duplicate_rejected_and_source_corrected':True,'earlier_zero_sentinel_aligned_to_original_Runtime_unsupported_0xffffffff':True,'independent_exact_numeric_domain_bounds':bounds,'actual_exact_original_Rust_reference':refinfo,'actual_Rust_original_reference_trace':reference_trace,'actual_dataset_counts':{k:len(v) for k,v in groups},'actual_total_inputs':len(vals),'actual_finite_inputs':finite,'actual_nonfinite_refusals':len(vals)-finite,'actual_original_Rust_writer_and_private_decomposition_rows':len(original),'actual_original_stock_source_VM_rows':len(vm),'actual_original_stock_source_VM_calls':5*len(vm),'actual_VM_row_digest':packed(vm),'actual_stock_x64_native_input_rows':len(native),'actual_stock_x64_native_scalar_calls':5*len(native),'actual_native_row_digest':packed(all_rows),'row_encoding':'little-endian u64 bits, u64 decimal sig, i64 decimal exp, u64 last digit, u8 has_last, u32 compact byte length','actual_complete_explicit_boundary_rows':[{'bits':x,'decomposition_and_length':list(r),'original_writer_bytes':s.decode()} for x,r,s in zip(vals[:len(groups[0][1])],native,strings)],'actual_Rust_serde_json_Value_length_distribution':dict(collections.Counter(v[4] for v in native)),'actual_preexisting_Agent_formatter_discrepancies':{'report':pin((here/'ORIGINAL_AGENT_FORMAT_COMPARISON.json').read_bytes()),'different_length':old['different_length'],'different_bytes':old['different_bytes'],'new_length_matches_Rust_on_original_comparison_rows':old_reference_rows},'actual_x64_object':pin(obj.read_bytes()),'actual_x64_structure':info,'actual_x64_linked_shared':pin(shared.read_bytes()),'actual_linked_relocation_binding':binding,'actual_loaded_entire_linked_text_pre_post':observed['loaded_entire_linked_text_pre_post'],'actual_loaded_symbols_pre_post':observed['loaded_symbols_pre_post'],'actual_A64_object_only_not_executed':pin(ap.read_bytes()),'actual_A64_structure':ai,'actual_archive':pin(archive.read_bytes()),'artifact_members':{k:pin(v) for k,v in members.items()},'typed_HIA_FP_ABI':False,'current_Agent_formatter_replaced':False,'owner_install_or_production_executed':False,'whole_backend_refinement_proved':False}
    raw=wire(report);require(not any(s in raw for s in (b'/workspace/',b'/home/',b'/tmp/')),'unexpected private paths in report');z=gzip.compress(raw,compresslevel=9,mtime=0);(out/'ACTUAL_FULL_FINITE_JSON_LENGTH.json.gz').write_bytes(z);summary={k:v for k,v in report.items() if k not in ('actual_complete_explicit_boundary_rows','actual_linked_relocation_binding')};summary.update({'actual_linked_relocation_count':len(binding['original_relocations']),'raw_report':pin(raw),'compressed_report':pin(z)});(out/'PUBLIC_SUMMARY.json').write_bytes(wire(summary));_require_source_scope();require(not git(core,'status','--short'),'source changed');print(json.dumps(summary,sort_keys=True),flush=True)
if __name__=='__main__':main()
