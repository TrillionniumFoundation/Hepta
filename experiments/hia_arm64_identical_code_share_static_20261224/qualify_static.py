"""Exact #1855 source-VM word custody -> new native source-VM layout -> static ELF."""
import argparse,gzip,hashlib,itertools,json,struct,sys,zipfile,shutil
from pathlib import Path
import z3
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from author import document
from alias_elf import BODIES,BODY_WORDS,build_alias,verify_alias
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program import execute_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_machine_aarch64_elf import write_elf_object,MachineObjectError
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
sha=lambda b:hashlib.sha256(b).hexdigest()
BAD=(1<<64)-1
PARENT='8f0737bea7eb25f80cf041dfec46f1bdfb02b7f0'
PINS={'STATIC_REFERENCE_OBJECTS.zip':'ad785e78ae2c75fa2de220f09b7ef4442e648be3a96b2833db5501c00b4d3c4b','actual.json.gz':'aa4bb8f3ad7626f615be6a09a667b42245d2783a2607ccca35316bf41aa0c7c9','independent-readback.json':'03fd284abca69514d0b480c0ea6d178b2aee9fa6cfa6f9c350f5a3c29a569eda'}
def source_result(core,v):
    """Independent direct evaluation of actual admitted Core types and ops."""
    doc=core.as_dict();assert len(doc['functions'])==1;f=doc['functions'][0];assert f['returns']==['u64'] and f['effects']==[] and len(f['blocks'])==1 and [p['type'] for p in f['params']]==['u64']*4 and doc['exports']==[f['name']]
    b=f['blocks'][0];assert b['params']==f['params'];env={p['name']:(x,p['type']) for p,x in zip(f['params'],v)}
    for op in b['ops']:
        name=op['op'];a=[env[k] for k in op['args']];typ=[t for _,t in a];args=[x for x,_ in a];assert len(op['out'])==1;o=op['out'][0]
        if name=='int.cast':
            assert typ==['u64'] and o['type']=='i64' and op['attrs']=={'mode':'wrap'};x=args[0]
        elif name=='compare.lt':
            assert typ in (['u64']*2,['i64']*2) and o['type']=='bool' and op['attrs']=={};x=z3.ULT(*args) if typ[0]=='u64' else args[0]<args[1]
        elif name=='select':
            assert typ==['bool','u64','u64'] and o['type']=='u64' and op['attrs']=={};x=z3.If(*args)
        else:
            assert typ==['u64']*2 and o['type']=='u64' and op['attrs']=={}
            l,r=args;x={'int.sub.wrap':lambda:l-r,'bit.xor':lambda:l^r,'bit.and':lambda:l&r,'bit.or':lambda:l|r}[name]()
        assert o['name'] not in env;env[o['name']]=(x,o['type'])
    assert b['term']['op']=='ret' and len(b['term']['values'])==1;x,t=env[b['term']['values'][0]];assert t=='u64';return x

