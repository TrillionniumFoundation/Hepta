"""Actual new ordinary bit permutation source, native HIA source VM, static RBIT."""
import argparse,hashlib,json,struct,sys,zipfile,shutil,subprocess,os
from pathlib import Path
import z3
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from author import document
from source_profile import cases,fixture
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program import execute_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_machine_aarch64_elf import write_elf_object
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
sha=lambda b:hashlib.sha256(b).hexdigest();BAD=(1<<64)-1;RET=0xd65f03c0
AS_PIN='4e623869baaf4e0e165573b095f0aedaf47fe26f000ea8f3288e1c1a582cc644';OBJDUMP_PIN='b9ae08c9c02c91ced02b80a140c937ba119fe073872fff701f67477bf597a5eb'
def asm_lines(w):
    if w==64:return ['rbit x0,x0','ret']
    return ['rbit w0,w0']+([f'lsr w0,w0,#{32-w}'] if w<32 else [])+['ret']
def reference(out,tools):
    a=tools/'usr/bin/aarch64-linux-gnu-as';d=tools/'usr/bin/aarch64-linux-gnu-objdump';lib=tools/'usr/lib/x86_64-linux-gnu';assert sha(a.read_bytes())==AS_PIN and sha(d.read_bytes())==OBJDUMP_PIN and lib.is_dir()
    lines=['.text']
    for n,w,s in cases():lines.extend(['.global '+n,'.type '+n+', %function',n+':',*asm_lines(w),'.size '+n+', .-'+n])
    raw=('\n'.join(lines)+'\n').encode();p=out/'GNU_STATIC_REFERENCE.S';p.write_bytes(raw);o=out/'GNU_STATIC_REFERENCE.o';env=dict(os.environ);env['LD_LIBRARY_PATH']=str(lib.resolve())
    q=subprocess.run([str(a.resolve()),'-o',str(o.resolve()),str(p.resolve())],env=env,capture_output=True,timeout=30,check=True);assert not q.stdout and not q.stderr
    r=subprocess.run([str(d.resolve()),'-d',str(o.resolve())],env=env,capture_output=True,timeout=30,check=True);assert not r.stderr
    (out/'GNU_STATIC_DISASSEMBLY.txt').write_text('\n'.join(t.rstrip() for t in r.stdout.decode().replace(str(o.resolve()),'GNU_STATIC_REFERENCE.o').splitlines())+'\n')
    return Elf(o.read_bytes(),1),{'as_sha256':AS_PIN,'objdump_sha256':OBJDUMP_PIN,'source_sha256':sha(raw),'object_sha256':sha(o.read_bytes())}
def perm(v,width):return z3.Concat(*[z3.Extract(i,i,v) for i in range(width)])
def source_result(c,raw):
    d=c.as_dict();assert len(d['functions'])==1;f=d['functions'][0];assert d['exports']==[f['name']] and f['effects']==['trap'] and len(f['params'])==len(f['returns'])==len(f['blocks'])==1
    typ=f['returns'][0];assert typ in ('u8','u16','u32','u64') and f['params'][0]['type']==typ;w=int(typ[1:]);v=z3.Extract(w-1,0,raw) if w<64 else raw;b=f['blocks'][0];assert b['params']==f['params'];env={f['params'][0]['name']:v};safe=[]
    for op in b['ops']:
        k=op['op'];args=[env[x] for x in op['args']];assert len(op['out'])==1 and op['out'][0]['type']==typ;name=op['out'][0]['name'];assert name not in env
        if k=='const':
            assert args==[] and set(op['attrs'])=={'value'} and type(op['attrs']['value'])==int;r=z3.BitVecVal(op['attrs']['value'],w)
        else:
            assert len(args)==2 and op['attrs']=={};x,y=args
            if k in ('int.shr.checked','int.shl.checked'):
                safe.append(z3.ULT(y,z3.BitVecVal(w,w)));r=z3.LShR(x,y) if k=='int.shr.checked' else x<<y
            else:r={'bit.and':lambda:x&y,'bit.or':lambda:x|y}[k]()
        env[name]=r
    assert b['term']['op']=='ret' and len(b['term']['values'])==1 and len(safe)==2*(w.bit_length()-1)
    return w,env[b['term']['values'][0]],v,z3.And(*safe)
