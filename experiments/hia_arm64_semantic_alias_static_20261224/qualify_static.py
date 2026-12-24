"""Source VM only, independent pure semantics and exact ORR/RET word readback."""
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
sha=lambda b:hashlib.sha256(b).hexdigest()
BAD=(1<<64)-1
BT={2:'int.sub.wrap',4:'bit.and',5:'bit.or',6:'bit.xor'}

def corpus():
    # New standalone fixtures, no source or row matrix reused from original #1846.
    # Each return value is explicitly one original argument or zero.
    data=[]
    for i in range(4):
        j=(i+1)%4;k=(i+2)%4
        data.extend([
            (f'alias_lt_u_self_{i}',[[7,i,i,j,k]],4),
            (f'alias_lt_s_self_{i}',[[8,i,i,k,j]],4),
            (f'alias_select_u_same_{i}',[[7,i,j,k,k]],4),
            (f'alias_select_s_same_{i}',[[8,j,i,k,k]],4),
            (f'alias_sub_self_{i}',[[2,i,i,0,0]],4),
            (f'alias_xor_self_{i}',[[6,i,i,0,0]],4),
            (f'alias_and_self_{i}',[[4,i,i,0,0]],4),
            (f'alias_or_self_{i}',[[5,i,i,0,0]],4),
        ])
    data.extend([
      ('alias_chain_eq_ref',[[4,1,1,0,0],[5,4,1,0,0],[8,4,5,0,3],[5,6,3,0,0]],7),
      ('alias_chain_zero_ref',[[6,1,1,0,0],[2,2,2,0,0],[7,4,5,3,0],[4,6,0,0,0]],7),
      ('alias_chain_zero_arm',[[2,0,0,0,0],[6,3,3,0,0],[8,0,1,4,5],[5,6,4,0,0]],7),
      ('alias_chain_same_arm_ref',[[4,2,2,0,0],[5,2,4,0,0],[7,0,1,4,5]],6),
      ('alias_chain_signed_same_zero',[[6,0,0,0,0],[2,1,1,0,0],[8,4,5,2,3]],6),
      ('alias_chain_direct_ret',[[5,2,2,0,0],[7,0,0,1,4]],2),
      ('alias_chain_nested_select',[[7,1,1,0,2],[8,0,1,4,2],[7,5,4,1,3]],6),
      ('alias_chain_two_rules',[[4,0,0,0,0],[8,0,4,2,2]],5),
    ])
    return data

def fixture(name,rows,ret):
    refs=['a','b','c','d'];sig='a:u64,b:u64,c:u64,d:u64'
    lines=['hia-asm.v1 hepta.hia.program.v8 alias_fixture',f'exports({name})',f'fn {name}({sig}) -> (u64) effects() entry(entry)',f'block entry({sig})']
    for i,(op,a,b,c,d) in enumerate(rows):
        if op in BT:lines.append(f'  r{i}:u64 = {BT[op]}({refs[a]},{refs[b]})')
        else:
            x,y=refs[a],refs[b]
            if op==8:
                lines.extend([f'  sl{i}:i64 = int.cast({x}) {{"mode":"wrap"}}',f'  sr{i}:i64 = int.cast({y}) {{"mode":"wrap"}}']);x,y=f'sl{i}',f'sr{i}'
            lines.extend([f'  q{i}:bool = compare.lt({x},{y})',f'  r{i}:u64 = select(q{i},{refs[c]},{refs[d]})'])
        refs.append(f'r{i}')
    lines.extend([f'  ret({refs[ret]})','end'])
    return ('\n'.join(lines)+'\n').encode()

def source_core(core,values):
    """Use actual admitted Core ops and types, not packet row semantics."""
    f=core.as_dict()['functions'][0];doc=core.as_dict()
    assert len(doc['functions'])==1 and doc['exports']==[f['name']] and f['effects']==[] and f['returns']==['u64'] and len(f['blocks'])==1
    assert [p['type'] for p in f['params']]==['u64']*4
    block=f['blocks'][0];assert block['params']==f['params'];env={p['name']:v for p,v in zip(f['params'],values)};types={p['name']:p['type'] for p in f['params']}
    for op in block['ops']:
        k=op['op'];args=op['args'];v=[env[a] for a in args];t=[types[a] for a in args];assert len(op['out'])==1;out=op['out'][0]
        if k=='int.cast':
            assert t==['u64'] and out['type']=='i64' and op['attrs']=={'mode':'wrap'};r=v[0]
        elif k=='compare.lt':
            assert t in (['u64']*2,['i64']*2) and out['type']=='bool' and op['attrs']=={};r=z3.ULT(*v) if t[0]=='u64' else v[0]<v[1]
        elif k=='select':
            assert t==['bool','u64','u64'] and out['type']=='u64' and op['attrs']=={};r=z3.If(*v)
        else:
            assert k in BT.values() and t==['u64']*2 and op['attrs']=={} and out['type']=='u64'
            r={'int.sub.wrap':lambda:v[0]-v[1],'bit.xor':lambda:v[0]^v[1],'bit.and':lambda:v[0]&v[1],'bit.or':lambda:v[0]|v[1]}[k]()
        assert out['name'] not in env;env[out['name']]=r;types[out['name']]=out['type']
    t=block['term'];assert t['op']=='ret' and len(t['values'])==1 and types[t['values'][0]]=='u64'
    return env[t['values'][0]]

