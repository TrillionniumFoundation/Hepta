#!/usr/bin/env python3
"""Finite same-Core machine-plan lifecycle experiment; no slot mutation."""
from __future__ import annotations
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_macro_policy import STATE_SCHEMA, advise_macro, advise_ordinary, digest, wire
from tools.hia_agent_native_qualification import Session, ToolClient, add_program, exhaustive_u8_workload

REDUNDANCY = 16
HORIZONS = (1, 64, 4096)
SIZE_PRICE_NS_PER_BYTE = 100 # declared time-equivalent cost, not a measured price
BUDGET_NS = 180_000_000_000

def plans(core):
    fixed = dict(schema="hepta.hia.agent.machine-plan.v5", core_sha256=core,
                 block_order={}, function_order=["transform"], scratch_registers={"r10":"r10","r11":"r11"},
                 instruction_selection={"move_immediate":"movabs", "alu_immediate":"imm32", "scalar_select":"branch"},
                 function_alignment=1, value_registers={})
    def alternative(x, inc, zero, first, second):
        result = deepcopy(fixed)
        result["instruction_selection"].update(move_immediate="mov32_if_exact", alu_immediate="imm8_if_exact")
        values = {"x":x, "increment":inc, "zero":zero, "initial_answer":first}
        values.update({("answer" if i+1==REDUNDANCY else f"same_value_{i}"):
                       (first if i%2 else second) for i in range(REDUNDANCY)})
        result["value_registers"]={"transform":values}
        return result
    leaf = alternative("r12","r13","r14","r8","r9")
    saved = alternative("r12","r13","r15","r14","rbx")
    invalid = deepcopy(leaf)
    invalid["value_registers"]["transform"]["increment"]="r12"
    return {"fixed":fixed, "leaf":leaf, "saved":saved, "invalid":invalid}

def require(ok, label):
    if not ok:
        raise RuntimeError(label)

