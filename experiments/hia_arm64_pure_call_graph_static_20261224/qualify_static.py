"""Actual HIA source VM closed call graph words/reloc plan, static objects/proofs."""
import argparse,copy,hashlib,json,struct,sys,zipfile,shutil
from pathlib import Path
import z3
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from author import document
from source_graph import OP,cases,source,extract,rank_graph,call,leaf,diamond
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program import execute_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_machine_aarch64_elf import write_elf_object
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
sha=lambda b:hashlib.sha256(b).hexdigest();BAD=(1<<64)-1
BASE={0x8b000000:1,0xcb000000:2,0x9b007c00:3,0x8a000000:4,0xaa000000:5,0xca000000:6}
COND={1:3,2:11,3:0};PUSH=0xa9bf7bfd;POP=0xa8c17bfd;BL=0x94000000;RET=0xd65f03c0;CMP=0xeb01001f
REFS=[('135759b67dc7edc8d56d1062786b83ed20ec9838','379f5479559ab6c647dced57cf9288b9505fd9ba97be202322e35242038eab2b'),('45917bdebe43be8ad254efb75be39160c5cb1039','d4e03e24c5967637e2b32be6bf471b41a89214505ee74b6f1661a034c8d79c4a'),('ac0c04273ec3ff6db36198cfc9ddbb4babd54d5f','7ca1856911356110cd8d3dd9322cce33e017733e33911fbac40b85ffd14e19e3')]
def reference(paths):
    result=[]
    for p,(ref,h) in zip(paths,REFS):
        raw=p.read_bytes();assert sha(raw)==h;d=json.loads(raw)
        result.append({'exact_commit':ref,'linked_Core_sha256':h,'functions':len(d['functions']),'exports':d['exports'],'call_edges':sum(o['op']=='call' for f in d['functions'] for b in f['blocks'] for o in b['ops'])})
    assert [x['functions'] for x in result]==[2,7,15];return result
def calc(k,a,b):return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[k]()
def flags(k,a,b):
    d=a-b;N=z3.Extract(63,63,d)==1;Z=d==0;C=z3.Extract(64,64,z3.ZeroExt(1,a)+z3.ZeroExt(1,~b)+z3.BitVecVal(1,65))==1;V=z3.And(z3.Extract(63,63,a)!=z3.Extract(63,63,b),z3.Extract(63,63,a)!=z3.Extract(63,63,d));return {1:z3.Not(C),2:z3.Xor(N,V),3:Z}[k]
def condition(k,a,b):return {1:z3.ULT(a,b),2:a<b,3:a==b}[k]
def arm_value(ds,d,a,b,machine=False):
    x=value(ds,d['target'],a,b,machine);return calc(d['post'],x,z3.BitVecVal(d['imm'],64)) if d['post'] else x
def value(ds,n,a,b,machine=False):
    d=ds[n];k=d['kind']
    if k=='leaf':return calc(d['op'],a,b)
    if k=='call':return arm_value(ds,d,a,b,machine)
    cond=flags(d['condition'],a,b) if machine else condition(d['condition'],a,b)
    return z3.If(cond,arm_value(ds,d['true'],a,b,machine),arm_value(ds,d['false'],a,b,machine))
def signed(w,bits):return w-(1<<bits) if w&(1<<(bits-1)) else w
def op_of(w,src):
    assert w&0x001f03ff==src<<16 and w&0xffe0fc00 in BASE
    return BASE[w&0xffe0fc00]
def dword(w,k):return next(v for v,i in BASE.items() if i==w)|(k<<16)
def arm_model(d):
    w=[BL]
    if d['post']:w += [0xd2800002|(d['imm']<<5),dword(d['post'],2)]
    return w+[POP,RET]
def model_words(d):
    if d['kind']=='leaf':return [dword(d['op'],1),RET]
    if d['kind']=='call':return [PUSH]+arm_model(d)
    x,y=arm_model(d['false']),arm_model(d['true']);return [PUSH,CMP,0x54000000|((len(x)+1)<<5)|COND[d['condition']]]+x+y

