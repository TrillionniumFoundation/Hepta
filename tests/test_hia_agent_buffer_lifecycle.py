"""Real bounded buffer calls through retained verification and generation leases."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import importlib.util
import platform
import shutil
import unittest
from unittest.mock import patch

from hepta.hia_agent_buffers import PROFILE, buffer_observation
from hepta.hia_agent_runner import run_native_batch
from hepta.hia_agent_store import AgentRejected
from tests.test_hia_agent_native_tools import AgentToolCase
from tests.test_hia_native_byte_abi import byte_program
from tests.test_hia_program import b, c, f, i, jump, ret


NATIVE = (platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"}
          and shutil.which("ld") is not None)


def workload(cases=None, *, function="copy_bytes", extent=4096, repetitions=1, warmup=0):
    return {"schema": "hepta.hia.agent.workload.v2",
        "foreign_buffer_exports": [{"function": function, "max_buffer_bytes": extent}],
        "cases": cases or [{"function": function,
            "arguments": [{"bytes_hex": "0061ff"}, {"byte_length": 5, "fill_byte": 165}],
            "expected": {"status": "returned", "values": [0]}}],
        "warmup_iterations": warmup, "repetitions": repetitions}


def trap_program(value=91):
    params = [("output", "mutbuf")]
    return {"schema": "hepta.hia.program.v8", "module": "trap_writes",
        "functions": [f("write_then_trap", params, ["u32"], ["write", "trap"], [
            b("entry", params, [c("index", "usize", 0), c("byte", "u8", value),
                i("buffer.store", ["output", "index", "byte"])],
              {"op": "trap", "code": "bounds"})])]}


@unittest.skipUnless(NATIVE, "Linux x86-64 and GNU ld are required")
class BufferLifecycleTests(AgentToolCase):
    def pair(self, document=None, candidate=None, *, work=None, objective=None):
        self.session.freeze(work or workload(), objective=objective)
        original = self.session.import_program(document or byte_program())
        revised = self.session.import_program(candidate or document or byte_program())
        admitted = self.session.verify(revised)
        base_build = self.session.emit(original)
        built = self.session.emit(revised, receipts=[admitted["verification_receipt"]])
        encoded = self.session.encoding(revised, built)
        self.assertEqual(encoded["checks"][0]["status"], "proved")
        receipts = [admitted["verification_receipt"], encoded["verification_receipt"]]
        return original, revised, base_build, built, receipts

    def adopt(self, built, evaluation, receipts, *, expected=None):
        return self.client.result("hia_adopt", self.session.arguments(target_slot="byte-lifecycle",
            expected_current=expected or {"generation": "0", "epoch": "0"},
            candidate_artifact=built["native_artifact"],
            evaluation_receipt=evaluation["evaluation_receipt"], verification_receipts=receipts))

    def test_explicit_profile_exports_real_bytes_and_retains_abi_in_build(self):
        _original, _revised, base, built, receipts = self.pair()
        record = self.session.read_json(built["build_receipt"])
        self.assertEqual(record["foreign_buffer_exports"], [["copy_bytes", 4096]])
        self.assertEqual(record["native_build"]["foreign_buffer_exports"], record["foreign_buffer_exports"])
        self.assertEqual(record["signatures"]["copy_bytes"]["abi"], PROFILE)
        self.assertNotIn("read_byte", record["signatures"])
        result = self.session.evaluate(base, built, receipts=receipts)
        self.assertEqual(result["outcome"], "unchanged")
        self.assertTrue(result["planned_workload_complete"])
        row = self.session.read_json(result["measurements"])["observations"][0]
        expected = [buffer_observation(0, "readbuf", b"\0a\xff"),
                    buffer_observation(1, "mutbuf", b"\0a\xff\xa5\xa5")]
        for name in ("baseline_vm", "candidate_vm", "baseline_native", "candidate_native"):
            self.assertEqual(row[name]["buffers"], expected)
        self.assertEqual(row["baseline_vm"]["ledger"]["resources"]["allocations"], 0)
        self.assertEqual(row["baseline_vm"]["ledger"]["external_buffers"]["byte_length"], 8)

    def test_adoption_consumer_bytes_survive_rollback_and_release_fences(self):
        _original, _revised, base, built, receipts = self.pair()
        evaluation = self.session.evaluate(base, built, receipts=receipts)
        adopted = self.adopt(built, evaluation, receipts)
        lease = self.service.acquire_slot("byte-lifecycle")
        rolled = self.client.result("hia_rollback", self.session.arguments(target_slot="byte-lifecycle",
            expected_current=adopted["current"], retained_generation="0", reason="test future acquisition rollback"))
        self.assertEqual(rolled["current"], {"generation": "0", "epoch": "2"})
        result = self.service.invoke_lease(lease, "copy_bytes",
            [{"bytes_hex": "0102fe"}, {"byte_length": 4, "fill_byte": 3}])
        self.assertEqual(result["status"], "returned")
        self.assertEqual(result["generation"], "1")
        self.assertEqual(self.session.read(result["buffers"][1]["artifact"]), b"\x01\x02\xfe\x03")
        for row in result["buffers"]:
            self.assertEqual(row["sha256"], row["artifact"]["sha256"])
        current_lease = self.service.acquire_slot("byte-lifecycle")
        self.assertEqual(current_lease["generation"], "0")
        self.service.release_slot(lease)
        self.service.release_slot(current_lease)
        with self.assertRaisesRegex(AgentRejected, "released"):
            self.service.invoke_lease(lease, "copy_bytes", [{"bytes_hex": ""}, {"bytes_hex": ""}])

    def test_cold_consumer_processes_preserve_lease_and_release_across_rollback(self):
        from tools.qualify_hia_agent_buffer_lifecycle import ColdConsumer

        _original, _revised, base, built, receipts = self.pair()
        evaluation = self.session.evaluate(base, built, receipts=receipts)
        adopted = self.adopt(built, evaluation, receipts)
        output = self.root / "cold-consumer"
        output.mkdir()
        consumer = ColdConsumer(output, self.state_root, self.files_root)
        lease = consumer.call("acquire", target_slot="byte-lifecycle")
        self.assertEqual(lease["generation"], "1")
        self.client.result("hia_rollback", self.session.arguments(target_slot="byte-lifecycle",
            expected_current=adopted["current"], retained_generation="0", reason="cold consumer qualification"))
        arguments = [{"bytes_hex": "0102fe"}, {"byte_length": 4, "fill_byte": 3}]
        result = consumer.call("invoke", lease=lease, function="copy_bytes", arguments=arguments)
        self.assertEqual(result["status"], "returned")
        self.assertEqual(result["generation"], "1")
        self.assertEqual(self.session.read(result["buffers"][1]["artifact"]), b"\x01\x02\xfe\x03")
        current = consumer.call("acquire", target_slot="byte-lifecycle")
        self.assertEqual(current["generation"], "0")
        consumer.call("release", lease=current)
        consumer.call("release", lease=lease)
        refused = consumer.call("invoke", lease=lease, function="copy_bytes", arguments=arguments,
                                expected_status="rejected")
        self.assertEqual(refused, {"status": "rejected", "code": "E_HIA_LEASE"})
        self.assertEqual(consumer.sequence, 6)
        self.assertEqual(len(list(output.glob("consumer-worker-*.stdout.json"))), 6)

    def test_same_output_status_cannot_hide_changed_buffer_bytes(self):
        original = byte_program()
        changed = deepcopy(original)
        body = next(block for block in changed["functions"][0]["blocks"] if block["id"] == "body")
        body["ops"].insert(1, c("wrong", "u8", 99))
        body["ops"][2]["args"][2] = "wrong"
        _original, _revised, base, built, receipts = self.pair(original, changed)
        result = self.session.evaluate(base, built, receipts=receipts)
        self.assertEqual(result["outcome"], "incorrect")
        rejection = self.reject("hia_adopt", self.session.arguments(target_slot="byte-lifecycle",
            expected_current={"generation": "0", "epoch": "0"}, candidate_artifact=built["native_artifact"],
            evaluation_receipt=result["evaluation_receipt"], verification_receipts=receipts))
        self.assertEqual(rejection["error"]["code"], "E_HIA_EVALUATION_REQUIRED")

    def test_abort_snapshot_preserves_writes_and_detects_a_changed_prefix(self):
        work = workload([{"function": "write_then_trap", "arguments": [{"bytes_hex": "010203"}],
                          "expected": {"status": "trapped"}}], function="write_then_trap")
        _original, _revised, base, built, receipts = self.pair(trap_program(), work=work)
        result = self.session.evaluate(base, built, receipts=receipts)
        self.assertEqual(result["outcome"], "unchanged")
        self.assertTrue(result["termination_confirmed"])
        observed = self.session.read_json(result["measurements"])["observations"][0]
        expected = [buffer_observation(0, "mutbuf", b"[\x02\x03")]
        for label in ("baseline_vm", "candidate_vm", "baseline_native", "candidate_native"):
            self.assertEqual(observed[label]["buffers"], expected)
        _original, _revised, base, built, receipts = self.pair(trap_program(), trap_program(92), work=work)
        result = self.session.evaluate(base, built, receipts=receipts)
        self.assertEqual(result["outcome"], "incorrect")

    def test_every_warmup_and_repetition_starts_with_fresh_owned_bytes(self):
        params = [("output", "mutbuf")]
        doc = {"schema": "hepta.hia.program.v8", "module": "fresh_input",
            "functions": [f("increment", params, ["u32"], ["read", "write", "trap"], [b("entry", params,
                [c("at", "usize", 0), c("one", "u8", 1), i("buffer.load", ["output", "at"], [("before", "u8")]),
                 i("int.add.wrap", ["before", "one"], [("after", "u8")]), i("buffer.store", ["output", "at", "after"]),
                 i("int.cast", ["after"], [("result", "u32")], mode="wrap")], ret("result"))])]}
        work = workload([{"function": "increment", "arguments": [{"bytes_hex": "07"}],
                          "expected": {"status": "returned", "values": [8]}}],
                        function="increment", repetitions=5, warmup=3)
        _original, _revised, base, built, receipts = self.pair(doc, work=work)
        result = self.session.evaluate(base, built, receipts=receipts)
        self.assertEqual(result["outcome"], "unchanged")
        measurements = self.session.read_json(result["measurements"])
        for label in ("baseline", "candidate"):
            report = measurements["native_runs"][label]["normal"]["report"]
            self.assertEqual(report["measured_calls"], 5)
            self.assertFalse(report["observations"][0]["mismatch"])
            self.assertEqual(report["observations"][0]["buffers"][0]["sha256"], sha256(b"\x08").hexdigest())

    def test_mixed_register_stack_scalars_and_empty_buffers_are_exact(self):
        mixed = workload([{"function": "mixed", "arguments": [255, -7, 17, True,
            {"bytes_hex": ""}, 231, {"bytes_hex": "00"}, 99],
            "expected": {"status": "returned", "values": [364]}}], function="mixed", extent=8)
        _original, _revised, base, built, receipts = self.pair(work=mixed)
        result = self.session.evaluate(base, built, receipts=receipts)
        self.assertEqual(result["outcome"], "unchanged")
        row = self.session.read_json(result["measurements"])["observations"][0]
        self.assertEqual(row["candidate_native"]["buffers"],
            [buffer_observation(4, "readbuf", b""), buffer_observation(6, "mutbuf", b"\xe7")])

    def test_invalid_byte_shapes_and_extent_never_enter_native_execution(self):
        _original, _revised, base, built, receipts = self.pair(work=workload(extent=8))
        evaluation = self.session.evaluate(base, built, receipts=receipts)
        self.adopt(built, evaluation, receipts)
        lease = self.service.acquire_slot("byte-lifecycle")
        malformed = [{"pointer": 1, "length": 1}, {"bytes_hex": "ff "}, {"bytes_hex": "FF"},
                     {"bytes_hex": "0"}, {"byte_length": True, "fill_byte": 0},
                     {"byte_length": 9, "fill_byte": 0}]
        with patch("hepta.hia_agent_runner.run_native_batch", side_effect=AssertionError("native execution")):
            for value in malformed:
                with self.subTest(value=value), self.assertRaises(AgentRejected):
                    self.service.invoke_lease(lease, "copy_bytes", [value, {"bytes_hex": ""}])
        self.service.release_slot(lease)

    def test_workload_byte_budget_and_duplicate_exports_are_rejected_at_context(self):
        duplicate = workload()
        duplicate["foreign_buffer_exports"].append({"function": "copy_bytes", "max_buffer_bytes": 9})
        oversized = workload([{"function": "copy_bytes", "arguments": [
            {"byte_length": 1048576, "fill_byte": 0}, {"byte_length": 1048576, "fill_byte": 0}]}
            for _ in range(17)], extent=1048576)
        for work, code in [(duplicate, "E_HIA_BYTE_ABI"), (oversized, "E_HIA_BUFFER_BUDGET")]:
            self.session.freeze(workload())
            args = self.session.arguments(context=False, compiler_profile=self.session.profiles["compiler"],
                target_profile=self.session.profiles["target"], baseline_program=None,
                workload=self.session.artifact(work), objective=self.service._context(self.session.context)["objective"],
                budget=self.service._context(self.session.context)["budget"])
            self.assertEqual(self.reject("hia_context", args)["error"]["code"], code)

    def test_refinement_stays_unsupported_and_required_proof_blocks_adoption(self):
        objective = {"schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
            "required_claims": ["core_admission", "lowering_refinement"],
            "allow_unchanged": True, "min_improvement_ratio": 0}
        _original, revised, base, built, receipts = self.pair(objective=objective)
        proof = self.session.verify(revised, claims=["lowering_refinement"], subject={
            "kind": "native_artifact", "backend_profile": self.session.backend,
            "native_artifact": built["native_artifact"], "build_receipt": built["build_receipt"]})
        self.assertEqual(proof["checks"][0]["status"], "unsupported")
        self.assertFalse(proof["checks"][0]["global_safety_proved"])
        refused = self.reject("hia_evaluate", self.session.arguments(
            baseline_artifact=base["native_artifact"], candidate_artifact=built["native_artifact"],
            build_receipt=built["build_receipt"], verification_receipts=receipts + [proof["verification_receipt"]]))
        self.assertEqual(refused["error"]["code"], "E_HIA_CLAIM_REQUIRED")

    def test_normal_scalar_workload_does_not_opt_into_buffer_exports(self):
        scalar = {"schema": "hepta.hia.agent.workload.v1", "cases": [{"function": "copy_bytes", "arguments": [0, 0]}],
                  "warmup_iterations": 0, "repetitions": 1}
        self.session.freeze(scalar)
        candidate = self.session.import_program(byte_program())
        error = self.reject("hia_emit", self.session.arguments(candidate=candidate, backend_profile=self.session.backend,
            output_kind="shared", codegen={"kind": "canonical", "lowering_profile": self.session.profiles["lowering"]},
            verification_receipts=[]))
        self.assertIn("entrypoints", error["error"]["message"])

    def test_timeout_retains_partial_external_write_but_never_success(self):
        params = [("output", "mutbuf")]
        doc = {"schema": "hepta.hia.program.v8", "module": "bounded_infinite",
            "functions": [f("loop_forever", params, ["u32"], ["write", "trap"], [
                b("entry", params, [c("at", "usize", 0), c("v", "u8", 73),
                    i("buffer.store", ["output", "at", "v"])], jump("loop")),
                b("loop", [], [], jump("loop"))])]}
        self.session.freeze(workload([{"function": "loop_forever", "arguments": [{"bytes_hex": "00"}]}],
                                     function="loop_forever", extent=1))
        program = self.session.import_program(doc)
        built = self.session.emit(program)
        data, metadata, _ = self.service._native(built["native_artifact"])
        result = run_native_batch(data, metadata["signatures"],
            [{"function": "loop_forever", "arguments": [{"bytes_hex": "00"}]}], timeout_ms=1000)
        self.assertEqual(result["status"], "budget_exceeded")
        self.assertTrue(result["termination_confirmed"])
        self.assertEqual(result["buffer_snapshots"][0]["buffers"], [buffer_observation(0, "mutbuf", b"I")])


@unittest.skipUnless(NATIVE and importlib.util.find_spec("z3"), "Linux x86-64, GNU ld and pinned Z3 required")
class BorrowedWordProofTests(AgentToolCase):
    def prepare_word(self, kind="load", *, document=None, output="shared"):
        from tests.test_hia_safe_core_word_memory import word_document

        arguments = [{"bytes_hex": "aa0000000000000011bb"}, 1, 17]
        if kind == "store":
            arguments = [{"bytes_hex": "aa0000000000000000bb"}, 1, 17]
        frozen = workload([{"function": "word_access", "arguments": arguments}],
                          function="word_access", extent=32)
        self.session.freeze(frozen, objective={"schema": "hepta.hia.agent.objective.v1",
            "metric": "artifact_bytes", "allow_unchanged": True, "min_improvement_ratio": 0,
            "required_claims": ["core_admission", "encoding_check", "lowering_refinement"]})
        candidate = self.session.import_program(document or word_document(kind, "be"))
        admission = self.session.verify(candidate)["verification_receipt"]
        built = self.session.emit(candidate, receipts=[admission], kind=output)
        encoded = self.session.encoding(candidate, built)
        self.assertEqual(encoded["checks"][0]["status"], "proved")
        self.receipts = [admission, encoded["verification_receipt"]]
        self.arguments = arguments
        self.built = built
        self.request = self.session.arguments(candidate=candidate, base_program=None,
            validation_profile=self.session.profiles["validation_borrowed_word"],
            claims=["lowering_refinement"], subject={"kind": "native_artifact",
                "backend_profile": self.session.backend, "native_artifact": built["native_artifact"],
                "build_receipt": built["build_receipt"]})

    def refused(self, proof):
        return self.reject("hia_evaluate", self.session.arguments(
            baseline_artifact=self.built["native_artifact"], candidate_artifact=self.built["native_artifact"],
            build_receipt=self.built["build_receipt"], verification_receipts=self.receipts + [proof]))["error"]["code"]

    def test_explicit_word_proof_flows_through_replay_evaluation_and_adoption(self):
        from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS, ARTIFACT_PROFILE_V3

        self.prepare_word("store")
        default = dict(self.request, validation_profile=self.session.profiles["validation"],
                       request_key=self.session.key("ordinary"))
        unavailable = self.client.result("hia_verify", default)
        self.assertEqual(unavailable["checks"][0]["status"], "unsupported")
        self.assertEqual(self.refused(unavailable["verification_receipt"]), "E_HIA_CLAIM_REQUIRED")
        with patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("re-emitted")), \
             patch("hepta.hia_program_native.compile_program_machine", side_effect=AssertionError("relinked")):
            proof = self.client.result("hia_verify", self.request)
            self.assertEqual(self.client.result("hia_verify", self.request), proof)
        check = proof["checks"][0]
        self.assertEqual(check["status"], "proved")
        self.assertFalse(check["execution_authority_granted"])
        evidence = self.session.read_json(check["evidence_artifact"])
        self.assertEqual(evidence["profile"], ARTIFACT_PROFILE_V3)
        self.assertEqual(check["profile"], self.session.profiles["validation_borrowed_word"])
        self.assertIn("caller", check["property"]["statement"])
        self.assertTrue(evidence["validation"]["claims"]["v9_borrowed_word64_le_be_refinement_checked"])
        self.assertFalse(evidence["validation"]["claims"]["selfhost_word_memory_lowering_proved"])
        self.assertEqual(evidence["artifact_binding"]["foreign_buffer_exports"], [["word_access", 32]])
        self.assertEqual(len(evidence["queries"]), 5)
        self.assertEqual(tuple((row["name"], row["result"]) for row in evidence["validation"]["obligations"]),
                         ARTIFACT_OBLIGATIONS)
        receipts = self.receipts + [proof["verification_receipt"]]
        evaluated = self.session.evaluate(self.built, self.built, receipts=receipts)
        self.assertTrue(evaluated["planned_workload_complete"])
        self.client.result("hia_adopt", self.session.arguments(target_slot="word-acceptance",
            expected_current={"generation": "0", "epoch": "0"}, candidate_artifact=self.built["native_artifact"],
            evaluation_receipt=evaluated["evaluation_receipt"], verification_receipts=receipts))
        lease = self.service.acquire_slot("word-acceptance")
        try:
            result = self.service.invoke_lease(lease, "word_access", self.arguments)
            self.assertEqual(result["values"], [0])
            self.assertEqual(self.session.read(result["buffers"][0]["artifact"]),
                             bytes.fromhex("aa0000000000000011bb"))
        finally:
            self.service.release_slot(lease)

    def test_read_only_word_proof_rechecks_extent_and_profile_at_consumption(self):
        self.prepare_word()
        proof = self.client.result("hia_verify", self.request)
        self.assertEqual(proof["checks"][0]["status"], "proved")
        for mutation in ("extent", "profile", "query", "claim", "schema"):
            with self.subTest(mutation=mutation):
                record = self.session.read_json(proof["verification_receipt"])
                check = record["checks"][0]
                evidence = self.session.read_json(check["evidence_artifact"])
                if mutation == "extent":
                    evidence["validation"]["subject"]["foreign_buffer_exports"][0][1] = 31
                elif mutation == "profile":
                    record["validation_profile"] = self.session.profiles["validation"]
                elif mutation == "claim":
                    evidence["validation"]["claims"]["selfhost_word_memory_lowering_proved"] = True
                elif mutation == "schema":
                    evidence["validation"]["core_schema"] = "hepta.hia.program.v8"
                else:
                    evidence["queries"].pop()
                check["evidence_artifact"] = self.service.store.json(evidence, "verification-evidence")
                ref = self.service.store.json(record, "verification-receipt")
                self.assertEqual(self.refused(ref), "E_HIA_PROOF_SCOPE")

    def test_reemission_of_wrong_endian_bytes_cannot_satisfy_the_objective(self):
        # Both emissions agree with the same bad producer. Never run that output.
        with patch("hepta.hia_program_native._word_bswap", return_value=None):
            self.prepare_word()
        proof = self.client.result("hia_verify", self.request)
        self.assertEqual(proof["checks"][0]["status"], "refuted")
        evidence = self.session.read_json(proof["checks"][0]["evidence_artifact"])
        self.assertEqual(evidence["counterexample"]["obligation"],
                         "core_to_final_image_return_abort_and_caller_bytes")
        self.assertEqual(evidence["validation"]["obligations"][-1]["result"], "sat")
        self.assertEqual(self.refused(proof["verification_receipt"]), "E_HIA_CLAIM_REQUIRED")

    def test_word_profile_excludes_object_output_and_other_claims(self):
        self.prepare_word(output="object")
        result = self.client.result("hia_verify", self.request)
        self.assertEqual(result["checks"][0]["status"], "unsupported")
        self.request.update(claims=["encoding_check"], request_key=self.session.key("wrong-claim"))
        self.assertEqual(self.reject("hia_verify", self.request)["error"]["code"], "E_HIA_PROOF_SCOPE")

    def test_second_borrowed_range_and_missing_word_remain_unsupported(self):
        from tests.test_hia_safe_core_word_memory import word_document

        doc = word_document("load", "be")
        fn = doc["functions"][0]
        extra = {"name": "other", "type": "readbuf"}
        fn["params"].append(extra)
        fn["blocks"][0]["params"].append(dict(extra))
        self.prepare_word(document=doc)
        self.assertEqual(self.client.result("hia_verify", self.request)["checks"][0]["status"], "unsupported")
        other = word_document("load", "be")
        other["functions"][0]["blocks"][0]["ops"] = [c("answer", "u32", 0)]
        self.prepare_word(document=other)
        self.assertEqual(self.client.result("hia_verify", self.request)["checks"][0]["status"], "unsupported")


@unittest.skipUnless(NATIVE and importlib.util.find_spec("z3"), "Linux x86-64, GNU ld and pinned Z3 required")
class BorrowedRangesProofTests(AgentToolCase):
    def prepare_ranges(self, *, three=False):
        from tests.test_hia_safe_core_word_memory import ranges_document

        kinds = ["readbuf", "mutbuf"] + (["mutbuf"] if three else [])
        source = {"bytes_hex": "0102030405060708"}
        output = {"bytes_hex": "0000000000000000"}
        self.inputs = [source, output] + ([{"bytes_hex": "1111111111111111"}] if three else [0, 0])
        short = [source, {"bytes_hex": "dd" * 7}, *self.inputs[2:]]
        cases = [{"function": "ranges", "arguments": self.inputs, "expected": {"status": "returned", "values": [0]}},
                 {"function": "ranges", "arguments": short, "expected": {"status": "trapped"}}]
        self.session.freeze(workload(cases, function="ranges", extent=32),
            objective={"schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
                       "required_claims": ["core_admission", "encoding_check", "lowering_refinement"],
                       "allow_unchanged": True, "min_improvement_ratio": 0})
        candidate = self.session.import_program(ranges_document(kinds))
        admission = self.session.verify(candidate)["verification_receipt"]
        self.build = self.session.emit(candidate, receipts=[admission])
        encoding = self.session.encoding(candidate, self.build)
        self.assertEqual(encoding["checks"][0]["status"], "proved")
        self.receipts = [admission, encoding["verification_receipt"]]
        self.request = self.session.arguments(candidate=candidate, base_program=None,
            validation_profile=self.session.profiles["validation_borrowed_ranges"],
            claims=["lowering_refinement"], subject={"kind": "native_artifact",
                "backend_profile": self.session.backend, "native_artifact": self.build["native_artifact"],
                "build_receipt": self.build["build_receipt"]})

    def test_three_ranges_proof_flows_through_evaluation_and_lease(self):
        from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS, MULTI_WORD_ARTIFACT_PROFILE

        self.prepare_ranges(three=True)
        for name in ("validation", "validation_borrowed_word"):
            old = dict(self.request, validation_profile=self.session.profiles[name],
                       request_key=self.session.key("other-profile"))
            self.assertEqual(self.client.result("hia_verify", old)["checks"][0]["status"], "unsupported")
        with patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("re-emitted")), \
             patch("hepta.hia_program_native.compile_program_machine", side_effect=AssertionError("relinked")):
            proof = self.client.result("hia_verify", self.request)
            self.assertEqual(self.client.result("hia_verify", self.request), proof)
        check = proof["checks"][0]
        self.assertEqual(check["status"], "proved")
        self.assertFalse(check["execution_authority_granted"])
        evidence = self.session.read_json(check["evidence_artifact"])
        self.assertEqual(evidence["profile"], MULTI_WORD_ARTIFACT_PROFILE)
        report = evidence["validation"]
        self.assertTrue(report["claims"]["foreign_access_on_rejected_arguments_excluded"])
        self.assertEqual(tuple((row["name"], row["result"]) for row in report["obligations"]),
                         ARTIFACT_OBLIGATIONS)
        receipts = self.receipts + [proof["verification_receipt"]]
        evaluated = self.session.evaluate(self.build, self.build, receipts=receipts)
        self.assertTrue(evaluated["planned_workload_complete"])
        success, trap = self.session.read_json(evaluated["measurements"])["observations"]
        expected = bytes.fromhex("1916171415121310")
        for name in ("baseline_vm", "candidate_vm", "baseline_native", "candidate_native"):
            self.assertEqual(success[name]["buffers"][1], buffer_observation(1, "mutbuf", expected))
            self.assertEqual(trap[name]["buffers"][1], buffer_observation(1, "mutbuf", b"\xdd" * 7))
        self.client.result("hia_adopt", self.session.arguments(target_slot="word-ranges",
            expected_current={"generation": "0", "epoch": "0"}, candidate_artifact=self.build["native_artifact"],
            evaluation_receipt=evaluated["evaluation_receipt"], verification_receipts=receipts))
        lease = self.service.acquire_slot("word-ranges")
        try:
            result = self.service.invoke_lease(lease, "ranges", self.inputs)
            self.assertEqual(result["values"], [0])
            self.assertEqual(self.session.read(result["buffers"][1]["artifact"]), expected)
        finally:
            self.service.release_slot(lease)

    def test_two_ranges_cannot_lose_alias_claim_or_change_projection(self):
        self.prepare_ranges()
        proof = self.client.result("hia_verify", self.request)
        self.assertEqual(proof["checks"][0]["status"], "proved")
        for edit in ("alias", "layout", "projection", "assumptions", "range_count"):
            with self.subTest(edit=edit):
                record = self.session.read_json(proof["verification_receipt"])
                check = record["checks"][0]
                evidence = self.session.read_json(check["evidence_artifact"])
                raw = evidence["validation"]
                if edit == "alias":
                    del raw["claims"]["ordered_range_guards_and_mutable_alias_status_checked"]
                elif edit == "layout":
                    del raw["subject"]["artifact_layout"]
                elif edit == "projection":
                    record["validation_profile"] = self.session.profiles["validation_borrowed_word"]
                elif edit == "assumptions":
                    raw["assumptions"][1] = "Disjoint ranges assumed."
                else:
                    raw["limits"]["borrowed_ranges"] = 4
                check["evidence_artifact"] = self.service.store.json(evidence, "verification-evidence")
                ref = self.service.store.json(record, "verification-receipt")
                rejected = self.reject("hia_evaluate", self.session.arguments(
                    baseline_artifact=self.build["native_artifact"], candidate_artifact=self.build["native_artifact"],
                    build_receipt=self.build["build_receipt"], verification_receipts=self.receipts + [ref]))
                self.assertEqual(rejected["error"]["code"], "E_HIA_PROOF_SCOPE")


if __name__ == "__main__":
    unittest.main()
