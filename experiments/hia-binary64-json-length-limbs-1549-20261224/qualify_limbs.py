#!/usr/bin/env python3
"""Stock HIA limb and compressed power-of-ten source/actual scalar qualification."""
import argparse,collections,ctypes,gzip,hashlib,json,platform,random,resource,struct,subprocess,sys,zipfile
from pathlib import Path
CORE='50fa70272c8f5528172b644b21d3d5630890e451';TREE='7525e5bbc2edd81efe5c127950244954aa06df04';MASK=(1<<64)-1
EXPORTS=('mul128_hi','mul128_lo','muladd128_hi','mul192_hi','mul192_lo','pow10_hi','pow10_lo')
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
    cfg=json.loads(Path(req).read_bytes());resource.setrlimit(resource.RLIMIT_CPU,(30,30));resource.setrlimit(resource.RLIMIT_AS,(256<<20,256<<20));resource.setrlimit(resource.RLIMIT_NOFILE,(64,64));p=Path(cfg['shared']).resolve(strict=True);raw=p.read_bytes();require(pin(raw)==cfg['shared_pin'],'linked artifact differs');symbols=inspect_symbols(raw);lrows,lnames,ldata,lst=elf(raw,62,3);lt=lnames.index('.text');linked=ldata(lt);entry=next(v for v in symbol_table(lrows,lnames,ldata,lst,'.dynsym') if v['name']==EXPORTS[0]);lib=ctypes.CDLL(str(p));fns={};meta={};base=None
    for name in EXPORTS:
        n=1 if name.startswith('pow10') else 2 if name.startswith('mul128') else 3;fn=getattr(lib,name);fn.argtypes=[ctypes.c_int64] if name.startswith('pow10') else [ctypes.c_uint64]*n;fn.restype=ctypes.c_uint64;addr=ctypes.cast(fn,ctypes.c_void_p).value;require(type(addr) is int and addr>0,'loaded symbol missing');payload=symbols[name];require(ctypes.string_at(addr,len(payload))==payload and pin(payload)==cfg['symbols'][name],'loaded symbol mismatch')
        if name==EXPORTS[0]:base=addr-(entry['value']-lrows[lt][3]);require(ctypes.string_at(base,len(linked))==linked,'loaded entire linked text differs')
        perm=None
        for line in Path('/proc/self/maps').read_text().splitlines():
            fields=line.split(maxsplit=5);lo,hi=[int(x,16) for x in fields[0].split('-')]
            if lo<=addr and addr+len(payload)<=hi:perm=fields[1];break
        require(perm and perm[0]=='r' and perm[2]=='x' and perm[1]!='w','loaded RX missing');fns[name]=(fn,addr,payload);meta[name]={'loaded_symbol_pre_post':pin(payload),'mapping_permissions':perm}
    result={n:[fns[n][0](*args) for args in cfg['inputs'][n]] for n in EXPORTS};require(p.read_bytes()==raw and ctypes.string_at(base,len(linked))==linked and all(ctypes.string_at(addr,len(payload))==payload for _,addr,payload in fns.values()),'loaded byte change')
    print(json.dumps({'actual':result,'loaded_entire_linked_text_pre_post':pin(linked),'loaded_symbols_pre_post':meta},sort_keys=True,separators=(',',':')),flush=True)
