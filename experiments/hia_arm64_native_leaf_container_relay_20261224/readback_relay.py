"""Persisted actual helper and target records; no new target execution."""
from pathlib import Path
import argparse,json,struct
from run_relay import (HELPERS,HIST,HIST_PIN,PARENT_RAW,PARENT_PINS,HEAD,TREE,PIN_PRIOR,
    REFUSAL,READY,prior_gates,select_source,packet,controls,exact_object,exact_link,sha)
from experiments.hia_arm64_host_scalar_codegen_20261224.audit_link import audit

def helper(folder,expected_input,record):
    body=(folder/'input.bin').read_bytes();b=(folder/'output.bin').read_bytes();w=(folder/'workspace.bin').read_bytes();assert body==expected_input and len(b)==record['output_cap'] and len(w)==record['workspace_cap']
    assert (sha(body),sha(b),sha(w))==(record['input_sha256'],record['output_sha256'],record['workspace_sha256'])
    g=json.loads((folder/'gate.json').read_bytes());assert g==record['actual_gate']
    stdout=prior_gates((folder/'guest.stdout').read_bytes(),(folder/'guest.stderr').read_bytes(),g,READY);q=json.loads(stdout)
    assert q['core_u32']==record['actual_status'] and q['abi_status']==0 and q['actual_abi_guards'] and q['source_unchanged'] and q['loaded_hia_glibc_before_after'] and q['actual_original_numeric_process_bounds'] and record['actual_original_helper_abi_and_loaded_text']
    return b,w

def actual_object(folder,name,text,record):
    body=packet(name.encode(),text);b,w=helper(folder,body,record)
    size=struct.unpack_from('<Q',b)[0];assert record['actual_status']==0 and 0<size<=4096 and w==struct.pack('<Q',size+8) and b[size+8:]==b'\xa5'*(4104-size-8)
    obj=b[8:size+8];return obj,exact_object(obj,name.encode(),text)

def main():
    p=argparse.ArgumentParser()
    for k in ('actual','helpers','output'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();d=a.actual;h=a.helpers;raw=(d/'summary.json').read_bytes();v=json.loads(raw)
    assert (v['parent_commit'],v['parent_tree'],v['parent_actual_raw_sha256'],v['parent_evidence_pins'])==(HEAD,TREE,PARENT_RAW,PARENT_PINS)
    assert all(sha((HIST/k).read_bytes())==z for k,z in HIST_PIN.items()) and all(sha((d/k).read_bytes())==z for k,z in PIN_PRIOR.items())
    obj=(h/'arm64_object_container.o').read_bytes();dso=(h/'arm64_object_container.so').read_bytes();assert sha(obj)==HELPERS['object'] and sha(dso)==HELPERS['container'] and sha((h/'observer').read_bytes())==HELPERS['observer']
    assert audit(obj,dso,'arm64_object_container')==v['actual_original_helper_link_audit']==json.loads((HIST/'arm64_object_container-link-audit.json').read_bytes())
    chosen=select_source();assert len(chosen)==len(v['actual_native_serializer_rows'])==29
    identities=[];calls=target=0;lookup={}
    for s,row in zip(chosen,v['actual_native_serializer_rows']):
        c,reasons,rows,text,start,parent_obj=s;name=c['name'];folder=d/name;lookup[name]=(text,c)
        assert row['name']==name and row['source_ops']==len(c['ops']) and row['core_sha256']==c['core_sha256'] and row['reasons']==reasons and row['prior_guest_module_start']==start and row['prior_guest_module_object_sha256']==parent_obj and row['actual_parent_proof_query_sha256']==c['query_sha256'] and row['actual_source_word_sha256']==sha(text)
        obj,receipt=actual_object(folder/'serialize',name,text,row['actual_serializer']);calls+=1
        assert receipt==row['actual_object'] and obj==(folder/'actual-native-serialized.o').read_bytes()
        fixture=b'HIAWDAG1'+struct.pack('<2Q',57,1)+b''.join(struct.pack('<5Q',0,*r) for r in rows)
        assert fixture==(folder/'fixture.bin').read_bytes() and sha(fixture)==row['fixture_sha256']
        link=json.loads((folder/'link.json').read_bytes());assert link==row['actual_link'] and link['relocations']==0 and link['all_exact_function_spans']==1
        e,x=exact_link(obj,(folder/'observer.elf').read_bytes(),link,name);assert e.body(name)==x.body(name)==text
        td=folder/'target';g=json.loads((td/'gate.json').read_bytes());assert g==row['actual_target_gate']
        body=prior_gates((td/'guest.stdout').read_bytes(),(td/'guest.stderr').read_bytes(),g,b'READY exact guest caps\n');assert body==b'PASS rows=57 native_calls=57 full_loaded_text_equal=1 ABI=1\n' and row['actual_target_calls']==57;target+=57
        identities.append({'name':name,'actual_object_sha256':sha(obj),'actual_text_sha256':sha(text),'actual_object_bytes':len(obj)})
    for row in v['actual_repeat_rows']:
        name=row['name'];text,c=lookup[name];obj,_=actual_object(d/name/'repeat',name,text,row);calls+=1
        assert row['actual_repeat_object_equal'] and obj==(d/name/'actual-native-serialized.o').read_bytes()
    original=chosen[0];expected_controls=controls(original[0]['name'].encode(),original[3]);assert len(expected_controls)==len(v['actual_refusals'])==20
    for (name,packet_bytes,cap,ws),row in zip(expected_controls,v['actual_refusals']):
        assert row['control']==name and row['actual_no_write'] and row['actual_status']==REFUSAL and row['output_cap']==cap and row['workspace_cap']==ws
        b,w=helper(d/('refusal-'+name),packet_bytes,row);assert b==b'\xa5'*cap and w==b'\x5a'*ws;calls+=1
    assert calls==v['actual_native_serializer_total_calls']==52 and target==v['actual_target_calls']==1653 and len(identities)==29
    report={'actual_parent_source_graphs_replayed':1122,'actual_native_serializer_calls_readback':52,'actual_main_objects_readback':29,'actual_repeat_equal_readback':3,'actual_raw_no_write_readback':20,'actual_complete_object_stock_byte_equality_readback':29,'actual_target_ABI_rows_readback':1653,'actual_exact_gate_receipts_readback':81,'actual_native_serialized_object_identities':identities,'actual_summary_sha256':sha(raw),'new_target_execution':False,'single_export_no_reloc_only':True,'physical_execution':False,'production':False}
    a.output.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps({k:z for k,z in report.items() if k!='actual_native_serialized_object_identities'},sort_keys=True))
if __name__=='__main__':main()
