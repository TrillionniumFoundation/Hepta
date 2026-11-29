"""Complete-byte and physical-source controls for metadata observer history."""
from hashlib import sha256
from pathlib import Path
import os
import tempfile
import unittest
from tests import hia_bootstrap_observer_recovery_history as history

ROOT = Path(__file__).resolve().parents[1]


class ObserverRecoveryHistoryTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-observer-recovery-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.names = (history.SELF, history.OBSERVER, history.FIXTURE,
                      history.prior.SELF, history.prior.FIXTURE)
        self.sources = {name: (ROOT / name).read_bytes() for name in self.names}
        self.restore()

    def restore(self):
        for name, raw in self.sources.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)

    def test_complete_prior_replay_preserves_actual_current_observer(self):
        with history.observer_source_view(self.root) as view:
            self.assertEqual(history.pin((view / history.OBSERVER).read_bytes()),
                             history.prior.PRIOR_PIN)
            self.assertEqual((self.root / history.OBSERVER).read_bytes(),
                             self.sources[history.OBSERVER])
        intermediate = history._restore(
            self.sources[history.OBSERVER], self.sources[history.FIXTURE])
        self.assertEqual(history.pin(intermediate), history.prior.CURRENT_PIN)
        self.assertEqual(history.pin(history.prior._prior(
            intermediate, self.sources[history.prior.FIXTURE])), history.prior.PRIOR_PIN)

    def test_every_physical_input_is_required_complete_and_unchanged(self):
        for name in self.names:
            path = self.root / name
            for missing in (False, True):
                with self.subTest(path=name, missing=missing):
                    path.unlink() if missing else path.write_bytes(self.sources[name] + b"\n")
                    try:
                        with self.assertRaises((OSError, ValueError)):
                            with history.observer_source_view(self.root):
                                pass
                    finally:
                        self.restore()

    def test_terminal_bytes_mode_and_same_bytes_inode_changes_are_rejected(self):
        for name in self.names:
            path = self.root / name
            for change in ("bytes", "mode", "inode"):
                with self.subTest(path=name, change=change):
                    try:
                        with self.assertRaises(ValueError):
                            with history.observer_source_view(self.root):
                                if change == "bytes":
                                    path.write_bytes(self.sources[name] + b"\n")
                                elif change == "mode":
                                    path.chmod(0o600)
                                else:
                                    replacement = self.root / "replacement"
                                    replacement.write_bytes(self.sources[name])
                                    os.replace(replacement, path)
                    finally:
                        self.restore()

    def test_fixed_predecessor_domain_still_uses_its_original_relation(self):
        intermediate = history._restore(
            self.sources[history.OBSERVER], self.sources[history.FIXTURE])
        (self.root / history.OBSERVER).write_bytes(intermediate)
        with history.observer_source_view(self.root) as view:
            self.assertEqual(history.pin((view / history.OBSERVER).read_bytes()),
                             history.prior.PRIOR_PIN)

    def test_historical_view_mutation_is_not_a_current_source_claim(self):
        with self.assertRaises(ValueError):
            with history.observer_source_view(self.root) as view:
                path = view / history.OBSERVER
                path.write_bytes(path.read_bytes() + b"\n")