def pack(state):return sum(v<<(i*3) for i,v in enumerate(state))
def rowpack(row):return sum(v<<(i*4) for i,v in enumerate(row))
def model_step(state,row):
    op,a,b,c,d=row;aa,bb=state[a],state[b]
    if op in (7,8):
        cc,dd=state[c],state[d]
        if aa==bb:return dd,'compare_self_false'
        if cc==dd:return cc,'same_select_arm'
    elif aa==bb:
        if op in (2,6):return 4,'self_zero'
        if op in (4,5):return aa,'bit_idempotent'
    raise AssertionError('unsupported alias rule')

def decode(words,values):
    """Only exact unshifted ORR X0,XZR,Xm and RET X30; no writes else."""
    assert len(words) in (1,2) and words[-1]==0xd65f03c0
    if len(words)==1:return values[0]
    w=words[0];assert w&0xffe0ffff==0xaa0003e0
    m=(w>>16)&31;assert m in (1,2,3,31)
    return z3.BitVecVal(0,64) if m==31 else values[m]

def proof(label,formula):
    s=z3.Solver();s.set(timeout=10000);s.add(z3.Not(formula));result=s.check();assert result==z3.unsat,(label,str(result),s.reason_unknown() if result==z3.unknown else None)
    return {'label':label,'result':str(result),'query_sha256':sha(s.sexpr().encode())}

def rules():
    a,b,c,d=z3.BitVecs('rule_a rule_b rule_c rule_d',64);zero=z3.BitVecVal(0,64)
    fs=[('unsigned_self_false',z3.If(z3.ULT(a,a),c,d)==d),('signed_self_false',z3.If(a<a,c,d)==d),('unsigned_same_arm',z3.If(z3.ULT(a,b),c,c)==c),('signed_same_arm',z3.If(a<b,c,c)==c),('subtract_self_zero',a-a==zero),('xor_self_zero',a^a==zero),('and_idempotent',a&a==a),('or_idempotent',a|a==a)]
    return [proof(k,v) for k,v in fs]

