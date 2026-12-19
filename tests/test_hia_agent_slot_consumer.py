"""Versioned consumers reuse the original lease, request and child owners.

Owner cases use explicit ABI/runner stubs to isolate durable request semantics.
Native cases use the existing build/evaluate/adopt gates and PinnedWorker, with
real loop/multi-buffer code and cold worker processes. Neither suite claims a
Safe Core leaf theorem for the general borrowed-byte execution profile.
"""
from __future__ import annotations

from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_agent_service as service_module
from hepta.hia_agent_buffers import PROFILE, buffer_bytes, buffer_observation
from hepta.hia_agent_journal_native import TOOLS
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, digest, wire
from tests.test_hia_agent_buffer_lifecycle import NATIVE, workload
from tests.test_hia_agent_native_tools import AgentToolCase
from tests.test_hia_native_byte_abi import byte_program
from tools.qualify_hia_agent_buffer_lifecycle import PinnedWorker

ROOT = Path(__file__).resolve().parents[1]
CONSUMER = "hepta.hia.slot-consumer.v1"
NEW_TOOLS = ("hia_slot_acquire", "hia_slot_invoke", "hia_slot_release")
OLD_CATALOG_PREFIX_SHA256 = "a7905719a10c145c09913edb6ad7133031fc299bc9ea28f5b1aedcde9f583089"


class ConsumerInterrupted(BaseException):
    pass


