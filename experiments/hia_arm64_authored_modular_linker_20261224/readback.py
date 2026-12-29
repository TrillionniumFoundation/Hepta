"""Persisted original pair, actual native relocation, final loaded body and gate readback."""
import argparse,json,struct
from pathlib import Path
from execute import prove,fixtures,admit
from validate import bind
from run_actual import EXPECTED,frame,sha
from tools.qualify_hia_android_arm64_scalar import elf_function,validate_android_observer
HERE=Path(__file__).resolve().parent

def observed(d,r):
    raw=(d/'guest.stdout').read_bytes();g=json.loads((d/'gate.json').read_bytes());x=json.loads(raw.splitlines()[1]);assert raw.startswith(b'ORIGINAL_RESOURCE_GATES_READY\n') and g['actual_guest_ready'] and g['released'] and g['actual_exit']==0 and not (d/'guest.stderr').read_bytes() and len(g['actual_host_limits'])==6 and all(v['exact'] for v in g['actual_host_limits'].values())
    assert sha(raw)==g['stdout_sha256']==r['actual_stdout_sha256'] and x['core_u32']==r['actual_status'] and x['abi_status']==0 and x['actual_abi_guards'] and x['loaded_hia_glibc_before_after'] and x['source_unchanged'] and x['actual_original_numeric_process_bounds']
    b=tuple((d/k).read_bytes() for k in ('input.bin','output.bin','workspace.bin'));assert tuple(map(sha,b))==tuple(r[k] for k in ('input_sha256','actual_output_sha256','actual_workspace_sha256'));return b

def main():
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('linked',type=Path);p.add_argument('prior',type=Path);p.add_argument('report',type=Path);a=p.parse_args();g=json.loads((a.actual/'summary.json').read_bytes());x=json.loads((a.linked/'summary.json').read_bytes());q=json.loads((a.linked/'proof.json').read_bytes());image=(a.linked/'observer.elf').read_bytes();prior=a.prior.read_bytes();assert sha(image)==x['actual_linked_elf_sha256'] and sha(prior)==x['actual_prior_independent_GNU_final_sha256'];assert sha((a.actual/'summary.json').read_bytes())==x['source_generation_summary_sha256'] and sha((a.linked/'proof.json').read_bytes())==x['actual_linked_proof_sha256']
    source=HERE.parent/'hia_arm64_authored_modular_pure_20261224/evidence/actual-generated';objs={n:(source/(n+'.o')).read_bytes() for n in EXPECTED};assert {n:sha(v) for n,v in objs.items()}==EXPECTED
    work=[];texts=[];proof=[];n=0
    for f,r in zip(fixtures(),g['actual_rows']):
        root,callee=[c['name'] for c in f['cases']];raw,b,w=observed(a.actual/root,r);assert raw==frame(objs[root],objs[callee]);size=struct.unpack_from('<Q',b)[0];obj=b[8:8+size];assert w==struct.pack('<Q',size+8) and b[8+size:]==b'\xa5'*(4104-size-8) and obj==(a.actual/(root+'.o')).read_bytes()==(a.linked/(root+'.o')).read_bytes();t,receipt=bind(obj,objs[root],objs[callee],root,callee,r['actual_CALL26_site']);assert all(r[k]==v for k,v in receipt.items()) and receipt in x['actual_native_resolved_objects'];assert t==[elf_function(image,k,288,executable=True) for k in (root,callee)]==[elf_function(prior,k,288,executable=True) for k in (root,callee)];core,_=admit(f['workspace']);proof.append(prove(core.as_dict(),b''.join(t)));work+=f['cases'];texts+=t;n+=1
    for r in g['actual_refusals']:
        raw,b,w=observed(a.actual/('refuse-'+r['name']),r);assert r['actual_status']==0xfffffffd and b==b'\xa5'*4104 and w==b'\x5a'*8;n+=1
    assert n==22 and proof==q['actual_proof_rows'] and sum(len(r['function_results']) for r in proof)==4
    raw=(a.linked/'guest.stdout').read_bytes();gate=json.loads((a.linked/'gate.json').read_bytes());assert sha(raw)==gate['stdout_sha256'] and gate==x['actual_gate'] and gate['actual_exit']==0 and not (a.linked/'guest.stderr').read_bytes();y=validate_android_observer(raw.split(b'\n',1)[1].decode(),work,texts);assert y.pop('android_integer_abi_observed');y['linux_aarch64_integer_abi_observed']=True;assert y==x['actual_observation'] and y['cases']==196
    receipt={'actual_original_objects_readback':4,'actual_native_resolved_pairs_readback':2,'actual_native_helper_calls_readback':n,'actual_no_write_refusals':20,'actual_resolved_CALL26_readback':2,'actual_prior_independent_GNU_resolved_complete_text_bytes':1152,'actual_nonrelocation_body_bytes_readback':1144,'all_input_unsat_rechecked':4,'actual_target_calls_readback':196,'actual_complete_RX_ranges_readback':8,'actual_linked_elf_sha256':sha(image),'actual_target_stdout_sha256':sha(raw),'physical_arm64':False,'production':False};a.report.write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n');print(json.dumps(receipt,sort_keys=True))
if __name__=='__main__':main()
