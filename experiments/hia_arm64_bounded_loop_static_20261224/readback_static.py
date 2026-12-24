"""Independent exact source, cyclic machine/control and bounded semantics readback."""
import argparse,json,struct,zipfile
from pathlib import Path
import z3
from qualify_static import (HERE,sha,REFERENCE,REF_PIN,assemble_program,emit_program_aarch64_direct,Elf,write_elf_object,corpus,source,extract,decode,prove,control_proofs,root_reference,concrete,model,CASES)
def main():
    p=argparse.ArgumentParser();p.add_argument('--reference',required=True,type=Path);p.add_argument('--actual',required=True,type=Path);p.add_argument('--output',required=True,type=Path);args=p.parse_args();out=args.actual;raw=(out/'actual.json').read_bytes();r=json.loads(raw)
    assert r['x64_reference_exact_commit']==REFERENCE and r['x64_reference_fixture_gzip_sha256']==REF_PIN and root_reference(args.reference)==r['x64_reference_ordinary_shape_readbacks']
    src=(HERE/'bounded_loop_a64.hepta').read_bytes();c=assemble_program(src);obj=(out/'planner-static.o').read_bytes();assert sha(src)==r['source_sha256'] and c.sha256==r['core_sha256'] and c.canonical_bytes==(out/'planner.core.json').read_bytes() and sha(obj)==r['static_helper_sha256'] and emit_program_aarch64_direct(c).object_bytes==obj and control_proofs()==r['actual_control_termination_proofs']
    zf=out/'STATIC_REFERENCE_OBJECTS.zip';assert sha(zf.read_bytes())==r['actual_archive_sha256'];cases=corpus();rs=r['actual_records'];assert len(cases)==len(rs)==48
    byname={};proofs=obs=0;deltas=set();counts=set()
    with zipfile.ZipFile(zf) as z:
        assert len(z.namelist())==len(set(z.namelist()))==144
        for (name,exp,ops),row in zip(cases,rs):
            fc,fs=source(name,exp,ops);assert fs==z.read(name+'.hepta') and sha(fs)==row['source_sha256'] and assemble_program(fs).canonical_bytes==z.read(name+'.core.json')==fc.canonical_bytes and fc.sha256==row['core_sha256'] and extract(fc)==(exp,ops)==(row['exp'],row['ops'])
            words=[int(w,16) for w in row['actual_VM_words']];assert row['actual_VM_descriptor']==[exp,ops[0],ops[1] if len(ops)==2 else 0] and row['actual_VM_word_count']==len(words)==7+len(ops) and row['actual_out_of_range_selector_refusal']
            mask,ks,geo=decode(words);q,g=prove(fc,words);assert (mask,ks,geo)==((1<<exp)-1,ops,g) and geo==row['actual_geometry'] and q==row['proofs'];proofs+=len(q);deltas.add((g['actual_forward_imm19'],g['actual_backedge_signed_imm19']))
            text=struct.pack('<'+'I'*len(words),*words);ob=z.read(name+'.o');assert sha(ob)==row['object_sha256'] and len(ob)==row['object_bytes'] and ob==write_elf_object(text,[{'name':name,'offset':0,'size':len(text),'global':True}],[])
            e=Elf(ob,1);assert e.body(name)==text and set(e.defs)=={name} and e.relocs('.rela.text',e.symbols)=={}
            assert len(row['actual_ordinary_source_VM_observations'])==len(CASES)
            for vals,v in zip(CASES,row['actual_ordinary_source_VM_observations']):
                expect,cnt=concrete((1<<exp)-1,ops,vals);actual,mcnt=concrete(mask,ks,vals);assert expect==actual and cnt==mcnt and cnt<=31 and v=={'args':vals,'actual_ordinary_source_VM_result':expect,'static_machine_model_result':actual,'static_iteration_count':cnt};obs+=1;counts.add(cnt)
            byname[name]=(exp,ops)
    sat=refused=0
    for t in r['actual_nonexecuted_mutants']:
        w=[int(x,16) for x in t['words']];assert not t['executed']
        if t['result']=='structural_refusal':
            try:decode(w)
            except AssertionError:refused+=1
            else:raise AssertionError(t['name'])
        else:
            mask,ks,_=decode(w);exp,ops=byname[t['name']];a,b,c=z3.BitVecs('mut_loop_a mut_loop_b mut_loop_c',64);s=z3.Solver();s.set(timeout=10000);s.add(model(mask,ks,a,b,c)!=model((1<<exp)-1,ops,a,b,c));assert sha(s.sexpr().encode())==t['precheck_query_sha256'] and s.check()==z3.sat;s.push();s.add(*[x==v for x,v in zip((a,b,c),t['model'])]);assert s.check()==z3.sat;s.pop();sat+=1
    assert proofs==144 and obs==480 and sat==4 and refused==96 and deltas=={(4,-2),(5,-3)} and 0 in counts and 31 in counts
    result={'actual_x64_reference_source_shape_readbacks':36,'actual_source_Core_static_ELF_readbacks':48,'actual_bounded_count_termination_control_proof_readbacks':12,'actual_per_fixture_all_input_proof_readbacks':proofs,'actual_ordinary_source_VM_observations_readback':obs,'actual_wrong_backedge_or_forward_target_refusal_readbacks':refused,'actual_nonexecuted_SAT_machine_mutant_model_readbacks':sat,'actual_distinct_forward_backedge_signed_pairs':sorted([list(x) for x in deltas]),'actual_static_observed_iteration_counts':sorted(counts),'actual_report_sha256':sha(raw),'new_source_VM_run':False,'new_native_helper_target_QEMU_or_physical_execution':False,'original_1846_failed_fixture_retried':False}
    args.output.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(result)
if __name__=='__main__':main()
