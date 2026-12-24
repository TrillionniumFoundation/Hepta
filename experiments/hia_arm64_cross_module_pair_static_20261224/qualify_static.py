"""Bounded cross-module static pair within the unchanged old experimental gate."""
import argparse,copy,hashlib,json,struct,sys,zipfile,shutil
from pathlib import Path
import z3
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from author import document
from typed_source import cases,workspace,stock_refusal,admit,decode_source,OLD,WORD_SOURCE
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program import execute_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_machine_aarch64_elf import write_elf_object
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
sha=lambda b:hashlib.sha256(b).hexdigest();BAD=(1<<64)-1
OLD_PIN='faff8b8dd0924174f99854f7091edb88092d49b6d35da926ceee6275352a1e3d';WORD_PIN='bee640fa21d040f7cf3958a99bab0108cf87685e4e803fdc9ddd8213ce0e7136'
BASE={1:0x8b000000,2:0xcb000000,3:0x9b007c00};PUSH=0xa9bf7bfd;POP=0xa8c17bfd;BL=0x94000000;RET=0xd65f03c0
def calc(k,a,b):return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b}[k]()
def pack(w):return struct.pack('<'+'I'*len(w),*w)
def sign26(w):
    x=w&0x3ffffff;return x-(1<<26) if x&(1<<25) else x
def leaf_model(k):return [BASE[k]|(1<<16),RET]
def caller_model(post,imm):return [PUSH,BL]+([0xd2800002|(imm<<5),BASE[post]|(2<<16)] if post else [])+[POP,RET]
def decode_op(w,src):
    assert w&0x001f03ff==src<<16 and w&0xffe0fc00 in BASE.values()
    return next(k for k,b in BASE.items() if b==w&0xffe0fc00)
def decode_leaf(body):
    assert len(body)==8;w,r=struct.unpack('<II',body);assert r==RET;return decode_op(w,1)
