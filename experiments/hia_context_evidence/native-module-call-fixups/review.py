"""Offline consistency checks. Rebuilds neither the native objects nor the HIA packer."""
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from material import HERE,PIN,sha,pretty,need
from run import CONTROLLER,AUTHORITY


def read(name):
    raw=(HERE/name).read_bytes()
    obj=json.loads(raw)
    need(pretty(obj)==raw,"canonical report")
    return obj


def run():
    observed=read("observed.json")
    direct=read("direct.json")
    proof=read("proof.json")
    need(observed["program"]==direct["program"] and observed["program"]["sha256"]==CONTROLLER
         and observed["previous_inventory"]==PIN and observed["vm_controller_only"] is True and
         all(observed[k] is False for k in ("general_program_approved","production_authority",
         "generated_object_invoked","generated_object_loaded")),"experiment scope")
    need(all(direct[k] is False for k in ("host_repacked","linker_invoked",
        "generated_target_loaded","generated_target_executed")),"direct path")
    full=(HERE/"gate.hepta").read_bytes()+(HERE/"private.hepta").read_bytes().split(b"\n",1)[1]
    need(sha(full)==observed["program"]["assembly_sha256"] and
         len(full)==observed["program"]["source_bytes"],"source")
    need(set(direct["records"])==set(observed["records"])==set(AUTHORITY),"both programs")
    check={}
    for kind,row in observed["records"].items():
        need(all(row[k]==v for k,v in direct["records"][kind].items()) and row["status"]==0 and
             row["source_whole_admitted"]==(kind=="control") and
             row["bindings"][0]==[AUTHORITY[kind],196608],"inputs and outputs")
        checked=row["checked"]
        counts=checked["counts"]
        length=checked["text_bytes"]
        size=checked["relocatable_bytes"]
        need(counts["relocation_slots"]==counts["positive_displacements"]+counts["negative_displacements"]==
             counts["external_calls"]+counts["wrapper_calls"]+counts["core_calls"]==
             sum(p["retained"] for p in row["donors"]) and
             length==counts["unchanged_bytes"]+counts["relocation_slots"]*4,"text partition")
        need(counts["cross_calls"]=={"general":896,"control":72}[kind] and
             sum(checked["dropped"].values())==sum(p["calls"]-p["retained"] for p in row["donors"]),
             "import witnesses and dropped wrappers")
        r=row["vm"]["resources"]
        need(r["peak_bytes"]==size+length+32768 and r["allocations"]==r["frees"]==3 and
             r["loans_started"]==r["loans_ended"]==5 and
             not any(v for k,v in r.items() if k.startswith("live_")),"balanced success")
        sentinels=[sha(b"\xa5"*size),sha(b"\x5a"*length)]
        need(row["initial_outputs"]==sentinels,"output sentinels")
        expected=[27]*3+[1,2,3,4,5,6,7,7,8,9,9,10,11,13,14,15,16,17,18,19,21,21,22,22,23,24,28,22]
        need(len(row["host_refusals"])==3 and [v["status"] for v in row["synthetic"]]==expected and
             len({r["name"] for r in row["synthetic"]})==len(expected),"negative controls")
        for j,control in enumerate(row["synthetic"]):
            orig=[pin for pin,n in row["bindings"]]+sentinels
            need(control["outputs"]==control["inputs"][-2:] and control["returned_balanced"] is True and
                 control["allocation_fail_at"]==(j+1 if j<3 else None) and
                 sum(u!=v for u,v in zip(orig,control["inputs"],strict=True))==int(j>=3),"refusal publication")
        last=row["synthetic"][-1]
        need(last["name"]=="last_wrapper_relocation" and last["steps"]*100>row["vm"]["steps"]*99,"last call")
        check[kind]=dict(negative=len(expected),host_refusals=3,matching_bytes=length+size,
            slots=counts["relocation_slots"],success_steps=row["vm"]["steps"],last_rejection=last["steps"])
    need(proof["normal_returns_only"] and proof["assume_correct_prior_layout"] and not proof["all_steps_proved"]
         and not proof["research_object_run"],"proof boundary")
    need(set(proof["queries"])=={"normal_returns","slot","publish_on_error","shift_high_byte"},"obligations")
    for k,row in proof["queries"].items():
        baseline=k in {"normal_returns","slot"}
        need(row["z3"]==row["cvc5"]==("unsat" if baseline else "sat")
             and (row["core"]==CONTROLLER)==baseline and row["smt2"].startswith("(set-logic QF_BV)")
             and row["smt2"].endswith("(check-sat)\n"),"proof replay inventory")
    return dict(scope="receipt-only",core=CONTROLLER,cases=check,executed_objects=False)


if __name__=="__main__":
    sys.stdout.buffer.write(pretty(run()))
