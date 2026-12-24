"""New admitted ordinary unsigned rotate identities, actual source VM A64 words."""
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
def asm_line(width,mode,s):
    r='x' if width==64 else 'w';a,b,t=r+'0',r+'1',r+'2'
    if mode==1:return [f'rorv {a},{a},{b}','ret']
    if mode==2:return [f'neg {t},{b}',f'rorv {a},{a},{t}','ret']
    imm=s if mode==3 else (-s)&(width-1)
    return [f'extr {a},{a},{a},#{imm}','ret']
def reference_asm(out,toolroot):
    a=toolroot/'usr/bin/aarch64-linux-gnu-as';d=toolroot/'usr/bin/aarch64-linux-gnu-objdump';lib=toolroot/'usr/lib/x86_64-linux-gnu'
    assert sha(a.read_bytes())==AS_PIN and sha(d.read_bytes())==OBJDUMP_PIN and lib.is_dir()
    env=dict(os.environ);env['LD_LIBRARY_PATH']=str(lib.resolve());lines=['.text']
    for name,w,k,s in cases():lines.extend(['.global '+name,'.type '+name+', %function',name+':',*asm_line(w,k,s),'.size '+name+', .-'+name])
    raw=('\n'.join(lines)+'\n').encode();ref=out/'GNU_STATIC_REFERENCE.S';ref.write_bytes(raw);ob=out/'GNU_STATIC_REFERENCE.o'
    q=subprocess.run([str(a.resolve()),'-o',str(ob.resolve()),str(ref.resolve())],env=env,capture_output=True,timeout=30,check=True);assert not q.stdout and not q.stderr
    p=subprocess.run([str(d.resolve()),'-d',str(ob.resolve())],env=env,capture_output=True,timeout=30,check=True);assert not p.stderr
    # Tool file display path is sanitized from the public disassembly evidence.
    (out/'GNU_STATIC_DISASSEMBLY.txt').write_text('\n'.join(x.rstrip() for x in p.stdout.decode().replace(str(ob.resolve()),'GNU_STATIC_REFERENCE.o').splitlines())+'\n')
    return Elf(ob.read_bytes(),1),{'as_sha256':AS_PIN,'objdump_sha256':OBJDUMP_PIN,'reference_assembly_sha256':sha(raw),'reference_object_sha256':sha(ob.read_bytes()),'actual_reference_tool_output':'GNU Binutils Debian 2.44 static assembler/objdump, no target execution'}
def admitted_source(c,raw0,raw1):
    d=c.as_dict();assert len(d['functions'])==1;f=d['functions'][0];assert d['exports']==[f['name']] and f['effects']==['trap'] and len(f['blocks'])==1 and len(f['params']) in (1,2)
    typ=f['params'][0]['type'];assert typ in ('u32','u64') and all(x['type']==typ for x in f['params']) and f['returns']==[typ];width=int(typ[1:]);v=z3.Extract(31,0,raw0) if width==32 else raw0;q=z3.Extract(31,0,raw1) if width==32 else raw1
    b=f['blocks'][0];assert b['params']==f['params'];env={p['name']:x for p,x in zip(f['params'],(v,q))};safe=[];seen=[]
    for op in b['ops']:
        k=op['op'];assert len(op['out'])==1 and op['out'][0]['type']==typ;out=op['out'][0]['name'];args=[env[x] for x in op['args']];assert out not in env
        if k=='const':
            assert args==[] and set(op['attrs'])=={'value'} and type(op['attrs']['value'])==int;r=z3.BitVecVal(op['attrs']['value'],width)
        else:
            assert op['attrs']=={} and len(args)==2;x,y=args
            if k in ('int.shl.checked','int.shr.checked'):
                safe.append(z3.ULT(y,z3.BitVecVal(width,width)));r=x<<y if k=='int.shl.checked' else z3.LShR(x,y)
            else:r={'bit.and':lambda:x&y,'bit.or':lambda:x|y,'int.sub.wrap':lambda:x-y}[k]()
        env[out]=r;seen.append(k)
    assert b['term']['op']=='ret' and len(b['term']['values'])==1 and len(safe)==2 and seen[-1]=='bit.or'
    return width,env[b['term']['values'][0]],z3.And(*safe)
