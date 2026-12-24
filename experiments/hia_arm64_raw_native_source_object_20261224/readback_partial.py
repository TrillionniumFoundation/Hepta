"""Read persisted completed raw/source/planner+singleton prefix and original gate refusal."""
import argparse,json,random,struct
from pathlib import Path
import z3
from run_chain import sha,PINS,CROSS_PINS,TRACE_RAW,PLANNER_PINS,HELPERS,load_sources,payload,packet,exact_object,fixture,parse_guest,exact_link
def gates(raw,err,g,ready):
    want={'Max address space':'268435456','Max core file size':'0','Max cpu time':'10','Max file size':'16777216','Max open files':'32','Max stack size':'8388608'}
    assert raw.startswith(ready) and not err and g['stdout_sha256']==sha(raw) and g['stderr_sha256']==sha(err)
    assert g['actual_exit']==0 and g['actual_guest_ready'] and g['released'] and g['actual_host_limits']=={k:{'exact':True,'soft':v,'hard':v} for k,v in want.items()}
    return raw[len(ready):]
def main():
    p=argparse.ArgumentParser()
    for k in ('actual','front','cross','planner','output'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();d=a.actual;pl=a.planner;s=json.loads((d/'summary.json').read_bytes())
    assert s['front_pins']==PINS and s['raw_trace_sha256']==TRACE_RAW and s['cross_pins']==CROSS_PINS and s['actual_planner_pins']==PLANNER_PINS and s['actual_serializer_helper_pins']==HELPERS and all(sha((pl/k).read_bytes())==h for k,h in PLANNER_PINS.items())
    sources,cores=load_sources(a.front,a.cross);assert sources==json.loads((d/'corpus.json').read_bytes()) and sha((d/'corpus.json').read_bytes())==s['actual_source_corpus_sha256']
    plan=d/'plan';fp=plan/'fixture.bin';assert payload(sources)==fp.read_bytes() and sha(fp.read_bytes())==s['actual_planner_fixture_sha256'];gt=json.loads((plan/'gate.json').read_bytes());assert gt==s['actual_planner_gate']
    body=gates((plan/'guest.stdout').read_bytes(),(plan/'guest.stderr').read_bytes(),gt,b'ORIGINAL_RESOURCE_GATES_READY\n');assert sha(body)==s['actual_planner_body_sha256'];za,zb=z3.BitVecs('a b',64);rows,neg,counts,mut=parse_guest(body,sources,1,za,zb);assert json.dumps(rows,sort_keys=True,separators=(',',':'))==json.dumps(s['actual_planned_cases'],sort_keys=True,separators=(',',':')) and neg==s['actual_planner_raw_controls_refused']==4807 and counts==s['actual_planner_queries']
    assert len(rows)==s['actual_complete_machine_source_proofs']==41 and s['actual_planner_completed']
    assert len(s['actual_rows'])==1;r=s['actual_rows'][0];g=rows[0];assert r['name']==g['name']=='n1' and r['actual_native_public_symbol']==g['source_symbol']=='f' and r['actual_native_name_event']==g['native_public_name_event'] and r['actual_machine_proof_query_sha256']==g['query_sha256']
    folder=d/'n1';text=struct.pack('<'+'I'*len(g['actual_guest_words']),*(int(z,16) for z in g['actual_guest_words']));stage=folder/'serialize';i,b,w=[(stage/k).read_bytes() for k in ('input.bin','output.bin','workspace.bin')];rec=r['actual_serializer'];assert i==packet(b'f',text) and (sha(i),sha(b),sha(w))==(rec['input_sha256'],rec['output_sha256'],rec['workspace_sha256'])
    gt=json.loads((stage/'gate.json').read_bytes());assert gt==rec['actual_gate'];q=json.loads(gates((stage/'guest.stdout').read_bytes(),(stage/'guest.stderr').read_bytes(),gt,b'ORIGINAL_RESOURCE_GATES_READY\n'));assert q['core_u32']==0 and q['abi_status']==0 and q['actual_abi_guards'] and q['source_unchanged'] and q['loaded_hia_glibc_before_after'] and q['actual_original_numeric_process_bounds']
    n=struct.unpack_from('<Q',b)[0];assert 0<n<=4096 and w==struct.pack('<Q',n+8) and b[n+8:]==b'\xa5'*(4104-n-8);obj=b[8:8+n];assert obj==(folder/'actual-native-singleton.o').read_bytes() and exact_object(obj,'f',text)==r['actual_object']
    ft=fixture(g,cores['n1'],random.Random(202612241846));assert ft==(folder/'fixture.bin').read_bytes()
    li=json.loads((folder/'link.json').read_bytes());assert li['relocations']==0 and li['all_exact_function_spans']==1
    u,x=exact_link(obj,(folder/'observer.elf').read_bytes(),li,'f');assert u.body('f')==x.body('f')==text
    td=folder/'target';er=(td/'guest.stderr').read_bytes();so=(td/'guest.stdout').read_bytes();gt=json.loads((td/'gate.json').read_bytes())
    assert gt=={'actual_exit':1,'actual_guest_ready':False,'actual_host_limits':None,'released':False,'stderr_sha256':sha(er),'stdout_sha256':sha(so)} and so==b'' and er==b'qemu-aarch64: allocate 134217728 bytes for jit buffer: Cannot allocate memory\n'
    assert s['current_stage']=='n1:target' and s['actual_target_calls']==0 and not r['actual_target_completed'] and len(list(d.rglob('gate.json')))==3
    v={'actual_exact_raw_Core_name_row_bindings_readback':41,'actual_A64_machine_proofs_readback':41,'actual_A64_native_planner_raw_refusals_readback':neg,'actual_original_native_planner_queries':counts,'actual_native_singleton_objects_readback':1,'actual_stock_full_object_equality_readback':1,'actual_source_name':'f','actual_static_link_readback':li,'actual_target_first_gate_refusal':gt,'actual_target_first_stderr':er.decode(),'actual_target_ABI_calls':0,'unattempted_remaining_serializers':40,'unattempted_remaining_targets':40,'actual_partial_report_sha256':sha((d/'summary.json').read_bytes()),'actual_target_execution_retry':False,'original_resource_gate_relaxed':False,'physical_execution':False,'production':False}
    a.output.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n');print({k:x for k,x in v.items() if type(x) in (int,bool)})
if __name__=='__main__':main()
