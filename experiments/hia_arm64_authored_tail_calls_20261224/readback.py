"""Read persisted exact native old/new target objects, proof and original capped receipts."""
import argparse,hashlib,json,struct
from pathlib import Path
from profile import admit,fixtures
from prove import prove
from generate_actual import prior_proof
from tools.qualify_hia_android_arm64_scalar import elf_function,validate_android_observer
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
from hepta.hia_program import execute_program
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('generated',type=Path);p.add_argument('executed',type=Path);p.add_argument('output',type=Path);a=p.parse_args();g=a.generated;x=a.executed;s=json.loads((g/'summary.json').read_bytes());r=json.loads((x/'summary.json').read_bytes());assert sha((g/'summary.json').read_bytes())==r['actual_generation_summary_sha256'] and sha((g/'negative.json').read_bytes())==r['actual_negative_summary_sha256'];calls=0
    def call(d,row):
        nonlocal calls
        raw=(d/'guest.stdout').read_bytes();prefix=b'ORIGINAL_RESOURCE_GATES_READY\n';assert raw.startswith(prefix);q=json.loads(raw[len(prefix):]);gate=json.loads((d/'gate.json').read_bytes());assert sha(raw)==row['stdout_sha256']==gate['stdout_sha256'] and gate['actual_exit']==0 and gate['released'] and gate['actual_guest_ready'] and len(gate['actual_host_limits'])==6 and all(k['exact'] for k in gate['actual_host_limits'].values()) and (d/'guest.stderr').read_bytes()==b'' and q['core_u32']==row['status'] and q['abi_status']==0 and q['actual_abi_guards'] and q['source_unchanged'] and q['loaded_hia_glibc_before_after'] and q['actual_original_numeric_process_bounds']
        raw=(d/'input.bin').read_bytes();b=(d/'output.bin').read_bytes();w=(d/'workspace.bin').read_bytes();assert (sha(raw),sha(b),sha(w))==(row['input_sha256'],row['output_sha256'],row['workspace_sha256']);calls+=1;return raw,b,w
    image=(x/'observer.elf').read_bytes();assert sha(image)==r['actual_linked_elf_sha256']=='79307880bd891eea4606b72fba0dc749f04a4e61372102fbf420c54a0e7465b1';texts=[];counts={'old':0,'tail':0};work=fixtures()
    for f,row in zip(work,s['actual_rows']):
        n=f['name'];d=g/n;core,wire=admit(f['document']);assert core.sha256==row['core_sha256'] and core.canonical_bytes==(d/'core.json').read_bytes();raw,b,w=call(d/'source-packet',row['actual_source_packet']);assert raw==core.canonical_bytes and b[:len(wire)]==wire==(d/'actual.packet').read_bytes()
        for role in ('old','tail'):
            v=row['outputs'][role];raw,b,w=call(d/role,v['actual_lowerer']);assert raw==wire;size,frame=struct.unpack_from('<2Q',b);assert size==v['actual_text_bytes'] and frame==v['actual_frame']==(0 if role=='tail' else 48) and w==struct.pack('<Q',size+16);text=b[16:16+size];assert b[16+size:]==b'\xa5'*(2480-size-16) and text==(d/(role+'.text')).read_bytes() and sha(text)==v['actual_text_sha256'];proof=prove(f['document'],text) if role=='tail' else prior_proof(f['document'],text);assert proof==v['actual_proof'];counts[role]+=proof['all_input_UNSAT']
            raw,b,w=call(d/(role+'-container'),v['actual_container']);assert raw[64+len(n):]==text;extent=struct.unpack_from('<Q',b)[0];obj=b[8:8+extent];assert extent==v['actual_object_bytes'] and w==struct.pack('<Q',8+extent) and b[extent+8:]==b'\xa5'*(4104-8-extent) and obj==(d/(role+'.o')).read_bytes() and sha(obj)==v['actual_object_sha256'];e=Elf(obj,1);assert len(e.defs)==1 and [z[1] for z in e.sections]==[0,1,4,2,3,3,1] and e.by_name['.rela.text'][1][5:10]==(0,3,1,8,24) and e.relocs('.rela.text',e.symbols)=={} and elf_function(obj,n,size)==text
            if role=='tail':assert obj==(x/(n+'.o')).read_bytes() and elf_function(image,n,size,executable=True)==text;texts.append(text)
        for v in f['cases']:
            q=execute_program(core,n,v['arguments'],max_steps=4096);assert q['status']=='returned' and q['values']==[v['expected']]
    for row in s['actual_refusals']:
        _,b,w=call(g/('refuse-'+row['name']),row);assert row['status']==0xfffffffd and b==b'\xa5'*2480 and w==b'\x5a'*8
    assert calls==20 and counts=={'old':79,'tail':79};raw=(x/'guest.stdout').read_bytes();prefix=b'ORIGINAL_RESOURCE_GATES_READY\n';gate=json.loads((x/'gate.json').read_bytes());assert raw.startswith(prefix) and sha(raw)==gate['stdout_sha256']==r['actual_gate']['stdout_sha256'] and gate['actual_exit']==0 and gate['released'] and gate['actual_guest_ready'] and len(gate['actual_host_limits'])==6 and all(z['exact'] for z in gate['actual_host_limits'].values()) and (x/'guest.stderr').read_bytes()==b'';obs=validate_android_observer(raw[len(prefix):].decode(),work,texts);assert obs['cases']==432 and obs['programs']==2 and obs['actual_loaded_bytes_equal_before_after'];data={'actual_helpers_readback':calls,'actual_no_write_readback':10,'actual_direct_proof_UNSAT_readback':counts,'actual_new_target_calls_readback':432,'actual_whole_RX_ranges_readback':4,'actual_new_target_elf_sha256':sha(image),'actual_new_target_stdout_sha256':sha(raw),'actual_generation_summary_sha256':sha((g/'summary.json').read_bytes()),'actual_execution_summary_sha256':sha((x/'summary.json').read_bytes()),'physical_arm64':False,'production':False};a.output.write_text(json.dumps(data,indent=2,sort_keys=True)+'\n');print(json.dumps(data,sort_keys=True))
if __name__=='__main__':main()
