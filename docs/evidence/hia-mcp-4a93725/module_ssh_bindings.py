"""Verify original controller receipts against the separate Linux Worker's own files.

Run after completion on the Worker. No Worker, compiler or generated object is
launched. Only the fixed input programs and retained records are read.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys


def require(condition, why):
    if not condition:
        raise ValueError(why)


def sha(data):
    return sha256(data).hexdigest()


def wire(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False,
                      ensure_ascii=False).encode()


class Artifacts:
    def __init__(self, directory):
        self.directory = directory

    def read(self, ref):
        pin = ref["sha256"]
        require(re.fullmatch("[0-9a-f]{64}", pin), "bad artifact name")
        path = self.directory / pin
        require(path.is_file() and not path.is_symlink() and path.stat().st_size <= 8 << 20, "artifact")
        raw = path.read_bytes()
        require(sha(raw) == pin, "changed artifact")
        return raw

    def read_json(self, ref):
        return json.loads(self.read(ref))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("m3", "core", "json"))
    parser.add_argument("--checkout", required=True, type=Path)
    parser.add_argument("--worker-root", required=True, type=Path)
    parser.add_argument("--reports", required=True, type=Path)
    args = parser.parse_args()
    h = args.checkout.resolve(strict=True)
    rev = subprocess.check_output(["git", "-C", str(h), "rev-parse", "HEAD"], text=True).strip()
    require(rev == "4a937257d1763cead7844c905743bd5203fd2ba9"
            and not subprocess.check_output(["git", "-C", str(h), "status", "--porcelain"]), "source")
    sys.path.insert(0, str(h))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    from tools.hia_word_memory_cases import owned_program
    from experiments.hia_compiler_modules_v9_worker.run_mcp_qualification import (
        native_core_observations, native_json_observations)

    stage = args.stage
    root = args.worker_root / stage
    ledger = (args.reports / ("module_" + stage + "_receipts.json")).read_bytes()
    receipts = json.loads(ledger)
    summary = (args.reports / ("module_" + stage + ".json")).read_bytes()
    trial = json.loads(summary)
    require(trial["stage"] == stage == receipts["stage"] and receipts["trial_sha256"] == sha(summary)
            and trial["status"] == receipts["status"] == "PASS", "summary binding")
    packet = (root / "packet.json").read_bytes()
    profile = json.loads(packet)["config"]["hia_worker"]
    profile_pin = sha(wire(profile))
    require(sha(packet) == trial["packet_sha256"]
            and profile["selfhost_compiler_sha256"] == trial["manifest_sha256"], "profile binding")
    records = {}
    for path in (root / "owner/jobs").iterdir():
        terminal = json.loads((path / "exit.json").read_bytes())
        require(terminal["output_complete"] and terminal["output_durable"]
                and not terminal["timed_out"] and not terminal["cancelled"]
                and terminal["exit_code"] == 0 and not (path / "stderr.log").read_bytes(),
                "terminal record")
        req = json.loads((path / "stdin.bin").read_bytes())
        raw = (path / "stdout.log").read_bytes()
        wr = json.loads(raw)
        pin = req.pop("request_sha256")
        require(sha(raw) not in records and pin == sha(wire(req)) == wr["request_sha256"]
                and req["profile_sha256"] == wr["profile_sha256"] == profile_pin
                and req["schema"] == "hia-agent-worker-request-v1"
                and wr["schema"] == "hia-agent-worker-report-v1"
                and wr["complete"] is True and wr["response"]["status"] == "completed"
                and req["tool"] == wr["tool"] and all(profile[k] == wr[k] for k in
                    ("worker_sha256", "backend_sha256", "catalog_sha256")), "Worker identity")
        records[sha(raw)] = (req["tool"], req["arguments"], wr["response"]["result"])
    ordered = receipts["original_reports"]
    require(set(records) == {r["report_sha256"] for r in ordered} and len(records) == trial["retained_jobs"]
            and len(ordered) == trial["original_calls"], "independent controller inventory")
    session = Artifacts(root / "worker/artifacts")
    by_subject = []
    for row in ordered:
        tool, body, result = records[row["report_sha256"]]
        require(row["tool"] == tool, "ledger ordering")
        if tool == "hia_describe":
            by_subject.append({})
        if tool in ("hia_candidate", "hia_emit", "hia_verify"):
            key = tool if tool != "hia_verify" else body["claims"][0]
            require(key not in by_subject[-1], "duplicate operation")
            by_subject[-1][key] = (body, result)
    programs = [("word", verify_program(owned_program())),
                ("complete", assemble_program((h / "examples/hia_bootstrap/selfhost.hepta").read_bytes()))]
    require(len(by_subject) == len(programs), "subject count")
    evidence = {}
    for (label, program), calls in zip(programs, by_subject):
        imported_args, imported = calls["hia_candidate"]
        source = imported_args["change"]["source"]
        candidate = imported["candidate"]
        admitted = calls["core_admission"][1]
        emitted = calls["hia_emit"][1]
        encoded = calls["encoding_check"][1]
        built = session.read_json(emitted["build_receipt"])
        proof = session.read_json(encoded["checks"][0]["evidence_artifact"])
        obj = session.read(emitted["native_artifact"])
        expected = trial["subjects"][label]
        require(program.canonical_bytes == session.read(source) == session.read(candidate)
                and program.sha256 == expected["core_sha256"]
                and sha(obj) == expected["object_sha256"] and len(obj) == expected["object_bytes"]
                and emitted["native_execution_observed"] is False and emitted["adopted"] is False
                and proof["method"] == "complete_native_rederivation" and proof["bytes_equal"] is True
                and proof["object_identity_equal"] is True, "retained object or source")
        original = built["native_build"]["producer_receipt"]
        repeated = proof["native_build"]["producer_receipt"]
        for entry in (original, repeated):
            require(entry["module_installation"]["manifest_sha256"] == trial["module_manifest_sha256"]
                    and entry["module_installation"]["linked_image_sha256"] == trial["compiler_sha256"]
                    and entry["artifact_sha256"] == sha(obj) and entry["core_sha256"] == program.sha256,
                    "module lineage")
        row = dict(object_sha256=sha(obj), build_sha256=emitted["build_receipt"]["sha256"],
                   encoding_sha256=encoded["checks"][0]["evidence_artifact"]["sha256"],
                   core_observations=0, json_observations=0)
        if stage in ("core", "json"):
            composition = original["native_core_installation"]
            if stage == "core":
                require(composition["manifest_sha256"] == trial["manifest_sha256"], "Core manifest")
            core = native_core_observations(session, admitted, built, proof, program, composition)
            row.update(core_observations=3, core_binding_sha256=sha(wire(core)))
            if stage == "json":
                selected = original["native_json_installation"]
                require(selected["manifest_sha256"] == trial["manifest_sha256"]
                        and selected["native_core_installation"] == composition, "JSON manifest")
                raw = native_json_observations(session, imported, admitted, built, proof, program,
                                              candidate, source, selected)
                row.update(json_observations=3, json_binding_sha256=sha(wire(raw)))
        evidence[label] = row
    report = dict(stage=stage, hepta=rev, retained_jobs=len(records), status="PASS", subjects=evidence,
                  trial_sha256=sha(summary), receipts_sha256=sha(ledger), object_invocations=0)
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
