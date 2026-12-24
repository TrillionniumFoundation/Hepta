"""Independent supplied Core/source-VM word evidence recheck; no VM rerun/target."""
from pathlib import Path
import argparse,hashlib,json,struct,zipfile
import z3
from static_proof import (sha,HERE,OLD_CONST,OLD_RAW_PLAN,PIN_CORE,PIN_OBJ,PIN_SOURCE,assemble_program,emit_program_aarch64_direct,Elf,from_old,from_wide,graph,abstract_proofs,direct_decode,expected,unsat,map_pack,mask,BASE,write_elf_object)
def verify_trace(core,row):
    name,ops,ret=graph(core);assert row['core_sha256']==core.sha256 and row['name']==name
    needed={ret};after={}
    for slot in range(len(ops),0,-1):
        op,a,b,imm=ops[slot-1];after[slot]=set(needed)
        if slot+1 in needed:
            needed.remove(slot+1)
            if op!=7:needed.update((a,b))
    fields=[0,1]+[63]*16;words=[];trace=row['actual_VM_step_trace'];assert len(trace)==len(ops)
    for slot,(op,a,b,imm) in enumerate(ops,1):
        t=trace[slot-1];assert t['slot']==slot
        if slot+1 not in after[slot]:
            assert t=={'slot':slot,'dead':True,'actual_VM_count':0,'actual_VM_map':list(map_pack(fields))}
            continue
        ia=ib=31;dest=31
        if op!=7:
            ia=fields.index(a);ib=fields.index(b)
            if a not in after[slot]:dest=ia
            elif b not in after[slot]:dest=ib
        if dest==31:dest=next(i for i,v in enumerate(fields) if i not in (ia,ib) and (v==63 or v not in after[slot]))
        if op==7:
            idx=[i for i in range(4) if (imm>>(i*16))&65535] or [0];want=[(0xd2800000 if j==0 else 0xf2800000)|(i<<21)|(((imm>>(i*16))&65535)<<5)|dest for j,i in enumerate(idx)]
        else:
            base=next(k for k,v in BASE.items() if v==op);want=[base|(ib<<16)|(ia<<5)|dest]
        fields[dest]=slot+1;assert all(v in fields for v in after[slot])
        assert t=={'slot':slot,'dead':False,'actual_VM_count':len(want),'actual_VM_map':list(map_pack(fields)),'actual_VM_dest':dest,'actual_VM_words':[f'{w:08x}' for w in want]};words+=want
    r=fields.index(ret);words+=([0xd65f03c0] if r==0 else [0xaa0003e0|(r<<16),0xd65f03c0])
    assert [f'{w:08x}' for w in words]==row['actual_VM_words']
    a,b=z3.BitVecs('src_a src_b',64);q=unsat('actual_VM_stream_words_to_exact_core_graph',direct_decode(words,a,b)==expected(ops,ret,a,b));assert q==row['independent_all_input_proof']
    return struct.pack('<'+'I'*len(words),*words)
def main():
    p=argparse.ArgumentParser()
    for k in ('actual','const-corpus','raw-front','output'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();d=a.actual;raw=(d/'summary.json').read_bytes();v=json.loads(raw)
    src=(HERE/'stream_literal_a64.hepta').read_bytes();c=assemble_program(src);o=(d/'planner-static.o').read_bytes();assert sha(src)==PIN_SOURCE and c.sha256==PIN_CORE and c.canonical_bytes==(d/'planner.core.json').read_bytes() and sha(o)==PIN_OBJ and emit_program_aarch64_direct(c).object_bytes==o
    assert abstract_proofs()==v['source_abstract_proof_queries']
    old=a.const_corpus.read_bytes();assert sha(old)==OLD_CONST;raw_plan=(HERE.parent/'hia_arm64_raw_native_source_object_20261224/evidence/partial-summary.json').read_bytes();assert hashlib.sha1(b'blob '+str(len(raw_plan)).encode()+b'\0'+raw_plan).hexdigest()==OLD_RAW_PLAN
    work=[]
    for r in json.loads(old)['actual_cases']:
        c=from_old(r);assert c.sha256==r['core_sha256'];work.append(('prior-constant',r['name'],c,None))
    for r in json.loads(raw_plan)['actual_planned_cases']:
        b=(a.raw_front/(r['name']+'.hepta')).read_bytes();assert sha(b)==r['source_sha256'];c=assemble_program(b);assert c.sha256==r['core_sha256'];work.append(('prior-native-binary',r['name'],c,r['actual_guest_words']))
    for seed in range(12):
        c=from_wide(seed);work.append(('new-wide-literal',graph(c)[0],c,None))
    assert len(work)==len(v['actual_rows'])==447
    parity=0;obj_count=0;z=d/'STATIC_REFERENCE_OBJECTS.zip';assert sha(z.read_bytes())==v['actual_reference_archive_sha256']
    with zipfile.ZipFile(z) as ar:
        assert len(ar.namelist())==len(set(ar.namelist()))==894
        for i,((fam,name,c,oldwords),r) in enumerate(zip(work,v['actual_rows'])):
            assert r['family']==fam and r['fixture_id']==name and not r['explicit_register_pressure_refusal']
            prefix=f'{i:03}-{name}';assert ar.read(prefix+'.core.json')==c.canonical_bytes
            t=verify_trace(c,r);assert sha(t)==r['actual_VM_text_sha256']
            if oldwords is not None:assert oldwords==r['actual_VM_words'];parity+=1
            b=ar.read(prefix+'.o');assert sha(b)==r['hosted_static_reference_object_sha256'] and b==write_elf_object(t,[{'name':r['name'],'offset':0,'size':len(t),'global':True}],[])
            e=Elf(b,1);assert e.body(r['name'])==t and e.relocs('.rela.text',e.symbols)=={};obj_count+=1
    assert parity==41 and obj_count==447 and v['new_target_executions']==v['native_helper_runtime_executions']==0
    res={'actual_original_literal_sources_readback':394,'actual_original_binary_native_word_parity_readback':parity,'actual_new_wide_literal_sources_readback':12,'actual_source_VM_word_static_proofs_readback':447,'actual_source_abstract_proofs_readback':len(v['source_abstract_proof_queries']),'actual_hosted_static_reference_ELF_readback':obj_count,'actual_direct_helper_object_sha256':PIN_OBJ,'actual_summary_sha256':sha(raw),'new_source_VM_run':False,'new_native_target_execution':False,'physical_execution':False,'production':False}
    a.output.write_text(json.dumps(res,sort_keys=True,indent=2)+'\n');print(res)
if __name__=='__main__':main()