def proven(report):
    return bool(report["checks"]) and all(x["status"]=="proved" for x in report["checks"])

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args=parser.parse_args()
    args.output.mkdir(exist_ok=False, parents=True)
    def save(name, obj):
        (args.output/name).write_bytes(wire(obj)+b"\n")
    report={"schema":"hepta.hia.machine-plan-lifecycle-experiment.v1", "qualified":{}, "policy":[], "failure":None,
            "native_owner":"default development worker; not installed native/cold or production",
            "horizons_in_full_256_case_batches":list(HORIZONS), "size_price_ns_per_byte":SIZE_PRICE_NS_PER_BYTE,
            "adoption":False, "slot_rollback":False, "universal_refinement_proved":False}
    # Record exact checkout and driver identities separately from the worker
    # discovery hashes. The script may be a new uncommitted experiment at
    # evaluation time; inherited tracked source must be unchanged.
    report["source"]={"head":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
                      "tree":subprocess.check_output(["git","rev-parse","HEAD^{tree}"],cwd=ROOT,text=True).strip(),
                      "script_sha256":sha256(Path(__file__).read_bytes()).hexdigest(),
                      "tracked_diff":subprocess.check_output(["git","diff","--name-only","HEAD"],cwd=ROOT,text=True).splitlines()}
    require(not report["source"]["tracked_diff"],"tracked source changed; commit the experiment before running")
    ledger=[]
    trial_start=time.monotonic_ns()
    client=None
    service=None
    with tempfile.TemporaryDirectory(prefix="hia-plan-macro-") as tmp:
      try:
        before=time.monotonic_ns()
        service=HIAAgentService(Path(tmp)/"state")
        client=ToolClient(service.call)
        session=Session(client, prefix="finite-plan-macro")
        def charge(phase, label, start, index, status="completed"):
            elapsed=time.monotonic_ns()-start
            evidence={"label":label,"records":client.records[index:]}
            receipt=digest(evidence)
            ledger.append({"id":label, "phase":phase, "status":status, "wall_ns":elapsed,
                           "model_tokens":0,"receipt_sha256":receipt})
            return elapsed
        charge("setup","setup",before,0)
        def step(phase,label,fn,*,status="completed"):
            t=time.monotonic_ns(); i=len(client.records)
            try:
                result=fn()
            except BaseException:
                charge(phase,label,t,i,"failed")
                raise
            return result,charge(phase,label,t,i,status)
        def gap(label):
            # Capture unassigned host-side wall costs (artifact hashing,
            # serialized ledger assembly, selection bookkeeping) once, not
            # as invented zero costs or nested native timings.
            elapsed=time.monotonic_ns()-trial_start
            charged=sum(row["wall_ns"] for row in ledger)
            require(elapsed>=charged,"overlapping measured ledger intervals")
            residue=elapsed-charged
            ledger.append({"id":label,"phase":"setup","status":"completed",
                           "wall_ns":residue,"model_tokens":0,
                           "receipt_sha256":digest({"label":label,"observed_wall_ns":elapsed,
                                                    "previously_charged_ns":charged})})
        workload=exhaustive_u8_workload()
        workload.update(warmup_iterations=2,repetitions=16)
        objective={"schema":"hepta.hia.agent.objective.v1","metric":"latency_ns",
                   "required_claims":["core_admission","encoding_check"],"allow_unchanged":True,"min_improvement_ratio":0.0}
        step("setup","freeze",lambda:session.freeze(workload,objective=objective,budget={"max_total_wall_ms":180000}))
        program,_=step("search","candidate",lambda:session.import_program(add_program(optimized=True,redundant_additions=REDUNDANCY)))
        core,_=step("verification","core",lambda:session.verify(program))
        require(proven(core),"Core admission not proved")
        candidates=plans(program["sha256"])
        save("plans.json",candidates)
        def subject(ref):
            return {"kind":"agent_machine_plan","backend_profile":session.backend,
                    "plan_profile":session.profiles["plan"],"plan":ref}
        def codegen(ref, receipt):
            return {"kind":"agent_plan","plan_profile":session.profiles["plan"],"plan":ref,
                    "verification_receipt":receipt}
        def qualify(name):
            def proof():
                ref=session.artifact(candidates[name])
                checked=session.verify(program,subject=subject(ref),claims=["lowering_refinement"])
                require(proven(checked),name+" plan not proved")
                evidence=[{"evidence":session.read_json(check["evidence_artifact"]),
                           "assumptions":session.read_json(check["assumptions_artifact"])} for check in checked["checks"]]
                save(name+"-plan-proof.json",evidence)
                return ref,checked
            (ref,checked),proof_ns=step("verification",name+".proof",proof)
            build,emit_ns=step("emission",name+".emit",lambda:session.emit(program,
                codegen=codegen(ref,checked["verification_receipt"])))
            def enc():
                encoded=session.encoding(program,build)
                require(proven(encoded),name+" encoding not proved")
                data=session.read(build["native_artifact"])
                require(data.startswith(b"\x7fELF") and sha256(data).hexdigest()==build["native_artifact"]["sha256"],"native bytes invalid")
                (args.output/(name+".elf")).write_bytes(data)
                return encoded,len(data)
            (encoded,size),enc_ns=step("verification",name+".encoding",enc)
            return dict(ref=ref,proof=checked,build=build,encoding=encoded,size=size,
                        proof_ns=proof_ns,emit_ns=emit_ns,encoding_ns=enc_ns)
        def evaluate(name,baseline,candidate):
            def observed():
                evaluation=session.evaluate(baseline["build"],candidate["build"],receipts=[
                    core["verification_receipt"],candidate["encoding"]["verification_receipt"]])
                measurements=session.read_json(evaluation["measurements"])
                save(name+"-measurements.json",measurements)
                require(evaluation["planned_workload_complete"] and evaluation["termination_confirmed"] and
                        evaluation["outcome"] in ("improved","regressed","unchanged") and not evaluation["adopted"],
                        name+" workload not qualified")
                require(measurements["planned_cases"]==256 and len(measurements["observations"])==256,name+" wrong extent")
                for i,row in enumerate(measurements["observations"]):
                    require(row["index"]==i and row["arguments"]==[i],name+" workload order")
                    for arm in ("baseline","candidate"):
                        for lane in ("native","vm"):
                            r=row[arm+"_"+lane]
                            require(r["status"]=="returned" and r["values"]==[(i+7)&255] and not r.get("mismatch",False),
                                    name+" behavior mismatch")
                return {"evaluation":evaluation,"baseline_native_ns":int(measurements["native_runs"]["baseline"]["total_native_ns"]),
                        "candidate_native_ns":int(measurements["native_runs"]["candidate"]["total_native_ns"])}
            return step("evaluation",name+".evaluation",observed)
        fixed=qualify("fixed")
        qualified={"fixed":fixed}
        fixed["measurement"],fixed["evaluation_ns"]=evaluate("fixed",fixed,fixed)
        report["qualified"]["fixed"]=fixed
        # Explicitly test an illegal overlapping allocation and an attempted
        # receipt substitution against the unchanged verifier/emitter owner.
        def invalid_proof():
            ref=session.artifact(candidates["invalid"])
            response=client.call("hia_verify",session.arguments(candidate=program,base_program=None,
                validation_profile=session.profiles["validation"],subject=subject(ref),claims=["lowering_refinement"]),expected_status=None)
            require(response["status"]=="rejected" or not proven(response["result"]),"invalid plan received a proof")
            return ref,response
        (badref,badproof),_=step("verification","invalid.proof",invalid_proof,status="rejected")
        def invalid_emit():
            result=client.call("hia_emit",session.arguments(candidate=program,backend_profile=session.backend,
                output_kind="shared",codegen=codegen(badref,fixed["proof"]["verification_receipt"]),
                verification_receipts=[]),expected_status=None)
            require(result["status"]=="rejected","invalid plan emitted using mismatched receipt")
            return result
        refusal,_=step("emission","invalid.receipt",invalid_emit,status="rejected")
        report["excluded_plan"]={"id":"invalid","claimed_optimistic_remaining_cost_ns":0,
                                 "proof_refusal":badproof,"emit_refusal":refusal,"utility_input":False}
        for name in ("leaf","saved"):
            item=qualify(name)
            item["measurement"],item["evaluation_ns"]=evaluate(name,fixed,item)
            qualified[name]=item
            report["qualified"][name]=item
        def restore():
            build=session.emit(program,codegen=codegen(fixed["ref"],fixed["proof"]["verification_receipt"]))
            encoded=session.encoding(program,build)
            require(proven(encoded) and session.read(build["native_artifact"])==(args.output/"fixed.elf").read_bytes(),
                    "local incumbent restoration bytes/proof changed")
            return {"build":build,"encoding":encoded}
        rollback,rollback_ns=step("rollback","restore.rehearsal",restore)
        report["rollback_rehearsal"]={"wall_ns":rollback_ns,"result":rollback,"scope":"local re-emit/reverify; not deployed rollback"}
        samples=[x["measurement"]["baseline_native_ns"] for x in qualified.values()]
        samples.append(fixed["measurement"]["candidate_native_ns"])
        baseline_ns=sorted(samples)[len(samples)//2]
        drift_ns=max(samples)-min(samples)
        for generation,horizon in enumerate(HORIZONS,1):
            macro_obj={"horizon_batches":horizon,"workload":workload,"size_price_ns_per_byte":SIZE_PRICE_NS_PER_BYTE,
                       "uncertainty":"observed max-min baseline batch drift; not a confidence interval",
                       "cost":"fresh proof+emit+encoding+evaluation+local restore+size price+native batch time; retain fixed needs no transition"}
            costs={}
            for name,item in qualified.items():
                transition=0 if name=="fixed" else sum(item[k] for k in ("proof_ns","emit_ns","encoding_ns","evaluation_ns"))+rollback_ns
                batch=baseline_ns if name=="fixed" else item["measurement"]["candidate_native_ns"]
                costs[name]={"transition_ns":transition,"size_cost_ns":item["size"]*SIZE_PRICE_NS_PER_BYTE,
                             "future_use_ns":horizon*batch,"uncertainty_ns":0 if name=="fixed" else horizon*drift_ns}
                costs[name]["remaining_cost_ns"]=sum(costs[name][k] for k in ("transition_ns","size_cost_ns","future_use_ns"))
            gap("gap.policy."+str(generation))
            state={"schema":STATE_SCHEMA,"context_sha256":session.context["sha256"],"objective_sha256":digest(macro_obj),
                   "agent_sha256":sha256(Path(__file__).read_bytes()).hexdigest(),"installation":service.identities,
                   "generation":generation,"budget":{"wall_ns":BUDGET_NS,"model_tokens":0},
                   "ledger":deepcopy(ledger),"stop_remaining_ns":costs["fixed"]["remaining_cost_ns"],
                   "plans":[{"id":name,"actions":["verify","emit","evaluate","use","rollback","stop"],
                             "remaining_cost_ns":costs[name]["remaining_cost_ns"],"uncertainty_ns":costs[name]["uncertainty_ns"],
                             "model_tokens":0,"support_sha256":digest(item)} for name,item in qualified.items() if name!="fixed"]}
            require(all(row["id"]!="invalid" for row in state["plans"]),"unverified plan entered ranking")
            # Same state to native and ordinary controllers. Both costs are
            # charged once in the later state/ledger, not nested twice.
            ordinary=advise_ordinary(wire(state))
            native=advise_macro(wire(state))
            for ctl,advice in (("ordinary",ordinary),("native",native)):
                entry=deepcopy(advice["ledger_entry"])
                entry["id"]="controller."+ctl+"."+str(generation)
                ledger.append(entry)
            require(not ordinary["execution_authorized"] and not native["execution_authorized"],"controller acquired authority")
            require(native["status"]=="BLOCKED" and not native["native_ndu_evaluated"],"unexpected native bridge result")
            chosen="fixed" if ordinary["selected_id"]=="abstain" else ordinary["selected_id"]
            require(chosen in qualified,"controller selected unqualified plan")
            report["policy"].append({"objective":macro_obj,"state":state,"costs":costs,"ordinary":ordinary,"native":native,"selected":chosen})
        chosen=report["policy"][-1]["selected"]
        report["followup"],_=evaluate("followup",fixed,qualified[chosen])
        report["followup"]["selected"]=chosen
        require(not any(r["tool"] in {"hia_adopt","hia_rollback"} for r in client.records),"unexpected slot mutation")
        gap("gap.final")
        report["status"]="completed"
      except BaseException as e:
        report["status"]="failed"
        report["failure"]=str(e)
        raise
      finally:
        report["ledger"]=ledger
        report["observed_wall_ns"]=time.monotonic_ns()-trial_start
        report["charged_wall_ns"]=sum(row["wall_ns"] for row in ledger)
        report["unassigned_report_tail_ns"]=report["observed_wall_ns"]-report["charged_wall_ns"]
        save("report.json",report)
        if client is not None:
            save("records.json",client.records)
        if service is not None:
            service.close()
    print(json.dumps({"status":report["status"],"qualified":{k:{"size":v["size"],"native_ns":v["measurement"]["candidate_native_ns"]} for k,v in report["qualified"].items()},
                      "selected":[x["selected"] for x in report["policy"]],"followup":report["followup"]},indent=2))
if __name__=="__main__":
    main()
