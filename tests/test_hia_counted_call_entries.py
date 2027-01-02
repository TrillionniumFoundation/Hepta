"""Call entry must use the original event and complete physical action prefix."""
from copy import deepcopy
from pathlib import Path
import re
import sys
import unittest

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.hia_counted_call_cfg import capture
from tools.qualify_hia_counted_call_cfg import CASES
from tools import hia_counted_resource_observation as physical
from tools import hia_counted_observed_complete as complete
from tools import hia_counted_observed_heap as heap
from tools import hia_counted_memory_events as memory
from tools import hia_counted_return_events as returned
from tools import hia_counted_return_contracts as contracts
from tools import hia_counted_call_endpoints as endpoints
from tools import hia_counted_call_bindings as bindings
from tools import hia_counted_call_entries as entries


class CallEntryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = CASES[0].read_bytes(); cls.source = capture(cls.raw)
        cls.observations = [physical.observe(cls.raw, cls.source, [count, 19], max_steps=15 + 19 * count)
                            for count in (0, 1, 3, 17)]
        _, cls.complete = complete.export(cls.source, [row["original_scalar_observation"] for row in cls.observations])
        _, cls.heap = heap.export(cls.source, cls.observations, complete_manifest=cls.complete)
        _, cls.memory = memory.export(cls.source, cls.observations, cls.complete, cls.heap)
        _, cls.returned = returned.export(cls.source, cls.observations, cls.complete, cls.heap, cls.memory)
        _, cls.contracts = contracts.export(cls.source, cls.observations, cls.complete, cls.heap, cls.memory, cls.returned)
        _, cls.endpoints = endpoints.export(cls.source, cls.observations, cls.complete, cls.heap,
                                           cls.memory, cls.returned, cls.contracts)
        _, cls.bindings = bindings.export(cls.source, cls.observations, cls.complete, cls.heap,
            cls.memory, cls.returned, cls.contracts, cls.endpoints)
        cls.proof, cls.manifest = entries.export(cls.source, cls.observations, cls.complete, cls.heap,
            cls.memory, cls.returned, cls.contracts, cls.endpoints, cls.bindings)

    def sample(self, observation=None, physical_sample=None, binding_sample=None):
        return entries.sample(self.observations[1] if observation is None else observation,
            self.heap["samples"][1] if physical_sample is None else physical_sample,
            self.returned["samples"][1], self.bindings["samples"][1] if binding_sample is None else binding_sample)

    def test_all_original_calls_have_event_cut_and_unchanged_whole_state_witnesses(self):
        self.assertEqual([len(s["calls"]) for s in self.manifest["samples"]], [0, 1, 3, 17])
        self.assertEqual([c["cut"] for c in self.manifest["samples"][2]["calls"]], [9, 24, 39])
        for sample in self.manifest["samples"]:
            for call in sample["calls"]:
                self.assertEqual(call["event"] + 1, call["callee_entry_event"])
                self.assertLess(call["cut"], call["return_prefix"])
        self.assertFalse(self.manifest["kernel_checked"])
        self.assertFalse(self.manifest["general_checker_or_exporter_refinement_proved"])

    def test_direct_constructor_output_uses_original_module_replay_grammar(self):
        from tools import hia_lean_module_replay as modules
        from tools.hia_capability_trace import ROOT
        raw_model = (ROOT / entries.MODEL_PATH).read_bytes()
        plan = modules.plan_case(self.proof.encode(), {"HiaObservedCallEntries": raw_model})
        self.assertTrue(plan["all_original_bytes_accounted_for"])
        self.assertEqual(len(plan["queries"]), len(entries.MODEL_THEOREMS) + len(entries.THEOREMS))
        self.assertNotIn("macro ", self.proof)
        self.assertNotIn("hia_memory_batch", self.proof)
        for row in self.manifest["samples"]:
            for call in row["calls"]:
                self.assertEqual(self.proof.count(entries.entry_term(call)), 1)

    def test_location_tables_retain_every_original_memory_chunk_in_order(self):
        tables = {int(index): values.split(", ") for index, values in re.findall(
            r"^def a(\d+) : List \(List HiaObservedMemoryEvents.Anchor\) := \[(.*)\]$",
            self.proof, re.M)}
        expected_indices = {row["index"] for row in self.manifest["samples"] if row["calls"]}
        self.assertEqual(set(tables), expected_indices)
        for row in self.memory["samples"]:
            index = row["index"]
            if index not in expected_indices:
                continue
            composition = row["checked_list_composition"]
            self.assertEqual(sum(composition["event_chunks"]),
                             self.manifest["samples"][index]["original_event_count"])
            self.assertEqual(sum(composition["physical_effect_chunks"]),
                             self.manifest["samples"][index]["original_action_count"])
            self.assertEqual(tables[index], [f"sample_{index}_anchors_chunk_{chunk}"
                for chunk in range(len(composition["physical_effect_chunks"]))])
            self.assertIn(f"theorem a{index}_eq : sample_{index}_anchors = a{index}.flatten", self.proof)

    def test_original_call_and_callee_entry_cross_a_memory_chunk_boundary(self):
        crossed = []
        for row in self.manifest["samples"]:
            size = self.memory["samples"][row["index"]]["checked_list_composition"]["event_chunk_size"]
            for call in row["calls"]:
                chunk, offset = divmod(call["event"], size)
                if offset + 1 != size:
                    continue
                crossed.append((row["index"], call["ordinal"]))
                proof = "\n".join(entries.location_terms(row))
                self.assertIn(f"sample_{row['index']}_events_prefix_{chunk + 1}_lookup_right (index := {offset}) rfl", proof)
                self.assertIn(f"sample_{row['index']}_events_prefix_{chunk + 2}_lookup_right (index := 0) rfl", proof)
        self.assertEqual(crossed, [(2, 1), (3, 1)])

    def test_anchor_chunk_refusals_keep_the_entire_checked_positive_prefix(self):
        from tools.qualify_hia_call_entries import negative_controls
        controls = negative_controls(self.proof, {"sample": self.manifest["samples"][1],
            "binding_basis": {"endpoint_basis": {"physical_sample": self.heap["samples"][1]}}})
        self.assertEqual([row["label"] for row in controls], [
            "changed-entry-event-index", "changed-entry-action-cut", "changed-before-heap-with-valid-binding",
            "omitted-original-call-entry", "omitted-original-anchor-chunk", "reordered-original-anchor-chunks"])
        for control, indices in zip(controls[-2:], ([1], [1, 0]), strict=True):
            self.assertTrue(control["source"].startswith(self.proof))
            self.assertEqual(control["mutation"]["original_chunk_indices"], [0, 1])
            self.assertEqual(control["mutation"]["changed_chunk_indices"], indices)
            target = "\n".join(control["source"].splitlines()[
                control["declaration_start"] - 1:control["declaration_stop_exclusive"] - 1])
            self.assertTrue(target.startswith("example : sample_1_anchors ="))
            self.assertEqual(len(target.splitlines()), 2)

    def test_changed_entry_event_cannot_reuse_a_binding(self):
        changed = deepcopy(self.bindings["samples"][1]); changed["calls"][0]["event"] += 1
        with self.assertRaisesRegex(ValueError, "original caller event"):
            self.sample(binding_sample=changed)

    def test_equal_caps_with_changed_heap_are_not_the_same_prefix_state(self):
        changed = deepcopy(self.heap["samples"][1]); cut = self.manifest["samples"][1]["calls"][0]["cut"]
        changed["effects"][cut - 1]["after"]["heap"][0][1][0] += 1
        with self.assertRaisesRegex(ValueError, "complete original prefix State"):
            self.sample(physical_sample=changed)

    def test_all_original_anchors_must_respect_the_event_partition(self):
        observed = deepcopy(self.observations[1]); changed = deepcopy(self.heap["samples"][1])
        event = self.manifest["samples"][1]["calls"][0]["event"]
        observed["effects"][0]["event"] = event; changed["effects"][0]["event"] = event
        with self.assertRaisesRegex(ValueError, "partition all original action anchors"):
            self.sample(observation=observed, physical_sample=changed)

    def test_omitting_a_call_cannot_reduce_the_entry_inventory(self):
        changed = deepcopy(self.bindings["samples"][1]); changed["calls"] = []
        with self.assertRaisesRegex(ValueError, "call-entry inventory changed"):
            self.sample(binding_sample=changed)

    def test_export_reconstructs_original_binding_inputs(self):
        changed = deepcopy(self.bindings); changed["samples"][1]["calls"][0]["before_state"] = "other_state"
        with self.assertRaisesRegex(ValueError, "binding input manifest changed"):
            entries.export(self.source, self.observations, self.complete, self.heap, self.memory,
                self.returned, self.contracts, self.endpoints, changed)


