"""Independent partition of already observed phase timing records, no re-exec."""
import argparse,json
from pathlib import Path
from paired_phase_diagnostic import timing,need,sha_file,jw
def owned_intervals(report):
    rows={}
    def scan(x,path="$"):
        if isinstance(x,dict):
            if x.get("schema")=="hepta.hia.selfhost-process-owner.v1" and "native_execution" in x:
                starts=[e for e in x["events"] if e["kind"]=="qualification_started"]
                exits=[e for e in x["events"] if e["kind"]=="qualification_exit_observed"]
                need(len(starts)==len(exits)==1 and starts[0]["pid"]==exits[0]["pid"] and x["cleanup"]["complete"] is True and x["cleanup"]["observed_echild"] is True,"exact native owner interval")
                rows[path]={"start_monotonic_ns":starts[0]["monotonic_ns"],"exit_monotonic_ns":exits[0]["monotonic_ns"],
                            "interval_ns":exits[0]["monotonic_ns"]-starts[0]["monotonic_ns"],"cleanup_ns":x["cleanup"]["elapsed_ns"],
                            "qualification_seconds":x["qualification_seconds"],"cleanup_seconds":x["cleanup_seconds"],
                            "returncode":x["returncode"],"status":x["status"],"executable_sha256":x["executable_sha256"],
                            "input_sha256":x["input_sha256"],"output_sha256":x["output_sha256"]}
            for k,v in sorted(x.items()):scan(v,path+"/"+k)
        elif isinstance(x,list):
            for i,v in enumerate(x):scan(v,path+"/"+str(i))
    scan(report["observations"])
    return rows
def partition(path):
    r=json.loads(path.read_bytes());rows=owned_intervals(r);t=timing(r)
    native=t["native_elapsed_sum_ns"];owned=sum(x["interval_ns"] for x in rows.values());cleanup=sum(x["cleanup_ns"] for x in rows.values())
    return {"report_sha256":sha_file(path),"phase_elapsed_ns":r["elapsed_ns"],"flat_and_shared_native_receipt_elapsed_sum_ns":native,
            "native_owner_receipt_count":len(rows),"native_owner_start_to_exit_observed_sum_ns":owned,
            "native_owner_cleanup_sum_ns":cleanup,"arithmetic_remaining_phase_wall_ns":r["elapsed_ns"]-native-owned-cleanup,
            "owned_intervals":rows}
def main(a):
    report=json.loads((a.observed/"candidate/report.json").read_bytes());parts={}
    for n in ("1844","1888"):
        for stem in ("cli-original","scalar-casts-modified"):
            p=a.base/(n+"-cold.cold")/"qualification.evidence"/("phase-"+stem+".json");parts[n+"-"+stem]=partition(p)
    for item in report["runs"]:
        n=f'{item["ordinal"]:02d}-{item["stem"]}-{item["side"]}';parts[n]=partition(a.observed/"candidate"/n/"report.json")
    old=parts["1844-cli-original"];cur=parts["1888-cli-original"]
    need(set(old["owned_intervals"])==set(cur["owned_intervals"]),"exact original CLI owner interval inventory")
    orig=json.loads((a.base/"1844-cold.cold/qualification.evidence/phase-cli-original.json").read_bytes())
    ranked=[]
    for path,row in old["owned_intervals"].items():
        c=cur["owned_intervals"][path];idx=int(path.split("/")[1]);ranked.append({"case":orig["observations"][idx].get("case"),"path":path,
            "old_ns":row["interval_ns"],"current_ns":c["interval_ns"],"delta_ns":c["interval_ns"]-row["interval_ns"]})
    ranked.sort(key=lambda x:x["delta_ns"],reverse=True)
    jw(a.output,{"status":"EXACT_OWNER_INTERVAL_READBACK","scope":"owner-observed wall, not native CPU; arithmetic remainder includes host work, source validation, launch/other native work and scheduling; original cold concurrency and new serial diagnostic differ",
                 "native_owner_start_to_exit_delta_ns":cur["native_owner_start_to_exit_observed_sum_ns"]-old["native_owner_start_to_exit_observed_sum_ns"],
                 "original_cli_phase_elapsed_delta_ns":cur["phase_elapsed_ns"]-old["phase_elapsed_ns"],
                 "original_cli_largest_positive_owner_intervals":ranked[:12],"partitions":parts})
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--base",type=Path,required=True);p.add_argument("--observed",type=Path,required=True);p.add_argument("--output",type=Path,required=True);main(p.parse_args())
