"""Exercise f0 through a real stdio MCP controller with the original Linux consumers."""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def source_check(root, commit):
    def git(*argv):
        return subprocess.check_output(['git', '--no-replace-objects', '-C', root, *argv], text=True).strip()
    require(git('rev-parse', 'HEAD') == commit and not git('status', '--porcelain'), 'source changes')
    return dict(commit=commit, tree=git('rev-parse', 'HEAD^{tree}'))


class Forwarder:
    """Send each ToolClient invocation over this private control stream."""
    def __init__(self, output, source_root):
        self.state = output.parent / 'state'
        self.identities = installation_manifest()
        self.sequence = 0
        profile = json.loads((output.parent / 'prepared/runtime-config.json').read_bytes())['hia_worker']
        require(profile['state_root'] == str(self.state) and
                profile['artifact_roots'] == [str(source_root)] and
                all(profile[k] == pin for k, pin in self.identities.items()), 'operator profile')

    def call(self, tool, arguments):
        self.sequence += 1
        body = dict(tool=tool, arguments=arguments, sequence=self.sequence)
        raw = wire(body)
        sys.stdout.buffer.write(raw + b'\n')
        sys.stdout.buffer.flush()
        reply = json.loads(sys.stdin.buffer.readline(4 * 1024 * 1024))
        require(reply['sequence'] == self.sequence and
                reply['request_sha256'] == sha256(raw).hexdigest(), 'controller response binding')
        return reply['response']


