"""Re-evaluate the archived affine v1 examples via a new, isolated Runtime pair."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

RUNTIME = "a49934aa59a7fc5a34ca39473e5a326a0d05ec67"
HEPTA = "cb9167f7ccb31016b0b93e3b73fe09821dc56a27"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def require(value, message):
    if not value:
        raise RuntimeError(message)


def main(workspace, executable_hash, name):
    os.umask(0o077)
    d = Path(workspace).resolve(strict=True)
    runtime = d / "word-runtime"
    hepta = d / "word"
    executable = d / "freeze-build/debug/hepta-runtime"
    require(sys.flags.isolated and sys.dont_write_bytecode and name.isalnum(), "private test only")
    require(digest(executable) == executable_hash, "Runtime binary changed")
    driver = runtime / "tests/hia_scalar_call_mcp_integration.py"
    raw = driver.read_bytes()
    require(raw == subprocess.check_output(
        ["git", "--no-replace-objects", "-C", runtime, "show", RUNTIME + ":tests/" + driver.name]),
        "driver mismatch")
    ns = {"__file__": str(driver), "__name__": "checked_scalar_driver"}
    exec(compile(raw, str(driver), "exec"), ns)
    support, common, _ = ns["load_reviewed_support"](runtime, RUNTIME)
    args = SimpleNamespace(environment_profile="private-local-ssh-v1",
        allow_private_local_sshd=True, private_local_root=d, allow_disposable_sshd=False)
    require(support.private_local_workspace(args, os.environ) == d, "wrong fixture")
    sources = [support.source_identity(root, pin) for root, pin in ((runtime, RUNTIME), (hepta, HEPTA))]
    output = d / name
    private = d / (name + ".private")
    inputs = output / "inputs"
    for path in (output, private, inputs):
        path.mkdir(mode=0o700)
    env = common.preserved_environment(os.environ)
    inventory = support.prepare_source_imports([hepta, runtime], private / "import-cache")
    sys.path.insert(0, str(hepta))
    from tools.hia_agent_native_qualification import ToolClient, Session, campaign_binding
    from tools.hia_agent_native_transport import MCPStdio
    pair = json.loads((runtime / "config/hia-source-pair.json").read_bytes())
    observed = subprocess.check_output([sys.executable, "-B", "-E", "-s", "-m",
        "hepta.hia_agent_worker", "--installation-manifest"], cwd=hepta, timeout=30)
    pins = json.loads(observed)
    ns["validate_pins"](pins, hepta, runtime)
    require(pins == pair["default_worker_installation"] and pair["hepta_source_sha"] == HEPTA, "wrong pair")
    ssh = support.private_local_ssh_fixture(runtime, RUNTIME, private, output, env)
    cp = private / "runtime.json"
    command = [str(executable), "mcp", "--path", str(output), "--runtime-config", str(cp)]
    result = {"sources": sources, "installation": pins, "binary_sha256": executable_hash,
              "default_hosted_worker": True, "production_deployed": False,
              "native_helper_installed": False, "model_learning_measured": False}

    def check():
        ssh.check_selection()
        require([support.source_import_inventory(r) for r in (hepta, runtime)] == inventory,
                "changed source imports")
        require(digest(executable) == executable_hash, "Runtime binary drift")

    def journal(event):
        with (output / "journal.jsonl").open("a") as handle:
            handle.write(json.dumps(event) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        if event["phase"] == "response":
            print(event["sequence"], event["tool"], event["response"].get("status"), flush=True)

    transport = None
    try:
        ssh.start()
        config = ns["runtime_configuration"](hepta=hepta, runtime_source=runtime, output=output,
            private=private, inputs=inputs, target=ssh.target, pins=pins, python=sys.executable)
        # Select the unmodified ordinary hosted Worker. No optional execution owner.
        del config["hia_worker"][ns["FIELD"]]
        config["hosts"]["loopback"]["ssh_config_file"] = str(ssh.ssh_config_file)
        ns["write_json"](cp, config)

        def call(tool, arguments):
            check()
            response = transport.call(tool, arguments)
            check()
            return response

        transport = MCPStdio(command, cwd=runtime, env=ssh.env, timeout=180)
        client = ToolClient(call, journal=journal)
        require(set(client.tools) <= {t["name"] for t in transport.list_tools()}, "missing tools")
        binding = campaign_binding("affine-v1-" + name)
        session = Session(client, prefix=binding["request_prefix"])
        archive = hepta / "docs/evidence/hia-audit-20261206/mcp-cold-onboarding"
        files = {k: (archive / (k + ".hepta")).read_text()
                 for k in ("baseline", "candidate", "negative")}
        workload, objective, cost = [json.loads((archive / (k + ".json")).read_bytes())
                                     for k in ("workload", "objective", "cost-policy")]
        require(len(workload["cases"]) == 256 and all(
            c == {"function": "affine", "arguments": [i],
                  "expected": {"status": "returned", "values": [(3*i+1) % 256]}}
            for i, c in enumerate(workload["cases"])), "workload drift")
        budget = {"max_candidates": 3, "max_memory_bytes": "134217728", "max_total_wall_ms": 720000,
                  "max_native_wall_ms": 120000, "cost_policy": session.artifact(cost)}
        session.freeze(workload, budget=budget)
        baseline = session.import_program(files["baseline"], format="hia-asm.v1")
        session.freeze(workload, baseline=baseline, objective=objective, budget=budget)
        candidate = session.import_program(files["candidate"], format="hia-asm.v1")
        negative = session.import_program(files["negative"], format="hia-asm.v1")
        base_proof = session.verify(baseline)
        eq = session.verify(candidate, base=baseline, claims=["core_admission", "behavior_equivalence"])
        neq = session.verify(negative, base=baseline, claims=["core_admission", "behavior_equivalence"])
        def statuses(report):
            return {r["claim"]: r["status"] for r in report["checks"]}
        require(statuses(base_proof) == {"core_admission": "proved"}, "baseline")
        require(statuses(eq) == {"core_admission": "proved", "behavior_equivalence": "proved"},
                "affine equivalence")
        require(statuses(neq) == {"core_admission": "proved", "behavior_equivalence": "refuted"},
                "expected a refutation")
        bad = next(r for r in neq["checks"] if r["claim"] == "behavior_equivalence")
        detail = session.read_json(bad["evidence_artifact"])
        require(detail.get("counterexample") is not None, "missing counterexample")
        left = session.emit(baseline, receipts=[base_proof["verification_receipt"]])
        right = session.emit(candidate, receipts=[eq["verification_receipt"]])

        def machine_proof(program, build):
            report = session.verify(program, subject={"kind": "native_artifact",
                "backend_profile": session.backend, "native_artifact": build["native_artifact"],
                "build_receipt": build["build_receipt"]}, claims=["encoding_check", "lowering_refinement"])
            require(statuses(report) == {"encoding_check": "proved", "lowering_refinement": "proved"},
                    "independent final machine check: " + str(statuses(report)))
            return report

        left_proof = machine_proof(baseline, left)
        right_proof = machine_proof(candidate, right)
        evaluation = session.evaluate(left, right, receipts=[
            eq["verification_receipt"], right_proof["verification_receipt"]])
        require(evaluation["planned_workload_complete"] and evaluation["termination_confirmed"],
                "native workload incomplete")
        measurements = session.read_json(evaluation["measurements"])
        result.update(inputs={k: sha256(v.encode()).hexdigest() for k, v in files.items()},
                      workload_cases=len(workload["cases"]), completed=True,
                      baseline=statuses(base_proof), candidate=statuses(eq), negative=statuses(neq),
                      negative_evidence={k: detail.get(k) for k in
                          ("method", "counterexample", "before", "after")},
                      baseline_native=statuses(left_proof), candidate_native=statuses(right_proof),
                      baseline_elf=left["native_artifact"]["sha256"],
                      candidate_elf=right["native_artifact"]["sha256"],
                      outcome=evaluation["outcome"], adoption_requested=False,
                      artifact_bytes=[measurements[k + "_value"] for k in ("baseline", "candidate")],
                      total_calls=len(client.records), driver_sha256=digest(Path(__file__)))

    finally:
        try:
            if transport is not None:
                transport.close()
        finally:
            errors = ssh.close()
            require(not errors, "private fixture cleanup incomplete")
    result["journal_sha256"] = digest(output / "journal.jsonl")
    result["private_fixture_closed"] = True
    ns["write_json"](output / "summary.json", result)
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
