"""Neutral projection controls: no package, owner, target, or model capability."""
from copy import deepcopy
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


if __name__ == "__main__":
    unittest.main()
