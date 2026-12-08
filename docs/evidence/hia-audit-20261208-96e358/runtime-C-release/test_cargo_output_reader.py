"""Small filesystem controls for the dedicated Cargo-output reader; no products."""
from pathlib import Path
import argparse
import ast
import hashlib
import io
import json
import os
import stat
import sys
import tempfile
import time
import types
import unittest
from unittest import mock

BASE = (38935, "8e61046676128904e831fb8e7788ea24f111188a1725fddcad2b393280ad2d9c")
FIXED = (45540, "55d93ffee2dfd38249e61d947c91b9a6ae83bb5014b00487deefd3ce908f62eb")
SCOPE = None
READER = None


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def identity(info):
    return tuple(getattr(info, name) for name in ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns"))


def fixed_read(path, expected):
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(stream.fileno())
        assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size == expected[0]
        raw = stream.read(expected[0] + 1)
        after = os.fstat(stream.fileno())
    assert identity(before) == identity(after) == identity(path.lstat())
    assert (len(raw), hashlib.sha256(raw).hexdigest()) == expected
    return raw, {**pin(raw), "physical": identity(before)}


class CargoOutputReaderControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="cargo-reader-", dir=SCOPE)
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.target = self.root / "target"
        (self.target / "release/deps").mkdir(parents=True)
        self.payload = bytes(range(256)) * 4096 + b"complete final bytes"

    def output(self, name="hepta-runtime", linked=True):
        path = self.target / "release" / name
        path.write_bytes(self.payload)
        path.chmod(0o755)
        peer = self.target / "release/deps" / (name.replace("-", "_") + "-0123456789abcdef")
        if linked:
            os.link(path, peer)
        return path, peer

    def read(self, path, **kwargs):
        return READER.read_cargo_output(path, target=self.target, deadline=time.monotonic() + 10, **kwargs)

    def test_complete_single_and_closed_two_link_outputs(self):
        for name, linked in (("hepta-runtime", True), ("hepta-runtime-jobctl", True)):
            with self.subTest(name=name):
                path, peer = self.output(name, linked)
                record, raw = self.read(path, collect=True, expected_size=len(self.payload))
                self.assertEqual(raw, self.payload)
                self.assertEqual(record["sha256"], hashlib.sha256(self.payload).hexdigest())
                self.assertEqual(record["git_blob"], hashlib.sha1(b"blob " + str(len(self.payload)).encode() + b"\0" + self.payload).hexdigest())
                self.assertEqual(record["physical_mode"], 0o755)
                self.assertEqual(record["cargo_output_links"]["link_count"], 2)
                self.assertEqual(set(record["cargo_output_links"]["peers"]), {str(path.relative_to(self.target)), str(peer.relative_to(self.target))})
                with self.assertRaisesRegex(ValueError, "single-link"):
                    READER.read_regular(path, deadline=time.monotonic() + 10)
                peer.unlink()
                single, _ = self.read(path)
                self.assertEqual(single["cargo_output_links"]["link_count"], 1)
                self.assertEqual(set(single["cargo_output_links"]["peers"]), {str(path.relative_to(self.target))})

    def test_any_outside_peer_prevents_closed_group_admission(self):
        path, _ = self.output()
        os.link(path, self.root / "outside-target")
        with self.assertRaisesRegex(ValueError, "not closed"):
            self.read(path)

    def test_fifo_and_symlink_outputs_are_refused_without_blocking(self):
        path = self.target / "release/hepta-runtime"
        os.mkfifo(path)
        start = time.monotonic()
        with self.assertRaisesRegex(ValueError, "regular"):
            self.read(path)
        self.assertLess(time.monotonic() - start, 2)
        path.unlink()
        other = self.root / "other"
        other.write_bytes(self.payload)
        path.symlink_to(other)
        with self.assertRaises(OSError):
            self.read(path)

    def test_other_paths_and_redirected_directories_remain_outside_scope(self):
        path, _ = self.output()
        for other in (self.root / "hepta-runtime", self.target / "release/not-a-runtime"):
            with self.subTest(path=other.name), self.assertRaisesRegex(ValueError, "two original binary paths"):
                self.read(other)
        deps = self.target / "release/deps"
        renamed = self.root / "detached-deps"
        deps.rename(renamed)
        deps.symlink_to(renamed, target_is_directory=True)
        with self.assertRaises(OSError):
            self.read(path)

    def test_exact_size_and_existing_deadline_are_enforced(self):
        path, _ = self.output()
        with self.assertRaisesRegex(ValueError, "size differs"):
            self.read(path, expected_size=len(self.payload) - 1)
        with self.assertRaises(TimeoutError):
            READER.read_cargo_output(path, target=self.target, deadline=time.monotonic() - 1)

    def test_link_created_after_first_group_scan_is_refused(self):
        path, _ = self.output()
        original_read = os.read
        changed = False

        def concurrent_link(descriptor, count):
            nonlocal changed
            if not changed:
                # Deterministic real filesystem mutation after admission and
                # before the first byte read; hashing/reads otherwise stay real.
                os.link(path, self.root / "late-outside-peer")
                changed = True
            return original_read(descriptor, count)

        with mock.patch.object(READER.os, "read", side_effect=concurrent_link):
            with self.assertRaisesRegex(ValueError, "changed"):
                self.read(path)
        self.assertTrue(changed)
        self.assertEqual(path.stat().st_nlink, 3)