def main():
    p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);a=p.parse_args();out=a.out.resolve();assert not out.exists() and shutil.disk_usage(out.parent).free>=3758096384
    src=(HERE/'semantic_alias_a64.hepta').read_bytes();assert src==render_assembly(document()).encode();core=assemble_program(src);o=emit_program_aarch64_direct(core);assert o.object_bytes==emit_program_aarch64_direct(core).object_bytes
    e=Elf(o.object_bytes,1);rels=e.relocs('.rela.text',e.symbols);assert all(v[0]==283 and v[2]==0 and (v[1] in e.defs or v[1]=='abort') for v in rels.values())
    out.mkdir();(out/'planner-static.o').write_bytes(o.object_bytes);(out/'planner.core.json').write_bytes(core.canonical_bytes)
    count=0
    def vm(name,args):
        nonlocal count
        count+=1;r=execute_program(core,name,args,max_steps=16384);assert r['status']=='returned' and len(r['values'])==1 and r['resources']['allocations']==r['resources']['loans_started']==0;return r['values'][0]
    algebra=rules();initial=pack([0,1,2,3,7,7,7,7]);assert vm('initial',[0])==initial
    # All controls are standalone new packet controls, not #1846 retries.
    controls=[('bad-init-selector','initial',[1]),('n-zero','step',[16,2,initial]),('n-five','step',[21,2,initial]),('slot-zero','step',[1,2,initial]),('slot-over','step',[33,2,initial]),('control-upper','step',[273,2,initial]),('row-upper','step',[17,(1<<20)|2,initial]),('unsupported-add','step',[17,1,initial]),('unsupported-mul','step',[17,3,initial]),('unsupported-eq','step',[17,9,initial]),('nonalias-sub','step',[17,rowpack([2,0,1,0,0]),initial]),('nonalias-xor','step',[17,rowpack([6,0,1,0,0]),initial]),('nonalias-and','step',[17,rowpack([4,0,1,0,0]),initial]),('nonalias-or','step',[17,rowpack([5,0,1,0,0]),initial]),('unsimplified-u-select','step',[17,rowpack([7,0,1,2,3]),initial]),('unsimplified-s-select','step',[17,rowpack([8,0,1,2,3]),initial]),('bad-arm','step',[17,rowpack([7,0,0,2,4]),initial]),('future-ref','step',[17,rowpack([6,4,4,0,0]),initial]),('extra-arm-binary','step',[17,rowpack([2,0,0,0,1]),initial]),('state-high','step',[17,2,initial|(1<<24)]),('state-bad-input','step',[17,2,initial^1]),('state-early-slot','step',[17,2,initial^(7<<12)]),('state-missing-past','step',[34,2,initial]),('finish-missing','finish',[1,4,initial,0]),('finish-ret-oob','finish',[1,5,initial,0]),('finish-selector','finish',[1,0,initial,3])]
    bad=[]
    for name,fn,args in controls:
        assert vm(fn,args)==BAD,name;bad.append({'name':name,'function':fn,'args':args,'actual_VM_refusal':True})
    records=[];mutants=[]
    with zipfile.ZipFile(out/'STATIC_REFERENCE_OBJECTS.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,rows,ret in corpus():
            assert shutil.disk_usage(out).free>=3758096384
            fs=fixture(name,rows,ret);fc=assemble_program(fs);v=z3.BitVecs('fixture_a fixture_b fixture_c fixture_d',64);want=source_core(fc,v)
            state=[0,1,2,3,7,7,7,7];actual=vm('initial',[0]);assert actual==pack(state)
            trace=[]
            for i,row in enumerate(rows,1):
                r,kind=model_step(state,row);state[i+3]=r
                prev=actual;actual=vm('step',[len(rows)|(i<<4),rowpack(row),actual]);assert actual==pack(state)
                trace.append({'row':row,'rule':kind,'actual_VM_before':prev,'actual_VM_after':actual,'actual_alias':r})
            retalias=state[ret];tail=[vm('finish',[len(rows),ret,actual,q]) for q in range(3)]
            expect=[1,0xd65f03c0,BAD] if retalias==0 else [2,0xaa0003e0|((31 if retalias==4 else retalias)<<16),0xd65f03c0]
            assert tail==expect;words=tail[1:1+tail[0]];text=struct.pack('<'+'I'*len(words),*words);got=decode(words,v);p=proof(name+'_actual_VM_words_exact_admitted_Core',got==want)
            ob=write_elf_object(text,[{'name':name,'offset':0,'size':len(text),'global':True}],[]);elf=Elf(ob,1);assert elf.body(name)==text and set(elf.defs)=={name} and elf.relocs('.rela.text',elf.symbols)=={}
            for ext,b in (('.hepta',fs),('.core.json',fc.canonical_bytes),('.o',ob)):
                zi=zipfile.ZipInfo(name+ext);zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)
            records.append({'name':name,'rows':rows,'return':ret,'source_sha256':sha(fs),'core_sha256':fc.sha256,'actual_alias_trace':trace,'return_alias':retalias,'actual_VM_tail':tail,'actual_VM_words':[f'{w:08x}' for w in words],'whole_word_proof':p,'object_sha256':sha(ob),'object_bytes':len(ob)})
            # Exact wrong-return machine mutant is SAT under the original source, never executed.
            wrong=[0xd65f03c0] if retalias!=0 else [0xaa0103e0,0xd65f03c0]
            s=z3.Solver();s.set(timeout=10000);s.add(decode(wrong,v)!=want);assert s.check()==z3.sat,name
            mutants.append({'name':name,'actual_result':'SAT','query_sha256':sha(s.sexpr().encode()),'wrong_words':[f'{w:08x}' for w in wrong],'model':[s.model().eval(x,model_completion=True).as_long() for x in v],'executed':False})
    # Three malformed instruction sequences explicitly refused by decoder.
    decoding=[]
    for ws in ([0xaa0403e0,0xd65f03c0],[0xaa0103e1,0xd65f03c0],[0xaa0103e0,0xd65f0020]):
        try:decode(ws,z3.BitVecs('mal_a mal_b mal_c mal_d',64))
        except AssertionError:decoding.append([f'{w:08x}' for w in ws])
        else:raise AssertionError('decoder incorrectly accepted')
    report={'schema':'hepta.audit.a64-semantic-result-alias-static.v1','source_sha256':sha(src),'core_sha256':core.sha256,'direct_static_helper_sha256':sha(o.object_bytes),'direct_static_helper_bytes':len(o.object_bytes),'duplicate_helper_exact':True,'helper_defined_symbols':len(e.defs),'helper_internal_CALL26':sum(v[1] in e.defs for v in rels.values()),'helper_abort_CALL26':sum(v[1]=='abort' for v in rels.values()),'actual_VM_calls':count,'actual_algebra_proofs':algebra,'actual_VM_packet_refusals':bad,'actual_decoder_refusals':decoding,'actual_fixture_count':len(records),'actual_rows':sum(len(r['rows']) for r in records),'actual_whole_word_proofs':len(records),'actual_static_reference_elf_count':len(records),'actual_static_reference_text_bytes':sum(4*len(r['actual_VM_words']) for r in records),'actual_rule_counts':{k:sum(t['rule']==k for r in records for t in r['actual_alias_trace']) for k in ('compare_self_false','same_select_arm','self_zero','bit_idempotent')},'actual_nonexecuted_SAT_mutants':mutants,'records':records,'archive_sha256':sha((out/'STATIC_REFERENCE_OBJECTS.zip').read_bytes()),'new_native_helper_execution':False,'new_QEMU_execution':False,'new_physical_execution':False,'production':False,'original_1846_failed_fixture_retried':False}
    (out/'actual.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print({k:v for k,v in report.items() if isinstance(v,(int,bool))})
if __name__=='__main__':main()
