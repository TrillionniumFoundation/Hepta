"""Independent exact anonymous two-module source and static pair readback."""
import argparse,json,struct,zipfile
from pathlib import Path
import z3
from qualify_static import (HERE,sha,OLD,WORD_SOURCE,OLD_PIN,WORD_PIN,assemble_program,emit_program_aarch64_direct,Elf,write_elf_object,cases,workspace,admit,decode_source,pair_check,static_model,verify_closed,combined_text,caller_model,leaf_model,decode_leaf,pack,sign26,concrete,proofs,abi,expr,CASES)
from typed_source import ordinary_wrapper
def main():
    p=argparse.ArgumentParser();p.add_argument('--actual',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();output=a.output;out=a.actual;raw=(out/'actual.json').read_bytes();r=json.loads(raw)
    assert sha(OLD.read_bytes())==OLD_PIN==r['unchanged_existing_explicit_experiment_profile_sha256'] and sha(WORD_SOURCE.read_bytes())==WORD_PIN==r['exact_prior_word_plan_source_sha256'] and assemble_program(WORD_SOURCE.read_bytes()).sha256==r['exact_prior_word_plan_core_sha256']
    # Read original actual stock refusal records; never retry the denied route.
    old=(out/'ordinary-stock-target-refusals.json').read_bytes();assert sha(old)==r['original_stock_target_refusals_sha256'] and r['original_stock_typed_route_status']=='E_HIA_MODULE_TARGET_REFUSED_STOPPED';refusals=json.loads(old)
    src=(HERE/'module_pair_layout_a64.hepta').read_bytes();c=assemble_program(src);ob=(out/'layout-planner-static.o').read_bytes();assert sha(src)==r['layout_source_sha256'] and c.sha256==r['layout_Core_sha256'] and c.canonical_bytes==(out/'layout-planner.core.json').read_bytes() and sha(ob)==r['layout_static_helper_sha256'] and emit_program_aarch64_direct(c).object_bytes==ob and abi()==r['actual_abi_proofs']
    archive=out/'STATIC_REFERENCE_OBJECTS.zip';assert sha(archive.read_bytes())==r['actual_archive_sha256'];rs=r['records'];assert len(rs)==len(cases())==len(refusals)==12
    stored={};proofcount=obs=0;positive=negative=0;padsize=0
    with zipfile.ZipFile(archive) as z:
        assert len(z.namelist())==len(set(z.namelist()))==96
        for (name,k,p,imm),row,ref in zip(cases(),rs,refusals):
            w=workspace(k,p,imm);assert json.loads(z.read(name+'.workspace.json'))==w and ref=={'fixture':name,'actual_code':'E_HIA_MODULE_TARGET','actual_message':'E_HIA_MODULE_TARGET: explicit supported target required: x86_64-unknown-linux-gnu','ordinary_target':'aarch64-unknown-linux-gnu','synthetic_workspace':ordinary_wrapper(w),'ordinary_route_stopped':True}
            fc,packet,raw0=admit(w);assert decode_source(fc,w)==(k,p,imm) and fc.sha256==row['exact_old_explicit_admitted_Core_sha256'] and fc.canonical_bytes==z.read(name+'.linked.core.json') and raw0==z.read(name+'.linked.hepta') and packet==z.read(name+'.packet.bin') and sha(packet)==row['exact_host_projected_packet_sha256']
            caller=z.read(name+'.caller.o');callee=z.read(name+'.callee.o');assert sha(caller)==row['caller_object_sha256'] and sha(callee)==row['callee_object_sha256'];cb,lb,d=pair_check(caller,callee);assert d==(k,p,imm) and pack(caller_model(p,imm))==cb==pack([int(x,16) for x in row['actual_old_word_VM_caller_words']]) and pack(leaf_model(k))==lb==pack([int(x,16) for x in row['actual_old_word_VM_callee_words']]) and row['actual_old_word_VM_external_site']==4
            for layout in row['actual_layouts']:
                order=layout['order'];model=static_model(cb,lb,order);assert layout['actual_layout_VM_arguments']==[len(cb)//4,len(lb)//4,4,order] and layout['actual_layout_VM_outputs']==model and layout['actual_reused_resolve_VM_word']==f'{model[4]:08x}' and layout['actual_signed_CALL26_imm']==sign26(model[4]);positive+=sign26(model[4])>0;negative+=sign26(model[4])<0
                x,y,total,pc,word=model;target=z.read(f'{name}.closed{order}.o');assert sha(target)==layout['closed_object_sha256'] and len(target)==layout['closed_object_bytes'];decoded=verify_closed(target,cb,lb,model);assert decoded==(k,p,imm)
                text=combined_text(cb,lb,model);assert sha(text)==layout['closed_text_sha256'] and target==write_elf_object(text,[{'name':'f0','offset':x,'size':len(cb),'global':True},{'name':'f1','offset':y,'size':len(lb),'global':True}],[]) and total-len(cb)-len(lb)==layout['padding_bytes'];padsize+=layout['padding_bytes']
                pr=proofs((k,p,imm),decoded,order);assert pr==layout['proofs'];proofcount+=len(pr);stored[(name,order)]=(cb,lb,model)
            for vals,v in zip(CASES,row['actual_ordinary_closed_source_VM_observations']):
                expected=concrete(k,p,imm,*vals);assert v=={'args':vals,'actual_ordinary_closed_source_VM_result':expected,'static_machine_model_result':expected};obs+=1
    refused=sat=0
    for t in r['actual_nonexecuted_mutants']:
        assert not t['executed']
        if t['result']=='structural_refusal':
            cb,lb,model=stored[(t['fixture'],t['order'])]
            try:verify_closed(bytes.fromhex(t['object_hex']),cb,lb,model)
            except AssertionError:refused+=1
            else:raise AssertionError(t['control'])
        else:
            assert t['fixture']=='pair_1_0';k=decode_leaf(pack([int(x,16) for x in t['leaf_words']]));a,b=z3.BitVecs('pair_mut_a pair_mut_b',64);s=z3.Solver();s.set(timeout=10000);s.add(expr(k,0,0,a,b)!=expr(1,0,0,a,b));assert sha(s.sexpr().encode())==t['precheck_query_sha256'] and s.check()==z3.sat;s.push();s.add(*[x==v for x,v in zip((a,b),t['model'])]);assert s.check()==z3.sat;s.pop();sat+=1
    assert proofcount==48 and obs==120 and positive==negative==12 and refused==45 and sat==1
    report={'actual_stock_refusal_record_readbacks':12,'denied_stock_route_retried':False,'actual_unchanged_explicit_workspace_and_closed_Core_readbacks':12,'actual_separate_and_closed_ET_REL_byte_readbacks':48,'actual_external_CALL26_readbacks':12,'actual_resolved_positive_CALL26_readbacks':positive,'actual_resolved_negative_CALL26_readbacks':negative,'actual_alignment_padding_bytes_readback':padsize,'actual_all_input_proof_readbacks':proofcount,'actual_ABI_proof_readbacks':3,'actual_ordinary_source_VM_observation_readbacks':obs,'actual_nonexecuted_structural_refusal_readbacks':refused,'actual_nonexecuted_SAT_model_readbacks':sat,'actual_report_sha256':sha(raw),'new_source_VM_run':False,'native_target_QEMU_or_physical_execution':False}
    output.write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(report)
if __name__=='__main__':main()
