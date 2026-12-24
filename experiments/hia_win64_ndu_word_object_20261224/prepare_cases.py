"""Original prior published binding replay for Linux Microsoft ABI diagnostic.

No invented Windows DSO/provider identity. The original binding is deliberately
a test input; the genuine Windows linked/loader identity remains unqualified.
"""
from pathlib import Path
import argparse,ctypes,hashlib,importlib.util,json,struct,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import emit_program_machine,compile_program_machine
from hepta.hia_agent_runner import _sealed_native_functions
from hepta.hia_agent_buffers import PROFILE
from tools.qualify_hia_aarch64_ndu_word_object import SOURCE_SHA,CORE_SHA,MANIFEST_SHA,EXPORTS
from emit import PARAMS
ORIGINAL_REPORT_SHA="4b4dcc1ed9bf0c6ed0e0468aa79db5926e244ca59b42ce205fa2ed349d0dc736"
DOMAIN=b"hepta.hia.experimental.ndu-one-owner-provider-binding.v1\0"
NAMES=tuple(n for n,_ in EXPORTS)
SELECTED=("only-abstain","positive-tie","raw-whitespace","trailing-wire","missing-abstain",
          "projection-before-later-candidate","larger-original-valid-wire",
          "full-owner-accepted-131073","full-owner-exact-1m","full-owner-over-1m",
          "full-owner-eight-horizon512")
OUT=440960;BUDGET=600000
def sha(b):return hashlib.sha256(b).hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for k in ("source","manifest","report","output"):ap.add_argument("--"+k,type=Path,required=True)
    a=ap.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False)
    src,manifest,rep=a.source.read_bytes(),a.manifest.read_bytes(),a.report.read_bytes()
    assert (sha(src),sha(manifest),sha(rep))==(SOURCE_SHA,MANIFEST_SHA,ORIGINAL_REPORT_SHA)
    old=json.loads(manifest);binding=bytes.fromhex(CORE_SHA+old["object_set_sha256"]+old["linked_sha256"])
    original=json.loads(rep);assert original["provider_binding_digest"]==sha(DOMAIN+binding)
    obs={r["id"]:r for r in original["observations"]}
    spec=importlib.util.spec_from_file_location("original_cases",ROOT/"experiments/hia_ndu_q32_owned_wire_20261224/qualify.py")
    own=importlib.util.module_from_spec(spec);spec.loader.exec_module(own);cases={r["id"]:r for r in own.cases()}
    p=assemble_program(src);assert p.sha256==CORE_SHA
    img=emit_program_machine(p,foreign_buffer_exports=EXPORTS)
    lib=out/"x64-original.so";compile_program_machine(img,program=p,output=lib,kind="shared",linker="ld")
    (out/"x64-original.o").write_bytes(img.object_bytes)
    sig={n:{"params":PARAMS,"returns":["u32"],"abi":PROFILE,"max_buffer_bytes":1<<20} for n in NAMES}
    wire=bytearray(b"HWINUV91"+struct.pack("<Q",len(SELECTED)));rows=[];initial=b"\xa5"*OUT;guard=b"\x6d"*32
    with _sealed_native_functions(lib.read_bytes(),sig) as fs:
        for i,label in enumerate(SELECTED):
            c,z=cases[label],obs[label];raw=bytes.fromhex(c["wire_hex"]);which=(own.P128,own.P1M).index(c["profile"])
            decode=own.CAPS[c["profile"]][3];wanted=(1<<32) if "native_abi" in z else z["actual_return"]
            values=(raw,initial,binding);b=[ctypes.create_string_buffer(guard+x+guard,len(x)+64) for x in values]
            args=[v for v0,a0 in zip(values,b) for v in (ctypes.addressof(a0)+32,len(v0))]
            result=int(fs[NAMES[which]](*args,decode,BUDGET))
            actual=[a0.raw[32:-32] for a0 in b]
            assert result==wanted and actual[0]==raw and actual[2]==binding and all(a0.raw[:32]==guard and a0.raw[-32:]==guard for a0 in b)
            if "output_sha256" in z:
                expected=actual[1][:wanted];assert sha(expected)==z["output_sha256"] and actual[1][wanted:]==initial[wanted:]
                j=json.loads(expected);assert j["evaluation_digest"]==z["actual_original_evaluation_v2"]
            else:
                assert actual[1]==initial;expected=b""
            wire.extend(struct.pack("<8Q",which,len(raw),OUT,len(binding),decode,BUDGET,wanted,len(expected)))
            wire.extend(raw);wire.extend(binding);wire.extend(expected)
            rows.append({"index":i,"id":label,"wire_sha256":sha(raw),"wire_bytes":len(raw),"actual_original_x64_return":wanted,
                         "published_original_response_sha256":z.get("output_sha256"),"expected_response_sha256":sha(expected),"expected_bytes":len(expected)})
            print(label,wanted,len(expected),flush=True)
    (out/"cases.bin").write_bytes(wire)
    report={"original_core_sha256":CORE_SHA,"original_manifest_sha256":MANIFEST_SHA,"original_report_sha256":ORIGINAL_REPORT_SHA,
            "original_binding_digest":sha(DOMAIN+binding),"actual_original_x64_calls":len(rows),
            "actual_x64_object_sha256":img.sha256,"actual_x64_linked_sha256":sha(lib.read_bytes()),
            "corpus_sha256":sha(wire),"corpus_bytes":len(wire),"rows":rows,
            "windows_provider_identity":False,"windows_execution":False}
    (out/"expected.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n");print(json.dumps({k:v for k,v in report.items() if k!="rows"}))
if __name__=="__main__":main()
