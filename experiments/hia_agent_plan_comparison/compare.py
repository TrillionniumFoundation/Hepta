"""Compare two checked x86-64 emissions of one Core through local Agent tools."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from hepta.hia_agent_service import HIAAgentService
from tools.hia_agent_native_qualification import (
    Session, ToolClient, add_assembly_v2, exhaustive_u8_workload,
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def proved(checks):
    require(len(checks["checks"]) == 1 and checks["checks"][0]["status"] == "proved",
            "required check did not establish its claim")
    return checks["checks"][0]


def explicit_plan(session, program):
    plan = {
        "schema": "hepta.hia.agent.machine-plan.v5", "core_sha256": program["sha256"],
        "block_order": {}, "function_order": ["transform"], "function_alignment": 1,
        "scratch_registers": {"r10": "r10", "r11": "r11"},
        "instruction_selection": {"move_immediate": "mov32_if_exact",
                                  "alu_immediate": "imm8_if_exact", "scalar_select": "branch"},
        "value_registers": {"transform": {"x": "r8", "increment": "r9"}},
    }
    supported = session.manifest["selected_capabilities"]["backend"]["machine_plan_schemas"]
    require(plan["schema"] in supported, "selected backend does not advertise machine-plan.v5")
    selection = {"plan_profile": session.profiles["plan"], "plan": session.artifact(plan)}
    checked = session.verify(program, claims=["lowering_refinement"], subject={
        "kind": "agent_machine_plan", "backend_profile": session.backend, **selection})
    evidence = session.read_json(proved(checked)["evidence_artifact"])
    require(evidence["implicit_optimizer_used"] is False, "unexpected implicit optimizer")
    return ({"kind": "agent_plan", **selection, "verification_receipt": checked["verification_receipt"]},
            {"request": plan, "canonical_frame_bytes": evidence["canonical_frame_bytes"],
             "planned_frame_bytes": evidence["planned_frame_bytes"]})


def measure_image(session, program, built, path):
    require(built["candidate"] == program and built["codegen_backend"] == "hia-direct"
            and not built["llvm_codegen_used"] and not built["external_assembler_used"]
            and built["linker_used"], "unexpected code generator or input")
    encoded = session.encoding(program, built)
    proved(encoded)
    refined = session.verify(program, claims=["lowering_refinement"], subject={
        "kind": "native_artifact", "backend_profile": session.backend,
        "native_artifact": built["native_artifact"], "build_receipt": built["build_receipt"]})
    check = proved(refined)
    evidence = session.read_json(check["evidence_artifact"])
    image = session.read(built["native_artifact"])
    validation = evidence["validation"]
    binding = evidence["artifact_binding"]
    require(evidence["method"] == "independent_safe_core_machine_validation"
            and validation["checker"]["producer_reemission_used"] is False
            and validation["claims"]["all_input_refinement_in_independent_model"] is True
            and binding["candidate_core_sha256"] == program["sha256"]
            and binding["final_image_sha256"] == sha256(image).hexdigest()
            and binding["build_receipt"] == built["build_receipt"],
            "independent proof is missing or bound to another image")
    obligations = validation["obligations"]
    require(len(obligations) == 5 and all(row["result"] == row["expected"] for row in obligations),
            "incomplete scalar proof obligations")
    path.write_bytes(image)
    sizes = subprocess.check_output(["size", "-A", str(path)], text=True, timeout=10)
    text_size, = [int(line.split()[1]) for line in sizes.splitlines() if line.split()[:1] == [".text"]]
    return ({"image_sha256": binding["final_image_sha256"], "object_sha256": binding["object_sha256"],
             "shared_bytes": len(image), "text_bytes": text_size, "encoding_check": "proved",
             "proof_profile": evidence["profile"], "solver": evidence["solver"]["version"],
             "checks": [{"name": row["name"], "result": row["result"]} for row in obligations]},
            [encoded["verification_receipt"], refined["verification_receipt"]])


def compare(session, directory):
    source = add_assembly_v2(optimized=True)
    objective = {"schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
                 "required_claims": ["core_admission", "encoding_check", "lowering_refinement"],
                 "allow_unchanged": True, "min_improvement_ratio": 0.0, "require_net_benefit": True}
    session.freeze(exhaustive_u8_workload(), objective=objective)
    program = session.import_program(source, format="hia-asm.v2")
    admitted = session.verify(program)
    proved(admitted)
    core = admitted["verification_receipt"]
    plan, choices = explicit_plan(session, program)
    canonical = session.emit(program, receipts=[core])
    planned = session.emit(program, receipts=[core], codegen=plan)
    base, _ = measure_image(session, program, canonical, directory / "canonical.so")
    proposal, receipts = measure_image(session, program, planned, directory / "planned.so")
    require(base["image_sha256"] != proposal["image_sha256"], "plan did not change the image")
    receipts.append(core)
    evaluation = session.evaluate(canonical, planned, receipts=receipts)
    measurements = session.read_json(evaluation["measurements"])
    require(evaluation["outcome"] in ("improved", "unchanged", "regressed")
            and evaluation["planned_workload_complete"] and evaluation["termination_confirmed"]
            and measurements["metric"] == "artifact_bytes"
            and int(measurements["baseline_value"]) == base["shared_bytes"]
            and int(measurements["candidate_value"]) == proposal["shared_bytes"],
            "incomplete or mismatched image measurements")
    for label, image in (("baseline", base), ("candidate", proposal)):
        report = measurements["native_runs"][label]["normal"]["report"]
        require(report["artifact_sha256"] == image["image_sha256"] and report["complete"]
                and report["completed_cases"] == len(report["observations"]) == 256
                and all(row["mismatch"] is False and row["status"] == "returned"
                        and row["values"] == [(x + 7) % 256]
                        for x, row in enumerate(report["observations"])), "u8 execution differs")
    costs = session.read_json(evaluation["full_cost_ledger"])
    require(costs["full_search_cost_complete"] is False and costs["net_optimization_benefit_proved"] is False,
            "experiment requires the incomplete external-cost control")
    slot = "local/plan-comparison"
    rejected = session.client.call("hia_adopt", session.arguments(
        target_slot=slot, expected_current={"generation": "0", "epoch": "0"},
        candidate_artifact=planned["native_artifact"], evaluation_receipt=evaluation["evaluation_receipt"],
        verification_receipts=receipts), expected_status="rejected")
    snapshot = session.client.result("hia_slot_status", session.arguments(context=False, target_slot=slot))
    reason = rejected["error"]["code"]
    expected = "E_HIA_EVALUATION_REQUIRED" if evaluation["outcome"] == "regressed" else "E_HIA_COST_INCOMPLETE"
    require(reason == expected and snapshot["present"] is False, "unexpected adoption or refusal")
    return {"schema": "hepta.experiment.agent-plan-comparison.v1", "mode": "in_process_domain_service",
            "installation": session.manifest["installation"], "source": source, "plan": choices,
            "canonical": base, "planned": proposal, "native_cases_each": 256,
            "objective": objective, "outcome": evaluation["outcome"], "adoption_refused": reason,
            "slot_present": snapshot["present"], "costs": {k: costs[k] for k in (
                "external_costs", "full_search_cost_complete", "net_optimization_benefit_proved",
                "native_child_wall_ns", "context_tool_wall_ns_before_evaluation", "evaluation_wall_ns_through_report")},
            "tool_calls": Counter(record["tool"] for record in session.client.records)}


if __name__ == "__main__":
    require(sys.platform == "linux" and platform.machine() == "x86_64", "Linux x86-64 required")
    with tempfile.TemporaryDirectory(prefix="hia-plan-comparison-") as root:
        directory = Path(root)
        service = HIAAgentService(directory / "state")
        try:
            result = compare(Session(ToolClient(service.call), prefix="plan-comparison"), directory)
        finally:
            service.close()
    print(json.dumps(result, sort_keys=True, indent=2))
