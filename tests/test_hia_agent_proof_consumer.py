"""Read-only consumption of actual native selfhost proofs, never execution admission."""
from __future__ import annotations

import base64
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
import stat
import unittest
from unittest.mock import patch

from hepta import hia_agent_service as service_module
from hepta.hia_agent_store import AgentRejected, wire
from tests import test_hia_agent_selfhost_shared as shared
from tools.hia_agent_native_qualification import exhaustive_u8_workload


class ProofConsumerNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        shared.AgentSelfhostSharedTests.setUpClass.__func__(cls)

    setUp = shared.AgentSelfhostSharedTests.setUp

    def machine_proof(self, core, build):
        result = self.session.verify(core, subject={"kind": "native_artifact",
            "backend_profile": self.session.backend, "native_artifact": build["native_artifact"],
            "build_receipt": build["build_receipt"]}, claims=["lowering_refinement"])
        self.assertEqual(result["checks"][0]["status"], "proved")
        return result["verification_receipt"]

    def pair(self, *, required_claims=("core_admission",), candidate_document=None):
        objective = {"schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
            "required_claims": ["core_admission"], "allow_unchanged": True,
            "min_improvement_ratio": 0.0}
        self.session.freeze(exhaustive_u8_workload(), objective=objective)
        origin = deepcopy(self.session.context)
        baseline_core = self.session.import_program(shared.scalar_program())
        core_check = self.session.verify(baseline_core)["verification_receipt"]
        baseline = self.session.emit(baseline_core, receipts=[core_check])
        baseline_proof = self.machine_proof(baseline_core, baseline)
        operation_objective = deepcopy(objective)
        operation_objective["required_claims"] = list(required_claims)
        self.session.freeze(exhaustive_u8_workload(), baseline=baseline_core, objective=operation_objective,
                            budget={"max_total_wall_ms": 900000})
        candidate_core = self.session.import_program(candidate_document or shared.scalar_program())
        candidate_check = self.session.verify(candidate_core)["verification_receipt"]
        candidate = self.session.emit(candidate_core, receipts=[candidate_check])
        candidate_proof = self.machine_proof(candidate_core, candidate)
        return {"origin": origin, "baseline_core": baseline_core, "baseline": baseline,
            "baseline_proof": baseline_proof, "candidate_core": candidate_core,
            "candidate": candidate, "candidate_proof": candidate_proof,
            "candidate_check": candidate_check,
            "arguments": {"operation_context": deepcopy(self.session.context),
                "request_key": self.session.key("read-only-observation"),
                "baseline_artifact": baseline["native_artifact"],
                "candidate_artifact": candidate["native_artifact"],
                "build_receipt": candidate["build_receipt"],
                "verification_receipts": [candidate_check]}}

    def retained_state(self):
        tables = ("requests", "costs", "selfhost_proof_bindings", "artifacts", "contexts",
                  "slots", "versions", "leases", "execution_budgets")
        return wire({"rows": {name: [list(row) for row in self.service.store.db.execute(
            "SELECT * FROM " + name + " ORDER BY rowid")] for name in tables},
            "files": sorted(p.name for p in self.service.store.artifacts.iterdir())})

    def no_target_effects(self):
        stack = ExitStack()
        forbidden = AssertionError("proof observation performed a target or publication effect")
        for target in ("hepta.hia_agent_runner.run_native_batch", "hepta.hia_agent_runner.run_reference_batch",
                       "hepta.hia_safe_core.validate_selfhost_scalar_artifact", "subprocess.Popen",
                       "ctypes.CDLL", "z3.Solver.check"):
            stack.enter_context(patch(target, side_effect=forbidden))
        for owner, name in ((self.service, "_compile"), (type(self.producer), "build"),
                            (type(self.producer.linker), "link"), (self.service.store, "put"),
                            (self.service.store, "json"), (self.service, "_retain_proof_publication"),
                            (self.service.store.execution_budgets, "claim")):
            stack.enter_context(patch.object(owner, name, side_effect=forbidden))
        return stack

    def observe(self, pair, **changes):
        arguments = deepcopy(pair["arguments"])
        arguments.update(changes)
        return self.service._observe_selfhost_proof_pair(**arguments)

    def rejected(self, pair, codes, **changes):
        before = self.retained_state()
        with self.no_target_effects(), self.assertRaises(AgentRejected) as caught:
            self.observe(pair, **changes)
        self.assertIn(caught.exception.code, codes)
        self.assertEqual(self.retained_state(), before)

    def test_actual_pair_observes_two_origins_without_effects_or_writes(self):
        pair = self.pair()
        before = self.retained_state()
        with self.no_target_effects():
            raw = self.observe(pair)
        self.assertIs(type(raw), bytes)
        value = json.loads(raw)
        self.assertEqual(wire(value), raw)
        self.assertEqual(self.retained_state(), before)
        self.assertEqual(value["baseline"]["origin_context"]["reference"], pair["origin"])
        self.assertEqual(value["candidate"]["origin_context"]["reference"], self.session.context)
        self.assertNotEqual(pair["origin"], self.session.context)
        self.assertEqual(value["operation_context"]["record"]["baseline_program"], pair["baseline_core"])
        for role in ("baseline", "candidate"):
            image = value[role]
            material = image["selected_binding"]["material"]
            self.assertEqual(sha256(base64.b64decode(image["final_bytes_base64"], validate=True)).hexdigest(),
                             pair[role]["native_artifact"]["sha256"])
            self.assertEqual(material["artifact_binding"]["native_artifact"], pair[role]["native_artifact"])
            self.assertEqual(len(material["proof_evidence"]["queries"]), 5)
            bound = material["image_binding"]
            self.assertEqual(material["expected_symbol_file_offsets"],
                             {bound["entry_symbol"]: bound["linked_text_file_offset"] + bound["entry_offset"]})
        for flag in ("execution_authority_granted", "target_execution_observed", "live_execution_bytes_observed",
                     "execution_budget_owner_claimed", "behavior_equivalence_proved_here",
                     "net_optimization_benefit_proved", "global_safety_proved"):
            self.assertIs(value[flag], False)
        self.assertFalse(value["prospective_request"]["durable_request_created"])
        self.assertIsNone(value["cost_policy"]["external_costs"]["model_wall_ns"])

    def test_missing_either_association_refuses_without_backfill(self):
        pair = self.pair()
        for role in ("baseline", "candidate"):
            with self.subTest(role=role):
                ref = pair[role + "_proof"]
                row = tuple(self.service.store.db.execute(
                    "SELECT * FROM selfhost_proof_bindings WHERE verification_id=?", (ref["id"],)).fetchone())
                self.service.store.db.execute("DELETE FROM selfhost_proof_bindings WHERE verification_id=?", (ref["id"],))
                self.rejected(pair, {"E_HIA_PROOF_BINDING"})
                self.service.store.db.execute("INSERT INTO selfhost_proof_bindings VALUES (?,?,?,?,?,?)", row)

    def test_origin_expiry_does_not_supply_or_replace_operation_budget(self):
        pair = self.pair()
        row = self.service.store.db.execute("SELECT created_ns FROM contexts WHERE id=?", (pair["origin"]["id"],)).fetchone()
        now = int(row["created_ns"]) + 600000 * 1_000_000 + 1
        with patch.object(service_module.time, "time_ns", return_value=now), self.no_target_effects():
            value = json.loads(self.observe(pair))
        self.assertEqual(value["baseline"]["origin_context"]["created_ns"], row["created_ns"])
        self.assertGreater(int(value["operation_context"]["deadline_ns"]), now)
        with patch.object(service_module.time, "time_ns", return_value=int(value["operation_context"]["deadline_ns"])):
            self.rejected(pair, {"E_HIA_BUDGET"})

    def test_operation_baseline_and_candidate_origin_are_strict(self):
        pair = self.pair()
        self.rejected(pair, {"E_HIA_RECEIPT_BINDING"}, candidate_artifact=pair["baseline"]["native_artifact"])
        self.rejected(pair, {"E_HIA_BASELINE"}, baseline_artifact=pair["candidate"]["native_artifact"])
        self.session.freeze(exhaustive_u8_workload())
        self.rejected(pair, {"E_HIA_BASELINE"}, operation_context=self.session.context)

    def test_origin_created_identity_and_current_installation_must_remain_exact(self):
        pair = self.pair()
        identifier = pair["origin"]["id"]
        old = self.service.store.db.execute("SELECT created_ns FROM contexts WHERE id=?", (identifier,)).fetchone()[0]
        self.service.store.db.execute("UPDATE contexts SET created_ns=? WHERE id=?", (str(int(old) + 1), identifier))
        self.rejected(pair, {"E_HIA_PROOF_BINDING"})
        self.service.store.db.execute("UPDATE contexts SET created_ns=? WHERE id=?", (old, identifier))
        changed = deepcopy(self.service.identities)
        changed["backend_sha256"] = "0" * 64
        with patch.object(service_module, "installation_manifest", return_value=changed):
            self.rejected(pair, {"E_HIA_IMPLEMENTATION_STALE"})

    def test_complete_native_and_build_selection_references_are_required(self):
        pair = self.pair()
        for field in ("id", "sha256", "uri"):
            with self.subTest(field=field):
                changed = deepcopy(pair["baseline"]["native_artifact"])
                changed[field] = pair["candidate"]["native_artifact"][field]
                if changed == pair["baseline"]["native_artifact"]:
                    changed[field] = "0" * 64
                self.rejected(pair, {"E_HIA_ARTIFACT_IDENTITY", "E_HIA_SCHEMA"}, baseline_artifact=changed)
        self.rejected(pair, {"E_HIA_PROOF_BINDING"}, build_receipt=pair["baseline"]["build_receipt"])

    def test_changed_query_bytes_and_typed_scope_cannot_be_reused(self):
        pair = self.pair()
        verification = pair["baseline_proof"]
        row = self.service.store.db.execute("SELECT * FROM selfhost_proof_bindings WHERE verification_id=?",
                                            (verification["id"],)).fetchone()
        old_binding_ref = json.loads(row["binding"])
        binding, _ = self.service.store.get_json(old_binding_ref, kind="selfhost-proof-binding")
        query = binding["material"]["proof_evidence"]["queries"][0]["artifact"]
        path = self.service.store.artifacts / query["sha256"]
        original_query = path.read_bytes()
        original_mode = stat.S_IMODE(path.stat().st_mode)

        def replace_private_query(data):
            # The real store publishes 0400 files. This negative fixture owns
            # its temporary directory; restore the real mode before observing.
            path.chmod(original_mode | stat.S_IWUSR)
            try:
                path.write_bytes(data)
            finally:
                path.chmod(original_mode)

        try:
            replace_private_query(original_query + b"\n")
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), original_mode)
            self.rejected(pair, {"E_HIA_ARTIFACT_CORRUPT"})
        finally:
            replace_private_query(original_query)
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), original_mode)
        for target in ("body_offset", "execution_authority_granted"):
            with self.subTest(target=target):
                changed = deepcopy(binding)
                if target == "body_offset":
                    self.assertEqual(changed["material"]["image_binding"][target], 0)
                    changed["material"]["image_binding"][target] = False
                else:
                    self.assertIs(changed["material"][target], False)
                    changed["material"][target] = 0
                new_ref = self.service.store.json(changed, "selfhost-proof-binding", {"verification_receipt": verification})
                self.service.store.db.execute("UPDATE selfhost_proof_bindings SET binding=? WHERE verification_id=?",
                                             (wire(new_ref).decode(), verification["id"]))
                self.rejected(pair, {"E_HIA_PROOF_BINDING"})
                self.service.store.db.execute("UPDATE selfhost_proof_bindings SET binding=? WHERE verification_id=?",
                                             (row["binding"], verification["id"]))

    def test_multiple_actual_proofs_use_a_fixed_choice_and_no_corrupt_fallback(self):
        pair = self.pair()
        second = self.machine_proof(pair["candidate_core"], pair["candidate"])
        self.assertNotEqual(second, pair["candidate_proof"])
        choices = []
        for row in self.service.store.db.execute("SELECT * FROM selfhost_proof_bindings ORDER BY verification_id"):
            binding_ref = json.loads(row["binding"])
            binding, _ = self.service.store.get_json(binding_ref, kind="selfhost-proof-binding")
            if binding["material"]["artifact_binding"]["native_artifact"] == pair["candidate"]["native_artifact"]:
                choices.append((dict(row), binding_ref))
        self.assertEqual(len(choices), 2)
        before = self.retained_state()
        with self.no_target_effects():
            first = self.observe(pair)
            self.assertEqual(self.observe(pair), first)
        self.assertEqual(self.retained_state(), before)
        candidate = json.loads(first)["candidate"]
        self.assertEqual(candidate["matching_binding_artifacts"], [ref for _, ref in choices])
        self.assertEqual(candidate["selected_binding_artifact"], choices[0][1])
        witness_key = choices[0][0]["request_key"]
        original = self.service.store.db.execute("SELECT state FROM requests WHERE key=?", (witness_key,)).fetchone()[0]
        self.service.store.db.execute("UPDATE requests SET state='running' WHERE key=?", (witness_key,))
        self.rejected(pair, {"E_HIA_PROOF_BINDING"})
        self.service.store.db.execute("UPDATE requests SET state=? WHERE key=?", (original, witness_key))

    def test_row_byte_and_frozen_observation_limits_fail_closed(self):
        pair = self.pair()
        for name, value in (("_SELFHOST_PROOF_SCAN_ROWS", 1), ("_SELFHOST_PROOF_SCAN_BYTES", 1),
                            ("_SELFHOST_PROOF_OBSERVATION_BYTES", 1)):
            with self.subTest(bound=name), patch.object(service_module, name, value):
                self.rejected(pair, {"E_HIA_PROOF_LOOKUP_BOUND"})

    def test_operation_deadline_covers_lookup_and_final_serialization(self):
        pair = self.pair()
        frozen = json.loads(self.service._selfhost_operation_snapshot(pair["arguments"]["operation_context"]))
        expired, clock = [False], service_module.time.time_ns
        lookup, encode = self.service._selfhost_association_observations, service_module.wire
        def after_lookup(*args, **kwargs):
            result = lookup(*args, **kwargs)
            expired[0] = True
            return result
        def after_encoding(value):
            result = encode(value)
            if type(value) is dict and value.get("schema") == "hepta.hia.agent.selfhost-proof-pair-observation.v1":
                expired[0] = True
            return result
        for phase in ("lookup", "serialization"):
            expired[0] = False
            with self.subTest(phase=phase), ExitStack() as stack:
                stack.enter_context(patch.object(service_module.time, "time_ns",
                    side_effect=lambda: int(frozen["deadline_ns"]) if expired[0] else clock()))
                if phase == "lookup":
                    stack.enter_context(patch.object(self.service, "_selfhost_association_observations", side_effect=after_lookup))
                else:
                    stack.enter_context(patch.object(service_module, "wire", side_effect=after_encoding))
                self.rejected(pair, {"E_HIA_BUDGET"})
        # The final installation hash must spend the same deadline too.
        expired[0] = False
        snapshot = self.service._selfhost_operation_snapshot(pair["arguments"]["operation_context"])
        identity = service_module.installation_manifest
        def late_identity():
            value = identity()
            expired[0] = True
            return value
        with (patch.object(service_module.time, "time_ns",
                  side_effect=lambda: int(frozen["deadline_ns"]) if expired[0] else clock()),
              patch.object(service_module, "installation_manifest", side_effect=late_identity),
              self.assertRaises(AgentRejected) as caught):
            self.service._check_selfhost_observation_context(snapshot)
        self.assertEqual(caught.exception.code, "E_HIA_BUDGET")

    def test_caller_aliases_and_decoded_results_cannot_change_frozen_observation(self):
        pair = self.pair()
        arguments = deepcopy(pair["arguments"])
        original = deepcopy(arguments)
        lookup = self.service._selfhost_association_observations
        def changed(*args, **kwargs):
            observed = lookup(*args, **kwargs)
            arguments["operation_context"]["sha256"] = "0" * 64
            arguments["baseline_artifact"]["uri"] = "hia://artifacts/" + "0" * 32
            arguments["verification_receipts"].clear()
            return observed
        before = self.retained_state()
        with patch.object(self.service, "_selfhost_association_observations", side_effect=changed), self.no_target_effects():
            raw = self.service._observe_selfhost_proof_pair(**arguments)
        frozen_hash = sha256(raw).hexdigest()
        decoded = json.loads(raw)
        self.assertEqual(decoded["baseline"]["native_artifact"], original["baseline_artifact"])
        self.assertEqual(decoded["operation_context"]["record"]["ref"], original["operation_context"])
        decoded["baseline"]["selected_binding"]["material"]["expected_symbol_file_offsets"].clear()
        self.assertEqual(sha256(raw).hexdigest(), frozen_hash)
        self.assertEqual(self.retained_state(), before)

    def test_objective_claims_are_additional_to_two_independent_refinements(self):
        pair = self.pair(required_claims=("core_admission", "behavior_equivalence"))
        self.rejected(pair, {"E_HIA_CLAIM_REQUIRED"})
        equivalence = self.session.verify(pair["candidate_core"], base=pair["baseline_core"],
                                           claims=["behavior_equivalence"])
        self.assertEqual(equivalence["checks"][0]["status"], "proved")
        with self.no_target_effects():
            observed = json.loads(self.observe(pair, verification_receipts=[pair["candidate_check"],
                                                equivalence["verification_receipt"]]))
        self.assertFalse(observed["behavior_equivalence_proved_here"])

    def test_a_reflexive_proof_for_another_baseline_does_not_meet_the_objective(self):
        different = shared.scalar_program()
        const = next(op for op in different["functions"][0]["blocks"][0]["ops"] if op["op"] == "const")
        const["attrs"]["value"] = (const["attrs"]["value"] + 1) % 256
        pair = self.pair(required_claims=("core_admission", "behavior_equivalence"), candidate_document=different)
        wrong = self.session.verify(pair["candidate_core"], base=pair["candidate_core"], claims=["behavior_equivalence"])
        self.assertEqual(wrong["checks"][0]["status"], "proved")
        self.rejected(pair, {"E_HIA_CLAIM_REQUIRED"},
                      verification_receipts=[pair["candidate_check"], wrong["verification_receipt"]])

    def test_lifecycle_guards_and_public_catalog_remain_unchanged(self):
        pair = self.pair()
        catalog = wire(self.service.catalog)
        with self.no_target_effects():
            observation = self.observe(pair)
            for method in (self.service._hia_evaluate, self.service._hia_adopt, self.service._hia_rollback):
                with self.subTest(method=method.__name__), self.assertRaises(AgentRejected) as caught:
                    method({})
                self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_LIFECYCLE")
        self.assertEqual(wire(self.service.catalog), catalog)
        self.assertFalse(json.loads(observation)["execution_authority_granted"])
        self.assertEqual(self.service.store.db.execute("SELECT COUNT(*) FROM slots").fetchone()[0], 0)
        self.assertEqual(self.service.store.db.execute("SELECT COUNT(*) FROM leases").fetchone()[0], 0)

