"""Real subprocess diagnostic relay controls; no native build or Git fixture qualification."""
import base64
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
IMPORT_SOURCE = ROOT / "tools/hia_native_package_imports.py"
MARKER = "HIA_NATIVE_PACKAGE_SOURCE_ENTRY_FAILURE_JSON="
CONTROLS = []

ENTRY = r'''import hashlib
import json
import os
from pathlib import Path
import sys

request = json.loads(sys.argv[1])
record = Path(request["result"]).parent
mode = @MODE@
stdout = b"source-entry actual subprocess stdout\x00\xff\n"
stderr = b"Traceback: diagnostic fixture\nValueError: ORIGINAL_CHILD_CANARY\x00\xff\n"
if mode == "large":
    stdout = b"STDOUT_HEAD\n" + bytes(range(256)) * 384 + b"\nSTDOUT_TAIL\n"
    stderr = b"STDERR_HEAD\n" + bytes(reversed(range(256))) * 384 + b"\nSTDERR_TAIL\n"
sys.stdout.buffer.write(stdout)
sys.stdout.buffer.flush()
sys.stderr.buffer.write(stderr)
sys.stderr.buffer.flush()
if mode == "redirected":
    (record / "stderr").unlink()
    (record / "stderr").symlink_to(Path(request["root"]) / "outside-canary")
if mode == "loop":
    (record / "stderr").unlink()
    (record / "stderr").symlink_to("stderr")
if mode == "oversize":
    os.ftruncate(2, (64 << 20) + 1)
if mode == "success":
    output = Path(request["output"])
    output.mkdir()
    wheel = output / "diagnostic-fixture.whl"
    wheel.write_bytes(b"diagnostic relay fixture only; no native wheel qualification\n")
    report = output / "build.json"
    report.write_bytes(b'{"diagnostic_fixture":true}\n')
    result = {"schema": "hepta.hia.native-package-source-entry-result.v1",
              "wheel": str(wheel), "wheel_sha256": hashlib.sha256(wheel.read_bytes()).hexdigest(),
              "build_report_sha256": hashlib.sha256(report.read_bytes()).hexdigest()}
    Path(request["result"]).write_text(json.dumps(result) + "\n")
    sys.exit(0)
sys.exit(37)
'''


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


class NativePackageFailureDiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-source-entry-diagnostic-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        (self.root / "tools").mkdir()
        source = IMPORT_SOURCE.read_bytes()
        path = self.root / "tools/hia_native_package_imports.py"
        path.write_bytes(source)
        spec = importlib.util.spec_from_file_location("_hia_diagnostic_fixture", path)
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.source_pin = pin(source)
        (self.root / "outside-canary").write_bytes(b"DO_NOT_READ_REDIRECTED_OUTPUT\n")

    def invoke(self, mode):
        entry = ENTRY.replace("@MODE@", repr(mode)).encode()
        (self.root / "tools/hia_native_package_entry.py").write_bytes(entry)
        with tempfile.TemporaryDirectory(prefix="caller-work-", dir=self.root) as work:
            output = Path(work) / "component"
            record = Path(work) / "component.source-entry"
            failure = None
            wheel = None
            try:
                wheel = self.module.run_clean_build(
                    self.root, output, self.root / "fixture.compiler", self.root / "fixture.cold")
            except RuntimeError as error:
                failure = str(error)
            observation = {
                "mode": mode, "scope": "actual subprocess diagnostic relay fixture only",
                "native_qualification": False, "git_commands_executed": False,
                "source": self.source_pin, "entry": pin(entry),
                "returncode": json.loads((record / "returncode.json").read_bytes())["returncode"],
                "failure": failure, "streams": {},
            }
            for name in ("stdout", "stderr"):
                path = record / name
                info = path.lstat()
                if stat.S_ISREG(info.st_mode) and info.st_size <= (1 << 20):
                    raw = path.read_bytes()
                    observation["streams"][name] = {**pin(raw), "base64": base64.b64encode(raw).decode()}
                else:
                    observation["streams"][name] = {
                        "regular": stat.S_ISREG(info.st_mode), "bytes": info.st_size,
                        "content": "UNOBSERVED: nonregular or above fixture evidence read bound",
                    }
            if wheel is not None:
                observation["wheel"] = {"path": str(wheel), **pin(wheel.read_bytes())}
        observation["caller_record_exists_after_cleanup"] = record.exists()
        self.assertFalse(record.exists())
        CONTROLS.append(observation)
        return observation

    def decode_failure(self, observation):
        self.assertEqual(observation["returncode"], 37)
        message = observation["failure"]
        self.assertIsInstance(message, str)
        self.assertIn(MARKER, message)
        result = json.loads(message.split(MARKER, 1)[1])
        self.assertEqual(result["schema"], "hepta.hia.native-package-source-entry-failure.v1")
        self.assertEqual(result["returncode"], observation["returncode"])
        self.assertTrue(result["record_may_be_removed_by_caller"])
        return result

    def test_original_failure_survives_outer_temporary_cleanup(self):
        observation = self.invoke("small")
        result = self.decode_failure(observation)
        for name in ("stdout", "stderr"):
            observed, original = result["streams"][name], observation["streams"][name]
            raw = base64.b64decode(original["base64"], validate=True)
            self.assertEqual(observed["status"], "observed")
            self.assertTrue(observed["complete"])
            self.assertEqual(observed["bytes"], len(raw))
            self.assertEqual(observed["sha256"], original["sha256"])
            self.assertEqual(observed["segments"], [{"offset": 0, "bytes": len(raw),
                                                      "base64": original["base64"]}])
        self.assertIn(b"ORIGINAL_CHILD_CANARY\x00\xff", base64.b64decode(
            result["streams"]["stderr"]["segments"][0]["base64"], validate=True))

    def test_large_streams_keep_original_hash_and_bounded_exact_ends(self):
        observation = self.invoke("large")
        result = self.decode_failure(observation)
        limit = result["stream_preview_limit_bytes"]
        self.assertEqual(limit, 32 << 10)
        for name in ("stdout", "stderr"):
            observed, original = result["streams"][name], observation["streams"][name]
            raw = base64.b64decode(original["base64"], validate=True)
            self.assertFalse(observed["complete"])
            self.assertEqual(observed["bytes"], len(raw))
            self.assertEqual(observed["sha256"], original["sha256"])
            self.assertEqual(len(observed["segments"]), 2)
            self.assertEqual(sum(segment["bytes"] for segment in observed["segments"]), limit)
            for segment in observed["segments"]:
                data = base64.b64decode(segment["base64"], validate=True)
                self.assertEqual(len(data), segment["bytes"])
                self.assertEqual(data, raw[segment["offset"]:segment["offset"] + len(data)])
            self.assertEqual(observed["segments"][0]["offset"], 0)
            self.assertEqual(observed["segments"][-1]["offset"] + observed["segments"][-1]["bytes"], len(raw))
        self.assertLess(len(observation["failure"]), 100000)

    def test_redirected_diagnostic_does_not_replace_original_exit(self):
        observation = self.invoke("redirected")
        result = self.decode_failure(observation)
        self.assertEqual(result["streams"]["stderr"]["status"], "unavailable")
        self.assertIn("redirected", result["streams"]["stderr"]["error"])
        self.assertNotIn("sha256", result["streams"]["stderr"])
        self.assertNotIn("DO_NOT_READ_REDIRECTED_OUTPUT", observation["failure"])
        self.assertEqual(result["streams"]["stdout"]["status"], "observed")

    def test_oversize_diagnostic_does_not_replace_original_exit(self):
        observation = self.invoke("oversize")
        result = self.decode_failure(observation)
        self.assertEqual(result["stream_read_limit_bytes"], 64 << 20)
        self.assertEqual(result["streams"]["stderr"]["status"], "unavailable")
        self.assertIn("bounded regular file", result["streams"]["stderr"]["error"])
        self.assertNotIn("sha256", result["streams"]["stderr"])

    def test_growing_diagnostic_does_not_read_beyond_initial_size(self):
        record = self.root / "growing-record"
        record.mkdir()
        (record / "stdout").write_bytes(b"")
        target = record / "stderr"
        initial, appended = b"initial failure\n", b"A" * 32768
        target.write_bytes(initial)
        original_stat = target.stat()
        original_read = os.read
        reads = []
        grown = False

        def observed_read(fd, requested):
            nonlocal grown
            raw = original_read(fd, requested)
            current = os.fstat(fd)
            if (current.st_dev, current.st_ino) == (original_stat.st_dev, original_stat.st_ino):
                reads.append({"requested": requested, "returned": len(raw)})
                if raw and not grown:
                    with target.open("ab") as output:
                        output.write(appended)
                    grown = True
            return raw

        with mock.patch.object(self.module.os, "read", observed_read):
            failure = str(self.module._failed_source_entry(record, 37))
        observation = {
            "mode": "growth-during-real-fd-read", "scope": "actual filesystem append after first actual read",
            "native_qualification": False, "git_commands_executed": False,
            "source": self.source_pin, "returncode": 37, "failure": failure,
            "initial": pin(initial), "appended": pin(appended), "reads": reads,
            "original_size": len(initial), "terminal_size": target.stat().st_size,
        }
        CONTROLS.append(observation)
        result = self.decode_failure(observation)
        self.assertTrue(grown)
        self.assertEqual(result["streams"]["stderr"]["status"], "unavailable")
        self.assertNotIn("sha256", result["streams"]["stderr"])
        self.assertEqual(target.read_bytes(), initial + appended)
        self.assertLessEqual(sum(item["returned"] for item in reads), len(initial))
        self.assertTrue(all(item["requested"] <= len(initial) for item in reads))

    def test_symlink_loop_diagnostic_does_not_replace_original_exit(self):
        observation = self.invoke("loop")
        result = self.decode_failure(observation)
        self.assertEqual(result["streams"]["stderr"]["status"], "unavailable")
        self.assertNotIn("sha256", result["streams"]["stderr"])
        self.assertEqual(result["streams"]["stdout"]["status"], "observed")

    def test_success_path_still_returns_the_same_verified_product(self):
        observation = self.invoke("success")
        self.assertEqual(observation["returncode"], 0)
        self.assertIsNone(observation["failure"])
        self.assertEqual(observation["wheel"]["bytes"], 61)
        self.assertTrue(observation["wheel"]["path"].endswith("/component/diagnostic-fixture.whl"))


if __name__ == "__main__":
    unittest.main()
