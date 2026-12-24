"""Independent exact archive/descriptor/word proof pass; no source VM rerun."""
import argparse,json,struct,zipfile
from pathlib import Path
import z3
from qualify_static import (HERE,sha,BAD,BT,assemble_program,emit_program_aarch64_direct,Elf,write_elf_object,source_core,decode,proof,rules,corpus,fixture,pack,rowpack,model_step)

def extract_rows(core):
    f=core.as_dict()['functions'][0];b=f['blocks'][0];slots={p['name']:i for i,p in enumerate(f['params'])};ops=b['ops'];i=0;rows=[]
    while i<len(ops):
        o=ops[i]
        if o['op'] in BT.values():
            assert len(o['args'])==2;row=[next(k for k,v in BT.items() if v==o['op']),*[slots[a] for a in o['args']],0,0];i+=1
        else:
            sign=o['op']=='int.cast'
            if sign:
                x,y,cmp,o=ops[i:i+4];assert x['op']==y['op']=='int.cast' and cmp['args']==[x['out'][0]['name'],y['out'][0]['name']]
                ab=[slots[x['args'][0]],slots[y['args'][0]]];i+=4
            else:
                cmp,o=ops[i:i+2];ab=[slots[a] for a in cmp['args']];i+=2
            assert cmp['op']=='compare.lt' and o['op']=='select' and o['args'][0]==cmp['out'][0]['name'];row=[8 if sign else 7,*ab,*[slots[a] for a in o['args'][1:]]]
        slots[o['out'][0]['name']]=len(slots);rows.append(row)
    return rows,slots[b['term']['values'][0]]

def main():
    p=argparse.ArgumentParser();p.add_argument('--actual',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();out=a.actual;raw=(out/'actual.json').read_bytes();r=json.loads(raw)
    src=(HERE/'semantic_alias_a64.hepta').read_bytes();c=assemble_program(src);h=(out/'planner-static.o').read_bytes();assert sha(src)==r['source_sha256'] and c.sha256==r['core_sha256'] and (out/'planner.core.json').read_bytes()==c.canonical_bytes and sha(h)==r['direct_static_helper_sha256'] and emit_program_aarch64_direct(c).object_bytes==h and rules()==r['actual_algebra_proofs']
    archive=out/'STATIC_REFERENCE_OBJECTS.zip';assert sha(archive.read_bytes())==r['archive_sha256'];records=r['records'];mutants=r['actual_nonexecuted_SAT_mutants'];allcases=corpus();assert len(records)==len(allcases)==len(mutants)==40
    nrows=0;aliases=set()
    with zipfile.ZipFile(archive) as ar:
        assert len(ar.namelist())==len(set(ar.namelist()))==120
        for q,m,(name,rows,ret) in zip(records,mutants,allcases):
            fs=ar.read(name+'.hepta');assert fs==fixture(name,rows,ret) and sha(fs)==q['source_sha256'];fc=assemble_program(fs);assert fc.canonical_bytes==ar.read(name+'.core.json') and fc.sha256==q['core_sha256'] and extract_rows(fc)==(rows,ret)==(q['rows'],q['return'])
            state=[0,1,2,3,7,7,7,7];assert len(rows)==len(q['actual_alias_trace'])
            for i,(row,t) in enumerate(zip(rows,q['actual_alias_trace']),1):
                prev=pack(state);alias,kind=model_step(state,row);state[i+3]=alias;assert t=={'row':row,'rule':kind,'actual_VM_before':prev,'actual_VM_after':pack(state),'actual_alias':alias};nrows+=1
            alias=state[ret];aliases.add(alias);assert alias==q['return_alias']
            tail=q['actual_VM_tail'];words=[int(w,16) for w in q['actual_VM_words']];assert words==tail[1:1+tail[0]] and tail==([1,0xd65f03c0,BAD] if alias==0 else [2,0xaa0003e0|((31 if alias==4 else alias)<<16),0xd65f03c0])
            b=struct.pack('<'+'I'*len(words),*words);obj=ar.read(name+'.o');assert sha(obj)==q['object_sha256'] and len(obj)==q['object_bytes'] and obj==write_elf_object(b,[{'name':name,'offset':0,'size':len(b),'global':True}],[])
            e=Elf(obj,1);assert e.body(name)==b and e.relocs('.rela.text',e.symbols)=={}
            v=z3.BitVecs('fixture_a fixture_b fixture_c fixture_d',64);want=source_core(fc,v);assert proof(name+'_actual_VM_words_exact_admitted_Core',decode(words,v)==want)==q['whole_word_proof']
            w=[int(i,16) for i in m['wrong_words']];assert m['name']==name and not m['executed'];s=z3.Solver();s.set(timeout=10000);s.add(decode(w,v)!=want);assert s.check()==z3.sat and sha(s.sexpr().encode())==m['query_sha256'];s.push();s.add(*[x==i for x,i in zip(v,m['model'])]);assert s.check()==z3.sat;s.pop()
    assert nrows==r['actual_rows']==57 and aliases==set(range(5))
    result={'actual_static_helper_reemit_exact':True,'actual_source_and_Core_readbacks':40,'actual_descriptor_and_alias_transition_readbacks':nrows,'actual_static_object_and_whole_word_proof_readbacks':40,'actual_nonexecuted_mutant_SAT_model_readbacks':40,'actual_abstract_algebra_proof_readbacks':8,'all_five_return_aliases_observed':True,'actual_report_sha256':sha(raw),'new_source_VM_run':False,'new_QEMU_or_native_target_execution':False,'physical_execution':False,'original_1846_failed_fixture_retried':False}
    a.output.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(result)
if __name__=='__main__':main()
