"""Persisted original guest relay, supplied bytes and capped ABI readback only."""
import argparse,itertools,json,random,struct
from pathlib import Path
import z3
from run_actual import (PINS_CORPUS,PIN_SOURCE,PIN_CORE,PIN_OBJECT,PIN_PRIOR,PIN_TOOL,
    BATCH,MASK,caprun,sha,load_corpus,core_source,parse_guest,enc,expected,direct_decode)
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf,signed

def gate(d,report,ready):
    raw=(d/'guest.stdout').read_bytes();err=(d/'guest.stderr').read_bytes();g=json.loads((d/'gate.json').read_bytes())
    want={'Max address space':'268435456','Max core file size':'0','Max cpu time':'10',
          'Max file size':'16777216','Max open files':'32','Max stack size':'8388608'}
    assert raw.startswith(ready) and not err and g==report and g['stdout_sha256']==sha(raw) and g['stderr_sha256']==sha(err)
    assert g['actual_exit']==0 and g['actual_guest_ready'] and g['released']
    assert g['actual_host_limits']=={k:{'exact':True,'soft':v,'hard':v} for k,v in want.items()}
    return raw[len(ready):]

def exact_link(obj,exe,li,anchor):
    assert sha(obj)==li['object_sha256'] and sha(exe)==li['linked_executable_sha256']
    e=Elf(obj,1);x=Elf(exe,2);text=e.data(e.by_name['.text'][1]);base=x.defs[anchor][0]-e.defs[anchor][0]
    assert base==li['linked_text_virtual_base'] and len(text)==li['text_bytes'] and e.defs[anchor][0]==li['tree_symbol_offset']
    linked=x.virtual(base,len(text));assert linked==exe[li['linked_text_file_offset']:li['linked_text_file_offset']+len(text)] and sha(linked)==li['exact_linked_text_sha256']
    assert set(e.defs)<=set(x.defs) and len(e.defs)==li['all_exact_function_spans']
    assert all(x.defs[n][0]-base==v and x.defs[n][1]==size for n,(v,size,*_) in e.defs.items())
    rel=e.relocs('.rela.text',e.symbols);patched=bytearray(linked);inside=external=0
    for off,(kind,target,addend) in rel.items():
        assert kind==283 and addend==0 and text[off:off+4]==b'\0\0\0\x94'
        w=struct.unpack_from('<I',patched,off)[0];assert w>>26==37 and base+off+4*signed(w&0x3ffffff,26)==x.defs[target][0]
        if target in e.defs:inside+=1
        else:assert target=='abort';external+=1
        patched[off:off+4]=text[off:off+4]
    assert patched==text and inside==li['internal_CALL26'] and external==li['external_abort_CALL26'] and len(rel)==li['relocations']
    assert all(p[0] not in (2,3) and not(p[0]==1 and p[1]&3==3) for p in x.phdrs)
    assert [p[1] for p in x.phdrs if p[0]==0x6474e551]==[6]
    return e,x

