"""Read back only the retained, successful original source-VM prefix.
No call to the source VM, no failed-case recheck, no target execution.
"""
from pathlib import Path
import argparse,json,struct,zipfile
import z3
from static_proof import (sha,HERE,PIN_OBJ,PIN_CORE,PIN_SOURCE,PINS,TRACE,assemble_program,emit_program_aarch64_direct,Elf,load_sources,machine_proofs,decode,expected,unsat,pack,mask,BASE,write_elf_object)

def verify_prefix_row(r,text):
    ops=r['ordinary_ops'];ret=r['ordinary_return'];needed={ret};af={};be={};back=[]
    for slot in range(len(ops),0,-1):
        op,a,b,c,d=ops[slot-1];af[slot]=set(needed)
        if slot+3 in needed:
            needed.remove(slot+3);needed.update((a,b))
            if op>=7:needed.update((c,d))
        be[slot]=set(needed);back.append({'after':mask(af[slot]),'before':mask(needed),'row':r['native_descriptor']['native_rows'][slot-1],'slot':slot})
    assert back==r['prior_x64_backward_trace'];fields=[0,1,2,3]+[63]*14;words=[];pairs=0;alias=[0]*4;peak=0;maxreg=3;trace=[]
    for slot,(op,a,b,c,d) in enumerate(ops,1):
        assert all(v in fields for v in be[slot]);lo,hi=pack(fields)
        if slot+3 not in af[slot]:
            trace.append({'slot':slot,'dead':True,'expected_map':[lo,hi]});continue
        ia,ib=fields.index(a),fields.index(b);dest=next(i for i,v in enumerate(fields) if v==63 or v not in af[slot]);maxreg=max(maxreg,ia,ib,dest)
        if op>=7:
            ic,id=fields.index(c),fields.index(d);pairs+=1;maxreg=max(maxreg,ic,id)
            for j,v in enumerate((ia,ib,ic,id)):alias[j]+=int(v==dest)
            want=[0xeb00001f|(ib<<16)|(ia<<5),0x9a800000|(id<<16)|((3 if op==7 else 11)<<12)|(ic<<5)|dest]
        else:
            base=next(k for k,v in BASE.items() if v==op);want=[base|(ib<<16)|(ia<<5)|dest]
        fields[dest]=slot+3;lo,hi=pack(fields);assert all(v in fields for v in af[slot]);peak=max(peak,len(af[slot]))
        trace.append({'slot':slot,'dead':False,'expected_words':[f'{w:08x}' for w in want],'expected_map':[lo,hi],'expected_dest':dest});words+=want
    d=fields.index(ret);words+=([0xd65f03c0] if d==0 else [0xaa0003e0|(d<<16),0xd65f03c0]);assert text==struct.pack('<'+'I'*len(words),*words)
    v=z3.BitVecs('raw_a raw_b raw_c raw_d',64);q=unsat('actual_source_VM_conditional_words_exact_four_u64_inputs',decode(words,v)==expected(ops,ret,v))
    return {'independent_exact_actual_archived_words':[f'{w:08x}' for w in words],'independent_expected_map_trace':trace,'independent_source_word_proof':q,'decoded_compare_select_pairs':pairs,'decoded_destination_alias_counts':alias,'independent_frontier_peak':peak,'decoded_max_register':maxreg}

def main():
    p=argparse.ArgumentParser()
    for k in ('actual','front','historical-report','raw-target-report','output'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();out=a.actual
    src=(HERE/'conditional_stream_a64.hepta').read_bytes();c=assemble_program(src);obj=(out/'planner-static.o').read_bytes()
    assert sha(src)==PIN_SOURCE and c.sha256==PIN_CORE and c.canonical_bytes==(out/'planner.core.json').read_bytes() and sha(obj)==PIN_OBJ and emit_program_aarch64_direct(c).object_bytes==obj
    lemmas=machine_proofs();rows,cores=load_sources(a.front,a.historical_report,a.raw_target_report);assert len(rows)==61 and rows[26]['fixture_id']=='n6-mix5';z=out/'STATIC_REFERENCE_OBJECTS.zip'
    prefix=[]
    with zipfile.ZipFile(z) as ar:
        assert len(ar.namelist())==len(set(ar.namelist()))==52
        for i,r in enumerate(rows[:26]):
            name=f'{i:03}-{r["fixture_id"]}';assert ar.read(name+'.core.json')==cores[r['fixture_id']].canonical_bytes
            obj=ar.read(name+'.o');e=Elf(obj,1);text=e.body(r['source_symbol']);assert obj==write_elf_object(text,[{'name':r['source_symbol'],'offset':0,'size':len(text),'global':True}],[]) and e.relocs('.rela.text',e.symbols)=={}
            result=verify_prefix_row(r,text);prefix.append({**r,**result,'archived_VM_text_sha256':sha(text),'archived_reference_object_sha256':sha(obj),'archived_reference_object_bytes':len(obj)})
            if i%8==0:print('retained prefix independent readback',i+1,'of 26',flush=True)
    result={'actual_all_source_descriptor_readback':61,'historical_exact_source_matches':59,'new_source_descriptors':2,'actual_original_prefix_objects':26,'actual_independent_prefix_proofs':len(prefix),'actual_abstract_machine_proofs':lemmas,'archived_reference_elf_sha256':sha(z.read_bytes()),'archived_prefix_text_bytes':sum(4*len(x['independent_exact_actual_archived_words']) for x in prefix),'actual_prefix_compare_select_pairs':sum(x['decoded_compare_select_pairs'] for x in prefix),'actual_prefix_destination_alias_counts':[sum(x['decoded_destination_alias_counts'][i] for x in prefix) for i in range(4)],'actual_prefix_rows':sum(len(x['ordinary_ops']) for x in prefix),'failed_original_fixture':'n6-mix5','failed_original_index_zero_based':26,'original_whole_word_proof_assertion_failed_result_not_retained':True,'failed_fixture_rechecked':False,'remaining_34_fixture_VM_or_target_runs':0,'new_source_VM_runs':0,'new_target_executions':0,'native_helper_runtime_executions':0,'physical_execution':False,'production':False,'actual_prefix':prefix}
    a.output.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print({k:v for k,v in result.items() if type(v) in (int,bool)})
if __name__=='__main__':main()
