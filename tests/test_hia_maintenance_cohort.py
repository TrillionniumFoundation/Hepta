"""Original cohort evidence controls; no task, provider or MCP is executed.

The cell paths below deliberately fail in an explicit backend fixture before
discovery. They verify that even failed/unknown cells keep their registered
phase and original owner interval, not that a real cell has qualified.
"""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import hia_maintenance_cell as cell
from tools.hia_maintenance_evidence import CellJournal, Evidence, read_regular
from tests.test_hia_maintenance_cell import task


class CohortControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-maintenance-cohort-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        self.now = 100
        self.sequence = 0

    def journal(self, **changes):
        self.sequence += 1
        evidence = Evidence(self.root / ("evidence-" + str(self.sequence)))
        options = dict(cell_id="cell.fixture", arm="ordinary", task_id="task.fixture",
            budget={"wall_ns": 180_000_000_000, "model_tokens": 32768},
            origin_ns=50, deadline_ns=180_000_000_050, boot_id=self.boot,
            clock=lambda: self.now)
        options.update(changes)
        return CellJournal(evidence, **options), evidence

    def assert_origin_and_result(self, journal, evidence, expected):
        path = evidence.root / "CELL-ORIGIN.json"
        original_raw = read_regular(path, mode=0o400)
        original_stat = path.stat()
        original = json.loads(original_raw)
        self.assertEqual(original["cohort"], expected)
        self.assertEqual(original["origin_ns"], 50)
        self.assertEqual(original["deadline_ns"], 180_000_000_050)
        journal.run("verification", "explicit fixture only", lambda: {"fixture": True})
        self.now += 7
        journal.close()
        result = journal.result()
        self.assertEqual(result["cohort"], expected)
        self.assertEqual(result["scope"], original["scope"])
        self.assertEqual(result["original_deadline_ns"], original["deadline_ns"])
        self.assertEqual(read_regular(path, mode=0o400), original_raw)
        self.assertEqual(path.stat(), original_stat)
        with self.assertRaises(FileExistsError):
            evidence.named("CELL-ORIGIN.json", {**original, "cohort": "different"})
        self.assertEqual(read_regular(path, mode=0o400), original_raw)

    def test_learner_default_is_heldout_in_original_and_terminal_bytes(self):
        journal, evidence = self.journal()
        self.assert_origin_and_result(journal, evidence, "heldout")
        self.assertEqual(journal.budget, {"wall_ns": 180_000_000_000, "model_tokens": 32768})

    def test_two_explicit_learner_cohorts_keep_identical_original_budget(self):
        for cohort in ("calibration", "heldout"):
            with self.subTest(cohort=cohort):
                journal, evidence = self.journal(cohort=cohort)
                self.assert_origin_and_result(journal, evidence, cohort)
                self.assertEqual(journal.budget, {"wall_ns": 180_000_000_000, "model_tokens": 32768})

    def test_independent_audit_default_and_explicit_none_have_no_cohort(self):
        for extra in ({}, {"cohort": None}):
            with self.subTest(extra=extra):
                journal, evidence = self.journal(scope="independent_audit", arm=None,
                    budget={"wall_ns": 180_000_000_000, "model_tokens": 0}, **extra)
                self.assert_origin_and_result(journal, evidence, None)
                self.assertEqual(journal.costs()["remaining_tokens"], 0)

    def test_learner_rejects_missing_unknown_and_coercible_cohorts_before_origin(self):
        class StringSubclass(str):
            pass
        for cohort in (None, True, False, 0, 1, [], {}, "", "audit", "Heldout", StringSubclass("heldout")):
            with self.subTest(cohort=repr(cohort)), self.assertRaisesRegex(ValueError, "cohort"):
                self.journal(cohort=cohort)
        self.assertFalse(any(self.root.glob("*/CELL-ORIGIN.json")))

    def test_audit_rejects_both_learner_labels_and_typed_substitutes(self):
        for cohort in ("calibration", "heldout", "independent_audit", False, 0, [], {}):
            with self.subTest(cohort=repr(cohort)), self.assertRaisesRegex(ValueError, "cohort"):
                self.journal(scope="independent_audit", arm=None, cohort=cohort,
                    budget={"wall_ns": 180_000_000_000, "model_tokens": 0})
        self.assertFalse(any(self.root.glob("*/CELL-ORIGIN.json")))

    def cell_refusal(self, *, overrides=None, error=None):
        self.sequence += 1
        output = self.root / ("cell-" + str(self.sequence))
        origin = time.monotonic_ns()
        owner = {"origin_ns": origin, "deadline_ns": origin + 180_000_000_000,
                 "boot_id": self.boot}
        provider = SimpleNamespace(invoke=lambda *args, **kwargs: self.fail("fixture must never invoke a provider"))
        options = dict(public=task(), cell_id="cell.fixture", arm="ordinary",
            owner_interval=owner, admission=SimpleNamespace(), provider=provider,
            output=output, grammar="fixture only")
        options.update(overrides or {})
        with patch.object(cell, "MCPBackend", side_effect=error or ValueError("explicit fixture admission refusal")) as backend:
            result = cell.run_cell(**options)
        self.assertEqual(backend.call_count, 1)
        original = json.loads(read_regular(output / "CELL-ORIGIN.json", mode=0o400))
        terminal = json.loads(read_regular(output / "CELL-RESULT.json", mode=0o400))
        self.assertEqual(terminal, result)
        self.assertEqual(original["origin_ns"], owner["origin_ns"])
        self.assertEqual(original["deadline_ns"], owner["deadline_ns"])
        self.assertEqual(result["costs"]["original_deadline_ns"], owner["deadline_ns"])
        self.assertFalse(result["whole_study_qualified"])
        self.assertFalse(result["evidence_authenticated"])
        return original, result

    def test_cell_default_preserves_heldout_phase_on_known_failure(self):
        original, result = self.cell_refusal()
        self.assertEqual(result["status"], "failed")
        self.assertEqual((original["cohort"], result["phase"], result["costs"]["cohort"]),
                         ("heldout", "heldout", "heldout"))

    def test_cell_explicit_phase_survives_both_known_and_unknown_refusals(self):
        for phase in ("calibration", "heldout"):
            for error, status in ((ValueError("fixture known refusal"), "failed"),
                                  (cell.PendingOutcome("fixture original request unknown"), "unknown")):
                with self.subTest(phase=phase, status=status):
                    original, result = self.cell_refusal(overrides={"phase": phase}, error=error)
                    self.assertEqual(result["status"], status)
                    self.assertEqual((original["cohort"], result["phase"], result["costs"]["cohort"]),
                                     (phase, phase, phase))

    def test_invalid_cell_phase_refused_before_evidence_backend_or_provider(self):
        for number, phase in enumerate((None, True, False, 0, 1, [], {}, "", "audit", "Heldout")):
            output = self.root / ("invalid-" + str(number))
            with patch.object(cell, "MCPBackend") as backend:
                with self.subTest(phase=repr(phase)), self.assertRaisesRegex(ValueError, "learner phase"):
                    cell.run_cell(public=task(), cell_id="cell.fixture", arm="ordinary",
                        owner_interval={}, admission=None, provider=None, output=output,
                        grammar="fixture only", phase=phase)
                backend.assert_not_called()
            self.assertFalse(output.exists())

    def test_calibration_cannot_consume_other_task_feedback(self):
        output = self.root / "calibration-with-feedback"
        public = task()
        original_public = deepcopy(public)
        with patch.object(cell, "MCPBackend") as backend:
            with self.assertRaisesRegex(ValueError, "cannot receive earlier task feedback"):
                cell.run_cell(public=public, cell_id="cell.fixture", arm="ordinary", phase="calibration",
                    owner_interval={}, admission=None, provider=None, output=output,
                    grammar="fixture only", calibration=({"fixture_prior_result": True},))
            backend.assert_not_called()
        self.assertFalse(output.exists())
        self.assertEqual(public, original_public)


if __name__ == "__main__":
    unittest.main()
