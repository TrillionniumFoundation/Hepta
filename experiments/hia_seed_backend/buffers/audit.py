"""Audit retained official workload.v2 compiler results without reopening the service."""
from __future__ import annotations
import argparse
import base64
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess


def check(ok, label):
    if not ok:
        raise ValueError(label)


def digest(raw):
    return sha256(raw).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def audit(root, head, d):
    def git(*args):
        return subprocess.check_output(["git", "-C", root, *args], text=True).strip()

    def file(name):
        return read(d / name)

    check(git("rev-parse", "HEAD") == head and not git("status", "--porcelain"), "source status")
    q = file("qualification.json")
    check(q["status"] == "PASS_SCOPED_NONPRODUCTION_LIFECYCLE", "qualification")
    source = root / "examples/hia_bootstrap/selfhost.hepta"
    driver = root / "tools/qualify_hia_agent_buffer_lifecycle.py"
    check(q["compiler_source_sha256"] == digest(source.read_bytes()) ==
          "30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35", "compiler pin")
    w = q["frozen_workload"]
    check(w["schema"] == "hepta.hia.agent.workload.v2" and
          w["foreign_buffer_exports"] == [{"function":"f0", "max_buffer_bytes":1048576}], "borrowed profile")
    proof = {c["claim"]: c["status"] for name in ("verification","encoding","independent_machine_refinement")
             for c in q[name]["checks"]}
    check(proof == {"core_admission":"proved", "behavior_equivalence":"proved",
                   "encoding_check":"proved", "lowering_refinement":"unsupported"}, "claim scope")
    check(q["frozen_objective"]["required_claims"] == ["core_admission","behavior_equivalence","encoding_check"],
          "objective")
    check(q["candidate"]["sha256"] == q["baseline"]["sha256"] ==
          "9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e", "identical compiler Core")
    build = q["candidate_build"]
    compiler = build["native_artifact"]["sha256"]
    check(build["codegen_backend"] == "hia-direct" and build["linker_used"] and
          not build["external_assembler_used"] and not build["llvm_codegen_used"], "compiler path")
    check(q["baseline_build"]["native_artifact"]["sha256"] == compiler, "activation control")
    check(not q["production_adoption"] and not q["remote_mcp_endpoint_qualified"]
          and not q["universal_compiler_or_machine_refinement_proved"], "claim boundary")

    workers = []
    indices = sorted(d.glob("worker-*.request.json"))
    check(len(indices) == q["worker_calls"] == 25, "worker count")
    records = []
    for f in indices:
        req = read(f)
        out = read(f.with_suffix("").with_suffix(".stdout.json"))
        expected = req.pop("request_sha256")
        actual = digest(json.dumps(req, sort_keys=True, separators=(",",":"), ensure_ascii=False).encode())
        check(expected == actual == out["request_sha256"] and out["complete"] is True
              and out["schema"] == "hia-agent-worker-report-v1"
              and all(out[key] == req[key] for key in ("tool","catalog_sha256","profile_sha256"))
              and all(out[key] == v for key, v in q["installation"].items()), "worker correlation")
        workers.append((req["tool"], out["response"]))
        records.append(actual)
    check(workers[21][0] == workers[22][0] == "hia_adopt" and records[21] == records[22]
          and workers[21] == workers[22] and workers[21][1]["result"] == q["adoption"]
          and q["adoption_replay_identical"] is True, "adoption replay")
    check(workers[23][0] == "hia_rollback" and workers[23][1]["result"] == q["rollback"],
          "rollback tool")
    first = {"generation":"0", "epoch":"0"}
    adopted, rolled = q["adoption"], q["rollback"]
    check(adopted["previous"] == first and adopted["current"] == {"generation":"1","epoch":"1"}
          and rolled["previous"] == adopted["current"] and rolled["current"] == {"generation":"0","epoch":"2"}
          and rolled["future_calls_only"] and not rolled["past_effects_reversed"], "generations")
    check(q["consumer_processes"] == 6 and q["consumer_state_reopened_for_every_operation"]
          and not q["consumer_authority_database_copied"], "retained state")
    actions = []
    requests = []
    for f in sorted(d.glob("consumer-worker-*.request.json")):
        req = read(f)
        out = read(f.with_suffix("").with_suffix(".stdout.json"))
        check(out["action"] == req["action"] and out["request_sha256"] == digest(f.read_bytes()[:-1])
              and req["installation"] == out["installation"] == q["installation"]
              and req["worker_sha256"] == out["worker_sha256"] == digest(driver.read_bytes()), "consumer pins")
        actions.append((out["action"], out["status"], out["result"]))
        requests.append(req)
    check([a for a,_,_ in actions] == ["acquire","invoke","acquire","release","release","invoke"]
          and [s for _,s,_ in actions] == ["completed"]*5+["rejected"], "lease sequence")
    check(actions[0][2]["generation"] == "1" and actions[2][2]["generation"] == "0"
          and actions[3][2]["released"] and actions[4][2]["released"] and
          requests[1]["arguments"] == requests[5]["arguments"] and
          actions[-1][2] == q["released_lease"] == {"status":"rejected", "code":"E_HIA_LEASE"}, "lease scope")
    call = q["consumer_invocation"]
    check(call == actions[1][2] and call["values"] == [361] and call["termination_confirmed"]
          and call["generation"] == "1" and call["status"] == "returned", "retained invocation")
    sample = (d / "consumer-program.hepta").read_bytes()
    image = (d / "consumer-program.image.bin").read_bytes()
    check(digest(sample) == "03509aadbe4c3599f3ec2b5206b9b255648735fe3bd82df74da1b1c352a4b7e3", "sample")
    check(len(image) == 361 and digest(image) == q["consumer_image"]["sha256"] ==
          "f8d84b4da959e70490bd246d66bbbec650201407e42e6316d88c4377ef7fe048", "independent stdin compiler")
    retained = workers[-1][1]["result"]
    check(workers[-1][0] == "hia_read" and retained["encoding"] == "base64"
          and retained["artifact"] == call["buffers"][1]["artifact"], "retained reference")
    output = base64.b64decode(retained["content"], validate=True)
    check(output == image + b"\xa5" * (8192-len(image)) and digest(output) == call["buffers"][1]["sha256"],
          "all retained output bytes")

    m = q["measurements"]
    check(m["outcome"] == q["evaluation"]["outcome"] == "unchanged" and m["planned_workload_complete"]
          and m["planned_cases"] == len(w["cases"]) == 3 and q["evaluation"]["termination_confirmed"],
          "complete activation")
    rows = []
    for i, expected in enumerate((361,4294967295,4294967294)):
        reference = m["reference_runs"]["baseline"]["report"]["observations"][i]
        buffers = reference["buffers"]
        for who in ("baseline","candidate"):
            vm = m["reference_runs"][who]["report"]
            native = m["native_runs"][who]["normal"]
            check(vm["complete"] and native["report"]["complete"] and native["termination_confirmed"]
                  and native["report"]["artifact_sha256"] == compiler, "execution identities")
            for obs in (vm["observations"][i],native["report"]["observations"][i]):
                check(obs["status"] == "returned" and obs["values"] == [expected]
                      and obs["buffers"] == buffers, "native/VM agreement")
            check(native["buffer_snapshots"][i]["buffers"] == buffers, "parent buffer capture")
        if i == 0:
            check([{k:v for k,v in b.items() if k != "artifact"} for b in call["buffers"]] == buffers,
                  "retained invocation and evaluation differ")
        rows.append({"returned_u32": expected, "buffers": buffers})
    results = []
    for b, expected, row in zip((0,1,255),(4000000007,700000001,700000001),q["consumer_runs"],strict=True):
        check(row["input_sha256"] == row["output_sha256"] == digest(bytes([b])) and row["source_unchanged"]
              and row["abi_status"] == 0 and row["status"] == "returned"
              and row["core_u32"] == expected and row["image_sha256"] == digest(image), "compiled-program behavior")
        results.append({"input_byte":b,"returned_u32":expected,"output_byte":b})
    return {"schema":"hia.compiler-buffer-lifecycle-audit.v1", "qualification":q["status"],
            "commit":head, "tree":git("rev-parse","HEAD^{tree}"), "driver_sha256":digest(driver.read_bytes()),
            "qualification_sha256":digest((d/"qualification.json").read_bytes()), "wall_ns":q["wall_ns"],
            "compiler_source_sha256":digest(source.read_bytes()), "compiler_core_sha256":q["candidate"]["sha256"],
            "compiler_native_sha256":compiler, "compiler_native_bytes":m["candidate_value"], "claims":proof,
            "installation":q["installation"], "worker_calls":len(workers), "tool_counts":Counter(t for t,_ in workers),
            "consumer_processes":len(actions), "request_replay_identical":True,
            "context":w["schema"], "foreign_buffer_exports":w["foreign_buffer_exports"],
            "codegen_backend":build["codegen_backend"], "linker_used":build["linker_used"],
            "vm_native_agreement": rows, "same_core_activation_outcome":m["outcome"],
            "states":[first,adopted["current"],rolled["current"]], "retained_lease_generation":call["generation"],
            "fresh_lease_generation":actions[2][2]["generation"], "released_lease":q["released_lease"],
            "compiled_image_sha256":digest(image),"compiled_image_bytes":len(image),
            "compiled_program":results,"output_untouched_tail_bytes":8192-len(image),
            "production_adoption":False,"remote_mcp_endpoint_qualified":False}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--head", required=True)
    p.add_argument("--run", type=Path, required=True)
    a = p.parse_args()
    print(json.dumps(audit(a.root, a.head, a.run), sort_keys=True))
