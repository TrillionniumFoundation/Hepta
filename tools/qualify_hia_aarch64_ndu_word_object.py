"""Object-only qualification of the exact independently published split NDU Core.

The two input files must be retrieved at the immutable commit below. No network,
external code generator, execution or target substitution is performed here.
"""
from __future__ import annotations
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[1]
if __package__ in {None,""}:
    sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_aarch64_direct import (
    emit_program_aarch64_direct, compile_program_aarch64_direct, IMPORTS,
    MAX_TEXT_BYTES, MAX_ARTIFACT_BYTES, MAX_FRAME_BYTES)
from tests.test_hia_aarch64_word_memory import elf_rows,inspect_word_windows,b_target

SOURCE_COMMIT="f5a1a01b5960e15b9a50ad797e0135f4d2df1b77"
SOURCE_PATH="experiments/hia_ndu_q32_direct_typed_modules_20261224/q32_final_response_owner_hcl2_split.hepta"
MANIFEST_PATH="experiments/hia_ndu_q32_direct_typed_modules_20261224/literal-split-modules/selected-module-set.json"
SOURCE_SHA="fc446bd0c10bd7fdb261c35d534affe13007070a6ab788a4453927e18267e38a"
CORE_SHA="665c77e6f826bf527bac1f948f927e4b9662dc08ba24cd63acc7433bc1c38c1b"
MANIFEST_SHA="607d787bd31222b2827078e6a5f89522d339be90d9837d9a1745b548be406394"
EXPORTS=(("final_response_owner_128k",1<<20),("final_response_owner_1m",1<<20))


def digest(b):
    return sha256(b).hexdigest()


def qualify(source,manifest,out):
    raw,wire=source.read_bytes(),manifest.read_bytes()
    assert digest(raw)==SOURCE_SHA and digest(wire)==MANIFEST_SHA
    old=json.loads(wire)
    assert (old["source_sha256"],old["core_sha256"],old["target"])==(
        SOURCE_SHA,CORE_SHA,"x86_64-unknown-linux-gnu")
    assert tuple(tuple(r) for r in old["public"])==EXPORTS
    p=assemble_program(raw)
    assert p.sha256==CORE_SHA
    functions=p.as_dict()["functions"]
    counts=(len(functions),sum(len(f["blocks"]) for f in functions),
        sum(len(b["ops"]) for f in functions for b in f["blocks"]))
    assert counts==(201,2084,11323)
    assert max(len(f["blocks"]) for f in functions)==167
    image=emit_program_aarch64_direct(p,foreign_buffer_exports=EXPORTS)
    out.mkdir(exist_ok=False)
    obj=out/"ndu.aarch64-linux.o"
    receipt=compile_program_aarch64_direct(image,program=p,output=obj.resolve())
    actual=obj.read_bytes()
    assert actual==image.object_bytes and receipt["artifact_sha256"]==digest(actual)
    text,all_functions,calls=elf_rows(actual)
    assert text==image.text_bytes
    words=inspect_word_windows(actual,p)
    assert words=={"buffer.load.u64.le":319,"buffer.store.u64.le":250,"buffer.store.u64.be":69}
    assert {k for k,(off,size,global_) in all_functions.items() if global_}==set(image.exports)
    assert sum(not global_ for off,size,global_ in all_functions.values())==201
    assert set(k for k,_ in EXPORTS)<=set(image.exports)
    external=Counter(t for t in calls.values() if t not in all_functions)
    assert set(external)<=IMPORTS
    spans=sorted((off,off+size) for off,size,_ in all_functions.values())
    assert spans[0][0]==0 and spans[-1][1]==len(text)
    assert all(a[1]==b[0] for a,b in zip(spans,spans[1:]))
    branches=0;conditionals=0;actual_calls=set()
    for name,(start,size,_) in all_functions.items():
        for rel,w in enumerate(struct.unpack_from("<"+"I"*(size//4),text,start)):
            addr=start+rel*4
            if w>>26==5:
                assert start<=b_target(w,addr)<start+size
                branches+=1
            elif w>>26==37:
                assert addr in calls
                actual_calls.add(addr)
            elif w&0xff000010==0x54000000:
                imm=(w>>5)&0x7ffff
                imm=imm-(1<<19) if imm&(1<<18) else imm
                assert start<=addr+imm*4<start+size
                conditionals+=1
    assert actual_calls==set(calls)
    assert not receipt["claims"]["native_execution_qualified"]
    row={"schema":"hepta.audit.linux-aarch64-ndu-v9-word-object.v1",
         "source_commit":SOURCE_COMMIT,"source_path":SOURCE_PATH,"source_sha256":SOURCE_SHA,
         "source_git_blob":"c6007907947030532055f73aa59f85a125082238",
         "original_x64_manifest_path":MANIFEST_PATH,"original_x64_manifest_sha256":MANIFEST_SHA,
         "original_x64_manifest_git_blob":"e3e54b57297ae451aee6c6a771d10c3e888e51a2",
         "core_sha256":p.sha256,"core_counts":dict(zip(("functions","blocks","ops"),counts)),
         "max_blocks_per_function":max(len(f["blocks"]) for f in functions),
         "target":image.target,"profile":image.profile,"artifact_bytes":len(actual),
         "artifact_sha256":digest(actual),"machine_text_bytes":len(text),
         "machine_text_sha256":digest(text),"implementation_sha256":image.implementation_sha256,
         "max_frame_bytes":max(n for _,n in image.function_frames),
         "retained_limits":{"frame_bytes":MAX_FRAME_BYTES,"text_bytes":MAX_TEXT_BYTES,
                            "artifact_bytes":MAX_ARTIFACT_BYTES},
         "selected_borrowed_exports":EXPORTS,"all_public_exports":image.exports,
         "actual_defined_function_spans":len(all_functions),"actual_word_windows":dict(words),
         "actual_call26":len(calls),"internal_call26":len(calls)-sum(external.values()),
         "external_call26":dict(external),"in_function_b26":branches,"in_function_b_cond":conditionals,
         "independent_checks":{"full_text_span_partition":True,"all_word_window_operands":True,
           "all_word_guard_targets":True,"all_encoded_branch_targets_in_function":True,
           "all_call26_relocations_bound":True,"exact_object_publish_reverification":True},
         "native_execution_qualified":False,"linked_image_qualified":False,
         "android_or_macos_qualified":False,"whole_program_isa_refinement":False,
         "production_activated":False,"authority":"DENY_ALL"}
    (out/"report.json").write_text(json.dumps(row,indent=2,sort_keys=True)+"\n")
    return row


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--original-x64-manifest",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    a=parser.parse_args()
    print(json.dumps(qualify(a.source,a.original_x64_manifest,a.output),sort_keys=True))


if __name__=="__main__":
    main()