def decoded(words,raw0,raw1):
    assert len(words) in (2,3) and words[-1]==RET
    w=words[0];first=w;mode=0;imm=None
    if len(words)==3:
        assert w in (0xcb0103e2,0x4b0103e2);width=64 if w==0xcb0103e2 else 32;mode=2
        assert words[1]==(0x9ac22c00 if width==64 else 0x1ac22c00)
    elif w in (0x9ac12c00,0x1ac12c00):width=64 if w==0x9ac12c00 else 32;mode=1
    else:
        k=w&~(63<<10);assert k in (0x93c00000,0x13800000);width=64 if k==0x93c00000 else 32;imm=(w>>10)&63;assert imm<width;mode=3
    x=z3.Extract(31,0,raw0) if width==32 else raw0;y=z3.Extract(31,0,raw1) if width==32 else raw1
    if mode==2:y=-y
    r=z3.RotateRight(x,z3.BitVecVal(imm,width)) if mode==3 else z3.RotateRight(x,y&z3.BitVecVal(width-1,width))
    return width,z3.ZeroExt(32,r) if width==32 else r,{'width':width,'form':{1:'RORV',2:'NEG_RORV',3:'EXTR_ROR'}[mode],'immediate':imm,'only_x0_and_optional_x2_written':True,'no_flags_or_memory_or_other_control':True}
def unsat(label,f,out=None):
    s=z3.Solver();s.set(timeout=10000);s.add(z3.Not(f));pre=sha(s.sexpr().encode());r=s.check()
    if r!=z3.unsat and out is not None:
        (out/'first-proof-failure.json').write_text(json.dumps({'label':label,'actual_result':str(r),'reason_unknown':s.reason_unknown() if r==z3.unknown else None,'precheck_query_sha256':pre},sort_keys=True)+'\n');(out/'first-proof-failure.query.smt2').write_text(s.sexpr())
    assert r==z3.unsat,(label,str(r));return {'label':label,'actual_result':'UNSAT','precheck_query_sha256':pre}
def prove(c,words,out=None):
    a,b=z3.BitVecs('rotate_raw_x0 rotate_raw_x1',64);w,r,safe=admitted_source(c,a,b);mw,got,geo=decoded(words,a,b);assert w==mw;want=z3.ZeroExt(32,r) if w==32 else r
    ps=[unsat('all_source_checked_shift_counts_in_range',safe,out),unsat('all_input_actual_rotate_machine_word_semantics',got==want,out)]
    if w==32:ps.append(unsat('dirty_input_high_half_normalized_to_zero',z3.Extract(63,32,got)==0,out))
    return ps,geo
def numeric(w,mode,s,a,b=0):
    mask=(1<<w)-1;a&=mask;n=(b if mode<3 else s)&(w-1);n=(-n)&(w-1) if mode in (2,4) else n;return ((a>>n)|(a<<((-n)&(w-1))))&mask
