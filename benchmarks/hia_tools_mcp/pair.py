"""Compare historical affine proposals and a new edit on private, disposable agent state."""
from __future__ import annotations

from collections import Counter
from contextlib import ExitStack, closing
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_compiler_producer import (
    compiler_producer_scope, SELFHOST_SCALAR_SHARED_DELIVERY, SELFHOST_SCALAR_SHARED_EXECUTION,
)
from tools.hia_agent_native_qualification import Session, ToolClient

FIX = ROOT / "docs/evidence/hia-audit-20261206/mcp-cold-onboarding"
HERE = Path(__file__).resolve().parent


def digest(raw):
    return sha256(raw).hexdigest()


def require(ok, label):
    if not ok:
        raise ValueError(label)


def load(path):
    return json.loads(path.read_bytes())


def sources():
    items = {key: (FIX / (key + ".hepta")).read_text() for key in ("baseline", "candidate", "negative")}
    items["multiply"] = (HERE / "multiply.hepta").read_text()
    return items


def run(service, native, mcp):
    programs = sources()
    client = ToolClient(service.call)
    s = Session(client, prefix="affine")
    workload = load(FIX / "workload.json")
    cost = load(FIX / "cost-policy.json")
    objective = load(FIX / "objective.json")
    require(len(workload["cases"]) == 256, "size")
    for i, case in enumerate(workload["cases"]):
        require(case == {"function":"affine", "arguments":[i],
                        "expected":{"status":"returned","values":[(3*i+1) % 256]}}, "workload")
    if native:
        objective["required_claims"] = ["core_admission", "behavior_equivalence", "lowering_refinement"]
    s.freeze(workload, budget={"max_total_wall_ms":720000})
    baseline = s.import_program(programs["baseline"], format="hia-asm.v1")
    budget = dict(max_candidates=3, max_memory_bytes="134217728", max_native_wall_ms=120000,
                  max_total_wall_ms=720000, cost_policy=s.artifact(cost))
    s.freeze(workload, baseline=baseline, objective=objective, budget=budget)
    out = dict(schema="hepta.audit.affine-assembly.v1", producer="selfhost" if native else "hosted",
               sources={k:digest(v.encode()) for k,v in programs.items()}, objective=objective,
               workload=digest((FIX / "workload.json").read_bytes()), candidates={}, production=False,
               slot="private-disposable", native_mcp=mcp is not None)
    keys = {"baseline":baseline}
    for k in ("candidate", "negative", "multiply"):
        keys[k] = s.import_program(programs[k], format="hia-asm.v1")
    builds, receipts = {}, {}
    for k, key in keys.items():
        ref = k == "baseline"
        checks = s.verify(key) if ref else s.verify(key, base=baseline,
                        claims=["core_admission","behavior_equivalence"])
        statuses = [x["status"] for x in checks["checks"]]
        print(k, statuses, flush=True)
        require(statuses == (["proved"] if ref else ["proved","refuted" if k=="negative" else "proved"]),
                "core " + k)
        row = out["candidates"][k] = dict(checks=statuses, emitted=False)
        verified = s.read_json(checks["verification_receipt"])
        if not ref:
            report = verified["checks"][1]
            value = s.read_json(report["evidence_artifact"])
            require(value["method"]=="finite_domain" and value["required"]==256, "domain")
            if k=="negative":
                require(value["before"] != value["after"],"witness")
            else:
                require(value["complete"] and value["checked"]==256,"finite equivalence")
            row["equivalence"]={p:value[p] for p in ("checked","required","complete","transcript_sha256",
                     "counterexample","before","after") if p in value}
        if k == "negative":
            continue
        built = s.emit(key, receipts=[checks["verification_receipt"]])
        builds[k] = built
        native_bytes = s.read(built["native_artifact"])
        br = s.read_json(built["build_receipt"])
        row.update(emitted=True, linked=digest(native_bytes), linked_bytes=len(native_bytes),
                   backend=built["codegen_backend"])
        if native:
            obj = s.read(br["native_build"]["object_artifact"])
            require(obj == mcp[k], "object differs from native MCP output " + k)
            row.update(object=digest(obj), object_bytes=len(obj), mcp_byte_match=True)
            proof = s.verify(key,subject=dict(kind="native_artifact",backend_profile=s.backend,
                native_artifact=built["native_artifact"],build_receipt=built["build_receipt"]),
                claims=["lowering_refinement"])
        else:
            proof = s.encoding(key, built)
        require([x["status"] for x in proof["checks"]] == ["proved"], "artifact proof")
        receipts[k] = [checks["verification_receipt"],proof["verification_receipt"]]
        row.update(proof=objective["required_claims"][-1])
        print(k, row["linked_bytes"], row["proof"], flush=True)
    evaluations = {}
    for k in ("candidate", "multiply"):
        ev = s.evaluate(builds["baseline"], builds[k], receipts=receipts[k])
        print("evaluation", k, ev["outcome"], ev["planned_workload_complete"], flush=True)
        require(ev["planned_workload_complete"], "evaluation")
        measured = s.read_json(ev["measurements"])
        stats = out["candidates"][k]
        stats.update(evaluation=ev["outcome"], workload_complete=True)
        require(ev["outcome"] in ("improved","unchanged","regressed") and
                measured["planned_cases"]==len(measured["observations"])==256 and
                int(measured["baseline_value"])==out["candidates"]["baseline"]["linked_bytes"] and
                int(measured["candidate_value"])==stats["linked_bytes"],"metric binding")
        stats["reference_cases"] = len(measured["observations"])
        ledger = s.read_json(ev["full_cost_ledger"])
        require(not ledger["net_optimization_benefit_proved"], "net cost claim")
        stats["net_benefit_proved"] = False
        if native:
            stats["runs"] = {}
            for label in ("baseline", "candidate"):
                child = measured["native_runs"][label]["normal"]
                report = child["report"]
                require(child["status"]=="returned" and report["completed_cases"]==256
                        and report["abi_probe_calls"]==1024 and report["full_rax_observed"]
                        and report["loaded_before"]==report["loaded_after"]
                        and report["loaded_before"]["exact_live_executable_bytes_observed"]
                        and report["validation"]["status"]=="smt_validated"
                        and len(child["execution_queries"])==5, "execution binding")
                outputs = []
                for i, obs in enumerate(report["observations"]):
                    require(not obs["mismatch"] and obs["values"] == [(3*i+1)%256] and
                            all(int(v)==obs["values"][0] for v in obs["abi_probe_rax"]), "RAX")
                    outputs.extend(obs["values"])
                require(len(outputs)==256,"case count")
                stats["runs"][label] = dict(completed=256, high_bit_probes=1024,
                    loaded_bytes=report["loaded_before"]["loaded_executable_bytes"],
                    loaded_stable=True, output_sha256=digest(bytes(outputs)),
                    proof=[v["result"] for v in report["validation"]["obligations"]])
        evaluations[k]=ev
    # The objective permits equality. Use a predeclared deterministic tie
    # break to test restoration, never as evidence of a measured advantage.
    selected = min(("multiply","candidate"),key=lambda k:out["candidates"][k]["linked_bytes"])
    best = evaluations[selected]
    if best["outcome"] in ("unchanged","improved"):
        adopted = client.result("hia_adopt",s.arguments(target_slot="affine",
            expected_current={"generation":"0","epoch":"0"},candidate_artifact=builds[selected]["native_artifact"],
            evaluation_receipt=best["evaluation_receipt"],verification_receipts=receipts[selected]))
        require(adopted["current"]==dict(generation="1",epoch="1"), "adoption")
        stale = client.call("hia_adopt",s.arguments(target_slot="affine",
            expected_current={"generation":"0","epoch":"0"},candidate_artifact=builds[selected]["native_artifact"],
            evaluation_receipt=best["evaluation_receipt"],verification_receipts=receipts[selected]),
            expected_status="rejected")
        old = service.acquire_slot("affine")
        try:
            rev = client.result("hia_rollback",s.arguments(target_slot="affine",
                expected_current=adopted["current"],retained_generation="0",reason="complete private replay"))
            require(rev["current"]==dict(generation="0",epoch="2"),"rollback")
            restored=service.acquire_slot("affine")
            try:
                calls=[]
                for lease,arg in ((old,255),(restored,0),(old,128)):
                    result = service.invoke_lease(lease,"affine",[arg])
                    require(result["status"]=="returned" and result["values"]==[(3*arg+1)%256]
                            and lease["generation"]==result["generation"], "retained lease")
                    calls.append([result["generation"],arg,result["values"][0]])
            finally:
                service.release_slot(restored)
        finally:
            service.release_slot(old)
        out["slot_test"] = dict(selected=selected, activated=adopted["current"],restored=rev["current"],calls=calls)
        out["slot_test"]["stale_request"] = stale["status"]
        retained = client.result("hia_slot_status",s.arguments(context=False,target_slot="affine"))
        require(retained["current"]==rev["current"] and
                retained["active_artifact"]==builds["baseline"]["native_artifact"],"slot status")
    out["counts"] = dict(Counter(rec["tool"] for rec in client.records))
    return out, builds["baseline"]["native_artifact"]


