"""Real bounded release acceptance through tools, plus retention omission controls.

Borrowed execution tests require an explicit checked encoder. Altered metadata is never native input.
This in-process transport does not qualify an external Runtime MCP adapter.
"""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_contract import OBJECTIVE_SCHEMA, validate
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_assurance_profile import REQUIRED_CLAIMS, release_objective
from hepta.hia_scalar_call_execution_scope import PROFILE, scalar_call_execution_scope
from tools.hia_agent_native_qualification import Session, ToolClient


def masked(document, mask):
    result = deepcopy(document)
    block = result["functions"][0]["blocks"][0]
    block["ops"] = [
        {"op": "const", "args": [], "out": [{"name": "mask", "type": "u8"}], "attrs": {"value": mask}},
        {"op": "bit.and", "args": ["value", "mask"], "out": [{"name": "masked", "type": "u8"}], "attrs": {}}]
    block["term"]["values"] = ["masked"]
    return result


class DiscoveryTests(unittest.TestCase):
    def test_unselected_worker_does_not_advertise_release_authority(self):
        with tempfile.TemporaryDirectory(prefix="hia-release-discovery-") as directory:
            service = HIAAgentService(directory)
            try:
                session = Session(ToolClient(service.call, validate=False))
                description = session.read_json(session.manifest["resources"]["checked_release"])
                self.assertFalse(description["available"])
                self.assertIsNone(description["execution_profile"])
                self.assertNotIn("checked_release", session.profiles)
                self.assertNotIn("checked_release_objective", session.manifest["resources"])
                self.assertFalse(description["claims"]["absolute_safety_proved"])
            finally:
                service.close()

    def test_borrowed_owner_needs_both_pins_and_exclusive_selection(self):
        from hepta.hia_scalar_call_execution_scope import BORROWED_PROFILES, borrowed_word_execution_scope
        for profile in BORROWED_PROFILES:
            for manifest, pin in ((None, None), ("absent", None), (None, "0" * 64)):
                with self.assertRaises(ValueError):
                    with borrowed_word_execution_scope(profile, encoding_manifest=manifest, encoding_manifest_sha256=pin):
                        self.fail("unpinned borrowed execution")
            with scalar_call_execution_scope(PROFILE), self.assertRaisesRegex(ValueError, "explicit"):
                with borrowed_word_execution_scope(profile, encoding_manifest="absent", encoding_manifest_sha256="0" * 64):
                    self.fail("mixed operator selection")

    def test_selection_uses_existing_objective_schema(self):
        objective = release_objective()
        validate(objective, OBJECTIVE_SCHEMA)
        self.assertEqual(objective["required_claims"], list(REQUIRED_CLAIMS))
        objective["required_claims"].clear()
        self.assertEqual(release_objective()["required_claims"], list(REQUIRED_CLAIMS))

    def test_conditional_plan_preservation_is_not_final_byte_proof(self):
        # A scoped acceptance-method control, not a fabricated native proof.
        from tests.test_hia_scalar_call_semantic_acceptance import Fixture, leaf_programs
        program, _ = leaf_programs()
        fixture = Fixture(program, program, mode="selfhost-leaf", behavior={
            "checks": [{"claim": "behavior_equivalence", "status": "proved"}],
            "subject": {"kind": "core"}, "base_core_sha256": program.sha256})
        fixture.objective["required_claims"] = list(REQUIRED_CLAIMS)
        plan = {"id": "conditional-plan"}
        fixture.receipts["machine"]["subject"] = {"kind": "agent_machine_plan", "plan": plan}
        native = fixture._native
        def planned(artifact, context):
            data, metadata, core = native(artifact, context)
            metadata.update(machine_plan={"conditional": True}, codegen={"plan": plan})
            return data, metadata, core
        fixture._native = planned
        # Preserve the old conditional profile; the explicit release gate
        # requires an exact independent native-artifact proof instead.
        fixture._required_claims(fixture.context, fixture.candidate, fixture.refs, program.sha256)
        fixture.context["acceptance_profile"] = {"id": "hia-checked-release-v1"}
        from hepta.hia_agent_store import AgentRejected
        with self.assertRaises(AgentRejected) as caught:
            fixture._required_claims(fixture.context, fixture.candidate, fixture.refs, program.sha256)
        self.assertEqual(caught.exception.code, "E_HIA_CLAIM_REQUIRED")
        self.assertIn("lowering_refinement", str(caught.exception))


