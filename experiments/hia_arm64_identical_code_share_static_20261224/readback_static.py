"""Independent retained-output readback only, no VM or target replay."""
import argparse,itertools,json,struct
from pathlib import Path
from qualify_static import (HERE,sha,PARENT,PINS,assemble_program,emit_program_aarch64_direct,Elf,write_elf_object,MachineObjectError,load_parent,exact_word_proof,BODIES,BODY_WORDS,verify_alias,build_alias)

def valid_geometry(x):
    fields=[(x>>(i*4))&15 for i in range(5)];ranges=[]
    for k,off in enumerate(fields):
        if off==15:continue
        end=off+len(BODY_WORDS[k])
        if end>9:return None
        ranges.append((off,end,k))
    cursor=0;order=[]
    for l,r,k in sorted(ranges):
        if l!=cursor:return None
        cursor=r;order.append(k)
    return order,cursor

def verify_transition(row):
    order,end=valid_geometry(row['before']);assert order==row['order'];k=row['key'];w=BODY_WORDS[k];assert row['words']==[len(w),w[0],w[1] if len(w)==2 else 0]
    old=row['before'];st,off,new,total=row['actual_VM_outputs'];oldoff=(old>>(4*k))&15
    if oldoff==15:
        assert (st,off,new,total)==((old&~(15<<(4*k)))|(end<<(4*k)),end*4,1,(end+len(w))*4)
        assert valid_geometry(st)==(order+[k],total//4)
    else:
        assert (st,off,new,total)==(old,oldoff*4,0,end*4)
    return old,k

def main():
    p=argparse.ArgumentParser();p.add_argument('--parent',required=True,type=Path);p.add_argument('--actual',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();out=a.actual;raw=(out/'actual.json').read_bytes();r=json.loads(raw)
    assert r['exact_parent_commit']==PARENT and r['parent_pins']==PINS;inputs=load_parent(a.parent)
    src=(HERE/'code_share_a64.hepta').read_bytes();c=assemble_program(src);obj=(out/'planner-static.o').read_bytes();assert sha(src)==r['source_sha256'] and c.sha256==r['core_sha256'] and c.canonical_bytes==(out/'planner.core.json').read_bytes() and sha(obj)==r['static_helper_sha256'] and emit_program_aarch64_direct(c).object_bytes==obj
    # Independent exhaustiveness: check the complete 20-bit geometry space.
    admitted={x for x in range(1<<20) if valid_geometry(x) is not None};assert len(admitted)==326
    pairs=set()
    for t in r['actual_finite_state_transition_trace']:
        pair=verify_transition(t);assert pair not in pairs;pairs.add(pair)
    assert pairs==set(itertools.product(admitted,range(5))) and len(pairs)==1630
    ordinary=(out/'ordinary_nonoverlap.o').read_bytes();shared=(out/'explicit_static_alias.o').read_bytes();assert sha(ordinary)==r['actual_ordinary_object_sha256'] and sha(shared)==r['actual_shared_object_sha256']
    old=Elf(ordinary,1);new=Elf(shared,1);expected={};rows=[];state=(1<<20)-1;baseline=[];base=bytearray();text=bytearray();prior=[]
    for (name,body,core,q),t in zip(inputs,r['actual_corpus_plan_trace']):
        assert t['symbol']==name and t['prior_source_sha256']==q['source_sha256'] and t['prior_core_sha256']==q['core_sha256'] and t['prior_object_sha256']==q['object_sha256'] and t['actual_input_full_body_hex']==body.hex() and t['actual_VM_before']==state
        k=BODIES.index(body);w=BODY_WORDS[k];verify_transition({'order':prior,'key':k,'words':[len(w),w[0],w[1] if len(w)==2 else 0],'before':state,'actual_VM_outputs':t['actual_VM_outputs']})
        st,off,insert,total=t['actual_VM_outputs'];state=st
        if insert:assert off==len(text);text.extend(body);prior.append(k)
        assert len(text)==total and text[off:off+len(body)]==body;expected[name]=(body,off);rows.append({'name':name,'offset':off,'body':body});baseline.append({'name':name,'offset':len(base),'size':len(body),'global':True});base.extend(body)
        assert old.body(name)==new.body(name)==body and exact_word_proof(name,core,new.body(name))==t['all_input_shared_body_proof']
    assert len(expected)==40 and len(text)==r['actual_shared_text_bytes']==36 and len(base)==r['actual_original_nonoverlap_text_bytes']==292
    assert old.relocs('.rela.text',old.symbols)=={} and new.relocs('.rela.text',new.symbols)=={} and verify_alias(shared,expected)==r['actual_shared_metadata'] and write_elf_object(bytes(base),baseline,[])==ordinary and build_alias(bytes(text),rows)==shared
    try:write_elf_object(bytes(text),[{'name':x['name'],'offset':x['offset'],'size':len(x['body']),'global':True} for x in rows],[])
    except MachineObjectError as exc:assert str(exc)==r['actual_ordinary_overlap_refusal']=='function symbol ranges overlap'
    else:raise AssertionError('ordinary gate changed')
    for t in r['actual_static_binary_mutation_refusals']:
        x=bytearray(shared);x[t['offset']]^=t['xor']
        try:verify_alias(bytes(x),expected)
        except (AssertionError,ValueError,struct.error):assert t['actual_static_refusal']
        else:raise AssertionError(t['name'])
    result={'all_2pow20_static_layout_geometry_encodings_checked':1<<20,'actual_valid_geometry_count':len(admitted),'actual_finite_transition_readbacks':len(pairs),'actual_source_to_shared_body_all_input_proof_readbacks':len(expected),'actual_ordinary_and_explicit_alias_object_byte_readbacks':2,'actual_binary_mutation_refusal_readbacks':len(r['actual_static_binary_mutation_refusals']),'actual_ordinary_overlap_refusal_unchanged':True,'actual_report_sha256':sha(raw),'new_VM_run':False,'new_native_helper_target_QEMU_or_physical_execution':False,'function_pointer_identity_unchanged_claim':False}
    a.output.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(result)
if __name__=='__main__':main()
