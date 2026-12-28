"""Audit OpenSSH receipts, workload.v2 compiler and cold consumers offline."""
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


def wire(row):
    return json.dumps(row, sort_keys=True, ensure_ascii=False, separators=(',', ':'),
                      allow_nan=False).encode()


def signature(tool, arguments, response):
    return digest(wire([tool, arguments, response]))


def check_record(directory):
    check(not directory.is_symlink() and directory.is_dir(), 'job directory')

    def read(name):
        file = directory / name
        check(not file.is_symlink() and file.is_file(), 'retained regular file')
        return file.read_bytes()

    terminal = read('exit.json')
    info = json.loads(terminal)
    check(info['job_id'] == directory.name and info['output_complete'] is True and
            info['output_durable'] is True and info['cancelled'] is False and
            info['timed_out'] is False and info['terminal_publication_protocol'] == 1, 'terminal')
    request, stdout, stderr = read('stdin.bin'), read('stdout.log'), read('stderr.log')
    for stream, content in [('stdout', stdout), ('stderr', stderr)]:
        check(info['log_errors'][stream] is None and info['log_synced'][stream] is True and
                info['log_truncated'][stream] is False and
                info['log_bytes'][stream] == {'seen': len(content), 'stored': len(content)},
                'incomplete or truncated log')
    fingerprints = [digest(data) for data in [terminal, request, stdout, stderr]]
    if info['exit_code'] == 2:
        check(not stdout and stderr, 'wrong-pin output')
        return info, fingerprints, None, None
    check(info['exit_code'] == 0 and not stderr, 'process result')
    req, worker = json.loads(request), json.loads(stdout)
    pin = req.pop('request_sha256')
    check(pin == digest(wire(req)) == worker['request_sha256'] and
            req['schema'] == 'hia-agent-worker-request-v1' and
            worker['schema'] == 'hia-agent-worker-report-v1' and worker['complete'] is True and
            all(req[k] == worker[k] for k in ('tool', 'profile_sha256', 'catalog_sha256')),
            'Worker request binding')
    outcome = worker['response']['status']
    check(outcome in {'completed', 'rejected'}, 'typed result')
    return info, fingerprints, signature(worker['tool'], req['arguments'], worker['response']), outcome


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

    stage = d.parent
    config = stage / "prepared/runtime-config.json"
    profile = read(config)["hia_worker"]
    profile_sha = digest(wire(profile))
    check(profile["working_directory"] == str(root) and profile["state_root"] == str(stage / "state")
          and profile["artifact_roots"] == [str(stage / "inputs")] and profile["timeout_seconds"] == 120
          and all(profile[k] == pin for k,pin in q["installation"].items()), "Worker boundary")
    terminals = {}
    jobs = sorted((stage / "owner/jobs").iterdir())
    check(len(jobs) == 28, "Linux inventory")
    for job in jobs:
        _, parts, key, outcome = check_record(job)
        check(outcome == "completed" and key not in terminals, "original Linux jobs")
        worker = read(job / "stdout.log")
        check(worker["profile_sha256"] == profile_sha and
              all(worker[k] == pin for k,pin in q["installation"].items()), "installed Worker")
        terminals[key] = parts
    transcript = d / "tool-transcript.jsonl"
    rows = [json.loads(line) for line in transcript.read_bytes().splitlines()]
    check(q["worker_calls"]*2 == len(rows) == 58, "tool journal")
    sequence, records, workers, replies, calls = [], [], [], {}, {}
    observed = Counter()
    for index in range(1,30):
        intent,row = rows[2*index-2:2*index]
        args,tool,answer = row["arguments"],row["tool"],row["response"]
        check(row["sequence"] == index and row["phase"] == "response"
              and intent == dict(phase="intent", tool=tool, sequence=index, arguments=args), "intent")
        key = signature(tool, args, answer)
        check(key in terminals, "receipt mismatch")
        observed[key] += 1
        sequence.append(dict(tool=tool, status=answer["status"], report_sha256=terminals[key][2]))
        replies[index] = answer["result"]
        calls[index] = args
        if tool != "hia_slot_status":
            workers.append((tool,answer))
            records.append(key)
    check(set(observed) == set(terminals) and len(workers) == 25, "coverage")
    for index,field in ((14, "verification"), (15, "baseline_build"), (16, "candidate_build"),
                        (17, "encoding"), (18, "independent_machine_refinement"), (19, "evaluation"),
                        (23, "adoption"), (24, "adoption"), (26, "rollback")):
        check(replies[index] == q[field], "operational result " + field)
    for index,field in ((20,"measurements"), (21,"cost_ledger")):
        page = replies[index]
        raw = (page["content"].encode() if page["encoding"] == "utf8"
               else base64.b64decode(page["content"], validate=True))
        ref = q["evaluation"]["measurements" if index == 20 else "full_cost_ledger"]
        check(page["next_cursor"] is None and page["artifact"] == ref == calls[index]["artifact"]
              and ref["sha256"] == digest(raw) and json.loads(raw) == q[field], "read-back " + field)
    for index,name in ((6,"baseline"), (12,"candidate")):
        ctx = calls[index]
        check(ctx["budget"]["max_total_wall_ms"] == 600000 and ctx["budget"]["max_native_wall_ms"] == 60000,
              "unchanged context budgets")
        for j,k in ((index - 2,"workload"),(index - 1,"objective")):
            check(json.loads(calls[j]["source"]["text"]) == q["frozen_"+k] and
                  replies[j]["artifact"] == ctx[k], "frozen " + k)
        imported = 8 if name == "baseline" else 13
        check(replies[imported]["candidate"] == q[name] and calls[imported]["context"] == replies[index]["context"]
              and calls[imported]["change"]["source"] == replies[7]["artifact"] == q["source_artifact"]
              and replies[7]["artifact"]["sha256"] == q["compiler_source_sha256"], "compiler import")
    receipts = [replies[j]["verification_receipt"] for j in (14,17)]
    check(calls[23]["evaluation_receipt"] == replies[19]["evaluation_receipt"] and
          calls[23]["candidate_artifact"] == build["native_artifact"] and
          calls[23]["verification_receipts"] == calls[19]["verification_receipts"] == receipts,
          "adoption receipts")
    snapshots = []
    slot = calls[23]["target_slot"]
    for idx,label,g,e,count in ((22,"absent","0","0",0), (25,"held","1","1",1),
                              (27,"restored","0","2",1), (29,"released","0","2",0)):
        obs = replies[idx]
        check(obs == q["snapshots"][label] and obs["target_slot"] == calls[idx]["target_slot"] == slot
              and obs["current"] == dict(generation=g,epoch=e) and obs["in_flight_leases"] == count
              and obs["snapshot_is_adoption_authority"] is False and obs["present"] is (idx != 22),
              "slot " + label)
        snapshots.append(dict(label=label, present=obs["present"], generation=g, epoch=e, leases=count))
    cleanup = None
    if (stage / "daemon").exists():
        path = stage / "daemon/private-local-ssh-cleanup.json"
        closed = read(path)
        check(not closed["errors"] and closed["original_daemon_returncode"] == 0
              and not closed["existing_ssh_configuration_restored_or_modified"]
              and set(closed["removed_private_credentials"]) == {"client_key","host_key","authorized_keys"},
              "rootless SSH cleanup")
        cleanup = digest(path.read_bytes())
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
        prefix = f.with_suffix("")
        process = read(prefix.with_suffix(".process.json"))
        check(process["request_sha256"] == out["request_sha256"] and process["returncode"] == 0
              and process["timed_out"] is False and not prefix.with_suffix(".stderr.log").read_bytes()
              and req["state_root"] == profile["state_root"] and req["source_root"] == profile["artifact_roots"][0],
              "original consumer process")
        actions.append((out["action"], out["status"], out["result"]))
        requests.append(req)
    check([a for a,_,_ in actions] == ["acquire","invoke","acquire","release","release","invoke"]
          and [s for _,s,_ in actions] == ["completed"]*5+["rejected"], "lease sequence")
    check(actions[0][2]["generation"] == "1" and actions[2][2]["generation"] == "0"
          and actions[3][2]["released"] and actions[4][2]["released"] and
          requests[1]["arguments"] == requests[5]["arguments"] and
          actions[-1][2] == q["released_lease"] == {"status":"rejected", "code":"E_HIA_LEASE"}, "lease scope")
    arguments = [item["arguments"] for item in requests]
    check(arguments[0]["target_slot"] == arguments[2]["target_slot"] == slot and
          arguments[1]["lease"] == arguments[4]["lease"] == actions[0][2] and
          arguments[3]["lease"] == actions[2][2] and arguments[1]["function"] == "f0"
          and arguments[1]["arguments"] == w["cases"][0]["arguments"], "original lease bindings")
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
    return {"schema":"hia.compiler-buffer-worker-ssh-audit.v1", "qualification":q["status"],
            "commit":head, "tree":git("rev-parse","HEAD^{tree}"), "driver_sha256":digest(driver.read_bytes()),
            "qualification_sha256":digest((d/"qualification.json").read_bytes()), "wall_ns":q["wall_ns"],
            "compiler_source_sha256":digest(source.read_bytes()), "compiler_core_sha256":q["candidate"]["sha256"],
            "compiler_native_sha256":compiler, "compiler_native_bytes":m["candidate_value"], "claims":proof,
            "installation":q["installation"], "worker_calls":len(sequence), "tool_counts":Counter(x["tool"] for x in sequence),
            "config_sha256":digest(config.read_bytes()), "profile_sha256":profile_sha,
            "terminal_jobs":len(jobs), "sequence":sequence, "slot_snapshots":snapshots,
            "receipt_set_sha256":digest(wire(sorted(x[2] for x in terminals.values()))),
            "raw_terminal_set_sha256":digest(wire(sorted(terminals.values()))),
            "journal_sha256":digest(transcript.read_bytes()), "private_ssh_cleanup_sha256":cleanup,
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
    print(json.dumps(audit(a.root.resolve(), a.head, a.run.resolve()), indent=2, sort_keys=True))
