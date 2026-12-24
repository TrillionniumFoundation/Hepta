"""Independent static composition and exact changed VM receipt recheck."""
from pathlib import Path
import argparse,io,itertools,json,struct,zipfile
from static_minimal import sha,parent,exact_core,emit_program_aarch64_direct,Elf,PIN_OBJ,PIN_CORE,PIN_SOURCE,PINS,BAD,verify_program,changed_args,compose,min_words,write_elf_object
def main():
    p=argparse.ArgumentParser();p.add_argument('--actual',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.actual;raw=(out/'summary.json').read_bytes();v=json.loads(raw)
    prev,archive,theorem=parent();core,identity=exact_core();assert v['exact_parent_pins']==PINS and v['exact_parent_canonical_function_identity']==identity and v['actual_static_category_proofs_replayed']==81 and v['actual_static_lower_bound_proofs_replayed']==144
    obj=(out/'planner-static.o').read_bytes();assert sha(obj)==PIN_OBJ and core.sha256==PIN_CORE and emit_program_aarch64_direct(core).object_bytes==obj and core.canonical_bytes==(out/'planner.core.json').read_bytes()
    assert v['actual_source_VM_invalid_controls']==prev['actual_source_VM_invalid_arguments']
    prim=v['actual_changed_literal_primitive_results'];assert len(prim)==81
    for k,(cats,r) in enumerate(zip(itertools.product(range(3),repeat=4),prim)):
        imm=sum((0 if c==0 else 65535 if c==1 else (0x1357+0x111*i))<<(16*i) for i,c in enumerate(cats));dst=k%18;w=min_words(imm,dst)
        assert r['lane_categories']==list(cats) and r['immediate']==imm and r['register']==dst and r['actual_VM_count']==len(w) and r['actual_VM_words_plus_refusal']==w+[BAD]
    z=out/'STATIC_COMPOSITIONAL_REFERENCE_OBJECTS.zip';assert sha(z.read_bytes())==v['actual_reference_archive_sha256'];changed=before=after=0;families={}
    with zipfile.ZipFile(io.BytesIO(archive)) as old,zipfile.ZipFile(z) as ar:
        assert len(old.namelist())==len(ar.namelist())==len(set(ar.namelist()))==894 and len(prev['actual_rows'])==len(v['actual_rows'])==447
        for i,(base,r) in enumerate(zip(prev['actual_rows'],v['actual_rows'])):
            name=base['fixture_id'];prefix=f'{i:03}-{name}';b=old.read(prefix+'.core.json');c=verify_program(b);assert b==ar.read(prefix+'.core.json') and c.sha256==r['core_sha256']==base['core_sha256'] and r['fixture_id']==name and r['family']==base['family']
            old_text=struct.pack('<'+'I'*len(base['actual_VM_words']),*(int(w,16) for w in base['actual_VM_words']));old_obj=old.read(prefix+'.o');assert sha(old_obj)==base['hosted_static_reference_object_sha256'] and sha(old_text)==r['old_word_stream_sha256']==base['actual_VM_text_sha256'] and Elf(old_obj,1).body(base['name'])==old_text
            contexts=changed_args(c,base);records=r['actual_changed_literal_VM_results'];assert len(contexts)==len(records)
            for (slot,args,t,want),rec in zip(contexts,records):
                assert rec['slot']==slot and rec['exact_VM_step_arguments']==args and rec['old_actual_VM_literal_words']==t['actual_VM_words'] and rec['actual_new_VM_step_selector_results']==[len(want),*t['actual_VM_map'],*want,*([BAD]*(4-len(want)))]
            words,proof=compose(c,base,records);assert proof==r['new_composed_all_input_proof'] and [f'{w:08x}' for w in words]==r['composed_new_words'] and not r['unchanged_nonliteral_and_dead_rows_reexecuted']
            text=struct.pack('<'+'I'*len(words),*words);obj=ar.read(prefix+'.o');assert sha(text)==r['composed_text_sha256'] and sha(obj)==r['hosted_static_reference_object_sha256'] and obj==write_elf_object(text,[{'name':base['name'],'offset':0,'size':len(text),'global':True}],[])
            assert len(old_text)==r['old_text_bytes'] and len(text)==r['new_text_bytes'];before+=len(old_text);after+=len(text);changed+=len(records)
            f=families.setdefault(r['family'],{'old_bytes':0,'new_bytes':0,'source_cases':0});f['old_bytes']+=len(old_text);f['new_bytes']+=len(text);f['source_cases']+=1
    assert before==v['actual_old_total_text_bytes'] and after==v['actual_new_composed_text_bytes'] and before-after==v['actual_exact_static_size_reduction_bytes']==156 and changed==v['actual_changed_VM_live_literal_contexts']==344 and families==v['by_family']
    assert v['native_helper_runtime_executions']==v['new_target_executions']==v['new_full_source_VM_plan_executions']==0
    res={'actual_unchanged_canonical_functions_readback':9,'actual_changed_source_VM_live_literal_results_readback':344,'actual_source_VM_primitive_records_readback':81,'actual_complete_old_word_proofs_readback':447,'actual_complete_composed_new_word_proofs_readback':447,'actual_static_hosted_reference_objects_readback':447,'actual_exact_static_size_reduction_bytes_readback':156,'actual_summary_sha256':sha(raw),'actual_static_category_proofs_readback':81,'actual_static_lane_lower_bound_proofs_readback':144,'new_source_VM_run':False,'new_native_target_execution':False,'physical_execution':False,'production':False}
    a.output.write_text(json.dumps(res,sort_keys=True,indent=2)+'\n');print(res)
if __name__=='__main__':main()
