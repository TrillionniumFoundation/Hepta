"""Exact same ordinary ranker, independent decoded AArch64 proof; never executes target."""
import argparse,hashlib,json,os,random,shutil,struct,subprocess,sys
from pathlib import Path
import z3
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from author import document
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program import execute_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_machine_aarch64_elf import write_elf_object
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
sha=lambda b:hashlib.sha256(b).hexdigest()
M=(1<<64)-1
AS_PIN='4e623869baaf4e0e165573b095f0aedaf47fe26f000ea8f3288e1c1a582cc644';OBJDUMP_PIN='b9ae08c9c02c91ced02b80a140c937ba119fe073872fff701f67477bf597a5eb'
V=lambda n:z3.BitVecVal(n,64)
def proof(label,f,out):
    s=z3.Solver();s.set(timeout=10000);s.add(z3.Not(f));pre=sha(s.sexpr().encode());r=s.check()
    if r!=z3.unsat:
        (out/'first-proof-failure.json').write_text(json.dumps({'label':label,'actual_result':str(r),'reason_unknown':s.reason_unknown() if r==z3.unknown else None,'precheck_query_sha256':pre})+'\n')
        (out/'first-proof-failure.query.smt2').write_text(s.sexpr())
    assert r==z3.unsat,(label,r)
    return {'label':label,'result':'UNSAT','precheck_query_sha256':pre}
def source_eval(c,name,args,abs_costs=None,checks=None):
    d=c.as_dict();functions={f['name']:f for f in d['functions']};f=functions[name]
    assert len(f['blocks'])==len(f['returns'])==1 and f['returns']==['u64'] and f['effects']==['trap']
    b=f['blocks'][0];assert b['params']==f['params'] and f['entry']==b['id'];assert len(args)==len(f['params'])
    env={p['name']:x for p,x in zip(f['params'],args)};assert all(p['type']=='u64' for p in f['params'])
    calls=0
    for op in b['ops']:
        k=op['op'];a=[env[x] for x in op['args']];at=op['attrs'];assert len(op['out'])==1;v=op['out'][0];assert v['name'] not in env
        if k=='const':
            assert not a and set(at)=={'value'} and type(at['value']) is int;r=V(at['value'])
        elif k=='call':
            assert at=={'function':'score'} and len(a)==2 and calls<3 and a[0].eq(args[1]) and a[1].eq(args[calls+2])
            r=abs_costs[calls] if abs_costs is not None else source_eval(c,'score',a,checks=checks);calls+=1
        else:
            assert not at
            if k=='int.shr.checked':
                assert len(a)==2 and checks is not None;checks.append(z3.ULT(a[1],V(64)));r=z3.LShR(*a)
            elif k=='bit.and':r=a[0]&a[1]
            elif k=='int.mul.wrap':r=a[0]*a[1]
            elif k=='int.add.wrap':r=a[0]+a[1]
            elif k=='compare.le':r=z3.ULE(*a)
            elif k=='compare.lt':r=z3.ULT(*a)
            elif k=='bool.and':r=z3.And(*a)
            elif k=='select':r=z3.If(*a)
            else:raise AssertionError(k)
        assert (z3.is_bool(r) and v['type']=='bool') or (z3.is_bv(r) and r.size()==64 and v['type']=='u64');env[v['name']]=r
    assert b['term']['op']=='ret' and len(b['term']['values'])==1
    assert calls==(3 if name=='choose_profile' else 0)
    return env[b['term']['values'][0]]
def decode(words):
    assert len(words)==32 and words[-1]==0xd65f03c0
    rows=[]
    def rd(x):assert 0<=x<=17;return x
    def rs(x):assert 0<=x<=17 or x==31;return x
    for pc,w in enumerate(words):
        d=w&31;n=(w>>5)&31;m=(w>>16)&31
        if w==0xd65f03c0:
            assert pc==len(words)-1;row=('ret',)
        elif w&0xffc00000==0xd3400000:
            l=(w>>16)&63;h=(w>>10)&63;assert l<=h;row=('extract',rd(d),rs(n),l,h)
        elif w&0xffe00000==0x92800000:row=('imm',rd(d),M^((w>>5)&65535))
        elif w&0xffe00000==0x52800000:row=('imm',rd(d),(w>>5)&65535)
        elif w&0xffe0ffe0==0x2a0003e0:row=('mov32',rd(d),rs(m))
        elif w&0xffe08000==0x9b000000:row=('madd',rd(d),rs(n),rs(m),rs((w>>10)&31))
        elif w&0xffe0fc1f==0xeb00001f:row=('cmp',rs(n),rs(m))
        elif w&0x7fe00c00==0x1a800000:
            cond=(w>>12)&15;assert cond in (3,9);row=('csel',rd(d),rs(n),rs(m),cond,64 if w>>31 else 32)
        else:raise AssertionError(('unrecognized',pc,hex(w)))
        rows.append(row)
    assert sum(r[0]=='ret' for r in rows)==1
    return rows