class EntryReplayDiagnosticTests(unittest.TestCase):
    def fixture(self, line):
        from tools import hia_lean_module_replay as modules
        raw = b"namespace HiaTest\ntheorem prior : True := True.intro\ntheorem changed : True := False.elim False.intro\nend HiaTest\n"
        start = raw.index(b"theorem changed")
        stop = raw.index(b"end HiaTest")
        context = ((None, ()), ("HiaTest", ()))
        unit = {"name": "HiaReplayUnit0", "audit": False, "start": start, "stop": stop,
            "before": context, "original_sha256": modules.digest(raw[start:stop]),
            "process": {"stdout": "HiaReplayUnit0.lean:" + str(line) + ":7: error: type mismatch\n", "stderr": ""}}
        return raw, {"source_sha256": modules.digest(raw), "model_regions": [{"name": "Model"}], "units": [unit]}

    def test_original_line_is_recovered_after_restored_import_and_namespace(self):
        from tools.qualify_hia_call_entries import original_module_error_lines
        raw, process = self.fixture(3)
        errors, locations = original_module_error_lines(process, raw)
        self.assertEqual(errors, [3])
        self.assertEqual(locations[0]["restored_header_lines"], 2)

    def test_restored_header_and_closer_errors_cannot_satisfy_original_boundary(self):
        from tools.qualify_hia_call_entries import original_module_error_lines
        for line in (1, 2, 4):
            raw, process = self.fixture(line)
            with self.assertRaisesRegex(ValueError, "outside the original source region"):
                original_module_error_lines(process, raw)

    def test_changed_complete_source_cannot_reuse_original_error_mapping(self):
        from tools.qualify_hia_call_entries import original_module_error_lines
        raw, process = self.fixture(3)
        with self.assertRaisesRegex(ValueError, "source identity changed"):
            original_module_error_lines(process, raw + b"\n")


