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
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta.hia_agent_contract import installation_manifest
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import digest, wire
from hepta.hia_compiler_producer import (compiler_producer_scope,
    SELFHOST_SCALAR_SHARED_DELIVERY, SELFHOST_SCALAR_SHARED_EXECUTION)
from hepta.hia_compiler_leaf_reuse_producer import DELIVERY, EXECUTION, SelfhostLeafReuseProducer
from hepta.hia_program import verify_program
from hepta.hia_scalar_leaf_reuse_protocol import PLAN_SCHEMA, PROFILE, INSTRUCTION_PROFILE
from tools.hia_agent_native_qualification import Session, ToolClient, add_program, exhaustive_u8_workload

ROOT = Path(__file__).resolve().parents[1]


def plan_for(program, registers, *, constants=None, operations=None, reuse=None):
    block = program["functions"][0]["blocks"][0]
    constant_names = [op["out"][0]["name"] for op in block["ops"] if op["op"] == "const"]
    operation_names = [op["out"][0]["name"] for op in block["ops"] if op["op"] != "const"]
    return {"schema": PLAN_SCHEMA, "profile": PROFILE,
            "core_sha256": verify_program(program).sha256,
            "value_registers": dict(registers),
            "constant_forms": dict.fromkeys(constant_names, "materialize64") if constants is None else dict(constants),
            "operation_forms": dict.fromkeys(operation_names, "register") if operations is None else dict(operations),
            "operand_reuse": dict.fromkeys(operation_names, "copy_lhs") if reuse is None else dict(reuse),
            "abi_registers": {"parameter": "rdi", "result": "rax"}}


