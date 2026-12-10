"""Refusal controls for the new current native response qualification gate."""
from copy import deepcopy
import os
from pathlib import Path
import sys
import tempfile
import unittest

from tools import qualify_hia_ndu_response_native as gate
from tools.hia_selfhost_process_owner import run_owned


class NativeResponseGateTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-response-gate-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    @staticmethod
    def controls():
        return {"passed": True, "ids": list(gate.TEST_IDS), "tests_run": 5,
                "failures": 0, "errors": 0, "skips": 0, "expected_failures": 0,
                "unexpected_successes": 0, "test_source_unchanged": True,
                "import_cache_empty": True}

    @staticmethod
    def owner():
        return {"status": "OWNED_PROCESS_COMPLETED", "returncode": 0,
                "supervisor_returncode": 0, "timed_out": False,
                "exit_observed_before_deadline": True, "event_overflow": False,
                "events": [], "cleanup": {"complete": True,
                    "observed_echild": True, "leader_reaped": True,
                    "deadline_exceeded": False, "errors": [],
                    "remaining_direct_children": []}}

    def test_complete_five_controls_cannot_be_empty_dropped_duplicated_or_reordered(self):
        correct = self.controls()
        gate.validate_control_result(correct)
        for ids in ([], list(gate.TEST_IDS[:-1]), list(gate.TEST_IDS) * 2,
                    list(reversed(gate.TEST_IDS)), [gate.TEST_IDS[0]] * 5):
            with self.subTest(ids=ids), self.assertRaises(ValueError):
                gate.validate_control_result({**correct, "ids": ids})
        for count in (0, 4, 6, 5.0, True, "5", None):
            with self.subTest(count=count), self.assertRaises(ValueError):
                gate.validate_control_result({**correct, "tests_run": count})

    def test_skips_failures_and_loose_summary_types_never_qualify(self):
        correct = self.controls()
        for field in ("failures", "errors", "skips", "expected_failures", "unexpected_successes"):
            for value in (1, -1, False, 0.0, "0", None):
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    gate.validate_control_result({**correct, field: value})
        for field in ("passed", "test_source_unchanged", "import_cache_empty"):
            for value in (False, 1, "true", None):
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    gate.validate_control_result({**correct, field: value})

    def test_terminal_source_checks_detect_bytes_mode_and_same_byte_replacement(self):
        for change in ("bytes", "mode", "inode"):
            with self.subTest(change=change):
                directory = self.root / change
                directory.mkdir()
                path = directory / "source.py"
                path.write_bytes(b"complete captured source\n")
                path.chmod(0o644)
                inputs = gate.Sources(directory)
                self.assertEqual(inputs.read("source.py"), path.read_bytes())
                inputs.verify()
                if change == "bytes":
                    path.write_bytes(b"complete modified source\n")
                elif change == "mode":
                    path.chmod(0o600)
                else:
                    replacement = directory / "replacement"
                    replacement.write_bytes(path.read_bytes())
                    replacement.chmod(0o644)
                    os.replace(replacement, path)
                with self.assertRaises(ValueError):
                    inputs.verify()

    def test_noncanonical_and_redirected_source_inputs_are_refused(self):
        path = self.root / "source.py"
        path.write_bytes(b"complete source\n")
        alias = self.root / "alias.py"
        alias.symlink_to(path)
        inputs = gate.Sources(self.root)
        for name in ("", "../source.py", "./source.py", "a//b", str(path), "alias.py"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                inputs.read(name)

    def test_owner_status_cannot_hide_timeout_cleanup_or_background_child(self):
        correct = self.owner()
        gate.validate_owner(correct)
        changes = ({"returncode": False}, {"returncode": 1},
                   {"supervisor_returncode": False}, {"supervisor_returncode": 1},
                   {"timed_out": True}, {"exit_observed_before_deadline": False},
                   {"event_overflow": True},
                   {"events": [{"kind": "owned_child_sigkill", "pid": 123}]})
        for changed in changes:
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                gate.validate_owner({**correct, **changed})
        for field, value in (("complete", False), ("observed_echild", False),
                             ("leader_reaped", False), ("deadline_exceeded", True),
                             ("errors", ["capture failed"]), ("remaining_direct_children", [123])):
            changed = deepcopy(correct)
            changed["cleanup"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                gate.validate_owner(changed)

    def owned(self, code, name):
        directory = self.root / name
        directory.mkdir()
        return run_owned([sys.executable, "-I", "-B", "-c", code, str(directory)],
                         cwd=directory, env=dict(os.environ),
                         stdout_path=directory / "stdout.raw", stderr_path=directory / "stderr.raw",
                         receipt_path=directory / "OWNER.json", qualification_seconds=5,
                         cleanup_seconds=3)

    def test_actual_owner_accepts_complete_ordinary_child(self):
        owner = self.owned("print('complete ordinary child')", "ordinary")
        gate.validate_owner(owner)
        self.assertEqual((self.root / "ordinary/stdout.raw").read_bytes(), b"complete ordinary child\n")

    def test_actual_owner_cleanup_of_a_live_separate_session_is_still_refused(self):
        code = """
import pathlib,subprocess,sys,time
root=pathlib.Path(sys.argv[1]); ready=root/'separate-session-ready'
child='import os,pathlib,sys,time;os.setsid();pathlib.Path(sys.argv[1]).write_text(str(os.getpid()));time.sleep(60)'
subprocess.Popen([sys.executable,'-I','-B','-c',child,str(ready)])
until=time.monotonic()+2
while not ready.is_file():
 if time.monotonic()>=until:raise RuntimeError('separate-session child did not start')
 time.sleep(0.005)
"""
        owner = self.owned(code, "separate-session")
        self.assertEqual(owner["returncode"], 0)
        self.assertIs(owner["cleanup"]["complete"], True)
        self.assertIs(owner["cleanup"]["observed_echild"], True)
        self.assertTrue(any(event["kind"] == "owned_child_sigkill" for event in owner["events"]))
        self.assertEqual(owner["cleanup"]["remaining_direct_children"], [])
        with self.assertRaises(ValueError):
            gate.validate_owner(owner)


if __name__ == "__main__":
    unittest.main()
