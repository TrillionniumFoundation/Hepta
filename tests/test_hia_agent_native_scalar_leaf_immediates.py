"""Explicit immediate-v2 Agent selection and proof-boundary source controls.

The source-only positive selections below use a clearly labelled fake manifest
owner. They do not qualify a native producer, a cold build or an installation.
The native public lifecycle suite uses a separate exact-source fixture.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import Mock, patch

from hepta.hia_agent_contract import (
    SCALAR_LEAF_PLAN_SCHEMA, SCALAR_LEAF_IMMEDIATES_PLAN_SCHEMA, validate)
from hepta.hia_agent_leaf_versions import LEAF_V1, LEAF_IMMEDIATES_V2, leaf_version
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, digest
from hepta.hia_compiler_leaf_producer import SelfhostLeafProducer
from hepta.hia_compiler_leaf_immediates_producer import (
    DELIVERY, EXECUTION, SelfhostLeafImmediatesProducer)
from hepta.hia_compiler_producer import compiler_producer_scope, selected_compiler_producer
from hepta.hia_program import verify_program
from hepta.hia_scalar_leaf_immediates_native import _frame
from tools.hia_agent_native_qualification import Session, ToolClient, add_program, exhaustive_u8_workload


def immediate_pair(value=7, form="rhs_simm8"):
    program = add_program(optimized=True)
    program["schema"] = "hepta.hia.program.v8"
    program["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = value
    checked = verify_program(program)
    plan = {"schema": "hepta.hia.scalar-leaf-plan.v2",
        "profile": "hepta.hia.pure-u8-sysv-leaf.x86_64.v2",
        "core_sha256": checked.sha256,
        "value_registers": {"x": "r8", "increment": "r9", "answer": "rdx"},
        "constant_forms": {"increment": "embedded_only"},
        "operation_forms": {"answer": form}}
    return program, plan


def source_selection():
    """A source control fixture, never a claimed native manifest validation."""
    return SimpleNamespace(sha256="1" * 64, check=Mock(), value={
        "executable_sha256": "2" * 64, "image_sha256": "3" * 64,
        "source_sha256": {"source-control-only": "4" * 64},
        "compiler_sha256": "5" * 64, "cold_report_sha256": "6" * 64})


class ImmediateLeafSelectionTests(unittest.TestCase):
    def test_exact_pairs_reject_before_manifest_access(self):
        with patch("hepta.hia_compiler_leaf_immediates_producer._Selection",
                   side_effect=AssertionError("manifest access")):
            for execution in ("", True, 1, {}, LEAF_V1.execution):
                with self.subTest(execution=execution), self.assertRaises(ValueError):
                    SelfhostLeafImmediatesProducer("/missing", "0" * 64,
                        delivery_profile=DELIVERY, execution_profile=execution)
            for delivery in (None, "", LEAF_V1.delivery, "selfhost-scalar-leaf-v2"):
                with self.subTest(delivery=delivery), self.assertRaises(ValueError):
                    SelfhostLeafImmediatesProducer("/missing", "0" * 64,
                        delivery_profile=delivery, execution_profile=EXECUTION)
        for delivery, execution in ((DELIVERY, None), (DELIVERY, EXECUTION), (None, EXECUTION)):
            with self.subTest(pair=(delivery, execution)), self.assertRaisesRegex(ValueError, "requires both compiler"):
                with compiler_producer_scope(delivery_profile=delivery, execution_profile=execution):
                    self.fail("unpaired selection was admitted")

    def test_explicit_factory_is_separate_and_scope_restores(self):
        fake = source_selection()
        with patch("hepta.hia_compiler_leaf_immediates_producer._Selection", return_value=fake), \
             patch("hepta.hia_compiler_leaf_producer._Selection", side_effect=AssertionError("v1 owner")):
            with compiler_producer_scope("/missing", "1" * 64,
                    delivery_profile=DELIVERY, execution_profile=EXECUTION) as producer:
                self.assertIs(type(producer), SelfhostLeafImmediatesProducer)
                self.assertIs(selected_compiler_producer(), producer)
                description = producer.description()
                self.assertEqual(description["delivery_profile"], DELIVERY)
                self.assertEqual(description["execution_profile"], EXECUTION)
                self.assertEqual(description["scalar_instruction_profile"], LEAF_IMMEDIATES_V2.instruction_profile)
                self.assertEqual(description["manifest_schema"], "hepta.hia.native-scalar-leaf-producer.v2")
                self.assertFalse(description["whole_worker_self_hosted"])
        self.assertIsNone(selected_compiler_producer())

    def test_v1_selection_and_unknown_v2_spelling_stay_closed(self):
        with patch("hepta.hia_compiler_leaf_producer._Selection", side_effect=AssertionError("manifest access")):
            with self.assertRaises(ValueError):
                SelfhostLeafProducer("/missing", "0" * 64,
                    delivery_profile=LEAF_V1.delivery, execution_profile=EXECUTION)
        for name in (None, True, {}, "selfhost-scalar-leaf-v2"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                leaf_version(name)
        from hepta.hia_selfhost_leaf_proof import METHOD, DOMAIN, SERVICE_PROFILE
        self.assertEqual((METHOD, DOMAIN, SERVICE_PROFILE),
                         (LEAF_V1.method, LEAF_V1.domain, LEAF_V1.service_profile))

    def test_plan_versions_do_not_cross_and_all_forms_are_explicit(self):
        program, plan = immediate_pair()
        before = deepcopy(plan)
        validate(plan, SCALAR_LEAF_IMMEDIATES_PLAN_SCHEMA, "v2")
        _frame(verify_program(program), plan)
        self.assertEqual(plan, before)
        with self.assertRaises(ValueError):
            validate(plan, SCALAR_LEAF_PLAN_SCHEMA, "v1")
        old = {key: plan[key] for key in ("schema", "profile", "core_sha256", "value_registers")}
        old.update(schema="hepta.hia.scalar-leaf-plan.v1", profile="hepta.hia.pure-u8-sysv-leaf.x86_64.v1")
        validate(old, SCALAR_LEAF_PLAN_SCHEMA, "v1")
        with self.assertRaises(ValueError):
            validate(old, SCALAR_LEAF_IMMEDIATES_PLAN_SCHEMA, "v2")
        for key in ("constant_forms", "operation_forms"):
            changed = deepcopy(plan)
            changed[key] = {}
            with self.subTest(key=key), self.assertRaises(ValueError):
                _frame(verify_program(program), changed)

    def test_default_public_caller_cannot_activate_v2(self):
        with tempfile.TemporaryDirectory() as temporary:
            service = HIAAgentService(Path(temporary) / "state")
            try:
                session = Session(ToolClient(service.call), prefix="default-immediate-leaf-refusal")
                session.freeze(exhaustive_u8_workload())
                program, plan = immediate_pair()
                candidate = session.import_program(program)
                with patch("hepta.hia_compiler_leaf_immediates_producer.emit_native_scalar_leaf_immediates",
                           side_effect=AssertionError("unselected v2 native emission")):
                    response = session.client.call("hia_emit", session.arguments(
                        candidate=candidate, backend_profile=session.backend, output_kind="shared",
                        codegen={"kind": "explicit_scalar_leaf", "plan_profile": session.profiles["plan"],
                                 "plan": session.artifact(plan)}, verification_receipts=[]),
                        expected_status="rejected")
                self.assertEqual(response["error"]["code"], "E_HIA_SELFHOST_PROFILE")
            finally:
                service.close()

    def test_delivery_only_discovery_names_its_exact_policy(self):
        with tempfile.TemporaryDirectory() as temporary, \
             patch("hepta.hia_compiler_leaf_immediates_producer._Selection", return_value=source_selection()), \
             compiler_producer_scope("/missing", "1" * 64, delivery_profile=DELIVERY):
            service = HIAAgentService(Path(temporary) / "state")
            try:
                session = Session(ToolClient(service.call), prefix="source-discovery-only")
                backend = session.read_json(service.profile_artifacts["backend"])
                plan = session.read_json(service.resources["plan_schema"])
                self.assertEqual(backend["delivery_profile"], DELIVERY)
                self.assertEqual(backend["scalar_instruction_profile"], LEAF_IMMEDIATES_V2.instruction_profile)
                self.assertFalse(backend["evaluate_supported"])
                self.assertFalse(backend["adopt_supported"])
                self.assertNotIn("execution_profile", backend)
                self.assertEqual(plan, SCALAR_LEAF_IMMEDIATES_PLAN_SCHEMA)
                self.assertIn("selfhost_shared_guide", service.resources)
                self.assertFalse(service._selfhost_execution())
            finally:
                service.close()

    def test_old_raw_subject_cannot_be_relabelled_for_v2(self):
        from hepta import hia_agent_leaf_execution as v1
        from hepta import hia_agent_leaf_immediates_execution as v2
        from hepta.hia_selfhost_leaf_immediates_proof import consume_execution_validation
        program = verify_program(immediate_pair()[0])
        old = v1.raw_subject(program, b"source-object", b"source-final")
        new = v2.raw_subject(program, b"source-object", b"source-final")
        self.assertNotIn("scalar_instruction_profile", old)
        self.assertEqual(new, {**old, "scalar_instruction_profile": LEAF_IMMEDIATES_V2.instruction_profile})
        for raw in (old, {**new, "scalar_instruction_profile": "v1"}):
            with self.subTest(raw=raw), \
                 patch("hepta.hia_selfhost_leaf_immediates_proof._consume_raw_validation",
                       side_effect=AssertionError("invalid scope reached solver consumer")), \
                 self.assertRaises(AgentRejected):
                consume_execution_validation({}, raw, deadline_met=True)

    def test_loaded_observation_requires_same_fresh_subject_and_policy(self):
        from hepta.hia_agent_leaf_execution import _loaded_policy_binding
        subject = {"scalar_instruction_profile": LEAF_IMMEDIATES_V2.instruction_profile,
                   "object_sha256": "1" * 64, "final_image_sha256": "2" * 64}
        observation = {"image_binding": {"object_sha256": "1" * 64, "final_image_sha256": "2" * 64}}
        proof = {"subject": subject, "image_binding": observation["image_binding"]}
        result = _loaded_policy_binding(observation, proof, subject, LEAF_IMMEDIATES_V2)
        self.assertEqual(result["scalar_instruction_profile"], subject["scalar_instruction_profile"])
        self.assertEqual(result["proved_subject_sha256"], digest(subject))
        self.assertNotIn("scalar_instruction_profile", observation)
        self.assertIs(_loaded_policy_binding(observation, proof, subject, LEAF_V1), observation)
        for changed in ({**proof, "subject": {}}, {**proof, "image_binding": {}}):
            with self.subTest(proof=changed), self.assertRaises(AgentRejected):
                _loaded_policy_binding(observation, changed, subject, LEAF_IMMEDIATES_V2)

    def test_preflight_exact_v2_manifest_tuple_and_pair(self):
        from tools.hia_candidate_preflight import validate_selection, validate_selected_manifests
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "manifest.json"
            value = {"schema": "hepta.hia.native-scalar-leaf-producer.v2",
                "profile": "hepta.hia.native-pure-u8-leaf-producer.x86_64.v2",
                "output_profile": "elf-relocatable", "target": "x86_64-unknown-linux-gnu"}
            def selection(document):
                raw = json.dumps(document).encode()
                path.write_bytes(raw)
                return {"selfhost_compiler_manifest": str(path),
                    "selfhost_compiler_sha256": sha256(raw).hexdigest(),
                    "selfhost_delivery_profile": DELIVERY, "selfhost_execution_profile": EXECUTION}
            selected = selection(value)
            validate_selection(selected)
            # These are version/tuple controls. The selected Runtime's real
            # pinned reader is loaded only by the separate preflight integration.
            with patch("tools.hia_candidate_preflight.read_json", return_value=(value, {})) as read:
                validate_selected_manifests(selected)
                read.assert_called_once_with(path, "selected selfhost_compiler",
                                             selected["selfhost_compiler_sha256"])
            for key in value:
                changed = {**value, key: "wrong"}
                with self.subTest(key=key), \
                     patch("tools.hia_candidate_preflight.read_json", return_value=(changed, {})), \
                     self.assertRaises(ValueError):
                    validate_selected_manifests(selection(changed))
            for changed in ({**selected, "selfhost_execution_profile": LEAF_V1.execution},
                            {**selected, "selfhost_delivery_profile": "selfhost-scalar-leaf-v2"}):
                with self.subTest(selection=changed), self.assertRaises(ValueError):
                    validate_selection(changed)


if __name__ == "__main__":
    unittest.main()
