"""Boundary controls for the new coordinator, never installed qualification."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import time
import types
import unittest
from unittest.mock import patch

from tools import hia_production_experiment as experiment
from tools import hia_production_provider as provider
from tools.qualify_hia_macro_campaign import CampaignRejected, Evidence, Journal
from hepta.hia_agent_macro_policy import ledger_totals


def entry(index=0, *, wall=10, tokens=0, status="completed", phase="controller"):
    return {"id": "event."+str(index), "phase": phase, "status": status,
            "wall_ns": wall, "model_tokens": tokens, "receipt_sha256": sha256(str(index).encode()).hexdigest()}


def journal(entries):
    return types.SimpleNamespace(origin=1000, cursor=1000+sum(row["wall_ns"] for row in entries), entries=entries)


def core():
    return {"schema": "hepta.hia.program.v8", "module": "production", "functions": [
        {"name": "f13", "params": [{"name": "x", "type": "u64"}], "returns": ["u64"],
         "effects": [], "entry": "entry", "blocks": [{"id": "entry", "params": [{"name":"x","type":"u64"}],
             "ops": [], "term": {"op":"ret", "values":["x"]}}]}]}


class ActualCostControls(unittest.TestCase):
    def test_unrecorded_controller_time_is_charged_to_current_allowance(self):
        value = experiment.observed_costs(journal([entry(wall=10, tokens=9)]), ledger_totals, now_ns=1045)
        self.assertEqual(value["observed_wall_ns"], 45)
        self.assertEqual(value["remaining_wall_ns"], experiment.BUDGET["wall_ns"]-45)
        self.assertEqual(value["remaining_model_tokens"], 32759)

    def test_unknown_usage_never_turns_into_zero(self):
        value = experiment.observed_costs(journal([entry(tokens=None, phase="model", status="failed")]),
                                         ledger_totals, now_ns=1020)
        self.assertFalse(value["costs_complete"])
        self.assertIsNone(value["observed_model_tokens"])
        self.assertIsNone(value["remaining_model_tokens"])
        self.assertEqual(value["observed_wall_ns"], 20)

    def test_failed_known_cost_and_overrun_are_retained(self):
        spent = experiment.BUDGET["wall_ns"]+1
        value = experiment.observed_costs(journal([entry(wall=spent, tokens=32769, status="failed")]),
                                         ledger_totals, now_ns=1000+spent)
        self.assertEqual(value["remaining_wall_ns"], -1)
        self.assertEqual(value["remaining_model_tokens"], -1)
        self.assertTrue(value["costs_complete"])

    def test_invented_noncontiguous_wall_ledger_refuses(self):
        actual = journal([entry()])
        actual.cursor += 1
        with self.assertRaisesRegex(ValueError, "do not reconcile"):
            experiment.observed_costs(actual, ledger_totals, now_ns=1050)

    def test_future_observation_cannot_supply_current_cost(self):
        with self.assertRaises(ValueError):
            experiment.observed_costs(journal([entry()]), ledger_totals, now_ns=1009)


class PublicAndProofControls(unittest.TestCase):
    def test_private_exception_text_cannot_enter_public_feedback(self):
        costs = experiment.observed_costs(journal([]), ledger_totals, now_ns=1000)
        with self.assertRaises(ValueError):
            experiment.public_feedback(0, "failed", costs, error="private oracle /home/hidden reference")
        row = experiment.public_feedback(0, "failed", costs, error="candidate_goal_unproved")
        self.assertEqual(provider.public_feedback(row), row)

    def test_partial_claims_cannot_become_complete_proof(self):
        result = {"checks": [{"claim": "encoding_check", "status": "proved"}]}
        with self.assertRaises(ValueError):
            experiment.proof_status(result, ["encoding_check", "lowering_refinement"])
        result["checks"].append({"claim": "lowering_refinement", "status": "unknown"})
        self.assertEqual(experiment.proof_status(result, ["encoding_check", "lowering_refinement"]), "unknown")

    def test_only_registered_candidate_diagnostics_are_recoverable(self):
        response = {"status": "rejected", "error": {"phase": "syntax", "code": "E_HIA_ASSEMBLY",
                    "retry_action": "correct_input"}}
        with self.assertRaises(experiment.CandidateRejected):
            experiment.admitted_candidate(response)
        for status, phase, code, retry in (
            ("unknown", "syntax", "E_HIA_ASSEMBLY", "correct_input"),
            ("rejected", "admission", "E_HIA_IMPLEMENTATION_STALE", "correct_input"),
            ("rejected", "core_verification", "E_HIA_CORE", "correct_input"),
            ("rejected", "syntax", "E_HIA_ASSEMBLY", "observe_original"),
        ):
            response = {"status": status, "error": {"phase": phase, "code": code, "retry_action": retry}}
            with self.assertRaises(experiment.ExperimentBlocked):
                experiment.admitted_candidate(response)

    def test_supported_unknown_check_is_distinct_from_malformed_receipt(self):
        value = {"checks": [{"claim": "core_admission", "status": "unsupported"}]}
        self.assertEqual(experiment.proof_status(value, ["core_admission"]), "unknown")
        value["checks"][0]["status"] = "source_changed"
        with self.assertRaises(ValueError):
            experiment.proof_status(value, ["core_admission"])

    def test_candidate_cannot_change_abi_schema_terminator_or_block(self):
        baseline = core()
        changed = deepcopy(baseline)
        changed["functions"][0]["blocks"][0]["ops"] = [{"op": "const", "args": [], "out": []}]
        self.assertTrue(experiment.same_structure(baseline, changed))
        for mutate in (
            lambda value: value.update(schema="hepta.hia.program.v1"),
            lambda value: value["functions"][0].update(returns=["u8"]),
            lambda value: value["functions"][0]["blocks"][0]["term"].update(values=[]),
            lambda value: value["functions"][0]["blocks"][0].update(id="other"),
        ):
            changed = deepcopy(baseline)
            mutate(changed)
            self.assertFalse(experiment.same_structure(baseline, changed))

    def test_no_future_horizon_or_extra_terminal_proposal_is_invented(self):
        entries = [entry(i, wall=10+i, tokens=1 if name=="model" else 0, phase=name)
                   for i, name in enumerate(("model", "search", "verification", "emission", "evaluation"))]
        session = types.SimpleNamespace(context={"sha256":"a"*64}, catalog_sha256="b"*64,
            manifest={"installation":{"worker_sha256":"c"*64,"backend_sha256":"d"*64}})
        with tempfile.TemporaryDirectory() as temp:
            evidence = Evidence(Path(temp)/"evidence")
            args = (journal(entries), session, {"sha256":"e"*64}, 7, evidence)
            state = json.loads(experiment.continuation_state(*args, selected_model_tokens=1))
            self.assertEqual(state["stop_remaining_ns"], 7)
            self.assertEqual(state["plans"][0]["remaining_cost_ns"], sum(row["wall_ns"] for row in entries)+7)
            support = json.loads((evidence.root/"objects"/state["plans"][0]["support_sha256"]).read_bytes())
            self.assertIsNone(support["deployed_invocation_horizon"])
            terminal = json.loads(experiment.continuation_state(*args, selected_model_tokens=1, proposals_remaining=False))
            self.assertEqual(terminal["plans"], [])


class FrozenEvidenceControls(unittest.TestCase):
    def test_every_protocol_semantic_and_source_byte_is_frozen(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            roles = {"runner": str(Path(experiment.__file__).absolute())}
            for role in sorted(experiment.ROLES-{"runner"}):
                path = root/(role+".py")
                path.write_bytes(b"# control source; never executed\n")
                roles[role] = str(path)
            path = root/"PROTOCOL.json"
            experiment.freeze_protocol(roles,path)
            original = path.read_bytes()
            self.assertEqual(experiment.load_protocol(path)[1]["sha256"],sha256(original).hexdigest())
            changed = json.loads(original)
            changed["automatic_model_or_process_retry"] = True
            path.write_bytes(experiment.wire(changed)+b"\n")
            with self.assertRaisesRegex(ValueError,"protocol differs"):
                experiment.load_protocol(path)
            path.write_bytes(original)
            Path(roles["task"]).write_bytes(b"# changed source\n")
            with self.assertRaises(ValueError):
                experiment.load_protocol(path)

    def test_child_cas_requires_exact_domain_and_actual_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            child, parent = Evidence(root/"child"), Evidence(root/"parent")
            identity = child.put(b"original retained native stream",binary=True)
            experiment.import_objects(parent,child.root,child.inventory)
            self.assertEqual((parent.root/"objects"/identity).read_bytes(), b"original retained native stream")
            (child.root/"objects"/identity).write_bytes(b"altered")
            with self.assertRaises(ValueError):
                experiment.import_objects(parent,child.root,child.inventory)
            (child.root/"objects"/"unlisted").write_bytes(b"unlisted")
            with self.assertRaisesRegex(ValueError,"domain changed"):
                experiment.import_objects(parent,child.root,child.inventory)

    def test_same_byte_named_file_replacement_during_read_is_refused(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            selected, replacement = root/"source.py", root/"replacement.py"
            selected.write_bytes(b"same complete source\n")
            replacement.write_bytes(selected.read_bytes())
            original_read = os.read
            replaced = False
            def read_then_replace(fd, count):
                nonlocal replaced
                raw = original_read(fd, count)
                if raw and not replaced:
                    selected.rename(root/"retained-original.py")
                    replacement.rename(selected)
                    replaced = True
                return raw
            with patch.object(os, "read", side_effect=read_then_replace):
                with self.assertRaisesRegex(ValueError, "changed during read"):
                    experiment.read(selected)
            self.assertTrue(replaced)


class GoalSettlementControls(unittest.TestCase):
    @staticmethod
    def binding(mutate=lambda result: None, *, tamper_stdout=False):
        actual = types.SimpleNamespace(calls=0)
        def assess(program, absolute_deadline_ns, *, output):
            actual.calls += 1
            output = Path(output)
            output.mkdir()
            packet = experiment.wire({"program": program})
            loaded, maps = b"complete fixture image", b"fixture map; not native qualification\n"
            command = {"exit_code": 0, "owner_exit_code": 0, "output_finalized": True,
                "owner": {"owned_tree_empty": True, "closure_proof": "waitpid_echild"}}
            native = {"goal": {"status": "unknown"}, "input": experiment.pin(packet),
                **{"loaded_"+label: {"image": experiment.pin(loaded), "maps": experiment.pin(maps)}
                   for label in ("before", "after")}}
            result = {"status": "unknown", "process": {"successful_execution": True,
                "owned_tree_closed": True, "outer_owner_proof_required": False, "command": command},
                "complete_input_custody_unchanged": True, "absolute_cell_deadline_exceeded": False,
                "native": native}
            mutate(result)
            files = {"descriptor.json": b"{}\n", "assessor.stdin": packet,
                "assessor.stdout": experiment.wire(native)+b"\n", "assessor.stderr": b"",
                "assessor.command.json": experiment.wire(command)+b"\n", "RESULT.json": experiment.wire(result)+b"\n"}
            for label in ("before", "after"):
                files["cnf.loaded."+label+".bin"] = loaded
                files["cnf.loaded."+label+".maps"] = maps
            if tamper_stdout:
                files["assessor.stdout"] = b"{}\n"
            for name, raw in files.items():
                (output/name).write_bytes(raw)
            return result
        actual.assess = assess
        return actual

    def test_settled_semantic_unknown_retains_all_original_bytes_and_allows_refusal(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            evidence = Evidence(root/"evidence")
            goal = experiment.OwnedGoal(self.binding(), evidence)
            result = goal.assess(core(), time.monotonic_ns()+10_000_000_000, output=root/"goal")
            self.assertEqual(result["status"], "unknown")
            self.assertFalse(goal.blocked)
            self.assertEqual(len(result["retained_originals"]), 10)
            for name, row in result["retained_originals"].items():
                self.assertEqual((evidence.root/"objects"/row["object_sha256"]).read_bytes(),
                                 (root/"goal"/name).read_bytes())

    def test_original_unsettled_owner_stays_blocked_after_journal_wraps_exception(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            evidence = Evidence(root/"evidence")
            binding = self.binding(lambda result: result["process"].update(
                successful_execution=False, owned_tree_closed=False, outer_owner_proof_required=True))
            goal = experiment.OwnedGoal(binding, evidence)
            ledger = Journal(evidence, "ordinary", "component", experiment.BUDGET)
            deadline = ledger.origin+experiment.BUDGET["wall_ns"]
            with self.assertRaises(CampaignRejected):
                ledger.run("verification", "original goal", lambda: goal.assess(core(), deadline, output=root/"first"))
            self.assertTrue(goal.blocked)
            with self.assertRaises(experiment.ExperimentBlocked):
                goal.assess(core(), deadline, output=root/"second")
            self.assertEqual(binding.calls, 1)
            self.assertFalse((root/"second").exists())
            self.assertEqual(ledger.entries[0]["status"], "failed")
            self.assertEqual(len(goal.attempts[0]["originals"]), 10)

    def test_custody_failure_cannot_become_an_ordinary_unknown_candidate(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            goal = experiment.OwnedGoal(self.binding(lambda result: result.pop("complete_input_custody_unchanged")),
                                       Evidence(root/"evidence"))
            with self.assertRaises(experiment.ExperimentBlocked):
                goal.assess(core(), time.monotonic_ns()+10_000_000_000, output=root/"goal")
            self.assertTrue(goal.blocked)

    def test_changed_original_stream_blocks_even_with_a_success_summary(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            evidence = Evidence(root/"evidence")
            goal = experiment.OwnedGoal(self.binding(tamper_stdout=True), evidence)
            with self.assertRaises(experiment.ExperimentBlocked):
                goal.assess(core(), time.monotonic_ns()+10_000_000_000, output=root/"goal")
            self.assertTrue(goal.blocked)
            self.assertGreater(evidence.byte_size, 0)


class OwnedStreamCommitmentControls(unittest.TestCase):
    @staticmethod
    def parent(changed=None):
        def capture(command, output, label, *, cwd, env, timeout, packet):
            streams = {"stdin": packet, "stdout": b"complete original output", "stderr": b""}
            row = {"exit_code": 0, "owner_exit_code": 0, "output_finalized": True, "timed_out": False,
                "owner": {"owned_tree_empty": True, "closure_proof": "waitpid_echild",
                          "descendants_after_leader_exit": False, "cancelled": False},
                **{name: experiment.pin(raw) for name, raw in streams.items()}}
            if changed == "packet":
                streams["stdin"] = b"another dispatched request"
                row["stdin"] = experiment.pin(streams["stdin"])
            elif changed:
                streams[changed] += b"changed after original owner commitment"
            for name, raw in streams.items():
                (output/(label+"."+name)).write_bytes(raw)
            (output/(label+".command.json")).write_bytes(experiment.wire(row)+b"\n")
        return types.SimpleNamespace(consumer=types.SimpleNamespace(capture_owned=capture), environment={})

    def test_complete_owned_streams_match_original_commitments_and_request(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            value = experiment.owned_capture(self.parent(), ["fixture"], root/"transport", "worker",
                b"actual request", time.monotonic_ns()+10_000_000_000, Evidence(root/"evidence"))
            self.assertTrue(value["complete"])
            self.assertTrue(value["all_original_stream_commitments_match"])
            self.assertEqual(len(value["originals"]), 4)

    def test_any_changed_stream_or_different_actual_request_cannot_close(self):
        for changed in ("stdin", "stdout", "stderr", "packet"):
            with self.subTest(changed=changed), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                evidence = Evidence(root/"evidence")
                value = experiment.owned_capture(self.parent(changed), ["fixture"], root/"transport", "worker",
                    b"actual request", time.monotonic_ns()+10_000_000_000, evidence)
                self.assertFalse(value["complete"])
                self.assertFalse(value["all_original_stream_commitments_match"])
                self.assertEqual(value["error"]["type"], "OriginalStreamBindingMismatch")
                self.assertEqual(len(value["originals"]), 4)
                for row in value["originals"].values():
                    self.assertIn(row["object_sha256"], evidence.inventory)


if __name__ == "__main__":
    unittest.main()
