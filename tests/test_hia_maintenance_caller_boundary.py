"""Neutral direct-child lifecycle controls, never a maintenance experiment.

No ParentAdmission, private task, provider, MCP or native candidate is created.
Every child below is an ordinary short Python process owned by this test.
"""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_maintenance_caller_boundary as boundary


NORMAL = """import json,os,sys,time
from pathlib import Path
output=Path(sys.argv[1])
value={'purpose':'neutral direct-child fixture','before_serialization_ns':time.monotonic_ns()}
raw=json.dumps(value,sort_keys=True,separators=(',',':')).encode()
with (output/'final.json').open('xb') as stream:
    stream.write(raw);stream.flush();os.fsync(stream.fileno())
os.write(1,json.dumps({'after_serialization_ns':time.monotonic_ns()}).encode()+b'\\n')
os.write(2,b'neutral original stderr\\n')
"""


@unittest.skipUnless(sys.platform == "linux", "real Linux waitid ownership is required")
class CallerBoundaryControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-neutral-caller-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.namespace = self.root / "original-episodes"
        self.namespace.mkdir(mode=0o700)
        self.plan = self.root / "neutral-binding.json"
        self.plan.write_bytes(boundary.encoded({"purpose": "neutral process fixture",
                                              "is_real_study_plan": False}))
        self.source = self.root / "neutral_caller.py"
        self.source.write_text(NORMAL)
        self.executable = str(Path(sys.executable).resolve(strict=True))

    def options(self, episode="original", *, source=None, expected_outputs=("final.json",), **changes):
        if source is not None:
            self.source.write_text(source)
        options = dict(namespace=self.namespace, episode_id=episode,
            argv=[self.executable, "-I", "-S", "-B", str(self.source), str(self.namespace / episode)],
            cwd=self.root, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"},
            plan_reference=boundary.reference(self.plan),
            source_references=[boundary.reference(self.source)],
            expected_outputs=expected_outputs)
        options.update(changes)
        return options

    def terminal(self, caller):
        value = boundary.observe_original_caller(caller, expected_request_sha256=caller.request_sha256,
                                                 wait_ns=2_000_000_000)
        self.assertIs(type(value), boundary.TerminalCallerMeasurement, caller.snapshot)
        return value

    def test_real_wait_covers_final_serialization_and_captures_complete_original_bytes(self):
        caller = boundary.start_original_caller(**self.options())
        cap = self.terminal(caller)
        value = cap.document
        stdout = cap.ref_bytes(value["raw_streams"]["stdout"])
        stderr = cap.ref_bytes(value["raw_streams"]["stderr"])
        after = json.loads(stdout)["after_serialization_ns"]
        self.assertLessEqual(after, value["waitid"]["observed_ns"])
        self.assertLessEqual(value["waitid"]["observed_ns"], value["interval"]["end_ns"])
        self.assertEqual(value["waitpid"]["pid"], value["caller"]["pid"])
        self.assertEqual(value["waitpid"]["returncode"], 0)
        self.assertEqual(value["interval"]["end_ns"], value["waitpid"]["observed_ns"])
        self.assertGreater(value["interval"]["observed_wall_ns"], 0)
        self.assertEqual(stderr, b"neutral original stderr\n")
        final = value["declared_outputs"][0]["reference"]
        self.assertEqual(cap.ref_bytes(final), (self.namespace / "original/final.json").read_bytes())
        self.assertTrue(value["all_original_streams_reached_eof"])
        self.assertTrue(value["all_declared_outputs_captured"])
        self.assertTrue(value["caller_final_serialization_precedes_terminal_wait"])

    def test_failed_original_caller_still_has_real_cost_and_terminal_observation(self):
        caller = boundary.start_original_caller(**self.options(source=NORMAL + "\nraise SystemExit(7)\n"))
        value = self.terminal(caller).document
        self.assertEqual(value["waitpid"]["returncode"], 7)
        self.assertGreater(value["interval"]["observed_wall_ns"], 0)
        self.assertFalse(value["whole_study_complete"])
        self.assertIsNone(value["complete_economic_wall_ns"])

    def test_pending_observation_keeps_same_request_and_never_restarts_the_caller(self):
        source = "import time\ntime.sleep(0.08)\n" + NORMAL
        caller = boundary.start_original_caller(**self.options(source=source))
        key = caller.request_sha256
        pending = boundary.observe_original_caller(caller, expected_request_sha256=key, wait_ns=0)
        self.assertIs(type(pending), dict)
        self.assertEqual(pending["status"], "UNSETTLED")
        self.assertFalse(pending["automatic_retry"])
        cap = self.terminal(caller)
        with patch.object(boundary.subprocess, "Popen", side_effect=AssertionError("must not respawn")):
            again = boundary.observe_original_caller(caller, expected_request_sha256=key)
            receipt = boundary.reread_terminal(cap, expected_request_sha256=key)
        self.assertIs(again, cap)
        self.assertEqual(receipt["request_sha256"], key)
        self.assertEqual(receipt["caller"]["pid"], pending["caller"]["pid"])

    def test_used_episode_namespace_cannot_replace_or_retry_the_original(self):
        options = self.options()
        caller = boundary.start_original_caller(**options)
        self.terminal(caller)
        with patch.object(boundary.subprocess, "Popen", side_effect=AssertionError("must not respawn")):
            with self.assertRaises(FileExistsError):
                boundary.start_original_caller(**options)

    def test_wrong_request_pin_cannot_observe_or_reread_another_original(self):
        caller = boundary.start_original_caller(**self.options())
        with self.assertRaisesRegex(boundary.MeasurementUnsettled, "identity differs"):
            boundary.observe_original_caller(caller, expected_request_sha256="0" * 64)
        cap = self.terminal(caller)
        with self.assertRaises(boundary.MeasurementUnsettled):
            boundary.reread_terminal(cap, expected_request_sha256="0" * 64)

    def test_serialized_receipt_and_boolean_cannot_mint_a_terminal_capability(self):
        for value in ({"terminal": True, "waitpid": {"returncode": 0}}, True, None):
            with self.subTest(value=value), self.assertRaises(boundary.MeasurementUnsettled):
                boundary.reread_terminal(value, expected_request_sha256="0" * 64)
            with self.subTest(value=value), self.assertRaises(boundary.MeasurementUnsettled):
                boundary.observe_original_caller(value, expected_request_sha256="0" * 64)
        with self.assertRaises(boundary.MeasurementUnsettled):
            boundary.OriginalCaller(object())
        with self.assertRaises(boundary.MeasurementUnsettled):
            boundary.TerminalCallerMeasurement(object(), None, {}, {})

    def test_source_change_breaks_custody_stickily_even_if_original_bytes_return(self):
        caller = boundary.start_original_caller(**self.options())
        cap = self.terminal(caller)
        old = self.source.read_bytes()
        self.source.write_bytes(old + b"\n# changed after terminal\n")
        with self.assertRaises(boundary.MeasurementUnsettled):
            cap.check_files()
        self.source.write_bytes(old)
        with self.assertRaisesRegex(boundary.MeasurementUnsettled, "already broken"):
            cap.check_files()

    def test_same_bytes_new_output_inode_cannot_replace_the_captured_original(self):
        caller = boundary.start_original_caller(**self.options())
        cap = self.terminal(caller)
        path = self.namespace / "original/final.json"
        raw = path.read_bytes()
        replacement = path.with_name("replacement.json")
        replacement.write_bytes(raw)
        os.replace(replacement, path)
        with self.assertRaises(boundary.MeasurementUnsettled):
            cap.check_files()

    def test_uncaptured_reference_cannot_read_an_arbitrary_file(self):
        caller = boundary.start_original_caller(**self.options())
        cap = self.terminal(caller)
        other = self.root / "not-captured.txt"
        other.write_bytes(b"outside the captured original inventory")
        with self.assertRaisesRegex(boundary.MeasurementUnsettled, "outside"):
            cap.ref_bytes(boundary.reference(other))

    def test_missing_declared_output_does_not_erase_real_terminal_but_cannot_close_economics(self):
        caller = boundary.start_original_caller(**self.options(source="print('neutral no artifact')\n"))
        cap = self.terminal(caller)
        value = cap.document
        self.assertFalse(value["all_declared_outputs_captured"])
        self.assertIn("declared_original_output_absent:final.json", value["missing_obligations"])
        self.assertIsNone(value["complete_economic_wall_ns"])
        (self.namespace / "original/final.json").write_bytes(b"late replacement")
        with self.assertRaisesRegex(boundary.MeasurementUnsettled, "appeared after terminal"):
            cap.check_files()

    def test_complete_stream_eof_does_not_claim_descendant_owner_authority(self):
        source = """import subprocess,sys
subprocess.Popen([sys.executable,'-I','-S','-B','-c',
    "import os,time;time.sleep(0.06);os.write(1,b'neutral inherited stream tail\\\\n')"])
"""
        caller = boundary.start_original_caller(**self.options(source=source, expected_outputs=()))
        cap = self.terminal(caller)
        value = cap.document
        self.assertEqual(cap.ref_bytes(value["raw_streams"]["stdout"]), b"neutral inherited stream tail\n")
        self.assertTrue(value["all_original_streams_reached_eof"])
        self.assertFalse(value["descendant_cleanup_authenticated"])
        self.assertFalse(value["whole_study_complete"])
        self.assertIn("original_descendant_owner_ECHILD_chain", value["missing_obligations"])
        self.assertGreater(value["measurement_observed_prefix"]["post_caller_observed_wall_ns"], 0)

    def test_exceeded_stream_bound_retains_original_capture_without_terminal_authority(self):
        caller = boundary.start_original_caller(**self.options(
            source="import os\nos.write(1,b'x'*65)\n", expected_outputs=(), max_stream_bytes=64))
        value = boundary.observe_original_caller(caller, expected_request_sha256=caller.request_sha256,
                                                 wait_ns=2_000_000_000)
        self.assertIs(type(value), dict)
        self.assertEqual(value["status"], "UNSETTLED")
        self.assertEqual(value["streams"]["stdout"]["captured_bytes"], 65)
        self.assertTrue(value["streams"]["stdout"]["eof"])
        self.assertIsNotNone(value["waitpid"])
        self.assertEqual((self.namespace / "original/stdout.raw").read_bytes(), b"x" * 65)

    def test_measurement_tail_is_explicit_unknown_and_not_recursively_wrapped(self):
        caller = boundary.start_original_caller(**self.options())
        cap = self.terminal(caller)
        original = cap.document
        cap.check_files()
        cost = cap.observation_costs
        self.assertFalse(original["measurement_cost_is_zero"])
        self.assertIsNone(original["measurement_final_serialization_and_return_wall_ns"])
        self.assertIsNone(cost["final_serialization_and_return_wall_ns"])
        self.assertFalse(cost["complete_measurement_cost_known"])
        self.assertFalse(cost["additional_business_work_authorized"])
        self.assertGreaterEqual(len(cost["operations"]), 2)
        self.assertEqual(cap.document["interval"], original["interval"])
        self.assertFalse(original["original_cell_budget_extended"])
        self.assertEqual(original["additional_model_turns_granted"], 0)

    def test_bad_plan_reference_and_symlink_namespace_refuse_before_spawn(self):
        options = self.options()
        options["plan_reference"] = {**options["plan_reference"], "sha256": "0" * 64}
        with patch.object(boundary.subprocess, "Popen", side_effect=AssertionError("must not spawn")):
            with self.assertRaises(boundary.MeasurementUnsettled):
                boundary.start_original_caller(**options)
        self.assertFalse((self.namespace / "original").exists())
        link = self.root / "namespace-link"
        link.symlink_to(self.namespace, target_is_directory=True)
        with self.assertRaises(boundary.MeasurementUnsettled):
            boundary.start_original_caller(**self.options(namespace=link))

    def test_clock_projection_matches_the_registered_machine_id_byte_convention(self):
        machine = Path("/etc/machine-id").read_bytes()
        host = {"machine_id_sha256": sha256(machine).hexdigest(), "nodename": os.uname().nodename}
        boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        self.assertEqual(boundary._clock(), {
            "kind": "linux-monotonic-ns",
            "host_sha256": sha256(boundary.encoded(host)).hexdigest(),
            "boot_sha256": sha256(boot.encode()).hexdigest()})


    def test_same_named_raw_stream_replacement_cannot_replace_actual_pipe_bytes(self):
        source = """import os,sys
from pathlib import Path
output=Path(sys.argv[1])
replacement=output/'other-stdout.txt'
replacement.write_bytes(b'replacement path is not the original stream')
os.replace(replacement,output/'stdout.raw')
os.write(1,b'actual original pipe bytes\\n')
"""
        caller = boundary.start_original_caller(**self.options(source=source, expected_outputs=()))
        value = boundary.observe_original_caller(caller, expected_request_sha256=caller.request_sha256,
                                                 wait_ns=2_000_000_000)
        self.assertIs(type(value), dict, "substituted path must not receive a terminal capability")
        self.assertEqual(value["status"], "UNSETTLED")
        self.assertIsNotNone(value["waitpid"])
        self.assertEqual(caller.captured_stream_bytes("stdout"), b"actual original pipe bytes\n")

    def test_terminal_receipt_replacement_cannot_diverge_from_the_actual_measurement(self):
        caller = boundary.start_original_caller(**self.options())
        create_original = boundary._create

        def create_then_replace(path, raw):
            physical = create_original(path, raw)
            if Path(path).name == "TERMINAL.json":
                replacement = Path(path).with_name("replacement-terminal.json")
                replacement.write_bytes(boundary.encoded({
                    "schema": boundary.SCHEMA,
                    "request_sha256": caller.request_sha256,
                    "whole_study_complete": True,
                    "waitpid": {"returncode": 99},
                }))
                os.replace(replacement, path)
            return physical

        with patch.object(boundary, "_create", side_effect=create_then_replace):
            value = boundary.observe_original_caller(
                caller, expected_request_sha256=caller.request_sha256,
                wait_ns=2_000_000_000)
        self.assertIs(type(value), dict, "substituted terminal bytes must not mint a capability")
        self.assertEqual(value["status"], "UNSETTLED")
        self.assertEqual(value["waitpid"]["returncode"], 0)
        self.assertTrue(caller.captured_stream_bytes("stdout"))

    def test_identical_receipt_replacement_cannot_replace_the_original_created_inode(self):
        caller = boundary.start_original_caller(**self.options())
        create_original = boundary._create

        def create_then_replace(path, raw):
            physical = create_original(path, raw)
            if Path(path).name == "TERMINAL.json":
                replacement = Path(path).with_name("same-bytes-terminal.json")
                replacement.write_bytes(raw)
                replacement.chmod(0o600)
                os.replace(replacement, path)
            return physical

        with patch.object(boundary, "_create", side_effect=create_then_replace):
            value = boundary.observe_original_caller(
                caller, expected_request_sha256=caller.request_sha256,
                wait_ns=2_000_000_000)
        self.assertIs(type(value), dict, "same content must not stand in for the original receipt inode")
        self.assertEqual(value["status"], "UNSETTLED")
        self.assertTrue(any("descriptor" in message for message in value["errors"]))
        self.assertEqual(value["waitpid"]["returncode"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