def main():
    p=argparse.ArgumentParser()
    for k in ('actual','stream-report','register-report','output'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();d=a.actual;report_raw=(d/'generation.json').read_bytes();v=json.loads(report_raw)
    prior=load_corpus(a.stream_report,'stream');reg=load_corpus(a.register_report,'register')
    same=lambda x:{k:x[k] for k in ('name','ops','result','core_sha256')}
    assert [same(x) for x in prior['actual_graphs']]==[same(x) for x in reg['actual_cases']]
    corpus=[same(x) for x in prior['actual_graphs']+reg['actual_refusals']];assert len(corpus)==1122 and all(core_source(g['name'],g['ops'],g['result']).sha256==g['core_sha256'] for g in corpus)
    assert corpus==json.loads((d/'corpus.json').read_bytes()) and sha((d/'corpus.json').read_bytes())==v['actual_target_source_corpus_sha256']
    assert v['exact_prior_corpus']==PINS_CORPUS and v['source_sha256']==PIN_SOURCE and v['planner_core_sha256']==PIN_CORE and v['planner_object_sha256']==PIN_OBJECT
    assert v['prior_harness_source_sha256']==PIN_PRIOR and v['actual_tool_pins']==PIN_TOOL and all(sha((d/k).read_bytes())==h for k,h in PIN_PRIOR.items())
    obj=(d/'planner.o').read_bytes();exe=(d/'planner.elf').read_bytes();li=json.loads((d/'planner.link.json').read_bytes());assert li==v['actual_planner_link']
    exact_link(obj,exe,li,'frontier')
    za,zb=z3.BitVecs('a b',64);rows=[];counts={'frontier':0,'initial':0,'step':0,'finish':0};neg=0;mutants=[];planner_transcript=[]
    for k,b in enumerate(v['actual_planner_batches']):
        start=b['start'];part=corpus[start:start+BATCH];bd=d/('plan-'+str(start));assert start==k*BATCH and b['graphs']==len(part)
        payload=b'HIAASIN1'+struct.pack('<2Q',len(part),int(start==0))
        for x in part:
            words=[enc(*t) for t in x['ops']];payload+=struct.pack('<34Q',len(words),x['result'],*words,*([0]*(32-len(words))))
        assert payload==(bd/'fixture.bin').read_bytes() and sha(payload)==b['actual_fixture_sha256']
        raw=gate(bd,b['actual_guest_gate'],b'ORIGINAL_RESOURCE_GATES_READY\n');assert sha(raw)==b['actual_guest_body_sha256']
        g,n,c,ms=parse_guest(raw,part,int(start==0),za,zb);assert n==b['actual_negative_controls'] and c==b['actual_native_queries'];rows+=g;neg+=n;mutants+=ms
        for x,y in c.items():counts[x]+=y
        planner_transcript.append(sha(raw))
    assert json.dumps(rows,sort_keys=True,separators=(',',':'))==json.dumps(v['actual_cases'],sort_keys=True,separators=(',',':')) and len(rows)==1122 and counts==v['actual_native_planner_queries'] and neg==v['actual_native_invalid_controls']==57140
    assert [(x['name'],x['words']) for x in mutants]==[(x['name'],x['words']) for x in v['actual_nonexecuted_mutants_sat']] and len(mutants)==22
    gs={g['name']:g for g in rows}
    for m in v['actual_nonexecuted_mutants_sat']:
        g=gs[m['name']];a0,b0=m['a'],m['b']
        got=direct_decode([int(w,16) for w in m['words']],z3.BitVecVal(a0,64),z3.BitVecVal(b0,64))
        assert z3.simplify(got).as_long()!=expected(g['ops'],g['result'],a0,b0) and m['not_executed']
    rng=random.Random(202612241846);total=0;text_bytes=0;subject_hashes=[]
    for i,run in enumerate(v['actual_complete_modules']):
        start=run['start'];part=rows[start:start+BATCH];assert start==i*BATCH and run['actual_symbols']==len(part)
        md=d/('target-'+str(start));ob=(md/'actual-generated.o').read_bytes();ex=(md/'observer.elf').read_bytes();ll=json.loads((md/'link.json').read_bytes());assert ll==run['actual_link'] and sha(ob)==run['object_sha256']
        e,x=exact_link(ob,ex,ll,part[0]['name']);assert ll['relocations']==0 and set(e.defs)=={g['name'] for g in part}
        payload=bytearray();size=0
        for j,g in enumerate(part):
            code=struct.pack('<'+'I'*len(g['actual_guest_words']),*(int(w,16) for w in g['actual_guest_words']))
            assert code==e.body(g['name'])==x.body(g['name']);size+=len(code)
            pairs=list(itertools.product((0,1,2,1<<63,MASK),repeat=2))+[(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(32)]
            for y,z in pairs:payload.extend(struct.pack('<5Q',j,y,z,0x123456789abcdef0,expected(g['ops'],g['result'],y,z)))
        n=len(part)*57;f=b'HIAWDAG1'+struct.pack('<QQ',n,len(part))+payload
        assert f==(md/'fixture.bin').read_bytes() and sha(f)==run['fixture_sha256'] and n==run['actual_calls'] and size==run['actual_text_bytes']
        raw=gate(md,run['actual_gate'],b'READY exact guest caps\n');assert raw==f'PASS rows={n} native_calls={n} full_loaded_text_equal=1 ABI=1\n'.encode()
        total+=n;text_bytes+=size;subject_hashes.append(sha(ob))
    assert total==63954 and text_bytes==19416 and len(subject_hashes)==12 and len(planner_transcript)==12 and all(g['highest_physical_register']<=17 for g in rows)
    out={'actual_generation_sha256':sha(report_raw),'actual_native_planner_queries_readback':sum(counts.values()),'actual_negative_queries_readback':neg,'actual_complete_source_graphs_readback':len(rows),'actual_direct_UNSAT_readback':len(rows),'actual_nonexecuted_mutant_SAT_witnesses_readback':len(mutants),'actual_x64_pressure_controls_accepted_on_A64_readback':sum(g['name'].startswith('pressure_') for g in rows),'actual_max_register_readback':max(g['highest_physical_register'] for g in rows),'actual_generated_object_count_readback':len(subject_hashes),'actual_target_ABI_calls_readback':total,'actual_generated_text_bytes_readback':text_bytes,'actual_planner_raw_body_sha256s':planner_transcript,'actual_generated_object_sha256s':subject_hashes,'actual_original_gate_receipts_readback':24,'new_target_execution':False,'physical_arm64':False,'production':False}
    a.output.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print(json.dumps(out,sort_keys=True))
if __name__=='__main__':main()
