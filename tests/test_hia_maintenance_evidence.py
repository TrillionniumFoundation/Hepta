"""Evidence custody and original-interval controls, not a model/native study."""
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools.hia_maintenance_evidence import CellJournal, Evidence, read_regular


class Clock:
    def __init__(self):
        self.value = 100

    def __call__(self):
        return self.value


class MaintenanceEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-maintenance-evidence-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.evidence = Evidence(self.root / "evidence")
        self.clock = Clock()
        self.boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()

    def journal(self, **overrides):
        options = dict(cell_id="cell.original", arm="ordinary", task_id="task.original",
                       budget={"wall_ns": 180_000_000_000, "model_tokens": 32768},
                       origin_ns=50, deadline_ns=180_000_000_050, boot_id=self.boot, clock=self.clock)
        options.update(overrides)
        return CellJournal(self.evidence, **options)

    def test_complete_immutable_raw_objects_are_read_back_and_deduplicated(self):
        raw = bytes(range(256)) * 3
        key = self.evidence.put(raw, binary=True)
        self.assertEqual(key, sha256(raw).hexdigest())
        self.assertEqual(self.evidence.get(key), raw)
        self.assertEqual(self.evidence.put(raw, binary=True), key)
        self.assertEqual(len(self.evidence.inventory), 1)
        self.assertEqual((self.evidence.root / "objects" / key).stat().st_mode & 0o777, 0o400)

    def test_changed_content_cannot_reuse_a_published_digest(self):
        key = self.evidence.put(b"original", binary=True)
        path = self.evidence.root / "objects" / key
        path.chmod(0o600)
        path.write_bytes(b"changed!")
        path.chmod(0o400)
        with self.assertRaisesRegex(ValueError, "digest differs"):
            self.evidence.get(key)
        with self.assertRaisesRegex(ValueError, "object changed"):
            self.evidence.put(b"original", binary=True)

    def test_symbolic_link_and_hard_link_are_not_complete_owned_evidence(self):
        original = self.root / "original"
        original.write_bytes(b"data")
        symlink = self.root / "symbolic"
        symlink.symlink_to(original)
        with self.assertRaises(OSError):
            read_regular(symlink)
        hardlink = self.root / "hard"
        os.link(original, hardlink)
        with self.assertRaisesRegex(ValueError, "ordinary owned"):
            read_regular(hardlink)

    def test_parent_redirection_is_refused_before_any_object_publication(self):
        parent = self.root / "redirected"
        parent.symlink_to(self.evidence.root, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "physical evidence destination"):
            Evidence(parent / "child")

    def test_named_results_are_immutable_and_cannot_escape_the_bundle(self):
        self.evidence.named("RESULT.json", {"passed": False})
        with self.assertRaises(FileExistsError):
            self.evidence.named("RESULT.json", {"passed": True})
        with self.assertRaisesRegex(ValueError, "simple immutable"):
            self.evidence.named("../outside.json", {})

    def test_supervisor_origin_is_preserved_instead_of_renewed_at_child_start(self):
        journal = self.journal()
        origin = json.loads((self.evidence.root / "CELL-ORIGIN.json").read_bytes())
        self.assertEqual(origin["origin_ns"], 50)
        self.assertEqual(journal.costs()["observed_wall_ns"], 50)
        self.assertEqual(journal.costs()["remaining_wall_ns"], 179_999_999_950)
        with self.assertRaisesRegex(ValueError, "not terminal"):
            journal.result()

    def test_exact_budget_types_and_original_interval_are_required(self):
        for overrides in (
                {"budget": {"wall_ns": 180_000_000_000.0, "model_tokens": 32768}},
                {"budget": {"wall_ns": 180_000_000_000, "model_tokens": True}},
                {"origin_ns": True}, {"origin_ns": 101},
                {"deadline_ns": 180_000_000_051}, {"deadline_ns": 99}):
            with self.subTest(overrides=overrides), self.assertRaises(ValueError):
                self.journal(**overrides)

    def test_another_boot_cannot_resume_the_original_monotonic_budget(self):
        with self.assertRaisesRegex(ValueError, "boot differs"):
            self.journal(boot_id="another-boot")

    def test_independent_audit_has_no_arm_or_model_allowance(self):
        journal = self.journal(arm=None, scope="independent_audit",
                               budget={"wall_ns": 180_000_000_000, "model_tokens": 0})
        self.assertIsNone(journal.arm)
        self.assertEqual(journal.costs()["remaining_tokens"], 0)
        journal.run("verification", "independent exact-byte check", lambda: {"checked": True})
        journal.close()
        self.assertEqual(journal.result()["scope"], "independent_audit")
        self.assertTrue(journal.result()["child_measurement_within_original_budget"])

    def test_audit_cannot_borrow_a_learner_arm_tokens_or_another_provider_attempt(self):
        for change in ({"arm": "ordinary"},
                       {"budget": {"wall_ns": 180_000_000_000, "model_tokens": 32768}},
                       {"scope": "unknown"}):
            options = {"arm": None, "scope": "independent_audit",
                       "budget": {"wall_ns": 180_000_000_000, "model_tokens": 0}}
            options.update(change)
            with self.assertRaises(ValueError): self.journal(**options)
        journal = self.journal(arm=None, scope="independent_audit",
                               budget={"wall_ns": 180_000_000_000, "model_tokens": 0})
        invoked = []
        for model in (False, True):
            with self.assertRaisesRegex(ValueError, "cannot invoke"):
                journal.run("model", "forbidden private-feedback turn", lambda: invoked.append(True), model=model)
        self.assertEqual(invoked, [])
        self.assertIsNone(journal.pending)

    def test_audit_setup_never_renews_original_180_second_owner_interval(self):
        with self.assertRaisesRegex(ValueError, "original supervisor interval"):
            self.journal(arm=None, scope="independent_audit",
                         budget={"wall_ns": 180_000_000_000, "model_tokens": 0},
                         deadline_ns=180_000_000_100)

    def test_one_contiguous_interval_charges_overhead_once(self):
        journal = self.journal()
        def first():
            self.clock.value = 150
            return {"nested_wall_ns": 1000}
        journal.run("setup", "first original operation", first)
        self.clock.value = 190  # receipt/observer overhead belongs to next interval
        def second():
            self.clock.value = 230
            return "done"
        journal.run("verification", "second original operation", second)
        self.clock.value = 260
        journal.close()
        result = journal.result()
        self.assertEqual([row["wall_ns"] for row in result["entries"]], [100, 80, 30])
        self.assertEqual(result["measured_wall_ns"], 210)
        self.assertTrue(result["full_supervisor_lifetime_still_required"])

    def test_unknown_model_failure_keeps_usage_unknown_and_blocks_another_turn(self):
        journal = self.journal()
        def failed():
            self.clock.value = 200
            raise RuntimeError("original response lost")
        with self.assertRaisesRegex(RuntimeError, "original response lost"):
            journal.run("model", "original attempt", failed, model=True)
        self.assertIsNone(journal.costs()["remaining_tokens"])
        self.assertFalse(journal.costs()["model_usage_complete"])
        invoked = []
        with self.assertRaisesRegex(ValueError, "unknown or exhausted"):
            journal.run("model", "forbidden replacement", lambda: invoked.append(True), model=True)
        self.assertEqual(invoked, [])
        journal.close()
        self.assertIsNone(journal.result()["entries"][0]["model_tokens"])
        self.assertFalse(journal.result()["child_measurement_within_original_budget"])

    def test_known_rejected_model_content_keeps_its_complete_charge(self):
        journal = self.journal()
        receipt = {"charged_model_tokens": 321, "provider_process_and_usage_settled": True,
                   "usage": {"input_tokens": 300, "output_tokens": 21, "cached_input_tokens": 50,
                             "cache_write_input_tokens": 40, "reasoning_output_tokens": 5},
                   "status": "failed", "recoverable_content_rejection": True}
        journal.run("model", "known content rejection", lambda: receipt, model=True)
        self.assertEqual(journal.entries[0]["status"], "rejected")
        self.assertEqual(journal.costs()["observed_known_model_tokens"], 321)
        self.assertEqual(journal.costs()["remaining_tokens"], 32768 - 321)

    def test_missing_usage_is_not_silently_charged_zero(self):
        journal = self.journal()
        journal.run("model", "missing usage", lambda: {"status": "failed"}, model=True)
        self.assertIsNone(journal.entries[0]["model_tokens"])
        self.assertEqual(journal.entries[0]["status"], "unknown")

    def test_attempted_default_zero_stream_keeps_original_usage_and_blocks_next_model(self):
        from tools.hia_maintenance_provider import parse_stream
        from tests.test_hia_maintenance_v3 import stream
        usage = {"input_tokens": 0, "output_tokens": 0, "cached_input_tokens": 0,
                 "cache_write_input_tokens": 0, "reasoning_output_tokens": 0}
        parsed = parse_stream(stream({"assembly": None, "reason": "unit fixture"}, usage=usage))
        journal = self.journal()
        receipt = {**parsed, "status": "failed", "provider_process_and_usage_settled": False}
        journal.run("model", "original zero-default usage", lambda: receipt, model=True)
        self.assertIsNone(journal.entries[0]["model_tokens"])
        self.assertEqual(journal.entries[0]["status"], "unknown")
        event = json.loads(self.evidence.get(journal.entries[0]["receipt_sha256"]))
        self.assertEqual(event["output"]["usage"], usage)
        self.assertFalse(journal.costs()["model_usage_complete"])
        self.assertIsNone(journal.costs()["remaining_tokens"])
        invoked = []
        with self.assertRaisesRegex(ValueError, "unknown or exhausted"):
            journal.run("model", "forbidden replacement", lambda: invoked.append(True), model=True)
        self.assertEqual(invoked, [])

    def test_known_inclusive_usage_does_not_close_an_unsettled_provider(self):
        journal = self.journal()
        usage = {"input_tokens": 100, "cached_input_tokens": 40, "cache_write_input_tokens": 60,
                 "output_tokens": 10, "reasoning_output_tokens": 5}
        receipt = {"status": "unknown", "charged_model_tokens": 110, "usage": usage,
                   "provider_process_and_usage_settled": False}
        journal.run("model", "unsettled original process with reported usage", lambda: receipt, model=True)
        self.assertEqual(journal.costs()["observed_known_model_tokens"], 110)
        self.assertFalse(journal.costs()["model_usage_complete"])
        self.assertIsNone(journal.costs()["remaining_tokens"])
        invoked = []
        with self.assertRaisesRegex(ValueError, "unknown or exhausted"):
            journal.run("model", "replacement is forbidden", lambda: invoked.append(True), model=True)
        self.assertEqual(invoked, [])

    def test_declared_charge_cannot_replace_original_inclusive_counters(self):
        journal = self.journal()
        receipt = {"status": "completed", "charged_model_tokens": 175,
            "usage": {"input_tokens": 100, "cached_input_tokens": 40, "cache_write_input_tokens": 60,
                      "output_tokens": 10, "reasoning_output_tokens": 5},
            "provider_process_and_usage_settled": True}
        with self.assertRaisesRegex(ValueError, "inclusive input and output totals"):
            journal.run("model", "original mismatched charge", lambda: receipt, model=True)
        self.assertIsNone(journal.entries[0]["model_tokens"])
        self.assertFalse(journal.costs()["model_usage_complete"])
        self.assertIsNone(journal.costs()["remaining_tokens"])
        self.assertFalse(journal.costs()["model_usage_complete"])

    def test_cleanup_flag_cannot_authorize_a_new_model_or_business_phase(self):
        journal = self.journal()
        self.clock.value = journal.deadline_ns + 1
        invoked = []
        with self.assertRaisesRegex(ValueError, "phase flags"):
            journal.run("model", "forbidden extension", lambda: invoked.append(True), cleanup=True)
        with self.assertRaisesRegex(ValueError, "deadline expired"):
            journal.run("adoption", "late adoption", lambda: invoked.append(True))
        self.assertEqual(invoked, [])
        journal.close()
        self.assertFalse(journal.result()["child_measurement_within_original_budget"])

    def test_regressed_endpoint_leaves_original_intent_pending(self):
        journal = self.journal()
        def regression():
            self.clock.value = 99
        with self.assertRaisesRegex(ValueError, "endpoint regressed"):
            journal.run("setup", "regressed clock", regression)
        self.assertIsNotNone(journal.pending)
        self.assertEqual(journal.entries, [])
        self.clock.value = 200
        with self.assertRaisesRegex(ValueError, "one original complete phase"):
            journal.run("setup", "replacement is forbidden", lambda: None)

    def test_failed_receipt_publication_does_not_clear_the_original_intent(self):
        journal = self.journal()
        original = self.evidence.named
        def publish(name, value):
            if name.endswith(".result.json"):
                raise OSError("controlled fsync/publication failure")
            return original(name, value)
        with patch.object(self.evidence, "named", side_effect=publish):
            with self.assertRaises(OSError):
                journal.run("verification", "original validation", lambda: {"result": "known"})
        self.assertIsNotNone(journal.pending)
        self.assertEqual(journal.entries, [])
        with self.assertRaises(ValueError):
            journal.run("verification", "replacement", lambda: None)


if __name__ == "__main__":
    unittest.main()
