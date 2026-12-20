"""Source controls and opt-in original-byte replay; no benchmark rerun."""
from copy import deepcopy
from itertools import permutations
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from tools import hia_scalar_stop_qualification as policy
from tools import qualify_hia_scalar_stop as driver


def fixture_summary():
    """Synthetic input-validation fixture; never execution or benefit evidence."""
    return {"schema": policy.SCHEMA + ".history", "status": "original_bytes_verified",
        "archive_sha256": policy.HISTORY_SHA256, "samples_verified": 124,
        "latency_advantage_qualified": False,
        "incumbent": {"artifact_sha256": "a" * 64},
        "candidate": {"artifact_sha256": "b" * 64}}


class CountingFixtureOwner:
    def __init__(self):
        self.actions = []

    def execute_incumbent(self, artifact):
        self.actions.append(("incumbent", artifact))
        return {"fixture_only": True}

    def search_candidate(self):
        self.actions.append(("candidate_search",))
        raise AssertionError("a stopped candidate must not be searched")

    def adopt_candidate(self):
        self.actions.append(("candidate_adoption",))
        raise AssertionError("a stopped candidate must not be adopted")


class Source(unittest.TestCase):
    def test_decision_survives_every_context_order_and_json_roundtrip(self):
        for provided in ((), ("future_use_horizon",), policy.HORIZON_FIELDS):
            context = {key: {"claimed": "unverified fixture"} if key in provided else None
                       for key in policy.HORIZON_FIELDS}
            expected = policy.qualify(fixture_summary(), context)
            for order in permutations(policy.HORIZON_FIELDS):
                reordered = {key: context[key] for key in order}
                for captured in (reordered, policy.strict_json(policy.wire(reordered))):
                    with self.subTest(provided=provided, order=order):
                        self.assertEqual(policy.qualify(fixture_summary(), captured), expected)
                        self.assertEqual(policy.wire(policy.qualify(fixture_summary(), captured)),
                                         policy.wire(expected))

    def test_unknown_horizon_and_costs_stay_null_and_hold(self):
        decision = policy.qualify(fixture_summary())
        self.assertEqual(decision["status"], "HOLD")
        self.assertEqual(set(decision["economic_context"]), set(policy.HORIZON_FIELDS))
        self.assertTrue(all(value is None for value in decision["economic_context"].values()))
        self.assertIn("latency_advantage_not_qualified", decision["reasons"])
        self.assertFalse(decision["economic_benefit_established"])
        self.assertFalse(decision["native_ndu_evaluated"])

    def test_missing_information_cannot_be_filled_with_zero(self):
        for key in policy.HORIZON_FIELDS:
            data = {name: None for name in policy.HORIZON_FIELDS}
            data[key] = 0
            with self.subTest(key=key), self.assertRaises(policy.EvidenceRejected):
                policy.qualify(fixture_summary(), data)

    def test_supplied_context_is_not_authenticated_as_economic_success(self):
        context = {name: {"claimed": "unverified fixture"} for name in policy.HORIZON_FIELDS}
        decision = policy.qualify(fixture_summary(), context)
        self.assertEqual(decision["status"], "HOLD")
        self.assertIn("supplied_economic_context_not_independently_authenticated", decision["reasons"])
        self.assertFalse(decision["candidate_adoption_authorized"])

    def test_positive_or_incomplete_history_cannot_enter_closed_profile(self):
        for key, value in (("latency_advantage_qualified", True), ("samples_verified", 123),
                           ("archive_sha256", "0" * 64), ("status", "declared")):
            data = fixture_summary()
            data[key] = value
            with self.subTest(key=key), self.assertRaises(policy.EvidenceRejected):
                policy.qualify(data)

    def test_stop_is_consumed_before_the_incumbent_owner(self):
        owner = CountingFixtureOwner()
        decision = policy.qualify(fixture_summary())
        result = policy.dispatch_stop(decision, owner)
        self.assertEqual(result, {"fixture_only": True})
        self.assertEqual(owner.actions, [("incumbent", "a" * 64)])
        self.assertFalse(decision["original_macro_campaign_native_gate_modified"])

    def test_no_candidate_authority_reaches_the_owner(self):
        changes = (("candidate_search_authorized", True), ("candidate_adoption_authorized", True),
                   ("next_action", "search"), ("status", "ACCEPT"), ("native_ndu_evaluated", True),
                   ("economic_benefit_established", True))
        for key, value in changes:
            owner = CountingFixtureOwner()
            decision = policy.qualify(fixture_summary())
            decision[key] = value
            with self.subTest(key=key), self.assertRaises(policy.EvidenceRejected):
                policy.dispatch_stop(decision, owner)
            self.assertEqual(owner.actions, [])

    def test_duplicate_and_nonfinite_json_is_rejected(self):
        for raw in (b'{"cost":null,"cost":0}', b'{"cost":NaN}', b'{"cost":Infinity}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                policy.strict_json(raw)

    def test_input_reader_rejects_symlink_hardlink_and_oversize(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "original").write_bytes(b"actual")
            (root / "link").symlink_to(root / "original")
            with self.assertRaises((OSError, policy.EvidenceRejected)):
                policy.read_regular(root / "link")
            with self.assertRaises(policy.EvidenceRejected):
                policy.read_regular(root / "original", 2)
            os.link(root / "original", root / "hardlink")
            with self.assertRaises(policy.EvidenceRejected):
                policy.read_regular(root / "hardlink")

    def test_failed_action_cost_and_receipt_are_retained(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            journal = driver.Journal(root, driver.time.monotonic_ns())
            journal.step("first", "source fixture", lambda: {"fixture": True})
            def fail():
                raise ValueError("retained failure fixture")
            with self.assertRaisesRegex(ValueError, "retained failure"):
                journal.step("second", "source failure fixture", fail)
            self.assertEqual([row["status"] for row in journal.events], ["completed", "failed"])
            self.assertEqual(journal.events[0]["end_offset_ns"], journal.events[1]["start_offset_ns"])
            self.assertEqual(sum(row["wall_ns"] for row in journal.events),
                             journal.cursor - journal.origin)
            retained = policy.strict_json(policy.read_regular(root / journal.events[1]["receipt"]))
            self.assertEqual(retained["error"]["type"], "ValueError")
            self.assertTrue(all(row["wall_ns"] > 0 for row in journal.events))

    def test_spent_original_budget_does_not_dispatch(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            journal = driver.Journal(root, driver.time.monotonic_ns() - driver.BUDGET_NS - 1)
            calls = []
            with self.assertRaisesRegex(policy.EvidenceRejected, "before dispatch"):
                journal.step("expired", "expired source fixture", lambda: calls.append("executed"))
            self.assertEqual(calls, [])
            self.assertEqual(journal.events[0]["status"], "failed")
            self.assertGreater(journal.events[0]["wall_ns"], driver.BUDGET_NS)

    def test_protocol_does_not_relabel_the_old_native_ndu_gate(self):
        contract = driver.contract()
        self.assertEqual(contract["native_ndu_evaluations"], 0)
        self.assertEqual(contract["historical_samples"], 124)
        self.assertEqual(contract["native_calls"], 1024)
        self.assertFalse(contract["real_user_demand_qualified"])
        self.assertFalse(contract["historical_latency_experiment_repeated"])
        self.assertFalse(contract["candidate_search_allowed"])
        self.assertFalse(contract["candidate_adoption_allowed"])


class ActualEvidence(unittest.TestCase):
    """Requires the original archive; missing bytes are a failure, never a skip."""
    @classmethod
    def setUpClass(cls):
        path = os.environ.get("HEPTA_HIA_SCALAR_STOP_HISTORY")
        if not path:
            raise RuntimeError("HEPTA_HIA_SCALAR_STOP_HISTORY must name the original pinned archive")
        cls.raw = policy.read_regular(path)
        cls.members = policy.archive_members(cls.raw)

    def validate(self, change=None):
        members = dict(self.members)
        if change:
            change(members)
        return policy.validate_members(members)

    def change_json(self, members, path, change):
        value = policy.strict_json(members[path])
        change(value)
        members[path] = policy.wire(value) + b"\n"

    def test_all_124_original_samples_are_checked(self):
        history = self.validate()
        self.assertEqual(history["samples_verified"], 124)
        self.assertEqual(history["rounds_verified"], 31)
        self.assertEqual(history["paired_v3_over_v2_median"], 1.0000706032197892)
        self.assertFalse(history["observed_latency_improvement"])
        self.assertEqual(policy.qualify(history)["status"], "HOLD")
        self.assertIsNone(policy.qualify(history)["economic_context"]["complete_agent_costs"])
        self.assertEqual(history["historical_outer_wall_ns"], 3234243678)
        self.assertFalse(history["historical_cost_is_new_spend"])

    def test_missing_sample_is_not_a_smaller_denominator(self):
        with self.assertRaisesRegex(ValueError, "missing original member"):
            self.validate(lambda rows: rows.pop("timing-r1/child/sample-0000.json"))

    def test_changed_sample_pointer_is_rejected(self):
        def change(rows):
            self.change_json(rows, "timing-r1/child/sample-0000.json",
                             lambda row: row.update(entry_address=row["entry_address"] + 1))
        with self.assertRaises(ValueError):
            self.validate(change)

    def test_changed_after_mapping_is_rejected(self):
        def change(rows):
            self.change_json(rows, "timing-r1/child/sample-0000.json",
                lambda row: row["post_binding"].update(loaded_executable_sha256="0" * 64))
        with self.assertRaises(ValueError):
            self.validate(change)

    def test_changed_original_object_is_rejected(self):
        def change(rows):
            path = "timing-r1/arms/hia_leaf_v2/object.o"
            rows[path] = rows[path][:-1] + bytes([rows[path][-1] ^ 1])
        with self.assertRaises(ValueError):
            self.validate(change)

    def test_proof_query_bytes_are_not_just_declared_hashes(self):
        def change(rows):
            path = "timing-r1/child/hia_leaf_v2.queries/00-caller_contract_nonvacuous.smt2"
            rows[path] += b" "
        with self.assertRaises(ValueError):
            self.validate(change)

    def test_v3_proof_cannot_use_legacy_policy(self):
        def change(rows):
            self.change_json(rows, "timing-r1/child/hia_leaf_v3.proof.json",
                             lambda row: row["subject"].update(scalar_instruction_profile=driver.POLICY))
        with self.assertRaises(ValueError):
            self.validate(change)

    def test_full_rax_obligations_are_not_replaced_by_u8_checks(self):
        def change(rows):
            self.change_json(rows, "timing-r1/child/hia_leaf_v2.preparation.json",
                             lambda row: row.update(correctness_cases=256))
        with self.assertRaises(ValueError):
            self.validate(change)

    def test_original_result_cannot_drop_or_reprice_attempts(self):
        def change(rows):
            self.change_json(rows, "timing-r1/RESULT.json",
                             lambda row: row.update(build_attempts=[], total_observed_wall_ns=0))
        with self.assertRaises(ValueError):
            self.validate(change)

    def test_altered_whole_archive_is_not_accepted(self):
        with self.assertRaises(policy.EvidenceRejected):
            policy.archive_members(self.raw[:-1] + bytes([self.raw[-1] ^ 1]))


class ActualConsumption(unittest.TestCase):
    """Read-only replay of an actual new run; mutated copies are negative fixtures."""
    @classmethod
    def setUpClass(cls):
        value = os.environ.get("HEPTA_HIA_SCALAR_STOP_CONSUMPTION")
        if not value:
            raise RuntimeError("HEPTA_HIA_SCALAR_STOP_CONSUMPTION must name a real completed run")
        cls.original = Path(value)
        cls.verdict = driver.verify(cls.original)

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.bundle = Path(self.temporary.name) / "bundle"
        shutil.copytree(self.original, self.bundle, symlinks=True)

    def read_json(self, name):
        return policy.strict_json(policy.read_regular(self.bundle / name))

    def write_json(self, name, value):
        (self.bundle / name).write_bytes(policy.wire(value) + b"\n")

    def reindex(self):
        index = self.read_json("EVIDENCE_INDEX.json")
        index["files"] = [{"path": str(path.relative_to(self.bundle)),
            "bytes": len(raw), "sha256": policy.digest(raw)}
            for path in sorted(self.bundle.rglob("*"))
            if path.is_file() and path.name != "EVIDENCE_INDEX.json"
            for raw in (policy.read_regular(path),)]
        self.write_json("EVIDENCE_INDEX.json", index)

    def link_receipt(self, number, receipt):
        events = self.read_json("EVENTS.json")
        name = events[number]["receipt"]
        self.write_json(name, receipt)
        events[number]["receipt_sha256"] = policy.digest(policy.read_regular(self.bundle / name))
        self.write_json(f"events/{number:02d}.json", events[number])
        self.write_json("EVENTS.json", events)
        result = self.read_json("RESULT.json")
        result["events"] = events
        self.write_json("RESULT.json", result)

    def change_report(self, change):
        report = self.read_json("incumbent/INCUMBENT.json")
        change(report)
        self.write_json("incumbent/INCUMBENT.json", report)
        pin = policy.digest(policy.read_regular(self.bundle / "incumbent/INCUMBENT.json"))
        self.write_json("transport/stdout.raw", {"status": "completed", "report_sha256": pin})
        process = self.read_json("transport/PROCESS.json")
        raw = policy.read_regular(self.bundle / "transport/stdout.raw")
        process["files"]["stdout.raw"].update(bytes=len(raw), sha256=policy.digest(raw))
        self.write_json("transport/PROCESS.json", process)
        receipt = self.read_json("receipts/02-incumbent.json")
        receipt.update(process=process, report_sha256=pin)
        self.link_receipt(2, receipt)

    def reject(self):
        self.reindex()
        with self.assertRaises((ValueError, OSError, KeyError)):
            driver.verify(self.bundle)

    def test_actual_run_replays_with_hold_and_no_candidate_actions(self):
        self.assertEqual(self.verdict["policy_status"], "HOLD")
        self.assertEqual(self.verdict["fresh_incumbent_full_rax_observations"], 1024)
        self.assertEqual(self.verdict["historical_samples_verified"], 124)
        self.assertFalse(self.verdict["candidate_search_performed"])
        self.assertFalse(self.verdict["candidate_adoption_performed"])
        self.assertFalse(self.verdict["economic_benefit_established"])
        self.assertTrue(self.verdict["current_cost_intervals_reconciled"])

    def test_unknown_full_cost_cannot_be_replaced_with_zero(self):
        result = self.read_json("RESULT.json")
        result["complete_agent_costs"] = 0
        self.write_json("RESULT.json", result)
        self.reject()

    def test_historical_spend_cannot_be_charged_again(self):
        result = self.read_json("RESULT.json")
        result["historical_costs_are_not_current_spend"] = False
        self.write_json("RESULT.json", result)
        self.reject()

    def test_rehashed_candidate_state_change_is_rejected(self):
        state = self.read_json("state/slot.json")
        state.update(generation=1, candidate_adoption_count=1)
        self.write_json("state/slot.json", state)
        self.reject()

    def test_rehashed_outer_cost_cannot_drop_observed_time(self):
        events = self.read_json("EVENTS.json")
        events[2]["wall_ns"] -= 1
        self.write_json("events/02.json", events[2])
        self.write_json("EVENTS.json", events)
        result = self.read_json("RESULT.json")
        result["events"] = events
        self.write_json("RESULT.json", result)
        self.reject()

    def test_rehashed_full_rax_mismatch_cannot_hide_in_equal_u8(self):
        self.change_report(lambda row: row["observations"][0].update(full_rax="257"))
        self.reject()

    def test_rehashed_reduced_input_denominator_is_rejected(self):
        self.change_report(lambda row: row.update(observations=row["observations"][:256],
                                                 full_rax_calls=256))
        self.reject()

    def test_rehashed_historical_proof_authority_is_rejected(self):
        self.change_report(lambda row: row.update(historical_proof_used_as_authority=True))
        self.reject()

    def test_rehashed_same_pointer_claim_failure_is_rejected(self):
        self.change_report(lambda row: row.update(same_function_pointer=False))
        self.reject()

    def test_original_fresh_query_bytes_are_required(self):
        name = self.read_json("incumbent/PROOF.json")["obligations"][0]["query_file"]
        path = self.bundle / "incumbent/queries" / name
        path.write_bytes(policy.read_regular(path) + b"\n; negative replay fixture\n")
        self.reject()

    def test_rehashed_cleanup_uncertainty_is_rejected(self):
        process = self.read_json("transport/PROCESS.json")
        process["cleanup_confirmed"] = False
        self.write_json("transport/PROCESS.json", process)
        receipt = self.read_json("receipts/02-incumbent.json")
        receipt["process"] = process
        self.link_receipt(2, receipt)
        self.reject()


if __name__ == "__main__":
    unittest.main()