def main():
    global READER, SCOPE
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--harness-bytes", type=int, required=True)
    parser.add_argument("--harness-sha256", required=True)
    args = parser.parse_args()
    assert sys.version_info[:3] == (3, 12, 14) and sys.flags.isolated and sys.dont_write_bytecode
    assert not args.output.exists()
    args.output.mkdir(mode=0o700)
    root = Path(__file__).absolute().parent
    inputs = {"final-runtime-original-release-v1.py": BASE, "final-runtime-original-release-v2.py": FIXED,
              Path(__file__).name: (args.harness_bytes, args.harness_sha256)}
    before, content = {}, {}
    for name, expected in inputs.items():
        content[name], before[name] = fixed_read(root / name, expected)
    old, new = (content[name].decode() for name in ("final-runtime-original-release-v1.py", "final-runtime-original-release-v2.py"))
    def original_parts(text):
        tree = ast.parse(text)
        functions = {node.name: ast.get_source_segment(text, node) for node in tree.body if isinstance(node, ast.FunctionDef)}
        main_node = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main")
        nested = {node.name: ast.get_source_segment(text, node) for node in main_node.body if isinstance(node, ast.FunctionDef)}
        main_node.body = [node for node in main_node.body if not (isinstance(node, ast.FunctionDef) and node.name == "verify_archive")]
        return functions, nested, ast.dump(main_node, include_attributes=False)
    old_functions, old_nested, old_main = original_parts(old)
    new_functions, new_nested, new_main = original_parts(new)
    assert all(new_functions[name] == value for name, value in old_functions.items() if name != "main")
    assert all(new_nested[name] == value for name, value in old_nested.items() if name != "verify_archive")
    assert old_main == new_main
    READER = types.ModuleType("fixed_release_cargo_reader")
    exec(compile(new, str(root / "final-runtime-original-release-v2.py"), "exec", dont_inherit=True), READER.__dict__)
    assert READER.QUALIFICATION_SECONDS == 5400 and READER.FAILED_EVIDENCE_SECONDS == 300
    SCOPE = args.output / "private-fixtures"
    SCOPE.mkdir(mode=0o700)
    successful = []
    class Observed(unittest.TextTestResult):
        def addSuccess(self, test):
            successful.append(test.id())
            super().addSuccess(test)
    start = time.monotonic()
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(CargoOutputReaderControls)
    outcome = unittest.TextTestRunner(verbosity=2, resultclass=Observed).run(suite)
    after = {name: fixed_read(root / name, expected)[1] for name, expected in inputs.items()}
    passed = bool(outcome.wasSuccessful() and outcome.testsRun == 6 and not outcome.skipped and before == after)
    report = {"schema": "hepta.audit.release-cargo-output-reader-controls.v1", "passed": passed,
              "status": "SIX_CARGO_READER_CONTROLS_PASS" if passed else "HOLD", "python": sys.version,
              "elapsed_seconds": time.monotonic() - start, "tests_run": outcome.testsRun,
              "successful_method_ids": successful, "failures": [(test.id(), text) for test, text in outcome.failures],
              "errors": [(test.id(), text) for test, text in outcome.errors], "skips": [(test.id(), why) for test, why in outcome.skipped],
              "source_before": before, "source_after": after, "source_unchanged": before == after,
              "original_read_regular_fulltext_unchanged": True,
              "only_existing_function_changed": "main.verify_archive",
              "new_function": "read_cargo_output", "original_qualification_seconds": 5400,
              "original_failure_evidence_seconds": 300,
              "process_owner_used": False, "product_protocol_or_old_C_reexecuted": False,
              "existing_release_qualification_rewritten": False}
    raw = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
    with (args.output / "RESULT.json").open("xb") as stream:
        stream.write(raw)
    print(json.dumps({"status": report["status"], "tests_run": outcome.testsRun, "passed": passed,
                      "result": pin(raw)}, sort_keys=True), flush=True)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
