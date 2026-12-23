"""First-use broker controls do not count a scripted solve as Agent evidence."""
from contextlib import closing
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_store import AgentRejected, AgentStore
from tools import qualify_hia_first_use as trial
from tools.hia_agent_native_qualification import Session, ToolClient, add_program, exhaustive_u8_workload


def task():
    return {"id": "fixture_maintenance", "instruction": "Preserve all u8 results while strictly reducing the native image.",
            "source": add_program(increment=23, redundant_additions=128, module="first_use_fixture"),
            "workload": exhaustive_u8_workload(increment=23),
            "provenance": {"kind": "scripted_test_fixture", "real_agent": False}}


class FirstUseTests(unittest.TestCase):
    def prepared(self, folder, **budget):
        root = Path(folder) / "trial"
        trial.prepare(root, "first_use_fixture", task(), **budget)
        return root

    def test_fresh_directory_original_public_input_and_budget(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.prepared(folder, max_calls=1)
            with self.assertRaises(FileExistsError):
                trial.prepare(root, "first_use_fixture", task())
            result = trial.invoke(root, {"method": "tools/list"})
            self.assertEqual({t["name"] for t in result["response"]["tools"]}, trial.EXPECTED_TOOLS)
            self.assertFalse(result["response"]["formal_mcp_discovery"])
            with self.assertRaisesRegex(trial.TrialRejected, "call allowance"):
                trial.invoke(root, {"method": "tools/list"})
            self.assertEqual(len(trial.recorded_events(root)), 1)
            public = root / "public/task.json"
            public.write_bytes(public.read_bytes() + b"\n")
            with self.assertRaisesRegex(trial.TrialRejected, "public input changed"):
                trial.check_registration(root)

    def test_failed_namespaces_retained_and_pending_intent_never_replayed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.prepared(folder)
            result = trial.invoke(root, {"method": "tools/call", "params": {"name": "hia_artifact",
                "arguments": {"request_key": "another-trial/call"}}})
            self.assertEqual(result["status"], "failed")
            self.assertIn("registered campaign", result["failure"]["message"])
            self.assertIsNone(result["model_tokens"])
            before = len(trial.recorded_events(root))
            trial.put(root / "events/0001.intent.json", {"index": 1, "request": {"method": "tools/list"}})
            with self.assertRaisesRegex(trial.TrialRejected, "uncertain prior invocation"):
                trial.invoke(root, {"method": "tools/list"})
            self.assertFalse((root / "events/0001.outcome.json").exists())
            self.assertEqual(before, 1)

    def test_raw_requests_and_malformed_attempt_are_retained(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.prepared(folder)
            original = b'{ "method" : "tools/list" }\n'
            result = trial.invoke(root, raw_request=original)
            self.assertEqual(result["status"], "returned")
            intent, _ = trial.recorded_events(root)[0]
            self.assertEqual((root / "objects" / intent["request_wire_sha256"]).read_bytes(), original)
            self.assertEqual(intent["request_origin"], "stdin_original")
            failed = trial.invoke(root, raw_request=b'{bad-json')
            self.assertEqual(failed["status"], "failed")
            self.assertIn("malformed request JSON", failed["failure"]["message"])
            self.assertEqual(len(trial.recorded_events(root)), 2)

    def test_all_describe_sections_capture_real_resources_and_read_literal_examples(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.prepared(folder)
            catalog = trial.read(root / "public/catalog.json")
            describe = next(tool for tool in catalog["tools"] if tool["name"] == "hia_describe")
            sections = describe["inputSchema"]["properties"]["section"]["enum"]
            self.assertEqual(set(sections), {"manifest", "language", "backend", "examples", "diagnostics", "plans"})
            for section in sections:
                with self.subTest(section=section):
                    outcome = trial.invoke(root, {"method": "tools/call", "params": {
                        "name": "hia_describe", "arguments": {"section": section}}})
                    self.assertEqual(outcome["status"], "returned", outcome["failure"])
                    self.assertEqual(outcome["response"]["status"], "completed")
                    self.assertTrue(outcome["artifact_sha256"])
                    self.assertNotIn("0" * 64, outcome["artifact_sha256"])
            with closing(trial.HIAAgentService(root / "state")) as service:
                reference = service.resources["verification_examples"]
                original, _ = service.store.get(reference, kind="discovery")
                catalog_sha = service.catalog_sha256
                self.assertEqual((root / "objects" / reference["sha256"]).read_bytes(), original)
                examples = trial.decode_data(original)
                self.assertIs(examples["example_references_issued"], False)
                self.assertIs(examples["execution_authority_granted"], False)
                self.assertIn(b"unissued-example-candidate", original)
                catalog_ref = examples["input_schema_resource"]
                self.assertEqual((root / "objects" / catalog_ref["sha256"]).read_bytes(),
                                 service.store.get(catalog_ref)[0])
            readback = trial.invoke(root, {"method": "tools/call", "params": {
                "name": "hia_read", "arguments": {"catalog_sha256": catalog_sha, "artifact": reference}}})
            self.assertEqual(readback["status"], "returned", readback["failure"])
            self.assertEqual(readback["response"]["result"]["content"].encode(), original)
            self.assertIsNone(readback["response"]["result"]["next_cursor"])
            self.assertEqual(len(trial.recorded_events(root)), len(sections) + 1)
            self.assertTrue(trial.verify(root)["original_tool_evidence_valid"])

    def test_foreign_and_malformed_references_cannot_borrow_an_already_seen_digest(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.prepared(folder)
            with closing(trial.HIAAgentService(root / "state")) as service, \
                    closing(AgentStore(Path(folder) / "foreign")) as foreign_store:
                payload = b"same bytes do not confer namespace authority"
                local = service.store.put(payload, "input")
                foreign = foreign_store.put(payload, "input")
                self.assertEqual(local["sha256"], foreign["sha256"])
                self.assertNotEqual(local, foreign)
                self.assertEqual(trial.capture(service, root, [local, local]), [local["sha256"]])
                malformed = {
                    "foreign": foreign,
                    "wrong-id": {**local, "id": "unissued-artifact"},
                    "wrong-uri": {**local, "uri": "hia://artifacts/unissued-artifact"},
                    "wrong-scheme": {**local, "uri": "https://example.invalid/artifact"},
                    "non-text-uri": {**local, "uri": 1},
                    "malformed-digest": {**local, "sha256": "not-a-digest"},
                    "non-text-digest": {**local, "sha256": []},
                    "extra-field": {**local, "issued": True},
                    "missing-id": {key: value for key, value in local.items() if key != "id"},
                }
                for name, reference in malformed.items():
                    with self.subTest(name=name), self.assertRaises(AgentRejected) as error:
                        # capture visits the final list element first. The
                        # genuine reference must already have populated seen.
                        trial.capture(service, root, [reference, local])
                    self.assertIn(error.exception.code, {"E_HIA_ARTIFACT_IDENTITY", "E_HIA_FIELDS"})

    def test_only_the_issued_examples_resource_can_mark_placeholder_literals(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.prepared(folder)
            with closing(trial.HIAAgentService(root / "state")) as service:
                issued = service.resources["verification_examples"]
                examples, _ = service.store.get_json(issued, kind="discovery")
                literal = examples["examples"]["core_equivalence"]["arguments"]["candidate"]
                self.assertEqual(trial.capture(service, root, issued),
                                 sorted({issued["sha256"], examples["input_schema_resource"]["sha256"]}))
                with self.assertRaises(AgentRejected) as error:
                    trial.capture(service, root, literal)
                self.assertEqual(error.exception.code, "E_HIA_ARTIFACT_IDENTITY")
                with self.assertRaises(AgentRejected):
                    trial.capture(service, root, examples)
                copied = service.store.json(examples, "input")
                self.assertEqual(copied["sha256"], issued["sha256"])
                self.assertNotEqual(copied, issued)
                # Even identical bytes copied into an ordinary input artifact
                # cannot inherit the issued discovery resource's interpretation.
                with self.assertRaises(AgentRejected) as error:
                    trial.capture(service, root, [copied, issued])
                self.assertEqual(error.exception.code, "E_HIA_ARTIFACT_IDENTITY")

    def test_examples_still_follow_and_check_their_real_catalog_reference(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.prepared(folder)
            with closing(trial.HIAAgentService(root / "state")) as service:
                examples = service.resources["verification_examples"]
                document, _ = service.store.get_json(examples, kind="discovery")
                catalog = document["input_schema_resource"]
                path = service.store.artifacts / catalog["sha256"]
                path.chmod(0o600)  # Inject corruption into this private test fixture.
                path.write_bytes(b"corrupted catalog")
                with self.assertRaises(AgentRejected) as error:
                    trial.capture(service, root, examples)
                self.assertEqual(error.exception.code, "E_HIA_ARTIFACT_CORRUPT")

    def test_duplicate_reference_rechecks_current_bytes_before_deduplicating(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.prepared(folder)
            with closing(trial.HIAAgentService(root / "state")) as service:
                reference = service.store.put(b"initial intact artifact", "input")
                original_get = service.store.get
                calls = []

                def corrupt_after_first_read(ref, **options):
                    calls.append(ref)
                    result = original_get(ref, **options)
                    if len(calls) == 1:
                        path = service.store.artifacts / ref["sha256"]
                        path.chmod(0o600)  # Simulate replacement after the first capture.
                        path.write_bytes(b"changed artifact")
                    return result

                with patch.object(service.store, "get", side_effect=corrupt_after_first_read), \
                        self.assertRaises(AgentRejected) as error:
                    trial.capture(service, root, [reference, reference])
                self.assertEqual(error.exception.code, "E_HIA_ARTIFACT_CORRUPT")
                self.assertEqual(len(calls), 2)

    def test_actual_native_control_still_has_unknown_model_cost_and_hold(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.prepared(folder, max_calls=128, wall_seconds=120)
            trial.invoke(root, {"method": "tools/list"})
            client = ToolClient(lambda name, args: trial.invoke(root,
                {"method": "tools/call", "params": {"name": name, "arguments": args}})["response"])
            session = Session(client, prefix="first_use_fixture")
            registered = trial.read(root / "public/task.json")
            workload, objective = registered["workload"], registered["objective"]
            session.freeze(workload)
            baseline = session.import_program(registered["source"])
            session.freeze(workload, baseline=baseline, objective=objective)
            candidate = session.import_program(add_program(increment=23, optimized=True, module="first_use_fixture"))
            base_check = session.verify(baseline)
            check = session.verify(candidate, base=baseline, claims=["core_admission", "behavior_equivalence"])
            base_build = session.emit(baseline, receipts=[base_check["verification_receipt"]])
            build = session.emit(candidate, receipts=[check["verification_receipt"]])
            encoded = session.encoding(candidate, build)
            receipts = [check["verification_receipt"], encoded["verification_receipt"]]
            evaluation = session.evaluate(base_build, build, receipts=receipts)
            client.result("hia_adopt", session.arguments(target_slot="first_use_fixture",
                expected_current={"generation": "0", "epoch": "0"}, candidate_artifact=build["native_artifact"],
                evaluation_receipt=evaluation["evaluation_receipt"], verification_receipts=receipts))
            judged = trial.judge(root)
            self.assertTrue(judged["task_success"], judged["failure"])
            self.assertEqual(judged["independent_native_cases"], 256)
            self.assertLess(judged["candidate_artifact_bytes"], judged["baseline_artifact_bytes"])
            self.assertEqual(judged["p1_acceptance"], "HOLD")
            self.assertIsNone(judged["model_tokens"])
            self.assertFalse(judged["fresh_agent_session_attested"])
            self.assertFalse(judged["full_cost_complete"])
            self.assertTrue(trial.verify(root)["original_tool_evidence_valid"])
            outcome_path = root / "events/0000.outcome.json"
            outcome = trial.read(outcome_path)
            outcome["response"]["formal_mcp_discovery"] = True
            outcome_path.write_bytes(trial.wire(outcome))
            with self.assertRaisesRegex(trial.TrialRejected, "original bytes changed"):
                trial.verify(root)
            with self.assertRaisesRegex(trial.TrialRejected, "already closed"):
                trial.invoke(root, {"method": "tools/list"})
            with self.assertRaisesRegex(trial.TrialRejected, "already exists"):
                trial.judge(root)

    def test_no_adoption_cannot_be_success(self):
        with tempfile.TemporaryDirectory() as folder:
            root = self.prepared(folder)
            judged = trial.judge(root)
            self.assertFalse(judged["task_success"])
            self.assertEqual(judged["p1_acceptance"], "HOLD")
            self.assertIn("catalog observation", judged["failure"]["message"])


if __name__ == "__main__":
    unittest.main()
