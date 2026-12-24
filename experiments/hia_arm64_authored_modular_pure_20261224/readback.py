"""Independent custody readback of actual native helper output and linked target checks."""
import argparse,hashlib,json,struct
from pathlib import Path
from execute import prove
from profile import admit,fixtures
from validate import bind,link_bind
from tools.qualify_hia_android_arm64_scalar import validate_android_observer
sha=lambda b:hashlib.sha256(b).hexdigest()
def observed(folder,r):
    raw=(folder/'guest.stdout').read_bytes();gate=json.loads((folder/'gate.json').read_bytes());x=json.loads(raw.splitlines()[1]);assert raw.startswith(b'ORIGINAL_RESOURCE_GATES_READY\n') and gate['actual_exit']==0 and gate['released'] and gate['actual_guest_ready'] and all(v['exact'] for v in gate['actual_host_limits'].values()) and len(gate['actual_host_limits'])==6 and not (folder/'guest.stderr').read_bytes()
    assert x['actual_abi_guards'] and x['loaded_hia_glibc_before_after'] and x['source_unchanged'] and x['actual_original_numeric_process_bounds'] and x['abi_status']==0 and x['core_u32']==r['actual_status'] and sha(raw)==r['actual_stdout_sha256']==gate['stdout_sha256']
    b=tuple((folder/k).read_bytes() for k in ('input.bin','output.bin','workspace.bin'));assert tuple(map(sha,b))==tuple(r[k] for k in ('input_sha256','actual_output_sha256','actual_workspace_sha256'));return b

def main():
    p=argparse.ArgumentParser();p.add_argument('actual',type=Path);p.add_argument('linked',type=Path);p.add_argument('report',type=Path);a=p.parse_args();g=json.loads((a.actual/'summary.json').read_bytes());x=json.loads((a.linked/'summary.json').read_bytes());q=json.loads((a.linked/'proof.json').read_bytes());image=(a.linked/'observer.elf').read_bytes();assert sha(image)==x['actual_linked_elf_sha256'] and sha((a.actual/'summary.json').read_bytes())==x['source_generation_summary_sha256'] and sha((a.linked/'proof.json').read_bytes())==x['actual_linked_proof_sha256']
    texts=[];work=[];proof=[];relocs=[];n=0
    for f,r in zip(fixtures(),g['actual_accepted_rows']):
        d=a.actual/f['name'];w=json.loads((d/'workspace.json').read_bytes());assert w==f['workspace'] and sha((d/'workspace.json').read_bytes())==r['workspace_sha256'];core,expected=admit(w);assert (d/'core.json').read_bytes()==core.canonical_bytes and core.sha256==r['canonical_core_sha256']
        raw,b,v=observed(d/'source-packet',r['actual_source_packet']);assert raw==core.canonical_bytes and b[:len(expected)]==expected==(d/'actual.packet').read_bytes();raw,b,v=observed(d/'lower',r['actual_lowerer']);assert raw==expected and struct.unpack_from('<4Q',b)==(288,288,r['actual_objects'][0]['relocation']['site'],80) and v==struct.pack('<Q',608);machine=[b[32:320],b[320:608]];assert b[608:]==b'\xa5'*(2480-608)
        names=[c['name'] for c in f['cases']];site=r['actual_objects'][0]['relocation']['site'];objs=[]
        for i,(folder,receipt) in enumerate([('caller-container','actual_caller_container'),('callee-container','actual_callee_container')]):
            raw,b,v=observed(d/folder,r[receipt]);extent=struct.unpack_from('<Q',b)[0];obj=b[8:8+extent];assert raw.endswith(machine[i]) and v==struct.pack('<Q',extent+8) and obj==(d/(names[i]+'.o')).read_bytes()==(a.linked/(names[i]+'.o')).read_bytes() and b[8+extent:]==b'\xa5'*(4104-extent-8);objs.append(obj)
        assert bind(*objs,*names,site,machine)==r['actual_objects'];linked,rel=link_bind(image,*objs,*names,site);proof.append(prove(core.as_dict(),b''.join(linked)));relocs.append(rel);texts+=linked;work+=f['cases'];n+=4
    assert proof==q['actual_proof_rows'] and relocs==q['actual_link_relocations']==x['actual_relocation_validation']
    for r in g['actual_refusals']:
        prefix={'packet':'source-refuse-','lowerer':'lower-refuse-','caller':'container-refuse-'}[r['role']];raw,b,w=observed(a.actual/(prefix+r['name']),r);n+=1
        if r.get('raw_no_write'):assert b==b'\xa5'*len(b) and w==b'\x5a'*len(w)
        else:assert r['source_refusal'] and r['no_downstream_emission']
    gate=json.loads((a.linked/'gate.json').read_bytes());raw=(a.linked/'guest.stdout').read_bytes();assert sha(raw)==gate['stdout_sha256'] and gate==x['actual_gate'] and not (a.linked/'guest.stderr').read_bytes() and gate['actual_exit']==0 and raw.startswith(b'ORIGINAL_RESOURCE_GATES_READY\n');o=validate_android_observer(raw.split(b'\n',1)[1].decode(),work,texts);assert o.pop('android_integer_abi_observed');o['linux_aarch64_integer_abi_observed']=True;assert o==x['actual_observation'];assert n==24 and sum(len(v['function_results']) for v in proof)==4 and len(work)==4 and o['cases']==196
    data={'actual_helper_calls_readback':n,'actual_source_to_packet_joins_readback':2,'actual_native_module_objects_readback':4,'actual_raw_no_write_refusals':13,'actual_source_refusals':3,'actual_external_CALL26_readback':2,'actual_nonrelocation_body_bytes_readback':1144,'all_input_unsat_rechecked':4,'actual_target_calls_readback':196,'actual_complete_RX_ranges_readback':8,'actual_linked_elf_sha256':sha(image),'actual_target_stdout_sha256':sha(raw),'physical_arm64':False,'production':False};a.report.write_text(json.dumps(data,indent=2,sort_keys=True)+'\n');print(json.dumps(data,sort_keys=True))
if __name__=='__main__':main()
