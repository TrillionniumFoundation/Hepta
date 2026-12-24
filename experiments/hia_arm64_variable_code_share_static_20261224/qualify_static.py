"""Actual source VM exact streaming body equality and diagnostic static aliases."""
import argparse,collections,json,struct,sys,shutil,zipfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from author import document
from parent_input import sha,PINS,PARENT,load_parent
from catalog_elf import build_alias,verify_alias
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program import execute_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from hepta.hia_machine_aarch64_elf import write_elf_object,MachineObjectError
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
BAD=(1<<64)-1;MAX_CALLS=4000

def shape(rows,text):
    return [{'name':r['name'],'offset':r['offset'],'size':len(r['body']),'global':True} for r in rows],bytes(text)
def ordinary(rows):
    text=bytearray();syms=[]
    for r in rows:syms.append({'name':r['name'],'offset':len(text),'size':len(r['body']),'global':True});text.extend(r['body'])
    return write_elf_object(bytes(text),syms,[])
def refusal(fn,expected):
    try:fn()
    except MachineObjectError as exc:
        assert str(exc)==expected;return str(exc)
    raise AssertionError('stock gate changed')
def main():
    p=argparse.ArgumentParser();p.add_argument('--parent',required=True,type=Path);p.add_argument('--out',required=True,type=Path);a=p.parse_args();out=a.out.resolve();assert not out.exists() and shutil.disk_usage(out.parent).free>=3758096384
    inputs=load_parent(a.parent);src=(HERE/'variable_share_a64.hepta').read_bytes();assert src==render_assembly(document()).encode();c=assemble_program(src);o=emit_program_aarch64_direct(c);assert o.object_bytes==emit_program_aarch64_direct(c).object_bytes
    e=Elf(o.object_bytes,1);rr=e.relocs('.rela.text',e.symbols);assert all(v[0]==283 and v[2]==0 and (v[1] in e.defs or v[1]=='abort') for v in rr.values())
    out.mkdir();(out/'planner-static.o').write_bytes(o.object_bytes);(out/'planner.core.json').write_bytes(c.canonical_bytes)
    calls=0
    def vm(fn,args):
        nonlocal calls
        assert calls<MAX_CALLS,'independent new source VM call budget reached';calls+=1
        r=execute_program(c,fn,args,max_steps=16384);assert r['status']=='returned' and len(r['values'])==1 and r['resources']['allocations']==r['resources']['loans_started']==0;return r['values'][0]
    controls=[('bucket-zero','bucket',[0,0]),('bucket-long','bucket',[65,0]),('bucket-high-word','bucket',[1,1<<32]),('pair-unequal-length','pair_begin',[2,3]),('pair-too-long','pair_begin',[65,65]),('pair-zero','pair_begin',[0,0]),('pair-wrong-index','pair_word',[2,1,1,1]),('pair-high-word','pair_word',[2,0,1<<32,0]),('pair-past-end','pair_word',[1|(1<<7),1,1,1]),('pair-after-mismatch','pair_word',[2|(1<<7)|(1<<14),1,1,1]),('pair-early-finish','pair_finish',[2|(1<<7)]),('pair-forged-empty-mismatch','pair_finish',[2|(1<<14)]),('pair-state-high','pair_finish',[2|(1<<15)]),('place-outside','place',[3,9,8,3,1,0]),('place-wrong-rep-length','place',[3,9,4,2,1,0]),('place-new-too-large','place',[3,4094,0,0,0,1]),('place-new-stale-rep','place',[3,10,4,3,0,1]),('place-selector','place',[3,10,0,0,0,2])]
    bad=[]
    for name,fn,args in controls:
        assert vm(fn,args)==BAD,name;bad.append({'name':name,'function':fn,'args':args,'actual_VM_refusal':True})
    text=bytearray();buckets={};reps=[];observed=[];rows=[];offsets={};paircnt=wordcnt=0
    # Append each successful prefix receipt immediately, or retain it on a resource/proof stop.
    with (out/'actual-prefix.jsonl').open('w') as journal:
        for i,q in enumerate(inputs):
            assert shutil.disk_usage(out).free>=3758096384
            n=len(q['words']);key=vm('bucket',[n,q['words'][0]]);assert key==(n<<32)|q['words'][0];bucket=buckets.setdefault(key,[]);trace=[];rep=None
            for j in bucket:
                prior=inputs[j];m=len(prior['words']);state=vm('pair_begin',[n,m]);assert state==n;steps=[]
                for pos,(x,y) in enumerate(zip(q['words'],prior['words'])):
                    old=state;state=vm('pair_word',[state,pos,x,y]);want=n|((pos+1)<<7)|((1<<14) if x!=y else 0);assert state==want
                    steps.append({'before':old,'index':pos,'word_a':x,'word_b':y,'actual_VM_after':state});wordcnt+=1
                    if x!=y:break
                final=vm('pair_finish',[state]);assert final==int(q['body']==prior['body']);paircnt+=1
                trace.append({'candidate':j,'actual_VM_begin':n,'steps':steps,'actual_VM_finish':final})
                if final:rep=j;break
            # Independent bytes comparison does not choose the result: it proves
            # native bucket and streaming first representative agree globally.
            want=next((j for j in reps if inputs[j]['body']==q['body']),None);assert rep==want
            used=len(text)//4;place=[n,used,0 if rep is None else offsets[rep]//4,0 if rep is None else len(inputs[rep]['words']),int(rep is not None)]
            pos,total=[vm('place',place+[s]) for s in range(2)]
            if rep is None:
                assert pos==len(text);text.extend(q['body']);bucket.append(i);reps.append(i);rep=i
            assert total==len(text) and text[pos:pos+len(q['body'])]==q['body'];offsets[i]=pos
            row={'name':q['catalog_symbol'],'offset':pos,'body':q['body']};rows.append(row)
            rec={k:v for k,v in q.items() if k not in ('body','words')};rec.update({'exact_body_sha256':sha(q['body']),'body_words':n,'actual_VM_bucket':key,'actual_pair_trace':trace,'actual_first_representative':rep,'actual_VM_place_args':place,'actual_VM_place_outputs':[pos,total]});observed.append(rec)
            journal.write(json.dumps(rec,sort_keys=True)+'\n');journal.flush()
            if i%64==0:print('source-VM exact body sharing',i+1,'of447; calls',calls,flush=True)
    assert len(observed)==447 and len(reps)==264 and len(text)==9208 and sum(len(q['body']) for q in inputs)==10576 and paircnt==215 and wordcnt==413
    expected={r['name']:(r['body'],r['offset']) for r in rows};approved=set(q['body'] for q in inputs)
    shared=build_alias(bytes(text),rows,approved);proof=verify_alias(shared,expected);orig=ordinary(rows);aelf=Elf(orig,1);belf=Elf(shared,1);assert all(aelf.body(r['name'])==belf.body(r['name'])==r['body'] for r in rows)
    old_overlap=refusal(lambda:write_elf_object(bytes(text),shape(rows,text)[0],[]),'function symbol ranges overlap')
    old_name=refusal(lambda:ordinary([{'name':q['source_symbol'],'body':q['body']} for q in inputs]),'duplicate or out-of-range function symbol')
    (out/'qualified_catalog_shared.o').write_bytes(shared);(out/'qualified_catalog_nonoverlap.o').write_bytes(orig)
    # Preserve actual original names separately in collision-free occurrence
    # shards; synthetic catalog labels are never passed off as original exports.
    occur=collections.Counter();shards={}
    for q in inputs:
        rank=occur[q['source_symbol']];occur[q['source_symbol']]+=1;shards.setdefault(rank,[]).append(q)
    shard_records=[]
    with zipfile.ZipFile(out/'ORIGINAL_NAME_COLLISION_FREE_SHARDS.zip','w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for rank,items in sorted(shards.items()):
            assert len({q['source_symbol'] for q in items})==len(items);body=bytearray();rs=[];local={};trs=[]
            for q in items:
                i=q['id'];root=observed[i]['actual_first_representative'];new=root not in local;n=len(q['words']);place=[n,len(body)//4,0 if new else local[root]//4,0 if new else n,int(not new)];pos,total=[vm('place',place+[s]) for s in range(2)]
                if new:assert pos==len(body);body.extend(q['body']);local[root]=pos
                assert total==len(body) and bytes(body[pos:pos+len(q['body'])])==q['body'];rs.append({'name':q['source_symbol'],'offset':pos,'body':q['body']});trs.append({'fixture_index':i,'global_first_representative':root,'actual_VM_place_arguments':place,'actual_VM_place_outputs':[pos,total]})
            before=ordinary(rs);after=build_alias(bytes(body),rs,approved);meta=verify_alias(after,{r['name']:(r['body'],r['offset']) for r in rs});before_e=Elf(before,1);after_e=Elf(after,1);assert all(before_e.body(r['name'])==after_e.body(r['name'])==r['body'] for r in rs)
            for name,b in ((f'{rank:02}-ordinary.o',before),(f'{rank:02}-shared.o',after)):
                zi=zipfile.ZipInfo(name);zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)
            shard_records.append({'occurrence_shard':rank,'source_symbols':len(rs),'source_VM_placements':trs,'before_text_bytes':sum(len(r['body']) for r in rs),'after_text_bytes':len(body),'before_object_bytes':len(before),'after_object_bytes':len(after),'before_object_sha256':sha(before),'after_object_sha256':sha(after),'metadata':meta})
    assert len(shard_records)==28 and sum(x['source_symbols'] for x in shard_records)==447
    # Fixed malformed binary controls for new catalog only.
    sho=struct.unpack_from('<Q',shared,40)[0];h=[struct.unpack_from('<IIQQQQIIQQ',shared,sho+64*i) for i in range(7)];so=h[3][4]+72
    badbin=[]
    for name,off,bit in [('text-byte',h[1][4],1),('symbol-offset',so+8,4),('symbol-size',so+16,4),('symbol-binding',so+4,16),('symbol-name',so,1),('rela-size',sho+2*64+32,24),('text-writable',sho+1*64+8,1),('machine',18,1),('stack-exec',sho+6*64+8,4),('table-offset',40,8)]:
        x=bytearray(shared);x[off]^=bit
        try:verify_alias(bytes(x),expected)
        except (AssertionError,ValueError,struct.error):badbin.append({'name':name,'offset':off,'xor':bit,'actual_refusal':True})
        else:raise AssertionError(name)
    report={'schema':'hepta.audit.a64-variable-exact-sharing.static.v1','exact_parent_commit':PARENT,'exact_parent_pins':PINS,'source_sha256':sha(src),'core_sha256':c.sha256,'static_helper_sha256':sha(o.object_bytes),'static_helper_bytes':len(o.object_bytes),'static_helper_defined_symbols':len(e.defs),'static_helper_internal_CALL26':sum(v[1] in e.defs for v in rr.values()),'static_helper_abort_CALL26':sum(v[1]=='abort' for v in rr.values()),'actual_public_source_VM_calls':calls,'source_VM_call_budget':MAX_CALLS,'actual_new_VM_packet_refusals':bad,'actual_source_query_digest_exact_readback':447,'actual_prior_UNSAT_solver_queries_rerun':0,'actual_source_case_count':447,'actual_public_source_names_unique':410,'actual_native_bucket_count':len(buckets),'actual_native_pair_comparisons':paircnt,'actual_native_word_comparisons':wordcnt,'actual_source_corpus_first_representative_unique':len(reps),'actual_source_corpus_trace':observed,'actual_prefix_journal_sha256':sha((out/'actual-prefix.jsonl').read_bytes()),'actual_catalog_original_text_bytes':10576,'actual_catalog_shared_text_bytes':len(text),'actual_catalog_original_object_bytes':len(orig),'actual_catalog_shared_object_bytes':len(shared),'actual_catalog_original_object_sha256':sha(orig),'actual_catalog_shared_object_sha256':sha(shared),'actual_catalog_metadata':proof,'actual_original_name_duplicate_refusal':old_name,'actual_ordinary_overlap_refusal':old_overlap,'actual_original_name_collision_free_shards':shard_records,'actual_shards_archive_sha256':sha((out/'ORIGINAL_NAME_COLLISION_FREE_SHARDS.zip').read_bytes()),'actual_static_binary_mutations':badbin,'source_symbol_identity_preserved_in_shards':True,'synthetic_catalog_labels_not_original_names':True,'function_pointer_address_identity_unchanged_claim':False,'QEMU_execution':False,'native_helper_execution':False,'native_target_execution':False,'physical_execution':False,'ordinary_default_changed':False,'production':False}
    (out/'actual.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print({k:v for k,v in report.items() if isinstance(v,(int,bool))});print('shard aggregate text',sum(x['before_text_bytes'] for x in shard_records),sum(x['after_text_bytes'] for x in shard_records))
if __name__=='__main__':main()
