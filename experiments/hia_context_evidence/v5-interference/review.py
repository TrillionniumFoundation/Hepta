"""Offline receipt review only. Rerun evidence.py for the actual solver queries."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIN = "e3a17e1b1eca5d6996001ad14ca7f405010b3d144d406aad1b193bf350683aa9"
ACTORS = ("length","read_byte","lookup","update_byte","word_access")
ARMS = {"length":"","read_byte":"R","lookup":"R","word_access":"R","update_byte":"RW"}
SAT = {"normal_call","odd_read","trap_excluded","adjacent_slices","shared_readonly_alias","last_owned_byte",
       "null_empty_mutable_range","inactive_loan_still_exclusive","disjoint_events_same_mutable_loan_rejected",
       "rejected_ww_lost_update","rejected_write_read_changes_return","rejected_distinct_pointer_overlap"}


def require(value,label):
    if not value:
        raise ValueError(label)


def read(name,key):
    data = (HERE/name).read_bytes()
    require(sha256(data).hexdigest()==key,name)
    return data


def orders(a,b):
    if not a and not b:
        yield ()
    if a:
        for rest in orders(a[1:],b):
            yield ("A"+a[0],)+rest
    if b:
        for rest in orders(a,b[1:]):
            yield ("B"+b[0],)+rest


def review():
    proof = json.loads(read("proof.json",PIN))
    require(not any(proof[k] for k in ("invoked","loaded","production_authority")),"scope")
    for k in ("evidence.py","pair_model.py"):
        read(k,proof["scripts"][k])
    require(proof["replayed_single_call_obligations"]==204,"prior replay")
    variants = ("base","explicit")
    expected = {n+"."+v for n in ACTORS for v in variants}
    actors = {r["key"]:r for r in proof["actors"]}
    require(set(actors)==expected and len(actors)==len(proof["actors"]),"actor set")
    for name,r in actors.items():
        key = name.split(".")[0]
        actions = "".join("R" if op["kind"]=="read" else "W" for op in r["operations"])
        require(actions==ARMS[key],"event sequence")
        require(r["address"]==("(bvadd local_rdi local_rdx)" if actions else None),"actual address")
        require(all(op["pc"]<r["entry"] and op["width"]==(8 if key=="word_access" else 1)
                    for op in r["operations"]),"caller event width")
    wanted = {("update_byte."+v,n+"."+w) for n in ACTORS for v,w in zip(variants,variants[::-1])}
    wanted.add(("lookup.explicit","word_access.base"))
    pairs = proof["pairs"]
    require(len(pairs)==len(wanted) and {(r["left"],r["right"]) for r in pairs}==wanted,"pair coverage")
    count = Counter()
    schedules = 0
    for p in list(actors.values())+pairs:
        checks = {q["name"]:q["result"] for q in p["queries"]}
        require(len(checks)==len(p["queries"]),"duplicate label")
        require(all(v==("sat" if k in SAT else "unsat") for k,v in checks.items()),"solver outcomes")
        count.update(checks.values())
        if "left" not in p:
            continue
        a,b = (ARMS[p[k].split(".")[0]] for k in ("left","right"))
        paths = set(orders(a,b))
        require(paths==set(map(tuple,p["schedules"])) and len(paths)==len(p["schedules"]),"order completeness")
        require(all(checks["schedule_"+"_".join(s)]=="unsat" for s in paths),"all orders")
        require(checks["no_read_write_or_write_write_conflict"]=="unsat","conflict exclusion")
        require(checks["universal_interval_inclusion"]=="unsat","interval proof")
        for tag,events in (("A",a),("B",b)):
            if events:
                for label in ("register_address","active_access_inside_range","authorized_at_every_access_time",
                              "actual_address_covered_and_separate"):
                    require(checks[tag+"_"+label]=="unsat","address and lifetime")
        if a=="RW" and b:
            label = "rejected_ww_lost_update" if b=="RW" else "rejected_write_read_changes_return"
            require(checks[label]==checks["rejected_distinct_pointer_overlap"]=="sat","negative witness")
        schedules += len(paths)
    totals = dict(actors=len(actors),pairs=len(pairs),schedules=schedules,queries=dict(count))
    require(totals==proof["totals"],"counts")
    return totals


if __name__=="__main__":
    print(json.dumps(review(),sort_keys=True))