def machine(rows,args,costs):
    regs={i:z3.BitVec('scratch_x'+str(i),64) for i in range(5,18)};regs.update(enumerate(args));regs[31]=V(0)
    cmp=None;cut=[];written=set()
    for pc,r in enumerate(rows):
        k,*a=r
        if k=='ret':
            assert pc==len(rows)-1 and len(cut)==3;return regs[0],cut,sorted(written)
        if k=='cmp':
            n,m=a;cmp=(regs[n],regs[m]);continue
        d,*a=a;written.add(d)
        if k=='extract':
            n,l,h=a;x=z3.ZeroExt(64-(h-l+1),z3.Extract(h,l,regs[n])) if h-l+1<64 else regs[n]
        elif k=='imm':x=V(a[0])
        elif k=='mov32':x=z3.ZeroExt(32,z3.Extract(31,0,regs[a[0]]))
        elif k=='madd':
            n,m,acc=a;x=regs[n]*regs[m]+regs[acc]
            if acc!=31:
                assert len(cut)<3;cut.append(x);x=costs[len(cut)-1]
        elif k=='csel':
            n,m,cond,width=a;assert cmp is not None
            ok=z3.ULT(*cmp) if cond==3 else z3.ULE(*cmp);x=z3.If(ok,regs[n],regs[m])
            if width==32:x=z3.ZeroExt(32,z3.Extract(31,0,x))
        else:raise AssertionError(k)
        regs[d]=x
    raise AssertionError('no RET')
def independent(args,costs):
    cap,_,*ps=args;fit=[z3.ULE(p&V(0xffffffff),cap) for p in ps];f0,f1,f2=fit;c0,c1,c2=costs
    # Same strict tie rule even for hypothetical all-ones costs; actual score < 2**49.
    best=z3.If(f0,c0,V(M));idx=z3.If(f0,V(0),V(3));win=z3.And(f1,z3.ULT(c1,best));best=z3.If(win,c1,best);idx=z3.If(win,V(1),idx)
    return z3.If(z3.And(f2,z3.ULT(c2,best)),V(2),idx)
def math_result(xs):
    cap,w,*ps=xs;vals=[(((p>>32)*(w&65535)+(p&0xffffffff)*((w>>16)&65535)),i) for i,p in enumerate(ps) if (p&0xffffffff)<=cap]
    return min(vals)[1] if vals else 3
def vm(c,n,args):
    r=execute_program(c,n,args,max_steps=16384);assert r['status']=='returned' and len(r['values'])==1 and r['resources']['allocations']==r['resources']['loans_started']==0;return r['values'][0]
