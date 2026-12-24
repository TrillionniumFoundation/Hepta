"""Replay finite continuation over previously measured actual HIA plan states."""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import time

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",required=True,type=Path)
    p.add_argument("--report",required=True,type=Path)
    p.add_argument("--identity",required=True,type=Path)
    p.add_argument("--output",required=True,type=Path)
    a=p.parse_args()
    sys.path.insert(0,str(a.repo))
    from hepta.hia_ndu import finite_plan_request
    from hepta.hia_ndu_session import NduSession
    from hepta.hia_planning import exact_finite_plan
    raw=a.report.read_bytes(); r=json.loads(raw)
    assert r["status"]=="completed" and set(r["qualified"])=={"fixed","leaf","saved"}
    for name,item in r["qualified"].items():
        assert hashlib.sha256((a.report.parent/(name+".elf")).read_bytes()).hexdigest()==item["build"]["native_artifact"]["sha256"]
        assert all(x["status"]=="proved" for x in item["proof"]["checks"]+item["encoding"]["checks"])
        m=json.loads((a.report.parent/(name+"-measurements.json")).read_bytes())
        assert m["planned_workload_complete"] and len(m["observations"])==256
        for i,row in enumerate(m["observations"]):
            assert row["arguments"]==[i] and all(row[arm+"_"+lane]["values"]==[(i+7)&255] for arm in ("baseline","candidate") for lane in ("vm","native"))
    assert r["excluded_plan"]["proof_refusal"]["status"]=="rejected" and r["excluded_plan"]["emit_refusal"]["status"]=="rejected"
    a.output.mkdir(exist_ok=False,parents=True)
    def save(name,obj):
        (a.output/name).write_text(json.dumps(obj,indent=2,sort_keys=True)+"\n")
    states={k:{"source_sha256":digest({"plan":v["ref"],"artifact":v["build"]["native_artifact"]}),
               "verification_sha256":digest({"plan":v["proof"]["verification_receipt"],"encoding":v["encoding"]["verification_receipt"]}),
               "status":"verified"} for k,v in r["qualified"].items()}
    states["invalid"]={"source_sha256":digest(r["excluded_plan"]),
                       "verification_sha256":digest(r["excluded_plan"]["proof_refusal"]),"status":"rejected"}
    costs={k:v["measurement"]["candidate_native_ns"] for k,v in r["qualified"].items()}
    costs["invalid"]=0 # deliberate optimistic invalid-control forecast only
    edges=[]
    for k in ("leaf","saved"):
        x=r["qualified"][k]
        edges.append({"id":"switch-"+k,"source":"fixed","target":k,
            "setup_ns":sum(x[v] for v in ("proof_ns","emit_ns","encoding_ns","evaluation_ns")),
            "status":"verified","verification_sha256":states[k]["verification_sha256"],"support_sha256":digest(x)})
        edges.append({"id":"restore-"+k,"source":k,"target":"fixed",
            "setup_ns":r["rollback_rehearsal"]["wall_ns"],
            "status":"verified","verification_sha256":states["fixed"]["verification_sha256"],"support_sha256":digest(r["rollback_rehearsal"])})
    edges.append({"id":"invalid-zero-cost","source":"fixed","target":"invalid","setup_ns":0,
                  "status":"rejected","verification_sha256":states["invalid"]["verification_sha256"],
                  "support_sha256":digest(r["excluded_plan"])})
    manifest=json.loads(a.identity.read_bytes())
    obs=[{"source_report_sha256":hashlib.sha256(raw).hexdigest(),"actual_prior_tool_calls":92,
          "qualified_native_outputs":"exact exhaustive u8 256 cases with 16 measured repeats per arm",
          "support_sha256":digest(item),"plan":name} for name,item in r["qualified"].items()]
    obs.append({"invalid_control_actual_refusal_sha256":digest(r["excluded_plan"]),"zero_cost_is_deliberate_optimistic_refused_forecast":True})
    receipt={"schema":"hepta.hia.recursive-ndu.measured-plan-replay.v1","states":states,"edges":edges,
             "source_report_sha256":hashlib.sha256(raw).hexdigest(),"original_native_identity":manifest["identity"],
             "original_build_receipt_sha256":hashlib.sha256(a.identity.read_bytes()).hexdigest(),
             "adoption":False,"scope":"actual previous HIA plan evidence, prospective finite costs, actual corrected Rust native recursion; no new application execution or universal benefit",
             "rows":[]}
    begin=time.monotonic_ns()
    try:
      with NduSession.for_stream_profile(manifest["binary"],a.identity,profile="zero-abstain-v1") as native:
        for generation,horizon in enumerate((1,2,3,4),1):
          objective={"horizon_batches":horizon,"completion_value":"fixed delivery forecast plus declared 1ms utility margin",
                     "decision_cost":"prior observed ordinary controller cost, forecast only",
                     "invalid_control":"actual rejected plan, deliberately zero future monetary/time cost, forbidden"}
          fields={"objective_digest":digest(objective),"snapshot_digest":digest({"states":states,"horizon":horizon}),
                  "generation":generation,"initial_state":"fixed","states":states,"transitions":edges,
                  "batch_costs_ns":{k:[v]*horizon for k,v in costs.items()},
                  "remaining_budget_ns":r["policy"][-1]["state"]["budget"]["wall_ns"]-sum(x["wall_ns"] for x in r["policy"][-1]["state"]["ledger"]),
                  "completion_value_ns":costs["fixed"]*horizon+1_000_000,
                  "decision_cost_ns":r["policy"][0]["ordinary"]["controller_wall_ns"],"observations":obs}
          t=time.monotonic_ns()
          exact=exact_finite_plan(**fields)
          exact_ns=time.monotonic_ns()-t
          # Full original path enumeration includes the refused optimistic
          # path; do not pre-filter it to fabricate a native hard rejection.
          t=time.monotonic_ns()
          bundle=finite_plan_request(**fields)
          prep_ns=time.monotonic_ns()-t
          assert any(not item["verified"] for item in bundle["plans"].values())
          start=time.monotonic_ns()
          result=native.evaluate(bundle["request"])
          native_ns=time.monotonic_ns()-start
          assert result["authority"]=="DENY_ALL" and result["safety_certificate"] is False
          assert result["advisory_candidate_id"]==exact["advice"]["advisory_candidate_id"]
          assert result["pareto_candidate_ids"]==exact["advice"]["pareto_candidate_ids"]
          selected=bundle["plans"][result["advisory_candidate_id"]]
          assert all(x["target"]=="fixed" for x in selected["actions"]),selected
          invalid={k for k,v in bundle["plans"].items() if not v["verified"]}
          assert not invalid.intersection(result["pareto_candidate_ids"])
          rejected={x["id"] for x in result["rejected"] if "HardConstraintViolation" in x["reasons"]}
          assert rejected == invalid, (invalid, rejected)
          row={"horizon":horizon,"exact_control_ns":exact_ns,"full_request_preparation_ns":prep_ns,
               "native_roundtrip_ns":native_ns,"complete_plan_count":len(bundle["plans"]),
               "invalid_plan_count":len(invalid),"chosen_plan":selected,"native_response":result,
               "exact_advice":exact["advice"],"request_sha256":digest(bundle["request"])}
          receipt["rows"].append(row)
          save(f"horizon-{horizon}-full-request.json",bundle)
          save(f"horizon-{horizon}-response.json",result)
          print(horizon,len(bundle["plans"]),len(invalid),selected["actions"][0]["mode"],native_ns,flush=True)
        receipt["before_close"]=native.snapshot()
      receipt["after_close"]=native.snapshot()
      receipt["status"]="completed"
    except BaseException as e:
      receipt["status"]="failed"; receipt["error"]=str(e); raise
    finally:
      receipt["wall_ns"]=time.monotonic_ns()-begin
      save("replay.json",receipt)
if __name__=="__main__":main()