class SlotConsumerOwnerTests(unittest.TestCase):
    """Actual original SQLite journal; admitted ABI is an explicit test stub."""
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        hosted = {key: value for key, value in os.environ.items()
                  if not key.startswith("HEPTA_HIA_")}
        self.stack.enter_context(patch.dict(os.environ, hosted, clear=True))
        self.root = Path(self.stack.enter_context(
            tempfile.TemporaryDirectory(prefix="hia-slot-consumer-owner-")))
        self.service = HIAAgentService(self.root / "state")
        self.addCleanup(self.service.close)
        self.context = {"id": "owner-test-context", "sha256": "1" * 64}
        self.artifact = {"id": "owner-test-native", "sha256": "2" * 64,
                         "uri": "hia://artifacts/owner-test-native"}
        self.metadata = {"context": self.context, "output_kind": "shared",
            "signatures": {"copy_bytes": {"params": ["readbuf", "mutbuf"],
                "returns": ["u32"], "abi": PROFILE, "max_buffer_bytes": 4096}}}
        with self.service.store.transaction():
            self.service.store.db.execute("INSERT INTO slots VALUES (?,?,?,?,?)",
                ("owned-slot", self.context["id"], "1", "1", "owner-test-abi"))
            self.service.store.db.execute("INSERT INTO versions VALUES (?,?,?)",
                ("owned-slot", "1", wire(self.artifact).decode()))
        self.stack.enter_context(patch.object(self.service, "_context",
            return_value={"ref": self.context, "budget": {
                "max_native_wall_ms": 1000, "max_memory_bytes": str(256 * 1024 * 1024)}}))
        self.stack.enter_context(patch.object(self.service, "_budget", return_value=None))
        self.stack.enter_context(patch.object(self.service, "_native", side_effect=self.native_stub))

    def native_stub(self, ref, context=None):
        if ref != self.artifact or context is not None and context != self.context:
            raise AgentRejected("E_HIA_RECEIPT_BINDING", "explicit owner-test ABI stub mismatch")
        return b"OWNER_ONLY_ABI_STUB_NOT_AN_ELF", self.metadata, None

    def args(self, key, **fields):
        return {"catalog_sha256": self.service.catalog_sha256,
                "request_key": key, "consumer_schema": CONSUMER, **fields}

    def acquire_args(self, key="acquire", **changes):
        return self.args(key, context=self.context, target_slot="owned-slot",
            expected_current={"generation": "1", "epoch": "1"},
            expected_artifact=self.artifact) | changes

    def acquire(self, key="acquire"):
        response = self.service.call("hia_slot_acquire", self.acquire_args(key))
        self.assertEqual(response["status"], "completed", response)
        return response

    def invoke_args(self, lease, key="invoke", **changes):
        return self.args(key, context=self.context, lease=lease, function="copy_bytes",
            arguments=[{"bytes_hex": "0102fe"}, {"byte_length": 4, "fill_byte": 3}]) | changes

    def request(self, tool, args):
        row = self.service.store.db.execute("SELECT * FROM requests WHERE key=?",
            (digest({"tool": tool, "key": args["request_key"]}),)).fetchone()
        return None if row is None else dict(row)

    def leases(self):
        return [tuple(row) for row in self.service.store.db.execute(
            "SELECT * FROM leases ORDER BY id")]

    def cold(self, tool, args):
        service = HIAAgentService(self.service.store.root)
        self.addCleanup(service.close)
        with patch.object(service, "_" + tool,
                          side_effect=AssertionError("cold replay repeated original effect")):
            return service.call(tool, deepcopy(args))

    def fake_runner(self, artifact, signatures, cases, **options):
        self.assertEqual(artifact, b"OWNER_ONLY_ABI_STUB_NOT_AN_ELF")
        self.assertIs(options["capture_buffers"], True)
        self.assertEqual(len(cases), 1)
        source, destination = map(buffer_bytes, cases[0]["arguments"])
        output = source + destination[len(source):]
        return {"status": "returned", "termination_confirmed": True,
                "report": {"observations": [{"status": "returned", "values": [0]}]},
                "captured_buffers": [
                    {**buffer_observation(0, "readbuf", source), "data": source},
                    {**buffer_observation(1, "mutbuf", output), "data": output}]}

    def test_catalog_keeps_every_previous_byte_and_original_tool_ordinals(self):
        raw = (ROOT / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes()
        marker = b',\n    {\n      "name": "hia_slot_acquire"'
        self.assertEqual(raw.count(marker), 1)
        self.assertEqual(sha256(raw.split(marker)[0]).hexdigest(), OLD_CATALOG_PREFIX_SHA256)
        catalog = json.loads(raw)
        self.assertEqual(len(catalog["tools"]), 15)
        status = next(row for row in catalog["tools"] if row["name"] == "hia_slot_status")
        self.assertEqual(status["outputSchema"]["properties"]["result"]["properties"]
                         ["in_flight_leases"]["maximum"], (1 << 64) - 1)
        self.assertEqual(TOOLS[11:13], ("hia_resource_read", "hia_slot_status"))
        self.assertEqual(TOOLS[13:], NEW_TOOLS)
        for name in NEW_TOOLS:
            tool = self.service.tools[name]
            self.assertIs(tool["inputSchema"]["additionalProperties"], False)
            self.assertEqual(tool["inputSchema"]["properties"]["consumer_schema"]["const"], CONSUMER)

    def test_acquisition_cold_replay_recovers_exact_original_lease(self):
        args = self.acquire_args()
        original = self.acquire()
        leases = self.leases()
        self.assertEqual(len(leases), 1)
        self.assertTrue(original["result"]["lease_active_at_acquisition"])
        self.assertEqual(self.cold("hia_slot_acquire", args), original)
        self.assertEqual(self.leases(), leases)
        changed = deepcopy(args)
        changed["expected_current"]["epoch"] = "2"
        conflict = self.cold("hia_slot_acquire", changed)
        self.assertEqual(conflict["error"]["code"], "E_HIA_REQUEST_CONFLICT")
        self.assertEqual(self.leases(), leases)

    def test_conditional_generation_and_full_artifact_refusal_create_no_lease(self):
        stale = self.acquire_args("stale", expected_current={"generation": "1", "epoch": "0"})
        response = self.service.call("hia_slot_acquire", stale)
        self.assertEqual(response["error"]["code"], "E_HIA_GENERATION_STALE")
        for field, value in (("id", "changed"), ("sha256", "3" * 64),
                             ("uri", "hia://artifacts/changed")):
            args = deepcopy(self.acquire_args("artifact-" + field))
            args["expected_artifact"][field] = value
            response = self.service.call("hia_slot_acquire", args)
            self.assertEqual(response["error"]["code"], "E_HIA_RECEIPT_BINDING")
        self.assertEqual(self.leases(), [])

    def test_context_mismatch_and_expired_budget_refuse_before_acquisition(self):
        args = self.acquire_args("context", context={"id": "other", "sha256": "4" * 64})
        response = self.service.call("hia_slot_acquire", args)
        self.assertEqual(response["error"]["code"], "E_HIA_RECEIPT_BINDING")
        with patch.object(self.service, "_budget",
                          side_effect=AgentRejected("E_HIA_BUDGET", "expired")):
            response = self.service.call("hia_slot_acquire", self.acquire_args("expired"))
        self.assertEqual(response["error"]["code"], "E_HIA_BUDGET")
        self.assertEqual(self.leases(), [])

    def test_acquire_response_interruption_keeps_running_original_and_no_lease(self):
        actual_validate = service_module.validate

        def interrupt(value, schema, label="request"):
            actual_validate(value, schema, label)
            if label == "result":
                raise ConsumerInterrupted("after actual response validation")

        args = self.acquire_args()
        with patch.object(service_module, "validate", side_effect=interrupt):
            with self.assertRaises(ConsumerInterrupted):
                self.service.call("hia_slot_acquire", args)
        row = self.request("hia_slot_acquire", args)
        self.assertEqual(row["state"], "running")
        self.assertIsNone(row["response"])
        self.assertEqual(self.leases(), [])
        self.assertFalse(self.service.store.db.in_transaction)
        response = self.cold("hia_slot_acquire", args)
        self.assertEqual(response["error"]["code"], "E_HIA_REQUEST_UNKNOWN")
        self.assertEqual(self.request("hia_slot_acquire", args), row)

    def test_release_replay_is_historical_and_cannot_reactivate_lease(self):
        acquired = self.acquire()
        lease = acquired["result"]["lease"]
        args = self.args("release", lease=lease)
        with patch.object(self.service, "_context", side_effect=AssertionError("release used context")), patch.object(
                self.service, "_budget", side_effect=AssertionError("release used expired budget")), patch.object(
                self.service, "_native", side_effect=AssertionError("release reloaded an image")):
            released = self.service.call("hia_slot_release", args)
        self.assertEqual(released["status"], "completed", released)
        self.assertEqual(self.leases()[0][-1], 0)
        self.assertEqual(self.cold("hia_slot_release", args), released)
        self.assertEqual(self.cold("hia_slot_acquire", self.acquire_args()), acquired)
        self.assertEqual(self.leases()[0][-1], 0)
        with patch("hepta.hia_agent_runner.run_native_batch",
                   side_effect=AssertionError("released lease entered child")):
            refused = self.service.call("hia_slot_invoke", self.invoke_args(lease))
        self.assertEqual(refused["error"]["code"], "E_HIA_LEASE")

    def test_same_key_owned_bytes_replay_retains_original_receipt_and_buffer_hashes(self):
        lease = self.acquire()["result"]["lease"]
        args = self.invoke_args(lease)
        with patch("hepta.hia_agent_runner.run_native_batch", side_effect=self.fake_runner) as runner:
            original = self.service.call("hia_slot_invoke", args)
            self.assertEqual(runner.call_count, 1)
        self.assertEqual(original["status"], "completed", original)
        result = original["result"]
        self.assertEqual(result["status"], "returned")
        self.assertEqual(result["values"], [0])
        self.assertEqual(result["lease"], lease)
        receipt, _ = self.service.store.get_json(result["observation_receipt"],
                                                kind="slot-consumer-observation")
        self.assertEqual(receipt["request_digest"], original["request_id"][2:])
        self.assertEqual(receipt["arguments_sha256"], digest(args["arguments"]))
        output = next(row for row in result["buffers"] if row["kind"] == "mutbuf")
        data, metadata = self.service.store.get(output["artifact"], kind="invocation-buffer")
        self.assertEqual(data, bytes.fromhex("0102fe03"))
        self.assertEqual(output["sha256"], sha256(data).hexdigest())
        self.assertEqual(metadata["lease"], lease["id"])
        self.assertEqual(metadata["artifact"], lease["artifact"])
        self.service.call("hia_slot_release", self.args("release", lease=lease))
        self.assertEqual(self.cold("hia_slot_invoke", args), original)
        changed = deepcopy(args)
        changed["arguments"][0]["bytes_hex"] = "ff"
        conflict = self.cold("hia_slot_invoke", changed)
        self.assertEqual(conflict["error"]["code"], "E_HIA_REQUEST_CONFLICT")

    def test_caller_mutation_during_owned_child_cannot_relabel_request_or_buffers(self):
        lease = self.acquire()["result"]["lease"]
        args = self.invoke_args(lease)
        frozen = deepcopy(args)

        def mutate(*values, **options):
            args["lease"]["artifact"]["id"] = "changed-after-admission"
            args["arguments"][0]["bytes_hex"] = "00"
            return self.fake_runner(*values, **options)

        with patch("hepta.hia_agent_runner.run_native_batch", side_effect=mutate):
            response = self.service.call("hia_slot_invoke", args)
        self.assertEqual(response["status"], "completed", response)
        self.assertEqual(response["result"]["lease"], frozen["lease"])
        self.assertEqual(response["request_id"],
                         "r-" + digest(self.service._journal_request_binding("hia_slot_invoke", frozen)))
        self.assertEqual(self.cold("hia_slot_invoke", frozen), response)

    def test_interrupted_invocation_retains_original_unknown_without_reexecution(self):
        lease = self.acquire()["result"]["lease"]
        args = self.invoke_args(lease)
        with patch("hepta.hia_agent_runner.run_native_batch",
                   side_effect=ConsumerInterrupted("original child terminal unknown")) as runner:
            with self.assertRaises(ConsumerInterrupted):
                self.service.call("hia_slot_invoke", args)
            self.assertEqual(runner.call_count, 1)
        row = self.request("hia_slot_invoke", args)
        self.assertEqual(row["state"], "running")
        self.assertIsNone(row["response"])
        self.assertEqual(self.leases()[0][-1], 1)
        response = self.cold("hia_slot_invoke", args)
        self.assertEqual(response["error"]["code"], "E_HIA_REQUEST_UNKNOWN")
        self.assertEqual(self.request("hia_slot_invoke", args), row)

    def test_unconfirmed_invocation_never_becomes_a_completed_observation(self):
        lease = self.acquire()["result"]["lease"]
        args = self.invoke_args(lease)
        with patch("hepta.hia_agent_runner.run_native_batch",
                   return_value={"status": "faulted", "termination_confirmed": False}):
            with self.assertRaisesRegex(RuntimeError, "E_HIA_INVOCATION_UNCONFIRMED"):
                self.service.call("hia_slot_invoke", args)
        self.assertEqual(self.request("hia_slot_invoke", args)["state"], "running")
        self.assertEqual(self.leases()[0][-1], 1)
        self.assertEqual(self.cold("hia_slot_invoke", args)["error"]["code"], "E_HIA_REQUEST_UNKNOWN")

    def test_complete_lease_descriptor_mutation_refuses_before_child(self):
        lease = self.acquire()["result"]["lease"]
        mutations = [("id", "different-lease"), ("slot", "different-slot"), ("generation", "0")]
        for field, value in mutations:
            changed = deepcopy(lease)
            changed[field] = value
            with patch("hepta.hia_agent_runner.run_native_batch",
                       side_effect=AssertionError("modified lease executed")):
                response = self.service.call("hia_slot_invoke",
                    self.invoke_args(changed, "lease-" + field))
            self.assertEqual(response["error"]["code"], "E_HIA_LEASE")
        for field, value in (("id", "different-artifact"), ("sha256", "5" * 64),
                             ("uri", "hia://artifacts/different-artifact")):
            changed = deepcopy(lease)
            changed["artifact"][field] = value
            response = self.service.call("hia_slot_release",
                self.args("lease-artifact-" + field, lease=changed))
            self.assertEqual(response["error"]["code"], "E_HIA_LEASE")
        self.assertEqual(self.leases()[0][-1], 1)

    def test_wrong_wire_version_pointer_shape_and_scalar_abi_are_refused(self):
        args = self.acquire_args("wrong-version", consumer_schema="hepta.hia.slot-consumer.v2")
        self.assertEqual(self.service.call("hia_slot_acquire", args)["status"], "rejected")
        lease = self.acquire()["result"]["lease"]
        for key, value in (("pointer", {"address": "1234", "byte_length": 4}),
                           ("path", {"path": "/not-an-input"})):
            args = self.invoke_args(lease, key, arguments=[value, {"bytes_hex": ""}])
            response = self.service.call("hia_slot_invoke", args)
            self.assertEqual(response["status"], "rejected")
        self.metadata["signatures"]["copy_bytes"] = {"params": ["u64"], "returns": ["u32"]}
        with patch("hepta.hia_agent_runner.run_native_batch",
                   side_effect=AssertionError("scalar ABI entered byte consumer")):
            response = self.service.call("hia_slot_invoke", self.invoke_args(lease, "scalar-abi"))
        self.assertEqual(response["error"]["code"], "E_HIA_ABI")

    def test_private_slot_effect_helpers_require_original_transaction(self):
        lease = self.acquire()["result"]["lease"]
        before = self.leases()
        with self.assertRaisesRegex(RuntimeError, "original owner transaction"):
            self.service._acquire_slot_in_transaction("owned-slot")
        with self.assertRaisesRegex(RuntimeError, "original owner transaction"):
            self.service._release_slot_in_transaction(lease)
        self.assertEqual(self.leases(), before)
        self.assertFalse(self.service.store.db.in_transaction)

    def test_selected_native_journal_refusal_never_falls_back_to_reference(self):
        with patch.dict(os.environ, {"HEPTA_HIA_AGENT_JOURNAL_MANIFEST":
                                     str(self.root / "missing-selected-manifest.json")}), patch.object(
                self.service, "_reference_call",
                side_effect=AssertionError("selected native journal silently fell back")):
            response = self.service.call("hia_slot_acquire", self.acquire_args())
        self.assertEqual(response["status"], "rejected", response)
        self.assertEqual(response["error"]["code"], "E_HIA_JOURNAL_NATIVE")
        self.assertEqual(self.leases(), [])


@unittest.skipUnless(NATIVE, "Linux x86-64 and GNU ld are required; qualification must count zero skips")
class SlotConsumerNativeTests(AgentToolCase):
    def prepare_slot(self):
        _, _, base, built, receipts = self.build_pair(
            document=byte_program(), candidate=byte_program(), workload=workload())
        evaluation = self.session.evaluate(base, built, receipts=receipts)
        self.assertEqual(evaluation["outcome"], "unchanged")
        adopted = self.client.result("hia_adopt", self.session.arguments(
            target_slot="consumer-native", expected_current={"generation": "0", "epoch": "0"},
            candidate_artifact=built["native_artifact"],
            evaluation_receipt=evaluation["evaluation_receipt"], verification_receipts=receipts))
        return base, built, adopted, PinnedWorker(self.root, self.files_root)

    def args(self, key, **fields):
        return {"catalog_sha256": self.service.catalog_sha256,
                "request_key": key, "consumer_schema": CONSUMER, **fields}

    def test_actual_cold_worker_owned_bytes_replay_rollback_and_release(self):
        base, built, adopted, worker = self.prepare_slot()
        acquisition = self.args("native-acquire", context=self.session.context,
            target_slot="consumer-native", expected_current=adopted["current"],
            expected_artifact=built["native_artifact"])
        acquired = worker.call("hia_slot_acquire", acquisition)
        self.assertEqual(acquired["status"], "completed", acquired)
        self.assertEqual(worker.call("hia_slot_acquire", acquisition), acquired)
        lease = acquired["result"]["lease"]
        invocation = self.args("native-invoke", context=self.session.context, lease=lease,
            function="copy_bytes",
            arguments=[{"bytes_hex": "0102fe"}, {"byte_length": 4, "fill_byte": 3}])
        first = worker.call("hia_slot_invoke", invocation)
        self.assertEqual(first["status"], "completed", first)
        self.assertEqual(first["result"]["status"], "returned")
        self.assertEqual(first["result"]["values"], [0])
        self.assertIs(first["result"]["termination_confirmed"], True)
        output = next(row for row in first["result"]["buffers"] if row["kind"] == "mutbuf")
        actual, _ = self.service.store.get(output["artifact"], kind="invocation-buffer")
        self.assertEqual(actual, bytes.fromhex("0102fe03"))
        self.assertEqual(output["sha256"], sha256(actual).hexdigest())
        receipt, _ = self.service.store.get_json(first["result"]["observation_receipt"],
                                                kind="slot-consumer-observation")
        self.assertEqual(receipt["request_digest"], first["request_id"][2:])
        self.assertEqual(receipt["lease"], lease)
        self.assertEqual(worker.call("hia_slot_invoke", invocation), first)
        rolled = self.client.result("hia_rollback", self.session.arguments(
            target_slot="consumer-native", expected_current=adopted["current"],
            retained_generation="0", reason="future consumer acquisition only"))
        self.assertIs(rolled["past_effects_reversed"], False)
        old_again = worker.call("hia_slot_invoke", {**invocation, "request_key": "native-old-retained"})
        self.assertEqual(old_again["result"]["lease"], lease)
        self.assertEqual(old_again["result"]["status"], "returned")
        new_args = self.args("native-new-acquire", context=self.session.context,
            target_slot="consumer-native", expected_current=rolled["current"],
            expected_artifact=base["native_artifact"])
        new_lease = worker.call("hia_slot_acquire", new_args)["result"]["lease"]
        self.assertEqual(new_lease["generation"], "0")
        release = self.args("native-release", lease=lease)
        released = worker.call("hia_slot_release", release)
        self.assertEqual(released["status"], "completed", released)
        self.assertEqual(worker.call("hia_slot_release", release), released)
        self.assertEqual(worker.call("hia_slot_acquire", acquisition), acquired)
        self.assertEqual(worker.call("hia_slot_invoke", invocation), first)
        refused = worker.call("hia_slot_invoke", {**invocation, "request_key": "native-after-release"})
        self.assertEqual(refused["error"]["code"], "E_HIA_LEASE")
        worker.call("hia_slot_release", self.args("native-new-release", lease=new_lease))

    def test_actual_inner_nonzero_result_and_export_extent_preserve_caller_bytes(self):
        _base, built, adopted, worker = self.prepare_slot()
        acquisition = self.args("negative-acquire", context=self.session.context,
            target_slot="consumer-native", expected_current=adopted["current"],
            expected_artifact=built["native_artifact"])
        lease = worker.call("hia_slot_acquire", acquisition)["result"]["lease"]
        args = self.args("short-buffer", context=self.session.context, lease=lease,
            function="copy_bytes", arguments=[{"bytes_hex": "010203"}, {"bytes_hex": "a5"}])
        response = worker.call("hia_slot_invoke", args)
        self.assertEqual(response["status"], "completed", response)
        self.assertEqual(response["result"]["status"], "returned")
        self.assertEqual(response["result"]["values"], [7])
        output = next(row for row in response["result"]["buffers"] if row["kind"] == "mutbuf")
        self.assertEqual(self.service.store.get(output["artifact"], kind="invocation-buffer")[0], b"\xa5")
        over = {**args, "request_key": "export-extent",
                "arguments": [{"byte_length": 4097, "fill_byte": 0}, {"byte_length": 4097, "fill_byte": 0}]}
        refused = worker.call("hia_slot_invoke", over)
        self.assertEqual(refused["error"]["code"], "E_HIA_BUFFER_EXTENT")
        self.assertEqual(worker.call("hia_slot_invoke", over), refused)
        worker.call("hia_slot_release", self.args("negative-release", lease=lease))


if __name__ == "__main__":
    unittest.main()
