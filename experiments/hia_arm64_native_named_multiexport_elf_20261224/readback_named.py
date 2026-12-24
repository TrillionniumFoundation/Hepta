"""Independent persisted readback; no new native calls."""
from pathlib import Path
import argparse,json,struct
from run_named import (sha,prior_gates,READY,REFUSAL,wire,controls,fixture,groups,select_source,exact_object,geometry_proof,exact_link,HEAD,TREE,PARENT_PINS,PIN_PRIOR)
from experiments.hia_arm64_host_scalar_codegen_20261224 import audit_link
def helper(folder,expected_input,record):
    body=(folder/'input.bin').read_bytes();b=(folder/'output.bin').read_bytes();w=(folder/'workspace.bin').read_bytes();assert body==expected_input and len(b)==record['output_cap'] and len(w)==record['workspace_cap']
    assert (sha(body),sha(b),sha(w))==(record['input_sha256'],record['output_sha256'],record['workspace_sha256'])
    g=json.loads((folder/'gate.json').read_bytes());assert g==record['actual_gate']
    stdout=prior_gates((folder/'guest.stdout').read_bytes(),(folder/'guest.stderr').read_bytes(),g,READY);q=json.loads(stdout)
    assert q['core_u32']==record['actual_status'] and q['abi_status']==0 and q['actual_abi_guards'] and q['source_unchanged'] and q['loaded_hia_glibc_before_after'] and q['actual_original_numeric_process_bounds'] and record['actual_original_helper_abi_and_loaded_text']
    return b,w

def main():
    p=argparse.ArgumentParser()
    for k in ('actual','build','output'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();d=a.actual;h=a.build;raw=(d/'summary.json').read_bytes();v=json.loads(raw)
    assert (v['parent_commit'],v['parent_tree'],v['parent_evidence_pins'])==(HEAD,TREE,PARENT_PINS)
    assert all(sha((d/k).read_bytes())==z for k,z in PIN_PRIOR.items())
    obj=(h/'lowerer.o').read_bytes();dso=(h/'lowerer.so').read_bytes();assert sha(obj)==v['actual_helper_pins']['object'] and sha(dso)==v['actual_helper_pins']['container']
    audit_link.INVENTORIES['native_named_multiexport_elf']=(10,67,9);assert audit_link.audit(obj,dso,'native_named_multiexport_elf')==v['build']['actual_independent_link_audit']
    rows,cases=select_source();assert geometry_proof()==v['actual_geometry_queries'];selected=groups(rows,cases);assert len(selected)==len(v['actual_rows'])==45
    calls=target=exports=0;ids=[];lookup={}
    def read_object(folder,name,digit,al,part,r):
        body=wire(digit,al,part);b,w=helper(folder,body,r);size=struct.unpack_from('<Q',b)[0]
        assert r['actual_status']==0 and 0<size<=4096 and w==struct.pack('<Q',size+8) and b[size+8:]==b'\xa5'*(4104-size-8)
        o=b[8:size+8];m=exact_object(o,al,part);return o,m
    for (name,digit,al,part),row in zip(selected,v['actual_rows']):
        folder=d/name;lookup[name]=(digit,al,part);assert row['name']==name and row['group_family']==digit
        assert row['actual_parent_rows']==[{'name':c['name'],'export_name':c['export_name'],'core_sha256':c['core_sha256'],'actual_guest_text_sha256':sha(t),'prior_module_start':start,'prior_module_object_sha256':parent_obj,'query_sha256':c['query_sha256']} for c,rs,t,start,parent_obj in part]
        obj,receipt=read_object(folder/'serialize',name,digit,al,part,row['actual_serializer']);calls+=1;assert receipt==row['actual_object'] and obj==(folder/'actual-native-serialized.o').read_bytes()
        f=fixture(part);assert f==(folder/'fixture.bin').read_bytes() and sha(f)==row['fixture_sha256']
        link=json.loads((folder/'link.json').read_bytes());assert link==row['actual_link'] and link['relocations']==0 and link['all_exact_function_spans']==len(part)
        e,x=exact_link(obj,(folder/'observer.elf').read_bytes(),link,part[0][0]['export_name']);assert all(e.body(c['export_name'])==x.body(c['export_name'])==t for c,rs,t,*_ in part)
        td=folder/'target';g=json.loads((td/'gate.json').read_bytes());assert g==row['actual_target_gate'];cnt=57*len(part)
        assert prior_gates((td/'guest.stdout').read_bytes(),(td/'guest.stderr').read_bytes(),g,b'READY exact guest caps\n')==f'PASS rows={cnt} native_calls={cnt} full_loaded_text_equal=1 ABI=1\n'.encode() and row['actual_target_calls']==cnt
        target+=cnt;exports+=len(part);ids.append({'name':name,'object_sha256':sha(obj),'text_sha256':receipt['text_sha256'],'export_count':len(part)})
    assert len(v['actual_repeats'])==3
    for row in v['actual_repeats']:
        name=row['name'];digit,al,part=lookup[name];obj,_=read_object(d/name/'repeat',name,digit,al,part,row);assert obj==(d/name/'actual-native-serialized.o').read_bytes();calls+=1
    expected=controls();assert len(expected)==len(v['actual_refusals'])==32
    for (name,payload,cap,ws),row in zip(expected,v['actual_refusals']):
        assert row['control']==name and row['actual_no_write'] and row['actual_status']==REFUSAL and row['output_cap']==cap and row['workspace_cap']==ws
        b,w=helper(d/('refusal-'+name),payload,row);assert b==b'\xa5'*cap and w==b'\x5a'*ws;calls+=1
    assert calls==v['actual_total_native_serializer_calls']==80 and target==v['actual_target_calls']==15903 and exports==v['actual_export_occurrences']==279
    r={'actual_parent_graphs_replayed':1122,'actual_geometry_queries_readback':len(v['actual_geometry_queries']),'actual_objects_readback':45,'actual_export_occurrences_readback':exports,'actual_native_serializer_calls_readback':calls,'actual_target_ABI_calls_readback':target,'actual_exact_gate_receipts_readback':calls+45,'actual_object_identities':ids,'actual_summary_sha256':sha(raw),'new_target_execution':False,'physical_execution':False,'production':False}
    a.output.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print({k:x for k,x in r.items() if k!='actual_object_identities'})
if __name__=='__main__':main()
