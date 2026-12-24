"""Independent source/Core, official reference body and complete bit reversal proof readback."""
import argparse,json,struct,zipfile
from pathlib import Path
import z3
from qualify_static import (HERE,sha,AS_PIN,OBJDUMP_PIN,assemble_program,emit_program_aarch64_direct,Elf,write_elf_object,cases,fixture,asm_lines,source_result,decode,proof,numeric,inputs)
def main():
    p=argparse.ArgumentParser();p.add_argument('--actual',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();out=a.actual;raw=(out/'actual.json').read_bytes();r=json.loads(raw)
    src=(HERE/'bit_reverse_a64.hepta').read_bytes();c=assemble_program(src);ob=(out/'planner-static.o').read_bytes();assert sha(src)==r['source_sha256'] and c.sha256==r['core_sha256'] and c.canonical_bytes==(out/'planner.core.json').read_bytes() and sha(ob)==r['static_helper_sha256'] and emit_program_aarch64_direct(c).object_bytes==ob
    ref=(out/'GNU_STATIC_REFERENCE.o').read_bytes();asm=(out/'GNU_STATIC_REFERENCE.S').read_bytes();t=r['actual_GNU_static_ref_tool_receipt'];assert sha(ref)==t['object_sha256'] and sha(asm)==t['source_sha256'] and t['as_sha256']==AS_PIN and t['objdump_sha256']==OBJDUMP_PIN
    lines=['.text']
    for n,w,s in cases():lines.extend(['.global '+n,'.type '+n+', %function',n+':',*asm_lines(w),'.size '+n+', .-'+n])
    assert asm==('\n'.join(lines)+'\n').encode();ge=Elf(ref,1);assert set(ge.defs)=={x[0] for x in cases()}
    ar=out/'STATIC_REFERENCE_OBJECTS.zip';assert sha(ar.read_bytes())==r['archive_sha256'];rs=r['records'];assert len(rs)==len(cases())==8;cores={};proofs=obs=0
    with zipfile.ZipFile(ar) as z:
        assert len(z.namelist())==len(set(z.namelist()))==24
        for (name,w,style),row in zip(cases(),rs):
            fc,src=fixture(name,w,style);assert src==z.read(name+'.hepta') and sha(src)==row['source_sha256'] and fc.canonical_bytes==z.read(name+'.core.json') and fc.sha256==row['core_sha256'];cores[name]=fc
            words=[int(v,16) for v in row['actual_VM_words']];assert len(words)==row['actual_VM_word_count'] and row['actual_oob_selector_refusal'] and row['actual_GNU_reference_exact'];text=struct.pack('<'+'I'*len(words),*words);assert ge.body(name)==text
            p,g=proof(fc,words);assert p==row['proofs'] and g==row['decoded'];proofs+=len(p)
            obj=z.read(name+'.o');assert sha(obj)==row['object_sha256'] and len(obj)==row['object_bytes'] and obj==write_elf_object(text,[{'name':name,'offset':0,'size':len(text),'global':True}],[]);e=Elf(obj,1);assert e.body(name)==text and e.relocs('.rela.text',e.symbols)=={}
            v=z3.BitVec('read_bit_reverse',64);_,got,_=decode(words,v)
            for x,t in zip(inputs(w),row['actual_ordinary_source_VM_observations']):
                want=numeric(w,x);actual=z3.simplify(z3.substitute(got,(v,z3.BitVecVal(x,64)))).as_long();assert t=={'arg':x,'actual_ordinary_source_VM_result':want,'independent_permutation_result':want} and actual==want;obs+=1
    sat=refused=0
    for m in r['actual_nonexecuted_mutants']:
        words=[int(w,16) for w in m['words']];a0=z3.BitVec('mut_reverse_x0',64);assert not m['executed']
        if m['result']=='structural_refusal':
            try:decode(words,a0)
            except AssertionError:refused+=1
            else:raise AssertionError(m['control'])
        else:
            w,src,v,_=source_result(cores[m['fixture']],a0);want=z3.ZeroExt(64-w,src) if w<64 else src;_,got,_=decode(words,a0);q=z3.Solver();q.set(timeout=10000);q.add(got!=want);assert sha(q.sexpr().encode())==m['precheck_query_sha256'] and q.check()==z3.sat;q.push();q.add(a0==m['model']);assert q.check()==z3.sat;q.pop();sat+=1
    assert proofs==38 and obs==296 and sat==refused==4
    result={'actual_source_Core_static_ELF_readbacks':8,'actual_independent_GNU_body_readbacks':8,'actual_all_input_permutation_proof_readbacks':proofs,'actual_ordinary_source_VM_observation_readbacks':obs,'actual_nonexecuted_SAT_model_readbacks':sat,'actual_nonexecuted_structural_refusal_readbacks':refused,'actual_report_sha256':sha(raw),'new_source_VM_run':False,'new_native_helper_target_QEMU_or_physical_execution':False}
    a.output.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(result)
if __name__=='__main__':main()