class ActualReleaseTests(unittest.TestCase):
    encoding_options = {}

    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-checked-release-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.selection = scalar_call_execution_scope(PROFILE, **cls.encoding_options)
        cls.selection.__enter__()
        cls.addClassCleanup(cls.selection.__exit__, None, None, None)
        cls.service = HIAAgentService(Path(cls.temporary.name) / "state")
        cls.addClassCleanup(cls.service.close)
        # The service validates its exact catalog; keep this gate independent
        # of the optional third-party jsonschema qualification client.
        cls.client = ToolClient(cls.service.call, validate=False)
        cls.session = Session(cls.client, prefix="checked-release")
        cls.resources = cls.session.manifest["resources"]
        cls.example = cls.session.read_json(cls.resources["examples"])
        cls.source = cls.example["core"]
        baseline_source = cls.session.artifact(masked(cls.source, 255))
        cls.context_result = cls.client.result("hia_context", cls.session.arguments(context=False,
            compiler_profile=cls.session.profiles["compiler"], target_profile=cls.session.profiles["target"],
            baseline_program=baseline_source, workload=cls.session.artifact(cls.example["workload"]),
            objective=cls.resources["checked_release_objective"], budget={
                "max_candidates": 32, "max_model_tokens": 0, "max_total_wall_ms": 600000,
                "max_native_wall_ms": 60000, "max_memory_bytes": "536870912",
                "cost_policy": cls.session.artifact(cls.example["cost_policy"])}))
        cls.session.context = cls.context_result["context"]
        cls.baseline = cls.session.import_program(masked(cls.source, 255))
        cls.candidate = cls.session.import_program(cls.source)
        baseline_core = cls.session.verify(cls.baseline)
        cls.core = cls.session.verify(cls.candidate)
        cls.behavior = cls.session.verify(cls.candidate, base=cls.baseline, claims=["behavior_equivalence"])
        cls.baseline_build = cls.session.emit(cls.baseline, receipts=[baseline_core["verification_receipt"]])
        cls.build = cls.session.emit(cls.candidate, receipts=[cls.core["verification_receipt"]])
        cls.machine = cls.native_proof(cls.candidate, cls.build)
        cls.receipts = [result["verification_receipt"] for result in (cls.core, cls.behavior, cls.machine)]
        for result in (cls.core, cls.behavior, cls.machine):
            if any(check["status"] != "proved" for check in result["checks"]):
                raise AssertionError("actual release proof incomplete: " + str(result["checks"]))
        cls.evaluation = cls.session.evaluate(cls.baseline_build, cls.build, receipts=cls.receipts)
        cls.evaluation_record = cls.session.read_json(cls.evaluation["evaluation_receipt"])
        cls.measurements = cls.session.read_json(cls.evaluation["measurements"])

    @classmethod
    def native_proof(cls, candidate, build):
        return cls.client.result("hia_verify", cls.session.arguments(candidate=candidate, base_program=None,
            validation_profile=cls.session.profiles["validation_scalar_calls"], claims=["lowering_refinement"],
            subject={"kind": "native_artifact", "backend_profile": cls.session.backend,
                "native_artifact": build["native_artifact"], "build_receipt": build["build_receipt"]}))

    def adopt_arguments(self, slot, *, receipts=None, evaluation=None):
        return self.session.arguments(target_slot=slot, expected_current={"generation": "0", "epoch": "0"},
            candidate_artifact=self.build["native_artifact"],
            evaluation_receipt=evaluation or self.evaluation["evaluation_receipt"],
            verification_receipts=self.receipts if receipts is None else receipts)

    def assert_no_slot(self, slot):
        self.assertIsNone(self.service.store.db.execute("SELECT name FROM slots WHERE name=?", (slot,)).fetchone())

    def test_discovered_objective_selects_the_recorded_release_profile(self):
        description = self.session.read_json(self.resources["checked_release"])
        self.assertTrue(description["available"])
        self.assertEqual(description["execution_profile"], PROFILE)
        self.assertEqual(description["required_claims"], list(REQUIRED_CLAIMS))
        self.assertEqual(description["native_validation_profile"], self.session.profiles["validation_scalar_calls"])
        self.assertEqual(self.example["objective"], release_objective())
        context = self.session.read_json(self.context_result["manifest"])
        self.assertEqual(context["acceptance_profile"], self.session.profiles["checked_release"])
        self.assertEqual(context["objective"], self.resources["checked_release_objective"])
        self.assertFalse(context["context_is_execution_authority"])
        for section in ("backend", "examples"):
            resources = self.client.result("hia_describe", {"section": section})["resources"]
            self.assertIn(self.resources["checked_release"], resources)
            self.assertIn(self.resources["checked_release_objective"], resources)

    def test_all_three_relations_and_two_owned_loaded_observations_adopt(self):
        self.assertTrue(self.evaluation["planned_workload_complete"])
        self.assertIn(self.evaluation["outcome"], ("improved", "unchanged"))
        normal = [self.measurements["native_runs"][label]["normal"] for label in ("baseline", "candidate")]
        self.assertEqual(len({row["report"]["worker_pid"] for row in normal}), 2)
        for row in normal:
            self.assertEqual(len(row["execution_queries"]), 15)
            self.assertIn("loaded_before", row["report"])
            self.assertIn("loaded_after", row["report"])
        result = self.client.result("hia_adopt", self.adopt_arguments("checked-release-positive"))
        self.assertEqual(result["current"], {"generation": "1", "epoch": "1"})
        self.assertEqual(result["active_artifact"], self.build["native_artifact"])

    def test_omitting_any_required_receipt_refuses_evaluation_and_adoption(self):
        for index, claim in enumerate(REQUIRED_CLAIMS):
            receipts = self.receipts[:index] + self.receipts[index + 1:]
            slot = "checked-release-missing-" + claim
            evaluate = self.session.arguments(baseline_artifact=self.baseline_build["native_artifact"],
                candidate_artifact=self.build["native_artifact"], build_receipt=self.build["build_receipt"],
                verification_receipts=receipts)
            for tool, arguments in (("hia_evaluate", evaluate),
                    ("hia_adopt", self.adopt_arguments(slot, receipts=receipts))):
                with self.subTest(tool=tool, claim=claim), patch("subprocess.Popen",
                        side_effect=AssertionError("omitted proof started a child")):
                    response = self.client.call(tool, arguments, expected_status="rejected")
                    self.assertEqual(response["error"]["code"], "E_HIA_CLAIM_REQUIRED")
                    self.assertIn(claim, response["error"]["message"])
            self.assert_no_slot(slot)

    def test_incomplete_original_execution_evidence_cannot_adopt(self):
        for omitted in ("query", "process", "loaded_before", "loaded_after"):
            measurements = deepcopy(self.measurements)
            normal = measurements["native_runs"]["candidate"]["normal"]
            if omitted == "query":
                normal["execution_queries"].pop()
            elif omitted == "process":
                del normal["execution_process_output"]
            else:
                del normal["report"][omitted]
            # Public hia_artifact inputs cannot issue these private receipt kinds.
            evaluation = deepcopy(self.evaluation_record)
            evaluation["measurements"] = self.service.store.json(measurements, "measurements")
            evaluation_ref = self.service.store.json(evaluation, "evaluation-receipt")
            slot = "checked-release-incomplete-" + omitted
            with self.subTest(omitted=omitted):
                response = self.client.call("hia_adopt",
                    self.adopt_arguments(slot, evaluation=evaluation_ref), expected_status="rejected")
                self.assertIn(response["error"]["code"], ("E_HIA_EXECUTION_BINDING", "E_HIA_PROOF_SCOPE"))
                self.assert_no_slot(slot)

    def test_real_counterexample_cannot_be_replaced_by_sample_agreement(self):
        candidate = self.session.import_program(masked(self.source, 127))
        admitted = self.session.verify(candidate)
        behavior = self.session.verify(candidate, base=self.baseline, claims=["behavior_equivalence"])
        self.assertEqual(behavior["checks"][0]["status"], "refuted")
        build = self.session.emit(candidate, receipts=[admitted["verification_receipt"]])
        machine = self.native_proof(candidate, build)
        self.assertEqual(machine["checks"][0]["status"], "proved")
        from hepta.hia_program import execute_program, verify_program
        for source in (masked(self.source, 255), masked(self.source, 127)):
            self.assertEqual(execute_program(verify_program(source), "identity", [23])["values"], [23])
        response = self.client.call("hia_evaluate", self.session.arguments(
            baseline_artifact=self.baseline_build["native_artifact"], candidate_artifact=build["native_artifact"],
            build_receipt=build["build_receipt"], verification_receipts=[result["verification_receipt"]
                for result in (admitted, behavior, machine)]), expected_status="rejected")
        self.assertEqual(response["error"]["code"], "E_HIA_CLAIM_REQUIRED")
        self.assertIn("behavior_equivalence", response["error"]["message"])


