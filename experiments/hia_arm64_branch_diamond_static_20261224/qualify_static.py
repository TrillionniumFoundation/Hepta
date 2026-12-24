"""New pure two-return ordinary CFG to actual HIA source-VM machine words."""
import argparse,hashlib,json,struct,sys,zipfile,shutil
from pathlib import Path
import z3
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from author import document
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program import execute_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_machine_aarch64_elf import write_elf_object
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
sha=lambda b:hashlib.sha256(b).hexdigest();BAD=(1<<64)-1
OPS={1:'int.add.wrap',2:'int.sub.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
BASE={0x8b000000:1,0xcb000000:2,0x8a000000:4,0xaa000000:5,0xca000000:6}
COND={1:3,2:11,3:0}
def corpus():
    out=[]
    # Standalone dynamic branching cases; no #1846 matrix or CSEL.
    for kind in (1,2,3):
        out.append((f'br_control_{kind}',kind,0,1,[],2,[],3))
        for i in range(8):
            a,b=((0,1),(1,0),(2,3),(3,2))[i%4];nf=i%4;nt=(3*i+1)%4
            def ops(n,seed):
                ks=[1,2,4,5,6];r=[]
                for j in range(n):r.append([ks[(seed+j)%5],(seed+j)%(4+j),((seed+2*j+1)%(4+j))])
                return r
            f=ops(nf,i+kind);t=ops(nt,i+kind+2)
            rf=0 if i<4 else (nf+3 if nf else 2);rt=(nt+3 if nt else (i+1)%4) if i%2==0 else 1
            out.append((f'br_fixture_{kind}_{i}',kind,a,b,f,rf,t,rt))
    return out

def fixture(case):
    name,k,a,b,f,rf,t,rt=case;names=['a','b','c','d'];sig=','.join(x+':u64' for x in names)
    lines=['hia-asm.v1 hepta.hia.program.v8 branch_static_fixture',f'exports({name})',f'fn {name}({sig}) -> (u64) effects() entry(entry)',f'block entry({sig})']
    x,y=names[a],names[b]
    if k==2:lines.extend([f'  sa:i64 = int.cast({x}) {{"mode":"wrap"}}',f'  sb:i64 = int.cast({y}) {{"mode":"wrap"}}']);x,y='sa','sb'
    lines.extend([f'  cond:bool = compare.{"eq" if k==3 else "lt"}({x},{y})','  branch cond true_arm(a,b,c,d) false_arm(a,b,c,d)'])
    for name0,ops,ret,prefix in [('true_arm',t,rt,'t'),('false_arm',f,rf,'f')]:
        ref=[prefix+x for x in names];lines.append(f'block {name0}('+','.join(x+':u64' for x in ref)+')')
        for i,(op,u,v) in enumerate(ops):
            r=f'{prefix}r{i}';lines.append(f'  {r}:u64 = {OPS[op]}({ref[u]},{ref[v]})');ref.append(r)
        lines.append(f'  ret({ref[ret]})')
    lines.append('end');return ('\n'.join(lines)+'\n').encode()

def calc(op,a,b):return {1:lambda:a+b,2:lambda:a-b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[op]()
def source_sem(core,vs):
    doc=core.as_dict();assert len(doc['functions'])==1;f=doc['functions'][0];assert doc['exports']==[f['name']] and f['effects']==[] and f['returns']==['u64'] and [p['type'] for p in f['params']]==['u64']*4 and len(f['blocks'])==3
    blocks={b['id']:b for b in f['blocks']};entry=blocks[f['entry']];assert entry['params']==f['params'];env={p['name']:v for p,v in zip(f['params'],vs)};params=[p['name'] for p in f['params']]
    ops=entry['ops'];signed=len(ops)==3
    if signed:
        x,y,cmp=ops;assert x['op']==y['op']=='int.cast' and x['attrs']==y['attrs']=={'mode':'wrap'} and x['out'][0]['type']==y['out'][0]['type']=='i64' and cmp['args']==[x['out'][0]['name'],y['out'][0]['name']]
        a,b=(params.index(o['args'][0]) for o in (x,y));kind=2;assert cmp['op']=='compare.lt';cond=vs[a]<vs[b]
    else:
        assert len(ops)==1;cmp=ops[0];a,b=(params.index(s) for s in cmp['args']);assert cmp['op'] in ('compare.eq','compare.lt');kind=3 if cmp['op']=='compare.eq' else 1;cond=vs[a]==vs[b] if kind==3 else z3.ULT(vs[a],vs[b])
    assert cmp['out'][0]['type']=='bool' and cmp['attrs']=={}
    term=entry['term'];assert term['op']=='branch' and term['cond']==cmp['out'][0]['name'] and term['then']['args']==term['else']['args']==params and term['then']['target']!=term['else']['target'] and set(blocks)=={f['entry'],term['then']['target'],term['else']['target']}
    def arm(b):
        assert [p['type'] for p in b['params']]==['u64']*4 and 0<=len(b['ops'])<=3;names=[p['name'] for p in b['params']];vals=list(vs);rs=[]
        for o in b['ops']:
            assert o['op'] in OPS.values() and o['attrs']=={} and len(o['args'])==2 and len(o['out'])==1 and o['out'][0]['type']=='u64'
            op=next(k for k,v in OPS.items() if v==o['op']);u,v=(names.index(s) for s in o['args']);rs.append([op,u,v]);vals.append(calc(op,vals[u],vals[v]));names.append(o['out'][0]['name'])
        te=b['term'];assert te['op']=='ret' and len(te['values'])==1;ret=names.index(te['values'][0]);return vals[ret],rs,ret
    tv,t,rt=arm(blocks[term['then']['target']]);fv,f,rf=arm(blocks[term['else']['target']]);return cond,tv,fv,(kind,a,b,f,rf,t,rt)

def flags(a,b):
    r=a-b;N=z3.Extract(63,63,r)==1;Z=r==0;C=z3.Extract(64,64,z3.ZeroExt(1,a)+z3.ZeroExt(1,~b)+z3.BitVecVal(1,65))==1
    V=z3.And(z3.Extract(63,63,a)!=z3.Extract(63,63,b),z3.Extract(63,63,a)!=z3.Extract(63,63,r));return N,Z,C,V

def decode(words,vs):
    assert 4<=len(words)<=12
    cmp=words[0];assert cmp&0xffe0fc1f==0xeb00001f;a=(cmp>>5)&31;b=(cmp>>16)&31;assert a<4 and b<4
    N,Z,C,V=flags(vs[a],vs[b]);w=words[1];assert w&0xff000010==0x54000000;cond=w&15;assert cond in (0,3,11)
    imm=(w>>5)&0x7ffff;disp=imm-(1<<19) if imm&(1<<18) else imm;target=1+disp;assert 3<=target<len(words);predicate={0:Z,3:z3.Not(C),11:z3.Xor(N,V)}[cond]
    def arm(start,end):
        assert start<end and words[end-1]==0xd65f03c0;regs={**dict(enumerate(vs)),31:z3.BitVecVal(0,64)};rows=0;ret=0;mov=False
        for i in range(start,end-1):
            w=words[i];d=w&31;a=(w>>5)&31;b=(w>>16)&31
            if w&0xffe0ffff==0xaa0003e0:
                assert i==end-2 and 1<=b<=rows+3 and b in regs;ret=b;regs[0]=regs[b];mov=True;continue
            assert not mov and rows<3 and d==4+rows and a<4+rows and b<4+rows and a in regs and b in regs and w&0xffe0fc00 in BASE
            regs[d]=calc(BASE[w&0xffe0fc00],regs[a],regs[b]);rows+=1
        return regs[0],{'start':start,'end':end,'rows':rows,'ret_register':ret,'word_count':end-start}
    f,ftrace=arm(2,target);t,ttrace=arm(target,len(words));return predicate,t,f,{'branch_pc_word_index':1,'actual_signed_imm19':disp,'target_word_index':target,'false_path':ftrace,'true_path':ttrace,'exclusive_full_word_coverage':True,'writes_only_x0_x4_x5_x6':True,'no_memory_or_nonfinal_control_transfer':True}
def unsat(label,formula):
    s=z3.Solver();s.set(timeout=10000);s.add(z3.Not(formula));r=s.check();assert r==z3.unsat,(label,str(r));return {'label':label,'actual_result':'UNSAT','query_sha256':sha(s.sexpr().encode())}
def abstract():
    a,b=z3.BitVecs('flag_a flag_b',64);N,Z,C,V=flags(a,b);return [unsat('EQ_Z',Z==(a==b)),unsat('LO_not_C',z3.Not(C)==z3.ULT(a,b)),unsat('LT_NxorV',z3.Xor(N,V)==(a<b))]
def prove(core,words):
    v=z3.BitVecs('branch_a branch_b branch_c branch_d',64);src,t,f,shape=source_sem(core,v);cond,mt,mf,geometry=decode(words,v)
    return [unsat('condition_exact_all_inputs',cond==src),unsat('true_path_exact_all_inputs',z3.Implies(cond,mt==t)),unsat('false_path_exact_all_inputs',z3.Implies(z3.Not(cond),mf==f)),unsat('whole_branch_exact_all_inputs',z3.If(cond,mt,mf)==z3.If(src,t,f))],geometry,shape
def arm_model(ops,ret):
    words=[]
    for i,(op,a,b) in enumerate(ops):words.append(next(x for x,k in BASE.items() if k==op)|(b<<16)|(a<<5)|(4+i))
    if ret:words.append(0xaa0003e0|(ret<<16))
    words.append(0xd65f03c0);return words
BOUNDARY=[[0,0,1,2],[1,0,4,5],[0,1,6,7],[BAD,0,8,9],[0,BAD,10,11],[1<<63,(1<<63)-1,12,13],[(1<<63)-1,1<<63,14,15],[BAD,BAD,16,17],[17,19,23,29],[29,23,19,17]]

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);a=p.parse_args();out=a.out.resolve();assert not out.exists() and shutil.disk_usage(out.parent).free>=3758096384
    src=(HERE/'branch_diamond_a64.hepta').read_bytes();assert src==render_assembly(document()).encode();c=assemble_program(src);o=emit_program_aarch64_direct(c);assert o.object_bytes==emit_program_aarch64_direct(c).object_bytes;e=Elf(o.object_bytes,1);rr=e.relocs('.rela.text',e.symbols);assert all(v[0]==283 and v[2]==0 and (v[1] in e.defs or v[1]=='abort') for v in rr.values())
    out.mkdir();(out/'planner-static.o').write_bytes(o.object_bytes);(out/'planner.core.json').write_bytes(c.canonical_bytes)
    calls=0;sourcecalls=0
    def vm(name,args):
        nonlocal calls
        calls+=1;r=execute_program(c,name,args,max_steps=16384);assert r['status']=='returned' and len(r['values'])==1 and r['resources']['allocations']==r['resources']['loans_started']==0;return r['values'][0]
    controls=[('bad-kind-zero','head',[0,0,0,0,0,0]),('bad-kind4','head',[4,0,0,0,0,0]),('header-high','head',[257,0,0,0,0,0]),('false-long','head',[1,4,0,0,0,0]),('true-long','head',[1,0,0,4,0,0]),('false-ret-oob','head',[1,0,4,0,0,0]),('true-ret-oob','head',[1,0,0,1,5,0]),('head-q','head',[1,0,0,0,0,4]),('row-zero-n','arm_word',[0,0,1]),('row-long-n','arm_word',[4,0,1]),('row-slot-oob','arm_word',[1,1,1]),('row-unsupported-mul','arm_word',[1,0,3]),('row-unsupported-zero','arm_word',[1,0,0]),('row-high','arm_word',[1,0,4097]),('row-future-a','arm_word',[1,0,65]),('row-future-b','arm_word',[1,0,1025]),('tail-long','arm_tail',[4,0,0]),('tail-oob','arm_tail',[0,4,0]),('tail-selector','arm_tail',[0,0,3])]
    bad=[]
    for name,fn,args in controls:assert vm(fn,args)==BAD,name;bad.append({'name':name,'function':fn,'args':args,'actual_VM_refusal':True})
    rows=[];muts=[]
    with zipfile.ZipFile(out/'STATIC_REFERENCE_OBJECTS.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as ar:
        for case in corpus():
            name,k,a,b,f,rf,t,rt=case;fs=fixture(case);fc=assemble_program(fs);ctrl=k|(a<<4)|(b<<6);headargs=[ctrl,len(f),rf,len(t),rt];h=[vm('head',headargs+[q]) for q in range(4)];fw=arm_model(f,rf);tw=arm_model(t,rt)
            assert h==[0xeb00001f|(b<<16)|(a<<5),0x54000000|((len(fw)+1)<<5)|COND[k],2+len(fw)+len(tw),2+len(fw)]
            armt=[]
            for ops,r,exp in ((f,rf,fw),(t,rt,tw)):
                ws=[vm('arm_word',[len(ops),i,op|(a<<4)|(b<<8)]) for i,(op,a,b) in enumerate(ops)]
                tail=[vm('arm_tail',[len(ops),r,q]) for q in range(3)];assert tail==([1,0xd65f03c0,BAD] if r==0 else [2,0xaa0003e0|(r<<16),0xd65f03c0]);ws+=tail[1:1+tail[0]];assert ws==exp;armt.append({'actual_VM_words':[f'{x:08x}' for x in ws],'actual_VM_tail':tail})
            words=h[:2]+[int(w,16) for z in armt for w in z['actual_VM_words']];proof,geo,shape=prove(fc,words);assert shape==(k,a,b,f,rf,t,rt)
            sexpr,st,sf,_=source_sem(fc,z3.BitVecs('boundary_a boundary_b boundary_c boundary_d',64));vs=z3.BitVecs('boundary_a boundary_b boundary_c boundary_d',64);mcond,mt,mf,_=decode(words,vs);obs=[]
            for vals in BOUNDARY:
                sub=[(v,z3.BitVecVal(x,64)) for v,x in zip(vs,vals)];target=z3.simplify(z3.substitute(z3.If(mcond,mt,mf),*sub)).as_long();expect=z3.simplify(z3.substitute(z3.If(sexpr,st,sf),*sub)).as_long()
                res=execute_program(fc,name,vals,max_steps=16384);sourcecalls+=1;assert res['status']=='returned' and res['values']==[expect] and expect==target
                obs.append({'args':vals,'actual_ordinary_source_VM_result':expect,'static_machine_model_result':target,'branch_true':z3.is_true(z3.simplify(z3.substitute(mcond,*sub)))})
            ob=write_elf_object(struct.pack('<'+'I'*len(words),*words),[{'name':name,'offset':0,'size':4*len(words),'global':True}],[]);ee=Elf(ob,1);assert ee.body(name)==struct.pack('<'+'I'*len(words),*words) and ee.relocs('.rela.text',ee.symbols)=={} and set(ee.defs)=={name}
            for ext,data in (('.hepta',fs),('.core.json',fc.canonical_bytes),('.o',ob)):
                zi=zipfile.ZipInfo(name+ext);zi.compress_type=zipfile.ZIP_DEFLATED;ar.writestr(zi,data)
            rows.append({'name':name,'shape':shape,'source_sha256':sha(fs),'core_sha256':fc.sha256,'head_args':headargs,'actual_VM_header':h,'actual_VM_arms':armt,'actual_VM_words':[f'{w:08x}' for w in words],'geometry':geo,'proofs':proof,'actual_fixture_source_VM_cases':obs,'object_sha256':sha(ob),'object_bytes':len(ob)})
            if name.startswith('br_control_'):
                v=z3.BitVecs('mut_a mut_b mut_c mut_d',64);cond,st,sf,_=source_sem(fc,v);want=z3.If(cond,st,sf)
                wrong=words[:];wrong[1]=(wrong[1]&~15)|({1:0,2:3,3:3}[k])
                variants=[('wrong_cond',wrong)]
                wrong=words[:];wrong[2]=0xaa0103e0;variants.append(('wrong_false_arm',wrong))
                if k!=3:
                    wrong=words[:];wrong[0]=0xeb00001f|(a<<16)|(b<<5);variants.append(('swapped_compare',wrong))
                for label,w in variants:
                    mc,tt,ff,_=decode(w,v);s=z3.Solver();s.set(timeout=10000);s.add(z3.If(mc,tt,ff)!=want);assert s.check()==z3.sat
                    muts.append({'name':name,'control':label,'result':'SAT','query_sha256':sha(s.sexpr().encode()),'words':[f'{x:08x}' for x in w],'model':[s.model().eval(x,model_completion=True).as_long() for x in v],'executed':False})
                for label,w in [('branch-displacement-into-true-ret',words[:1]+[words[1]+32]+words[2:]),('wrong-branch-class',words[:1]+[0x14000001]+words[2:]),('wrong-RET',words[:-1]+[0xd65f0020])]:
                    try:decode(w,v)
                    except AssertionError:muts.append({'name':name,'control':label,'result':'structural_refusal','words':[f'{x:08x}' for x in w],'executed':False})
                    else:raise AssertionError(label)
    report={'schema':'hepta.audit.a64-two-return-branch-static.v1','source_sha256':sha(src),'core_sha256':c.sha256,'static_helper_sha256':sha(o.object_bytes),'static_helper_bytes':len(o.object_bytes),'static_helper_definitions':len(e.defs),'static_helper_internal_CALL26':sum(v[1] in e.defs for v in rr.values()),'static_helper_abort_CALL26':sum(v[1]=='abort' for v in rr.values()),'actual_planner_source_VM_calls':calls,'actual_ordinary_fixture_source_VM_calls':sourcecalls,'actual_abstract_flags_proofs':abstract(),'actual_fixture_count':len(rows),'actual_whole_and_path_proofs':sum(len(r['proofs']) for r in rows),'actual_static_reference_elf_count':len(rows),'actual_static_reference_text_bytes':sum(4*len(r['actual_VM_words']) for r in rows),'actual_vm_packet_refusals':bad,'actual_nonexecuted_mutants':muts,'records':rows,'archive_sha256':sha((out/'STATIC_REFERENCE_OBJECTS.zip').read_bytes()),'new_native_helper_execution':False,'new_native_target_execution':False,'QEMU_execution':False,'physical_execution':False,'original_1846_failed_fixture_retried':False,'production':False}
    (out/'actual.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print({k:v for k,v in report.items() if isinstance(v,(int,bool))})
if __name__=='__main__':main()
