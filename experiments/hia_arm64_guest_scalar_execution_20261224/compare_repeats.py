"""Compare independently validated raw runs; process-local restored SP fields only."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
import argparse,hashlib,json
from pathlib import Path
sha=lambda b:hashlib.sha256(b).hexdigest()

def compare(first,second):
    raws=[x.decode("ascii").splitlines(keepends=True) for x in (first,second)]
    assert len(raws[0])==len(raws[1])==913
    normalized=[];case_count=0;different_sp=0
    for a,b in zip(*raws):
        if not a.startswith("case "):
            assert a==b
            normalized.append(a);continue
        x=a.split();y=b.split()
        assert a.endswith("\n") and b.endswith("\n")
        assert x[:4]==y[:4] and x[6:]==y[6:] and len(x)==len(y)==19 and x[0]==y[0]=="case"
        for row in (x,y):assert row[4]==row[5] and int(row[4],16)%16==0
        assert a==" ".join(x)+"\n" and b==" ".join(y)+"\n"
        different_sp+=x[4:6]!=y[4:6];case_count+=1
        normalized.append(" ".join(x[:4]+["<validated-process-local-sp>"]*2+x[6:])+"\n")
    assert case_count==868
    return {"actual_cases":case_count,"actual_rows_with_distinct_process_local_sp":different_sp,"all_other_raw_fields_byte_exact":True,"all_process_local_sp_restored_and_aligned_before_normalization":True,"normalized_comparison_sha256":sha("".join(normalized).encode()),"normalization_scope":"only actual before/after SP fields, independently verified equal and aligned; original raw bytes retained"}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("actual-1","readback-1","actual-2","readback-2","output"):p.add_argument("--"+k,type=Path,required=True)
    a=p.parse_args();raws=[];reports=[]
    for d,r in ((a.actual_1,a.readback_1),(a.actual_2,a.readback_2)):
        raw=(d/"guest.stdout").read_bytes();read=json.loads(r.read_bytes());summary=(d/"summary.json").read_bytes();s=json.loads(summary)
        assert read["actual_summary_sha256"]==sha(summary) and read["persisted_actual_stdout_sha256"]==s["actual_stdout_sha256"]==sha(raw)
        assert read["actual_case_rows_readback"]==868 and read["actual_whole_RX_text_mapping_records"]==22 and read["original_four_evidence_controls_rejected"]==4 and read["extra_current_sp_evidence_controls_rejected"]==2
        assert s["actual_exit"]==0 and s["target_call_release"] and s["actual_observation"]["all_expected_results"] and not (d/"guest.stderr").read_bytes()
        raws.append(raw);reports.append({"source":s["selected_source_identity"],"raw_stdout_sha256":sha(raw),"actual_elf_sha256":sha((d/"observer.elf").read_bytes()),"independent_readback_sha256":sha(r.read_bytes())})
    assert reports[0]["source"]==reports[1]["source"] and reports[0]["actual_elf_sha256"]==reports[1]["actual_elf_sha256"]
    result={"actual_repeat_inputs":reports,**compare(*raws)}
    a.output.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n");print(json.dumps(result,sort_keys=True))

if __name__=="__main__":main()