def decode(words,raw):
    assert len(words) in (2,3) and words[-1]==RET
    if words[0]==0xdac00000:
        assert len(words)==2;return 64,perm(raw,64),{'width':64,'instruction':'RBIT X0,X0','right_shift':0,'only_x0_written':True}
    assert words[0]==0x5ac00000
    r=perm(z3.Extract(31,0,raw),32)
    if len(words)==2:w=32;shift=0
    else:
        assert words[1]&0xffe0ffff==0x53007c00;shift=(words[1]>>16)&31;assert shift in (16,24);w=32-shift;r=z3.LShR(r,shift)
    return w,z3.ZeroExt(32,r),{'width':w,'instruction':'RBIT W0,W0','right_shift':shift,'only_x0_written':True}
def unsat(label,f,out=None):
    s=z3.Solver();s.set(timeout=10000);s.add(z3.Not(f));pre=sha(s.sexpr().encode());r=s.check()
    if r!=z3.unsat and out is not None:
        (out/'first-proof-failure.json').write_text(json.dumps({'label':label,'actual_result':str(r),'reason_unknown':s.reason_unknown() if r==z3.unknown else None,'precheck_query_sha256':pre})+'\n');(out/'first-proof-failure.query.smt2').write_text(s.sexpr())
    assert r==z3.unsat,(label,str(r));return {'label':label,'actual_result':'UNSAT','precheck_query_sha256':pre}
def proof(c,words,out=None):
    raw=z3.BitVec('reverse_raw_x0',64);w,src,v,safe=source_result(c,raw);mw,got,geo=decode(words,raw);assert w==mw;expected=perm(v,w);wide=z3.ZeroExt(64-w,expected) if w<64 else expected;wide_src=z3.ZeroExt(64-w,src) if w<64 else src
    p=[unsat('all_fixed_source_checked_shifts_in_range',safe,out),unsat('ordinary_source_equals_full_mathematical_bit_permutation',src==expected,out),unsat('actual_decoded_machine_equals_bit_permutation',got==wide,out),unsat('actual_machine_equals_ordinary_admitted_source',got==wide_src,out)]
    if w<64:p.append(unsat('dirty_high_inputs_normalized_on_return',z3.Extract(63,w,got)==0,out))
    return p,geo
