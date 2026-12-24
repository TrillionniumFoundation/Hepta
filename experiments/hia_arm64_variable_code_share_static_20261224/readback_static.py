"""Independent actual equality, first-representative, source and ELF readback."""
import argparse,collections,json,struct,zipfile
from pathlib import Path
from qualify_static import (HERE,sha,PARENT,PINS,load_parent,assemble_program,emit_program_aarch64_direct,Elf,verify_alias,build_alias,ordinary,shape,refusal,write_elf_object)

def read_pair(a,b,t):
    n=len(a['words']);assert len(b['words'])==n and t['candidate']==b['id'] and t['actual_VM_begin']==n
    state=n;steps=t['steps'];assert 1<=len(steps)<=n
    for i,(x,y,s) in enumerate(zip(a['words'],b['words'],steps)):
        out=n|((i+1)<<7)|((1<<14) if x!=y else 0)
        assert s=={'before':state,'index':i,'word_a':x,'word_b':y,'actual_VM_after':out};state=out
        if x!=y:assert i+1==len(steps);break
    else:assert len(steps)==n
    assert t['actual_VM_finish']==int(a['body']==b['body'])
def place_read(n,used,prior_off,targs,outs):
    want=[n,used//4,0 if prior_off is None else prior_off//4,0 if prior_off is None else n,int(prior_off is not None)];assert targs==want
    assert outs==([used,used+4*n] if prior_off is None else [prior_off,used])

def main():
    p=argparse.ArgumentParser();p.add_argument('--parent',required=True,type=Path);p.add_argument('--actual',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();out=a.actual;raw=(out/'actual.json').read_bytes();r=json.loads(raw)
    assert r['exact_parent_commit']==PARENT and r['exact_parent_pins']==PINS;inputs=load_parent(a.parent)
    source=(HERE/'variable_share_a64.hepta').read_bytes();c=assemble_program(source);ob=(out/'planner-static.o').read_bytes();assert sha(source)==r['source_sha256'] and c.sha256==r['core_sha256'] and c.canonical_bytes==(out/'planner.core.json').read_bytes() and sha(ob)==r['static_helper_sha256'] and emit_program_aarch64_direct(c).object_bytes==ob
    journal=(out/'actual-prefix.jsonl').read_bytes();assert sha(journal)==r['actual_prefix_journal_sha256'] and [json.loads(l) for l in journal.splitlines()]==r['actual_source_corpus_trace']
    rs=r['actual_source_corpus_trace'];assert len(rs)==447;prior=[];text=bytearray();buckets={};offs={};rows=[];pcount=wcount=0
    for i,(q,t) in enumerate(zip(inputs,rs)):
        assert all(t[k]==v for k,v in q.items() if k not in ('body','words')) and t['exact_body_sha256']==sha(q['body']) and t['body_words']==len(q['words'])
        key=(len(q['words'])<<32)|q['words'][0];assert key==t['actual_VM_bucket'];candidates=buckets.setdefault(key,[])
        steps=t['actual_pair_trace'];rep=None
        for j,pair in zip(candidates,steps):
            assert pair['candidate']==j;read_pair(q,inputs[j],pair);pcount+=1;wcount+=len(pair['steps'])
            if pair['actual_VM_finish']:rep=j;break
        want=next((j for j in prior if inputs[j]['body']==q['body']),None);assert want==rep
        if rep is None:assert len(steps)==len(candidates)
        else:assert len(steps)==candidates.index(rep)+1
        place_read(len(q['words']),len(text),None if rep is None else offs[rep],t['actual_VM_place_args'],t['actual_VM_place_outputs'])
        off,total=t['actual_VM_place_outputs']
        if rep is None:rep=i;prior.append(i);candidates.append(i);text.extend(q['body'])
        assert rep==t['actual_first_representative'] and total==len(text) and text[off:off+len(q['body'])]==q['body'];offs[i]=off;rows.append({'name':q['catalog_symbol'],'offset':off,'body':q['body']})
    assert len(prior)==264 and len(buckets)==242 and pcount==215 and wcount==413 and len(text)==9208
    expected={x['name']:(x['body'],x['offset']) for x in rows};approved=set(q['body'] for q in inputs)
    shared=(out/'qualified_catalog_shared.o').read_bytes();base=(out/'qualified_catalog_nonoverlap.o').read_bytes();assert sha(shared)==r['actual_catalog_shared_object_sha256'] and sha(base)==r['actual_catalog_original_object_sha256'] and verify_alias(shared,expected)==r['actual_catalog_metadata'] and shared==build_alias(bytes(text),rows,approved) and base==ordinary(rows)
    assert all(Elf(shared,1).body(x['name'])==Elf(base,1).body(x['name'])==x['body'] for x in rows)
    assert refusal(lambda:write_elf_object(bytes(text),shape(rows,text)[0],[]),'function symbol ranges overlap')==r['actual_ordinary_overlap_refusal']
    assert refusal(lambda:ordinary([{'name':q['source_symbol'],'body':q['body']} for q in inputs]),'duplicate or out-of-range function symbol')==r['actual_original_name_duplicate_refusal']
    occ=collections.Counter();parts={}
    for q in inputs:idx=occ[q['source_symbol']];occ[q['source_symbol']]+=1;parts.setdefault(idx,[]).append(q)
    shards=out/'ORIGINAL_NAME_COLLISION_FREE_SHARDS.zip';assert sha(shards.read_bytes())==r['actual_shards_archive_sha256'];verified_shards=0;placements=0
    with zipfile.ZipFile(shards) as z:
        assert len(z.namelist())==len(set(z.namelist()))==56 and len(parts)==len(r['actual_original_name_collision_free_shards'])==28
        for idx,s in enumerate(r['actual_original_name_collision_free_shards']):
            q=parts[idx];assert len(q)==s['source_symbols']==len(s['source_VM_placements']);body=bytearray();local={};row=[]
            for d,t in zip(q,s['source_VM_placements']):
                i=d['id'];root=rs[i]['actual_first_representative'];assert t['fixture_index']==i and t['global_first_representative']==root;off0=local.get(root);place_read(len(d['words']),len(body),off0,t['actual_VM_place_arguments'],t['actual_VM_place_outputs']);off,total=t['actual_VM_place_outputs']
                if off0 is None:local[root]=off;body.extend(d['body'])
                assert len(body)==total and body[off:off+len(d['body'])]==d['body'];row.append({'name':d['source_symbol'],'offset':off,'body':d['body']});placements+=1
            before=z.read(f'{idx:02}-ordinary.o');after=z.read(f'{idx:02}-shared.o');assert sha(before)==s['before_object_sha256'] and sha(after)==s['after_object_sha256'] and before==ordinary(row) and after==build_alias(bytes(body),row,approved) and verify_alias(after,{x['name']:(x['body'],x['offset']) for x in row})==s['metadata']
            assert len({x['name'] for x in row})==len(row) and all(Elf(before,1).body(x['name'])==Elf(after,1).body(x['name'])==x['body'] for x in row);verified_shards+=1
    assert placements==447
    for t in r['actual_static_binary_mutations']:
        b=bytearray(shared);b[t['offset']]^=t['xor']
        try:verify_alias(bytes(b),expected)
        except (AssertionError,ValueError,struct.error):assert t['actual_refusal']
        else:raise AssertionError(t['name'])
    result={'actual_exact_prior_source_UNSAT_query_digest_readbacks':447,'new_solver_check_runs':0,'actual_complete_word_identity_pair_readbacks':pcount,'actual_VM_word_comparison_readbacks':wcount,'actual_first_representative_readbacks':447,'actual_unique_complete_bodies':len(prior),'actual_original_symbol_shards_readbacks':verified_shards,'actual_original_symbol_placements_readbacks':placements,'actual_static_object_readbacks':2+2*verified_shards,'actual_mutation_refusal_readbacks':len(r['actual_static_binary_mutations']),'ordinary_overlap_and_duplicate_name_gate_unchanged':True,'actual_report_sha256':sha(raw),'new_VM_run':False,'new_native_helper_target_QEMU_or_physical_execution':False,'function_address_distinctness_claim':False}
    a.output.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(result)
if __name__=='__main__':main()
