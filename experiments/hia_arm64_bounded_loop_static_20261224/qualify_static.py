"""New bounded ordinary cyclic CFG -> actual native HIA source-VM A64 words."""
import argparse,gzip,hashlib,json,struct,sys,zipfile,shutil
from pathlib import Path
import z3
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from author import document
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program import execute_program,verify_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_machine_aarch64_elf import write_elf_object
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
sha=lambda b:hashlib.sha256(b).hexdigest();BAD=(1<<64)-1
OP={1:'int.add.wrap',2:'int.sub.wrap',3:'int.mul.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}
BASE={0x8b000000:1,0xcb000000:2,0x9b007c00:3,0x8a000000:4,0xaa000000:5,0xca000000:6}
REFERENCE='3c468ac1198f97c8e94db721ac0f8e3be3942766'
REF_PIN='6ce9231630b2bb81ed52786d46ac6dd59c223103f6c132c3c0edada20235bb1a'
def corpus():
    return [(f'a64_single_{k}_{exp}',exp,[k]) for k in range(1,7) for exp in range(6)]+[(f'a64_double_{k}_{m}_{exp}',exp,[k,m]) for k,m in ((1,6),(3,5)) for exp in range(6)]
def p(n,t='u64'):return {'name':n,'type':t}
def op(k,args,out,t='u64',attrs=None):return {'op':k,'args':args,'out':[p(out,t)],'attrs':attrs or {}}
def branch(c,y,ya,n,na):return {'op':'branch','cond':c,'then':{'target':y,'args':ya},'else':{'target':n,'args':na}}
def source(name,exp,ops):
    ps=[p('a'),p('b'),p('c')]
    entry={'id':'entry','params':ps,'ops':[op('const',[],'mask',attrs={'value':(1<<exp)-1}),op('bit.and',['a','mask'],'count'),op('const',[],'zero',attrs={'value':0}),op('compare.eq',['count','zero'],'done','bool')],'term':branch('done','exit',['b'],'loop',['count','b','c'])}
    body=[];v='lv'
    for i,k in enumerate(ops):name0=f'v{i}';body.append(op(OP[k],[v,'arg'],name0));v=name0
    body.extend([op('const',[],'one',attrs={'value':1}),op('int.sub.wrap',['lc','one'],'nextc'),op('const',[],'zero2',attrs={'value':0}),op('compare.eq',['nextc','zero2'],'done2','bool')])
    lp={'id':'loop','params':[p('lc'),p('lv'),p('arg')],'ops':body,'term':branch('done2','exit',[v],'loop',['nextc',v,'arg'])}
    ex={'id':'exit','params':[p('r')],'ops':[],'term':{'op':'ret','values':['r']}}
    doc={'schema':'hepta.hia.program.v8','module':'a64_bounded_pure_cyclic_static','exports':[name],'functions':[{'name':name,'params':ps,'returns':['u64'],'effects':[],'entry':'entry','blocks':[entry,lp,ex]}]}
    c=verify_program(doc);raw=render_assembly(doc).encode();assert assemble_program(raw).canonical_bytes==c.canonical_bytes;return c,raw

def extract(c):
    """Independent exact typed ordinary CFG contract, no packet inference."""
    d=c.as_dict();assert len(d['functions'])==1;f=d['functions'][0];assert d['exports']==[f['name']] and f['effects']==[] and f['returns']==['u64'] and [x['type'] for x in f['params']]==['u64']*3 and len(f['blocks'])==3
    blocks={b['id']:b for b in f['blocks']};e=blocks[f['entry']];assert e['params']==f['params'] and len(e['ops'])==4
    a,b,arg=[x['name'] for x in f['params']]
    def require(o,k,args,t='u64',attrs=None):
        assert o['op']==k and o['args']==args and len(o['out'])==1 and o['out'][0]['type']==t and o['attrs']==(attrs or {});return o['out'][0]['name']
    m,an,z,cmp=e['ops'];mask=m['attrs']['value'];assert type(mask)==int and mask in (0,1,3,7,15,31);exp=(mask+1).bit_length()-1
    mn=require(m,'const',[],attrs={'value':mask});count=require(an,'bit.and',[a,mn]);zero=require(z,'const',[],attrs={'value':0});cond=require(cmp,'compare.eq',[count,zero],'bool')
    t=e['term'];assert t['op']=='branch' and t['cond']==cond and t['then']['args']==[b] and t['else']['args']==[count,b,arg];exit_id=t['then']['target'];loop_id=t['else']['target'];assert set(blocks)=={f['entry'],loop_id,exit_id}
    l=blocks[loop_id];assert [x['type'] for x in l['params']]==['u64']*3 and len(l['ops']) in (5,6);lc,lv,cname=[x['name'] for x in l['params']];ops=[]
    for q in l['ops'][:-4]:
        k=next(k for k,v in OP.items() if v==q['op']);lv=require(q,OP[k],[lv,cname]);ops.append(k)
    one,sub,z2,cmp2=l['ops'][-4:];one=require(one,'const',[],attrs={'value':1});nc=require(sub,'int.sub.wrap',[lc,one]);zero2=require(z2,'const',[],attrs={'value':0});done=require(cmp2,'compare.eq',[nc,zero2],'bool')
    assert l['term']==branch(done,exit_id,[lv],loop_id,[nc,lv,cname]);x=blocks[exit_id];assert len(x['params'])==1 and x['params'][0]['type']=='u64' and x['ops']==[] and x['term']=={'op':'ret','values':[x['params'][0]['name']]}
    return exp,ops

def root_reference(path):
    assert sha(path.read_bytes())==REF_PIN;v=json.loads(gzip.decompress(path.read_bytes()));ref=[]
    for name,r in sorted(v.items()):
        raw=bytes.fromhex(r['source_hex']);c=assemble_program(raw);assert sha(raw)==r['source_sha256'] and c.sha256==r['core_sha256'];exp,ops=extract(c);assert len(ops)==1;ref.append({'name':name,'exp':exp,'ops':ops,'exact_Core_sha256':c.sha256,'exact_source_sha256':sha(raw)})
    assert len(ref)==36 and {(x['exp'],x['ops'][0]) for x in ref}=={(e,k) for k in range(1,7) for e in range(6)}
    return ref

def calc(k,a,b):return {1:lambda:a+b,2:lambda:a-b,3:lambda:a*b,4:lambda:a&b,5:lambda:a|b,6:lambda:a^b}[k]()
def decode(words):
    assert len(words) in (8,9);w=words[0];assert w&0xffe0001f==0xd2800003;mask=(w>>5)&65535;assert mask in (0,1,3,7,15,31)
    assert words[1]==0x8a030003 and words[2]==0xaa0103e0
    w=words[3];assert w&0xff00001f==0xb4000003
    def delta(w):
        x=(w>>5)&0x7ffff;return x-(1<<19) if x&(1<<18) else x
    fd=delta(w);ret=len(words)-1;assert 3+fd==ret
    sub=len(words)-3;back=sub+1;assert words[sub]==0xf1000463 and words[back]&0xff00001f==0x54000001 and words[ret]==0xd65f03c0
    bd=delta(words[back]);assert back+bd==4
    ops=[]
    for w in words[4:sub]:assert w&(0x001f03ff)==(2<<16) and w&0xffe0fc00 in BASE;ops.append(BASE[w&0xffe0fc00])
    assert len(ops) in (1,2)
    geo={'actual_forward_CBZ_word_index':3,'actual_forward_imm19':fd,'actual_zero_target_word_index':ret,'actual_loop_head_word_index':4,'actual_SUBS_word_index':sub,'actual_backedge_BNE_word_index':back,'actual_backedge_signed_imm19':bd,'actual_backedge_target_word_index':4,'actual_final_RET_word_index':ret,'actual_counter_register':3,'actual_accumulator_register':0,'actual_recurrence_argument_register':2,'memory_or_other_control_transfer':False}
    return mask,ops,geo

def unsat(label,formula):
    s=z3.Solver();s.set(timeout=10000);s.add(z3.Not(formula));pre=sha(s.sexpr().encode());r=s.check();assert r==z3.unsat,(label,str(r));return {'label':label,'actual_result':'UNSAT','precheck_query_sha256':pre}
def control_proofs():
    a,n,j,c=z3.BitVecs('cnt_a cnt_n cnt_j cnt_c',64);zero=z3.BitVecVal(0,64);res=[]
    for exp in range(6):
        mask=(1<<exp)-1;count=a&mask;res.append(unsat(f'bounded_mask_exp{exp}',z3.ULE(count,z3.BitVecVal(mask,64))))
    rem=z3.If(z3.ULT(j,n),n-j,zero);rem1=z3.If(rem!=0,rem-1,rem);expected=z3.If(z3.ULT(j+1,n),n-(j+1),zero);domain=z3.And(z3.ULE(n,31),z3.ULT(j,31))
    res.extend([unsat('strict_decrement_nonzero_no_wrap',z3.Implies(c!=0,z3.ULT(c-1,c))),unsat('SUBS_zero_iff_last_iteration',z3.Implies(c!=0,(c-1==0)==(c==1))),unsat('bounded_counter_induction',z3.Implies(domain,rem1==expected)),unsat('BNE_continues_exactly_when_remaining_nonzero',z3.Implies(z3.And(domain,rem!=0),(rem-1!=0)==z3.ULT(j+1,n))),unsat('counter_terminates_by_31',z3.Implies(z3.ULE(n,31),z3.If(z3.ULT(z3.BitVecVal(31,64),n),n-31,zero)==0)),unsat('zero_entry_skips_recurrence',z3.Implies(z3.ULE(n,31),(n==0)==z3.Not(z3.ULT(zero,n))))])
    return res

def model(mask,ops,a,b,c):
    n=a&mask;v=b
    for j in range(mask):
        x=v
        for k in ops:x=calc(k,x,c)
        v=z3.If(z3.ULT(z3.BitVecVal(j,64),n),x,v)
    return v
def prove(c,words):
    exp,sops=extract(c);sm=(1<<exp)-1;mm,mops,geo=decode(words);a,b,v=z3.BitVecs('loop_a loop_b loop_arg',64);sone=mone=b
    for k in sops:sone=calc(k,sone,v)
    for k in mops:mone=calc(k,mone,v)
    q=[unsat('initial_mask_count_exact',(a&sm)==(a&mm)),unsat('decoded_recurrence_step_exact',sone==mone),unsat('whole_machine_semantics_under_proved_bounded_control',model(mm,mops,a,b,v)==model(sm,sops,a,b,v))]
    return q,geo

def concrete(mask,ops,args):
    a,b,c=args;n=a&mask;val=b
    for _ in range(n):
        for k in ops:val=calc(k,val,c)&BAD
    return val,n
CASES=[[0,0,0],[1,1,2],[31,BAD,1],[32,3,BAD],[BAD,BAD,BAD],[1<<63,7,3],[(1<<63)-1,17,19],[2,0,0],[16,0x123456789abcdef0,0xfeedface],[33,17,23]]
def main():
    p=argparse.ArgumentParser();p.add_argument('--reference',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();out=a.out.resolve();assert not out.exists() and shutil.disk_usage(out.parent).free>=3758096384
    ref=root_reference(a.reference);src=(HERE/'bounded_loop_a64.hepta').read_bytes();assert src==render_assembly(document()).encode();c=assemble_program(src);o=emit_program_aarch64_direct(c);assert o.object_bytes==emit_program_aarch64_direct(c).object_bytes;e=Elf(o.object_bytes,1);rels=e.relocs('.rela.text',e.symbols);assert all(v[0]==283 and v[2]==0 and (v[1] in e.defs or v[1]=='abort') for v in rels.values())
    out.mkdir();(out/'planner-static.o').write_bytes(o.object_bytes);(out/'planner.core.json').write_bytes(c.canonical_bytes)
    controls=control_proofs();calls=sourcecalls=0
    def vm(args):
        nonlocal calls
        calls+=1;r=execute_program(c,'loop_word',args,max_steps=16384);assert r['status']=='returned' and len(r['values'])==1 and r['resources']['allocations']==r['resources']['loans_started']==0;return r['values'][0]
    bad=[]
    for label,args in [('exp6',[6,1,0,0]),('exp-high',[BAD,1,0,0]),('op1-zero',[1,0,0,0]),('op1-seven',[1,7,0,0]),('op2-seven',[1,1,7,0]),('query-oob-single',[1,1,0,9]),('query-oob-double',[1,1,6,10]),('query-high',[1,1,0,BAD])]:
        assert vm(args)==BAD,label;bad.append({'name':label,'args':args,'actual_VM_refusal':True})
    rows=[];neg=[]
    with zipfile.ZipFile(out/'STATIC_REFERENCE_OBJECTS.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,exp,ops in corpus():
            fc,raw=source(name,exp,ops);assert extract(fc)==(exp,ops);ctrl=[exp,ops[0],ops[1] if len(ops)==2 else 0];n=vm(ctrl+[0]);assert n==7+len(ops);words=[vm(ctrl+[q]) for q in range(1,n+1)];assert vm(ctrl+[n+1])==BAD
            q,geo=prove(fc,words);mm,mops,_=decode(words);assert (mm,mops)==((1<<exp)-1,ops);text=struct.pack('<'+'I'*len(words),*words);obj=write_elf_object(text,[{'name':name,'offset':0,'size':len(text),'global':True}],[]);ee=Elf(obj,1);assert ee.body(name)==text and set(ee.defs)=={name} and ee.relocs('.rela.text',ee.symbols)=={}
            observations=[]
            for args in CASES:
                expected,count=concrete((1<<exp)-1,ops,args);modelresult,modelcount=concrete(mm,mops,args);r=execute_program(fc,name,args,max_steps=16384);sourcecalls+=1
                assert r['status']=='returned' and r['values']==[expected] and expected==modelresult and count==modelcount and count<=31
                observations.append({'args':args,'actual_ordinary_source_VM_result':expected,'static_machine_model_result':modelresult,'static_iteration_count':count})
            rows.append({'name':name,'exp':exp,'ops':ops,'source_sha256':sha(raw),'core_sha256':fc.sha256,'actual_VM_descriptor':ctrl,'actual_VM_word_count':n,'actual_VM_words':[f'{w:08x}' for w in words],'actual_out_of_range_selector_refusal':True,'actual_geometry':geo,'proofs':q,'actual_ordinary_source_VM_observations':observations,'object_sha256':sha(obj),'object_bytes':len(obj)})
            for ext,v in (('.hepta',raw),('.core.json',fc.canonical_bytes),('.o',obj)):
                zi=zipfile.ZipInfo(name+ext);zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,v)
            # Each actual body must refuse two wrong branch targets independently.
            for label,idx,bit in [('wrong_forward_target',geo['actual_forward_CBZ_word_index'],32),('wrong_backedge_target',geo['actual_backedge_BNE_word_index'],32)]:
                w=words[:];w[idx]^=bit
                try:decode(w)
                except AssertionError:neg.append({'name':name,'control':label,'result':'structural_refusal','words':[f'{x:08x}' for x in w],'executed':False})
                else:raise AssertionError(label)
            # Genuine wrong semantic machine code still structurally valid -> SAT.
            if name in ('a64_single_1_1','a64_double_1_6_1'):
                for label,index,word in [('wrong_mask',0,0xd2800063),('wrong_recurrence',4,0xcb020000)]:
                    w=words[:];w[index]=word;mask,ks,_=decode(w);aa,bb,cc=z3.BitVecs('mut_loop_a mut_loop_b mut_loop_c',64);s=z3.Solver();s.set(timeout=10000);s.add(model(mask,ks,aa,bb,cc)!=model((1<<exp)-1,ops,aa,bb,cc));pre=sha(s.sexpr().encode());assert s.check()==z3.sat
                    neg.append({'name':name,'control':label,'result':'SAT','precheck_query_sha256':pre,'words':[f'{x:08x}' for x in w],'model':[s.model().eval(x,model_completion=True).as_long() for x in (aa,bb,cc)],'executed':False})
    report={'schema':'hepta.audit.a64-bounded-pure-loop-static.v1','source_sha256':sha(src),'core_sha256':c.sha256,'static_helper_sha256':sha(o.object_bytes),'static_helper_bytes':len(o.object_bytes),'static_helper_defined_symbols':len(e.defs),'static_helper_internal_CALL26':sum(v[1] in e.defs for v in rels.values()),'static_helper_abort_CALL26':sum(v[1]=='abort' for v in rels.values()),'x64_reference_exact_commit':REFERENCE,'x64_reference_fixture_gzip_sha256':REF_PIN,'x64_reference_ordinary_shape_readbacks':ref,'x64_reference_target_reexecuted':False,'actual_native_planner_source_VM_calls':calls,'actual_ordinary_fixture_source_VM_calls':sourcecalls,'actual_control_termination_proofs':controls,'actual_fixture_count':len(rows),'actual_one_recurrence_cases':sum(len(x['ops'])==1 for x in rows),'actual_two_recurrence_cases':sum(len(x['ops'])==2 for x in rows),'actual_per_fixture_all_input_proofs':sum(len(x['proofs']) for x in rows),'actual_static_reference_ELF_count':len(rows),'actual_static_reference_text_bytes':sum(4*len(x['actual_VM_words']) for x in rows),'actual_invalid_VM_descriptors':bad,'actual_nonexecuted_mutants':neg,'actual_records':rows,'actual_archive_sha256':sha((out/'STATIC_REFERENCE_OBJECTS.zip').read_bytes()),'new_native_helper_execution':False,'new_native_target_execution':False,'QEMU_execution':False,'physical_execution':False,'production':False,'original_1846_failed_fixture_retried':False}
    (out/'actual.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print({k:v for k,v in report.items() if isinstance(v,(bool,int))})
if __name__=='__main__':main()
