"""Read only the persisted completed prefix and first unreleased QEMU gate."""
from pathlib import Path
import argparse,json,struct
from run_named import (sha,prior_gates,READY,wire,fixture,groups,select_source,exact_object,geometry_proof,HEAD,TREE,PARENT_PINS,PIN_PRIOR)
from experiments.hia_arm64_host_scalar_codegen_20261224 import audit_link
def main():
    p=argparse.ArgumentParser()
    for k in ('actual','build','output'):p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();d=a.actual;b=a.build
    assert all(sha((d/k).read_bytes())==h for k,h in PIN_PRIOR.items())
    audit_link.INVENTORIES['native_named_multiexport_elf']=(10,67,9)
    build=json.loads((b/'build.json').read_bytes());assert audit_link.audit((b/'lowerer.o').read_bytes(),(b/'lowerer.so').read_bytes(),'native_named_multiexport_elf')==build['actual_independent_link_audit']
    rows,cases=select_source();proof=geometry_proof();selected=groups(rows,cases)
    result=[]
    for name,fam,al,part in selected[:30]:
        f=d/name;s=f/'serialize';i=(s/'input.bin').read_bytes();o=(s/'output.bin').read_bytes();w=(s/'workspace.bin').read_bytes()
        assert i==wire(fam,al,part) and len(o)==4104 and len(w)==8
        g=json.loads((s/'gate.json').read_bytes());q=json.loads(prior_gates((s/'guest.stdout').read_bytes(),(s/'guest.stderr').read_bytes(),g,READY))
        assert q['core_u32']==0 and q['abi_status']==0 and q['actual_abi_guards'] and q['source_unchanged'] and q['loaded_hia_glibc_before_after'] and q['actual_original_numeric_process_bounds']
        size=struct.unpack_from('<Q',o)[0];assert 0<size<=4096 and w==struct.pack('<Q',size+8) and o[size+8:]==b'\xa5'*(4104-size-8)
        obj=o[8:8+size];m=exact_object(obj,al,part);assert obj==(f/'actual-native-serialized.o').read_bytes() and fixture(part)==(f/'fixture.bin').read_bytes()
        result.append({'name':name,'family':fam,'source_exports':[{'source':c['name'],'export_name':c['export_name'],'core_sha256':c['core_sha256'],'actual_guest_words_sha256':sha(t),'query_sha256':c['query_sha256'],'prior_module_object_sha256':old} for c,rr,t,start,old in part],'wire_sha256':sha(i),'output_sha256':sha(o),'workspace_sha256':sha(w),'actual_object':m,'actual_guest_gate':g})
    name,fam,al,part=selected[30];assert name=='g2-n1-a16';folder=d/name/'serialize'
    assert (folder/'input.bin').read_bytes()==wire(fam,al,part);gt=json.loads((folder/'gate.json').read_bytes());er=(folder/'guest.stderr').read_bytes();so=(folder/'guest.stdout').read_bytes()
    assert gt=={'actual_exit':1,'actual_guest_ready':False,'actual_host_limits':None,'released':False,'stderr_sha256':sha(er),'stdout_sha256':sha(so)} and so==b'' and er==b'qemu-aarch64: allocate 134217728 bytes for jit buffer: Cannot allocate memory\n'
    assert not (folder/'output.bin').exists() and not(folder/'workspace.bin').exists() and not list(d.rglob('observer.elf')) and not list(d.rglob('target')) and len(list(d.glob('g*')))==31
    v={'schema':'hepta.audit.hia-arm64-native-named-multiexport-elf.partial.v1','parent_source_commit':HEAD,'parent_source_tree':TREE,'parent_evidence_pins':PARENT_PINS,'build':build,'actual_all_parent_source_graph_proofs_replayed':len(rows),'actual_geometry_queries':proof,'actual_successful_native_serialized_objects':len(result),'actual_export_occurrences':sum(len(x['source_exports']) for x in result),'actual_native_serialized_object_rows':result,'actual_first_unreleased_process':{'name':name,'wire_sha256':sha((folder/'input.bin').read_bytes()),'actual_gate':gt,'actual_stderr':er.decode(),'native_call_or_output':False},'actual_successful_guest_helper_invocations':30,'actual_target_ABI_calls':0,'actual_repeats':0,'actual_negative_controls':0,'untested_remaining_positive_objects':14,'original_resource_gate_relaxed':False,'new_target_execution':False,'physical_execution':False,'production':False}
    a.output.write_text(json.dumps(v,indent=2,sort_keys=True)+'\n');print({k:x for k,x in v.items() if type(x) in (int,bool)})
if __name__=='__main__':main()
