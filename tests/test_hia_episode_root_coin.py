"""Episode persistence tests with real SQLite, concurrency and process death.

The user kernel in these lifecycle fixtures is simulated. A separate qualification
driver admits and executes the real HIA root gate. No production state is used.
"""
from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
import os
from pathlib import Path
import selectors
import signal
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from hepta.hia_agent_store import AgentRejected, wire
from hepta import hia_episode_root_coin as gate_module
from hepta.hia_episode_root_coin import OwnedEpisodeRootCoin, root_coin_owner_binding

spec = importlib.util.spec_from_file_location("owned_fixture", ROOT/"tests/test_hia_owned_leases.py")
fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)
ARTIFACT = fixture.ARTIFACT
ROOT_ID = "1" * 64
K = 427465620


def event(phase):
    print(json.dumps({"phase": phase, "pid": os.getpid()}), flush=True)


class GateFixture(fixture.FixtureService):
    def _invoke_lease_body(self, lease, function, arguments):
        lease = self._lease(lease)
        fixture.append(self.count_file, {"function": function, "arguments": arguments, "pid": os.getpid()})
        if self.behavior == "pause":
            event("owned_pending_before_terminal")
            signal.pause()
        value = 1 if arguments[0] < arguments[1] else 4
        if self.behavior == "wrong":
            value = 4 if value == 1 else 1
        return {"status": "returned", "values": [value], "termination_confirmed": True,
                "artifact": lease["artifact"], "generation": lease["generation"]}


def setup(state, owner_name="episode-owner", threshold=K):
    service = GateFixture(state)
    with service.store.transaction():
        service.store.db.execute("INSERT OR IGNORE INTO slots VALUES ('qualified-slot','fixture-context','1','1','fixture-abi')")
        service.store.db.execute("INSERT OR IGNORE INTO versions VALUES ('qualified-slot','1',?)", (wire(ARTIFACT).decode(),))
    manifest = {
        "schema": "hepta.ndu.episode-root-coin-manifest.v1", "threshold": threshold,
        "root_sha256": ROOT_ID, "policy_sha256": "2" * 64,
        "continuation_sha256": "3" * 64, "quality_record_sha256": "4" * 64,
        "operator": {"slot": "qualified-slot", "generation": "1", "artifact": ARTIFACT},
    }
    owner = service.owned_slot_leases(owner_name, {"ndu_root_coin": root_coin_owner_binding("experiment-namespace", manifest)})
    try:
        owner.lookup("root-gate")
    except AgentRejected as error:
        if error.code != "E_HIA_OWNED_LEASE_UNKNOWN":
            raise
        owner.acquire("root-gate", "qualified-slot", expected_generation="1", expected_artifact=ARTIFACT)
    gate = OwnedEpisodeRootCoin(owner, "root-gate", "experiment-namespace", manifest)
    return service, owner, gate


def samples(state):
    path = Path(state)/"draws.jsonl"
    return len(path.read_text().splitlines()) if path.exists() else 0


def sampler(state, word):
    def sample(size):
        if size != 4:
            raise AssertionError("root gate did not ask for exactly four bytes")
        fixture.append(Path(state)/"draws.jsonl", {"word": word, "pid": os.getpid()})
        return word.to_bytes(4, "little")
    return sample


def child(mode, state):
    service, owner, gate = setup(state)
    if mode == "before_draw_commit":
        def trace(statement):
            if statement.startswith("INSERT INTO " + gate_module.EPISODES):
                event("draw_chosen_before_commit")
                signal.pause()
        service.store.db.set_trace_callback(trace)
    elif mode == "after_draw_commit":
        def pause_before_invoke(*args):
            event("draw_committed_before_owned_invoke")
            signal.pause()
        owner.invoke = pause_before_invoke
    elif mode == "after_owned_complete":
        original = owner.invoke
        def pause_after_invoke(*args):
            result = original(*args)
            event("owned_complete_before_episode_complete")
            signal.pause()
            return result
        owner.invoke = pause_after_invoke
    elif mode == "unknown":
        service.behavior = "pause"
    else:
        raise AssertionError("unknown child mode")
    with patch.object(gate_module, "urandom", sampler(state, 123456789)):
        gate.decide("episode-1", ROOT_ID)
    raise AssertionError("crash fixture unexpectedly returned")


