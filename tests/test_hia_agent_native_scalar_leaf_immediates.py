"""Real Agent calls through the HIA-owned explicit scalar leaf producer.

A fresh matching cold source report is mandatory for positive tests. Compiler
captures, actual final-byte proof, live RX observations and full RAX results are
checked separately. Old scalar delivery is not silently selected.
"""
from __future__ import annotations

from copy import deepcopy
from contextlib import ExitStack
from hashlib import sha256
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_contract import installation_manifest
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import digest, wire
from hepta.hia_compiler_producer import (compiler_producer_scope,
    SELFHOST_SCALAR_SHARED_DELIVERY, SELFHOST_SCALAR_SHARED_EXECUTION)
from hepta.hia_compiler_leaf_immediates_producer import DELIVERY, EXECUTION, SelfhostLeafImmediatesProducer
from hepta.hia_program import verify_program
from hepta.hia_scalar_leaf_immediates_protocol import PLAN_SCHEMA, PROFILE, INSTRUCTION_PROFILE
from tools.hia_agent_native_qualification import Session, ToolClient, add_program, exhaustive_u8_workload

ROOT = Path(__file__).resolve().parents[1]


def plan_for(program, registers):
    """Fixed test choices; the native HIA owner still admits every form."""
    operations = program["functions"][0]["blocks"][0]["ops"]
    constants = {op["out"][0]["name"]: op["attrs"]["value"]
                 for op in operations if op["op"] == "const"}
    forms, embedded = {}, set()
    for op in operations:
        if op["op"] == "const":
            continue
        output, right = op["out"][0]["name"], op["args"][1]
        if right in constants:
            forms[output] = "rhs_simm8" if constants[right] <= 127 else "rhs_simm32"
            embedded.add(right)
        else:
            forms[output] = "register"
    return {"schema": PLAN_SCHEMA, "profile": PROFILE,
            "core_sha256": verify_program(program).sha256,
            "value_registers": dict(registers),
            "constant_forms": {name: "embedded_only" if name in embedded else "materialize64"
                               for name in constants},
            "operation_forms": forms}


class LeafImmediatesSelectionTests(unittest.TestCase):
    def test_closed_operator_pairs_refuse_before_manifest_access(self):
        with patch("hepta.hia_compiler_leaf_immediates_producer._Selection",
                   side_effect=AssertionError("manifest access")):
            for value in ("", True, 1, {}, SELFHOST_SCALAR_SHARED_EXECUTION):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    SelfhostLeafImmediatesProducer("/missing", "0" * 64,
                        delivery_profile=DELIVERY, execution_profile=value)
            for value in (None, "", SELFHOST_SCALAR_SHARED_DELIVERY):
                with self.subTest(delivery=value), self.assertRaises(ValueError):
                    SelfhostLeafImmediatesProducer("/missing", "0" * 64,
                        delivery_profile=value, execution_profile=EXECUTION)
        for delivery, execution in ((DELIVERY, None), (DELIVERY, EXECUTION), (None, EXECUTION)):
            with self.subTest(pair=(delivery, execution)), self.assertRaisesRegex(ValueError, "requires both compiler"):
                with compiler_producer_scope(delivery_profile=delivery, execution_profile=execution):
                    self.fail("unpaired operator selection was admitted")
        with patch("hepta.hia_compiler_producer._Selection",
                   side_effect=AssertionError("old manifest access")):
            with self.assertRaises(ValueError):
                with compiler_producer_scope("/missing", "0" * 64,
                        delivery_profile=SELFHOST_SCALAR_SHARED_DELIVERY, execution_profile=EXECUTION):
                    self.fail("cross-profile selection was admitted")

    def test_worker_without_pins_refuses_before_creating_state(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary) / "state"
            result = subprocess.run([sys.executable, "-B", "-E", "-s", "-m",
                "hepta.hia_agent_worker", "--installation-manifest", "--state-root", str(state),
                "--selfhost-delivery-profile", DELIVERY, "--selfhost-execution-profile", EXECUTION],
                cwd=ROOT, capture_output=True, timeout=20)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")
            self.assertIn(b"requires both compiler", result.stderr)
            self.assertFalse(state.exists())

    def test_default_worker_has_no_implicit_leaf_selection(self):
        with tempfile.TemporaryDirectory() as temporary:
            service = HIAAgentService(Path(temporary) / "state")
            try:
                session = Session(ToolClient(service.call), prefix="default-leaf-refusal")
                session.freeze(exhaustive_u8_workload())
                program = add_program(optimized=True)
                program["schema"] = "hepta.hia.program.v8"
                candidate = session.import_program(program)
                plan = plan_for(program, {"x": "r8", "increment": "r9", "answer": "rdx"})
                with patch("hepta.hia_compiler_leaf_immediates_producer.emit_native_scalar_leaf_immediates",
                           side_effect=AssertionError("default worker emitted native leaf")):
                    response = session.client.call("hia_emit", session.arguments(
                        candidate=candidate, backend_profile=session.backend, output_kind="shared",
                        codegen={"kind": "explicit_scalar_leaf", "plan_profile": session.profiles["plan"],
                                 "plan": session.artifact(plan)}, verification_receipts=[]),
                        expected_status="rejected")
                self.assertEqual(response["error"]["code"], "E_HIA_SELFHOST_PROFILE")
            finally:
                service.close()


class NativeLeafImmediatesAgentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from types import SimpleNamespace
        from tools.build_hia_scalar_leaf_immediates_native import build
        cold = Path(os.environ["HEPTA_HIA_SOURCE_BUILD_COLD_REPORT"])
        outer = json.loads(cold.read_bytes())
        inner = json.loads(Path(outer["nested_report"]).read_bytes())
        compiler = Path(inner["generations"][-1]["produced_image"])
        temporary = tempfile.TemporaryDirectory(prefix="hia-native-leaf-immediates-agent-fixture-")
        cls.addClassCleanup(temporary.cleanup)
        root = Path(temporary.name)
        manifest = build(root / "native-v2-producer", compiler, cold)
        cls.fixture = SimpleNamespace(root=root, manifest=manifest,
            manifest_pin=sha256(manifest.read_bytes()).hexdigest())
        from hepta import hia_execution_budget_native as budget
        from hepta import hia_slot_ledger_native as slot
        from hepta import hia_agent_journal_native as journal
        from tools.build_hia_execution_budget import build as build_budget
        from tools.build_hia_slot_ledger import build as build_slot
        from tools.build_hia_json_preflight import build as build_journal
        directory = cls.fixture.root / "execution-owners"
        directory.mkdir()
        cls.owner_manifests = {}
        for name, module, builder in (("budget", budget, build_budget),
                ("slot", slot, build_slot), ("journal", journal, build_journal)):
            options = {"candidate": "agent-journal"} if name == "journal" else {}
            manifest = builder(directory / name, compiler, cold, **options)
            cls.owner_manifests[name] = (module.SELECTOR, str(manifest))

    def owners(self, selected):
        stack = ExitStack()
        selectors = {selector for selector, _value in self.owner_manifests.values()}
        saved = {selector: os.environ.get(selector) for selector in selectors}
        def restore():
            for selector, value in saved.items():
                if value is None:
                    os.environ.pop(selector, None)
                else:
                    os.environ[selector] = value
        stack.callback(restore)
        for selector in selectors:
            os.environ.pop(selector, None)
        os.environ.update({selector: value for name, (selector, value) in self.owner_manifests.items()
                           if name in selected})
        if "journal" in selected:
            stack.enter_context(patch.object(HIAAgentService, "_reference_call",
                                            side_effect=AssertionError("hosted journal fallback")))
        if "budget" in selected:
            from hepta.hia_execution_budget import _ReferenceExecutionBudgetStore
            stack.enter_context(patch.object(_ReferenceExecutionBudgetStore, "__init__",
                                            side_effect=AssertionError("hosted budget fallback")))
        if "slot" in selected:
            for name in ("_reference_slot_snapshot", "_reference_slot_conditional",
                    "_reference_adoption_evaluation", "_reference_adoption_net_benefit",
                    "_reference_slot_adopt", "_reference_slot_rollback", "_reference_slot_acquire",
                    "_reference_slot_lease", "_reference_slot_release"):
                stack.enter_context(patch.object(HIAAgentService, name,
                                                 side_effect=AssertionError("hosted slot fallback")))
        return stack


    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-native-leaf-agent-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        scope = compiler_producer_scope(self.fixture.manifest, self.fixture.manifest_pin,
            delivery_profile=DELIVERY, execution_profile=EXECUTION)
        self.producer = scope.__enter__()
        self.addCleanup(scope.__exit__, None, None, None)
        owner_scope = self.owners(set())
        owner_scope.__enter__()
        self.addCleanup(owner_scope.__exit__, None, None, None)
        self.service = HIAAgentService(self.root / "state")
        self.addCleanup(self.service.close)
        self.client = ToolClient(self.service.call)
        self.session = Session(self.client, prefix=self._testMethodName)

    def pair(self, *, session=None, require_net_benefit=False):
        session = self.session if session is None else session
        objective = {"schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
            "required_claims": ["core_admission", "behavior_equivalence", "lowering_refinement"],
            "allow_unchanged": True, "min_improvement_ratio": 0.0,
            "require_net_benefit": require_net_benefit}
        session.freeze(exhaustive_u8_workload(), budget={"max_total_wall_ms": 120000})
        before = add_program(optimized=True, redundant_additions=1)
        after = add_program(optimized=True)
        before["schema"] = after["schema"] = "hepta.hia.program.v8"
        baseline = session.import_program(before)
        cost = session.artifact({"schema": "hepta.hia.agent.cost-policy.v1",
            "external_costs": {"model_tokens": None, "model_wall_ns": None, "discovery_wall_ns": None},
            "external_costs_complete": False, "expected_invocations": "3"})
        session.freeze(exhaustive_u8_workload(), baseline=baseline, objective=objective,
                       budget={"max_total_wall_ms": 120000, "cost_policy": cost})
        candidate = session.import_program(after)
        base_check = session.verify(baseline)
        checked = session.verify(candidate, base=baseline,
            claims=["core_admission", "behavior_equivalence"])
        self.assertTrue(all(row["status"] == "proved" for row in checked["checks"]))
        before_plan = plan_for(before, {"x": "r8", "increment": "r9",
            "initial_answer": "rdx", "zero": "r8", "answer": "r9"})
        after_plan = plan_for(after, {"x": "r8", "increment": "r9", "answer": "rdx"})
        builds = []
        with patch("hepta.hia_scalar_leaf.emit_scalar_leaf", side_effect=AssertionError("hosted leaf fallback")), \
             patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("hosted backend fallback")), \
             patch("hepta.hia_machine_elf.write_elf_object", side_effect=AssertionError("hosted ELF writer fallback")):
            for ref, plan, receipt in ((baseline, before_plan, base_check["verification_receipt"]),
                    (candidate, after_plan, checked["verification_receipt"])):
                builds.append(session.emit(ref, receipts=[receipt],
                    codegen={"kind": "explicit_scalar_leaf", "plan_profile": session.profiles["plan"],
                             "plan": session.artifact(plan)}))
        baseline_build, candidate_build = builds
        for build, plan in zip(builds, (before_plan, after_plan)):
            self.assertEqual(build["codegen_backend"], "hia-selfhost")
            self.assertEqual(build["selfhost_delivery_profile"], DELIVERY)
            retained = session.read_json(build["build_receipt"])
            self.assertEqual(retained["machine_plan"], plan)
            native = retained["native_build"]
            self.assertEqual(native["machine_plan_sha256"], sha256(wire(plan)).hexdigest())
            self.assertEqual(native["scalar_instruction_profile"], INSTRUCTION_PROFILE)
            self.assertEqual(native["producer_receipt"]["scalar_instruction_profile"], INSTRUCTION_PROFILE)
            self.assertEqual(set(plan["constant_forms"]), {"increment"} if plan is after_plan else {"increment", "zero"})
            self.assertTrue(native["producer_receipt"]["claims"]["native_instruction_and_elf_bytes"])
            self.assertFalse(native["producer_receipt"]["claims"]["python_emitter_used"])
        refined = session.verify(candidate, subject={"kind": "native_artifact",
            "backend_profile": session.backend, "native_artifact": candidate_build["native_artifact"],
            "build_receipt": candidate_build["build_receipt"]}, claims=["lowering_refinement"])
        self.assertEqual(refined["checks"][0]["status"], "proved")
        self.assertEqual(refined["checks"][0]["checker"]["method"],
                         "independent_selfhost_scalar_leaf_immediates_validation")
        return baseline_build, candidate_build, [checked["verification_receipt"], refined["verification_receipt"]]

    def test_selected_leaf_requires_its_plan_and_rejects_wrong_core_before_emission(self):
        session = self.session
        session.freeze(exhaustive_u8_workload())
        program = add_program(optimized=True)
        program["schema"] = "hepta.hia.program.v8"
        candidate = session.import_program(program)
        wrong = plan_for(program, {"x": "r8", "increment": "r9", "answer": "rdx"})
        wrong["core_sha256"] = "0" * 64
        choices = [
            {"kind": "canonical", "lowering_profile": session.profiles["lowering"]},
            {"kind": "explicit_scalar_leaf", "plan_profile": session.profiles["plan"],
             "plan": session.artifact(wrong)},
        ]
        for codegen in choices:
            with self.subTest(kind=codegen["kind"]), \
                 patch("hepta.hia_compiler_leaf_immediates_producer.emit_native_scalar_leaf_immediates",
                       side_effect=AssertionError("invalid input reached native generation")):
                result = self.client.call("hia_emit", session.arguments(
                    candidate=candidate, backend_profile=session.backend, output_kind="shared",
                    codegen=codegen, verification_receipts=[]), expected_status="rejected")
            self.assertIn(result["error"]["code"], {"E_HIA_SELFHOST_PROFILE", "E_HIA_NATIVE_LEAF"})

    def test_fresh_semantic_refutation_has_no_load_or_call(self):
        from hepta.hia_agent_runner import run_native_batch
        from hepta.hia_agent_leaf_immediates_execution import MODE
        from hepta.hia_scalar_leaf_immediates_native import _frame
        _baseline, candidate, _receipts = self.pair()
        data, metadata, _ = self.service._native(candidate["native_artifact"], self.session.context)
        changed = deepcopy(self.service._execution_inputs(candidate["native_artifact"], self.session.context))
        changed["core"]["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"] = 8
        checked = verify_program(changed["core"])
        subject = changed["subject"]
        subject["core_sha256"], subject["input_sha256"] = checked.sha256, checked.input_sha256
        subject["machine_plan"]["core_sha256"] = checked.sha256
        frame, plan_bytes, _ = _frame(checked, subject["machine_plan"])
        # Reseal untrusted descriptors deliberately. The immutable native object
        # and final image are not reemitted: fresh semantics must still refute.
        native = subject["native_build"]
        for value in (native, native["producer_receipt"]):
            value["core_sha256"], value["input_sha256"] = checked.sha256, checked.input_sha256
            value["machine_plan_sha256"] = sha256(plan_bytes).hexdigest()
        native["producer_receipt"]["frame_sha256"] = sha256(frame).hexdigest()
        changed["subject_ref"]["sha256"] = digest(subject)
        result = run_native_batch(data, metadata["signatures"],
            [{"function": "transform", "arguments": [7]}], timeout_ms=10000,
            memory_bytes=512 * 1024 * 1024, _mode=MODE, _execution_inputs=changed)
        self.assertEqual(result["status"], "unproved", result)
        report = result["report"]
        self.assertFalse(report["native_code_executed"])
        self.assertIsNone(report["loaded_before"])
        self.assertIsNone(report["loaded_after"])
        self.assertEqual(report["measured_calls"], 0)
        self.assertEqual(report["validation"]["status"], "refuted")
        self.assertTrue(result["termination_confirmed"])
        self.assertGreater(int(result["wall_ns"]), 0)

    def test_complete_pair_adopt_old_lease_rollback_and_fresh_future_loads(self):
        baseline, candidate, receipts = self.pair()
        backend = self.session.read_json(self.session.manifest["profile_manifests"]["backend"])
        self.assertEqual(backend["execution_profile"], EXECUTION)
        self.assertTrue(backend["evaluate_supported"] and backend["adopt_supported"])
        with patch.object(self.service, "_compile", side_effect=AssertionError("execution reemission")):
            evaluation = self.session.evaluate(baseline, candidate, receipts=receipts)
        self.assertEqual(evaluation["selfhost_execution_profile"], EXECUTION)
        self.assertTrue(evaluation["planned_workload_complete"], evaluation)
        self.assertIn(evaluation["outcome"], ("improved", "unchanged"))
        measured = self.session.read_json(evaluation["measurements"])
        costs = self.session.read_json(evaluation["full_cost_ledger"])
        self.assertEqual(costs["future_execution_count"], "3")
        self.assertTrue(all(value is None for value in costs["external_costs"].values()))
        self.assertFalse(costs["full_search_cost_complete"])
        self.assertFalse(costs["net_optimization_benefit_proved"])
        self.assertGreater(int(costs["native_child_wall_ns"]), 0)
        pids = set()
        for label in ("baseline", "candidate"):
            run = measured["native_runs"][label]["normal"]
            self.assertEqual(run["status"], "returned")
            report = run["report"]
            self.assertEqual(report["completed_cases"], 256)
            self.assertEqual(report["abi_probe_calls"], 1024)
            self.assertTrue(report["full_rax_observed"])
            self.assertTrue(report["core_dump_disabled"])
            self.assertEqual(report["loaded_before"], report["loaded_after"])
            self.assertTrue(report["loaded_before"]["exact_live_executable_bytes_observed"])
            self.assertEqual(report["validation"]["status"], "smt_validated")
            self.assertEqual(len(run["execution_queries"]), 5)
            for row in run["execution_queries"]:
                self.assertEqual(sha256(self.session.read(row["artifact"])).hexdigest(), row["sha256"])
            for row in report["observations"]:
                self.assertTrue(all(int(x) == row["values"][0] < 256 for x in row["abi_probe_rax"]))
                self.assertFalse(row["mismatch"])
            pids.add(report["worker_pid"])
        self.assertEqual(len(pids), 2)
        # Consume malformed historical observations, never malformed images.
        # Private receipt insertion is a consumer control, not public input.
        from tests.test_hia_safe_core_loaded import incomplete_loaded_observations
        original_binding = measured["native_runs"]["candidate"]["normal"]["report"]["loaded_before"]
        original_evaluation = self.session.read_json(evaluation["evaluation_receipt"])
        for name, binding in incomplete_loaded_observations(original_binding):
            altered = deepcopy(measured)
            for phase in ("loaded_before", "loaded_after"):
                altered["native_runs"]["candidate"]["normal"]["report"][phase] = deepcopy(binding)
            retained = deepcopy(original_evaluation)
            retained["measurements"] = self.service.store.json(altered, "measurements")
            ref = self.service.store.json(retained, "evaluation-receipt")
            target_slot = "incomplete-live-" + name
            with self.subTest(corruption=name), patch("hepta.hia_agent_runner.run_native_batch",
                    side_effect=AssertionError("metadata refusal executed code")):
                response = self.client.call("hia_adopt", self.session.arguments(target_slot=target_slot,
                    expected_current={"generation": "0", "epoch": "0"},
                    candidate_artifact=candidate["native_artifact"],
                    evaluation_receipt=ref, verification_receipts=receipts), expected_status="rejected")
                self.assertEqual(response["error"]["code"], "E_HIA_EXECUTION_BINDING")
                self.assertIsNone(self.service._slot_snapshot(target_slot)["active_artifact"])
        with patch("hepta.hia_agent_runner.run_native_batch", side_effect=AssertionError("adoption executed code")):
            adopted = self.client.result("hia_adopt", self.session.arguments(target_slot="execution",
                expected_current={"generation": "0", "epoch": "0"},
                candidate_artifact=candidate["native_artifact"],
                evaluation_receipt=evaluation["evaluation_receipt"], verification_receipts=receipts))
        self.assertEqual(adopted["selfhost_execution_profile"], EXECUTION)
        old_lease = self.service.acquire_slot("execution")
        self.addCleanup(self.service.release_slot, old_lease)
        rollback = self.client.result("hia_rollback", self.session.arguments(target_slot="execution",
            expected_current=adopted["current"], retained_generation="0", reason="retain original baseline"))
        self.assertEqual(rollback["current"], {"generation": "0", "epoch": "2"})
        new_lease = self.service.acquire_slot("execution")
        self.addCleanup(self.service.release_slot, new_lease)
        for lease, argument in ((old_lease, 255), (new_lease, 0), (old_lease, 128)):
            result = self.service.invoke_lease(lease, "transform", [argument])
            self.assertEqual(result["status"], "returned", result)
            self.assertEqual(result["values"], [(argument + 7) & 255])
            self.assertEqual(result["generation"], lease["generation"])
            receipt = self.session.read_json(result["execution_receipt"])
            report = receipt["outcome"]["report"]
            self.assertTrue(report["fresh_supplied_byte_validation"])
            self.assertEqual(report["loaded_before"], report["loaded_after"])
            self.assertNotIn(report["worker_pid"], pids)
            pids.add(report["worker_pid"])
            self.assertEqual(len(receipt["outcome"]["execution_queries"]), 5)
        self.assertEqual(len(pids), 5)
        self.assertEqual(installation_manifest(), self.service.identities)

    def test_baseline_subject_swap_refuses_before_native_execution(self):
        baseline, candidate, receipts = self.pair()
        data, metadata, _ = self.service._native(baseline["native_artifact"], self.session.context)
        _other, candidate_meta, _ = self.service._native(candidate["native_artifact"], self.session.context)
        changed = {**metadata, "execution_subject": candidate_meta["execution_subject"]}
        swapped = self.service.store.put(data, "native", changed)
        with patch("hepta.hia_agent_runner.run_native_batch", side_effect=AssertionError("native execution")):
            response = self.client.call("hia_evaluate", self.session.arguments(
                baseline_artifact=swapped, candidate_artifact=candidate["native_artifact"],
                build_receipt=candidate["build_receipt"], verification_receipts=receipts),
                expected_status="rejected")
        self.assertEqual(response["error"]["code"], "E_HIA_EXECUTION_BINDING")

    def test_net_benefit_requirement_still_refuses_after_real_accepted_evaluation(self):
        baseline, candidate, receipts = self.pair(require_net_benefit=True)
        evaluation = self.session.evaluate(baseline, candidate, receipts=receipts)
        self.assertTrue(evaluation["planned_workload_complete"])
        self.assertIn(evaluation["outcome"], ("improved", "unchanged"))
        args = self.session.arguments(target_slot="net-benefit",
            expected_current={"generation": "0", "epoch": "0"},
            candidate_artifact=candidate["native_artifact"],
            evaluation_receipt=evaluation["evaluation_receipt"], verification_receipts=receipts)
        response = self.client.call("hia_adopt", args, expected_status="rejected")
        self.assertEqual(response["error"]["code"], "E_HIA_COST_INCOMPLETE")
        self.assertIsNone(self.service._slot_snapshot("net-benefit")["active_artifact"])
        self.assertEqual(self.client.call("hia_adopt", args, expected_status="rejected"), response)
        costs = self.session.read_json(evaluation["full_cost_ledger"])
        self.assertTrue(all(value is None for value in costs["external_costs"].values()))
        self.assertEqual(costs["future_execution_count"], "3")
        self.assertFalse(costs["net_optimization_benefit_proved"])

    def test_all_eight_budget_slot_journal_combinations_execute_the_actual_profile(self):
        names = ("budget", "slot", "journal")
        for bits in itertools.product((False, True), repeat=3):
            selected = {name for name, enabled in zip(names, bits) if enabled}
            label = "".join(str(int(value)) for value in bits)
            with self.subTest(owners=label), self.owners(selected):
                service = HIAAgentService(self.root / ("owners-" + label))
                try:
                    from hepta.hia_execution_budget_native import NativeExecutionBudgetStore
                    from hepta.hia_slot_ledger_native import NativeSlotLedgerStore
                    self.assertEqual(isinstance(service.store.execution_budgets, NativeExecutionBudgetStore),
                                     "budget" in selected)
                    self.assertEqual(isinstance(service._slot_ledger, NativeSlotLedgerStore),
                                     "slot" in selected)
                    journal_selector, journal_manifest = self.owner_manifests["journal"]
                    self.assertEqual(os.environ.get(journal_selector),
                                     journal_manifest if "journal" in selected else None)
                    client = ToolClient(service.call)
                    session = Session(client, prefix="owners-" + label)
                    baseline, candidate, receipts = self.pair(session=session)
                    evaluation = session.evaluate(baseline, candidate, receipts=receipts)
                    self.assertTrue(evaluation["planned_workload_complete"], evaluation)
                    self.assertIn(evaluation["outcome"], ("improved", "unchanged"))
                    adopted = client.result("hia_adopt", session.arguments(target_slot="owners",
                        expected_current={"generation": "0", "epoch": "0"},
                        candidate_artifact=candidate["native_artifact"],
                        evaluation_receipt=evaluation["evaluation_receipt"], verification_receipts=receipts))
                    lease = service.acquire_slot("owners")
                    try:
                        actual = service.invoke_lease(lease, "transform", [249])
                        self.assertEqual(actual["values"], [0])
                        self.assertEqual(actual["selfhost_execution_profile"], EXECUTION)
                    finally:
                        service.release_slot(lease)
                    rolled = client.result("hia_rollback", session.arguments(target_slot="owners",
                        expected_current=adopted["current"], retained_generation="0", reason="matrix cleanup"))
                    self.assertEqual(rolled["current"], {"generation": "0", "epoch": "2"})
                    ledger = session.read_json(evaluation["full_cost_ledger"])
                    self.assertGreater(int(ledger["native_child_wall_ns"]), 0)
                    self.assertFalse(ledger["net_optimization_benefit_proved"])
                finally:
                    service.close()

    def test_lost_actual_execution_result_keeps_original_request_and_budget_fenced(self):
        for selected in (set(), {"budget", "slot", "journal"}):
            label = "native" if selected else "reference"
            with self.subTest(owners=label), self.owners(selected):
                state = self.root / ("lost-" + label)
                service = HIAAgentService(state)
                try:
                    session = Session(ToolClient(service.call), prefix="lost-" + label)
                    baseline, candidate, receipts = self.pair(session=session)
                    args = session.arguments(baseline_artifact=baseline["native_artifact"],
                        candidate_artifact=candidate["native_artifact"],
                        build_receipt=candidate["build_receipt"], verification_receipts=receipts)
                    actual, original = [], service._run_selfhost_execution
                    def lost(*arguments, **options):
                        result = original(*arguments, **options)
                        actual.append(result)
                        raise KeyboardInterrupt("lost acknowledgement after real proved loaded execution")
                    with patch.object(service, "_run_selfhost_execution", side_effect=lost):
                        with self.assertRaises(KeyboardInterrupt):
                            service.call("hia_evaluate", args)
                    self.assertEqual(len(actual), 1)
                    self.assertEqual(actual[0]["status"], "returned")
                    self.assertTrue(actual[0]["termination_confirmed"])
                    self.assertGreater(int(actual[0]["wall_ns"]), 0)
                    self.assertEqual(len(actual[0]["execution_queries"]), 5)
                    row = dict(service.store.db.execute(
                        "SELECT * FROM execution_budgets WHERE context_id=?", (session.context["id"],)).fetchone())
                    self.assertIsNotNone(row["owner"])
                    service.close()
                    service = HIAAgentService(state)
                    with patch("hepta.hia_agent_runner.run_native_batch",
                               side_effect=AssertionError("unknown request executed again")):
                        replay = service.call("hia_evaluate", args)
                    self.assertEqual(replay["status"], "rejected")
                    self.assertEqual(replay["error"]["code"], "E_HIA_REQUEST_UNKNOWN")
                    retained = dict(service.store.db.execute(
                        "SELECT * FROM execution_budgets WHERE context_id=?", (session.context["id"],)).fetchone())
                    self.assertEqual(retained, row)
                finally:
                    service.close()

    def test_adopted_lease_never_returns_a_mismatched_full_rax_or_probe_as_success(self):
        from hepta.hia_agent_leaf_immediates_execution import MODE
        baseline, candidate, receipts = self.pair()
        evaluation = self.session.evaluate(baseline, candidate, receipts=receipts)
        self.assertTrue(evaluation["planned_workload_complete"])
        self.client.result("hia_adopt", self.session.arguments(target_slot="lease-refusal",
            expected_current={"generation": "0", "epoch": "0"},
            candidate_artifact=candidate["native_artifact"],
            evaluation_receipt=evaluation["evaluation_receipt"], verification_receipts=receipts))
        lease = self.service.acquire_slot("lease-refusal")
        self.addCleanup(self.service.release_slot, lease)
        original = subprocess.Popen
        for fault in ("full-rax-high", "dirty-probe", "mismatch-flag", "noncanonical-probe", "negative-probe"):
            actual = []
            class ObservedPopen(original):
                def communicate(process, *arguments, **options):
                    stdout, stderr = super().communicate(*arguments, **options)
                    if isinstance(process.args, list) and process.args[-1] == MODE and process.returncode == 0:
                        report = json.loads(stdout)
                        actual.append(deepcopy(report))
                        observed = report["observations"][0]
                        if fault == "full-rax-high":
                            observed["values"][0] += 256
                            observed["abi_probe_rax"] = [str(int(value) + 256) for value in observed["abi_probe_rax"]]
                        elif fault == "dirty-probe":
                            observed["abi_probe_rax"][1] = str(int(observed["abi_probe_rax"][1]) ^ 1)
                        elif fault == "mismatch-flag":
                            observed["mismatch"] = True
                        elif fault == "noncanonical-probe":
                            observed["abi_probe_rax"][0] = "0" + observed["abi_probe_rax"][0]
                        else:
                            observed["abi_probe_rax"][0] = "-1"
                        # Fault injection changes only observed value fields.
                        # The actual proof, native call and all timing remain.
                        stdout = wire(report) + b"\n"
                    return stdout, stderr
            with self.subTest(fault=fault), patch.object(subprocess, "Popen", ObservedPopen):
                result = self.service.invoke_lease(lease, "transform", [7])
            self.assertEqual(len(actual), 1)
            self.assertTrue(actual[0]["complete"] and actual[0]["native_code_executed"])
            self.assertEqual(actual[0]["validation"]["status"], "smt_validated")
            self.assertIn(result["status"], {"abi_rejected", "invalid_report"})
            self.assertNotIn("values", result)
            self.assertTrue(result["termination_confirmed"])



