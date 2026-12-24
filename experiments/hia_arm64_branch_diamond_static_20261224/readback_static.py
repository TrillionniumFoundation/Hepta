"""Independent static complete branch-path/source/ELF and mutant readback."""
import argparse,json,struct,zipfile
from pathlib import Path
import z3
from qualify_static import (HERE,sha,BAD,COND,assemble_program,emit_program_aarch64_direct,Elf,write_elf_object,corpus,fixture,source_sem,decode,prove,abstract,arm_model,BOUNDARY)

def reprove(c,words,original):
    v=z3.BitVecs('branch_a branch_b branch_c branch_d',64);src,t,f,shape=source_sem(c,v);cond,mt,mf,geo=decode(words,v)
    labels=['condition_exact_all_inputs','true_path_exact_all_inputs','false_path_exact_all_inputs','whole_branch_exact_all_inputs']
    formulas=[cond==src,z3.Implies(cond,mt==t),z3.Implies(z3.Not(cond),mf==f),z3.If(cond,mt,mf)==z3.If(src,t,f)]
    proofs=[]
    for label,formula,prev in zip(labels,formulas,original):
        assert prev['label']==label and prev['actual_result']=='UNSAT'
        q=z3.Solver();q.set(timeout=10000);q.add(z3.Not(formula));pre=sha(q.sexpr().encode());assert q.check()==z3.unsat
        post=q.sexpr();new=sha(post.encode());proofs.append({'label':label,'actual_result':'UNSAT','original_postcheck_sha256':prev['query_sha256'],'independent_precheck_sha256':pre,'independent_postcheck_sha256':new,'postcheck_bytes_equal':new==prev['query_sha256'],'postcheck_has_model_converter':('(model-' in post)})
    return proofs,geo,shape

