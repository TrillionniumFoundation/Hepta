"""Independent actual receipt readback; do not launch any target."""
import argparse,json,struct
from pathlib import Path
from run_internal import sha,gates,READY,REFUSAL,PINS,HELPERS,PIN_PRIOR,prior,geometry,candidates,controls,wire,fixture,exact_object,exact_link,prove,audit_link
def helper(folder,input_bytes,r):
    i=(folder/'input.bin').read_bytes();b=(folder/'output.bin').read_bytes();w=(folder/'workspace.bin').read_bytes()
    assert i==input_bytes and len(b)==r['output_cap'] and len(w)==r['workspace_cap'] and (sha(i),sha(b),sha(w))==(r['input_sha256'],r['output_sha256'],r['workspace_sha256'])
    g=json.loads((folder/'gate.json').read_bytes());assert g==r['actual_gate'];q=json.loads(gates((folder/'guest.stdout').read_bytes(),(folder/'guest.stderr').read_bytes(),g,READY))
    assert q['core_u32']==r['status'] and q['abi_status']==0 and q['actual_abi_guards'] and q['source_unchanged'] and q['loaded_hia_glibc_before_after'] and q['actual_original_numeric_process_bounds']
    return b,w
def main():
    p=argparse.ArgumentParser()
    for k in ('actual','build','parent-actual','parent-linked','output'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();out=a.actual;h=a.build;raw=(out/'summary.json').read_bytes();v=json.loads(raw)
    assert v['exact_prior_evidence_pins']==PINS and v['actual_helper_pins']==HELPERS and all(sha((out/k).read_bytes())==h for k,h in PIN_PRIOR.items())
    obj=(h/'lowerer.o').read_bytes();dso=(h/'lowerer.so').read_bytes();assert sha(obj)==HELPERS['object'] and sha(dso)==HELPERS['container']
    audit_link.INVENTORIES['native_internal_reloc_elf']=(12,70,11);assert audit_link.audit(obj,dso,'native_internal_reloc_elf')==v['build']['actual_independent_link_audit']
    rows=prior(a.parent_actual,a.parent_linked);assert geometry()==v['new_geometry_proof'];chosen=candidates(rows);assert len(chosen)==len(v['actual_rows'])==8
    native=target=proofs=0;ids=[]
    for (name,r,pub,al),rec in zip(chosen,v['actual_rows']):
        folder=out/name;assert rec['name']==name and rec['actual_parent_source_sha256']==r['source_sha256'] and rec['actual_parent_object_shas']==r['parent_objects']
        b,w=helper(folder/'serialize',wire(r,pub,al),rec['serializer']);assert rec['serializer']['status']==0
        n=struct.unpack_from('<Q',b)[0];assert 0<n<=4096 and w==struct.pack('<Q',n+8) and b[n+8:]==b'\xa5'*(4104-n-8);obj=b[8:8+n];assert obj==(folder/'actual-native-serialized.o').read_bytes() and exact_object(obj,r,pub,al)==rec['actual_object'];native+=1
        f,_,count=fixture(r,pub);assert f==(folder/'fixture.bin').read_bytes() and sha(f)==rec['fixture_sha256']
        l=json.loads((folder/'link.json').read_bytes());assert l==rec['actual_link'] and l['relocations']==1 and l['internal_CALL26']==1 and l['all_exact_function_spans']==2
        u,x=exact_link(obj,(folder/'observer.elf').read_bytes(),l,r['root']);lt=[x.body(r['root']),x.body(r['callee'])];assert lt==r['parent_linked_texts']
        pp=prove(r['source'],b''.join(lt));assert pp==r['parent_proof']==rec['actual_linked_source_proof'];proofs+=len(pp['function_results'])
        td=folder/'target';g=json.loads((td/'gate.json').read_bytes());assert g==rec['actual_target_gate'];assert gates((td/'guest.stdout').read_bytes(),(td/'guest.stderr').read_bytes(),g,b'READY exact guest caps\n')==f'PASS rows={count} native_calls={count} full_loaded_text_equal=1 ABI=1\n'.encode() and rec['actual_target_calls']==count;target+=count;ids.append(rec['actual_object'])
    expected=controls(rows[0]);assert len(expected)==len(v['actual_refusals'])==20
    for (name,i,cap,ws),rec in zip(expected,v['actual_refusals']):
        assert rec['control']==name and rec['status']==REFUSAL and rec['actual_no_write'] and rec['output_cap']==cap and rec['workspace_cap']==ws
        b,w=helper(out/('refusal-'+name),i,rec);assert b==b'\xa5'*cap and w==b'\x5a'*ws;native+=1
    assert native==v['actual_native_serializer_calls']==28 and target==v['actual_target_ABI_calls']==588 and proofs==v['actual_target_linked_source_proof_count']==16
    r={'actual_native_objects_readback':8,'actual_native_serializer_calls_readback':native,'actual_target_ABI_calls_readback':target,'actual_new_target_linked_source_proofs_readback':proofs,'actual_exact_gate_receipts_readback':36,'actual_atomic_refusals_readback':20,'actual_summary_sha256':sha(raw),'objects':ids,'new_target_execution':False,'physical_execution':False,'production':False}
    a.output.write_text(json.dumps(r,sort_keys=True,indent=2)+'\n');print({k:x for k,x in r.items() if k!='objects'})
if __name__=='__main__':main()
