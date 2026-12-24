"""Independently read persisted original capped helper and target evidence."""
import argparse,hashlib,json,struct
from pathlib import Path
from prove import fixtures,prove
from profile import admit
from hepta.hia_program import execute_program
from tools.qualify_hia_android_arm64_scalar import elf_function,validate_android_observer
from experiments.hia_android_ndu_word_object_20261224.audit_link import Elf
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('generated',type=Path);p.add_argument('executed',type=Path);p.add_argument('output',type=Path);a=p.parse_args();g=a.generated;x=a.executed;s=json.loads((g/'summary.json').read_bytes());r=json.loads((x/'summary.json').read_bytes());assert sha((g/'summary.json').read_bytes())==r['actual_generation_summary_sha256'] and sha((g/'negative.json').read_bytes())==r['actual_negative_summary_sha256']
    calls=0
    def call(d,row):
        nonlocal calls
        raw=(d/'guest.stdout').read_bytes();prefix=b'ORIGINAL_RESOURCE_GATES_READY\n';assert raw.startswith(prefix);q=json.loads(raw[len(prefix):]);gate=json.loads((d/'gate.json').read_bytes());assert sha(raw)==row['actual_stdout_sha256']==gate['stdout_sha256'] and gate['actual_exit']==0 and gate['released'] and gate['actual_guest_ready'] and len(gate['actual_host_limits'])==6 and all(k['exact'] for k in gate['actual_host_limits'].values()) and (d/'guest.stderr').read_bytes()==b'' and q['core_u32']==row['status'] and q['abi_status']==0 and q['actual_abi_guards'] and q['source_unchanged'] and q['loaded_hia_glibc_before_after'] and q['actual_original_numeric_process_bounds']
        raw=(d/'input.bin').read_bytes();out=(d/'output.bin').read_bytes();ws=(d/'workspace.bin').read_bytes();assert (sha(raw),sha(out),sha(ws))==(row['input_sha256'],row['output_sha256'],row['workspace_sha256']);calls+=1;return raw,out,ws
    texts=[];work=fixtures();image=(x/'observer.elf').read_bytes();assert sha(image)==r['actual_linked_elf_sha256']=='1c2a74e746d78831255183215b3298b7d862ccbb3d8d4500bc51de49d4411b09'
    for f,row,proof in zip(work,s['actual_rows'],s['actual_direct_proof']):
        n=f['name'];d=g/n;core,wire=admit(f['document']);assert core.sha256==row['core_sha256'] and core.canonical_bytes==(d/'core.json').read_bytes();raw,b,w=call(d/'source-packet',row['actual_source_packet']);assert raw==core.canonical_bytes and b[:len(wire)]==wire==(d/'actual.packet').read_bytes();raw,b,w=call(d/'lower',row['actual_lowerer']);assert raw==wire
        size,frame=struct.unpack_from('<2Q',b);assert size==row['actual_text_bytes'] and frame==row['actual_max_frame']==48 and w==struct.pack('<Q',size+16);text=b[16:16+size];assert text==(d/'actual.text').read_bytes() and sha(text)==row['actual_text_sha256'] and b[16+size:]==b'\xa5'*(2480-size-16) and {'fixture':n,**prove(f['document'],text)}==proof
        raw,b,w=call(d/'container',row['actual_container']);assert raw[64+len(n):]==text;extent=struct.unpack_from('<Q',b)[0];obj=b[8:8+extent];assert extent==row['actual_object_bytes'] and w==struct.pack('<Q',8+extent) and b[8+extent:]==b'\xa5'*(4104-8-extent) and obj==(d/'actual.o').read_bytes()==(x/(n+'.o')).read_bytes() and sha(obj)==row['actual_object_sha256']
        parsed=Elf(obj,1);assert len(parsed.defs)==1 and [t[1] for t in parsed.sections]==[0,1,4,2,3,3,1] and parsed.by_name['.rela.text'][1][5:10]==(0,3,1,8,24) and parsed.relocs('.rela.text',parsed.symbols)=={};assert elf_function(obj,n,size)==elf_function(image,n,size,executable=True)==text;texts.append(text)
        for case in f['cases']:
            ans=execute_program(core,n,case['arguments'],max_steps=4096);assert ans['status']=='returned' and ans['values']==[case['expected']]
    for row in s['actual_refusals']:
        _,b,w=call(g/('refuse-'+row['name']),row);assert row['status']==0xfffffffd and b==b'\xa5'*2480 and w==b'\x5a'*8
    assert calls==17 and sum(z['all_input_UNSAT'] for z in s['actual_direct_proof'])==112
    raw=(x/'guest.stdout').read_bytes();prefix=b'ORIGINAL_RESOURCE_GATES_READY\n';gate=json.loads((x/'gate.json').read_bytes());assert raw.startswith(prefix) and sha(raw)==gate['stdout_sha256']==r['actual_gate']['stdout_sha256'] and gate['actual_exit']==0 and gate['released'] and gate['actual_guest_ready'] and len(gate['actual_host_limits'])==6 and all(k['exact'] for k in gate['actual_host_limits'].values()) and (x/'guest.stderr').read_bytes()==b''
    obs=validate_android_observer(raw[len(prefix):].decode(),work,texts);assert obs['cases']==324 and obs['programs']==2 and obs['actual_loaded_bytes_equal_before_after'];out={'actual_helpers_readback':calls,'actual_no_write_readback':11,'actual_proof_UNSAT_readback':112,'actual_object_link_loaded_equal':True,'actual_target_calls_readback':324,'actual_whole_RX_ranges_readback':4,'actual_target_stdout_sha256':sha(raw),'actual_target_elf_sha256':sha(image),'actual_generation_summary_sha256':sha((g/'summary.json').read_bytes()),'actual_execution_summary_sha256':sha((x/'summary.json').read_bytes()),'physical_arm64':False,'production':False};a.output.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print(json.dumps(out,sort_keys=True))
if __name__=='__main__':main()