def inputs(w,mode,s):
    mx=(1<<w)-1;v=[0,1,mx,1<<(w-1),0x0123456789abcdef&mx]
    if mode>=3:return [[x] for x in v]
    return [[0,0],[1,1],[mx,w-1],[1<<(w-1),w],[0x0123456789abcdef&mx,w+1],[1,mx],[mx,0],[3,2],[0xdeadbeef&mx,w//2],[0x1234,w*2+3]]
def main():
    p=argparse.ArgumentParser();p.add_argument('--toolroot',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();out=a.out.resolve();assert not out.exists() and shutil.disk_usage(out.parent).free>=3758096384
    src=(HERE/'rotate_a64.hepta').read_bytes();assert src==render_assembly(document()).encode();c=assemble_program(src);o=emit_program_aarch64_direct(c);assert o.object_bytes==emit_program_aarch64_direct(c).object_bytes;e=Elf(o.object_bytes,1);rels=e.relocs('.rela.text',e.symbols);assert all(v[0]==283 and v[2]==0 and (v[1] in e.defs or v[1]=='abort') for v in rels.values())
    out.mkdir();(out/'planner-static.o').write_bytes(o.object_bytes);(out/'planner.core.json').write_bytes(c.canonical_bytes)
    ref,tool=reference_asm(out,a.toolroot);assert set(ref.defs)=={name for name,_,_,_ in cases()} and not any(h[1]==4 and h[5] for h in ref.sections)
    calls=sourcecalls=0
    def vm(args):
        nonlocal calls
        calls+=1;r=execute_program(c,'rotate_word',args,max_steps=16384);assert r['status']=='returned' and len(r['values'])==1 and r['resources']['allocations']==r['resources']['loans_started']==0;return r['values'][0]
    bad=[]
    for name,x in [('bad-width',[16,1,0,0]),('bad-mode',[64,0,0,0]),('bad-mode-high',[64,5,0,0]),('dyn-imm-nonzero',[64,1,1,0]),('fixed-64-out-of-range',[64,3,64,0]),('fixed-32-out-of-range',[32,4,32,0]),('q-right-oob',[64,1,0,3]),('q-left-oob',[64,2,0,4]),('q-fixed-oob',[32,3,1,3])]:
        assert vm(x)==BAD,name;bad.append({'name':name,'args':x,'actual_VM_refusal':True})
    records=[];muts=[]
    with zipfile.ZipFile(out/'STATIC_REFERENCE_OBJECTS.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z,(out/'completed-prefix.jsonl').open('w') as journal:
        for name,w,k,s in cases():
            fc,fs=fixture(name,w,k,s);ctrl=[w,k,s];n=vm(ctrl+[0]);assert n==3 if k==2 else n==2
            words=[vm(ctrl+[i]) for i in range(1,n+1)];assert vm(ctrl+[n+1])==BAD;text=struct.pack('<'+'I'*len(words),*words);assert text==ref.body(name)
            q,geo=prove(fc,words,out);assert geo['width']==w and geo['form']=={1:'RORV',2:'NEG_RORV',3:'EXTR_ROR',4:'EXTR_ROR'}[k]
            obs=[]
            for vals in inputs(w,k,s):
                expect=numeric(w,k,s,*vals);r=execute_program(fc,name,vals,max_steps=16384);sourcecalls+=1;assert r['status']=='returned' and r['values']==[expect]
                obs.append({'args':vals,'actual_ordinary_source_VM_result':expect,'independent_integer_rotate_result':expect})
            ob=write_elf_object(text,[{'name':name,'offset':0,'size':len(text),'global':True}],[]);ee=Elf(ob,1);assert ee.body(name)==text and ee.relocs('.rela.text',ee.symbols)=={}
            for ext,v in (('.hepta',fs),('.core.json',fc.canonical_bytes),('.o',ob)):
                zi=zipfile.ZipInfo(name+ext);zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,v)
            row={'name':name,'width':w,'mode':k,'shift':s,'source_sha256':sha(fs),'core_sha256':fc.sha256,'actual_source_VM_descriptor':ctrl,'actual_source_VM_word_count':n,'actual_SOURCE_VM_words':[f'{v:08x}' for v in words],'actual_oob_selector_refusal':True,'actual_GNU_reference_exact':True,'proofs':q,'decoded':geo,'ordinary_source_VM_observations':obs,'object_sha256':sha(ob),'object_bytes':len(ob)};records.append(row);journal.write(json.dumps(row,sort_keys=True)+'\n');journal.flush()
            if k<3 or s==1:
                a,b=z3.BitVecs('mut_rotate_x0 mut_rotate_x1',64);ww,y,_=admitted_source(fc,a,b);want=z3.ZeroExt(32,y) if ww==32 else y
                base=0x9ac02c00 if w==64 else 0x1ac02c00;neg=0xcb0103e2 if w==64 else 0x4b0103e2
                if k==1:wrong=[neg,base|(2<<16),RET]
                elif k==2:wrong=[base|(1<<16),RET]
                else:wrong=words[:];wrong[0]^=1<<10
                _,got,_=decoded(wrong,a,b);q=z3.Solver();q.set(timeout=10000);q.add(got!=want);pre=sha(q.sexpr().encode());assert q.check()==z3.sat
                muts.append({'fixture':name,'control':'wrong_direction_or_immediate','result':'SAT','precheck_query_sha256':pre,'mutant_words':[f'{v:08x}' for v in wrong],'model':[q.model().eval(v,model_completion=True).as_long() for v in (a,b)],'executed':False})
                badword=words[:];badword[0]^=1
                try:decoded(badword,a,b)
                except AssertionError:muts.append({'fixture':name,'control':'wrong_destination_register','result':'structural_refusal','mutant_words':[f'{v:08x}' for v in badword],'executed':False})
                else:raise AssertionError('register mutation')
    report={'schema':'hepta.audit.a64-unsigned-rotate-static.v1','source_sha256':sha(src),'core_sha256':c.sha256,'static_helper_sha256':sha(o.object_bytes),'static_helper_bytes':len(o.object_bytes),'static_helper_defined_symbols':len(e.defs),'static_helper_internal_CALL26':sum(v[1] in e.defs for v in rels.values()),'static_helper_abort_CALL26':sum(v[1]=='abort' for v in rels.values()),'actual_native_planner_source_VM_calls':calls,'actual_ordinary_source_VM_calls':sourcecalls,'actual_fixture_count':len(records),'actual_dynamic_fixture_count':sum(x['mode']<3 for x in records),'actual_fixed_fixture_count':sum(x['mode']>=3 for x in records),'actual_all_input_proofs':sum(len(x['proofs']) for x in records),'actual_static_reference_ELF_objects':len(records),'actual_reference_text_bytes':sum(4*len(x['actual_SOURCE_VM_words']) for x in records),'actual_independent_GNU_encoding_tool_receipt':tool,'actual_malformed_VM_refusals':bad,'actual_nonexecuted_mutants':muts,'actual_prefix_journal_sha256':sha((out/'completed-prefix.jsonl').read_bytes()),'records':records,'actual_archive_sha256':sha((out/'STATIC_REFERENCE_OBJECTS.zip').read_bytes()),'new_native_helper_execution':False,'new_native_target_execution':False,'QEMU_execution':False,'physical_execution':False,'production':False,'old_failure_retry':False}
    (out/'actual.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print({k:v for k,v in report.items() if isinstance(v,(int,bool))})
if __name__=='__main__':main()