def main():
    p=argparse.ArgumentParser();p.add_argument('--toolroot',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert not out.exists() and shutil.disk_usage(out.parent).free>=3758096384;out.mkdir()
    src=(HERE/'original.hepta').read_bytes();assert sha(src)=='13ba22d9a26867da75266784ed4ccb3bac21e0c2c55a7a4345d022d8d921fe14';orig=assemble_program(src);assert orig.sha256=='d6a5b5b7801c97d233df2d5adb17c57d5b60381ac920c00e6435cebad630af58'
    old=emit_program_aarch64_direct(orig).object_bytes;assert sha(old)=='e892c300870df17159a7e94802a5fb8332645c62807b8012ed39e65915067ea3';oe=Elf(old,1)
    ps=(HERE/'rank_a64.hepta').read_bytes();assert ps==render_assembly(document()).encode();plan=assemble_program(ps);helper=emit_program_aarch64_direct(plan).object_bytes;assert helper==emit_program_aarch64_direct(plan).object_bytes
    (out/'planner-static.o').write_bytes(helper);(out/'planner.core.json').write_bytes(plan.canonical_bytes);(out/'original.core.json').write_bytes(orig.canonical_bytes)
    n=vm(plan,'rank_word',[1,0]);assert n==32;words=[vm(plan,'rank_word',[1,q]) for q in range(1,n+1)]
    controls=[[0,0],[2,0],[M,1],[1,33],[1,M]]
    assert all(vm(plan,'rank_word',x)==M for x in controls);text=struct.pack('<32I',*words);(out/'actual-source-VM-text.bin').write_bytes(text)
    g=a.toolroot/'usr/bin/aarch64-linux-gnu-as';d=a.toolroot/'usr/bin/aarch64-linux-gnu-objdump';ld=a.toolroot/'usr/lib/x86_64-linux-gnu';assert sha(g.read_bytes())==AS_PIN and sha(d.read_bytes())==OBJDUMP_PIN and ld.is_dir()
    env=dict(os.environ);env['LD_LIBRARY_PATH']=str(ld.resolve());ref=out/'GNU_STATIC_REFERENCE.o';q=subprocess.run([str(g.resolve()),'-o',str(ref),str(HERE/'reference.S')],env=env,capture_output=True,timeout=30,check=True);assert not q.stdout and not q.stderr
    q=subprocess.run([str(d.resolve()),'-d',str(ref)],env=env,capture_output=True,timeout=30,check=True);assert not q.stderr;(out/'GNU_STATIC_DISASSEMBLY.txt').write_text('\n'.join(t.rstrip() for t in q.stdout.decode().replace(str(ref),'GNU_STATIC_REFERENCE.o').splitlines())+'\n')
    ge=Elf(ref.read_bytes(),1);assert ge.body('choose_profile')==text and set(ge.defs)=={'choose_profile'}
    ob=write_elf_object(text,[{'name':'choose_profile','offset':0,'size':len(text),'global':True}],[]);e=Elf(ob,1);assert e.body('choose_profile')==text and set(e.defs)=={'choose_profile'} and e.relocs('.rela.text',e.symbols)=={};assert not e.phdrs and e.by_name['.text'][1][2]==6 and e.defs['choose_profile']==(0,len(text),e.by_name['.text'][0],0x12) and not [(nm,sh) for nm,info,vis,sh,val,size in e.symbols if nm and sh==0] and all(nm=='.rela.text' and s[5]==0 for nm,(_,s) in e.by_name.items() if s[1] in (4,9));(out/'rank-leaf-static.o').write_bytes(ob)
    rows=decode(words);args=z3.BitVecs('cap weights p0 p1 p2',64);costs=z3.BitVecs('cost0 cost1 cost2',64)
    got,cuts,wr=machine(rows,args,costs);source=source_eval(orig,'choose_profile',args,abs_costs=costs);expected=independent(args,costs)
    qs=[];checks=[];real_costs=[source_eval(orig,'score',[args[1],p],checks=checks) for p in args[2:]]
    qs.append(proof('all_original_checked_shifts_in_range',z3.And(*checks),out))
    for i,(machine_cost,core_cost) in enumerate(zip(cuts,real_costs)):
        qs.append(proof('decoded_score_cutpoint_'+str(i),z3.simplify(machine_cost==core_cost),out))
    qs.append(proof('decoded_rank_equals_original_Core_for_unrestricted_scores_and_all_register_inputs',got==source,out))
    qs.append(proof('original_Core_rank_equals_independent_strict_rank_for_unrestricted_scores',source==expected,out))
    # Product maxima, exact integer reasoning without nonlinear finite-bitvector expansion.
    C=(2**32-1)*(2**16-1);assert 2*C<2**49<M
    f0,f1,f2=[z3.ULE(p&V(0xffffffff),args[0]) for p in args[2:]];c0,c1,c2=costs
    min_arg=z3.If(z3.And(f0,z3.Or(z3.Not(f1),z3.ULE(c0,c1)),z3.Or(z3.Not(f2),z3.ULE(c0,c2))),V(0),z3.If(z3.And(f1,z3.Or(z3.Not(f0),z3.ULT(c1,c0)),z3.Or(z3.Not(f2),z3.ULE(c1,c2))),V(1),z3.If(f2,V(2),V(3))))
    qs.append(proof('bounded_scores_exact_stable_pairwise_argmin',z3.Implies(z3.And(*[z3.ULE(c,V(2*C)) for c in costs]),got==min_arg),out))
    # Every concrete source score is a product of the bounded, nonnegative extracted fields, total <= 2*C.
    # The decoded cutpoint + abstract rank proofs compose by simultaneous substitution of exact scores.
    obs=[];cal=json.loads((HERE/'calibration.json').read_text())
    cases=[(r['args_u64'],r['expected_index'],'original_calibration') for r in cal]
    packs=lambda b,t:(t<<32)|b
    for cap in (0,1,2,0xffffffff,0x100000000,M):
        for w in (0,1,65536,0xffffffff,M):
            for ps2 in ([packs(0,0)]*3,[packs(1,1),packs(1,1),packs(2,0)],[packs(2,0),packs(1,1),packs(1,0)],[M,M,M]):
                x=[cap,w,*ps2];cases.append((x,math_result(x),'edge'))
    rng=random.Random(19381950)
    for i in range(256):
        p=[rng.getrandbits(64) for _ in range(3)];cap=rng.getrandbits(32 if i%2 else 64);w=rng.getrandbits(64);x=[cap,w,*p];cases.append((x,math_result(x),'fresh_deterministic'))
    for x,expect,tag in cases:
        value=vm(orig,'choose_profile',x);assert value==expect==math_result(x);obs.append({'args':x,'source_VM_result':value,'independent_result':expect,'category':tag})
    # Structural rejection of a noncaller register and bad instruction, and wrong-but-valid selection condition semantic negative.
    mutants=[]
    for at,val in [(0,(words[0]&~31)|19),(31,0xd65f03a0)]:
        t=words[:];t[at]=val
        try:decode(t)
        except AssertionError:mutants.append({'word':at,'value':hex(val),'result':'structural refusal','executed':False})
        else:raise AssertionError('mutant accepted')
    t=words[:];t[20]=(t[20]&~0xf000)|(9<<12);bad,_,_=machine(decode(t),args,costs)
    s=z3.Solver();s.set(timeout=10000);s.add(bad!=source);pre=sha(s.sexpr().encode());assert s.check()==z3.sat
    mutants.append({'word':20,'value':hex(t[20]),'result':'SAT','precheck_query_sha256':pre,'model':[s.model().eval(v,model_completion=True).as_long() for v in [*args,*costs]],'scope':'unrestricted abstract score rank semantics','executed':False})
    # Concrete counterexample to replacing strict tie with <=, where scores are actually zero.
    ss=z3.Solver();ss.set(timeout=10000);ss.add(*[v==0 for v in [*args,*costs]],bad!=source);assert ss.check()==z3.sat;assert vm(orig,'choose_profile',[0]*5)==0
    report={'schema':'hepta.audit.context-ranker-aarch64-source-vm-static.v1','original_source_sha256':sha(src),'original_core_sha256':orig.sha256,'original_stock_a64_object_bytes':len(old),'original_stock_a64_object_sha256':sha(old),'original_stock_a64_text_bytes':len(oe.data(oe.by_name['.text'][1])),'original_stock_a64_relocations':len(oe.relocs('.rela.text',oe.symbols)),'planner_source_sha256':sha(ps),'planner_core_sha256':plan.sha256,'planner_helper_static_sha256':sha(helper),'planner_helper_static_bytes':len(helper),'actual_planner_VM_calls':n+1+len(controls),'actual_VM_descriptor_refusals':controls,'actual_ordinary_VM_observations':obs,'actual_ordinary_VM_observation_count':len(obs),'additional_concrete_mutant_oracle_VM_calls':1,'original_calibration_sha256':sha((HERE/'calibration.json').read_bytes()),'actual_machine_words':[f'{w:08x}' for w in words],'actual_machine_text_bytes':len(text),'actual_machine_text_sha256':sha(text),'static_object_sha256':sha(ob),'static_object_bytes':len(ob),'static_object_relocations':0,'gnu_static_AS_sha256':AS_PIN,'gnu_static_objdump_sha256':OBJDUMP_PIN,'gnu_static_reference_object_sha256':sha(ref.read_bytes()),'gnu_static_reference_text_exact':True,'decoded_registers_written':wr,'decoded_SP_LR_callee_saved_unchanged':True,'decoded_no_memory_access':True,'proofs':qs,'exact_score_composition':'Cutpoints equal exact original Core scores, abstract ranking proof quantified over all independent u64 scores and all caller scratch inputs; simultaneous substitution yields exact all-input original rank result, no monolithic solver claim.','actual_score_integer_upper_bound':2*C,'nonexecuted_mutants':mutants,'native_helper_execution':False,'native_target_execution':False,'QEMU_execution':False,'physical_execution':False,'production':False,'old_failure_retry':False}
    (out/'actual.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print({k:v for k,v in report.items() if isinstance(v,(bool,int,str))})
if __name__=='__main__':main()