def kill_at_window(mode, state):
    process = subprocess.Popen([sys.executable, "-B", str(Path(__file__).resolve()),
                                "--child", mode, str(state)], stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE)
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            if not selector.select(10):
                raise AssertionError("child failed to reach crash window")
            line = process.stdout.readline()
        if not line:
            raise AssertionError(process.stderr.read().decode())
        observed = json.loads(line)
        process.kill()
        if process.wait(timeout=10) != -signal.SIGKILL:
            raise AssertionError("child did not terminate by SIGKILL")
        if process.stderr.read():
            raise AssertionError("crash child emitted unexpected stderr")
        return observed
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=10)
        process.stdout.close()
        process.stderr.close()


class EpisodeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="hepta-episode-root-")
        self.state = Path(self.temp.name)/"state"
        self.services = []

    def tearDown(self):
        for service in reversed(self.services):
            service.close()
        self.temp.cleanup()

    def opened(self, *args, **kwargs):
        values = setup(self.state, *args, **kwargs)
        self.services.append(values[0])
        return values

    def rejects(self, code, function):
        with self.assertRaises(AgentRejected) as error:
            function()
        self.assertEqual(error.exception.code, code)

    def test_replay_after_restart_and_close_never_resamples(self):
        service, owner, gate = self.opened()
        with patch.object(gate_module, "urandom", sampler(self.state, K - 1)):
            first = gate.decide("episode-1", ROOT_ID)
        self.assertEqual(first["native_result"]["values"], [1])
        self.assertTrue(owner.close()["closed"])
        restored_service, restored_owner, restored_gate = self.opened()
        with patch.object(gate_module, "urandom", side_effect=AssertionError("resample")):
            self.assertEqual(restored_gate.decide("episode-1", ROOT_ID), first)
            self.rejects("E_HIA_ROOT_COIN_CLOSED", lambda: restored_gate.decide("episode-2", ROOT_ID))
        self.assertEqual(samples(self.state), 1)
        self.assertEqual(fixture.count(restored_service)["native_fixture_calls"], 1)
        self.assertEqual(fixture.count(restored_service)["active"], 0)

    def test_root_and_cross_owner_generation_conflicts(self):
        _service, owner, gate = self.opened()
        with patch.object(gate_module, "urandom", sampler(self.state, K)):
            self.rejects("E_HIA_ROOT_COIN_ROOT", lambda: gate.decide("episode-1", "a" * 64))
            first = gate.decide("episode-1", ROOT_ID)
        self.assertEqual(first["native_result"]["values"], [4])
        _next_service, next_owner, next_gate = self.opened(owner_name="next-owner", threshold=0)
        with patch.object(gate_module, "urandom", side_effect=AssertionError("resample")):
            self.rejects("E_HIA_ROOT_COIN_CONFLICT", lambda: next_gate.decide("episode-1", ROOT_ID))
        self.assertEqual(samples(self.state), 1)
        self.assertTrue(owner.close()["closed"])
        self.assertTrue(next_owner.close()["closed"])

    def test_manifest_view_cannot_change_frozen_native_arguments(self):
        service, owner, gate = self.opened()
        old_digest = gate.manifest_sha256
        detached = gate.manifest
        detached["threshold"] = 0
        detached["operator"]["generation"] = "99"
        gate.manifest["threshold"] = 0
        with self.assertRaises(AttributeError):
            gate.manifest = detached
        with patch.object(gate_module, "urandom", sampler(self.state, 0)):
            result = gate.decide("episode-1", ROOT_ID)
        self.assertEqual(gate.manifest_sha256, old_digest)
        self.assertEqual(gate.manifest["threshold"], K)
        self.assertEqual(result["threshold"], K)
        self.assertEqual(result["native_result"]["values"], [1])
        self.assertEqual(json.loads(service.count_file.read_text())["arguments"], [0, K])
        self.assertTrue(owner.close()["closed"])

    def test_three_crash_windows_recover_original_identity(self):
        for mode in ("before_draw_commit", "after_draw_commit", "after_owned_complete"):
            with self.subTest(mode=mode):
                state = Path(self.temp.name)/mode
                service, _owner, _gate = setup(state)
                service.close()
                observed = kill_at_window(mode, state)
                self.assertTrue(observed["phase"])
                service, owner, gate = setup(state)
                try:
                    before = gate.inspect("episode-1", ROOT_ID)
                    if mode == "before_draw_commit":
                        self.assertEqual(before["state"], "absent")
                        draw_source = sampler(state, K)
                    else:
                        self.assertEqual(before["state"], "prepared")
                        self.assertEqual(before["draw"], 123456789)
                        draw_source = lambda _size: self.fail("committed draw was replaced")
                    with patch.object(gate_module, "urandom", draw_source):
                        result = gate.decide("episode-1", ROOT_ID)
                    self.assertEqual(result["draw"], K if mode == "before_draw_commit" else 123456789)
                    self.assertEqual(fixture.count(service)["native_fixture_calls"], 1)
                    self.assertEqual(samples(state), 2 if mode == "before_draw_commit" else 1)
                    self.assertTrue(owner.close()["closed"])
                finally:
                    service.close()

    def test_unknown_invocation_retains_draw_and_lease(self):
        service, _owner, _gate = setup(self.state)
        service.close()
        kill_at_window("unknown", self.state)
        service, owner, gate = self.opened()
        with patch.object(gate_module, "urandom", side_effect=AssertionError("resample")):
            self.rejects("E_HIA_OWNED_INVOCATION_UNKNOWN", lambda: gate.decide("episode-1", ROOT_ID))
            self.rejects("E_HIA_OWNED_INVOCATION_UNKNOWN", lambda: gate.decide("episode-2", ROOT_ID))
        retained = gate.inspect("episode-1", ROOT_ID)
        self.assertEqual(retained["state"], "prepared")
        self.assertEqual(retained["draw"], 123456789)
        self.assertFalse(owner.close()["closed"])
        self.assertEqual(samples(self.state), 1)
        self.assertEqual(fixture.count(service)["native_fixture_calls"], 1)
        self.assertEqual(fixture.count(service)["active"], 1)

    def test_concurrent_callers_share_one_draw_and_native_call(self):
        service, owner, gate = self.opened()
        with patch.object(gate_module, "urandom", sampler(self.state, 2**32 - 1)):
            with ThreadPoolExecutor(max_workers=8) as executor:
                results = list(executor.map(lambda _index: gate.decide("episode-1", ROOT_ID), range(24)))
        self.assertTrue(all(item == results[0] for item in results))
        self.assertEqual(results[0]["native_result"]["values"], [4])
        self.assertEqual(samples(self.state), 1)
        self.assertEqual(fixture.count(service)["native_fixture_calls"], 1)
        self.assertTrue(owner.close()["closed"])

    def test_wrong_terminated_result_is_durably_refused(self):
        service, owner, gate = self.opened()
        service.behavior = "wrong"
        with patch.object(gate_module, "urandom", sampler(self.state, 0)):
            self.rejects("E_HIA_ROOT_COIN_RESULT", lambda: gate.decide("episode-1", ROOT_ID))
        self.assertEqual(gate.inspect("episode-1", ROOT_ID)["state"], "failed")
        with patch.object(gate_module, "urandom", side_effect=AssertionError("resample")):
            self.rejects("E_HIA_ROOT_COIN_RESULT", lambda: gate.decide("episode-1", ROOT_ID))
        self.assertEqual(fixture.count(service)["native_fixture_calls"], 1)
        self.assertTrue(owner.close()["closed"])


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--child":
        child(sys.argv[2], Path(sys.argv[3]))
    else:
        unittest.main(verbosity=2)