def checked_encoding_case(manifest):
    """Reuse every original release acceptance and refusal with the pinned image."""
    from hashlib import sha256
    import json
    import subprocess
    import sys

    raw = manifest.read_bytes()
    pin = sha256(raw).hexdigest()
    value = json.loads(raw)

    class CheckedEncodingTests(ActualReleaseTests):
        encoding_options = {"encoding_manifest": str(manifest), "encoding_manifest_sha256": pin}

        def test_checked_backend_discovery_and_actual_encoding(self):
            from hepta.hia_machine_x64 import _selected_owner
            from hepta.hia_machine_encoding_native import NativeMachineEncoding
            from hepta.hia_scalar_call_execution_scope import checked_encoding_identity
            owner = _selected_owner()
            self.assertIs(type(owner), NativeMachineEncoding)
            self.assertGreater(owner.calls["ret"], 0)
            self.assertGreater(owner.calls["call_prefix"], 0)
            expected = {key: value[key] for key in (
                "schema", "source_sha256", "compiler_sha256", "image_sha256")}
            expected["manifest_sha256"] = pin
            self.assertEqual(checked_encoding_identity(), expected)
            backend, _ = self.service.store.get_json(self.service.profile_artifacts["backend"])
            self.assertEqual(backend["machine_encoding"], expected)

        def test_worker_selects_only_the_pinned_backend(self):
            worker = [sys.executable, "-B", "-E", "-s", "-m", "hepta.hia_agent_worker",
                      "--installation-manifest"]
            profile = ["--scalar-call-execution-profile", PROFILE]
            owner = ["--scalar-call-encoding-manifest", str(manifest),
                     "--scalar-call-encoding-manifest-sha256", pin]

            def observe(args):
                return subprocess.run(worker + args, capture_output=True, timeout=30)

            selected, reference = observe(profile + owner), observe(profile)
            self.assertEqual(selected.returncode, 0, selected.stderr)
            self.assertEqual(reference.returncode, 0, reference.stderr)
            self.assertEqual(json.loads(selected.stdout), self.service.identities)
            self.assertNotEqual(json.loads(reference.stdout)["backend_sha256"],
                                self.service.identities["backend_sha256"])
            for args in (owner, profile + owner[:2], profile + owner[2:],
                         profile + owner[:-1] + ["0" * 64]):
                with self.subTest(arguments=args):
                    failed = observe(args)
                    self.assertEqual((failed.returncode, failed.stdout), (2, b""))

        def test_selection_rejects_snapshot_drift_and_wrong_source(self):
            from hepta.hia_machine_encoding_native import CheckedMachineEncoding
            with tempfile.TemporaryDirectory() as directory:
                local = Path(directory) / "manifest.json"
                image = Path(directory) / "image.bin"
                image.write_bytes((manifest.parent / value["image_path"]).read_bytes())
                local.write_text(json.dumps(dict(value, image_path=image.name)))
                digest = sha256(local.read_bytes()).hexdigest()
                selection = CheckedMachineEncoding(str(local), digest)
                image.write_bytes(image.read_bytes() + b"x")
                with self.assertRaises(ValueError):
                    selection.check()
                with self.assertRaisesRegex(ValueError, "executable identity"):
                    CheckedMachineEncoding(str(local), digest)
                local.write_text(json.dumps(dict(value, image_path=image.name, source_sha256="0" * 64)))
                with self.assertRaisesRegex(ValueError, "source identity"):
                    CheckedMachineEncoding(str(local), sha256(local.read_bytes()).hexdigest())

    return CheckedEncodingTests


