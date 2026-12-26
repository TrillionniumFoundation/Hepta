"""Qualify durable episode decisions with the actual native HIA root operator.

This engineering task binds an explicitly unused continuation identity. It does
not admit a full NDU policy or establish random-source independence from a market.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch


# Frozen PARAMETERS.json keeps its original logical names and byte identities.
# Only these registered source paths migrate; every payload pin is still checked.
SOURCE_PATHS = {
    "baseline_k0.core.json": "baseline_k0.core.hepta",
    "constant_k32.core.json": "constant_k32.core.hepta",
    "root_coin.core.json": "root_coin.core.hepta",
    "root_coin.hia": "root_coin.hepta"
}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def persist(path, value):
    with Path(path).open("wb") as stream:
        stream.write((json.dumps(value, indent=2, sort_keys=True) + "\n").encode())
        stream.flush()
        os.fsync(stream.fileno())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--module-root", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.source_root.resolve(strict=True)
    module = args.module_root.resolve(strict=True)
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    for name in list(os.environ):
        if name.startswith("HEPTA_"):
            del os.environ[name]
    sys.path.insert(0, str(root))
    from hepta.hia_agent_service import HIAAgentService
    from hepta.hia_agent_store import AgentRejected, wire
    from hepta.hia_episode_root_coin import OwnedEpisodeRootCoin, root_coin_owner_binding
    from hepta import hia_episode_root_coin as gate_module
    from tools.hia_agent_native_qualification import ToolClient, Session

    parameters = json.loads((module/"PARAMETERS.json").read_bytes())
    for name, pin in parameters["source_files"].items():
        raw = (module/SOURCE_PATHS.get(name, name)).read_bytes()
        require(len(raw) == pin["bytes"] and sha256(raw).hexdigest() == pin["sha256"], "changed operator input: " + name)
    started = time.monotonic()
    report = {"schema": "hepta.ndu.episode-root-coin.native-qualification.v1", "status": "running",
              "driver_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
              "coordinator_sha256": sha256(Path(gate_module.__file__).read_bytes()).hexdigest(),
              "operator_source_paths": {name: SOURCE_PATHS.get(name, name) for name in parameters["source_files"]},
              "live_services": False, "native_execution": True, "full_policy_qualified": False,
              "continuation_executed": False, "randomness_independence_proved": False,
              "new_gate_cost_in_ndu": False}
    service = None
    temporary = tempfile.TemporaryDirectory(prefix="native-episode-root-", dir=output)
    state = Path(temporary.name)/"state"
    journal = (output/"tool_calls.jsonl").open("xb")

    def record(value):
        journal.write((json.dumps(value, sort_keys=True) + "\n").encode())
        journal.flush()
        os.fsync(journal.fileno())

    try:
        service = HIAAgentService(state, artifact_roots=(temporary.name,))
        client = ToolClient(service.call, validate=True, journal=record)
        session = Session(client, prefix="episode-root-qualification")
        workload = json.loads((module/"boundary_workload.json").read_bytes())
        session.freeze(workload, budget={"max_candidates": 3, "max_total_wall_ms": 60000})
        candidate = session.import_program((module/"root_coin.hepta").read_text(), format="hia-asm.v2")
        verified = session.verify(candidate)
        require(all(check["status"] == "proved" for check in verified["checks"]), "Core verification failed")
        build = session.emit(candidate, receipts=[verified["verification_receipt"]])
        encoding = session.encoding(candidate, build)
        require(all(check["status"] == "proved" for check in encoding["checks"]), "encoding verification failed")
        receipts = [verified["verification_receipt"], encoding["verification_receipt"]]
        evaluation = session.evaluate(build, build, receipts=receipts)
        require(evaluation["outcome"] == "unchanged" and evaluation["termination_confirmed"]
                and evaluation["planned_workload_complete"], "boundary qualification failed")
        target = "episode-root-qualification/operator"
        adoption = client.result("hia_adopt", session.arguments(target_slot=target,
            expected_current={"generation": "0", "epoch": "0"}, candidate_artifact=build["native_artifact"],
            evaluation_receipt=evaluation["evaluation_receipt"], verification_receipts=receipts))
        root_identity = sha256(wire({"purpose": "root-only-engineering-qualification", "node": 0})).hexdigest()
        manifest = {
            "schema": "hepta.ndu.episode-root-coin-manifest.v1", "threshold": parameters["candidate_threshold"],
            "root_sha256": root_identity, "policy_sha256": parameters["source_policy_sha256"],
            "continuation_sha256": sha256(b"engineering-only: continuation is not executed").hexdigest(),
            "quality_record_sha256": sha256(b"engineering-only: no full policy quality admission").hexdigest(),
            "operator": {"slot": target, "generation": adoption["current"]["generation"], "artifact": adoption["active_artifact"]},
        }
        owner_binding = {"ndu_root_coin": root_coin_owner_binding("episode-qualification", manifest)}
        owner = service.owned_slot_leases("episode-native-owner", owner_binding)
        owner.acquire("root-gate", target, expected_generation=adoption["current"]["generation"], expected_artifact=adoption["active_artifact"])
        gate = OwnedEpisodeRootCoin(owner, "root-gate", "episode-qualification", manifest)
        k = manifest["threshold"]
        results = []
        for index, draw in enumerate((0, k - 1, k, 2**32 - 1)):
            with patch.object(gate_module, "urandom", return_value=draw.to_bytes(4, "little")) as sample:
                value = gate.decide("boundary-" + str(index), root_identity)
                require(sample.call_count == 1, "root sample count differs")
            require(value["native_result"]["values"] == ([1] if draw < k else [4]), "native unsigned action differs")
            results.append(value)
        # Use the real OS byte source once. This confirms plumbing and result
        # binding, not a statistical or physical independence guarantee.
        os_value = gate.decide("os-draw", root_identity)
        require(0 <= os_value["draw"] < 2**32, "OS word is outside u32")
        results.append(os_value)
        completed_calls = service.store.db.execute("SELECT COUNT(*) FROM hia_owned_lease_calls_v1 WHERE owner=? AND state='complete'", (owner.owner,)).fetchone()[0]
        require(completed_calls == 5, "owned native calls differ from episode count")
        require(owner.close()["closed"], "normal cleanup failed")
        service.close()
        service = HIAAgentService(state, artifact_roots=(temporary.name,))
        restored_owner = service.owned_slot_leases("episode-native-owner", owner_binding)
        restored_gate = OwnedEpisodeRootCoin(restored_owner, "root-gate", "episode-qualification", manifest)
        with patch.object(gate_module, "urandom", side_effect=AssertionError("replay sampled again")), \
             patch.object(restored_owner, "invoke", side_effect=AssertionError("complete episode invoked again")):
            replay = restored_gate.decide("boundary-0", root_identity)
        require(replay == results[0], "restart replay changed retained result")
        changed = {**manifest, "threshold": 0}
        next_binding = {"ndu_root_coin": root_coin_owner_binding("episode-qualification", changed)}
        next_owner = service.owned_slot_leases("episode-next-owner", next_binding)
        next_owner.acquire("root-gate", target, expected_generation=adoption["current"]["generation"], expected_artifact=adoption["active_artifact"])
        next_gate = OwnedEpisodeRootCoin(next_owner, "root-gate", "episode-qualification", changed)
        try:
            with patch.object(gate_module, "urandom", side_effect=AssertionError("conflict sampled again")):
                next_gate.decide("boundary-0", root_identity)
        except AgentRejected as error:
            require(error.code == "E_HIA_ROOT_COIN_CONFLICT", "unexpected cross-manifest refusal")
            report["cross_manifest_refusal"] = error.code
        else:
            raise AssertionError("cross-manifest episode was accepted")
        require(next_owner.close()["closed"], "next owner cleanup failed")
        active = service.store.db.execute("SELECT COUNT(*) FROM leases WHERE active=1").fetchone()[0]
        require(active == 0, "qualification leaked active leases")
        report.update(status="passed", native_episode_calls=5, boundary_draws=4, os_source_draws=1,
                      active_leases=active, replay_after_service_restart_and_close=True,
                      manifest=manifest, native_results=results, installation=service.identities,
                      evaluation=evaluation, adoption=adoption)
    except BaseException as error:
        report.update(status="failed", error_type=type(error).__name__, error=str(error))
        raise
    finally:
        report["wall_seconds"] = time.monotonic()-started
        persist(output/"RESULT.json", report)
        if service is not None:
            service.close()
        journal.close()
        temporary.cleanup()
        print(json.dumps({"status": report["status"], "seconds": report["wall_seconds"], "output": str(output)}), flush=True)


if __name__ == "__main__":
    main()