class ImmediateLeafContractTests(unittest.TestCase):
    """Source-only controls; no compiler image or native target is executed."""

    @staticmethod
    def _completed_profile_responses():
        ref = {"id": "fixture:artifact", "sha256": "a" * 64,
               "uri": "hia://artifacts/fixture-artifact"}
        profile = {"id": "fixture:profile", "sha256": "b" * 64}
        bodies = {
            "hia_emit": {
                "candidate": ref, "native_artifact": ref, "build_receipt": ref,
                "backend_profile": profile, "target_profile": profile,
                "codegen_backend": "hia-selfhost", "llvm_codegen_used": False,
                "external_assembler_used": False, "linker_used": True,
                "native_execution_observed": False, "adopted": False,
                "selfhost_delivery_profile": DELIVERY},
            "hia_evaluate": {
                "baseline_artifact": ref, "candidate_artifact": ref,
                "evaluation_receipt": ref, "report_complete": True,
                "planned_workload_complete": True, "termination_confirmed": True,
                "outcome": "unchanged", "measurements": ref, "full_cost_ledger": ref,
                "adopted": False, "selfhost_execution_profile": EXECUTION},
            "hia_adopt": {
                "target_slot": "fixture:slot",
                "previous": {"generation": "0", "epoch": "0"},
                "current": {"generation": "1", "epoch": "1"},
                "active_artifact": ref, "adoption_receipt": ref,
                "future_calls_only": True, "selfhost_execution_profile": EXECUTION}}
        return {name: {"contract_version": "hepta.hia.agent-native.v1",
                       "request_id": "fixture:leaf-v2", "status": "completed",
                       "result": body} for name, body in bodies.items()}

    def test_completed_emit_schema_accepts_explicit_v2_and_keeps_scope_closed(self):
        from jsonschema import Draft202012Validator, ValidationError
        from hepta.hia_agent_contract import catalog, validate
        from hepta.hia_agent_store import AgentRejected
        document, _pin = catalog()
        schema = next(t["outputSchema"] for t in document["tools"] if t["name"] == "hia_emit")
        response = self._completed_profile_responses()["hia_emit"]
        # The complete response exercises all nested result branches, including
        # the actual admission boundary that rejected the first native v2 run.
        for delivery in (SELFHOST_SCALAR_SHARED_DELIVERY, "selfhost-scalar-leaf-v1", DELIVERY):
            positive = deepcopy(response)
            positive["result"]["selfhost_delivery_profile"] = delivery
            with self.subTest(delivery=delivery):
                validate(positive, schema, "result")
                Draft202012Validator(schema).validate(positive)
        for field, value in (
                ("selfhost_delivery_profile", "selfhost-scalar-leaf-v2"),
                ("selfhost_delivery_profile", EXECUTION),
                ("selfhost_delivery_profile", True),
                ("codegen_backend", "hia-direct"), ("linker_used", False),
                ("native_execution_observed", True), ("adopted", True)):
            negative = deepcopy(response)
            negative["result"][field] = value
            with self.subTest(field=field, value=value):
                with self.assertRaises(AgentRejected):
                    validate(negative, schema, "result")
                with self.assertRaises(ValidationError):
                    Draft202012Validator(schema).validate(negative)

    def test_completed_execution_schemas_accept_exact_v2_without_mixed_authority(self):
        from jsonschema import Draft202012Validator, ValidationError
        from hepta.hia_agent_contract import catalog, validate
        from hepta.hia_agent_store import AgentRejected
        document, _pin = catalog()
        schemas = {t["name"]: t["outputSchema"] for t in document["tools"]}
        for name in ("hia_evaluate", "hia_adopt"):
            schema = schemas[name]
            response = self._completed_profile_responses()[name]
            for execution in (SELFHOST_SCALAR_SHARED_EXECUTION,
                              "selfhost-scalar-leaf-execution-v1", EXECUTION):
                positive = deepcopy(response)
                positive["result"]["selfhost_execution_profile"] = execution
                with self.subTest(tool=name, execution=execution):
                    validate(positive, schema, "result")
                    Draft202012Validator(schema).validate(positive)
            for field, value in (
                    ("selfhost_execution_profile", "selfhost-scalar-leaf-execution-v2"),
                    ("selfhost_execution_profile", DELIVERY),
                    ("selfhost_execution_profile", True),
                    ("scalar_call_execution_profile", "scalar-call-loaded-execution-v1")):
                negative = deepcopy(response)
                negative["result"][field] = value
                with self.subTest(tool=name, field=field, value=value):
                    with self.assertRaises(AgentRejected):
                        validate(negative, schema, "result")
                    with self.assertRaises(ValidationError):
                        Draft202012Validator(schema).validate(negative)

    def test_catalog_delta_is_only_the_closed_v2_output_choices(self):
        from hepta.hia_agent_contract import catalog
        from hepta.hia_selfhost_leaf_immediates_proof import METHOD
        document, _pin = catalog()
        previous = deepcopy(document)
        found = []
        choices = {
            "method": (
                ["core_admission", "canonical_core_identity", "finite_domain",
                 "compositional_scalar_effect", "context_budget_exhausted",
                 "checked_explicit_machine_choices", "canonical_lowering_unsupported",
                 "complete_native_rederivation", "independent_safe_core_machine_validation",
                 "independent_scalar_call_supplied_elf_validation",
                 "independent_scalar_call_core_equivalence",
                 "independent_selfhost_scalar_shared_validation",
                 "independent_selfhost_scalar_leaf_validation", METHOD,
                 "arm64-scalar-supplied-object-smt-v1"], METHOD),
            "selfhost_delivery_profile": (
                [SELFHOST_SCALAR_SHARED_DELIVERY, "selfhost-scalar-leaf-v1", DELIVERY], DELIVERY),
            "selfhost_execution_profile": (
                [SELFHOST_SCALAR_SHARED_EXECUTION, "selfhost-scalar-leaf-execution-v1", EXECUTION], EXECUTION)}
        def visit(value, tool, path):
            if type(value) is dict:
                for key, child in value.items():
                    if key in choices and type(child) is dict and "enum" in child:
                        expected, added = choices[key]
                        self.assertEqual(child, {"type": "string", "enum": expected})
                        found.append((tool, key, path))
                        child["enum"].remove(added)
                    else:
                        visit(child, tool, path + (key,))
            elif type(value) is list:
                for index, child in enumerate(value):
                    visit(child, tool, path + (index,))
        for tool in previous["tools"]:
            visit(tool, tool["name"], ())
        self.assertEqual([(tool, key) for tool, key, _path in found], [
            ("hia_verify", "method"), ("hia_verify", "method"), ("hia_verify", "method"),
            ("hia_emit", "selfhost_delivery_profile"),
            ("hia_emit", "selfhost_delivery_profile"),
            ("hia_emit", "selfhost_delivery_profile"),
            ("hia_evaluate", "selfhost_execution_profile"),
            ("hia_adopt", "selfhost_execution_profile")])
        # This is the actual reviewed pre-v2 catalog, not a newly recorded
        # fixture. All other fields and every caller input remain identical.
        raw = (json.dumps(previous, ensure_ascii=False, indent=2) + "\n").encode()
        self.assertEqual(sha256(raw).hexdigest(),
            "e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9")



    @staticmethod
    def _unproved_native_fixture(status):
        """Real proof consumer/response builder, without a compiler or solver.

        Artifact references identify wire-shape fixtures only. No proved
        conclusion, installed producer or executable artifact is fabricated.
        """
        from hepta.hia_proof_contract import proof_subject
        from hepta.hia_safe_core import LEAF_IMMEDIATE_ARTIFACT_PROFILE, _checker_source_identity
        from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT
        from hepta.hia_selfhost_leaf_immediates_proof import METHOD, SERVICE_PROFILE
        def ref(name, digit):
            return {"id": "fixture:" + name, "sha256": digit * 64,
                    "uri": "hia://artifacts/fixture-" + name}
        profile = {"id": "fixture:validation-profile", "sha256": "1" * 64}
        native = {"kind": "native_artifact",
                  "backend_profile": {"id": "fixture:backend-profile", "sha256": "2" * 64},
                  "native_artifact": ref("native", "3"), "build_receipt": ref("build", "4")}
        program = add_program(optimized=True)
        program["schema"] = "hepta.hia.program.v8"
        checked = verify_program(program)
        subject = proof_subject({
            "subject": native, "context": {"id": "fixture:context", "sha256": "5" * 64},
            "candidate": ref("candidate", "6"), "candidate_core_sha256": checked.sha256,
            "base_program": None, "base_core_sha256": None},
            {"id": "fixture:target-profile", "sha256": "7" * 64})
        identity = _checker_source_identity()
        evidence = {"method": METHOD, "outcome": status,
            "profile": LEAF_IMMEDIATE_ARTIFACT_PROFILE, "service_profile": SERVICE_PROFILE,
            "delivery_profile": DELIVERY, "source_identity": identity,
            "checker_sha256": digest(identity), "validation": None, "solver": None,
            "reason": "Source-only wire contract fixture; no compiler, solver or target execution.",
            "artifact_binding": {
                "candidate_core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
                "native_artifact": native["native_artifact"], "build_receipt": native["build_receipt"],
                "final_image_sha256": native["native_artifact"]["sha256"],
                "object_artifact": ref("object", "8"), "object_sha256": "8" * 64,
                "delivery_profile": DELIVERY, "artifact_layout": LEAF_LAYOUT,
                "scalar_instruction_profile": INSTRUCTION_PROFILE,
                "machine_plan_sha256": "9" * 64}}
        return native, subject, profile, evidence

    def test_complete_verify_response_uses_actual_v2_proof_contract(self):
        from jsonschema import Draft202012Validator, ValidationError
        from hepta.hia_agent_contract import catalog, validate
        from hepta.hia_agent_store import AgentRejected
        from hepta.hia_proof_contract import proof_result
        from hepta.hia_selfhost_leaf_immediates_proof import METHOD, DOMAIN
        document, _pin = catalog()
        schema = next(t["outputSchema"] for t in document["tools"] if t["name"] == "hia_verify")
        installed = installation_manifest()
        for status in ("unknown", "unsupported"):
            native, subject, profile, evidence = self._unproved_native_fixture(status)
            check = proof_result(claim="lowering_refinement", status=status, domain=DOMAIN,
                subject=subject, profile=profile, installation=installed, evidence=evidence)
            ref = {"id": "fixture:evidence", "sha256": "a" * 64,
                   "uri": "hia://artifacts/fixture-evidence"}
            check.update(assumptions_artifact=ref, evidence_artifact=ref)
            response = {"contract_version": "hepta.hia.agent-native.v1",
                "request_id": "fixture:complete-verify-v2", "status": "completed",
                "result": {"candidate": subject["candidate"], "subject": native,
                           "verification_receipt": ref, "checks": [check], "adopted": False}}
            with self.subTest(status=status):
                self.assertEqual(check["checker"]["method"], METHOD)
                self.assertEqual(check["profile"], profile)
                self.assertEqual(check["validator"], profile)
                self.assertEqual(check["status"], status)
                self.assertIsNone(check["checker"]["solver"])
                self.assertFalse(check["global_safety_proved"])
                self.assertFalse(check["execution_authority_granted"])
                self.assertIn("requested_property", [row["id"] for row in check["unproved_obligations"]])
                validate(response, schema, "result")
                Draft202012Validator(schema).validate(response)
                for target, key, value in (
                        ("checker", "method", "independent_selfhost_scalar_leaf_v2_validation"),
                        ("checker", "method", True), ("checker", "method", METHOD + ".unknown"),
                        ("check", "profile", DOMAIN), ("check", "validator", {"id": "x", "sha256": ""}),
                        ("check", "service_profile", evidence["service_profile"]),
                        ("check", "global_safety_proved", True),
                        ("check", "execution_authority_granted", True)):
                    changed = deepcopy(response)
                    item = changed["result"]["checks"][0]
                    (item["checker"] if target == "checker" else item)[key] = value
                    with self.subTest(status=status, target=target, key=key, value=value):
                        with self.assertRaises(AgentRejected):
                            validate(changed, schema, "result")
                        with self.assertRaises(ValidationError):
                            Draft202012Validator(schema).validate(changed)

    def test_unproved_v2_evidence_cannot_change_profile_or_become_a_proof(self):
        from hepta.hia_agent_store import AgentRejected
        from hepta.hia_proof_contract import proof_result
        from hepta.hia_selfhost_leaf_immediates_proof import METHOD, DOMAIN
        from hepta.hia_selfhost_leaf_proof import METHOD as V1_METHOD, SERVICE_PROFILE as V1_SERVICE
        from hepta.hia_safe_core import LEAF_ARTIFACT_PROFILE
        native, subject, profile, evidence = self._unproved_native_fixture("unknown")
        installed = installation_manifest()
        def consume(value, status="unknown"):
            return proof_result(claim="lowering_refinement", status=status, domain=DOMAIN,
                subject=subject, profile=profile, installation=installed, evidence=value)
        variants = []
        for key, value in (("method", V1_METHOD), ("method", METHOD + ".unknown"),
                ("profile", LEAF_ARTIFACT_PROFILE), ("service_profile", V1_SERVICE),
                ("service_profile", None), ("delivery_profile", "selfhost-scalar-leaf-v1")):
            changed = deepcopy(evidence); changed[key] = value; variants.append((key, changed))
        changed = deepcopy(evidence)
        changed["artifact_binding"]["scalar_instruction_profile"] = "hia.safe-core.pure-u8-scalar-leaf.v1"
        variants.append(("instruction_profile", changed))
        changed = deepcopy(evidence); changed["checker_sha256"] = "0" * 64
        variants.append(("checker_identity", changed))
        with patch("hepta.hia_safe_core.validate_safe_core_artifact",
                   side_effect=AssertionError("source-only receipt validation executed a solver")):
            for key, changed in variants:
                with self.subTest(field=key), self.assertRaises(AgentRejected):
                    consume(changed)
            for status in ("proved", "refuted"):
                changed = deepcopy(evidence); changed["outcome"] = status
                with self.subTest(status=status), self.assertRaises(AgentRejected):
                    consume(changed, status)

    def test_v2_discovery_tokens_are_artifact_content_with_closed_wire_references(self):
        from types import SimpleNamespace
        from jsonschema import Draft202012Validator, ValidationError
        from hepta.hia_agent_contract import catalog, validate, SCALAR_LEAF_IMMEDIATES_PLAN_SCHEMA
        from hepta.hia_agent_store import AgentRejected
        from hepta.hia_agent_leaf_immediates_service import profile_bodies
        from hepta.hia_selfhost_leaf_immediates_proof import METHOD, SERVICE_PROFILE
        from hepta.hia_scalar_leaf_immediates_native_shared import PROFILE as SHARED_PROFILE
        from hepta.hia_safe_core import LEAF_IMMEDIATE_ARTIFACT_PROFILE
        document, catalog_pin = catalog()
        schemas = {t["name"]: t["outputSchema"] for t in document["tools"]}
        # Only the descriptor producer is a fixture: the v2 profile projection,
        # retained storage, content addressing and public schemas are real.
        descriptor = {"schema": "hepta.hia.agent.scalar-leaf-immediates-producer.v2",
                      "delivery_profile": DELIVERY, "execution_profile": EXECUTION}
        view = SimpleNamespace(_selfhost_execution=lambda: True,
                               producer=SimpleNamespace(description=lambda: deepcopy(descriptor)))
        bodies = {name: {} for name in ("backend", "lowering", "plan", "validation")}
        profile_bodies(view, bodies)
        self.assertEqual(bodies["backend"]["profile"], SHARED_PROFILE)
        self.assertEqual(bodies["backend"]["delivery_profile"], DELIVERY)
        self.assertEqual(bodies["backend"]["execution_profile"], EXECUTION)
        self.assertEqual(bodies["plan"]["plan_schema"], SCALAR_LEAF_IMMEDIATES_PLAN_SCHEMA)
        self.assertEqual(bodies["plan"]["supported_schemas"], [PLAN_SCHEMA])
        machine = bodies["validation"]["independent_native_refinement"]
        self.assertEqual((machine["method"], machine["profile"], machine["artifact_profile"]),
                         (METHOD, SERVICE_PROFILE, LEAF_IMMEDIATE_ARTIFACT_PROFILE))
        with tempfile.TemporaryDirectory() as temporary:
            service = HIAAgentService(Path(temporary) / "state")
            try:
                issued = {name: service.store.profile("fixture:" + name, body)
                          for name, body in bodies.items()}
                resource_refs = [pair[1] for pair in issued.values()]
                response = {"contract_version": "hepta.hia.agent-native.v1",
                    "request_id": "fixture:describe-v2", "status": "completed",
                    "result": {"catalog_sha256": catalog_pin, "manifest": service.manifest,
                        "language_catalogs": [], "backend_profiles": [issued["backend"][0]],
                        "artifact_profiles": [], "resources": resource_refs, "next_cursor": None}}
                validate(response, schemas["hia_describe"], "result")
                Draft202012Validator(schemas["hia_describe"]).validate(response)
                for name, (profile, ref) in issued.items():
                    stored, _metadata = service.store.get_json(ref)
                    self.assertEqual(stored, bodies[name])
                    self.assertEqual(profile["sha256"], digest(stored))
                    read = {"contract_version": "hepta.hia.agent-native.v1",
                        "request_id": "fixture:read-" + name, "status": "completed",
                        "result": {"artifact": ref, "encoding": "utf8",
                                   "content": wire(stored).decode(), "next_cursor": None}}
                    validate(read, schemas["hia_read"], "result")
                    Draft202012Validator(schemas["hia_read"]).validate(read)
                changed = deepcopy(response)
                changed["result"]["backend_profiles"][0] = SHARED_PROFILE
                with self.assertRaises(AgentRejected):
                    validate(changed, schemas["hia_describe"], "result")
                with self.assertRaises(ValidationError):
                    Draft202012Validator(schemas["hia_describe"]).validate(changed)
            finally:
                service.close()

    def test_slot_and_rollback_keep_profile_neutral_non_authorizing_wire(self):
        from jsonschema import Draft202012Validator, ValidationError
        from hepta.hia_agent_contract import catalog, validate
        from hepta.hia_agent_store import AgentRejected
        document, pin = catalog()
        schemas = {t["name"]: t["outputSchema"] for t in document["tools"]}
        # Lease acquire/invoke/release are service APIs, not new MCP tools.
        self.assertTrue({"hia_acquire_slot", "hia_invoke_lease", "hia_release_slot"}.isdisjoint(schemas))
        ref = {"id": "fixture:retained-native", "sha256": "a" * 64,
               "uri": "hia://artifacts/fixture-retained-native"}
        snapshot = {"target_slot": "fixture:slot",
                    "current": {"generation": "1", "epoch": "2"},
                    "active_artifact": ref, "context": "fixture:context",
                    "in_flight_leases": 1, "snapshot_is_adoption_authority": False}
        view = type("SlotView", (), {"catalog_sha256": pin})()
        observed = HIAAgentService._reference_slot_status_result(
            view, {"target_slot": "fixture:slot", "request_key": "fixture:observation"},
            (snapshot, True, None))
        bodies = {
            "hia_slot_status": observed,
            "hia_rollback": {"target_slot": "fixture:slot",
                "previous": {"generation": "1", "epoch": "1"},
                "current": {"generation": "0", "epoch": "2"},
                "active_artifact": ref, "rollback_receipt": ref,
                "future_calls_only": True, "past_effects_reversed": False}}
        self.assertFalse(observed["snapshot_is_adoption_authority"])
        self.assertFalse(observed["native_observation"]["execution_authority_granted"])
        for name, body in bodies.items():
            response = {"contract_version": "hepta.hia.agent-native.v1",
                        "request_id": "fixture:" + name, "status": "completed", "result": body}
            validate(response, schemas[name], "result")
            Draft202012Validator(schemas[name]).validate(response)
            for key, value in (("selfhost_delivery_profile", DELIVERY),
                               ("selfhost_execution_profile", EXECUTION),
                               ("service_profile", "unknown-profile")):
                changed = deepcopy(response); changed["result"][key] = value
                with self.subTest(tool=name, key=key), self.assertRaises(AgentRejected):
                    validate(changed, schemas[name], "result")
                with self.subTest(tool=name, key=key), self.assertRaises(ValidationError):
                    Draft202012Validator(schemas[name]).validate(changed)

    def test_cross_version_pairs_refuse_before_manifest_access(self):
        from hepta.hia_compiler_leaf_producer import (
            SelfhostLeafProducer as V1, DELIVERY as D1, EXECUTION as E1)
        with patch("hepta.hia_compiler_leaf_producer._Selection",
                   side_effect=AssertionError("v1 manifest access")), \
             patch("hepta.hia_compiler_leaf_immediates_producer._Selection",
                   side_effect=AssertionError("v2 manifest access")):
            for constructor, delivery, execution in (
                    (V1, D1, EXECUTION), (V1, DELIVERY, E1),
                    (SelfhostLeafImmediatesProducer, DELIVERY, E1),
                    (SelfhostLeafImmediatesProducer, D1, EXECUTION)):
                with self.subTest(pair=(delivery, execution)), self.assertRaises(ValueError):
                    constructor("/missing", "0" * 64, delivery_profile=delivery,
                                execution_profile=execution)

    def test_factory_selects_separate_v2_class_without_an_implicit_fallback(self):
        from hepta.hia_compiler_producer import selected_compiler_producer
        self.assertIsNone(selected_compiler_producer())
        with patch("hepta.hia_compiler_leaf_immediates_producer._Selection") as selected, \
             patch("hepta.hia_compiler_leaf_producer.SelfhostLeafProducer",
                   side_effect=AssertionError("v1 fallback")):
            with compiler_producer_scope("/missing", "0" * 64,
                    delivery_profile=DELIVERY, execution_profile=EXECUTION) as producer:
                self.assertIs(type(producer), SelfhostLeafImmediatesProducer)
                self.assertIs(selected_compiler_producer(), producer)
                self.assertEqual(producer.delivery_profile, DELIVERY)
                self.assertEqual(producer.execution_profile, EXECUTION)
            selected.assert_called_once_with(Path("/missing"), "0" * 64)
        self.assertIsNone(selected_compiler_producer())

    def test_plan_schema_keeps_all_forms_explicit_and_v1_closed(self):
        from jsonschema import Draft202012Validator, ValidationError
        from hepta.hia_agent_contract import SCALAR_LEAF_PLAN_SCHEMA, SCALAR_LEAF_IMMEDIATES_PLAN_SCHEMA
        program = add_program(optimized=True)
        program["schema"] = "hepta.hia.program.v8"
        plan = plan_for(program, {"x": "r8", "increment": "r9", "answer": "rdx"})
        v2 = Draft202012Validator(SCALAR_LEAF_IMMEDIATES_PLAN_SCHEMA)
        self.assertTrue(v2.is_valid(plan))
        self.assertFalse(Draft202012Validator(SCALAR_LEAF_PLAN_SCHEMA).is_valid(plan))
        variants = []
        for field in ("schema", "profile"):
            value = deepcopy(plan); value[field] += ".unknown"; variants.append(value)
        for field in ("constant_forms", "operation_forms"):
            value = deepcopy(plan); value.pop(field); variants.append(value)
            value = deepcopy(plan); value[field][next(iter(value[field]))] = "infer"; variants.append(value)
        for value in variants:
            with self.subTest(value=value), self.assertRaises(ValidationError):
                v2.validate(value)

    def test_v2_frame_is_explicit_and_unknown_forms_remain_native_refusals(self):
        import struct
        from hepta.hia_scalar_leaf_native import _frame as v1_frame
        from hepta.hia_scalar_leaf_immediates_native import _frame
        program = add_program(optimized=True)
        program["schema"] = "hepta.hia.program.v8"
        checked = verify_program(program)
        plan = plan_for(program, {"x": "r8", "increment": "r9", "answer": "rdx"})
        frame, plan_bytes, export = _frame(checked, plan)
        self.assertEqual(frame[:8], b"HIALFV02")
        self.assertEqual(struct.unpack_from("<Q", frame, 8)[0], 2)
        self.assertEqual(plan_bytes, wire(plan))
        self.assertEqual(export, "transform")
        with self.assertRaises(ValueError):
            v1_frame(checked, plan)
        changed = deepcopy(plan)
        changed["operation_forms"]["answer"] = "infer"
        refused_frame, _, _ = _frame(checked, changed)
        # The host transports invalid spellings as an invalid native tag;
        # only the actual HIA admission can accept a semantic form.
        self.assertEqual(struct.unpack_from("<Q", refused_frame, 64 + 64 + 5 * 8)[0], 255)

    def test_runner_and_input_admission_do_not_mix_execution_versions(self):
        from hepta.hia_agent_runner import _execution_module
        from hepta import hia_agent_leaf_execution as v1
        from hepta import hia_agent_leaf_immediates_execution as v2
        self.assertIs(_execution_module(v1.MODE), v1)
        self.assertIs(_execution_module(v2.MODE), v2)
        self.assertIsNone(_execution_module(v2.MODE + "-unknown"))
        for module, schema, profile in ((v1, v2.INPUT_SCHEMA, EXECUTION),
                (v2, v1.INPUT_SCHEMA, "selfhost-scalar-leaf-execution-v1")):
            with self.subTest(module=module.MODE), self.assertRaises(ValueError):
                module.admit_inputs({"schema": schema, "execution_profile": profile}, b"", {})

    def test_missing_or_unknown_instruction_scope_cannot_reach_the_solver(self):
        from hepta.hia_safe_core_leaf_elf import LEAF_LAYOUT
        from hepta.hia_selfhost_leaf_immediates_proof import consume_execution_validation
        subject = {"core_sha256": "1" * 64, "input_sha256": "2" * 64,
            "object_sha256": "3" * 64, "final_image_sha256": "4" * 64,
            "entry_symbol": "transform", "foreign_buffer_exports": [],
            "artifact_layout": LEAF_LAYOUT, "scalar_instruction_profile": INSTRUCTION_PROFILE}
        for value in (None, "", "hia.safe-core.pure-u8-scalar-leaf.v1", True):
            changed = dict(subject)
            if value is None:
                del changed["scalar_instruction_profile"]
            else:
                changed["scalar_instruction_profile"] = value
            with self.subTest(value=value), \
                 patch("hepta.hia_selfhost_leaf_immediates_proof._consume_raw_validation",
                       side_effect=AssertionError("unknown scope reached solver binding")), \
                 self.assertRaises(ValueError):
                consume_execution_validation({}, changed, deadline_met=True)

if __name__ == "__main__":
    unittest.main()