def decode(text,symbols,entry):
    """Decode exact static closed image, verify all BL endpoints and each frame."""
    spans={x['offset']:x['name'] for x in symbols};assert len(spans)==len(symbols);cursor=0;ds={};calls={};geometry={}
    def branch_target(pc,w):
        assert w&0xfc000000==BL;dest=pc+signed(w&0x3ffffff,26)*4;assert dest in spans;return dest
    for sym in sorted(symbols,key=lambda x:x['offset']):
        n=sym['name'];off=sym['offset'];sz=sym['size'];assert off==cursor and sz%4==0 and 8<=sz<=52 and off+sz<=len(text);cursor+=sz;w=list(struct.unpack_from('<'+'I'*(sz//4),text,off))
        def arm(start,end):
            assert end-start in (3,5) and w[end-2: end]==[POP,RET];pc=off+4*start;dest=branch_target(pc,w[start]);target=spans[dest];assert pc not in calls;calls[pc]=target
            post=imm=0
            if end-start==5:
                word=w[start+1];assert word&0xffe0001f==0xd2800002;imm=(word>>5)&65535;post=op_of(w[start+2],2)
            return call(target,post,imm),{'call_pc':pc,'target_pc':dest,'return_LR':pc+4,'saved_x29_x30_frame_bytes':16,'sp_restored_before_RET':True}
        if len(w)==2:
            assert w[1]==RET;ds[n]=leaf(n,op_of(w[0],1));geometry[n]={'kind':'leaf','frame_bytes':0,'only_x0_written':True}
        elif w[0]==PUSH and w[1]==CMP:
            assert n==entry and len(w)>=9 and w[2]&0xff000010==0x54000000 and w[2]&15 in COND.values();k=next(k for k,v in COND.items() if v==w[2]&15)
            ti=2+signed((w[2]>>5)&0x7ffff,19);assert 6<=ti<len(w);fv,fg=arm(3,ti);tv,tg=arm(ti,len(w));ds[n]=diamond(k,fv,tv);geometry[n]={'kind':'branch','frame_bytes':16,'branch_pc':off+8,'true_target_pc':off+4*ti,'false_call':fg,'true_call':tg}
        else:
            assert w[0]==PUSH;d,g=arm(1,len(w));ds[n]=d;geometry[n]={'kind':'call','frame_bytes':16,'arm':g}
    assert cursor==len(text);ranks=rank_graph(ds,entry);return ds,calls,geometry,ranks
def unsat(label,formula):
    s=z3.Solver();s.set(timeout=10000);s.add(z3.Not(formula));pre=sha(s.sexpr().encode());r=s.check();assert r==z3.unsat,(label,str(r));return {'label':label,'result':'UNSAT','precheck_query_sha256':pre}
def abi_proofs():
    sp,fp,lr,rlr=z3.BitVecs('call_sp call_fp call_lr call_return_LR',64);M=z3.Array('caller_stack_words',z3.BitVecSort(64),z3.BitVecSort(64));domain=z3.And(z3.UGE(sp,32),(sp&15)==0);outer=sp-16;inner=sp-32
    m1=z3.Store(z3.Store(M,outer,fp),outer+8,lr);m2=z3.Store(z3.Store(m1,inner,fp),inner+8,rlr)
    ps=[unsat('AAPCS64_two_nested_16byte_frames_aligned',z3.Implies(domain,z3.And((outer&15)==0,(inner&15)==0,z3.ULT(inner,outer),z3.ULT(inner+8,outer)))),unsat('two_exact_LDP_postincrements_restore_SP',z3.Implies(domain,z3.And(inner+16==outer,outer+16==sp))),unsat('nested_save_preserves_outer_FP_LR_slots',z3.Implies(domain,z3.And(z3.Select(m2,outer)==fp,z3.Select(m2,outer+8)==lr))),unsat('inner_load_restores_incoming_FP_and_BL_return_LR',z3.Implies(domain,z3.And(z3.Select(m2,inner)==fp,z3.Select(m2,inner+8)==rlr)))]
    a,b=z3.BitVecs('call_cmp_a call_cmp_b',64);ps +=[unsat(f'exact_CMP_condition_{k}',flags(k,a,b)==condition(k,a,b)) for k in (1,2,3)]
    return ps
def prove(entry,source,machine):
    assert set(source)==set(machine);a,b=z3.BitVecs('graph_a graph_b',64);qs=[]
    for n in source:
        d=source[n];m=machine[n]
        if d['kind']=='branch':
            cond=condition(d['condition'],a,b);mc=flags(m['condition'],a,b)
            qs.append(unsat(n+'_condition',cond==mc))
            for k in ('false','true'):qs.append(unsat(n+'_'+k+'_callee_arm_all_inputs',arm_value(source,d[k],a,b)==arm_value(machine,m[k],a,b,True)))
            qs.append(unsat(n+'_whole_under_proved_condition',z3.Implies(cond==mc,value(source,n,a,b)==value(machine,n,a,b,True))))
        else:qs.append(unsat(n+'_all_input_call_summary',value(source,n,a,b)==value(machine,n,a,b,True)))
    return qs

def concrete(ds,n,a,b):
    d=ds[n];kind=d['kind']
    def arm(h):
        x=concrete(ds,h['target'],a,b)
        return calc(h['post'],x,h['imm'])&BAD if h['post'] else x
    if kind=='leaf':return calc(d['op'],a,b)&BAD
    if kind=='call':return arm(d)
    con={1:a<b,2:signed(a,64)<signed(b,64),3:a==b}[d['condition']]
    return arm(d['true'] if con else d['false'])
def pack(words):return struct.pack('<'+'I'*len(words),*words)
CASES=[[0,0],[0,1],[1,0],[2,3],[3,2],[BAD,0],[0,BAD],[1<<63,(1<<63)-1],[(1<<63)-1,1<<63],[BAD,BAD]]

def main():
    p=argparse.ArgumentParser();p.add_argument('--reference',required=True,type=Path,nargs=3);p.add_argument('--out',required=True,type=Path);a=p.parse_args();out=a.out.resolve();assert not out.exists() and shutil.disk_usage(out.parent).free>=3758096384
    ref=reference(a.reference);src=(HERE/'pure_call_graph_a64.hepta').read_bytes();assert src==render_assembly(document()).encode();c=assemble_program(src);o=emit_program_aarch64_direct(c);assert o.object_bytes==emit_program_aarch64_direct(c).object_bytes;e=Elf(o.object_bytes,1);rr=e.relocs('.rela.text',e.symbols);assert all(v[0]==283 and v[2]==0 and (v[1] in e.defs or v[1]=='abort') for v in rr.values())
    out.mkdir();(out/'planner-static.o').write_bytes(o.object_bytes);(out/'planner.core.json').write_bytes(c.canonical_bytes)
    vmcount=sourcecount=0
    def vm(fn,args):
        nonlocal vmcount
        vmcount+=1;r=execute_program(c,fn,args,max_steps=16384);assert r['status']=='returned' and len(r['values'])==1 and r['resources']['allocations']==r['resources']['loans_started']==0;return r['values'][0]
    controls=[('leaf-zero','leaf_word',[0,0]),('leaf-high-op','leaf_word',[7,0]),('leaf-q','leaf_word',[1,3]),('call-post-high','call_word',[7,1,0]),('call-imm-high','call_word',[1,65536,0]),('call-imm-with-no-post','call_word',[0,1,0]),('call-q','call_word',[0,0,5]),('branch-cond','branch_word',[0,0,0,0,0,0]),('branch-false-imm','branch_word',[1,0,1,0,0,0]),('branch-true-op','branch_word',[1,0,0,7,1,0]),('branch-q','branch_word',[1,0,0,0,0,10]),('site-kind','site',[0,0,0,0]),('site-oob','site',[1,0,0,2]),('resolve-unaligned-pc','resolve',[1,8]),('resolve-unaligned-target','resolve',[4,5]),('resolve-too-far','resolve',[4,256]),('resolve-self','resolve',[4,4])]
    bad=[]
    for label,fn,args in controls:assert vm(fn,args)==BAD,label;bad.append({'name':label,'function':fn,'args':args,'actual_VM_refusal':True})
    badgraph=[];_,entry,ds=cases()[0]
    for label in ('cycle','unresolved','unreachable'):
        x=copy.deepcopy(ds);mid=x[entry]['target']
        if label=='cycle':x[mid]['target']=entry
        if label=='unresolved':x[mid]['target']='missing_function'
        if label=='unreachable':x['extra']=leaf('extra',1)
        try:rank_graph(x,entry)
        except AssertionError:badgraph.append({'name':label,'actual_explicit_graph_refusal':True,'executed':False})
        else:raise AssertionError(label)
    records=[];mutants=[];abi=abi_proofs()
    with zipfile.ZipFile(out/'STATIC_REFERENCE_OBJECTS.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for case in cases():
            name,export,orig=case;fc,raw=source(case);ent,ds,ranks=extract(fc);assert ent==export and ds==orig
            body=bytearray();symbols=[];site_records=[];functions=[];pending=[]
            for n,d in ds.items():
                off=len(body);kind=d['kind']
                if kind=='leaf':fn='leaf_word';args=[d['op']];targets=[];siteargs=None
                elif kind=='call':fn='call_word';args=[d['post'],d['imm']];targets=[d['target']];siteargs=[1,*args]
                else:
                    f,t=d['false'],d['true'];fn='branch_word';args=[d['condition'],f['post'],f['imm'],t['post'],t['imm']];targets=[f['target'],t['target']];siteargs=[2,f['post'],f['imm']]
                nwords=vm(fn,args+[0]);words=[vm(fn,args+[q]) for q in range(1,nwords+1)];assert words==model_words(d)
                assert vm(fn,args+[nwords+1])==BAD;body.extend(pack(words));symbols.append({'name':n,'offset':off,'size':4*nwords,'global':n==export})
                if targets:
                    count=vm('site',siteargs+[0]);assert count==len(targets);sites=[vm('site',siteargs+[i+1]) for i in range(count)]
                    assert sites==[4*i for i,w in enumerate(words) if w==BL];assert vm('site',siteargs+[count+1])==BAD
                    for rel,target in zip(sites,targets):pending.append((off+rel,target));site_records.append({'source_function':n,'actual_VM_site_relative_offset':rel,'absolute_offset':off+rel,'typed_source_target':target,'type':283,'addend':0})
                functions.append({'symbol':n,'source_VM_function':fn,'args':args,'actual_VM_words':[f'{w:08x}' for w in words],'actual_VM_count':nwords})
            relocs=[{'offset':pc,'symbol':target,'type':283,'addend':0} for pc,target in pending];pre=write_elf_object(bytes(body),symbols,relocs);pe=Elf(pre,1);assert pe.relocs('.rela.text',pe.symbols)=={pc:(283,target,0) for pc,target in pending}
            offsets={x['name']:x['offset'] for x in symbols};linked=bytearray(body);linked_records=[]
            for pc,target in pending:
                dst=offsets[target];assert linked[pc:pc+4]==pack([BL]);w=vm('resolve',[pc,dst]);assert w==BL|(((dst-pc)//4)&0x3ffffff) and pc+signed(w&0x3ffffff,26)*4==dst
                linked[pc:pc+4]=pack([w]);linked_records.append({'call_pc':pc,'target_symbol':target,'target_pc':dst,'actual_VM_signed_imm26':signed(w&0x3ffffff,26),'actual_VM_linked_word':f'{w:08x}'})
            final=write_elf_object(bytes(linked),symbols,[]);ee=Elf(final,1);assert ee.relocs('.rela.text',ee.symbols)=={} and set(ee.defs)==set(pe.defs)==set(ds)
            for s in symbols:
                off=s['offset'];sz=s['size'];assert pe.body(s['name'])==body[off:off+sz] and ee.body(s['name'])==linked[off:off+sz]
            machine,calls,geo,mr=decode(bytes(linked),symbols,entry=export);assert machine==ds and mr==ranks and calls==dict(pending)
            qs=prove(export,ds,machine);obs=[]
            for vals in CASES:
                want=concrete(ds,export,*vals);got=concrete(machine,export,*vals);res=execute_program(fc,export,vals,max_steps=16384);sourcecount+=1;assert res['status']=='returned' and res['values']==[want] and want==got
                obs.append({'args':vals,'actual_ordinary_source_VM_result':want,'static_machine_model_result':got})
            for ext,data in (('.hepta',raw),('.core.json',fc.canonical_bytes),('.rel.o',pre),('.closed.o',final)):
                zi=zipfile.ZipInfo(name+ext);zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,data)
            records.append({'name':name,'export':export,'source_sha256':sha(raw),'core_sha256':fc.sha256,'admitted_graph':ds,'ranks':ranks,'symbols':symbols,'actual_VM_function_word_records':functions,'actual_VM_relocation_sites':site_records,'actual_VM_static_resolutions':linked_records,'actual_prelink_text_sha256':sha(body),'actual_closed_text_sha256':sha(linked),'prelink_ELF_sha256':sha(pre),'closed_ELF_sha256':sha(final),'geometry':geo,'proofs':qs,'ordinary_source_VM_observations':obs})
            # Structural mutants never run: corrupt linked CALL target, POP, and branch displacement.
            pc=pending[0][0];w=struct.unpack_from('<I',linked,pc)[0];x=bytearray(linked);struct.pack_into('<I',x,pc,w^1)
            for label,badtext in [('call_target_not_function_start',x)]:
                try:decode(bytes(badtext),symbols,export)
                except AssertionError:mutants.append({'name':name,'control':label,'result':'structural_refusal','text_hex':badtext.hex(),'executed':False})
                else:raise AssertionError(label)
            # Choose exact final POP in entry frame (last-but-one word).
            ex=next(s for s in symbols if s['name']==export);poppc=ex['offset']+ex['size']-8;x=bytearray(linked);assert struct.unpack_from('<I',x,poppc)[0]==POP;struct.pack_into('<I',x,poppc,0xd503201f)
            try:decode(bytes(x),symbols,export)
            except AssertionError:mutants.append({'name':name,'control':'missing_saved_LR_POP','result':'structural_refusal','text_hex':x.hex(),'executed':False})
            else:raise AssertionError('missing POP accepted')
            if ds[export]['kind']=='branch':
                bpc=ex['offset']+8;x=bytearray(linked);w=struct.unpack_from('<I',x,bpc)[0];struct.pack_into('<I',x,bpc,w^32)
                try:decode(bytes(x),symbols,export)
                except AssertionError:mutants.append({'name':name,'control':'branch_target_mid_instruction_sequence','result':'structural_refusal','text_hex':x.hex(),'executed':False})
                else:raise AssertionError('bad branch accepted')
            if name in ('chain0','diamond1_0'):
                lf=next(s for s in symbols if ds[s['name']]['kind']=='leaf');x=bytearray(linked);struct.pack_into('<I',x,lf['offset'],dword(2 if ds[lf['name']]['op']==1 else 1,1));changed,_,_,_=decode(bytes(x),symbols,export)
                aa,bb=z3.BitVecs('mut_graph_a mut_graph_b',64);q=z3.Solver();q.set(timeout=10000);q.add(value(changed,export,aa,bb,True)!=value(ds,export,aa,bb));prehash=sha(q.sexpr().encode());assert q.check()==z3.sat
                mutants.append({'name':name,'control':'wrong_leaf_arithmetic','result':'SAT','precheck_query_sha256':prehash,'text_hex':x.hex(),'model':[q.model().eval(v,model_completion=True).as_long() for v in (aa,bb)],'executed':False})
    report={'schema':'hepta.audit.a64-closed-callgraph-static.v1','source_sha256':sha(src),'core_sha256':c.sha256,'static_helper_sha256':sha(o.object_bytes),'static_helper_bytes':len(o.object_bytes),'static_helper_defined_symbols':len(e.defs),'static_helper_internal_CALL26':sum(v[1] in e.defs for v in rr.values()),'static_helper_abort_CALL26':sum(v[1]=='abort' for v in rr.values()),'prior_exact_reference_linked_Core_metadata':ref,'actual_native_planner_source_VM_calls':vmcount,'actual_ordinary_source_VM_calls':sourcecount,'actual_case_count':len(records),'actual_graph_function_count':sum(len(x['symbols']) for x in records),'actual_CALL26_relocations_and_resolutions':sum(len(x['actual_VM_static_resolutions']) for x in records),'actual_all_input_callgraph_proofs':sum(len(x['proofs']) for x in records),'actual_abi_flags_proofs':abi,'actual_malformed_VM_refusals':bad,'actual_explicit_graph_refusals':badgraph,'actual_nonexecuted_mutants':mutants,'records':records,'archive_sha256':sha((out/'STATIC_REFERENCE_OBJECTS.zip').read_bytes()),'maximum_nested_stack_frame_bytes':32,'new_native_helper_execution':False,'new_native_target_execution':False,'QEMU_execution':False,'physical_execution':False,'production':False,'old_target_retry':False}
    (out/'actual.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print({k:v for k,v in report.items() if isinstance(v,(int,bool))})
if __name__=='__main__':main()