def symbolic_linear(checked,z,name,args,abstract_mul=None,abstract_calls=None):
    docs=checked.as_dict();fn=next(f for f in docs['functions'] if f['name']==name);require(len(fn['blocks'])==1 and fn['effects']==['trap'] and all(x['type']=='u64' for x in fn['params']),'exact limb helper interface');block=fn['blocks'][0];require(block['params']==fn['params'] and block['term']['op']=='ret','unexpected limb CFG');env={p['name']:a for p,a in zip(fn['params'],args)};checks=[];actual_mul={};calls=[];ai=0
    for node in block['ops']:
        op=node['op'];vs=[env[n] for n in node['args']];outs=node['out'];attrs=node['attrs'];outnames=[o['name'] for o in outs]
        if op=='call':
            require(attrs=={'function':'mul128'} and abstract_calls is not None and len(outs)==2 and ai<len(abstract_calls),'unexpected abstract inner mul128 call');values=list(abstract_calls[ai]);ai+=1;calls.append((tuple(node['args']),tuple(outnames),values))
        elif op=='const':
            require(len(outs)==1 and set(attrs)=={'value'} and outs[0]['type']=='u64','unexpected const');values=[z.BitVecVal(attrs['value'],64)]
        else:
            require(attrs=={} and len(outs)==1,'unsupported limb operation structure')
            if op=='bit.and':v=vs[0]&vs[1]
            elif op=='bit.or':v=vs[0]|vs[1]
            elif op=='int.shl.checked' or op=='int.shr.checked':
                checks.append(z.ULT(vs[1],64));v=vs[0]<<vs[1] if op=='int.shl.checked' else z.LShR(vs[0],vs[1])
            elif op=='int.add.wrap':v=vs[0]+vs[1]
            elif op=='int.mul.wrap':
                actual_mul[outnames[0]]={'args':tuple(node['args']),'values':tuple(vs),'product':vs[0]*vs[1]}
                require(abstract_mul is None or outnames[0] in abstract_mul,'unexpected limb product');v=vs[0]*vs[1] if abstract_mul is None else abstract_mul[outnames[0]]
            elif op=='compare.lt':v=z.ULT(*vs)
            elif op=='select':v=z.If(*vs)
            else:raise ValueError('unexpected actual limb opcode '+op)
            values=[v]
        require(len(values)==len(outs),'symbolic output arity');env.update(zip(outnames,values))
    if abstract_calls is not None:require(ai==len(abstract_calls),'abstract mul128 call count differs')
    return [env[k] for k in block['term']['values']],checks,env,actual_mul,calls
def prove(z,label,expr):
    s=z.Solver();s.set(timeout=30000);s.add(expr);query=s.to_smt2();r=s.check();require(str(r)=='unsat','actual proof not UNSAT '+label+': '+str(r));return {'name':label,'actual':'unsat','query_smt2':query,'query':pin(query.encode())}
def proofs(checked,z):
    x,y,c=z.BitVecs('x y c',64);a={n:z.BitVec(n,64) for n in ('p00','p01','p10','p11')};(hi,lo),checks,env,mul,_=symbolic_linear(checked,z,'mul128',[x,y],a);require({n:v['args'] for n,v in mul.items()}=={'p00':('x0','y0'),'p01':('x0','y1'),'p10':('x1','y0'),'p11':('x1','y1')},'actual four schoolbook products differ')
    zext=lambda n:z.ZeroExt(64,n);m=(1<<32)-1
    limb_conditions=[x==((env['x1']<<32)|env['x0']),y==((env['y1']<<32)|env['y0'])]+[z.ULE(env[k],m) for k in ('x0','x1','y0','y1')]
    expected=zext(a['p00'])+(zext(a['p01'])<<32)+(zext(a['p10'])<<32)+(zext(a['p11'])<<64)
    results=[prove(z,'actual_32bit_limb_split_reconstruction_and_bounds',z.Not(z.And(*limb_conditions))),prove(z,'all_actual_limb_shift_counts_safe',z.Not(z.And(*checks))),prove(z,'all_abstract_schoolbook_partial_products_carry_reconstruction_mod_128',z.Concat(hi,lo)!=expected)]
    # Exact products follow from 0<=each limb <=2^32-1 and
    # (2^32-1)^2 <2^64. The independently proven modulo-128 carry formula
    # then equals the full x*y since the exact product is <2^128.
    require(m*m<1<<64 and MASK*MASK+MASK<1<<128 and ((1<<128)-1)*MASK<1<<192,'integer product exact bounds')
    ph,pl,lh,ll=z.BitVecs('ph pl lh ll',64);(addhi,),_,_,_,call= symbolic_linear(checked,z,'muladd128',[x,y,c],abstract_calls=[(ph,pl)]);require(call[0][0]==('x','y'),'actual add helper call args differ');expected_add=z.Extract(127,64,z.Concat(ph,pl)+z.ZeroExt(64,c));results.append(prove(z,'all_abstract_mul128_add_hi_carry',addhi!=expected_add))
    (h,l),_,_,_,call=symbolic_linear(checked,z,'mul192',[x,c,y],abstract_calls=[(ph,pl),(lh,ll)]);require([v[0] for v in call]==[('xhi','y'),('xlo','y')],'actual mul192 partial call args differ');full=z.Concat(ph,pl,z.BitVecVal(0,64))+z.ZeroExt(64,z.Concat(lh,ll));results.append(prove(z,'all_abstract_mul192_high128_carry',z.Concat(h,l)!=z.Extract(191,64,full)))
    return results