def assemble(exe):
    messages = []
    def add(method, params, rid):
        d = dict(jsonrpc="2.0",method=method, params=params)
        if rid is not None:
            d["id"] = rid
        messages.append(json.dumps(d,sort_keys=True).encode()+b"\n")
    add("initialize",dict(protocolVersion="2025-11-25",clientInfo=dict(name="pair",version="1"),capabilities={}),0)
    add("notifications/initialized",{},None)
    items=sources()
    for k,src in items.items():
        add("tools/call",dict(name="hia_assemble",arguments=dict(source=src,target="elf")),k)
    with tempfile.TemporaryDirectory() as d:
        reply=subprocess.run([exe,"mcp"],input=b"".join(messages),check=True,capture_output=True,
            timeout=20,env={"PATH":"","LANG":"C"},cwd=d)
        require(not reply.stderr and not list(Path(d).iterdir()),"MCP")
    values=list(map(json.loads,reply.stdout.splitlines()))
    require([r["id"] for r in values]==[0,*items.keys()],"order")
    return {r["id"]:bytes.fromhex(r["result"]["content"][0]["text"]) for r in values[1:]}


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--tools",type=Path)
    parser.add_argument("--tools-sha256")
    parser.add_argument("--cold",type=Path)
    parser.add_argument("--output",required=True,type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as d, ExitStack() as ctx:
        work=Path(d)
        mcp=None
        if args.cold:
            from tools.build_hia_core_json_cli import build
            require(digest(args.tools.read_bytes())==args.tools_sha256,"native tool")
            mcp=assemble(args.tools)
            inner=load(Path(load(args.cold)["nested_report"]))
            compiler=Path(inner["generations"][-1]["produced_image"])
            cli=build(work/"elf", compiler, args.cold, output_profile="elf")
            manifest=cli.parent/"compiler-manifest.json"
            ctx.enter_context(compiler_producer_scope(manifest,digest(manifest.read_bytes()),
                delivery_profile=SELFHOST_SCALAR_SHARED_DELIVERY,
                execution_profile=SELFHOST_SCALAR_SHARED_EXECUTION))
        state=work/"state"
        with closing(HIAAgentService(state)) as service:
            result, original=run(service,args.cold is not None,mcp)
        if "slot_test" in result:
            with closing(HIAAgentService(state)) as new:
                check=ToolClient(new.call)
                resumed=Session(check,prefix="restarted")
                snapshot=check.result("hia_slot_status",resumed.arguments(context=False,target_slot="affine"))
                require(snapshot["current"]==result["slot_test"]["restored"] and
                        snapshot["active_artifact"]==original,"cold restore")
                lease=new.acquire_slot("affine")
                try:
                    loaded=new.invoke_lease(lease,"affine",[254])
                    require(loaded["status"]=="returned" and loaded["values"]==[251]
                            and loaded["generation"]=="0","cold response")
                    result["slot_test"]["reopened_state"] = dict(argument=254,returned=251,generation="0")
                finally:
                    new.release_slot(lease)
        print(result.get("slot_test"),flush=True)
        with args.output.open("x") as f:
            json.dump(result,f,sort_keys=True,indent=2)
            f.write("\n")


if __name__=="__main__":
    main()
