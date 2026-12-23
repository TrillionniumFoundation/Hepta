"""Actual bounded execution under the independent operator execution selector.

A development predecessor is labelled explicitly. Current-source cold
qualification is a separate gate; these tests never borrow an old cold report.
"""
from __future__ import annotations
from copy import deepcopy
from contextlib import ExitStack
import ctypes
import itertools
import json
import os
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_contract import installation_manifest
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import digest, wire
from hepta.hia_compiler_producer import (SELFHOST_SCALAR_SHARED_DELIVERY,
    SELFHOST_SCALAR_SHARED_EXECUTION, SelfhostProducer, compiler_producer_scope)
from tools.hia_agent_native_qualification import Session, ToolClient, add_program, exhaustive_u8_workload

ROOT = Path(__file__).resolve().parents[1]


class ExecutionSelectionTests(unittest.TestCase):
    def test_closed_operator_execution_selection_precedes_manifest_access(self):
        with patch("hepta.hia_compiler_producer._Selection", side_effect=AssertionError("manifest access")):
            for value in ("", "selfhost", True, 1, {}):
                with self.subTest(value=value), self.assertRaisesRegex(ValueError, "unknown"):
                    SelfhostProducer("/missing", "0" * 64,
                        delivery_profile=SELFHOST_SCALAR_SHARED_DELIVERY, execution_profile=value)
            with self.assertRaisesRegex(ValueError, "requires the explicit shared delivery"):
                SelfhostProducer("/missing", "0" * 64, execution_profile=SELFHOST_SCALAR_SHARED_EXECUTION)
        with self.assertRaisesRegex(ValueError, "requires both compiler"):
            with compiler_producer_scope(execution_profile=SELFHOST_SCALAR_SHARED_EXECUTION):
                self.fail("scope admitted without paired compiler pins")

    def test_worker_without_pins_refuses_before_creating_state(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary) / "state"
            result = subprocess.run([sys.executable, "-B", "-E", "-s", "-m",
                "hepta.hia_agent_worker", "--installation-manifest", "--state-root", str(state),
                "--selfhost-execution-profile", SELFHOST_SCALAR_SHARED_EXECUTION],
                cwd=ROOT, capture_output=True, timeout=20)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")
            self.assertIn(b"requires both compiler", result.stderr)
            self.assertFalse(state.exists())


class SelfhostExecutionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.test_hia_program_selfhost import SelfhostBuildNativeTests
        class CompilerFixture(SelfhostBuildNativeTests):
            pass
        CompilerFixture.setUpClass()
        cls.addClassCleanup(CompilerFixture.doClassCleanups)
        cls.fixture = CompilerFixture
        cls.owner_manifests = cls._build_owner_images()


    @classmethod
    def _build_owner_images(cls):
        from tools.qualify_hia_selfhost import compile_stage
        from hepta import hia_execution_budget_native as budget
        from hepta import hia_slot_ledger_native as slot
        from hepta import hia_agent_journal_native as journal
        from tools.build_hia_execution_budget import build as build_budget
        from tools.build_hia_slot_ledger import build as build_slot
        from tools.build_hia_json_preflight import build as build_journal
        directory = cls.fixture.folder / "execution-owners"
        directory.mkdir()
        result = {}
        for name, module, builder in (("budget", budget, build_budget),
                ("slot", slot, build_slot), ("journal", journal, build_journal)):
            if cls.fixture.cold_report is not None:
                options = {"candidate": "agent-journal"} if name == "journal" else {}
                manifest = builder(directory / name, cls.fixture.compiler,
                                   cls.fixture.cold_report, **options)
            else:
                image, receipt = compile_stage(directory, name, cls.fixture.compiler, module.SOURCE.read_bytes())
                manifest = directory / (name + ".manifest.json")
                manifest.write_text(json.dumps({"schema": module.SCHEMA,
                    "source_sha256": sha256(module.SOURCE.read_bytes()).hexdigest(),
                    "image_path": image.name, "image_sha256": sha256(image.read_bytes()).hexdigest(),
                    "compiler_sha256": sha256(cls.fixture.compiler.read_bytes()).hexdigest()}, sort_keys=True) + "\n")
                (directory / (name + ".development.json")).write_text(json.dumps({
                    "mode": "explicit-development-predecessor", "native_compile_receipt": receipt,
                    "matching_current_source_cold_qualified": False}, sort_keys=True) + "\n")
            result[name] = (module.SELECTOR, str(manifest))
        return result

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
        temporary = tempfile.TemporaryDirectory(prefix="hia-selfhost-execution-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.manifest = self.root / "compiler-manifest.json"
        shutil.copyfile(self.fixture.executable, self.root / self.fixture.executable.name)
        self.manifest.write_bytes(wire(self.fixture.manifest_value) + b"\n")
        self.pin = sha256(self.manifest.read_bytes()).hexdigest()
        scope = compiler_producer_scope(self.manifest, self.pin,
            delivery_profile=SELFHOST_SCALAR_SHARED_DELIVERY,
            execution_profile=SELFHOST_SCALAR_SHARED_EXECUTION)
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
        before, after = add_program(), add_program(optimized=True)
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
        baseline_build = session.emit(baseline, receipts=[base_check["verification_receipt"]])
        candidate_build = session.emit(candidate, receipts=[checked["verification_receipt"]])
        refined = session.verify(candidate, subject={"kind": "native_artifact",
            "backend_profile": session.backend, "native_artifact": candidate_build["native_artifact"],
            "build_receipt": candidate_build["build_receipt"]}, claims=["lowering_refinement"])
        self.assertEqual(refined["checks"][0]["status"], "proved")
        return baseline_build, candidate_build, [checked["verification_receipt"], refined["verification_receipt"]]

    def test_complete_pair_adopt_old_lease_rollback_and_fresh_future_loads(self):
        baseline, candidate, receipts = self.pair()
        backend = self.session.read_json(self.session.manifest["profile_manifests"]["backend"])
        self.assertEqual(backend["execution_profile"], SELFHOST_SCALAR_SHARED_EXECUTION)
        self.assertTrue(backend["evaluate_supported"] and backend["adopt_supported"])
        with patch.object(self.service, "_compile", side_effect=AssertionError("execution reemission")):
            evaluation = self.session.evaluate(baseline, candidate, receipts=receipts)
        self.assertEqual(evaluation["selfhost_execution_profile"], SELFHOST_SCALAR_SHARED_EXECUTION)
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
        self.assertEqual(adopted["selfhost_execution_profile"], SELFHOST_SCALAR_SHARED_EXECUTION)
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

    def test_fresh_semantic_refutation_has_no_load_or_call(self):
        from hepta.hia_agent_runner import run_native_batch
        from hepta.hia_agent_selfhost_execution import MODE
        from hepta.hia_program import verify_program
        _baseline, candidate, _receipts = self.pair()
        data, meta, _ = self.service._native(candidate["native_artifact"], self.session.context)
        inputs = self.service._execution_inputs(candidate["native_artifact"], self.session.context)
        changed = deepcopy(inputs)
        constants = [op for op in changed["core"]["functions"][0]["blocks"][0]["ops"] if op["op"] == "const"]
        self.assertTrue(constants)
        constants[0]["attrs"]["value"] = (int(constants[0]["attrs"]["value"]) + 1) % 256
        checked = verify_program(changed["core"])
        changed["subject"]["core_sha256"] = checked.sha256
        changed["subject"]["input_sha256"] = checked.input_sha256
        changed["subject_ref"]["sha256"] = digest(changed["subject"])
        result = run_native_batch(data, meta["signatures"],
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

    def test_owned_memory_descriptor_rejects_wrong_closed_writable_and_inheritable_handles(self):
        from hepta.hia_program_selfhost import _sealed_executable
        from hepta.hia_safe_core import validate_safe_core_artifact
        from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact, SafeCoreLoadedRejected
        from hepta.hia_safe_core_selfhost_elf import SELFHOST_SCALAR_LAYOUT
        import _ctypes
        _baseline, candidate, _receipts = self.pair()
        data, _meta, program = self.service._native(candidate["native_artifact"], self.session.context)
        inputs = self.service._execution_inputs(candidate["native_artifact"], self.session.context)
        obj = bytes.fromhex(inputs["object_bytes_hex"])
        self.assertTrue(validate_safe_core_artifact(program.as_dict(), obj, data,
            artifact_layout=SELFHOST_SCALAR_LAYOUT)["ok"])
        with ExitStack() as custody:
            fd, _ = _sealed_executable(data)
            custody.callback(os.close, fd)
            library = ctypes.CDLL("/proc/self/fd/" + str(fd), mode=os.RTLD_LOCAL | os.RTLD_NOW)
            custody.callback(_ctypes.dlclose, library._handle)
            entry = getattr(library, "transform")
            handles = {}
            for name, path, flags in (("read-only", "/proc/self/mem", os.O_RDONLY),
                    ("wrong-inode", "/dev/null", os.O_RDONLY),
                    ("writable-own-memory", "/proc/self/mem", os.O_RDWR),
                    ("inheritable", "/proc/self/mem", os.O_RDONLY)):
                handle = os.open(path, flags | os.O_CLOEXEC)
                custody.callback(os.close, handle)
                handles[name] = handle
            os.set_inheritable(handles["inheritable"], True)
            closed = os.dup(handles["read-only"]); os.close(closed)
            for name, handle in (("negative", -1), ("closed", closed), ("bool", True),
                    ("wrong-inode", handles["wrong-inode"]),
                    ("writable-own-memory", handles["writable-own-memory"]),
                    ("inheritable", handles["inheritable"])):
                with self.subTest(handle=name), self.assertRaises(SafeCoreLoadedRejected):
                    bind_loaded_safe_core_artifact(obj, data, "transform", fd, entry,
                        artifact_layout=SELFHOST_SCALAR_LAYOUT, memory_fd=handle)
            binding = bind_loaded_safe_core_artifact(obj, data, "transform", fd, entry,
                artifact_layout=SELFHOST_SCALAR_LAYOUT, memory_fd=handles["read-only"])
            self.assertTrue(binding["exact_live_executable_bytes_observed"])
            self.assertFalse(binding["native_function_invoked"])
            del entry
            delattr(library, "transform")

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
                        self.assertEqual(actual["selfhost_execution_profile"], SELFHOST_SCALAR_SHARED_EXECUTION)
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
        from hepta.hia_agent_selfhost_execution import MODE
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


if __name__ == "__main__":
    unittest.main()
