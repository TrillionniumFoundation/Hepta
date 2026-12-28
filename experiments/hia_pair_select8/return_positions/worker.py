"""Reproduce positional returns in separate pinned Worker processes on Linux."""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OBSERVATION = HERE.parent / "live_mcp" / "observation.json"
OBS_SHA = "a699ce483354d7fea56411c695cfb5572104076a51fd5cf6e385adcc0389b02b"
PINS = {
    "backend_sha256": "8308a2fe5cc0641e8504f6fd0cd18ba4e0d89bef3e6a409cd9fc026cc06b2fcc",
    "catalog_sha256": "e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9",
    "worker_sha256": "f02acaf23404ca69116cec3a1570d7162e6b870d6ac356be5733d80aa31d23d8",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def statuses(report):
    return {c["claim"]: c["status"] for c in report["checks"]}


def exercise(root):
    sys.path.insert(0, str(ROOT))
    from tools.qualify_hia_agent_buffer_lifecycle import PinnedWorker, Session, ToolClient, wire

    data = OBSERVATION.read_bytes()
    require(sha256(data).hexdigest() == OBS_SHA, "workload identity")
    observed = json.loads(data)
    out, inputs = root / "out", root / "inputs"
    out.mkdir(mode=0o700)
    inputs.mkdir(mode=0o700)
    worker = PinnedWorker(out, inputs)
    require(worker.identities == PINS, "installation changed")
    log = []

    def call(tool, arguments):
        expect = "r-" + sha256(wire({"tool": tool, "arguments": arguments})).hexdigest()
        response = worker.call(tool, arguments)
        require(response["request_id"] == expect, "service correlation")
        log.append([tool, response["status"]])
        return response

    client = ToolClient(call)
    session = Session(client, prefix="pair-select")
    require(session.manifest["installation"] == PINS, "discovery identity")
    session.freeze(observed["workload"])
    programs = observed["programs"]
    a = session.import_program(programs["source"]["assembly"], format="hia-asm.v1")
    claims = ["core_admission", "behavior_equivalence", "encoding_check"]
    objective = dict(observed["objective"], required_claims=claims)
    session.freeze(observed["workload"], baseline=a, objective=objective)
    alternative = programs["alternative"]["assembly"]
    b = session.import_program(alternative, format="hia-asm.v1")
    wrong = session.import_program(alternative.replace("ret(x)", "ret(y)"), format="hia-asm.v1")
    bad = session.verify(wrong, base=a, claims=claims[:2])
    require(statuses(bad) == {"core_admission": "proved", "behavior_equivalence": "refuted"}, "wrong value")
    pa, pb = session.verify(a), session.verify(b)
    require(statuses(pa) == statuses(pb) == {"core_admission": "proved"}, "admission")
    proof = session.verify(b, base=a, claims=claims[:2])
    require(statuses(proof) == dict.fromkeys(claims[:2], "proved"), "equivalence")
    ref = next(c["evidence_artifact"] for c in proof["checks"] if c["claim"] == claims[1])
    evidence = session.read_json(ref)
    require(evidence["solver"]["version"] == "4.15.4" and evidence["status"] == "verified"
            and evidence["base_sha256"] == programs["source"]["core"]
            and evidence["candidate_sha256"] == programs["alternative"]["core"], "checker inputs")
    item, = evidence["obligations"]
    require(item["result"] == "unsat" and item["observed"] == ["result"]
            and item["candidate_observed"] == ["x"]
            and item["smt2_sha256"] == sha256(item["smt2"].encode()).hexdigest(), "return binding")
    left = session.emit(a, receipts=[pa["verification_receipt"]])
    right = session.emit(b, receipts=[proof["verification_receipt"]])
    encoding = session.encoding(b, right)
    require(statuses(encoding) == {"encoding_check": "proved"}, "encoding")
    missing = client.call("hia_evaluate", session.arguments(
        baseline_artifact=left["native_artifact"], candidate_artifact=right["native_artifact"],
        build_receipt=right["build_receipt"], verification_receipts=[
            pb["verification_receipt"], encoding["verification_receipt"]]), expected_status="rejected")
    require(missing["error"]["code"] == "E_HIA_CLAIM_REQUIRED"
            and "behavior_equivalence" in missing["error"]["message"], "missing behavior receipt")
    evaluation = session.evaluate(left, right, receipts=[
        proof["verification_receipt"], encoding["verification_receipt"]])
    require(all(evaluation[k] is True for k in ("report_complete", "planned_workload_complete",
            "termination_confirmed")) and evaluation["adopted"] is False, "evaluation incomplete")
    measure = session.read_json(evaluation["measurements"])
    require(len(measure["observations"]) == len(observed["workload"]["cases"]) == 8, "cases")
    for row, case in zip(measure["observations"], observed["workload"]["cases"], strict=True):
        require(row["arguments"] == case["arguments"], "workload")
        for path in ("baseline_vm", "candidate_vm", "baseline_native", "candidate_native"):
            require(row[path]["status"] == "returned" and row[path]["values"] == [case["arguments"][0]], path)
    require(len(log) == worker.sequence, "request count")
    return dict(schema="hia.experiment.scalar-returns.worker.v1", status="PASS", installation=PINS,
                checker=evidence["checker_sha256"], solver=evidence["solver"]["version"],
                observation_sha256=OBS_SHA, driver_sha256=sha256(Path(__file__).read_bytes()).hexdigest(),
                base=evidence["base_sha256"], candidate=evidence["candidate_sha256"],
                verified=statuses(proof), negative=statuses(bad), missing=missing["error"]["code"],
                return_obligation={k: v for k, v in item.items() if k != "smt2"}, encoding=statuses(encoding),
                cases=8, checked_results=32, objective=objective, outcome=evaluation["outcome"],
                baseline_bytes=measure["baseline_value"], candidate_bytes=measure["candidate_value"],
                adopted=False, deployment_authority=False, workers=worker.sequence, requests=log,
                python=platform.python_version(), machine=platform.machine())


def main():
    require((platform.system(), platform.machine()) == ("Linux", "x86_64"), "requires Linux x86-64")
    with TemporaryDirectory(prefix="hia-proof-") as path:
        root = Path(path).resolve()
        os.environ.clear()
        os.environ.update(PATH="/usr/bin:/bin", HOME=str(root), TMPDIR=str(root), LC_ALL="C.UTF-8")
        command = [sys.executable, "-B", "-E", "-s", "-m", "hepta.hia_agent_worker", "--installation-manifest"]
        manifest = subprocess.check_output(command, cwd=ROOT, timeout=45)
        require(json.loads(manifest) == PINS, "requires the matching checkout")
        print(json.dumps(exercise(root), sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
