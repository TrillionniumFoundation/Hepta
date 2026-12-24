"""Conservative macro-planning gate from independent measured training sessions.

This is an advisory research policy, not the native NDU bridge or authority.
No held-out timing is consumed when constructing the decision. Integer
arithmetic prevents rounding an insufficient margin into positive admission.
"""
import hashlib
import json
from pathlib import Path
import sys

def positive_int(x):
    if type(x) is not int or x <= 0:
        raise ValueError("positive exact integer required")
    return x

def nonnegative_int(x):
    if type(x) is not int or x < 0:
        raise ValueError("nonnegative exact integer required")
    return x

def q20_pair_gain(rows):
    if len(rows) < 5:
        raise ValueError("at least five paired training observations")
    gains=[]
    for row in rows:
        values=row["cpu_ns"]
        if set(values)!={"branch","cmov"}:
            raise ValueError("exact paired alternatives required")
        gains.append(positive_int(values["cmov"])-positive_int(values["branch"]))
    return sorted(gains)[(len(gains)-1)//5]

def break_even_calls(gain_ns, round_calls, cost_ns):
    positive_int(round_calls); nonnegative_int(cost_ns)
    if type(gain_ns) is not int:
        raise ValueError("exact gain")
    if gain_ns <= 0:
        return None
    # Strictly positive modeled utility. Floor + 1 is exact even at equality.
    return (cost_ns*round_calls)//gain_ns+1

def decide(training, expected_calls, cost_ns, round_calls):
    positive_int(expected_calls); nonnegative_int(cost_ns); positive_int(round_calls)
    if len(training)<2:
        raise ValueError("at least two independently measured training sessions")
    names=set(training[0])
    if not names or any(set(t)!=names for t in training):
        raise ValueError("identical training context inventory required")
    out={}
    for name in sorted(names):
        margins=[q20_pair_gain(t[name]["rows"]) for t in training]
        robust=min(margins)
        enough=break_even_calls(robust,round_calls,cost_ns)
        selected=enough is not None and expected_calls>=enough
        # This is a conservative estimated benefit at measured robust
        # margin, not a probabilistic guarantee of performance.
        cross=robust*expected_calls-cost_ns*round_calls
        assert selected==(cross>0)
        out[name]={"session_p20_gain_ns":margins,"robust_p20_gain_ns_per_round":robust,
                   "strict_break_even_calls":enough,"cross_multiplied_net":cross,
                   "candidate":"branch" if selected else "cmov"}
    return {"expected_calls":expected_calls,"cost_ns":cost_ns,"round_calls":round_calls,
            "contexts":out,"skip_runtime_profile":all(r["candidate"]=="cmov" for r in out.values()),
            "production_activated":False,"execution_authorized":False}

def read(path):
    raw=path.read_bytes()
    return json.loads(raw),hashlib.sha256(raw).hexdigest()

def controls():
    assert break_even_calls(10,100,4)==41
    assert break_even_calls(0,100,4) is None
    assert break_even_calls(-1,100,4) is None
    assert break_even_calls(1,1,0)==1
    assert break_even_calls(10,100,4)!=40
    rows=lambda g:[{"cpu_ns":{"cmov":100+g,"branch":100}} for _ in range(5)]
    a={"test":{"rows":rows(10)}};b={"test":{"rows":rows(20)}}
    assert decide([a,b],40,4,100)["skip_runtime_profile"]
    assert not decide([a,b],41,4,100)["skip_runtime_profile"]
    c={"test":{"rows":rows(-1)}}
    assert decide([a,c],10**15,0,100)["skip_runtime_profile"]
    for wrong in (True,0,-1,1.5):
        try:decide([a,b],wrong,4,100)
        except ValueError:pass
        else:raise AssertionError("invalid horizon admitted")

if __name__=="__main__":
    controls()
    paths=[Path(x) for x in sys.argv[1:3]];target=Path(sys.argv[3]);assert not target.exists()
    values=[read(p) for p in paths];docs=[i[0] for i in values]
    calls=docs[0]["overall"]["n_calls_per_candidate_per_round"]
    assert all(j["overall"]["n_calls_per_candidate_per_round"]==calls for j in docs)
    # The actual recorded cost includes one-time training and reproof from
    # both sessions; cost is charged once globally, never credited as gain.
    cost=sum(j["overall"]["training_wall_ns"]+j["overall"]["additional_actual_branch_reproof_ns"] for j in docs)
    training=[j["training"] for j in docs]
    horizons=[10**6,10**8,10**10,10**12]
    results=[decide(training,h,cost,calls) for h in horizons]
    # Observe held-out only AFTER decisions have been made and frozen.
    frozen=hashlib.sha256(json.dumps(results,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    assert all(r["skip_runtime_profile"] for r in results)
    assert all(r["candidate"]=="cmov" for j in results for r in j["contexts"].values())
    heldout=[{"fixed_incumbent":sum(r["cpu_ns"]["cmov"] for r in j["heldout"]),
              "advisory_selected":sum(r["cpu_ns"]["cmov"] for r in j["heldout"]),
              "profile_invocations":0,"hypothetical_new_profile_cost_ns":0,
              "new_actual_execution_measured":False} for j in docs]
    assert hashlib.sha256(json.dumps(results,sort_keys=True,separators=(",",":")).encode()).hexdigest()==frozen
    result={"schema":"hepta.audit.contextual-plan-robust-horizon-gate.v1",
            "source_evidence_sha256":[i[1] for i in values],"controls":"PASS",
            "selection_frozen_sha256":frozen,"actual_recorded_one_time_cost_ns":cost,
            "training_only_decisions":results,"heldout_replay":heldout,
            "new_timing_run":False,"native_ndu_bridge_used":False,"production_activated":False}
    target.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(json.dumps({"controls":"PASS","cost_ns":cost,"horizons":horizons,
                      "all_incumbent":True,"minimum_robust_round_gains":{k:v["robust_p20_gain_ns_per_round"] for k,v in results[0]["contexts"].items()}},sort_keys=True))