class ObserverAdmissionLifetimeTests(unittest.TestCase):
    def test_actual_basis_consumption_closes_after_metadata_release_and_keeps_pins(self):
        import subprocess
        import sys
        program = r"""
from contextlib import ExitStack
import gc
import json
from pathlib import Path
import subprocess
import sys
import weakref
from unittest.mock import patch
root = Path(sys.argv[1])
work = Path(sys.argv[2])
sys.path.insert(0, str(root))
from tests import hia_service_bootstrap_observer as observer
from tests import hia_service_bootstrap_oracle as oracle
from tests import hia_service_bootstrap_support as support
cases, frozen = oracle.cases()
inputs = work / "inputs.json"
inputs.write_bytes(oracle.canonical({"cases": cases}) + b"\n")
original = work / "original"
command = [sys.executable, "-I", "-B", str(root / "tests/hia_service_bootstrap_observer.py"),
           "--lane", "original", "--inputs", str(inputs), "--output", str(original)]
completed = subprocess.run(command, cwd=root, capture_output=True, timeout=30)
if completed.returncode:
    raise RuntimeError(completed.stderr.decode())
raw_report = (original / "report.json").read_bytes()
original_report = json.loads(raw_report)
if original_report["count"] != 232 or original_report["status"] != "CHECKPOINT_ORIGINAL_COMPLETE":
    raise AssertionError("the actual original basis did not complete")
pins = original_report["files"]
trace_path = original / "raw-tracebacks.jsonl"
trace_raw = trace_path.read_bytes()
real_backend = observer.UnselectedBackend
class Metadata(dict):
    pass
records = []
for mode in ("complete", "wrong_consumed_pin", "late_original_change"):
    references = []
    def admit(*args):
        authority = Metadata(ordered_ids=[case["id"] for case in cases])
        files = {name: dict(pin) for name, pin in pins.items()}
        if mode == "wrong_consumed_pin":
            files["observations.jsonl"]["sha256"] = "0" * 64
        report = Metadata(files=files)
        references.extend((weakref.ref(authority), weakref.ref(report)))
        return authority, [], (original, report)
    def backend(*args, **kwargs):
        if any(reference() is not None for reference in references):
            raise AssertionError("parsed authority or report survived into candidate construction")
        if mode == "late_original_change":
            trace_path.write_bytes(trace_raw + b"\n")
        return real_backend(*args, **kwargs)
    output = work / mode
    start_streams = len(observer._OPEN_STREAMS)
    previous_hook = sys.unraisablehook
    try:
        with patch.object(observer, "admit_originals", new=admit), \
             patch.object(observer, "UnselectedBackend", new=backend):
            if mode == "complete":
                result = observer.run("unselected", inputs, output,
                    expected=original / "report.json", expected_pin=support.bytes_pin(raw_report))
                report = json.loads((output / "report.json").read_bytes())
                if result != 0 or report["count"] != 232 or report["differences"] != 0:
                    raise AssertionError("candidate basis did not complete without differences")
                if report["status"] != "CHECKPOINT_CANDIDATE_COMPLETE":
                    raise AssertionError("candidate terminal checkpoint was not written")
                if report["source_before"] != report["source_after"]:
                    raise AssertionError("candidate physical source changed")
                records.append({"mode":mode, "count":report["count"], "differences":0})
            else:
                expected_error = ("actual expected bytes consumed differ" if mode == "wrong_consumed_pin"
                                  else "original raw file changed after candidate consumption")
                try:
                    observer.run("unselected", inputs, output,
                        expected=original / "report.json", expected_pin=support.bytes_pin(raw_report))
                except ValueError as error:
                    if expected_error not in str(error):
                        raise
                else:
                    raise AssertionError("candidate accepted the changed original channel")
                progress = json.loads((output / "execution-progress.json").read_bytes())
                if progress["completed"] != 232:
                    raise AssertionError("the refusal did not exercise final consumption")
                records.append({"mode":mode, "count":232, "refused":True})
    finally:
        sys.unraisablehook = previous_hook
        for stream in observer._OPEN_STREAMS[start_streams:]:
            stream.close()
        del observer._OPEN_STREAMS[start_streams:]
        trace_path.write_bytes(trace_raw)
print(json.dumps(records, sort_keys=True))
"""
        with tempfile.TemporaryDirectory(prefix="hia-observer-admission-terminal-") as temporary:
            completed = subprocess.run(
                [sys.executable, "-I", "-B", "-c", program, str(ROOT), temporary],
                cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        import json
        records = json.loads(completed.stdout)
        self.assertEqual([row["count"] for row in records], [232, 232, 232])
        self.assertEqual(records[0]["differences"], 0)
        self.assertTrue(all(row["refused"] for row in records[1:]))


if __name__ == "__main__":
    unittest.main()
