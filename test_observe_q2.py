"""Observer refusal/retention controls; these execute no HIA native code."""
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import time
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("q2_observer_under_test", HERE / "observe_q2.py")
observer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(observer)


def response(kind, record_id, size, digest, name):
    magic = 3621249587370608968 if kind == "proof" else 3621249548917229896
    return (struct.pack("<8Q", magic, record_id, size, len(name), 0, record_id, len(name), 0)
            + bytes.fromhex(digest) + bytes(32) + name)


def fixtures():
    values = {}
    for generation in ("previous", "current"):
        for kind in ("proof", "constructor"):
            for record_id in ((1,) if kind == "proof" else (1, 2, 3, 4)):
                if record_id == 1 or (kind, record_id) == ("constructor", 2):
                    product = "scalar" if (kind, record_id) == ("constructor", 2) else kind
                    selected = observer.PRODUCTS[generation + "-" + product]
                    size, digest, name = selected["bytes"], selected["sha256"], observer.PRODUCT_NAMES[product]
                else:
                    size, digest, name = 1234 + record_id, sha256(str(record_id).encode()).hexdigest(), ("record%d" % record_id).encode()
                values[(generation, kind, record_id)] = response(kind, record_id, size, digest, name)
    return values


class ObserverControls(unittest.TestCase):
    def test_changed_record_fields_and_other_records_are_independent_constraints(self):
        good = fixtures()
        self.assertEqual(len(observer.compare_replies(good)), 5)
        cases = (("proof", 1, 16), ("proof", 1, 64), ("constructor", 1, 128),
                 ("constructor", 2, 64), ("constructor", 3, 16), ("constructor", 4, 128))
        for kind, record_id, position in cases:
            with self.subTest(kind=kind, record_id=record_id, position=position):
                altered = dict(good)
                key = ("current", kind, record_id)
                value = bytearray(altered[key])
                value[position] ^= 1
                altered[key] = bytes(value)
                with self.assertRaises(ValueError):
                    observer.compare_replies(altered)
        with self.assertRaises(ValueError):
            observer.compare_replies({k: v for k, v in good.items() if k != ("previous", "constructor", 4)})
        mixed = dict(good)
        mixed[("current", "constructor", 2)] = good[("previous", "constructor", 2)]
        with self.assertRaises(ValueError):
            observer.compare_replies(mixed)

    def test_all_later_inputs_are_observed_after_missing_and_modified_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            paths = [Path(directory) / str(i) for i in range(3)]
            before = []
            for path in paths:
                path.write_bytes(b"original")
                before.append(observer.capture(path)[1])
            paths[0].unlink()
            paths[1].write_bytes(b"modified")
            result = observer.observe_all(before)
            self.assertEqual([r["path"] for r in result], [str(p) for p in paths])
            self.assertIn("FileNotFoundError", result[0]["error"])
            self.assertFalse(result[1]["unchanged"])
            self.assertEqual(result[1]["after"]["sha256"], sha256(b"modified").hexdigest())
            self.assertTrue(result[2]["unchanged"])

    def test_partial_timeout_streams_and_original_exception_are_retained(self):
        timeout = subprocess.TimeoutExpired(["controlled-nonexecuted-fixture"], 0.1,
                                             output=b"partial result", stderr=b"partial diagnostic")
        with tempfile.TemporaryDirectory() as directory:
            output, calls = Path(directory), []
            with patch.object(observer, "run_sealed", side_effect=timeout) as call:
                with self.assertRaises(subprocess.TimeoutExpired) as raised:
                    observer.native_call(calls, output, "fixture", b"never executed", "compile", b"exact request",
                                         time.monotonic_ns() + 1_000_000_000)
            self.assertIs(raised.exception, timeout)
            self.assertEqual(call.call_count, 1)
            row, = json.loads((output / "native-calls.json").read_bytes())
            self.assertEqual(row["status"], "exception")
            self.assertIsNone(row["returncode"])
            self.assertFalse(row["streams_complete"])
            self.assertEqual(row["stdout"]["sha256"], sha256(timeout.output).hexdigest())
            self.assertEqual(row["stderr"]["sha256"], sha256(timeout.stderr).hexdigest())
            self.assertEqual((output / "call-00-fixture/request.bin").read_bytes(), b"exact request")
            self.assertEqual((output / "call-00-fixture/stdout.bin").read_bytes(), timeout.output)
            self.assertEqual((output / "call-00-fixture/stderr.bin").read_bytes(), timeout.stderr)

    def test_complete_artifact_pin_is_checked_before_zip_or_native_selection(self):
        with patch.object(observer.zipfile, "ZipFile", side_effect=AssertionError("must not parse")) as opened:
            with self.assertRaisesRegex(ValueError, "whole original construction artifact differs"):
                observer.artifact_assets(b"PK\x03\x04 a truncated or substituted original artifact")
            opened.assert_not_called()


if __name__ == "__main__":
    unittest.main()
