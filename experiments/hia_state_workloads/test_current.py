"""Real subprocess retention and current-workload admission controls."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import current
from cases import digest


class CurrentWorkloadTests(unittest.TestCase):
    def test_original_inputs_and_schedule_are_reused(self):
        report = json.loads((current.HERE / "results.json").read_bytes())
        result = current.summarize(report)
        self.assertEqual(set(result), {"histogram", "json_marks"})
        self.assertAlmostEqual(result["histogram"]["hia"]["median_ms"], 2245.807, places=2)
        self.assertEqual(current.commands("/usr/bin/clang++-20")["rust"], current.measure.COMMANDS["rust"])
        self.assertEqual(current.commands("/usr/bin/clang++-20")["cpp"][1:], current.measure.COMMANDS["cpp"][1:])

    def test_summary_refuses_dropped_failed_reordered_or_incomplete_samples(self):
        original = json.loads((current.HERE / "results.json").read_bytes())
        for change in (
            lambda r: r["runs"].pop(),
            lambda r: r["runs"].reverse(),
            lambda r: r["runs"][0].__setitem__(3, {"failure": "timeout"}),
            lambda r: r["runs"][0][3].__setitem__(-1, 0),
            lambda r: r["runs"][0][3].__setitem__(0, 0),
            lambda r: r.update(post_run_verified=False),
            lambda r: r.update(failures=1),
        ):
            changed = copy.deepcopy(original)
            change(changed)
            with self.assertRaises(ValueError):
                current.summarize(changed)

    def test_wrong_checkout_refused_before_output_creation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            output = root / "output"
            with self.assertRaisesRegex(ValueError, "producer's own checkout"):
                current.execute(root, output, "a" * 40, 0, "unused")
            self.assertFalse(output.exists())

    def test_full_commit_required(self):
        with self.assertRaises(SystemExit):
            current.arguments(["--source", ".", "--out", "/tmp/out", "--commit", "main",
                               "--cpu", "0", "--cpp", "unused"])

    def test_nonzero_process_keeps_both_original_streams(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            code, out, err = current.retained_command(
                [sys.executable, "-I", "-c", "import os;os.write(1,b'out\\x00');os.write(2,b'err\\xff');raise SystemExit(7)"],
                directory, directory, "nonzero", 10)
            self.assertEqual((code, out, err), (7, b"out\x00", b"err\xff"))
            receipt = json.loads((directory / "nonzero.json").read_bytes())
            self.assertEqual(receipt["exit_code"], 7)
            self.assertFalse(receipt["timed_out"])
            self.assertEqual(receipt["stdout"]["sha256"], digest(out))
            self.assertEqual(receipt["stderr"]["sha256"], digest(err))

    def test_timeout_keeps_original_output_and_raises(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            with self.assertRaises(subprocess.TimeoutExpired):
                current.retained_command(
                    [sys.executable, "-I", "-c", "import os,time;os.write(1,b'start');os.write(2,b'wait');time.sleep(30)"],
                    directory, directory, "timeout", 1)
            self.assertEqual((directory / "timeout.stdout").read_bytes(), b"start")
            self.assertEqual((directory / "timeout.stderr").read_bytes(), b"wait")
            receipt = json.loads((directory / "timeout.json").read_bytes())
            self.assertTrue(receipt["timed_out"])
            self.assertIsNone(receipt["exit_code"])

    def test_failed_launch_is_retained_without_an_exit_claim(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            with self.assertRaises(FileNotFoundError):
                current.retained_command([str(directory / "missing-executable")],
                                         directory, directory, "launch", 1)
            receipt = json.loads((directory / "launch.json").read_bytes())
            self.assertIsNone(receipt["exit_code"])
            self.assertFalse(receipt["timed_out"])
            self.assertTrue(receipt["launch_error"].startswith("FileNotFoundError:"))
            self.assertEqual(receipt["stdout"]["bytes"], 0)
            self.assertEqual(receipt["stderr"]["bytes"], 0)

    def test_existing_evidence_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            path = directory / "existing.json"
            path.write_bytes(b"original")
            with self.assertRaisesRegex(ValueError, "evidence already exists"):
                current.retained_command(["does-not-exist"], directory, directory, "existing", 1)
            self.assertEqual(path.read_bytes(), b"original")
            self.assertEqual(list(directory.iterdir()), [path])


if __name__ == "__main__":
    unittest.main()