def run(compiler_source, expected_sha256, output):
    output.mkdir(parents=True, exist_ok=False)
    compiler_source = compiler_source.resolve(strict=True)
    source_bytes = compiler_source.read_bytes()
    require(sha256(source_bytes).hexdigest() == expected_sha256, "compiler source does not match the requested frozen digest")
    worker = Forwarder(output, compiler_source.parent)
    prefix = "buffer-continuation/" + sha256(str(output).encode()).hexdigest()[:16]
    started = time.monotonic_ns()
    report = {"schema": "hepta.audit.hia.buffer-lifecycle-coordinator.v1", "status": "started",
        "started_at": datetime.now(timezone.utc).isoformat(), "compiler_source_sha256": expected_sha256,
        "compiler_source_bytes": len(source_bytes), "installation": worker.identities,
        "transport": "Rust stdio MCP and OpenSSH, private Linux Worker and Linux consumers",
        "remote_mcp_endpoint_qualified": False, "production_adoption": False,
        "original_fresh_agent_study_rewritten": False, "new_fresh_agent_study": False,
        "baseline_kind": "the same frozen compiler Core; activation qualification, not an optimization comparison",
        "full_provider_interaction_available": False, "provider_tokens": None, "provider_fees": None,
        "full_cost_complete": False, "universal_compiler_or_machine_refinement_proved": False}
    journal = (output / "tool-transcript.jsonl").open("x")

    def record(row):
        journal.write(json.dumps(row, sort_keys=True, ensure_ascii=False) + "\n")
        journal.flush()
        os.fsync(journal.fileno())

    def save():
        (output / "qualification.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")

    client = ToolClient(worker.call, journal=record)
    consumer = None
    try:
        session = Session(client, prefix=prefix)
        malformed = PROGRAM.replace(b"select(v6,v7,v8)", b"select(v7,v7,v8)")
        (output / "consumer-program.hepta").write_bytes(PROGRAM)
        cases = [{"function": "f0", "arguments": [
            {"bytes_hex": payload.hex()}, {"byte_length": 8192, "fill_byte": 165},
            {"byte_length": workspace, "fill_byte": 0}], **({"expected": {"status": "returned", "values": [expected]}}
                if expected is not None else {})}
            for payload, workspace, expected in ((PROGRAM, 1048576, None),
                (malformed, 1048576, 4294967295), (PROGRAM, 1024, 4294967294))]
        workload = {"schema": "hepta.hia.agent.workload.v2",
            "foreign_buffer_exports": [{"function": "f0", "max_buffer_bytes": 1048576}],
            "cases": cases, "warmup_iterations": 0, "repetitions": 1}
        objective = {"schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
            "required_claims": ["core_admission", "behavior_equivalence", "encoding_check"],
            "allow_unchanged": True, "min_improvement_ratio": 0}
        report["frozen_workload"] = workload
        report["frozen_objective"] = objective
        save()
        session.freeze(workload, objective=objective, budget={"max_native_wall_ms": 60000})
        source = client.result("hia_artifact", session.arguments(context=False,
            artifact_profile=session.profiles["artifact"], source={"kind": "path", "path": str(compiler_source),
                "expected_sha256": expected_sha256, "max_bytes": len(source_bytes)}))["artifact"]

        def import_frozen():
            return client.result("hia_candidate", session.arguments(change={
                "kind": "import", "format": "hia-asm.v1", "source": source}))["candidate"]

        baseline = import_frozen()
        session.freeze(workload, baseline=baseline, objective=objective, budget={"max_native_wall_ms": 60000})
        candidate = import_frozen()
        verified = session.verify(candidate, base=baseline, claims=["core_admission", "behavior_equivalence"])
        require(all(check["status"] == "proved" for check in verified["checks"]), "exact Core identity was not qualified")
        base_build = session.emit(baseline)
        candidate_build = session.emit(candidate, receipts=[verified["verification_receipt"]])
        encoded = session.encoding(candidate, candidate_build)
        require(encoded["checks"][0]["status"] == "proved", "actual buffer image failed rederivation")
        refinement = session.verify(candidate, claims=["lowering_refinement"], subject={
            "kind": "native_artifact", "backend_profile": session.backend,
            "native_artifact": candidate_build["native_artifact"], "build_receipt": candidate_build["build_receipt"]})
        require(refinement["checks"][0]["status"] == "unsupported", "general compiler refinement unexpectedly changed scope")
        receipts = [verified["verification_receipt"], encoded["verification_receipt"]]
        evaluation = session.evaluate(base_build, candidate_build, receipts=receipts)
        report.update(source_artifact=source, baseline=baseline, candidate=candidate,
            baseline_build=base_build, candidate_build=candidate_build, verification=verified,
            encoding=encoded, independent_machine_refinement=refinement, evaluation=evaluation)
        report["measurements"] = session.read_json(evaluation["measurements"])
        report["cost_ledger"] = session.read_json(evaluation["full_cost_ledger"])
        save()
        require(evaluation["outcome"] == "unchanged" and evaluation["planned_workload_complete"] is True,
                "the complete frozen compiler workload did not qualify")
        slot = prefix + "/nonproduction-compiler"
        adoption_arguments = session.arguments(target_slot=slot,
            expected_current={"generation": "0", "epoch": "0"},
            candidate_artifact=candidate_build["native_artifact"],
            evaluation_receipt=evaluation["evaluation_receipt"], verification_receipts=receipts)
        report["snapshots"] = {}
        def snapshot(label, generation, epoch, count):
            result = client.result("hia_slot_status", dict(catalog_sha256=worker.identities["catalog_sha256"],
                request_key=prefix + "/snapshot/" + label, target_slot=slot))
            require(result["present"] is (label != "absent") and
                    result["current"] == dict(generation=generation, epoch=epoch) and
                    result["in_flight_leases"] == count and result["snapshot_is_adoption_authority"] is False,
                    "unexpected slot observation")
            report["snapshots"][label] = result

        snapshot("absent", "0", "0", 0)
        adopted = client.result("hia_adopt", adoption_arguments)
        replay = client.result("hia_adopt", adoption_arguments)
        require(replay == adopted, "adoption did not recover the original retained operation")
        consumer = ColdConsumer(output, worker.state, compiler_source.parent)
        lease = consumer.call("acquire", target_slot=slot)
        snapshot("held", "1", "1", 1)
        rollback = client.result("hia_rollback", session.arguments(target_slot=slot,
            expected_current=adopted["current"], retained_generation="0", reason="retain a nonproduction baseline for future calls"))
        snapshot("restored", "0", "2", 1)
        invocation = consumer.call("invoke", lease=lease, function="f0", arguments=cases[0]["arguments"])
        require(invocation["status"] == "returned" and invocation["generation"] == "1", "retained compiler lease did not execute")
        size = invocation["values"][0]
        require(size == 361, "compiler did not return a bounded native image")
        emitted = session.read(next(row["artifact"] for row in invocation["buffers"] if row["argument"] == 1))[:size]
        require(sha256(emitted).hexdigest() == "f8d84b4da959e70490bd246d66bbbec650201407e42e6316d88c4377ef7fe048",
                "native select output differs from the frozen standalone reference")
        image = output / "consumer-program.image.bin"
        image.write_bytes(emitted)
        runs = []
        for condition, expected in ((0, 4000000007), (1, 700000001), (255, 700000001)):
            result, observed = invoke(output, "consumer-" + str(condition), image, bytes([condition]), capacity=1, workspace_size=1)
            require(result["status"] == "returned" and result["core_u32"] == expected
                    and result["source_unchanged"] and observed == bytes([condition]), "new native select consumer disagreed")
            runs.append(result)
        current = consumer.call("acquire", target_slot=slot)
        require(current["generation"] == "0", "rollback changed an existing lease or failed to restore future acquisition")
        consumer.call("release", lease=current)
        consumer.call("release", lease=lease)
        snapshot("released", "0", "2", 0)
        released = consumer.call("invoke", lease=lease, function="f0", arguments=cases[0]["arguments"],
                                 expected_status="rejected")
        require(released["code"] == "E_HIA_LEASE", "released lease failed for an unrelated reason")
        require(installation_manifest() == worker.identities, "installed worker changed during qualification")
        require(sha256(compiler_source.read_bytes()).hexdigest() == expected_sha256, "frozen compiler source changed")
        report.update(status="PASS_SCOPED_NONPRODUCTION_LIFECYCLE", adoption=adopted,
            adoption_replay_identical=True, rollback=rollback, consumer_invocation=invocation,
            consumer_processes=consumer.sequence, consumer_state_reopened_for_every_operation=True,
            consumer_authority_database_copied=False,
            consumer_image={"byte_length": size, "sha256": sha256(emitted).hexdigest()},
            consumer_runs=runs, released_lease= released,
            acceptance_scope="same frozen Core activation; exact buffer workload, private MCP transport and consumer generations only",
            remaining=["independent full compiler Core-to-machine proof", "production activation",
                       "original missing provider interaction and full cost evidence"])
    except Exception as exc:
        report.update(status="FAILED", error={"type": type(exc).__name__, "message": str(exc)[:4096]})
        raise
    finally:
        journal.close()
        report["worker_calls"] = worker.sequence
        report["wall_ns"] = str(time.monotonic_ns() - started)
        report["ended_at"] = datetime.now(timezone.utc).isoformat()
        save()
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('checkout', type=Path)
    p.add_argument('head')
    p.add_argument('private_root', type=Path)
    args = p.parse_args()
    root = args.checkout.resolve(strict=True)
    d = args.private_root.resolve(strict=True)
    os.umask(0o077)
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "Python -IB")
    require(d.stat().st_uid == os.getuid() and not (d.stat().st_mode & 0o077), "private workspace")
    require(not any(k.startswith('HEPTA_HIA_') for k in os.environ), "unexpected HIA selection")
    source = source_check(root, args.head)
    require(digest(root / "tools/qualify_hia_agent_buffer_lifecycle.py") ==
            "8692a42b8245d47154e9017871500aa258bf1c927c7da0a9f325c0b949e4fc3a", "consumer source")
    os.chdir(root)
    sys.path.insert(0, str(root))
    from tools.qualify_hia_agent_buffer_lifecycle import (
        ColdConsumer, PROGRAM, Session, ToolClient, installation_manifest, invoke, wire)
    frozen = "30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
    require(digest(root / 'examples/hia_bootstrap/selfhost.hepta') == frozen, "frozen compiler")
    report = run(d / 'inputs/selfhost.hepta', frozen, d / 'trial')
    require(source == source_check(root, args.head) and report["worker_calls"] == 29, "complete unchanged trial")
    print(json.dumps(dict(status=report['status'], source=source, calls=report['worker_calls'],
                          qualification_sha256=digest(d/'trial/qualification.json'))), flush=True)
