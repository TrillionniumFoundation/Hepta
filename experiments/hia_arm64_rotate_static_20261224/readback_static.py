"""Independent exact source/Core, GNU reference and static rotate proof readback."""
import argparse,json,struct,zipfile
from pathlib import Path
import z3
from qualify_static import (HERE,sha,AS_PIN,OBJDUMP_PIN,assemble_program,emit_program_aarch64_direct,Elf,write_elf_object,cases,fixture,asm_line,admitted_source,decoded,prove,numeric,inputs)
def main():
    p=argparse.ArgumentParser();p.add_argument('--actual',required=True,type=Path);p.add_argument('--output',required=True,type=Path);args=p.parse_args();out=args.actual;raw=(out/'actual.json').read_bytes();r=json.loads(raw)
    src=(HERE/'rotate_a64.hepta').read_bytes();c=assemble_program(src);obj=(out/'planner-static.o').read_bytes();assert sha(src)==r['source_sha256'] and c.sha256==r['core_sha256'] and c.canonical_bytes==(out/'planner.core.json').read_bytes() and sha(obj)==r['static_helper_sha256'] and emit_program_aarch64_direct(c).object_bytes==obj
    ref=(out/'GNU_STATIC_REFERENCE.o').read_bytes();asm=(out/'GNU_STATIC_REFERENCE.S').read_bytes();tool=r['actual_independent_GNU_encoding_tool_receipt'];assert sha(ref)==tool['reference_object_sha256'] and sha(asm)==tool['reference_assembly_sha256'] and tool['as_sha256']==AS_PIN and tool['objdump_sha256']==OBJDUMP_PIN
    lines=['.text']
    for name,w,k,s in cases():lines.extend(['.global '+name,'.type '+name+', %function',name+':',*asm_line(w,k,s),'.size '+name+', .-'+name])
    assert asm==('\n'.join(lines)+'\n').encode();ge=Elf(ref,1);assert set(ge.defs)=={n for n,_,_,_ in cases()}
    prefix=(out/'completed-prefix.jsonl').read_bytes();assert sha(prefix)==r['actual_prefix_journal_sha256'] and [json.loads(l) for l in prefix.splitlines()]==r['records']
    zf=out/'STATIC_REFERENCE_OBJECTS.zip';assert sha(zf.read_bytes())==r['actual_archive_sha256'];records=r['records'];assert len(records)==len(cases())==196
    proofs=obs=0;cores={};coverage={}
    with zipfile.ZipFile(zf) as z:
        assert len(z.namelist())==len(set(z.namelist()))==588
        for (name,w,k,s),t in zip(cases(),records):
            c,raw0=fixture(name,w,k,s);assert raw0==z.read(name+'.hepta') and sha(raw0)==t['source_sha256'] and c.canonical_bytes==z.read(name+'.core.json') and c.sha256==t['core_sha256'];cores[name]=c
            words=[int(v,16) for v in t['actual_SOURCE_VM_words']];assert t['actual_source_VM_descriptor']==[w,k,s] and t['actual_source_VM_word_count']==len(words) and t['actual_oob_selector_refusal'] and t['actual_GNU_reference_exact'];text=struct.pack('<'+'I'*len(words),*words);assert text==ge.body(name)
            q,geo=prove(c,words);assert q==t['proofs'] and geo==t['decoded'];proofs+=len(q);coverage.setdefault((w,k),set()).add(s)
            ob=z.read(name+'.o');assert sha(ob)==t['object_sha256'] and len(ob)==t['object_bytes'] and ob==write_elf_object(text,[{'name':name,'offset':0,'size':len(text),'global':True}],[]);e=Elf(ob,1);assert e.body(name)==text and e.relocs('.rela.text',e.symbols)=={}
            a,b=z3.BitVecs('readback_rotate_a readback_rotate_b',64);_,got,_=decoded(words,a,b)
            for vals,rec in zip(inputs(w,k,s),t['ordinary_source_VM_observations']):
                want=numeric(w,k,s,*vals);v=z3.simplify(z3.substitute(got,(a,z3.BitVecVal(vals[0],64)),(b,z3.BitVecVal(vals[1] if len(vals)>1 else 0,64)))).as_long();assert v==want and rec=={'args':vals,'actual_ordinary_source_VM_result':want,'independent_integer_rotate_result':want};obs+=1
    for w in (32,64):
        for k in (1,2):assert coverage[w,k]=={0}
        for k in (3,4):assert coverage[w,k]==set(range(w))
    sat=refuse=0
    for t in r['actual_nonexecuted_mutants']:
        w=[int(x,16) for x in t['mutant_words']];a,b=z3.BitVecs('mut_rotate_x0 mut_rotate_x1',64);assert not t['executed']
        if t['result']=='structural_refusal':
            try:decoded(w,a,b)
            except AssertionError:refuse+=1
            else:raise AssertionError(t['control'])
        else:
            width,y,_=admitted_source(cores[t['fixture']],a,b);want=z3.ZeroExt(32,y) if width==32 else y;_,got,_=decoded(w,a,b);q=z3.Solver();q.set(timeout=10000);q.add(got!=want);assert sha(q.sexpr().encode())==t['precheck_query_sha256'] and q.check()==z3.sat;q.push();q.add(*[x==v for x,v in zip((a,b),t['model'])]);assert q.check()==z3.sat;q.pop();sat+=1
    assert proofs==458 and obs==1000 and sat==8 and refuse==8
    result={'actual_source_Core_native_word_and_static_ELF_readbacks':196,'actual_GNU_reference_exact_body_readbacks':196,'actual_all_input_proof_readbacks':proofs,'actual_ordinary_source_VM_observation_readbacks':obs,'actual_nonexecuted_sat_mutant_model_readbacks':sat,'actual_nonexecuted_structural_refusals_readback':refuse,'actual_complete_fixed_immediate_domain_32_64_both_directions':True,'actual_dynamic_modes_readback':4,'actual_report_sha256':sha(raw),'new_source_VM_run':False,'new_native_helper_target_QEMU_or_physical_execution':False}
    args.output.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(result)
if __name__=='__main__':main()
