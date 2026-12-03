#!/usr/bin/env python3
"""Read the four original frozen slots; execute no native code and rewrite no receipt."""
import argparse,hashlib,importlib.util,json,time
from pathlib import Path
DRIVER_SHA="d4b0b633b863fea6a4e94633a7ed9dea6b3e0eafa272413fcc93403fb8c65409"
REG_SHA="3eb2a4d931b41fac37665dfa7bb30ddccb00182ca73dc99594b0f4f1201546d9"
def require(ok,msg):
    if not ok:raise ValueError(msg)
def load_driver(root):
    p=root.parent/"registration-v4/fullcold_slot.py";raw=p.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==DRIVER_SHA,"original observer changed")
    spec=importlib.util.spec_from_file_location("frozen_observer",p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    return m
def validate_slot(m,plan,reg,root,number,output):
    lane=plan["order"][number-1];entry=plan["sources"][lane];slot=root/("slot-%d-%s"%(number,lane))
    report=json.loads(m.ordinary(slot/"REPORT.json"))
    require(report["native_cold_invoked"] is True and report["cleanup_confirmed"] is True,"original native call/cleanup incomplete")
    require(report["status"]=="HOLD" and report["whole_cold_pass"] is False and report["error"]["type"]=="ValueError" and report["error"]["message"]=="missing original archives/journals","unexpected original observer terminal")
    require("source_after_error" not in report and "readback_errors" not in report,"unresolved original input drift")
    require(report["source_head"]==entry["head"] and report["source_tree"]==entry["tree"],"source tuple mismatch")
    require(report["registration"]["sha256"]==REG_SHA,"registration binding mismatch")
    require(m.stable_host(report["host_before"])==m.stable_host(reg["host"])==m.stable_host(report["host_after"]),"host/ISA/limits drift")
    require(report["source_before"]["inventory"]["sha256"]==report["source_after"]["inventory"]["sha256"],"original source drift")
    frozen=reg["source_checks"][lane]["inventory"]
    require(report["source_before"]["inventory"]["sha256"]==frozen["sha256"],"source inventory differs from pre-native freeze")
    current=m.source_check(entry,output/("source-%d.json"%number))
    require(current["inventory"]["sha256"]==frozen["sha256"],"current complete source differs")
    original=json.loads(m.ordinary(slot/"original-cli-owned/process.json"))
    require(original==report["outer_owned_process"],"original process record substituted")
    require(original["returncode"]==0 and original["status"]=="exited" and original["wall_limit_seconds"]==756 and original["cleanup_limit_seconds"]==3 and original["work_elapsed_seconds"]<=756 and original["cleanup_elapsed_seconds"]<=3,"CLI original budget/exit")
    require(original["streams_complete"] is True and original["cleanup_confirmed"] is True and original["exact_child_echild"] is True,"CLI cleanup incomplete")
    for stream in ("stdout","stderr"):
        p=m.pin(slot/("original-cli-owned/"+stream+".raw"));require({"bytes":p["bytes"],"sha256":p["sha256"]}==original["files"][stream],"original stream changed")
    require(original["files"]["stderr"]["bytes"]==0,"nonempty original stderr")
    native=slot/"qualified.native-cold";owners={n:m.owner_receipt(native/n/"process-owner.receipt") for n in ("toolchain","cold")}
    require(owners==report["raw_owners"] and m.owners_clean(owners),"owner receipt binding/cleanup")
    require(all(v["status"]==v["returncode"]==v["timed_out"]==0 and v["work_limit_seconds"]==180 and v["cleanup_limit_ns"]==3000000000 and 0<v["work_elapsed_ns"]<=180000000000 for v in owners.values()),"original inner work gate")
    rp=slot/"qualified.json";ip=slot/"qualified.generations.json";r=json.loads(m.ordinary(rp));idx=json.loads(m.ordinary(ip))
    require(r["schema"]=="hepta.hia.selfhost-cold-replay.v2" and r["status"]=="NATIVE_COLD_SELFHOST_REPLAY_PASS" and r["returncode"]==0,"native report did not pass")
    require(r["qualification_wall_limit_seconds"]==180 and r["cleanup_wall_limit_seconds"]==3,"native budget changed")
    require(set(r["checks"])==set(plan["required_checks"]) and all(x is True for x in r["checks"].values()),"original 14 checks incomplete")
    phases=r["phases"];require(len(phases)==60 and len({p["id"] for p in phases})==60 and sum(p["node_count"] for p in phases)==479882,"original phase/node counts")
    require(all(p["sealed"] is True and p["cleanup_complete"] is True and p["returncode"]==0 and p["nodes_retained"]==p["node_count"] for p in phases),"unsealed phase")
    require(len(r["source_manifest"])==1882,"source authority count")
    for rel,digest in r["source_manifest"].items():
        require(not Path(rel).is_absolute() and ".." not in Path(rel).parts,"unsafe source path")
        require(hashlib.sha256(m.ordinary(Path(entry["path"])/rel)).hexdigest()==digest,"actual native source digest mismatch")
    require(idx["schema"]=="hepta.hia.native-cold-generation-index.v1" and idx["source_head"]==entry["head"],"generation source tuple")
    require(idx["native_report"]=={"path":str(rp),"bytes":rp.stat().st_size,"sha256":m.pin(rp)["sha256"]},"generation report binding")
    require([x["name"] for x in idx["generations"]]==["B1","B2","B3"] and r["generation_sha256"]==[entry["compiler_sha256"]]*3,"generation identities")
    generations=[]
    for row in idx["generations"]:
        p=native/"cold/qualification/base"/(row["name"]+".flat");q=m.pin(p)
        require(row["produced_image"]==str(p) and row["produced_bytes"]==q["bytes"]==entry["compiler_bytes"] and row["produced_sha256"]==q["sha256"]==entry["compiler_sha256"],"actual compiler bytes mismatch")
        generations.append(q)
    saved=json.loads(m.ordinary(slot/"ALL-NATIVE-FILES.json"))
    actual=[m.pin(p) for p in sorted(native.rglob("*")) if p.is_file()]
    require(saved==actual,"complete original native inventory changed")
    archive=[x for x in actual if x["path"].endswith(".hiaqar")]
    journals=[x for x in actual if x["path"].endswith(".hiaqj")]
    phase_root=native/"cold/qualification"
    cold_journals=[x for x in journals if Path(x["path"]).is_relative_to(phase_root)]
    toolchain_journals=[x for x in journals if not Path(x["path"]).is_relative_to(phase_root)]
    require(len(archive)==60 and all(Path(x["path"]).is_relative_to(phase_root) for x in archive),"archive domain mismatch")
    require(len(cold_journals)==60 and len(toolchain_journals)==7,"cold/toolchain journal partition mismatch")
    require({x["path"] for x in toolchain_journals}=={str(native/"toolchain/build-evidence"/("s%d"%i)/"evidence.hiaqj") for i in range(7)} and all(x["bytes"]>0 for x in toolchain_journals),"missing/unexpected construction journal")
    require(sorted(x["sha256"] for x in archive)==sorted(x["archive_sha256"] for x in phases),"phase archive digest mismatch")
    require(sorted(x["sha256"] for x in cold_journals)==sorted(x["journal_sha256"] for x in phases),"phase journal digest mismatch")
    return {"slot":number,"lane":lane,"native_cold_original_pass":True,"original_observer_status_preserved":"HOLD","original_report":m.pin(slot/"REPORT.json"),"cold_report":m.pin(rp),"generation_index":m.pin(ip),"generations":generations,"source":current,"host":report["host_before"],"owners":owners,"original_CLI_wall_seconds":report["CLI_wall_seconds"],"child_rusage_delta":report["child_rusage_delta"],"full_native_inventory":m.pin(slot/"ALL-NATIVE-FILES.json"),"native_files":len(actual),"native_bytes":sum(x["bytes"] for x in actual),"cold_phase_archives":60,"cold_phase_journals":60,"construction_journals":7,"construction_journal_pins":toolchain_journals,"phase_nodes":479882}
def main():
    p=argparse.ArgumentParser();p.add_argument("--root",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    started=time.monotonic();a.output.mkdir(mode=0o700)
    m=load_driver(a.root);regpath=a.root.parent/"registration-v4/FROZEN-REGISTRATION.json";regraw=m.ordinary(regpath)
    require(hashlib.sha256(regraw).hexdigest()==REG_SHA,"registration changed")
    reg=json.loads(regraw);planpath=regpath.parent/"PLAN.json";plan=json.loads(m.ordinary(planpath))
    require(m.pin(planpath)["sha256"]==reg["plan"]["sha256"] and str(a.root)==plan["root"],"plan binding mismatch")
    rows=[validate_slot(m,plan,reg,a.root,i,a.output) for i in range(1,5)]
    means={lane:{phase:sum(x["owners"][phase]["work_elapsed_ns"] for x in rows if x["lane"]==lane)/2 for phase in ("toolchain","cold")} for lane in ("baseline","candidate")}
    report={"schema":"hepta.hia.selfhost-line-scan-fullcold-independent-readback.v1","status":"ALL_FOUR_NATIVE_COLD_ORIGINALS_INDEPENDENT_READBACK_PASS","data_only":True,"native_invocations":0,"original_observer_units_all_HOLD_preserved":True,"registration":m.pin(regpath),"plan":m.pin(planpath),"slots":rows,"mean_original_work_ns":means,"candidate_over_baseline":{phase:means["candidate"][phase]/means["baseline"][phase] for phase in ("toolchain","cold")},"same_machine_only":True,"hosted_gate_not_qualified":True,"installed_release_not_executed":True,"readback_seconds":time.monotonic()-started}
    m.save(a.output/"READBACK.json",report)
    print(json.dumps({"status":report["status"],"report":m.pin(a.output/"READBACK.json"),"means":means,"ratios":report["candidate_over_baseline"]}))
if __name__=="__main__":main()