class EntryRefusalFailureRetentionTests(unittest.TestCase):
    def scenario(self, directory, *, change=None, retention_failure=None):
        from unittest.mock import Mock, patch
        from tools import hia_lean_module_replay as replay
        from tools import qualify_hia_call_entries as controls
        from tools.qualify_hia_counted_call_cfg import retain_bytes, retain_json
        from tests.test_hia_lean_module_replay import SharedCaseBudget

        root = Path(directory)
        replay_root = root / "recorded-replay"
        replay_root.mkdir()
        raw, process = SharedCaseBudget()._recorded_module_refusal(str(replay_root))
        if change is not None:
            change(process)
        frozen = deepcopy(process)
        prefix = raw[:raw.index(b"\nnamespace HiaMiniRefusal\n")].decode()
        line = raw.decode().splitlines().index("example : (0 : Nat) = 1 := by decide") + 1
        first = {"label": "first-entry-control", "source": raw.decode(),
                 "declaration_start": line, "declaration_stop_exclusive": line + 1,
                 "mutation": {}, "entire_positive_basis_retained_as_exact_prefix": True}
        second = first | {"label": "later-entry-control"}
        positive = {"returncode": 0, "timed_out": False, "status": "PASS",
                    "axiom_audit_complete": True, "stdout": "", "stderr": ""}
        kernel = Mock(overall_deadline=12345.0)
        kernel.check_case.side_effect = [positive, process, process]
        retained, trace, guard_errors = {}, [], []
        destination = root / "controls"

        def check_refusal(*args):
            trace.append("guard")
            try:
                return replay.original_module_refusal_lines(*args)
            except BaseException as error:
                guard_errors.append(error)
                raise

        def keep_json(path, value, inventory):
            trace.append("retain:" + path.name)
            if path.name == "first-entry-control-process.json" and retention_failure is not None:
                raise retention_failure
            return retain_json(path, value, inventory)

        def invoke():
            with patch.object(controls, "positive_basis", return_value=(prefix, {})), \
                 patch.object(controls, "negative_controls", return_value=[first]), \
                 patch.object(controls, "cross_call_control", return_value=second), \
                 patch.object(controls, "original_module_refusal_lines", side_effect=check_refusal):
                return controls.qualify_negatives(None, destination, {}, [], {}, retained,
                    cross_call_basis=(None, None), retain_bytes=retain_bytes, retain_json=keep_json,
                    dependencies=lambda *args, **kwargs: {}, overall_deadline=12345.0,
                    kernel_modules=kernel)

        return {"invoke": invoke, "process": process, "frozen": frozen, "raw": raw,
                "directory": destination, "retained": retained, "trace": trace,
                "guard_errors": guard_errors, "kernel": kernel, "models": controls.REPLAY_MODELS}

    def assert_first_failure_stopped(self, scenario, error):
        self.assertIs(error, scenario["guard_errors"][0])
        self.assertEqual(scenario["process"], scenario["frozen"])
        self.assertEqual(scenario["kernel"].check_case.call_count, 2)
        self.assertEqual([call.kwargs for call in scenario["kernel"].check_case.call_args_list],
            [{"required_models": scenario["models"], "append_audit": True}] * 2)
        self.assertFalse((scenario["directory"] / "later-entry-control.lean").exists())
        self.assertFalse((scenario["directory"] / "progress.json").exists())

    def assert_complete_process_retained(self, scenario, error):
        import json
        path = scenario["directory"] / "first-entry-control-process.json"
        expected = (json.dumps(scenario["frozen"], indent=2, sort_keys=True) + "\n").encode()
        self.assertEqual(path.read_bytes(), expected)
        self.assertEqual(path.read_bytes(), scenario["retained"][path])
        self.assertIn("call-entry refusal control: first-entry-control", error.__notes__)
        self.assertIn("call-entry process evidence saved: " + str(path), error.__notes__)
        self.assertLess(scenario["trace"].index("guard"),
                        scenario["trace"].index("retain:" + path.name))
        self.assert_first_failure_stopped(scenario, error)

    def test_timeout_remains_failure_and_retains_complete_named_process(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            scenario = self.scenario(directory, change=lambda process: process.update(
                timed_out=True, failure_kind="case_deadline", failed_unit="HiaReplayUnit3",
                elapsed_seconds=60.24295525599996, returncode=None))
            with self.assertRaisesRegex(ValueError, "bounded kernel refusal.*case_deadline") as raised:
                scenario["invoke"]()
            self.assert_complete_process_retained(scenario, raised.exception)

    def test_failed_evidence_write_preserves_the_original_refusal_exception(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            write_error = OSError("evidence destination unavailable")
            scenario = self.scenario(directory, retention_failure=write_error,
                change=lambda process: process.update(timed_out=True, failure_kind="case_deadline"))
            with self.assertRaisesRegex(ValueError, "bounded kernel refusal") as raised:
                scenario["invoke"]()
            self.assert_first_failure_stopped(scenario, raised.exception)
            self.assertIn("call-entry process evidence retention failed: " + repr(write_error),
                          raised.exception.__notes__)
            self.assertIsNone(raised.exception.__cause__)
            self.assertNotIn(scenario["directory"] / "first-entry-control-process.json", scenario["retained"])

    def test_source_identity_failure_keeps_all_replay_evidence_and_stops(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            scenario = self.scenario(directory, change=lambda process: process.update(source_sha256="0" * 64))
            with self.assertRaisesRegex(ValueError, "source identity changed") as raised:
                scenario["invoke"]()
            self.assert_complete_process_retained(scenario, raised.exception)

    def test_incomplete_axiom_audit_cannot_be_accepted_by_failure_retention(self):
        import tempfile
        def remove_queries(process):
            process["stdout"] = process["stdout"].splitlines(keepends=True)[0]
            process["units"][0]["process"]["stdout"] = process["stdout"]
        with tempfile.TemporaryDirectory() as directory:
            scenario = self.scenario(directory, change=remove_queries)
            with self.assertRaisesRegex(ValueError, "axiom inventory") as raised:
                scenario["invoke"]()
            self.assert_complete_process_retained(scenario, raised.exception)

    def test_completed_refusals_keep_original_guard_then_retention_order(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            scenario = self.scenario(directory)
            result = scenario["invoke"]()
            self.assertEqual(scenario["process"], scenario["frozen"])
            self.assertEqual(scenario["kernel"].check_case.call_count, 3)
            self.assertEqual([row["label"] for row in result["negative_controls"]],
                             ["first-entry-control", "later-entry-control"])
            self.assertTrue(all(row["original_axiom_queries_checked"] and
                                row["original_kernel_rejected_at_changed_entry_boundary"] and
                                row["all_prior_positive_proofs_retained"]
                                for row in result["negative_controls"]))
            self.assertEqual(scenario["trace"], [
                "retain:entry-refusal-positive-basis.json", "retain:entry-refusal-positive-basis-process.json",
                "guard", "retain:first-entry-control-process.json", "retain:progress.json",
                "guard", "retain:later-entry-control-process.json", "retain:progress.json"])



from tools import qualify_hia_call_entries as controls
from tools.hia_capability_trace import ROOT

class CompleteCrossCallDagPlanningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import qualify_hia_observed_heap as heap_gate
        from tools import hia_lean_module_replay as replay
        CallEntryTests.setUpClass()
        source, observations = CallEntryTests.source, CallEntryTests.observations
        scalar = [row["original_scalar_observation"] for row in observations]
        pieces = [heap_gate.render(source), heap_gate.vm.render(source, scalar)]
        scalar_proof, scalar_manifest = heap_gate.complete.export(source, scalar)
        pieces.append(scalar_proof)
        physical_proof, physical_manifest = heap_gate.heap.export(source, observations, complete_manifest=scalar_manifest)
        pieces.append(physical_proof)
        memory_proof, memory_manifest = heap_gate.memory.export(source, observations, scalar_manifest, physical_manifest)
        pieces.append(memory_proof)
        return_proof, return_manifest = heap_gate.return_events.export(source, observations, scalar_manifest, physical_manifest, memory_manifest)
        pieces.append(return_proof)
        contract_proof, contract_manifest = heap_gate.return_contracts.export(source, observations, scalar_manifest, physical_manifest, memory_manifest, return_manifest)
        pieces.append(contract_proof)
        endpoint_proof, endpoint_manifest = heap_gate.call_endpoints.export(source, observations, scalar_manifest, physical_manifest, memory_manifest, return_manifest, contract_manifest)
        pieces.append(endpoint_proof)
        binding_proof, binding_manifest = heap_gate.call_bindings.export(source, observations, scalar_manifest, physical_manifest, memory_manifest, return_manifest, contract_manifest, endpoint_manifest)
        pieces.append(binding_proof)
        entry_proof, entry_manifest = heap_gate.call_entries.export(source, observations, scalar_manifest, physical_manifest, memory_manifest, return_manifest, contract_manifest, endpoint_manifest, binding_manifest)
        pieces.append(entry_proof)
        cls.prefix = "\n".join(pieces)
        cls.control = controls.cross_call_control(cls.prefix, entry_manifest)
        cls.raw = cls.control["source"].encode()
        cls.models = {(ROOT / name).stem: (ROOT / name).read_bytes() for name in heap_gate.MODEL_SOURCES}
        cls.original = replay.plan_case(cls.raw, cls.models)

    def test_complete_positive_bytes_models_and_queries_precede_one_refusal_unit(self):
        from tools import hia_lean_module_replay as replay
        bounds, graph = controls.complete_cross_call_refusal_plan(self.raw, self.models, self.prefix)
        planned = replay.plan_case(self.raw, self.models, boundaries=bounds)
        self.assertEqual(planned["models"], self.original["models"])
        self.assertEqual(planned["queries"], self.original["queries"])
        self.assertEqual(len(planned["queries"]), 205)
        self.assertEqual(b"".join(self.raw[a:b] for a, b in zip(bounds, bounds[1:])), self.raw)
        self.assertEqual(self.raw[:bounds[-2]], self.prefix.encode() + b"\n")
        self.assertEqual(graph[-1], [len(graph) - 2])
        ancestors = []
        for row in graph:
            complete = set(row)
            for owner in row:
                complete.update(ancestors[owner])
            ancestors.append(complete)
        self.assertEqual(ancestors[-2], set(range(len(graph) - 2)))
        self.assertEqual(ancestors[-1], set(range(len(graph) - 1)))
        self.assertEqual(planned["units"][-1]["before"], ((None, ()),))
        self.assertTrue(all(unit["stop"] <= bounds[-2] for unit in planned["units"][:-1]))

    def test_mutated_prefix_or_new_query_cannot_be_removed_by_organization(self):
        bad_inputs = [self.raw.replace(self.prefix.encode()[:50], b" " + self.prefix.encode()[:49], 1),
            self.raw + b"#print axioms HiaActualCallEntries.observed_call_segments\n",
            self.raw + b"#print axioms HiaInvented.new_query\n",
            self.raw + b"set_option maxRecDepth 100000\n"]
        for raw in bad_inputs:
            with self.subTest(sha256=__import__("hashlib").sha256(raw).hexdigest()):
                with self.assertRaises(ValueError):
                    controls.complete_cross_call_refusal_plan(raw, self.models, self.prefix)

if __name__ == "__main__":
    unittest.main()