def main():
    p=argparse.ArgumentParser();p.add_argument('--actual',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();output=a.output;out=a.actual;raw=(out/'actual.json').read_bytes();r=json.loads(raw)
    src=(HERE/'branch_diamond_a64.hepta').read_bytes();core=assemble_program(src);h=(out/'planner-static.o').read_bytes();assert sha(src)==r['source_sha256'] and core.sha256==r['core_sha256'] and core.canonical_bytes==(out/'planner.core.json').read_bytes() and sha(h)==r['static_helper_sha256'] and emit_program_aarch64_direct(core).object_bytes==h and abstract()==r['actual_abstract_flags_proofs']
    zf=out/'STATIC_REFERENCE_OBJECTS.zip';assert sha(zf.read_bytes())==r['archive_sha256'];shapes=corpus();rs=r['records'];assert len(shapes)==len(rs)==27;cores={};disp=set();proofs=obs=0;branch_counts={1:0,2:0,3:0};proof_records=[];mutant_records=[]
    with zipfile.ZipFile(zf) as ar:
        assert len(ar.namelist())==len(set(ar.namelist()))==81
        for case,row in zip(shapes,rs):
            name,k,a,b,f,rf,t,rt=case;fs=ar.read(name+'.hepta');assert fs==fixture(case) and sha(fs)==row['source_sha256'];c=assemble_program(fs);assert c.canonical_bytes==ar.read(name+'.core.json') and c.sha256==row['core_sha256'];cores[name]=c
            fw,tw=arm_model(f,rf),arm_model(t,rt);head=[0xeb00001f|(b<<16)|(a<<5),0x54000000|((len(fw)+1)<<5)|COND[k],2+len(fw)+len(tw),2+len(fw)];assert row['head_args']==[k|(a<<4)|(b<<6),len(f),rf,len(t),rt] and row['actual_VM_header']==head
            for got,w,ret in zip(row['actual_VM_arms'],(fw,tw),(rf,rt)):
                assert got['actual_VM_words']==[f'{x:08x}' for x in w] and got['actual_VM_tail']==([1,0xd65f03c0,BAD] if ret==0 else [2,0xaa0003e0|(ret<<16),0xd65f03c0])
            words=head[:2]+fw+tw;assert row['actual_VM_words']==[f'{w:08x}' for w in words];p,g,sh=reprove(c,words,row['proofs']);assert g==row['geometry'] and list(sh)==row['shape'] and sh==case[1:];proof_records.append({'name':name,'proofs':p});proofs+=len(p);disp.add(g['actual_signed_imm19']);branch_counts[k]+=1
            btext=struct.pack('<'+'I'*len(words),*words);obj=ar.read(name+'.o');assert sha(obj)==row['object_sha256'] and len(obj)==row['object_bytes'] and obj==write_elf_object(btext,[{'name':name,'offset':0,'size':len(btext),'global':True}],[]);e=Elf(obj,1);assert e.body(name)==btext and set(e.defs)=={name} and e.relocs('.rela.text',e.symbols)=={}
            v=z3.BitVecs('boundary_a boundary_b boundary_c boundary_d',64);sexpr,st,sf,_=source_sem(c,v);mcond,mt,mf,_=decode(words,v)
            for vals,rec in zip(BOUNDARY,row['actual_fixture_source_VM_cases']):
                sub=[(var,z3.BitVecVal(x,64)) for var,x in zip(v,vals)];want=z3.simplify(z3.substitute(z3.If(sexpr,st,sf),*sub)).as_long();got=z3.simplify(z3.substitute(z3.If(mcond,mt,mf),*sub)).as_long()
                assert rec=={'args':vals,'actual_ordinary_source_VM_result':want,'static_machine_model_result':got,'branch_true':z3.is_true(z3.simplify(z3.substitute(mcond,*sub)))} and got==want;obs+=1
    sat=refuse=0
    for m in r['actual_nonexecuted_mutants']:
        v=z3.BitVecs('mut_a mut_b mut_c mut_d',64);words=[int(x,16) for x in m['words']];assert not m['executed']
        if m['result']=='structural_refusal':
            try:decode(words,v)
            except AssertionError:refuse+=1
            else:raise AssertionError(m['control'])
        else:
            cond,st,sf,_=source_sem(cores[m['name']],v);mc,tt,ff,_=decode(words,v);s=z3.Solver();s.set(timeout=10000);s.add(z3.If(mc,tt,ff)!=z3.If(cond,st,sf));pre=sha(s.sexpr().encode());assert s.check()==z3.sat;post=sha(s.sexpr().encode());mutant_records.append({'name':m['name'],'control':m['control'],'actual_result':'SAT','original_postcheck_sha256':m['query_sha256'],'independent_precheck_sha256':pre,'independent_postcheck_sha256':post,'postcheck_bytes_equal':post==m['query_sha256']});s.push();s.add(*[x==i for x,i in zip(v,m['model'])]);assert s.check()==z3.sat;s.pop();sat+=1
    assert proofs==108 and obs==270 and sat==8 and refuse==9 and disp=={2,3,4,5,6} and branch_counts=={1:9,2:9,3:9}
    report={'actual_source_Core_and_static_ELF_readback':27,'actual_abstract_flags_proof_readbacks':3,'actual_whole_branch_condition_and_path_proof_readbacks':proofs,'actual_source_VM_fixture_observations_readback':obs,'actual_nonexecuted_sat_mutant_model_readbacks':sat,'actual_nonexecuted_structural_refusal_readbacks':refuse,'actual_branch_displacement_values':sorted(disp),'unsigned_signed_equality_case_counts':list(branch_counts.values()),'actual_independent_proof_records':proof_records,'actual_independent_mutant_records':mutant_records,'actual_postcheck_formula_byte_digest_differences':sum(not p['postcheck_bytes_equal'] for r in proof_records for p in r['proofs']),'actual_mutant_postcheck_byte_digest_differences':sum(not m['postcheck_bytes_equal'] for m in mutant_records),'postcheck_hashes_are_not_canonical_query_fingerprints':True,'actual_report_sha256':sha(raw),'new_source_VM_run':False,'native_helper_or_target_QEMU_or_physical_execution':False,'original_1846_failed_fixture_retried':False}
    output.write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print({k:v for k,v in report.items() if type(v) not in (list,dict)})
if __name__=='__main__':main()
