"""Neutral projection controls: no package, owner, target, or model capability."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import benchmark_hia_kernel_sse2 as runner


def data_state(output, count=3113):
    # Plain data deliberately contains no process receipt or authority object.
    return SimpleNamespace(
        report={
            "cases": [{"key": ["neutral", i], "status": "NOT_ATTEMPTED",
                       "payload": "x" * 128} for i in range(count)],
            "commands": [{"index": i, "status": "neutral", "payload": "c" * 128}
                         for i in range(64)],
            "receipt_archive": [{"index": i, "scope": "neutral data"} for i in range(64)],
            "runtime_observations": [{"index": i, "scope": "neutral data"} for i in range(64)],
            "fixture_scope": "data only; no original owner or package",
        },
        output=Path(output), raw=b"neutral projection request\n",
        _saved_lists={}, _saved_fields={}, _journal_sequence=0,
        _active_case_index=None, _dirty_case_indices=set(),
        _journal_operations=[],
    )


def replay(state):
    report = {key: [] for key in ("cases", "commands", "receipt_archive", "runtime_observations")}
    files = sorted(state.output.glob("projection-*.json"))
    for sequence, path in enumerate(files):
        raw = path.read_bytes()
        value = json.loads(raw)
        if raw != runner.package.wire(value) or value["sequence"] != sequence:
            raise AssertionError("complete canonical ordered projection required")
        if value["request_sha256"] != sha256(state.raw).hexdigest():
            raise AssertionError("same original neutral request required")
        report.update(deepcopy(value["fields"]))
        for key, changes in value["list_changes"].items():
            indices = [row["index"] for row in changes]
            if indices != sorted(set(indices)):
                raise AssertionError("duplicate or reordered list update")
            for row in changes:
                index = row["index"]
                if index == len(report[key]):
                    report[key].append(deepcopy(row["value"]))
                elif 0 <= index < len(report[key]):
                    report[key][index] = deepcopy(row["value"])
                else:
                    raise AssertionError("projection skipped an original row")
    return report


class JournalWorkControl(unittest.TestCase):
    def test_unchanged_history_is_not_reserialized_on_each_append(self):
        with tempfile.TemporaryDirectory() as directory:
            state = data_state(directory)
            runner._Comparison.save(state)
            state._active_case_index = len(state.report["cases"]) - 1
            state.report["cases"][-1]["status"] = "UNKNOWN"
            state.report["commands"][-1]["status"] = "changed neutral tail"
            original = runner.original.canonical
            sizes = []

            def counted(value):
                raw = original(value)
                sizes.append(len(raw))
                return raw

            with mock.patch.object(runner.original, "canonical", side_effect=counted):
                runner._Comparison.save(state)
            self.assertLessEqual(len(sizes), 8,
                "a single current row/tail change must not hash all historical rows")

    def test_declared_updates_replay_every_complete_prefix(self):
        with tempfile.TemporaryDirectory() as directory:
            state = data_state(directory, 12)

            def save():
                runner._Comparison.save(state)
                self.assertEqual(replay(state), state.report)

            save()
            state._active_case_index = 3
            state.report["cases"][3].update(status="UNKNOWN", samples=[])
            save()
            state.report["commands"].append({"index": 64, "status": "neutral pending"})
            save()
            state.report["commands"][-1].update(status="neutral closed", detail={"raw": "complete data"})
            state.report["receipt_archive"].append({"index": 64, "scope": "neutral append"})
            save()
            state.report["cases"][3]["samples"].append({"neutral_value": 7})
            state.report["cases"][3]["status"] = "neutral observed"
            save()
            state._active_case_index = None
            state.report["runtime_observations"].append({"index": 64, "scope": "neutral append"})
            state.report["fixture_scope"] = "neutral final field update"
            save()

    def test_batch_changed_cases_retain_keys_and_all_untouched_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            state = data_state(directory, 9)
            runner._Comparison.save(state)
            original_keys = [deepcopy(row["key"]) for row in state.report["cases"]]
            for index in (1, 4, 7):
                state._dirty_case_indices.add(index)
                state.report["cases"][index].update(status="neutral build failure", attempt=0)
            runner._Comparison.save(state)
            self.assertEqual(replay(state), state.report)
            self.assertEqual([row["key"] for row in state.report["cases"]], original_keys)
            self.assertEqual(len(state.report["cases"]), 9)
            self.assertEqual(state._dirty_case_indices, set())

    def test_final_full_reconciliation_includes_every_historical_value(self):
        with tempfile.TemporaryDirectory() as directory:
            state = data_state(directory, 8)
            runner._Comparison.save(state)
            # Deliberately outside the normal producer mutation contract. The
            # final full scan must still produce the exact complete report.
            for key in ("cases", "commands", "receipt_archive", "runtime_observations"):
                state.report[key][0]["late_neutral_field"] = [1, 2, 3]
            runner._Comparison.save(state, full=True)
            self.assertEqual(replay(state), state.report)
            self.assertTrue(state._journal_operations[-1]["full_reconciliation"])

    def test_original_list_shrink_is_refused_without_advancing_prefix(self):
        with tempfile.TemporaryDirectory() as directory:
            state = data_state(directory, 8)
            runner._Comparison.save(state)
            before = deepcopy(state._saved_lists)
            state.report["receipt_archive"].pop()
            with self.assertRaises(runner.original.CampaignError):
                runner._Comparison.save(state)
            self.assertEqual(state._journal_sequence, 1)
            self.assertEqual(state._saved_lists, before)
            self.assertFalse(state._journal_operations[-1]["complete"])
            self.assertEqual(len(list(state.output.glob("projection-*.json"))), 1)

    def test_failed_write_retains_dirty_rows_and_committed_hashes(self):
        with tempfile.TemporaryDirectory() as directory:
            state = data_state(directory, 8)
            runner._Comparison.save(state)
            before = deepcopy((state._saved_lists, state._saved_fields))
            state._dirty_case_indices.add(1)
            state.report["cases"][1]["status"] = "neutral change"
            with mock.patch.object(runner.original, "_create", side_effect=OSError("neutral writer refusal")):
                with self.assertRaises(OSError):
                    runner._Comparison.save(state)
            self.assertEqual((state._saved_lists, state._saved_fields), before)
            self.assertEqual(state._dirty_case_indices, {1})
            self.assertEqual(state._journal_sequence, 1)
            self.assertFalse(state._journal_operations[-1]["complete"])

    def test_unknown_predispatch_row_does_not_append_a_command(self):
        with tempfile.TemporaryDirectory() as directory:
            state = data_state(directory, 8)
            runner._Comparison.save(state)
            previous = len(state.report["commands"])
            state._active_case_index = 4
            state.report["cases"][4].update(status="UNKNOWN", attempt={"command_index": previous})
            runner._Comparison.save(state)
            runner._Comparison.save(state, full=True)
            actual = replay(state)
            self.assertEqual(actual, state.report)
            self.assertEqual(len(actual["commands"]), previous)
            self.assertEqual(actual["cases"][4]["status"], "UNKNOWN")

    def test_projection_intervals_are_measured_and_not_added_twice(self):
        with tempfile.TemporaryDirectory() as directory:
            state = data_state(directory, 8)
            runner._Comparison.save(state)
            state.report["fixture_scope"] = "neutral second update"
            runner._Comparison.save(state)
            spans = state._journal_operations
            self.assertEqual(len(spans), 2)
            self.assertTrue(all(x["complete"] and x["end_ns"] >= x["start_ns"] for x in spans))
            start, end = spans[0]["start_ns"], spans[-1]["end_ns"]
            report = {"commands": [], "projection_write_operations_before_finalization": deepcopy(spans)}
            costs = runner.known_costs(report, [{"start_ns": start, "end_ns": end}, *spans])
            self.assertEqual(costs["union"]["covered_ns"], end - start)
            self.assertIsNone(costs["complete_economic_cost"])
            self.assertTrue(costs["category_intervals_can_overlap"])
            self.assertEqual(costs["categories"]["projection_serialization_and_io"]["covered_ns"],
                             sum(x["end_ns"] - x["start_ns"] for x in spans))


if __name__ == "__main__":
    unittest.main()
