"""Independent exact source/closed CALL26 image and proof readback."""
import argparse,json,struct,zipfile
from pathlib import Path
import z3
from qualify_static import (HERE,sha,BL,assemble_program,emit_program_aarch64_direct,Elf,write_elf_object,cases,source,extract,reference,abi_proofs,model_words,decode,prove,concrete,value,pack,signed,CASES)
def main():
    p=argparse.ArgumentParser();p.add_argument('--reference',type=Path,nargs=3,required=True);p.add_argument('--actual',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();output=a.output;out=a.actual;raw=(out/'actual.json').read_bytes();r=json.loads(raw)
    assert reference(a.reference)==r['prior_exact_reference_linked_Core_metadata']
    src=(HERE/'pure_call_graph_a64.hepta').read_bytes();c=assemble_program(src);obj=(out/'planner-static.o').read_bytes();assert sha(src)==r['source_sha256'] and c.sha256==r['core_sha256'] and c.canonical_bytes==(out/'planner.core.json').read_bytes() and sha(obj)==r['static_helper_sha256'] and emit_program_aarch64_direct(c).object_bytes==obj and abi_proofs()==r['actual_abi_flags_proofs']
    archive=out/'STATIC_REFERENCE_OBJECTS.zip';assert sha(archive.read_bytes())==r['archive_sha256'];records=r['records'];assert len(records)==len(cases())==18
    saved={};proofs=obs=fncount=callcount=0;positive=negative=0
    with zipfile.ZipFile(archive) as z:
        assert len(z.namelist())==len(set(z.namelist()))==72
        for case,row in zip(cases(),records):
            name,ent,ds=case;fc,fs=source(case);assert fs==z.read(name+'.hepta') and sha(fs)==row['source_sha256'] and fc.canonical_bytes==z.read(name+'.core.json') and fc.sha256==row['core_sha256']
            entry,desc,ranks=extract(fc);assert entry==ent==row['export'] and desc==ds==row['admitted_graph'] and ranks==row['ranks']
            body=bytearray();symbols=[];relocs=[];sites=[]
            for (n,d),t in zip(ds.items(),row['actual_VM_function_word_records']):
                w=model_words(d);off=len(body);kind=d['kind']
                if kind=='leaf':fn='leaf_word';args=[d['op']];targets=[]
                elif kind=='call':fn='call_word';args=[d['post'],d['imm']];targets=[d['target']]
                else:
                    f,tr=d['false'],d['true'];fn='branch_word';args=[d['condition'],f['post'],f['imm'],tr['post'],tr['imm']];targets=[f['target'],tr['target']]
                assert t=={'symbol':n,'source_VM_function':fn,'args':args,'actual_VM_words':[f'{x:08x}' for x in w],'actual_VM_count':len(w)}
                symbols.append({'name':n,'offset':off,'size':4*len(w),'global':n==entry});body.extend(pack(w));localsites=[4*i for i,x in enumerate(w) if x==BL];assert len(localsites)==len(targets)
                for pc,target in zip(localsites,targets):
                    relocs.append({'offset':off+pc,'symbol':target,'type':283,'addend':0});sites.append({'source_function':n,'actual_VM_site_relative_offset':pc,'absolute_offset':off+pc,'typed_source_target':target,'type':283,'addend':0})
            assert symbols==row['symbols'] and sites==row['actual_VM_relocation_sites'];offsets={s['name']:s['offset'] for s in symbols};linked=bytearray(body)
            assert len(relocs)==len(row['actual_VM_static_resolutions'])
            for s,t in zip(relocs,row['actual_VM_static_resolutions']):
                pc=s['offset'];target=s['symbol'];dst=offsets[target];disp=(dst-pc)//4;word=BL|(disp&0x3ffffff);assert t=={'call_pc':pc,'target_symbol':target,'target_pc':dst,'actual_VM_signed_imm26':disp,'actual_VM_linked_word':f'{word:08x}'} and signed(word&0x3ffffff,26)==disp
                assert linked[pc:pc+4]==pack([BL]);linked[pc:pc+4]=pack([word]);positive+=disp>0;negative+=disp<0
            pre=z.read(name+'.rel.o');final=z.read(name+'.closed.o');assert sha(body)==row['actual_prelink_text_sha256'] and sha(linked)==row['actual_closed_text_sha256'] and sha(pre)==row['prelink_ELF_sha256'] and sha(final)==row['closed_ELF_sha256'] and pre==write_elf_object(bytes(body),symbols,relocs) and final==write_elf_object(bytes(linked),symbols,[])
            pe=Elf(pre,1);ee=Elf(final,1);assert pe.relocs('.rela.text',pe.symbols)=={x['offset']:(283,x['symbol'],0) for x in relocs} and ee.relocs('.rela.text',ee.symbols)=={}
            assert set(pe.defs)==set(ee.defs)==set(ds)
            for s in symbols:
                n=s['name'];off=s['offset'];size=s['size'];assert pe.body(n)==body[off:off+size] and ee.body(n)==linked[off:off+size]
            md,calls,geo,mr=decode(bytes(linked),symbols,entry);assert md==ds and mr==ranks and geo==row['geometry'] and calls=={x['offset']:x['symbol'] for x in relocs}
            q=prove(entry,ds,md);assert q==row['proofs'];proofs+=len(q);fncount+=len(symbols);callcount+=len(relocs)
            for vals,v in zip(CASES,row['ordinary_source_VM_observations']):
                actual=concrete(ds,entry,*vals);got=concrete(md,entry,*vals);assert actual==got and v=={'args':vals,'actual_ordinary_source_VM_result':actual,'static_machine_model_result':got};obs+=1
            saved[name]=(entry,ds,symbols)
    sat=refused=0
    for t in r['actual_nonexecuted_mutants']:
        entry,ds,sym=saved[t['name']];b=bytes.fromhex(t['text_hex']);assert not t['executed']
        if t['result']=='structural_refusal':
            try:decode(b,sym,entry)
            except AssertionError:refused+=1
            else:raise AssertionError(t['control'])
        else:
            changed,_,_,_=decode(b,sym,entry);a,b=z3.BitVecs('mut_graph_a mut_graph_b',64);q=z3.Solver();q.set(timeout=10000);q.add(value(changed,entry,a,b,True)!=value(ds,entry,a,b));assert sha(q.sexpr().encode())==t['precheck_query_sha256'] and q.check()==z3.sat;q.push();q.add(*[x==y for x,y in zip((a,b),t['model'])]);assert q.check()==z3.sat;q.pop();sat+=1
    assert fncount==66 and callcount==60 and obs==180 and proofs==102 and positive+negative==callcount and positive>0 and negative>0 and refused==48 and sat==2
    result={'actual_reference_core_readbacks':3,'actual_source_Core_graph_module_readbacks':18,'actual_symbol_body_readbacks':fncount,'actual_CALL26_reloc_and_static_resolution_readbacks':callcount,'actual_positive_CALL26_displacements':positive,'actual_negative_CALL26_displacements':negative,'actual_prelink_closed_ELF_readbacks':36,'actual_all_input_call_graph_proof_readbacks':proofs,'actual_ABI_flag_proof_readbacks':7,'actual_ordinary_source_VM_observation_readbacks':obs,'actual_nonexecuted_structural_refusal_readbacks':refused,'actual_nonexecuted_SAT_mutant_model_readbacks':sat,'actual_report_sha256':sha(raw),'new_VM_execution':False,'new_native_helper_target_QEMU_or_physical_execution':False}
    output.write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(result)
if __name__=='__main__':main()