class LeafReuseSelectionTests(unittest.TestCase):
    def test_v1_and_v3_operator_pairs_are_separate_before_manifest_access(self):
        from hepta.hia_compiler_leaf_producer import DELIVERY as V1_DELIVERY, EXECUTION as V1_EXECUTION
        with patch("hepta.hia_compiler_leaf_reuse_producer._Selection",
                   side_effect=AssertionError("v3 manifest access")), \
             patch("hepta.hia_compiler_leaf_producer._Selection",
                   side_effect=AssertionError("v1 manifest access")):
            for delivery, execution in ((DELIVERY, V1_EXECUTION), (V1_DELIVERY, EXECUTION)):
                with self.subTest(pair=(delivery, execution)), self.assertRaises(ValueError):
                    with compiler_producer_scope("/missing", "0" * 64,
                            delivery_profile=delivery, execution_profile=execution):
                        self.fail("cross-profile pair was admitted")

    def test_plan_schemas_refuse_cross_version_and_incomplete_abi_choices(self):
        from hepta.hia_agent_contract import SCALAR_LEAF_PLAN_SCHEMA, SCALAR_LEAF_REUSE_PLAN_SCHEMA, validate
        from hepta.hia_agent_store import AgentRejected
        from tests.test_hia_agent_native_scalar_leaf import plan_for as old_plan_for
        core = add_program(optimized=True)
        core["schema"] = "hepta.hia.program.v8"
        registers = {"x": "r8", "increment": "r9", "answer": "rdx"}
        old, new = old_plan_for(core, registers), plan_for(core, registers)
        validate(old, SCALAR_LEAF_PLAN_SCHEMA, "plan")
        validate(new, SCALAR_LEAF_REUSE_PLAN_SCHEMA, "plan")
        for plan, schema in ((old, SCALAR_LEAF_REUSE_PLAN_SCHEMA), (new, SCALAR_LEAF_PLAN_SCHEMA)):
            with self.assertRaises(AgentRejected):
                validate(plan, schema, "plan")
        for key in ("constant_forms", "operation_forms", "operand_reuse", "abi_registers"):
            changed = deepcopy(new)
            del changed[key]
            with self.subTest(missing=key), self.assertRaises(AgentRejected):
                validate(changed, SCALAR_LEAF_REUSE_PLAN_SCHEMA, "plan")
        for field, value in (("parameter", "rax"), ("result", "rdi")):
            changed = deepcopy(new)
            changed["abi_registers"][field] = value
            with self.subTest(abi=field), self.assertRaises(AgentRejected):
                validate(changed, SCALAR_LEAF_REUSE_PLAN_SCHEMA, "plan")

    def test_closed_operator_pairs_refuse_before_manifest_access(self):
        with patch("hepta.hia_compiler_leaf_reuse_producer._Selection",
                   side_effect=AssertionError("manifest access")):
            for value in ("", True, 1, {}, SELFHOST_SCALAR_SHARED_EXECUTION):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    SelfhostLeafReuseProducer("/missing", "0" * 64,
                        delivery_profile=DELIVERY, execution_profile=value)
            for value in (None, "", SELFHOST_SCALAR_SHARED_DELIVERY):
                with self.subTest(delivery=value), self.assertRaises(ValueError):
                    SelfhostLeafReuseProducer("/missing", "0" * 64,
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
                with patch("hepta.hia_compiler_leaf_reuse_producer.emit_native_scalar_leaf_reuse",
                           side_effect=AssertionError("default worker emitted native leaf")):
                    response = session.client.call("hia_emit", session.arguments(
                        candidate=candidate, backend_profile=session.backend, output_kind="shared",
                        codegen={"kind": "explicit_scalar_leaf", "plan_profile": session.profiles["plan"],
                                 "plan": session.artifact(plan)}, verification_receipts=[]),
                        expected_status="rejected")
                self.assertEqual(response["error"]["code"], "E_HIA_SELFHOST_PROFILE")
            finally:
                service.close()


class NativeLeafReuseAgentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cold = Path(os.environ["HEPTA_HIA_SOURCE_BUILD_COLD_REPORT"])
        evidence = os.environ.get("HEPTA_HIA_LEAF_V3_AGENT_EVIDENCE")
        if evidence:
            root = Path(evidence)
            root.mkdir(mode=0o700, parents=True, exist_ok=False)
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-native-leaf-reuse-agent-fixture-")
            cls.addClassCleanup(temporary.cleanup)
            root = Path(temporary.name)
        cls.fixture = SimpleNamespace(root=root)
        outer = json.loads(cold.read_bytes())
        inner = json.loads(Path(outer["nested_report"]).read_bytes())
        compiler = Path(inner["generations"][-1]["produced_image"])
        from tools.build_hia_scalar_leaf_reuse_native import build as build_reuse
        cls.fixture.manifest = build_reuse(cls.fixture.root / "producer-v3", compiler, cold)
        cls.fixture.manifest_pin = sha256(cls.fixture.manifest.read_bytes()).hexdigest()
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
        if os.environ.get("HEPTA_HIA_LEAF_V3_AGENT_EVIDENCE"):
            self.root = self.fixture.root / "cases" / self._testMethodName
            self.root.mkdir(mode=0o700, parents=True, exist_ok=False)
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-native-leaf-reuse-agent-")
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
        before_plan = plan_for(before, {"x": "rdi", "increment": "r8",
            "initial_answer": "rdi", "zero": "r9", "answer": "rax"},
            constants={"increment": "embedded_only", "zero": "embedded_only"},
            operations={"initial_answer": "rhs_simm8", "answer": "rhs_simm8"},
            reuse={"initial_answer": "reuse_dying_lhs", "answer": "copy_lhs"})
        after_plan = plan_for(after, {"x": "rax", "increment": "r9", "answer": "rax"},
            constants={"increment": "embedded_only"}, operations={"answer": "rhs_simm8"},
            reuse={"answer": "reuse_dying_lhs"})
        builds = []
        with patch("hepta.hia_scalar_leaf.emit_scalar_leaf", side_effect=AssertionError("hosted leaf fallback")), \
             patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("hosted backend fallback")), \
             patch("hepta.hia_machine_elf.write_elf_object", side_effect=AssertionError("hosted ELF writer fallback")), \
             patch("hepta.hia_scalar_leaf._reuse_plan", side_effect=AssertionError("hosted reuse admission")), \
             patch("hepta.hia_scalar_leaf._plan", side_effect=AssertionError("hosted register allocator")):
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
            self.assertTrue(native["producer_receipt"]["claims"]["native_instruction_and_elf_bytes"])
            self.assertFalse(native["producer_receipt"]["claims"]["python_emitter_used"])
            self.assertFalse(native["producer_receipt"]["claims"]["python_register_allocator_used"])
            self.assertTrue(native["producer_receipt"]["claims"]["native_abi_and_operand_reuse_admission"])
            self.assertEqual(native["scalar_instruction_profile"], INSTRUCTION_PROFILE)
            self.assertEqual(native["producer_receipt"]["scalar_instruction_profile"], INSTRUCTION_PROFILE)
        refined = session.verify(candidate, subject={"kind": "native_artifact",
            "backend_profile": session.backend, "native_artifact": candidate_build["native_artifact"],
            "build_receipt": candidate_build["build_receipt"]}, claims=["lowering_refinement"])
        self.assertEqual(refined["checks"][0]["status"], "proved")
        self.assertEqual(refined["checks"][0]["checker"]["method"],
                         "independent_selfhost_scalar_leaf_reuse_validation")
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
                 patch("hepta.hia_compiler_leaf_reuse_producer.emit_native_scalar_leaf_reuse",
                       side_effect=AssertionError("invalid input reached native generation")):
                result = self.client.call("hia_emit", session.arguments(
                    candidate=candidate, backend_profile=session.backend, output_kind="shared",
                    codegen=codegen, verification_receipts=[]), expected_status="rejected")
            self.assertIn(result["error"]["code"], {"E_HIA_SELFHOST_PROFILE", "E_HIA_NATIVE_LEAF"})

    def test_fresh_semantic_refutation_has_no_load_or_call(self):
        from hepta.hia_agent_runner import run_native_batch
        from hepta.hia_agent_leaf_reuse_execution import MODE
        from hepta.hia_scalar_leaf_reuse_native import _frame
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
            self.assertEqual(report["validation"]["subject"]["scalar_instruction_profile"], INSTRUCTION_PROFILE)
            self.assertEqual(len(run["execution_queries"]), 5)
            for row in run["execution_queries"]:
                self.assertEqual(sha256(self.session.read(row["artifact"])).hexdigest(), row["sha256"])
            for row in report["observations"]:
                self.assertTrue(all(int(x) == row["values"][0] < 256 for x in row["abi_probe_rax"]))
                self.assertFalse(row["mismatch"])
            pids.add(report["worker_pid"])
        self.assertEqual(len(pids), 2)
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
        from hepta.hia_agent_leaf_reuse_execution import MODE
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


    def test_actual_v3_proof_and_execution_subject_refuse_old_or_missing_policy(self):
        from hepta.hia_agent_store import AgentRejected
        from hepta.hia_agent_leaf_execution import admit_inputs as old_inputs
        from hepta.hia_selfhost_leaf_proof import consume as old_consume
        from hepta.hia_selfhost_leaf_reuse_proof import consume
        from hepta.hia_safe_core import LEAF_ARTIFACT_PROFILE
        _baseline, candidate, receipts = self.pair()
        verification = self.session.read_json(receipts[-1])
        check = verification["checks"][0]
        evidence = self.session.read_json(check["evidence_artifact"])
        self.assertEqual(consume("proved", check["subject"], evidence),
                         "independent_selfhost_scalar_leaf_reuse_validation")
        with self.assertRaises(AgentRejected):
            old_consume("proved", check["subject"], evidence)
        for mutation in (
                lambda value: value.update(profile=LEAF_ARTIFACT_PROFILE),
                lambda value: value.pop("scalar_instruction_profile"),
                lambda value: value["artifact_binding"].pop("scalar_instruction_profile"),
                lambda value: value["validation"]["subject"].pop("scalar_instruction_profile"),
                lambda value: value["validation"].update(complete=False),
                lambda value: value["validation"]["obligations"].pop(),
                lambda value: value.update(deadline_met=False)):
            changed = deepcopy(evidence)
            mutation(changed)
            with self.assertRaises(AgentRejected):
                consume("proved", check["subject"], changed)
        data, metadata, _ = self.service._native(candidate["native_artifact"], self.session.context)
        inputs = self.service._execution_inputs(candidate["native_artifact"], self.session.context)
        with self.assertRaises(AgentRejected):
            old_inputs(inputs, data, metadata["signatures"])

    def test_delivery_only_does_not_enable_evaluation_or_slot_adoption(self):
        import contextvars
        def separate_worker():
            with compiler_producer_scope(self.fixture.manifest, self.fixture.manifest_pin,
                    delivery_profile=DELIVERY):
                service = HIAAgentService(self.root / "delivery-only")
                try:
                    client = ToolClient(service.call)
                    session = Session(client, prefix="delivery-only")
                    baseline, candidate, receipts = self.pair(session=session)
                    backend = session.read_json(session.manifest["profile_manifests"]["backend"])
                    self.assertNotIn("execution_profile", backend)
                    self.assertFalse(backend["evaluate_supported"] or backend["adopt_supported"])
                    with patch("hepta.hia_agent_runner.run_native_batch",
                               side_effect=AssertionError("delivery-only execution")):
                        evaluation = client.call("hia_evaluate", session.arguments(
                            baseline_artifact=baseline["native_artifact"], candidate_artifact=candidate["native_artifact"],
                            build_receipt=candidate["build_receipt"], verification_receipts=receipts),
                            expected_status="rejected")
                        adopted = client.call("hia_adopt", session.arguments(target_slot="disabled",
                            expected_current={"generation": "0", "epoch": "0"},
                            candidate_artifact=candidate["native_artifact"], evaluation_receipt=receipts[0],
                            verification_receipts=receipts), expected_status="rejected")
                    self.assertEqual(evaluation["error"]["code"], "E_HIA_EXECUTION_PROFILE")
                    self.assertEqual(adopted["error"]["code"], "E_HIA_EXECUTION_PROFILE")
                    self.assertEqual(service.store.db.execute("SELECT count(*) FROM slots").fetchone()[0], 0)
                finally:
                    service.close()
        contextvars.Context().run(separate_worker)

    def test_restarted_worker_lease_repeats_fresh_proof_and_live_binding(self):
        baseline, candidate, receipts = self.pair()
        evaluation = self.session.evaluate(baseline, candidate, receipts=receipts)
        self.assertTrue(evaluation["planned_workload_complete"])
        self.client.result("hia_adopt", self.session.arguments(target_slot="restart-v3",
            expected_current={"generation": "0", "epoch": "0"},
            candidate_artifact=candidate["native_artifact"],
            evaluation_receipt=evaluation["evaluation_receipt"], verification_receipts=receipts))
        observations = []
        for restarted in (False, True):
            if restarted:
                self.service.close()
                self.service = HIAAgentService(self.root / "state")
                self.addCleanup(self.service.close)
            lease = self.service.acquire_slot("restart-v3")
            try:
                with patch.object(self.service, "_compile", side_effect=AssertionError("lease reemission")):
                    result = self.service.invoke_lease(lease, "transform", [249])
                self.assertEqual(result["status"], "returned", result)
                self.assertEqual(result["values"], [0])
                retained, _ = self.service.store.get_json(result["execution_receipt"])
                outcome = retained["outcome"]
                report = outcome["report"]
                self.assertTrue(report["fresh_supplied_byte_validation"] and report["full_rax_observed"])
                self.assertEqual(report["validation"]["subject"]["scalar_instruction_profile"], INSTRUCTION_PROFILE)
                self.assertEqual(report["loaded_before"], report["loaded_after"])
                self.assertTrue(report["loaded_before"]["exact_live_executable_bytes_observed"])
                self.assertEqual(len(outcome["execution_queries"]), 5)
                observations.append(report)
            finally:
                self.service.release_slot(lease)
        self.assertNotEqual(observations[0]["worker_pid"], observations[1]["worker_pid"])
        self.assertEqual(observations[0]["execution_subject"], observations[1]["execution_subject"])


    def test_installed_worker_stdin_proves_executes_adopts_and_replays_original_requests(self):
        from tools.hia_selfhost_contract import CONTRACT_PATH, file_digests
        packaging = self.fixture.root / "installed-agent"
        packaging.mkdir()
        source = packaging / "source"
        source.mkdir()
        for name in {*file_digests(), CONTRACT_PATH, "pyproject.toml", "setup.py", "MANIFEST.in"}:
            path = source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((ROOT / name).read_bytes())
        result = subprocess.run([sys.executable, "-B", "setup.py", "sdist", "--dist-dir", str(packaging / "sdist")],
            cwd=source, capture_output=True, timeout=60)
        (packaging / "sdist.log").write_bytes(result.stdout + result.stderr)
        self.assertEqual(result.returncode, 0, result.stderr[-4000:])
        archive, = (packaging / "sdist").glob("*.tar.gz")
        result = subprocess.run([sys.executable, "-B", "-m", "pip", "wheel", "--no-deps",
            "--no-build-isolation", "--wheel-dir", str(packaging / "wheels"), str(archive)],
            cwd=packaging, capture_output=True, timeout=60)
        (packaging / "wheel.log").write_bytes(result.stdout + result.stderr)
        self.assertEqual(result.returncode, 0, result.stderr[-4000:])
        wheel, = (packaging / "wheels").glob("*.whl")
        installed = packaging / "installed"
        result = subprocess.run([sys.executable, "-B", "-m", "pip", "install", "--no-deps",
            "--no-index", "--target", str(installed), str(wheel)],
            cwd=packaging, capture_output=True, timeout=60)
        (packaging / "install.log").write_bytes(result.stdout + result.stderr)
        self.assertEqual(result.returncode, 0, result.stderr[-4000:])
        bootstrap = """import runpy,sys
from pathlib import Path
installed=Path(sys.argv.pop(1)).resolve()
sys.path.insert(0,str(installed))
try:
    runpy.run_module('hepta.hia_agent_worker',run_name='__main__')
finally:
    for name,module in tuple(sys.modules.items()):
        if name=='hepta' or name.startswith('hepta.'):
            assert Path(module.__file__).resolve().is_relative_to(installed), name
    assert not any(name=='tools' or name.startswith('tools.') for name in sys.modules)
"""
        argv = [sys.executable, "-I", "-B", "-c", bootstrap, str(installed),
            "--selfhost-compiler-manifest", str(self.fixture.manifest),
            "--selfhost-compiler-sha256", self.fixture.manifest_pin,
            "--selfhost-delivery-profile", DELIVERY, "--selfhost-execution-profile", EXECUTION]
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith("HEPTA_") and key != "PYTHONPATH"}
        probe = subprocess.run([*argv, "--installation-manifest"], cwd=packaging,
            env=environment, capture_output=True, timeout=20)
        (packaging / "installation.log").write_bytes(probe.stdout + probe.stderr)
        self.assertEqual(probe.returncode, 0, probe.stderr[-4000:])
        identities = json.loads(probe.stdout)
        self.assertEqual(identities, installation_manifest())
        worker = [*argv, "--state-root", str(packaging / "state"), "--request-json-stdin"]
        for field in ("worker", "backend", "catalog"):
            worker += ["--expected-" + field + "-sha256", identities[field + "_sha256"]]
        counter, completed = 0, []
        def call(tool, arguments):
            nonlocal counter
            request = {"schema": "hia-agent-worker-request-v1", "tool": tool, "arguments": arguments,
                "profile_sha256": "1" * 64, "catalog_sha256": identities["catalog_sha256"]}
            request["request_sha256"] = sha256(wire(request)).hexdigest()
            counter += 1
            prefix = packaging / ("worker-" + str(counter).zfill(4))
            prefix.with_suffix(".request.json").write_bytes(wire(request))
            result = subprocess.run(worker, cwd=packaging, env=environment,
                input=wire(request), capture_output=True, timeout=60)
            prefix.with_suffix(".stdout.json").write_bytes(result.stdout)
            prefix.with_suffix(".stderr.log").write_bytes(result.stderr)
            self.assertEqual(result.returncode, 0, result.stderr[-4000:])
            report = json.loads(result.stdout)
            self.assertTrue(report["complete"])
            self.assertEqual(report["request_sha256"], request["request_sha256"])
            self.assertEqual(report["backend_sha256"], identities["backend_sha256"])
            completed.append((tool, deepcopy(arguments), report["response"]))
            return report["response"]
        session = Session(ToolClient(call), prefix="installed-v3")
        baseline, candidate, receipts = self.pair(session=session)
        evaluation = session.evaluate(baseline, candidate, receipts=receipts)
        self.assertTrue(evaluation["planned_workload_complete"], evaluation)
        self.assertIn(evaluation["outcome"], ("improved", "unchanged"))
        measured = session.read_json(evaluation["measurements"])
        pids = set()
        for label in ("baseline", "candidate"):
            run = measured["native_runs"][label]["normal"]
            report = run["report"]
            self.assertEqual(report["completed_cases"], 256)
            self.assertEqual(report["abi_probe_calls"], 1024)
            self.assertEqual(report["selfhost_execution_profile"], EXECUTION)
            self.assertEqual(report["validation"]["subject"]["scalar_instruction_profile"], INSTRUCTION_PROFILE)
            self.assertTrue(report["fresh_supplied_byte_validation"] and report["full_rax_observed"])
            self.assertEqual(report["loaded_before"], report["loaded_after"])
            self.assertTrue(report["loaded_before"]["exact_live_executable_bytes_observed"])
            self.assertEqual(len(run["execution_queries"]), 5)
            pids.add(report["worker_pid"])
        self.assertEqual(len(pids), 2)
        adopted = session.client.result("hia_adopt", session.arguments(target_slot="installed-v3",
            expected_current={"generation": "0", "epoch": "0"},
            candidate_artifact=candidate["native_artifact"], evaluation_receipt=evaluation["evaluation_receipt"],
            verification_receipts=receipts))
        self.assertEqual(adopted["selfhost_execution_profile"], EXECUTION)
        retained = [(tool, args, response) for tool, args, response in completed
                    if tool in {"hia_emit", "hia_evaluate", "hia_adopt"}]
        for tool, args, response in retained:
            self.assertEqual(call(tool, args), response)
        rolled = session.client.result("hia_rollback", session.arguments(target_slot="installed-v3",
            expected_current=adopted["current"], retained_generation="0", reason="installed route cleanup"))
        self.assertEqual(rolled["current"], {"generation": "0", "epoch": "2"})
        (packaging / "qualification.json").write_text(json.dumps({
            "installed_worker_only": True, "source_checkout_imported": False,
            "actual_worker_requests": counter, "replayed_original_requests": len(retained),
            "delivery_profile": DELIVERY, "execution_profile": EXECUTION,
            "independent_child_proofs": 2, "abi_probe_calls": 2048,
            "actual_loaded_image_bindings": 2, "adopted_then_rolled_back": True,
            "installation": identities}, indent=2) + "\n")


if __name__ == "__main__":
    unittest.main()