def checked_borrowed_case(manifest, profile):
    """Run with the checked encoding fixture. Each profile has its own installation and state."""
    from hashlib import sha256
    from hepta.hia_scalar_call_execution_scope import (
        BORROWED_RANGES, borrowed_word_execution_scope, checked_encoding_identity)
    from hepta.hia_agent_borrowed_execution import FIELD, validation_name

    class CheckedBorrowedTests(unittest.TestCase):
        @classmethod
        def setUpClass(cls):
            temp = tempfile.TemporaryDirectory(prefix="hia-borrowed-release-")
            cls.addClassCleanup(temp.cleanup)
            cls.pin = sha256(manifest.read_bytes()).hexdigest()
            owner = borrowed_word_execution_scope(profile, encoding_manifest=str(manifest),
                                                  encoding_manifest_sha256=cls.pin)
            owner.__enter__()
            cls.addClassCleanup(owner.__exit__, None, None, None)
            cls.root = Path(temp.name) / "state"
            cls.service = HIAAgentService(cls.root)
            cls.addClassCleanup(cls.service.close)
            cls.client = ToolClient(cls.service.call, validate=False)
            s = cls.session = Session(cls.client, prefix="borrowed")
            cls.example = s.read_json(s.manifest["resources"]["examples"])
            cls.baseline = s.artifact(cls.example["core"])
            workload = deepcopy(cls.example["workload"])
            workload.update(warmup_iterations=1, repetitions=2)
            case = deepcopy(workload["cases"][0])
            case["arguments"][-1] = {"byte_length": 12, "fill_byte": 43}
            workload["cases"].append(case)
            frozen = s.freeze(workload, baseline=cls.baseline, objective=cls.example["objective"])
            cls.context = s.read_json(frozen["manifest"])
            c = cls.candidate = s.import_program(cls.example["core"])
            cls.core = s.verify(c)
            cls.behavior = s.verify(c, base=c, claims=["behavior_equivalence"])
            cls.build = s.emit(c, receipts=[cls.core["verification_receipt"]])
            cls.artifact = cls.build["native_artifact"]
            cls.subject = {"kind": "native_artifact", "backend_profile": s.backend,
                           "native_artifact": cls.artifact, "build_receipt": cls.build["build_receipt"]}
            args = cls.proof_args = s.arguments(candidate=c, base_program=None, subject=cls.subject,
                validation_profile=s.profiles[validation_name(profile)], claims=["lowering_refinement"])
            cls.proof = cls.client.result("hia_verify", args)
            cls.receipts = [r["verification_receipt"] for r in (cls.core, cls.behavior, cls.proof)]
            cls.result = s.evaluate(cls.build, cls.build, receipts=cls.receipts)
            cls.evaluation = s.read_json(cls.result["evaluation_receipt"])
            cls.measurements = s.read_json(cls.result["measurements"])

        def adopt(self, slot, *, receipts=None, evaluation=None):
            return self.session.arguments(target_slot=slot, expected_current={"generation": "0", "epoch": "0"},
                candidate_artifact=self.artifact, evaluation_receipt=evaluation or self.result["evaluation_receipt"],
                verification_receipts=self.receipts if receipts is None else receipts)

        def test_explicit_profile_uses_actual_encoder_and_exact_proof(self):
            from hepta.hia_machine_x64 import _selected_owner
            release = self.session.read_json(self.session.manifest["resources"]["checked_release"])
            self.assertEqual(release["native_validation_profile"], self.session.profiles[validation_name(profile)])
            self.assertEqual(release["execution_profile"], profile)
            self.assertEqual(self.example["objective"], release_objective())
            self.assertEqual(self.context["acceptance_profile"], self.session.profiles["checked_release"])
            self.assertNotIn("validation_scalar_calls", self.session.profiles)
            backend, _ = self.service.store.get_json(self.service.profile_artifacts["backend"])
            self.assertEqual(backend["machine_encoding"], checked_encoding_identity())
            self.assertEqual(backend["borrowed_byte_snapshots"]["independent_native_refinement"], validation_name(profile))
            self.assertEqual(backend["limits"]["borrowed_ranges"], 2 if profile == BORROWED_RANGES else 1)
            self.assertEqual(checked_encoding_identity()["manifest_sha256"], self.pin)
            self.assertGreater(_selected_owner().calls["bswap"], 0)
            for proof in (self.core, self.behavior, self.proof):
                self.assertEqual([c["status"] for c in proof["checks"]], ["proved"])
            self.assertEqual(self.client.result("hia_verify", self.proof_args), self.proof)
            self.assertEqual(self.result["outcome"], "unchanged")
            self.assertTrue(self.result["planned_workload_complete"])
            self.assertEqual(self.evaluation[FIELD], profile)
            for label in ("baseline", "candidate"):
                run = self.measurements["native_runs"][label]["normal"]
                self.assertEqual(run[FIELD], profile)
                self.assertEqual(len(run["execution_queries"]), 15)
                self.assertEqual(run["report"]["measured_calls"], 4)
                self.assertEqual(run["report"]["abi_probe_calls"], 2)
                self.assertEqual(run["buffer_snapshots"][1]["buffers"][-1]["byte_length"], 12)

        def test_worker_selection_is_exclusive_and_cross_profile_replay_fails(self):
            import json
            import subprocess
            import sys
            from hepta.hia_scalar_call_execution_scope import BORROWED_PROFILES
            from tools.qualify_hia_agent_scalar_call_execution import WorkerTransport
            cmd = [sys.executable, "-B", "-E", "-s", "-m", "hepta.hia_agent_worker", "--installation-manifest"]
            args = ["--borrowed-word-encoding-manifest", str(manifest),
                    "--borrowed-word-encoding-manifest-sha256", self.pin]
            selection = ["--borrowed-word-execution-profile", profile]
            for invalid in (args, selection, selection + args[:-1] + ["0" * 64],
                    selection + args + ["--scalar-call-execution-profile", PROFILE]):
                result = subprocess.run(cmd + invalid, capture_output=True, timeout=30)
                self.assertEqual((result.returncode, result.stdout), (2, b""))
            other, = [value for value in BORROWED_PROFILES if value != profile]
            result = subprocess.run(cmd + [selection[0], other] + args, capture_output=True, check=True, timeout=30)
            identities = json.loads(result.stdout)
            self.assertNotEqual(identities["backend_sha256"], self.service.identities["backend_sha256"])
            worker = WorkerTransport(self.root.parent, self.root, identities, encoding_args=args, borrowed_profile=other)
            self.assertEqual(worker("hia_verify", self.proof_args)["error"]["code"], "E_HIA_REQUEST_CONFLICT")

        def test_same_elf_different_build_receipt_is_not_the_proved_subject(self):
            # Retain the same exact machine inputs under a different original
            # admission list. Neither this test nor the public client changes bytes.
            original, _ = self.service.store.get_json(self.build["build_receipt"], kind="build-receipt")
            alternate = dict(original, verification_receipts=self.receipts[:2])
            ref = self.service.store.json(alternate, "build-receipt")
            self.assertNotEqual(ref, self.build["build_receipt"])
            args = self.session.arguments(baseline_artifact=self.artifact, candidate_artifact=self.artifact,
                build_receipt=ref, verification_receipts=self.receipts)
            with patch("subprocess.Popen", side_effect=AssertionError("different proof started evaluation")):
                denied = self.client.call("hia_evaluate", args, expected_status="rejected")
            self.assertEqual(denied["error"]["code"], "E_HIA_CLAIM_REQUIRED")
            self.assertIn("lowering_refinement", denied["error"]["message"])
            record = self.service.store.json(dict(self.evaluation, build_receipt=ref), "evaluation-receipt")
            denied = self.client.call("hia_adopt", self.adopt("other-build", evaluation=record),
                                      expected_status="rejected")
            self.assertEqual(denied["error"]["code"], "E_HIA_CLAIM_REQUIRED")
            self.assertIsNone(self.service.inspect_slot("other-build")["active_artifact"])

        def test_missing_policy_or_baseline_is_rejected(self):
            s = self.session
            for baseline, objective in ((None, release_objective()),
                    (self.baseline, dict(release_objective(), required_claims=["core_admission"]))):
                args = s.arguments(context=False, compiler_profile=s.profiles["compiler"], target_profile=s.profiles["target"],
                    baseline_program=baseline, workload=s.artifact(self.example["workload"]), objective=s.artifact(objective),
                    budget=self.context["budget"])
                denial = self.client.call("hia_context", args, expected_status="rejected")
                self.assertEqual(denial["error"]["code"], "E_HIA_EXECUTION_PROFILE")

        def test_three_range_validation_domain_stays_outside_execution(self):
            from tests.test_hia_safe_core_word_memory import ranges_document
            s = self.session
            source = ranges_document(("readbuf", "mutbuf", "readbuf"))
            workload = deepcopy(self.example["workload"])
            workload["foreign_buffer_exports"][0]["function"] = "ranges"
            case = workload["cases"][0]
            case.update(function="ranges", arguments=[{"byte_length": 8, "fill_byte": b} for b in (1, 0, 2)])
            args = s.arguments(context=False, compiler_profile=s.profiles["compiler"], target_profile=s.profiles["target"],
                baseline_program=s.artifact(source), workload=s.artifact(workload),
                objective=s.artifact(release_objective()), budget=self.context["budget"])
            denied = self.client.call("hia_context", args, expected_status="rejected")
            self.assertEqual(denied["error"]["code"], "E_HIA_EXECUTION_PROFILE")

        def test_changed_core_or_object_cannot_emit(self):
            s = self.session
            changed = deepcopy(self.example["core"])
            changed["functions"][0]["blocks"][0]["ops"][-1]["attrs"]["value"] = 1
            c = s.import_program(changed)
            for candidate, mode in ((c, "shared"), (self.candidate, "object")):
                args = s.arguments(candidate=candidate, backend_profile=s.backend, output_kind=mode,
                    codegen={"kind": "canonical", "lowering_profile": s.profiles["lowering"]},
                    verification_receipts=[s.verify(candidate)["verification_receipt"]])
                denied = self.client.call("hia_emit", args, expected_status="rejected")
                self.assertEqual(denied["error"]["code"], "E_HIA_EXECUTION_PROFILE")

        def test_unsupported_profile_or_missing_relation_blocks_evaluation_and_adoption(self):
            s = self.session
            legacy = s.verify(self.candidate, subject=self.subject, claims=["lowering_refinement"])
            self.assertEqual(legacy["checks"][0]["status"], "unsupported")
            invalid = [self.receipts[:i] + self.receipts[i + 1:] for i in range(3)]
            invalid.append(self.receipts[:2] + [legacy["verification_receipt"]])
            for index, receipts in enumerate(invalid):
                slot = "missing-" + str(index)
                args = s.arguments(baseline_artifact=self.artifact, candidate_artifact=self.artifact,
                    build_receipt=self.build["build_receipt"], verification_receipts=receipts)
                with self.subTest(index=index), patch("subprocess.Popen", side_effect=AssertionError("unproved execution")):
                    denial = self.client.call("hia_evaluate", args, expected_status="rejected")
                    self.assertEqual(denial["error"]["code"], "E_HIA_CLAIM_REQUIRED")
                    denial = self.client.call("hia_adopt", self.adopt(slot, receipts=receipts), expected_status="rejected")
                    self.assertEqual(denial["error"]["code"], "E_HIA_RECEIPT_BINDING")
                    self.assertIsNone(self.service.inspect_slot(slot)["active_artifact"])

        def test_retained_originals_required_before_adoption(self):
            for omission in ("execution_subject", "buffer_snapshots", "execution_process_output", "execution_queries",
                             "loaded_after", "loaded_before", "case_sha256", "vm", "reference_runs"):
                measurements = deepcopy(self.measurements)
                normal = measurements["native_runs"]["candidate"]["normal"]
                if omission == "vm":
                    measurements["reference_runs"]["candidate"]["report"]["observations"][0]["buffers"] = []
                elif omission in measurements:
                    del measurements[omission]
                elif omission in normal:
                    del normal[omission]
                else:
                    del normal["report"][omission]
                # These private receipt kinds cannot be issued by hia_artifact.
                record = dict(self.evaluation, measurements=self.service.store.json(measurements, "measurements"))
                ref = self.service.store.json(record, "evaluation-receipt")
                with self.subTest(omission=omission):
                    denied = self.client.call("hia_adopt", self.adopt(omission, evaluation=ref), expected_status="rejected")
                    self.assertEqual(denied["error"]["code"], "E_HIA_EXECUTION_BINDING")
                    self.assertIsNone(self.service.inspect_slot(omission)["active_artifact"])

        def test_reopened_lease_refuses_short_ranges_and_keeps_bytes_private(self):
            args = self.adopt("borrowed-positive")
            adopted = self.client.call("hia_adopt", args)
            self.assertEqual(self.client.call("hia_adopt", args), adopted)
            lease = self.service.acquire_slot("borrowed-positive")
            service = HIAAgentService(self.root)
            try:
                case = self.example["workload"]["cases"][0]
                short = deepcopy(case["arguments"])
                short[-1]["byte_length"] = 7
                result = service.invoke_lease(lease, case["function"], short)
                self.assertNotEqual(result["status"], "returned")
                self.assertEqual(result["buffers"], [])
                denied, _ = service.store.get_json(result["execution_receipt"], kind="lease-execution-receipt")
                self.assertEqual(denied["outcome"]["execution_queries"], [])
                result = service.invoke_lease(lease, case["function"], case["arguments"])
                self.assertEqual(result["status"], "returned")
                self.assertEqual(result[FIELD], profile)
                target, _ = service.store.get(result["buffers"][-1]["artifact"], kind="invocation-buffer")
                self.assertEqual(target, bytes.fromhex("0102030405060708") if profile == BORROWED_RANGES
                                 else (17).to_bytes(8, "big"))
                service.release_slot(lease)
            finally:
                service.close()

    return CheckedBorrowedTests


if __name__ == "__main__":
    unittest.main()