def decode_caller(body,pc=None,target=None):
    assert len(body) in (16,24);w=struct.unpack('<'+'I'*(len(body)//4),body);assert w[0]==PUSH and w[-2:]==(POP,RET) and w[1]&0xfc000000==BL
    if pc is None:assert target is None and w[1]==BL
    else:assert target is not None and pc+4+4*sign26(w[1])==target and target!=pc+4
    if len(w)==4:return 0,0
    assert w[2]&0xffe0001f==0xd2800002
    return decode_op(w[3],2),(w[2]>>5)&65535
def pair_check(caller,callee):
    a,b=Elf(caller,1),Elf(callee,1);assert set(a.defs)=={'f0'} and set(b.defs)=={'f1'} and a.relocs('.rela.text',a.symbols)=={4:(283,'f1',0)} and b.relocs('.rela.text',b.symbols)=={}
    undef=[s for s in a.symbols if s[3]==0 and s[0]];assert undef==[('f1',16,0,0,0,0)] and not [s for s in b.symbols if s[3]==0 and s[0]]
    for e,name in ((a,'f0'),(b,'f1')):
        off,size,sec,info=e.defs[name];_,h=e.by_name['.text'];assert (off,sec,info)==(0,1,0x12) and h[5]==size and h[8]==16 and h[2]==6
    body=a.body('f0');leaf=b.body('f1');post,imm=decode_caller(body);k=decode_leaf(leaf)
    assert caller==write_elf_object(body,[{'name':'f0','offset':0,'size':len(body),'global':True}],[{'offset':4,'symbol':'f1','type':283,'addend':0}]) and callee==write_elf_object(leaf,[{'name':'f1','offset':0,'size':len(leaf),'global':True}],[])
    return body,leaf,(k,post,imm)
def align(n):return (n+15)//16*16
def static_model(caller,callee,order):
    x,y=(0,align(len(caller))) if order==0 else (align(len(callee)),0)
    total=max(x+len(caller),y+len(callee));pc=x+4;assert x%16==y%16==0
    return [x,y,total,pc,BL|(((y-pc)//4)&0x3ffffff)]
def combined_text(caller,callee,layout):
    x,y,total,pc,w=layout;assert pc==x+4 and x%16==y%16==0 and (x+len(caller)<=y or y+len(callee)<=x) and total==max(x+len(caller),y+len(callee))
    data=bytearray(total);data[x:x+len(caller)]=caller;data[y:y+len(callee)]=callee;assert data[pc:pc+4]==pack([BL]);data[pc:pc+4]=pack([w]);return bytes(data)
def verify_closed(obj,caller,callee,layout):
    x,y,total,pc,w=layout;e=Elf(obj,1);assert set(e.defs)=={'f0','f1'} and e.relocs('.rela.text',e.symbols)=={} and not [s for s in e.symbols if s[3]==0 and s[0]]
    _,h=e.by_name['.text'];assert h[5]==total and h[8]==16 and h[2]==6 and e.defs['f0']==(x,len(caller),1,0x12) and e.defs['f1']==(y,len(callee),1,0x12)
    body=e.body('f0');leaf=e.body('f1');assert body[:4]+body[8:]==caller[:4]+caller[8:] and leaf==callee and body[4:8]==pack([w])
    post,imm=decode_caller(body,x,y);k=decode_leaf(leaf)
    text=e.data(h);assert text==combined_text(caller,callee,layout);covered=set(range(x,x+len(caller)))|set(range(y,y+len(callee)));assert len(covered)==len(caller)+len(callee) and all(text[i]==0 for i in range(total) if i not in covered)
    return k,post,imm
def unsat(label,f):
    s=z3.Solver();s.set(timeout=10000);s.add(z3.Not(f));pre=sha(s.sexpr().encode());r=s.check();assert r==z3.unsat,(label,str(r));return {'label':label,'actual_result':'UNSAT','precheck_query_sha256':pre}
def abi():
    sp,fp,lr,rlr=z3.BitVecs('pair_sp pair_fp pair_lr pair_call_return_LR',64);M=z3.Array('pair_stack_words',z3.BitVecSort(64),z3.BitVecSort(64));frame=sp-16;dom=z3.And(z3.UGE(sp,16),(sp&15)==0);save=z3.Store(z3.Store(M,frame,fp),frame+8,lr)
    return [unsat('AAPCS64_preindex_frame_aligned',z3.Implies(dom,z3.And((frame&15)==0,z3.ULT(frame,sp),z3.ULT(frame+8,sp)))),unsat('LDP_postindex_restores_SP',z3.Implies(dom,frame+16==sp)),unsat('saved_original_FP_LR_restored_after_leaf',z3.Implies(dom,z3.And(z3.Select(save,frame)==fp,z3.Select(save,frame+8)==lr)))]
def expr(k,post,imm,a,b):
    v=calc(k,a,b);return calc(post,v,z3.BitVecVal(imm,64)) if post else v
def proofs(source,decoded,order):
    k,p,i=source;mk,mp,mi=decoded;a,b=z3.BitVecs('pair_a pair_b',64)
    return [unsat(f'order{order}_callee_exact',calc(k,a,b)==calc(mk,a,b)),unsat(f'order{order}_whole_caller_exact',expr(k,p,i,a,b)==expr(mk,mp,mi,a,b))]
def concrete(k,p,i,a,b):
    x=calc(k,a,b)&BAD;return calc(p,x,i)&BAD if p else x
CASES=[[0,0],[0,1],[1,0],[2,3],[3,2],[BAD,0],[0,BAD],[1<<63,(1<<63)-1],[(1<<63)-1,1<<63],[BAD,BAD]]
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert not out.exists() and shutil.disk_usage(out.parent).free>=3758096384
    assert sha(OLD.read_bytes())==OLD_PIN and sha(WORD_SOURCE.read_bytes())==WORD_PIN
    # Stop ordinary target route before any explicit experimental processing.
    refusals=[{'fixture':name,**stock_refusal(workspace(k,p,i))} for name,k,p,i in cases()]
    out.mkdir();(out/'ordinary-stock-target-refusals.json').write_text(json.dumps(refusals,sort_keys=True,indent=2)+'\n')
    sr=(HERE/'module_pair_layout_a64.hepta').read_bytes();assert sr==render_assembly(document()).encode();c=assemble_program(sr);helper=emit_program_aarch64_direct(c);assert helper.object_bytes==emit_program_aarch64_direct(c).object_bytes
    e=Elf(helper.object_bytes,1);rels=e.relocs('.rela.text',e.symbols);assert all(v[0]==283 and v[2]==0 and (v[1] in e.defs or v[1]=='abort') for v in rels.values())
    oldc=assemble_program(WORD_SOURCE.read_bytes());(out/'layout-planner-static.o').write_bytes(helper.object_bytes);(out/'layout-planner.core.json').write_bytes(c.canonical_bytes)
    wc=lc=sc=0
    def run(pr,fn,args):
        nonlocal wc,lc
        if pr is oldc:wc+=1
        else:lc+=1
        r=execute_program(pr,fn,args,max_steps=16384);assert r['status']=='returned' and len(r['values'])==1 and r['resources']['allocations']==r['resources']['loans_started']==0;return r['values'][0]
    # Explicit old scope malformed input controls; original gate untouched.
    invalid=[]
    for label in ('missing-import','wrong-type','wrong-module','reverse-import','third-module','wrong-target'):
        w=workspace(1,0,0);a,b=w['modules']
        if label=='missing-import':a['imports']=[]
        if label=='wrong-type':a['imports'][0]['params']=['u32','u64']
        if label=='wrong-module':a['imports'][0]['module']='missing'
        if label=='reverse-import':b['imports']=copy.deepcopy(a['imports'])
        if label=='third-module':w['modules'].append(copy.deepcopy(b))
        if label=='wrong-target':w['target']='x86_64-unknown-linux-gnu'
        try:admit(w)
        except AssertionError:invalid.append({'name':label,'actual_unchanged_experimental_admission_refusal':True})
        else:raise AssertionError('old experimental gate changed: '+label)
    bad=[]
    for label,x in [('caller-bad-size',[5,2,4,0,0]),('callee-bad-size',[4,3,4,0,0]),('site-bad',[4,2,8,0,0]),('order-bad',[4,2,4,2,0]),('selector-bad',[4,2,4,0,5]),('size-high',[BAD,2,4,0,0])]:
        assert run(c,'module_place',x)==BAD;bad.append({'name':label,'args':x,'actual_VM_refusal':True})
    abi_proofs=abi();records=[];mutants=[]
    with zipfile.ZipFile(out/'STATIC_REFERENCE_OBJECTS.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for label,k,post,imm in cases():
            w=workspace(k,post,imm);fc,packet,raw=admit(w);assert decode_source(fc,w)==(k,post,imm)
            n=run(oldc,'call_word',[post,imm,0]);caller_words=[run(oldc,'call_word',[post,imm,i]) for i in range(1,n+1)];assert caller_words==caller_model(post,imm) and run(oldc,'call_word',[post,imm,n+1])==BAD
            m=run(oldc,'leaf_word',[k,0]);callee_words=[run(oldc,'leaf_word',[k,i]) for i in range(1,m+1)];assert callee_words==leaf_model(k) and run(oldc,'leaf_word',[k,m+1])==BAD
            assert run(oldc,'site',[1,post,imm,0])==1;site=run(oldc,'site',[1,post,imm,1]);assert site==4 and run(oldc,'site',[1,post,imm,2])==BAD
            cb=pack(caller_words);lb=pack(callee_words)
            caller=write_elf_object(cb,[{'name':'f0','offset':0,'size':len(cb),'global':True}],[{'offset':site,'symbol':'f1','type':283,'addend':0}]);callee=write_elf_object(lb,[{'name':'f1','offset':0,'size':len(lb),'global':True}],[])
            a,b,shape=pair_check(caller,callee);assert (a,b,shape)==(cb,lb,(k,post,imm));layouts=[]
            for order in (0,1):
                args=[n,m,site,order];actual=[run(c,'module_place',args+[q]) for q in range(5)];assert actual==static_model(cb,lb,order) and run(c,'module_place',args+[5])==BAD
                x,y,total,pc,word=actual;assert run(oldc,'resolve',[pc,y])==word
                text=combined_text(cb,lb,actual);symbols=[{'name':'f0','offset':x,'size':len(cb),'global':True},{'name':'f1','offset':y,'size':len(lb),'global':True}]
                combined=write_elf_object(text,symbols,[]);decoded=verify_closed(combined,cb,lb,actual);assert decoded==(k,post,imm);ps=proofs((k,post,imm),decoded,order)
                rec={'order':order,'actual_layout_VM_arguments':args,'actual_layout_VM_outputs':actual,'actual_reused_resolve_VM_word':f'{word:08x}','actual_signed_CALL26_imm':sign26(word),'closed_object_sha256':sha(combined),'closed_object_bytes':len(combined),'closed_text_sha256':sha(text),'padding_bytes':total-len(cb)-len(lb),'proofs':ps};layouts.append(rec)
                zi=zipfile.ZipInfo(f'{label}.closed{order}.o');zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,combined)
                # Wrong target branch word (not callee start) and wrong padding/metadata are structural refusals.
                badtext=bytearray(text);struct.pack_into('<I',badtext,pc,word^1);badobj=write_elf_object(bytes(badtext),symbols,[])
                try:verify_closed(badobj,cb,lb,actual)
                except AssertionError:mutants.append({'fixture':label,'order':order,'control':'wrong_resolved_CALL26_target','object_hex':badobj.hex(),'result':'structural_refusal','executed':False})
                else:raise AssertionError('bad target')
                if total>len(cb)+len(lb):
                    pad=next(i for i in range(total) if not (x<=i<x+len(cb) or y<=i<y+len(lb)));badtext=bytearray(text);badtext[pad]=1;badobj=write_elf_object(bytes(badtext),symbols,[])
                    try:verify_closed(badobj,cb,lb,actual)
                    except AssertionError:mutants.append({'fixture':label,'order':order,'control':'nonzero_inter_module_padding','object_hex':badobj.hex(),'result':'structural_refusal','executed':False})
                    else:raise AssertionError('padding control')
            obs=[]
            for vals in CASES:
                expect=concrete(k,post,imm,*vals);res=execute_program(fc,'f0',vals,max_steps=16384);sc+=1;assert res['status']=='returned' and res['values']==[expect];obs.append({'args':vals,'actual_ordinary_closed_source_VM_result':expect,'static_machine_model_result':expect})
            # Structurally valid alternative leaf operation has a real SAT semantic counterexample.
            if label=='pair_1_0':
                a,b=z3.BitVecs('pair_mut_a pair_mut_b',64);q=z3.Solver();q.set(timeout=10000);q.add(expr(2,post,imm,a,b)!=expr(k,post,imm,a,b));pre=sha(q.sexpr().encode());assert q.check()==z3.sat
                mutants.append({'fixture':label,'control':'wrong_callee_arithmetic','leaf_words':[f'{v:08x}' for v in leaf_model(2)],'result':'SAT','precheck_query_sha256':pre,'model':[q.model().eval(v,model_completion=True).as_long() for v in (a,b)],'executed':False})
            for ext,data in (('.workspace.json',json.dumps(w,sort_keys=True,separators=(',',':')).encode()),('.linked.hepta',raw),('.linked.core.json',fc.canonical_bytes),('.caller.o',caller),('.callee.o',callee),('.packet.bin',packet)):
                zi=zipfile.ZipInfo(label+ext);zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,data)
            records.append({'fixture':label,'source_descriptor':[k,post,imm],'exact_old_explicit_admitted_Core_sha256':fc.sha256,'exact_host_projected_packet_sha256':sha(packet),'actual_old_word_VM_caller_words':[f'{v:08x}' for v in caller_words],'actual_old_word_VM_callee_words':[f'{v:08x}' for v in callee_words],'actual_old_word_VM_external_site':site,'caller_object_sha256':sha(caller),'callee_object_sha256':sha(callee),'actual_layouts':layouts,'actual_ordinary_closed_source_VM_observations':obs})
    report={'schema':'hepta.audit.a64-cross-module-pair-static.v1','original_stock_typed_route_status':'E_HIA_MODULE_TARGET_REFUSED_STOPPED','original_stock_target_refusals_sha256':sha((out/'ordinary-stock-target-refusals.json').read_bytes()),'actual_stock_target_refusals':len(refusals),'unchanged_existing_explicit_experiment_profile_sha256':OLD_PIN,'exact_prior_word_plan_source_sha256':WORD_PIN,'exact_prior_word_plan_core_sha256':oldc.sha256,'layout_source_sha256':sha(sr),'layout_Core_sha256':c.sha256,'layout_static_helper_bytes':len(helper.object_bytes),'layout_static_helper_sha256':sha(helper.object_bytes),'layout_static_helper_defined_symbols':len(e.defs),'actual_old_word_source_VM_calls':wc,'actual_new_layout_source_VM_calls':lc,'actual_ordinary_closed_source_VM_calls':sc,'actual_anonymous_typed_pairs':len(records),'actual_separate_module_ET_REL_objects':2*len(records),'actual_external_CALL26_sites':len(records),'actual_static_closed_pair_objects':2*len(records),'actual_positive_and_negative_static_resolutions':2*len(records),'actual_per_order_all_input_proofs':sum(len(l['proofs']) for r in records for l in r['actual_layouts']),'actual_abi_proofs':abi_proofs,'actual_unchanged_old_explicit_gate_refusals':invalid,'actual_new_layout_VM_refusals':bad,'actual_nonexecuted_mutants':mutants,'records':records,'actual_archive_sha256':sha((out/'STATIC_REFERENCE_OBJECTS.zip').read_bytes()),'native_object_serializer_executed':False,'native_linker_runtime_executed':False,'native_helper_runtime_executed':False,'native_target_executed':False,'QEMU_executed':False,'physical_execution':False,'stock_target_gate_changed':False,'production':False,'old_failure_retry':False}
    (out/'actual.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print({k:v for k,v in report.items() if isinstance(v,(int,bool))})
if __name__=='__main__':main()