def exact_word_proof(name,core,body):
    words=struct.unpack('<'+'I'*(len(body)//4),body);assert words[-1]==0xd65f03c0 and len(words) in (1,2)
    v=z3.BitVecs('alias_a alias_b alias_c alias_d',64);want=source_result(core,v)
    if len(words)==1:got=v[0]
    else:
        w=words[0];assert w&0xffe0ffff==0xaa0003e0;m=(w>>16)&31;assert m in (1,2,3,31);got=v[m] if m!=31 else z3.BitVecVal(0,64)
    s=z3.Solver();s.set(timeout=10000);s.add(got!=want);r=s.check();assert r==z3.unsat,(name,str(r))
    return {'result':str(r),'sha256':sha(s.sexpr().encode())}

def load_parent(parent):
    assert all(sha((parent/k).read_bytes())==v for k,v in PINS.items())
    prev=json.loads(gzip.decompress((parent/'actual.json.gz').read_bytes()));rb=json.loads((parent/'independent-readback.json').read_bytes());assert rb['actual_static_object_and_whole_word_proof_readbacks']==40 and rb['actual_report_sha256']==sha(gzip.decompress((parent/'actual.json.gz').read_bytes()))
    assert prev['actual_fixture_count']==40 and prev['actual_static_reference_text_bytes']==292 and prev['archive_sha256']==PINS['STATIC_REFERENCE_OBJECTS.zip'] and not prev['new_QEMU_execution']
    result=[]
    with zipfile.ZipFile(parent/'STATIC_REFERENCE_OBJECTS.zip') as z:
        assert len(z.namelist())==len(set(z.namelist()))==120
        for r in prev['records']:
            n=r['name'];src=z.read(n+'.hepta');c=assemble_program(src);assert sha(src)==r['source_sha256'] and c.sha256==r['core_sha256'] and c.canonical_bytes==z.read(n+'.core.json')
            obj=z.read(n+'.o');assert sha(obj)==r['object_sha256'];e=Elf(obj,1);body=e.body(n);assert set(e.defs)=={n} and e.relocs('.rela.text',e.symbols)=={} and body in BODIES and body==b''.join(struct.pack('<I',int(x,16)) for x in r['actual_VM_words'])
            assert obj==write_elf_object(body,[{'name':n,'offset':0,'size':len(body),'global':True}],[])
            result.append((n,body,c,r))
    assert len(result)==40 and len({n for n,_,_,_ in result})==40 and set(b for _,b,_,_ in result)==set(BODIES)
    return result

def state_of(order):
    state=[15]*5;used=0
    for k in order:state[k]=used;used+=len(BODY_WORDS[k])
    return sum(x<<(4*k) for k,x in enumerate(state)),used

def expect(order,k):
    state,count=state_of(order)
    if k in order:
        off=(state>>(k*4))&15;return [state,4*off,0,4*count]
    after,total=state_of((*order,k));return [after,4*count,1,4*total]

def packet(k):
    w=BODY_WORDS[k];return [len(w),w[0],w[1] if len(w)==2 else 0]
def main():
    p=argparse.ArgumentParser();p.add_argument('--parent',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();out=a.out.resolve();assert not out.exists() and shutil.disk_usage(out.parent).free>=3758096384
    inputs=load_parent(a.parent);src=(HERE/'code_share_a64.hepta').read_bytes();assert src==render_assembly(document()).encode();c=assemble_program(src);o=emit_program_aarch64_direct(c);assert o.object_bytes==emit_program_aarch64_direct(c).object_bytes;e=Elf(o.object_bytes,1);rel=e.relocs('.rela.text',e.symbols);assert all(v[0]==283 and v[2]==0 and (v[1] in e.defs or v[1]=='abort') for v in rel.values())
    out.mkdir();(out/'planner-static.o').write_bytes(o.object_bytes);(out/'planner.core.json').write_bytes(c.canonical_bytes)
    calls=0
    def vm(fn,args):
        nonlocal calls
        calls+=1;r=execute_program(c,fn,args,max_steps=16384);assert r['status']=='returned' and len(r['values'])==1 and r['resources']['allocations']==r['resources']['loans_started']==0;return r['values'][0]
    state=vm('initial',[0]);assert state==state_of(())[0]
    # Every valid canonical state is one permutation-prefix: 1+5+20+60+120+120=326.
    trace=[];states=set()
    for n in range(6):
        for order in itertools.permutations(range(5),n):
            st,count=state_of(order);assert st not in states;states.add(st)
            for k in range(5):
                args=[*packet(k),st];got=[vm('step',args+[q]) for q in range(4)];assert got==expect(order,k),(order,k,got)
                trace.append({'order':order,'before':st,'key':k,'words':packet(k),'actual_VM_outputs':got})
    assert len(states)==326 and len(trace)==1630
    print('actual finite VM state transitions',len(trace),'calls',calls,flush=True)
    # Invalid geometry and unsupported code never produce layout authority.
    good=state_of((0,1,2,3,4))[0];ini=state_of(())[0];base=packet(1);badcases=[('init-q','initial',[1])]
    for label,n,w0,w1,st,q in [('zero-len',0,0,0,ini,0),('long-len',3,0xaa0103e0,0xd65f03c0,ini,0),('unexpected-NOP',1,0xd503201f,0,ini,0),('bad-tail',2,0xaa0103e0,0xd65f0020,ini,0),('unknown-register',2,0xaa0403e0,0xd65f03c0,ini,0),('shifted-orr',2,0xaa0107e0,0xd65f03c0,ini,0),('extra-word',1,0xd65f03c0,1,ini,0),('word-high',2,0x1aa0103e0,0xd65f03c0,ini,0),('state-high',*base,ini|(1<<20),0),('gap-first',*base,(ini&~15)|1,0),('overlap',*base,0xfff00,0),('offset-outside',*base,(ini&~15)|9,0),('two-word-end-outside',*base,(ini&~240)|(8<<4),0),('state-incomplete-gap',*base,0xfff20,0),('query-outside',*base,good,4)]:badcases.append((label,'step',[n,w0,w1,st,q]))
    bad=[]
    for name,fn,args in badcases:
        assert vm(fn,args)==BAD,name;bad.append({'name':name,'function':fn,'args':args,'actual_VM_refusal':True})
    vm_initial=vm('initial',[0]);assert vm_initial==ini
    state=vm_initial;order=();text=bytearray();rows=[];observed=[];base_text=bytearray();base_rows=[];expected={}
    for name,body,core,prior in inputs:
        k=BODIES.index(body);got=[vm('step',[*packet(k),state,q]) for q in range(4)];assert got==expect(order,k);st,offset,new,total=got
        if new:assert offset==len(text);text.extend(body);order=(*order,k)
        assert len(text)==total and bytes(text[offset:offset+len(body)])==body;rows.append({'name':name,'offset':offset,'body':body});expected[name]=(body,offset)
        base_rows.append({'name':name,'offset':len(base_text),'size':len(body),'global':True});base_text.extend(body)
        observed.append({'symbol':name,'prior_source_sha256':prior['source_sha256'],'prior_core_sha256':prior['core_sha256'],'prior_object_sha256':prior['object_sha256'],'actual_input_full_body_hex':body.hex(),'actual_VM_before':state,'actual_VM_outputs':got,'all_input_shared_body_proof':exact_word_proof(name,core,body)})
        state=st
    assert len(text)==36 and len(base_text)==292 and len(order)==5
    ordinary=write_elf_object(bytes(base_text),base_rows,[]);eo=Elf(ordinary,1);assert all(eo.body(n)==b for n,b,_,_ in inputs) and eo.relocs('.rela.text',eo.symbols)=={}
    try:write_elf_object(bytes(text),[{'name':r['name'],'offset':r['offset'],'size':len(r['body']),'global':True} for r in rows],[])
    except MachineObjectError as exc:
        assert str(exc)=='function symbol ranges overlap';old_refusal=str(exc)
    else:raise AssertionError('ordinary overlap gate changed')
    shared=build_alias(bytes(text),rows);meta=verify_alias(shared,expected);ee=Elf(shared,1);assert len(ee.defs)==40 and all(ee.body(n)==b for n,b,_,_ in inputs) and not ee.relocs('.rela.text',ee.symbols)
    (out/'ordinary_nonoverlap.o').write_bytes(ordinary);(out/'explicit_static_alias.o').write_bytes(shared)
    # Actual negative binary mutations: changed machine, alias offset/size, relocs, flags and metadata.
    shoff=struct.unpack_from('<Q',shared,40)[0];h=[struct.unpack_from('<IIQQQQIIQQ',shared,shoff+64*i) for i in range(7)];so=h[3][4]+72
    mutations=[('text-byte',h[1][4],1),('symbol-partial-offset',so+8,4),('symbol-size',so+16,4),('symbol-binding',so+4,16),('symbol-name',so,1),('relocation-size',shoff+2*64+32,24),('text-writable',shoff+1*64+8,1),('header-machine',18,1),('stack-exec',shoff+6*64+8,4),('section-table-extent',40,8)]
    negatives=[]
    for name,off,bit in mutations:
        x=bytearray(shared);x[off]^=bit
        try:verify_alias(bytes(x),expected)
        except (AssertionError,ValueError,struct.error):negatives.append({'name':name,'offset':off,'xor':bit,'actual_static_refusal':True})
        else:raise AssertionError(name)
    r={'schema':'hepta.audit.a64-exact-code-sharing.static.v1','exact_parent_commit':PARENT,'parent_pins':PINS,'source_sha256':sha(src),'core_sha256':c.sha256,'static_helper_bytes':len(o.object_bytes),'static_helper_sha256':sha(o.object_bytes),'static_helper_definitions':len(e.defs),'static_helper_internal_CALL26':sum(v[1] in e.defs for v in rel.values()),'static_helper_abort_CALL26':sum(v[1]=='abort' for v in rel.values()),'actual_native_source_VM_calls':calls,'actual_finite_state_count':len(states),'actual_finite_transitions':len(trace),'actual_finite_state_transition_trace':trace,'actual_invalid_packet_refusals':bad,'actual_corpus_symbol_count':len(observed),'actual_corpus_source_all_input_whole_body_proofs':len(observed),'actual_corpus_plan_trace':observed,'actual_shared_metadata':meta,'actual_original_nonoverlap_text_bytes':len(base_text),'actual_shared_text_bytes':len(text),'actual_text_bytes_saved':len(base_text)-len(text),'actual_ordinary_object_bytes':len(ordinary),'actual_ordinary_object_sha256':sha(ordinary),'actual_shared_object_bytes':len(shared),'actual_shared_object_sha256':sha(shared),'actual_ordinary_overlap_refusal':old_refusal,'actual_static_binary_mutation_refusals':negatives,'function_pointer_identity_unchanged_claim':False,'new_native_helper_execution':False,'new_QEMU_execution':False,'new_target_execution':False,'physical_execution':False,'ordinary_default_changed':False,'production':False}
    (out/'actual.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print({k:v for k,v in r.items() if isinstance(v,(bool,int))})
if __name__=='__main__':main()
