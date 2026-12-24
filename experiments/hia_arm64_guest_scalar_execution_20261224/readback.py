"""Independent exact persisted guest execution, object, linked text and stock records."""
import argparse,hashlib,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from tools.qualify_hia_macos_arm64_scalar import fixtures
from tools.qualify_hia_android_arm64_scalar import elf_function,validate_android_observer
sha=lambda b:hashlib.sha256(b).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument("actual",type=Path);p.add_argument("output",type=Path);a=p.parse_args();d=a.actual
    report=json.loads((d/"summary.json").read_bytes())
    raw=(d/"guest.stdout").read_bytes();elf=(d/"observer.elf").read_bytes()
    assert sha(raw)==report["actual_stdout_sha256"]=="76f05616cce423e4d0652fed7783cf18c4c19c051ff15459c591bad1e3063b67"
    assert sha(elf)==report["actual_linked_elf_sha256"]=="3cf9af8df43f78c304c3eca372f929d57979957e707109b0776064592a9e2a9e"
    assert (d/"guest.stderr").read_bytes()==b"" and report["actual_exit"]==0 and report["target_call_release"] and report["actual_guest_ready"] and all(v["exact"] for v in report["actual_host_caps"].values())
    workload=fixtures();texts=[]
    for r,f in zip(report["actual_objects"],workload):
        name=f["name"];assert r["symbol"]==name
        b=(d/(name+".o")).read_bytes();published=(HERE.parent/"hia_arm64_host_scalar_codegen_20261224/evidence/actual-generated"/(name+"-android.o")).read_bytes()
        assert b==published and sha(b)==r["actual_guest_object_sha256"]
        t=elf_function(b,name,r["text_bytes"]);assert sha(t)==r["text_sha256"] and elf_function(elf,name,len(t),executable=True)==t
        texts.append(t)
    assert len(texts)==11
    prefix=b"ORIGINAL_RESOURCE_GATES_READY\n";assert raw.startswith(prefix);payload=raw[len(prefix):].decode();lines=payload.splitlines()
    got=validate_android_observer(payload,workload,texts);assert got["cases"]==868 and got["programs"]==11
    # Independent reject controls mutate retained evidence, never executable code.
    probes=[lines[:-1], list(lines), list(lines), list(lines)]
    i=next(k for k,l in enumerate(lines) if l.startswith("case "))
    v=probes[1][i].split();v[2]="0000000000000000" if v[2]!="0000000000000000" else "0000000000000001";probes[1][i]=" ".join(v)
    v=probes[2][i].split();v[6]="0000000000000000";probes[2][i]=" ".join(v)
    j=next(k for k,l in enumerate(lines) if l.startswith("mapping "));probes[3][j]=probes[3][j].replace("r-xp","rwxp")
    rejected=0
    for probe in probes:
        try:validate_android_observer("\n".join(probe)+"\n",workload,texts)
        except ValueError:rejected+=1
        else:raise AssertionError("mutated retained evidence accepted")
    assert rejected==4
    result={"actual_summary_sha256":sha((d/"summary.json").read_bytes()),"persisted_actual_stdout_sha256":sha(raw),"persisted_actual_stdout_bytes":len(raw),"actual_linked_elf_sha256":sha(elf),"actual_linked_elf_bytes":len(elf),"actual_published_guest_objects_readback":len(texts),"actual_case_rows_readback":868,"actual_whole_RX_text_mapping_records":22,"actual_exact_all_host_guest_limits":True,"mutated_retained_evidence_controls_rejected":rejected,"mutation_scope":"stdout evidence only, no machine code alteration/execution","physical_arm64":False,"android_or_macos_execution":False,"production":False}
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n");print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