def oracle(name,args,table):
    if name.startswith('pow10'):return table.get(args[0],(0,0))[0 if name.endswith('hi') else 1]
    if name.startswith('mul128'):
        t=args[0]*args[1];return (t>>64) if name.endswith('hi') else t&MASK
    if name=='muladd128_hi':return (args[0]*args[1]+args[2])>>64
    if name.startswith('mul192'):
        h,l,y=args;r=((h<<64)|l)*y>>64;return (r>>64) if name.endswith('hi') else r&MASK
    raise ValueError('unknown oracle function')
def inputs():
    rng=random.Random(0x4849414c494d4233);edge=[0,1,2,(1<<32)-1,1<<32,(1<<32)+1,(1<<63)-1,1<<63,MASK-1,MASK];pairs=[(x,y) for x in edge for y in edge]+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(8192)];triples=[(x,y,z) for x in edge for y in edge for z in (0,1,MASK)]+[(rng.getrandbits(64),rng.getrandbits(64),rng.getrandbits(64)) for _ in range(8192)];table=[(k,) for k in range(-293,325)]+[(-294,),(325,),(-(1<<63),),((1<<63)-1,)]
    return {n:(table if n.startswith('pow10') else pairs if n.startswith('mul128') else triples) for n in EXPORTS}
def main():
    p=argparse.ArgumentParser();p.add_argument('--hepta',type=Path);p.add_argument('--z3-package',type=Path);p.add_argument('--zmij-source',type=Path);p.add_argument('--source-dir',type=Path);p.add_argument('--output',type=Path);p.add_argument('--child',type=Path);a=p.parse_args()
    if a.child:child(a.child);return
    core=a.hepta.resolve(strict=True);zroot=a.z3_package.resolve(strict=True);sdir=a.source_dir.resolve(strict=True);out=a.output.absolute();require(out.parent.resolve(strict=True)==out.parent and not out.exists() and not out.is_relative_to(core),'fresh external output required');require(git(core,'rev-parse','HEAD').decode().strip()==CORE and git(core,'rev-parse','HEAD^{tree}').decode().strip()==TREE and not git(core,'status','--short'),'exact clean source required');require(platform.system()=='Linux' and platform.machine() in ('x86_64','amd64'),'actual x64 host required')
    sys.path.insert(0,str(zroot));import z3 as z
    require(z.get_version_string()=='4.15.4','exact solver version required');sys.path.insert(0,str(Path(__file__).resolve().parent));from generate_limb_table import build
    sys.path.insert(0,str(core));from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_runtime import execute_program
    from hepta.hia_program_native import emit_program_machine,compile_program_machine
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
    from tools.check_hia_agent_schema_sources import _require_source_scope
    _require_source_scope();source,original=build(a.zmij_source);require(source==(sdir/'binary64_decimal_limbs.hepta').read_bytes() and original==json.loads((sdir/'POW10_EXACT_RATIONAL.json').read_bytes()),'exact generated immutable source/rows differ');checked=assemble_program(source);pr=proofs(checked,z);print('LIMB_PROOFS',len(pr),'UNSAT',flush=True);table={r['k']:(r['hi'],r['lo']) for r in original['independent_rational_rows']};require(len(table)==618,'table domain incomplete')
    # Actual mutation negative control, no machine emitted or executed for mutant.
    before=b'hi:u64 = int.add.wrap(hi1,carry)';after=b'hi:u64 = int.add.wrap(hi1,lo0)' # lo0 is defined later: use a defined zero-valued path instead
    after=b'hi:u64 = int.add.wrap(hi1,p00hi)'
    require(source.count(before)==1,'limb mutation seam differs');mut=assemble_program(source.replace(before,after,1));bad=execute_program(mut,'mul128_hi',[MASK,MASK])['result'];good=oracle('mul128_hi',[MASK,MASK],table);require(bad!=good,'actual limb mutation negative control undetected')
    fixtures=inputs();vm={}
    for name in EXPORTS:
        vectors=fixtures[name] if name.startswith('pow10') else fixtures[name][:100]+fixtures[name][-32:]
        values=[]
        for args in vectors:
            r=execute_program(checked,name,list(args));require(r['status']=='returned' and r['result']==oracle(name,args,table),'actual source VM mismatch '+name);values.append(r['result'])
        vm[name]={'actual_calls':len(values),'actual_results_sha256':pin(b''.join(struct.pack('<Q',v) for v in values))}
    print('ACTUAL_VM_CALLS',sum(r['actual_calls'] for r in vm.values()),flush=True)
    out.mkdir(mode=0o700);image=emit_program_machine(checked);text,info=inspect_object(image.object_bytes,62);require(text==image.text_bytes and image.core_sha256==checked.sha256 and set(image.exports)==set(EXPORTS),'actual direct object mismatch');obj=out/'binary64_decimal_limbs.x86_64.o';shared=out/'binary64_decimal_limbs.x86_64.so';ol=[];sl=[];orcp=compile_program_machine(image,program=checked,output=obj,kind='object',linker='/missing/no-linker',command_log=ol,timeout_seconds=20);require(obj.read_bytes()==image.object_bytes and not ol and orcp['claims']['direct_machine_code'] and not orcp['claims']['external_linker_used'] and all(not orcp['claims'][k] for k in ('llvm_ir_used','llvm_codegen_used','assembler_used','rust_codegen_used','c_codegen_used','fallback_used')),'stock object claim mismatch');srcp=compile_program_machine(image,program=checked,output=shared,kind='shared',linker='ld',command_log=sl,timeout_seconds=20);require(srcp['claims']['direct_machine_code'] and srcp['claims']['external_linker_used'] and not srcp['claims']['assembler_used'],'stock shared link mismatch');binding=bind_linked_text(obj.read_bytes(),shared.read_bytes());symbols=inspect_symbols(shared.read_bytes())
    req=out/'PRIVATE_CHILD_INPUT.json';req.write_bytes(wire({'shared':str(shared.resolve()),'shared_pin':pin(shared.read_bytes()),'symbols':{k:pin(v) for k,v in symbols.items()},'inputs':fixtures}));actual=subprocess.run([sys.executable,'-I','-B',str(Path(__file__).resolve()),'--child',str(req)],capture_output=True,timeout=45);require(actual.returncode==0,'isolated actual x64 calls failed '+actual.stderr.decode(errors='replace')[-300:]);report=json.loads(actual.stdout);require(report['loaded_entire_linked_text_pre_post']==binding['linked_text'],'loaded entire bound text differs');native={}
    for n in EXPORTS:
        values=report['actual'][n];require(values==[oracle(n,v,table) for v in fixtures[n]],'actual stock native oracle differs '+n);fmt='<qQ' if n.startswith('pow10') else '<'+'Q'*(len(fixtures[n][0])+1);native[n]={'actual_calls':len(values),'actual_input_output_rows':pin(b''.join(struct.pack(fmt,*args,v) for args,v in zip(fixtures[n],values)))}
        if n.startswith('pow10'):native[n]['actual_full_valid_invalid_values']=list(zip((v[0] for v in fixtures[n]),values))
    arm=emit_program_aarch64_direct(checked);at,ai=inspect_object(arm.object_bytes,183);require(at==arm.text_bytes and arm.core_sha256==checked.sha256 and set(arm.exports)==set(EXPORTS),'actual A64 object differs');ap=out/'binary64_decimal_limbs.aarch64.o';ap.write_bytes(arm.object_bytes)
    archive=out/'MACHINE_ARTIFACTS.zip';members={obj.name:obj.read_bytes(),shared.name:shared.read_bytes(),ap.name:ap.read_bytes()}
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as zz:
        for n,b in sorted(members.items()):
            zi=zipfile.ZipInfo(n,(2026,12,24,0,0,0));zi.external_attr=0o100644<<16;zi.compress_type=zipfile.ZIP_DEFLATED;zz.writestr(zi,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    with zipfile.ZipFile(archive) as zz:require(zz.namelist()==sorted(members) and all(zz.read(k)==v for k,v in members.items()),'artifact archive members differ')
    report={'schema':'hepta.audit.binary64-json-length-limb-and-pow10-stage-1549.v1','status':'ACTUAL_COMPOSITIONAL_LIMB_PROOFS_FULL_POW10_TABLE_X64_ORACLE_PASS','exact_core':CORE,'exact_tree':TREE,'actual_upstream_zmij_source':original['upstream_source'],'license':'MIT','source':pin(source),'verified_core':pin(checked.canonical_bytes),'solver_version':z.get_version_string(),'solver_library':pin((zroot/'z3/lib/libz3.so').read_bytes()),'actual_compositional_proofs':pr,'integer_schoolbook_exact_bound_checked':True,'actual_source_mutant_vm_negative':{'input':[MASK,MASK],'actual_wrong_result':bad,'independent_correct':good,'mutant_verified_core':pin(mut.canonical_bytes),'mutant_machine_executed':False},'actual_original_initial_bool_int_cast_rejected_E_HIA_TYPE_and_explicit_select_used':True,'actual_full_normalized_rational_table_rows':len(table),'actual_full_table_valid_indices':618,'actual_outside_table_controls':4,'actual_VM':vm,'actual_VM_calls':sum(r['actual_calls'] for r in vm.values()),'actual_native':native,'actual_native_calls':sum(r['actual_calls'] for r in native.values()),'actual_x64_object':pin(obj.read_bytes()),'actual_x64_object_structure':info,'actual_x64_linked_shared':pin(shared.read_bytes()),'actual_linked_exact_relocation_binding':binding,'actual_loaded_entire_linked_text_pre_post':report['loaded_entire_linked_text_pre_post'],'actual_loaded_symbols_pre_post':report['loaded_symbols_pre_post'],'actual_A64_object_only_not_executed':pin(ap.read_bytes()),'actual_A64_structure':ai,'actual_archive':pin(archive.read_bytes()),'artifact_members':{k:pin(v) for k,v in members.items()},'full_finite_json_length_implemented':False,'owner_or_install_or_production_executed':False,'whole_backend_refinement_proved':False}
    raw=wire(report);require(not any(s in raw for s in (b'/workspace/',b'/home/',b'/tmp/')),'private paths in report');zipped=gzip.compress(raw,compresslevel=9,mtime=0);(out/'ACTUAL_LIMB_TABLE_REPORT.json.gz').write_bytes(zipped);summary={k:v for k,v in report.items() if k not in ('actual_compositional_proofs','actual_native','actual_linked_exact_relocation_binding')};summary.update({'actual_compositional_UNSAT_count':len(pr),'actual_native_counts':{k:v['actual_calls'] for k,v in native.items()},'actual_linked_relocation_count':len(binding['original_relocations']),'raw_report':pin(raw),'compressed_report':pin(zipped)});(out/'PUBLIC_SUMMARY.json').write_bytes(wire(summary));_require_source_scope();require(not git(core,'status','--short'),'source changed');print(json.dumps(summary,sort_keys=True),flush=True)
if __name__=='__main__':main()