def numeric(w,x):return sum(((x>>i)&1)<<(w-1-i) for i in range(w))
def inputs(w):return [0,(1<<w)-1,0xaaaaaaaaaaaaaaaa&((1<<w)-1),0x5555555555555555&((1<<w)-1),0x0123456789abcdef&((1<<w)-1),0xfedcba9876543210&((1<<w)-1),3]+[1<<i for i in range(w)]
def main():
    p=argparse.ArgumentParser();p.add_argument('--toolroot',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert not out.exists() and shutil.disk_usage(out.parent).free>=3758096384
    src=(HERE/'bit_reverse_a64.hepta').read_bytes();assert src==render_assembly(document()).encode();c=assemble_program(src);o=emit_program_aarch64_direct(c);assert o.object_bytes==emit_program_aarch64_direct(c).object_bytes;e=Elf(o.object_bytes,1);rr=e.relocs('.rela.text',e.symbols);assert all(v[0]==283 and v[2]==0 and (v[1] in e.defs or v[1]=='abort') for v in rr.values())
    out.mkdir();(out/'planner-static.o').write_bytes(o.object_bytes);(out/'planner.core.json').write_bytes(c.canonical_bytes);ge,tools=reference(out,a.toolroot);assert set(ge.defs)=={n for n,w,s in cases()}
    calls=obs=0
    def vm(x):
        nonlocal calls
        calls+=1;r=execute_program(c,'reverse_word',x,max_steps=16384);assert r['status']=='returned' and len(r['values'])==1 and r['resources']['allocations']==r['resources']['loans_started']==0;return r['values'][0]
    controls=[]
    for label,args in [('width-zero',[0,0]),('width-invalid',[24,0]),('width-invalid-big',[128,0]),('width-high',[BAD,0]),('q-u32-oob',[32,3]),('q-u8-oob',[8,4]),('query-high',[64,BAD])]:
        assert vm(args)==BAD;controls.append({'name':label,'args':args,'actual_VM_refusal':True})
    records=[];muts=[]
    with zipfile.ZipFile(out/'STATIC_REFERENCE_OBJECTS.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,w,style in cases():
            fc,raw=fixture(name,w,style);n=vm([w,0]);assert n==3 if w<32 else n==2;words=[vm([w,q]) for q in range(1,n+1)];assert vm([w,n+1])==BAD;text=struct.pack('<'+'I'*len(words),*words);assert text==ge.body(name)
            qs,geo=proof(fc,words,out);assert geo['width']==w;ob=write_elf_object(text,[{'name':name,'offset':0,'size':len(text),'global':True}],[]);ee=Elf(ob,1);assert ee.body(name)==text and ee.relocs('.rela.text',ee.symbols)=={}
            xs=[]
            for x in inputs(w):
                expect=numeric(w,x);r=execute_program(fc,name,[x],max_steps=16384);obs+=1;assert r['status']=='returned' and r['values']==[expect];xs.append({'arg':x,'actual_ordinary_source_VM_result':expect,'independent_permutation_result':expect})
            for ext,v in (('.hepta',raw),('.core.json',fc.canonical_bytes),('.o',ob)):
                zi=zipfile.ZipInfo(name+ext);zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,v)
            records.append({'name':name,'width':w,'style':style,'source_sha256':sha(raw),'core_sha256':fc.sha256,'actual_VM_word_count':n,'actual_VM_words':[f'{v:08x}' for v in words],'actual_oob_selector_refusal':True,'actual_GNU_reference_exact':True,'proofs':qs,'decoded':geo,'actual_ordinary_source_VM_observations':xs,'object_sha256':sha(ob),'object_bytes':len(ob)})
            if style==1:
                x=z3.BitVec('mut_reverse_x0',64);width,r,v,_=source_result(fc,x);want=z3.ZeroExt(64-width,r) if width<64 else r
                wrong=words[:]
                if w in (8,16):wrong[1]=0x53007c00|((16 if w==8 else 24)<<16)
                else:wrong[0]=0x5ac00000 if w==64 else 0xdac00000
                _,got,_=decode(wrong,x);q=z3.Solver();q.set(timeout=10000);q.add(got!=want);pre=sha(q.sexpr().encode());assert q.check()==z3.sat
                muts.append({'fixture':name,'control':'wrong_bit_reversal_width','result':'SAT','precheck_query_sha256':pre,'words':[f'{v:08x}' for v in wrong],'model':q.model().eval(x,model_completion=True).as_long(),'executed':False})
                w0=words[:];w0[0]^=1
                try:decode(w0,x)
                except AssertionError:muts.append({'fixture':name,'control':'invalid_destination_register','result':'structural_refusal','words':[f'{v:08x}' for v in w0],'executed':False})
                else:raise AssertionError('bad register')
    report={'schema':'hepta.audit.a64-bit-reverse-static.v1','source_sha256':sha(src),'core_sha256':c.sha256,'static_helper_bytes':len(o.object_bytes),'static_helper_sha256':sha(o.object_bytes),'static_helper_defined_symbols':len(e.defs),'static_helper_internal_CALL26':sum(v[1] in e.defs for v in rr.values()),'static_helper_abort_CALL26':sum(v[1]=='abort' for v in rr.values()),'actual_planner_source_VM_calls':calls,'actual_ordinary_source_VM_observations':obs,'actual_fixture_cases':len(records),'actual_all_input_proofs':sum(len(r['proofs']) for r in records),'actual_static_reference_ELF_objects':len(records),'actual_static_reference_text_bytes':sum(4*len(r['actual_VM_words']) for r in records),'actual_GNU_static_ref_tool_receipt':tools,'actual_malformed_VM_refusals':controls,'actual_nonexecuted_mutants':muts,'records':records,'archive_sha256':sha((out/'STATIC_REFERENCE_OBJECTS.zip').read_bytes()),'new_source_language_opcode':False,'native_helper_execution':False,'native_target_execution':False,'QEMU_execution':False,'physical_execution':False,'production':False,'old_failure_retry':False}
    (out/'actual.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print({k:v for k,v in report.items() if isinstance(v,(bool,int))})
if __name__=='__main__':main()
