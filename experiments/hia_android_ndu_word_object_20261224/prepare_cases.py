"""Original signed-source finite cases, prior published x64 receipt and actual replay.

The original prior provider binding is replayed only to check published response
bytes. The separate Android binding uses the actual new object/NDK DSO hashes;
only its provider identity is changed. Both are explicitly diagnostic.
"""
from pathlib import Path
import argparse
import ctypes
import hashlib
import importlib.util
import json
import struct
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import _sealed_native_functions
from hepta.hia_agent_buffers import PROFILE
from tools.qualify_hia_aarch64_ndu_word_object import SOURCE_SHA,CORE_SHA,MANIFEST_SHA,EXPORTS
from emit import PARAMS

ORIGINAL_RECEIPT_SHA="4b4dcc1ed9bf0c6ed0e0468aa79db5926e244ca59b42ce205fa2ed349d0dc736"
OBJECT_SHA="1e623547b6dc64ddca68bb32684e63da076887114a8b4ee99190cdc6401c33b5"
LINKED_SHA="07932704ee99cfe9d43e1542ff7105418d40030a5a3c1355b63125e638f2e22b"
DOMAIN=b"hepta.hia.experimental.ndu-one-owner-provider-binding.v1\0"
NAMES=tuple(n for n,_ in EXPORTS)
SELECTED=("only-abstain","positive-tie","raw-whitespace","trailing-wire","missing-abstain",
          "projection-before-later-candidate","larger-original-valid-wire",
          "full-owner-accepted-131073","full-owner-exact-1m","full-owner-over-1m",
          "full-owner-eight-horizon512")
OUT=440960;BUDGET=600000


def sha(x):return hashlib.sha256(x).hexdigest()


def call(fn,raw,initial,binding,decode,budget):
    guard=b"\x6d"*32
    values=[raw,initial,binding]
    b=[ctypes.create_string_buffer(guard+x+guard,len(x)+64) for x in values]
    args=[v for a,x in zip(b,values) for v in (ctypes.addressof(a)+32,len(x))]
    result=int(fn(*args,decode,budget))
    expected=[a.raw[32:-32] for a in b]
    assert all(a.raw[:32]==guard and a.raw[-32:]==guard for a in b)
    assert expected[0]==raw and expected[2]==binding
    return result,expected[1]


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ("source","manifest","original-report","output"):ap.add_argument("--"+n,type=Path,required=True)
    a=ap.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False)
    src,manifest,receipt=a.source.read_bytes(),a.manifest.read_bytes(),a.original_report.read_bytes()
    assert (sha(src),sha(manifest),sha(receipt))==(SOURCE_SHA,MANIFEST_SHA,ORIGINAL_RECEIPT_SHA)
    old=json.loads(manifest)
    old_binding=bytes.fromhex(CORE_SHA+old["object_set_sha256"]+old["linked_sha256"])
    android_binding=bytes.fromhex(CORE_SHA+OBJECT_SHA+LINKED_SHA)
    report=json.loads(receipt);obs={r["id"]:r for r in report["observations"]}
    spec=importlib.util.spec_from_file_location("original_owned_wire_cases",ROOT/"experiments/hia_ndu_q32_owned_wire_20261224/qualify.py")
    own=importlib.util.module_from_spec(spec);spec.loader.exec_module(own)
    rows={r["id"]:r for r in own.cases()}
    assert all(n in rows and n in obs for n in SELECTED)
    assert report["provider_binding_digest"]==sha(DOMAIN+old_binding)
    p=assemble_program(src);assert p.sha256==CORE_SHA
    image=emit_program_machine(p,foreign_buffer_exports=EXPORTS)
    lib=out/"x64-same-source.so"
    compile_program_machine(image,program=p,output=lib,kind="shared",linker="ld")
    (out/"x64-same-source.o").write_bytes(image.object_bytes)
    signatures={n:{"params":PARAMS,"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":1<<20}
                for n in NAMES}
    corpus=bytearray(b"HANDUV91"+struct.pack("<Q",len(SELECTED)))
    actual=[];initial=b"\xa5"*OUT
    with _sealed_native_functions(lib.read_bytes(),signatures) as functions:
        for i,name in enumerate(SELECTED):
            c,z=rows[name],obs[name]
            raw=bytes.fromhex(c["wire_hex"]);profile=c["profile"]
            which=(own.P128,own.P1M).index(profile);fn=functions[NAMES[which]]
            decode=own.CAPS[profile][3]
            want=((1<<32) if "native_abi" in z else z["actual_return"])
            if "wire_bytes" in z:assert len(raw)==z["wire_bytes"]
            old_result,old_bytes=call(fn,raw,initial,old_binding,decode,BUDGET)
            new_result,new_bytes=call(fn,raw,initial,android_binding,decode,BUDGET)
            assert old_result==new_result==want,(name,old_result,new_result,want)
            good="output_sha256" in z
            if good:
                assert old_bytes[want:]==new_bytes[want:]==initial[want:]
                assert sha(old_bytes[:want])==z["output_sha256"]
                old_json=json.loads(old_bytes[:want]);new_json=json.loads(new_bytes[:want])
                assert old_json["identity"]["provider_binding_digest"]==sha(DOMAIN+old_binding)
                old_json["identity"]["provider_binding_digest"]=sha(DOMAIN+android_binding)
                assert new_json==old_json and new_json["evaluation_digest"]==z["actual_original_evaluation_v2"]
                expected=new_bytes[:want]
            else:
                assert old_bytes==new_bytes==initial
                expected=b""
            corpus.extend(struct.pack("<8Q",which,len(raw),OUT,len(android_binding),decode,
                                      BUDGET,want,len(expected)))
            corpus.extend(raw);corpus.extend(android_binding);corpus.extend(expected)
            actual.append({"index":i,"id":name,"wire_bytes":len(raw),"wire_sha256":sha(raw),
                           "actual_x64_prior_binding_return":old_result,"actual_x64_android_binding_return":new_result,
                           "published_original_status":z.get("original_status"),
                           "published_original_output_sha256":z.get("output_sha256"),
                           "expected_android_output_bytes":len(expected),
                           "expected_android_output_sha256":sha(expected),
                           "exact_original_receipt_or_refusal":True,"original_canaries_preserved":True})
            print(name,want,len(expected),flush=True)
    (out/"cases.bin").write_bytes(corpus)
    summary={"source_sha256":SOURCE_SHA,"core_sha256":CORE_SHA,"original_manifest_sha256":MANIFEST_SHA,
             "original_report_sha256":ORIGINAL_RECEIPT_SHA,"actual_x64_object_sha256":image.sha256,
             "actual_x64_linked_sha256":sha(lib.read_bytes()),"actual_x64_calls":2*len(actual),
             "android_object_sha256":OBJECT_SHA,"android_linked_sha256":LINKED_SHA,
             "android_binding_digest":sha(DOMAIN+android_binding),"cases_sha256":sha(corpus),
             "cases_bytes":len(corpus),"cases":actual,"device_execution":False}
    (out/"expected-summary.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n")
    print(json.dumps({k:v for k,v in summary.items() if k!="cases"},sort_keys=True))


if __name__=="__main__":main()
