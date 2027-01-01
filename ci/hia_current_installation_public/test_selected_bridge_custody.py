#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Finite file/import/receipt controls; no Core, product ELF, Worker, SSH, MCP or Cargo."""
from __future__ import annotations
import argparse
import ast
import base64
from contextlib import contextmanager, redirect_stdout
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import signal
import stat
import sys
import tempfile
import time
import traceback
from types import SimpleNamespace
import unittest
from unittest import mock

PINS = {
    "selected_installation_bridge.py": {
        "bytes": 66272,
        "sha256": "d3095306432ee14117b3a622d8a9a1b8b2bb17621ed595ef7caf746e0b438b84"
    },
    "selected_connected_metadata.py": {
        "bytes": 36352,
        "sha256": "8f17e304eb9021917c587cb46306c2d92c6e93b3aadc8a8107c08806da018c1e"
    },
    "MAKE_SELECTED_BINDING.py": {
        "bytes": 14738,
        "sha256": "cd55b1afd8464f140ee2d9f3ba88d519f5a029eccb889ede4f05d7a228842428"
    }
    ,
    "ORIGINAL_selected_installation_bridge.py": {
        "bytes": 64937,
        "sha256": "b3fefa33f6d73bb137da37efc8c6e313af14ccf899ff43c70322f6008f6a010d"
    }
}
B = E = K = None
DEADLINE_NS = 0
OUTPUT = None
EVENTS = []
CONTROL_ORIGINALS = []


def need(value, message):
    if not value:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def write(path, raw):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        pending = memoryview(raw)
        while pending:
            size = os.write(fd, pending)
            need(size > 0, "fixture short write")
            pending = pending[size:]
    finally:
        os.close(fd)
    return path


class OrdinaryEntryFixture:
    """Only descriptor/path primitives; no native preparation or release."""
    @staticmethod
    @contextmanager
    def _hr_root(path):
        fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            yield fd
        finally:
            os.close(fd)

    @staticmethod
    def _hr_owned(info, directory=False):
        need(info.st_uid == os.geteuid() and not info.st_mode & 0o022, "fixture owner")
        need(stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode), "fixture type")

    @staticmethod
    def _hr_relative(path):
        need(path and not path.startswith("/") and all(part not in ("", ".", "..")
             for part in path.split("/")), "fixture relative path")

    @staticmethod
    def _hr_open(fd, name):
        opened = os.open(name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=fd)
        try:
            OrdinaryEntryFixture._hr_owned(os.fstat(opened))
            need(os.fstat(opened).st_nlink == 1, "fixture hard link")
            return opened
        except BaseException:
            os.close(opened)
            raise


class Controls(unittest.TestCase):
    def setUp(self):
        need(time.monotonic_ns() < DEADLINE_NS, "finite deadline")
        self.temporary = tempfile.TemporaryDirectory(prefix="case-", dir=OUTPUT / "fixtures")
        self.root = Path(self.temporary.name).resolve()
        self.saved_active, self.saved_maker = B._ACTIVE_DEADLINE, K._DEADLINE
        B._ACTIVE_DEADLINE = K._DEADLINE = DEADLINE_NS

    def tearDown(self):
        try:
            records = []
            fields = ("st_dev", "st_ino", "st_uid", "st_gid", "st_mode", "st_nlink",
                      "st_size", "st_mtime_ns", "st_ctime_ns")
            for path in sorted(self.root.rglob("*")):
                info = path.lstat()
                row = {"path": str(path.relative_to(self.root)),
                       "native9": {name: getattr(info, name) for name in fields}}
                if stat.S_ISREG(info.st_mode):
                    need(info.st_nlink == 1 and info.st_size <= 1 << 20, "fixture archive file bound")
                    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
                    try:
                        opened = os.fstat(fd)
                        chunks = []
                        while True:
                            need(time.monotonic_ns() < DEADLINE_NS, "fixture archive deadline")
                            chunk = os.read(fd, 65536)
                            if not chunk:
                                break
                            chunks.append(chunk)
                        raw = b"".join(chunks)
                        need(len(raw) == info.st_size and
                             tuple(getattr(opened, name) for name in fields) ==
                             tuple(getattr(os.fstat(fd), name) for name in fields) ==
                             tuple(getattr(path.lstat(), name) for name in fields) ==
                             tuple(getattr(info, name) for name in fields), "fixture archive changed")
                    finally:
                        os.close(fd)
                    row.update(pin(raw), base64=base64.b64encode(raw).decode("ascii"))
                elif stat.S_ISLNK(info.st_mode):
                    row["link_text"] = os.readlink(path)
                else:
                    need(stat.S_ISDIR(info.st_mode), "fixture archive unsupported type")
                records.append(row)
            CONTROL_ORIGINALS.append({"id": self.id(), "records": records})
        finally:
            B._ACTIVE_DEADLINE, K._DEADLINE = self.saved_active, self.saved_maker
            self.temporary.cleanup()
        need(time.monotonic_ns() < DEADLINE_NS, "finite deadline")

    def import_fixture(self, body):
        root = self.root / "runtime"
        first = write(root / "entry.py", b"class HiaCapturedWorkerEntry: pass\n")
        second = write(root / "connected.py", body.encode())
        entries = tuple((str(p.relative_to(root)), len(p.read_bytes()),
                         hashlib.sha256(p.read_bytes()).hexdigest()) for p in (first, second))
        state = {"sources": {}, "source_bytes": {}, "modules": {}, "removed": set(),
                 "failure_cleanup": [], "failure_rechecks": {}}
        return root, first, second, entries, state

    def test_partial_import_failure_removes_modules_and_rechecks_both_sources(self):
        root, first, second, entries, state = self.import_fixture("raise RuntimeError('second import')\n")
        with mock.patch.object(E, "ENTRY", entries[0]), mock.patch.object(E, "CONNECTED", entries[1]):
            with self.assertRaisesRegex(RuntimeError, "second import"):
                E.load_sources(root, time.monotonic() + 30, state)
        self.assertEqual(set(state["sources"]), {str(first), str(second)})
        self.assertEqual(state["removed"], {"_selected_subject_source_0", "_selected_subject_source_1"})
        self.assertTrue(all(x["status"] == "PASS" for x in state["failure_rechecks"].values()))
        self.assertFalse(any(name in sys.modules for name in state["removed"]))

    def test_pin_rejection_preserves_captured_bytes_and_tail(self):
        root, first, second, entries, state = self.import_fixture("def bind_hia_connected_exec(*a): pass\n")
        wrong = (*entries[1][:2], "0" * 64)
        with mock.patch.object(E, "ENTRY", entries[0]), mock.patch.object(E, "CONNECTED", wrong):
            with self.assertRaisesRegex(ValueError, "selected Runtime source differs"):
                E.load_sources(root, time.monotonic() + 30, state)
        self.assertEqual(state["source_bytes"][str(second)], second.read_bytes())
        self.assertEqual(set(state["failure_rechecks"]), {str(first), str(second)})
        self.assertNotIn("_selected_subject_source_0", sys.modules)

    def test_bind_failure_cleans_both_modules(self):
        root, _, _, entries, state = self.import_fixture(
            "def bind_hia_connected_exec(*a): raise RuntimeError('bind failure')\n")
        with mock.patch.object(E, "ENTRY", entries[0]), mock.patch.object(E, "CONNECTED", entries[1]):
            with self.assertRaisesRegex(RuntimeError, "bind failure"):
                E.load_sources(root, time.monotonic() + 30, state)
        self.assertEqual(len(state["removed"]), 2)
        self.assertEqual(state["failure_cleanup"], [])

    def test_foreign_existing_module_is_not_removed(self):
        root, _, _, entries, state = self.import_fixture("pass\n")
        sentinel = object()
        with mock.patch.dict(sys.modules, {"_selected_subject_source_0": sentinel}), \
             mock.patch.object(E, "ENTRY", entries[0]), mock.patch.object(E, "CONNECTED", entries[1]):
            with self.assertRaisesRegex(ValueError, "already loaded"):
                E.load_sources(root, time.monotonic() + 30, state)
            self.assertIs(sys.modules["_selected_subject_source_0"], sentinel)
        self.assertEqual(state["modules"], {})
        self.assertEqual(len(state["failure_rechecks"]), 1)

    def test_source_mutation_during_failed_import_does_not_hide_other_tail(self):
        first_path = self.root / "runtime/entry.py"
        code = ("from pathlib import Path\nPath(" + repr(str(first_path)) +
                ").write_bytes(b'changed source\\n')\nraise RuntimeError('after mutation')\n")
        root, first, second, entries, state = self.import_fixture(code)
        with mock.patch.object(E, "ENTRY", entries[0]), mock.patch.object(E, "CONNECTED", entries[1]):
            with self.assertRaisesRegex(RuntimeError, "after mutation"):
                E.load_sources(root, time.monotonic() + 30, state)
        self.assertEqual(state["failure_rechecks"][str(first)]["status"], "FAIL")
        self.assertEqual(state["failure_rechecks"][str(second)]["status"], "PASS")

    def test_physical_snapshot_covers_every_file_and_directory(self):
        root = self.root / "installation"
        write(root / "a", b"a")
        write(root / "sub/b", b"b")
        actual = E.physical_snapshot(OrdinaryEntryFixture, root, time.monotonic() + 30, {})
        self.assertTrue(actual["complete"])
        self.assertEqual(set(actual["files"]), {"a", "sub/b"})
        self.assertEqual(set(actual["directories"]), {"", "sub"})
        self.assertTrue(all(set(x) == set(E.FIELDS) for x in actual["files"].values()))

    def test_same_bytes_and_mode_replacement_changes_native9(self):
        root = self.root / "installation"
        path = write(root / "a", b"same bytes")
        before = E.physical_snapshot(OrdinaryEntryFixture, root, time.monotonic() + 30, {})
        replacement = write(self.root / "replacement", path.read_bytes())
        os.replace(replacement, path)
        after = E.physical_snapshot(OrdinaryEntryFixture, root, time.monotonic() + 30, {})
        self.assertEqual(path.read_bytes(), b"same bytes")
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertNotEqual(before["files"]["a"], after["files"]["a"])

    def test_physical_snapshot_rejects_alias_and_preserves_partial_failure(self):
        root = self.root / "installation"
        target = write(root / "a", b"a")
        (root / "alias").symlink_to(target)
        partial = {}
        with self.assertRaisesRegex(ValueError, "special or aliased"):
            E.physical_snapshot(OrdinaryEntryFixture, root, time.monotonic() + 30, partial)
        self.assertIs(partial["complete"], False)

    def test_physical_snapshot_honors_existing_deadline(self):
        root = self.root / "installation"
        root.mkdir(mode=0o700)
        partial = {}
        with self.assertRaisesRegex(ValueError, "deadline"):
            E.physical_snapshot(OrdinaryEntryFixture, root, time.monotonic() - 1, partial)
        self.assertIs(partial["complete"], False)

    def exercise_exporter_tail(self, fail_write=False):
        runtime = self.root / "runtime"
        runtime.mkdir(mode=0o700)
        installed = self.root / "installation"
        package = write(installed / "store.hiapack", b"explicit non-native fixture")
        receipt = write(self.root / "receipt.fixture", b'{"fixture":true}\n')
        source = write(runtime / "captured.py", b"# captured fixture\n")
        output = self.root / "evidence"
        args = SimpleNamespace(runtime_source=runtime, installation=installed,
            installation_receipt=receipt, receipt_sha256=E.digest(receipt.read_bytes()), output=output)
        reads, count = [], {"inventory": 0}
        original_read, original_save = E.read, E.save
        class Entry(OrdinaryEntryFixture):
            @staticmethod
            def _hr_inventory(root_fd, deadline):
                count["inventory"] += 1
                if count["inventory"] > 1:
                    raise RuntimeError("injected logical tail")
                return {"files": [{"path": "store.hiapack", **E.pin(package.read_bytes())}]}
        def load(root, deadline, state):
            raw, row = original_read(source, 1 << 20, deadline)
            state["sources"][str(source)], state["source_bytes"][str(source)] = row, raw
            return Entry, object()
        def capture(path, *args, **kwargs):
            reads.append(str(path))
            return original_read(path, *args, **kwargs)
        def physical(entry, installed, deadline, partial):
            partial.update(files={"fixture": {}}, directories={"": {}}, complete=True)
            return partial
        def save(path, raw):
            if fail_write and path.name == "INSTALLATION_NATIVE9_AFTER.json":
                raise OSError("injected physical write")
            return original_save(path, raw)
        with mock.patch.object(E, "load_sources", load), mock.patch.object(E, "read", capture), \
             mock.patch.object(E, "physical_snapshot", physical), mock.patch.object(E, "save", save), \
             mock.patch.object(E, "collection", side_effect=RuntimeError("primary fixture")), \
             redirect_stdout(io.StringIO()):
            rc = E.run(args)
        report = json.loads((output / "REPORT.json").read_bytes())
        self.assertEqual((rc, report["status"], report["error"]), (1, "FAIL", "primary fixture"))
        self.assertEqual(report["source_after"][str(source)]["status"], "PASS")
        self.assertIn("observer_after", report)
        self.assertIn("original_receipt_after", report)
        self.assertGreaterEqual(reads.count(str(receipt)), 2)
        self.assertGreaterEqual(reads.count(str(Path(E.__file__))), 2)
        self.assertTrue(any(x["domain"] == "installation_complete_logical_inventory" for x in report["closure"]))
        return report

    def test_logical_tail_failure_does_not_skip_sources_receipt_or_self(self):
        self.exercise_exporter_tail()

    def test_diagnostic_write_failure_does_not_skip_other_domains(self):
        report = self.exercise_exporter_tail(True)
        self.assertTrue(any(x["domain"] == "physical_after_evidence" for x in report["closure"]))

    def bridge(self):
        value = B.Bridge(SimpleNamespace(mode="produce", output=self.root / "bridge-evidence"))
        value.environment = {"PATH": "/usr/bin:/bin", "HOME": str(self.root),
                             "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC"}
        return value

    def test_binding_capture_survives_schema_rejection(self):
        bridge = self.bridge()
        path = write(self.root / "binding.json", b'{"ready":false}\n')
        bridge.capture_input("binding", path, 1 << 20)
        with self.assertRaises(ValueError):
            B.checked_binding(path.read_bytes())
        bridge.close()
        self.assertEqual(bridge.report["input_after"]["binding"]["status"], "PASS")

    def test_first_input_tail_failure_does_not_skip_later_input(self):
        bridge = self.bridge()
        first, second = write(self.root / "first", b"first"), write(self.root / "second", b"second")
        bridge.capture_input("first", first, 1024)
        bridge.capture_input("second", second, 1024)
        first.write_bytes(b"changed")
        bridge.close()
        self.assertEqual(bridge.report["input_after"]["first"]["status"], "FAIL")
        self.assertEqual(bridge.report["input_after"]["second"]["status"], "PASS")
        self.assertEqual(len(bridge.report["closure"]), 1)

    def test_capture_rejects_same_byte_physical_replacement(self):
        bridge = self.bridge()
        path = write(self.root / "input", b"stable")
        bridge.capture_input("named", path, 1024)
        replacement = write(self.root / "replacement", b"stable")
        os.replace(replacement, path)
        bridge.close()
        self.assertEqual(bridge.report["input_before"]["named"]["sha256"],
                         bridge.report["input_after"]["named"]["after"]["sha256"])
        self.assertEqual(bridge.report["input_after"]["named"]["status"], "FAIL")

    def test_all_original_source_tails_run_after_first_failure(self):
        bridge = self.bridge()
        attempts = []
        bridge.binding = {"foundation_profile": "private-local-ssh-v1"}
        bridge.data = {"runtime_root": "/fixture-runtime", "transport_root": "/fixture-carrier",
            "runtime_identity": {"snapshot": {"domain": "runtime"}},
            "transport_identity": {"snapshot": {"domain": "transport"}},
            "plan_value": {"operator_root": "/fixture-operator"}, "operator_root_identity": {"ok": True}}
        bridge.held = SimpleNamespace(pinned=lambda value: value)
        def snapshot(root, held, reference):
            attempts.append(reference["domain"])
            if reference["domain"] == "runtime":
                raise RuntimeError("runtime tail rejected")
        bridge.d = SimpleNamespace(check_snapshot=snapshot, document=lambda value: value)
        def operator(path):
            attempts.append("operator")
            return {"ok": True}
        bridge.wrapper = SimpleNamespace(operator_root_binding=operator)
        bridge.register_original_source_tails()
        bridge.close()
        self.assertEqual(attempts, ["runtime", "transport", "operator"])
        self.assertEqual(bridge.report["original_source_after"]["transport"]["status"], "PASS")
        self.assertEqual(len(bridge.report["closure"]), 1)

    def setup_fixture(self, fail_stage):
        bridge = self.bridge()
        bundle = self.root / "bundle"
        bundle.mkdir(mode=0o700)
        sources = {}
        for name in sorted(B.SOURCE_NAMES):
            raw = Path(B.__file__).read_bytes() if name == "selected_installation_bridge.py" else b"# fixture\n"
            write(bundle / name, raw)
            sources[name] = B.pin(raw)
        ident = {"head": "1" * 40, "tree": "2" * 40, "parents": ["3" * 40]}
        binding = {"schema": B.SCHEMA + ".binding", "ready": True,
                   "foundation_profile": "private-local-ssh-v1", "sources": sources,
                   **{key: dict(ident) for key in ("core", "runtime", "carrier")}}
        binding_path = write(self.root / "binding.json", B.wire(binding))
        core, runtime, carrier, chain = (self.root / name for name in ("Core", "Runtime", "carrier", "chain"))
        for path in (core, runtime, carrier, chain):
            path.mkdir(mode=0o700)
        plan = {"environment_profile": "private-local-ssh-v1", "operator_root": str(self.root)}
        data = {"plan": plan, "plan_value": plan, "tools": {}, "tool_aliases": {},
                "core_root": str(core), "runtime_root": str(runtime), "transport_root": str(carrier),
                "runtime_identity": {"snapshot": {"domain": "runtime"}},
                "transport_identity": {"snapshot": {"domain": "transport"}},
                "operator_root_identity": {"actual": True}}
        attempts = []
        class Held:
            def read(self, path, maximum=0):
                return data
            def pinned(self, value, maximum=0):
                return value
            def close(self):
                attempts.append("held")
        def snapshot(root, held, reference):
            attempts.append(reference["domain"])
        d = SimpleNamespace(__file__=str(bundle / "DRIVER.py"), Held=Held,
            document=lambda value: value, clean_environment=lambda path: bridge.environment,
            tools_recheck=lambda *args: None, check_snapshot=snapshot)
        def admit(*args):
            raise RuntimeError("installation admission failed")
        def original_check(*args):
            if fail_stage == "original":
                raise RuntimeError("original complete source failed")
        wrapper = SimpleNamespace(d=d, plan_shape=lambda value: value,
            check_sources=original_check, preload_standard_extensions=lambda: None,
            admit_current_installation=admit, operator_root_binding=lambda path: {"actual": True})
        bridge.args = SimpleNamespace(bundle=bundle, chain=chain, binding=binding_path, mode="produce")
        with mock.patch.object(B, "__file__", str(bundle / "selected_installation_bridge.py")), \
             mock.patch.object(B, "load_module", return_value=wrapper), \
             mock.patch.object(bridge, "git_identity", return_value={"identity": ident}):
            with self.assertRaisesRegex(RuntimeError, "failed"):
                bridge.setup()
        bridge.close()
        return bridge, attempts

    def test_installation_admission_failure_preserves_early_input_tails(self):
        bridge, attempts = self.setup_fixture("installation")
        self.assertEqual(len(bridge.report["input_after"]), len(B.SOURCE_NAMES) + 1)
        self.assertTrue(all(x["status"] == "PASS" for x in bridge.report["input_after"].values()))
        self.assertEqual(attempts, ["runtime", "transport", "held"])
        self.assertEqual(bridge.report["closure"], [])

    def test_original_source_failure_preserves_early_input_tails(self):
        bridge, attempts = self.setup_fixture("original")
        self.assertEqual(len(bridge.report["input_after"]), len(B.SOURCE_NAMES) + 1)
        self.assertEqual(attempts, ["runtime", "transport", "held"])

    def test_real_subprocess_success_requires_reap_and_group_absence(self):
        bridge = self.bridge()
        out, record = bridge.command("tiny-success", [sys.executable, "-I", "-B", "-c", "print('complete')"], 5)
        self.assertEqual(out, b"complete\n")
        self.assertEqual(record["returncode"], 0)
        self.assertIs(record["ECHILD"], True)
        self.assertIs(record["original_group_absent"], True)
        self.assertEqual(record["cleanup_errors"], [])

    def test_real_nonzero_subprocess_preserves_both_streams(self):
        bridge = self.bridge()
        code = "import sys; print('out'); print('err', file=sys.stderr); raise SystemExit(7)"
        with self.assertRaises(ValueError):
            bridge.command("tiny-failure", [sys.executable, "-I", "-B", "-c", code], 5)
        record = bridge.report["commands"][-1]
        self.assertEqual(record["returncode"], 7)
        self.assertEqual(Path(record["streams"]["stdout"]["path"]).read_bytes(), b"out\n")
        self.assertEqual(Path(record["streams"]["stderr"]["path"]).read_bytes(), b"err\n")
        self.assertEqual(record["status"], "FAIL")

    def test_real_timeout_preserves_timeout_and_cleanup(self):
        bridge = self.bridge()
        with self.assertRaises(ValueError):
            bridge.command("tiny-timeout", [sys.executable, "-I", "-B", "-c",
                            "import time; time.sleep(5)"], 0.1)
        record = bridge.report["commands"][-1]
        self.assertIs(record["timed_out"], True)
        self.assertEqual(record["returncode"], -signal.SIGKILL)
        self.assertIs(record["ECHILD"], True)
        self.assertEqual(record["status"], "FAIL")

    def test_eperm_probe_preserves_nonzero_and_never_blindly_kills(self):
        bridge = self.bridge()
        actual = os.killpg
        calls = []
        def probe(pid, sig):
            calls.append(sig)
            if sig == 0:
                raise PermissionError(1, "injected terminal EPERM")
            return actual(pid, sig)
        with mock.patch.object(B.os, "killpg", probe), self.assertRaises(ValueError):
            bridge.command("tiny-eperm", [sys.executable, "-I", "-B", "-c",
                            "print('preserved'); raise SystemExit(7)"], 5)
        record = bridge.report["commands"][-1]
        self.assertEqual(record["returncode"], 7)
        self.assertIs(record["timed_out"], False)
        self.assertEqual(record["status"], "FAIL")
        self.assertEqual(calls, [0])
        self.assertTrue(record["cleanup_errors"])
        self.assertEqual(Path(record["streams"]["stdout"]["path"]).read_bytes(), b"preserved\n")

    def test_eperm_probe_rejects_even_real_zero(self):
        bridge = self.bridge()
        actual = os.killpg
        def probe(pid, sig):
            if sig == 0:
                raise PermissionError(1, "injected terminal EPERM")
            return actual(pid, sig)
        with mock.patch.object(B.os, "killpg", probe), self.assertRaises(ValueError):
            bridge.command("tiny-zero-eperm", [sys.executable, "-I", "-B", "-c", "pass"], 5)
        self.assertEqual(bridge.report["commands"][-1]["returncode"], 0)
        self.assertEqual(bridge.report["commands"][-1]["status"], "FAIL")


    def publication_boundary(self, offset, *, original=False, corrupt=False, after_read=False):
        implementation = sys.modules["_bridge_control_source_3"] if original else B
        bridge = implementation.Bridge(SimpleNamespace(mode="produce", output=self.root / "boundary"))
        bridge.environment = {"PATH": "/usr/bin:/bin", "HOME": str(self.root),
                              "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TZ": "UTC"}
        actual_clock = time.monotonic_ns
        clock = {"value": None, "deadline": None}
        real_save, real_read = implementation.save, implementation.read
        def now():
            return actual_clock() if clock["value"] is None else clock["value"]
        def save_result(path, raw):
            ref = real_save(path, raw)
            if Path(path).name == "RESULT.json":
                deadline = implementation.document(raw)["deadline_ns"]
                clock["deadline"] = deadline
                if corrupt:
                    Path(path).write_bytes(raw.replace(b'"status":"PASS"', b'"status":"FAIL"'))
                if not after_read:
                    clock["value"] = deadline + offset
            return ref
        def read_result(path, *args, **kwargs):
            result = real_read(path, *args, **kwargs)
            if Path(path).name == "RESULT.json" and after_read:
                clock["value"] = clock["deadline"] + offset
            return result
        outcome, error = None, None
        with mock.patch.object(implementation, "save", save_result), \
             mock.patch.object(implementation, "read", read_result), \
             mock.patch.object(implementation.time, "monotonic_ns", now):
            try:
                outcome = bridge.command("real-inert", [sys.executable, "-I", "-B", "-c",
                    "import sys; print('actual-out'); print('actual-err',file=sys.stderr)"], 5)
            except ValueError as caught:
                error = str(caught)
        record = bridge.report["commands"][-1]
        self.assertEqual(record["returncode"], 0)
        self.assertEqual(record["cleanup_errors"], [])
        self.assertIs(record["ECHILD"], True)
        self.assertIs(record["original_group_absent"], True)
        self.assertEqual(Path(record["streams"]["stdout"]["path"]).read_bytes(), b"actual-out\n")
        self.assertEqual(Path(record["streams"]["stderr"]["path"]).read_bytes(), b"actual-err\n")
        write(self.root / "BOUNDARY.json", wire({"metadata_only": True,
            "explicit_clock_injection_after_real_write_or_read": True,
            "offset_ns": offset, "original_source": original, "corrupt": corrupt,
            "after_read": after_read, "returned_success": outcome is not None,
            "error": error, "command": record}))
        return outcome, error, record

    def test_command_publication_before_local_deadline_passes(self):
        outcome, error, record = self.publication_boundary(-1)
        self.assertIsNotNone(outcome)
        self.assertIsNone(error)
        self.assertEqual(record["publication"]["status"], "PASS")

    def test_command_publication_exact_local_deadline_rejects(self):
        outcome, error, record = self.publication_boundary(0)
        self.assertIsNone(outcome)
        self.assertIn("publication deadline", error)
        self.assertEqual(record["status"], "FAIL")
        self.assertEqual(record["publication"]["status"], "FAIL")

    def test_command_publication_after_local_deadline_rejects(self):
        outcome, error, record = self.publication_boundary(250_000_000)
        self.assertIsNone(outcome)
        self.assertIn("publication deadline", error)
        self.assertEqual(record["status"], "FAIL")

    def test_command_complete_readback_crossing_local_deadline_rejects(self):
        outcome, error, record = self.publication_boundary(0, after_read=True)
        self.assertIsNone(outcome)
        self.assertIn("publication deadline", error)
        self.assertIn("readback", record["publication"])

    def test_command_corrupt_complete_result_rejects(self):
        outcome, error, record = self.publication_boundary(-1, corrupt=True)
        self.assertIsNone(outcome)
        self.assertIn("RESULT readback differs", error)
        self.assertEqual(record["status"], "FAIL")

    def test_original_command_real_write_late_counterexample_preserved(self):
        outcome, error, record = self.publication_boundary(250_000_000, original=True)
        self.assertIsNotNone(outcome)
        self.assertIsNone(error)
        self.assertEqual(record["status"], "PASS")
        self.assertNotIn("publication", record)

    def flushed_boundary(self, offset, *, original=False):
        bridge = self.bridge()
        source = sys.modules["_bridge_control_source_3"].__file__ if original else B.__file__
        output = self.root / "synthetic-main"
        code = r"""
import importlib.util,json,os,sys,time
from pathlib import Path
source,output,offset=sys.argv[1],Path(sys.argv[2]),int(sys.argv[3])
spec=importlib.util.spec_from_file_location("_actual_reviewed_bridge",source)
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
output.mkdir(mode=0o700)
clock={"value":100}
actual_clock=time.monotonic_ns
class SyntheticBridge:
    def __init__(self,args):
        self.output=output;self.deadline=1000
        self.report={"status":"STARTED","closure":[],"metadata_fixture_only":True}
    def setup(self): pass
    def produce(self): self.report["status"]="PASS_REAL_INSTALLATION_INPUTS_ONLY"
    def close(self): pass
class FlushedOutput:
    def __init__(self,stream):self.stream=stream
    def write(self,text):return self.stream.write(text)
    def flush(self):
        self.stream.flush()
        clock["value"]=1000+offset
        trace={"explicit_injection_after_real_stdout_flush":True,
               "injected_ns":clock["value"],"actual_observed_ns":actual_clock()}
        (output/"FLUSH.json").write_text(json.dumps(trace,sort_keys=True))
module.Bridge=SyntheticBridge
module.time.monotonic_ns=lambda:clock["value"]
sys.stdout=FlushedOutput(sys.stdout)
sys.argv=[source,"--mode","produce","--bundle",str(output),"--binding",str(output/"unused"),
          "--chain",str(output),"--output",str(output),"--same-runner-bundle"]
raise SystemExit(module.main())
"""
        child = write(self.root / "MAIN_BOUNDARY_CHILD.py", code.encode())
        outcome = None
        try:
            outcome = bridge.command("actual-main-synthetic-products", [sys.executable, "-I", "-B",
                str(child), str(source), str(output), str(offset)], 5)
        except ValueError:
            pass
        record = bridge.report["commands"][-1]
        self.assertEqual(record["cleanup_errors"], [])
        self.assertIs(record["ECHILD"], True)
        self.assertIs(record["original_group_absent"], True)
        trace = json.loads((output / "FLUSH.json").read_bytes())
        self.assertTrue(trace["explicit_injection_after_real_stdout_flush"])
        self.assertEqual(trace["injected_ns"], 1000 + offset)
        self.assertTrue(json.loads((output / "REPORT.json").read_bytes())["metadata_fixture_only"])
        write(self.root / "MAIN_BOUNDARY.json", wire({"metadata_only": True,
            "synthetic_product_hooks": True, "original_source": original,
            "offset_ns": offset, "command": record}))
        return outcome, record

    def test_main_actual_stdout_flush_before_deadline_passes(self):
        outcome, record = self.flushed_boundary(-1)
        self.assertIsNotNone(outcome)
        self.assertEqual(record["returncode"], 0)

    def test_main_actual_stdout_flush_exact_deadline_rejects(self):
        outcome, record = self.flushed_boundary(0)
        self.assertIsNone(outcome)
        self.assertEqual(record["returncode"], 1)

    def test_main_actual_stdout_flush_after_deadline_rejects(self):
        outcome, record = self.flushed_boundary(250)
        self.assertIsNone(outcome)
        self.assertEqual(record["returncode"], 1)

    def test_original_main_real_stdout_flush_late_counterexample_preserved(self):
        outcome, record = self.flushed_boundary(250, original=True)
        self.assertIsNotNone(outcome)
        self.assertEqual(record["returncode"], 0)

    def terminal(self):
        remote = {"identity": {"machine": "synthetic-fixture-only"}}
        report = {"status": "PASSED", "closure": [], "remote_before": remote, "checks": {"fixture": True}}
        raw = B.wire(report)
        final = {"status": "PASSED", "closure": [], "report_sha256": B.digest(raw),
                 "deadline_ns": "1000", "final_monotonic_ns": "900"}
        command = {"returncode": 0, "finished_ns": 950, "timed_out": False,
                   "error": None, "cleanup_errors": []}
        return report, final, command, raw, remote, 1000, 999

    def test_synthetic_terminal_positive_is_only_parser_fixture(self):
        B.admit_business_terminal(*self.terminal())

    def test_report_pass_does_not_replace_process_cleanup_or_deadline(self):
        for field, value in (("returncode", 7), ("timed_out", True), ("error", {"fixture": True}),
                             ("cleanup_errors", [{"fixture": True}]), ("finished_ns", 1000)):
            with self.subTest(field=field):
                args = list(self.terminal())
                args[2][field] = value
                with self.assertRaises(ValueError):
                    B.admit_business_terminal(*args)

    def test_terminal_full_report_host_and_final_time_must_match(self):
        for mutation in ("hash", "host", "final", "now", "checks", "empty-checks", "closure"):
            with self.subTest(mutation=mutation):
                args = list(self.terminal())
                if mutation == "hash":
                    args[1]["report_sha256"] = "0" * 64
                elif mutation == "host":
                    args[4] = {"identity": {"machine": "different"}}
                elif mutation == "final":
                    args[1]["final_monotonic_ns"] = "1000"
                elif mutation == "now":
                    args[6] = 1000
                elif mutation == "checks":
                    args[0]["checks"] = {"fixture": False}
                elif mutation == "empty-checks":
                    args[0]["checks"] = {}
                else:
                    args[0]["closure"] = [{"fixture": True}]
                with self.assertRaises(ValueError):
                    B.admit_business_terminal(*args)

    def test_cloud_material_rejected_before_ssh_or_business(self):
        bridge = self.bridge()
        material = {"schema": B.SCHEMA + ".worker-material", "status": "PREPARED_NOT_BUSINESS_QUALIFIED",
                    "ready_for_business": False, "cloud_bundle_only": True}
        path = write(self.root / "material.json", B.wire(material))
        bridge.args.worker_material = path
        bridge.args.worker_material_sha256 = B.digest(path.read_bytes())
        bridge.args.business_output = self.root / "never-created"
        bridge.args.campaign = "fixture-only"
        bridge.held = SimpleNamespace(read=lambda *args: path.read_bytes())
        bridge.d = SimpleNamespace(document=B.document)
        with mock.patch.object(bridge, "command", side_effect=AssertionError("must not execute")):
            with self.assertRaisesRegex(ValueError, "Worker material"):
                bridge.consume()

    def test_closed_binding_rejects_unknown_profile_and_missing_source(self):
        ident = {"head": "1" * 40, "tree": "2" * 40, "parents": ["3" * 40]}
        value = {"schema": B.SCHEMA + ".binding", "ready": True,
                 "foundation_profile": "private-local-ssh-v1",
                 **{key: ident for key in ("core", "runtime", "carrier")},
                 "sources": {name: {"bytes": 1, "sha256": "4" * 64} for name in B.SOURCE_NAMES}}
        self.assertEqual(B.checked_binding(B.wire(value)), value)
        value["foundation_profile"] = "implicit-any-host"
        with self.assertRaises(ValueError):
            B.checked_binding(B.wire(value))
        value["foundation_profile"] = "github-disposable-ssh-v1"
        value["sources"].pop(next(iter(value["sources"])))
        with self.assertRaises(ValueError):
            B.checked_binding(B.wire(value))

    def test_template_failure_retains_partial_caller_custody(self):
        bundle = self.root / "bundle"
        bundle.mkdir(mode=0o700)
        source = write(bundle / "first.py", b"invalid Python !!\n")
        template = {"schema": K.SCHEMA + ".template", "ready": True,
            "foundation_profile": "private-local-ssh-v1",
            "carrier_selection": "actual-original-v4-carrier-raw-commit",
            "core": {"head": "1" * 40, "tree": "2" * 40, "parents": ["3" * 40]},
            "runtime": {"head": "1" * 40, "tree": "2" * 40, "parents": ["3" * 40]},
            "sources": {"first.py": pin(source.read_bytes())}}
        path = write(self.root / "template.json", K.wire(template))
        fixed, before = {}, {}
        with mock.patch.object(K, "NAMES", {"first.py"}):
            with self.assertRaises(SyntaxError):
                K.template(bundle, path, fixed, before)
        self.assertEqual(set(fixed), {"template"})
        self.assertEqual(before["first.py"][0], source.read_bytes())
        self.assertEqual(K.read(source), before["first.py"])


class ObservedResult(unittest.TextTestResult):
    def startTest(self, test):
        need(time.monotonic_ns() < DEADLINE_NS, "finite control deadline")
        EVENTS.append({"kind": "start", "id": test.id(), "monotonic_ns": time.monotonic_ns()})
        super().startTest(test)

    def stopTest(self, test):
        super().stopTest(test)
        EVENTS.append({"kind": "terminal", "id": test.id(), "monotonic_ns": time.monotonic_ns()})
        need(time.monotonic_ns() < DEADLINE_NS, "finite control deadline")


def flatten(suite):
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from flatten(test)
        else:
            yield test


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--deadline-ns", type=int)
    args = parser.parse_args()
    need(sys.flags.isolated and sys.dont_write_bytecode and sys.platform == "linux"
         and os.getuid() == os.geteuid() > 0, "actual unprivileged Linux Python -I -B required")
    started = time.monotonic_ns()
    global DEADLINE_NS, OUTPUT, B, E, K
    DEADLINE_NS = args.deadline_ns or started + 180_000_000_000
    need(started < DEADLINE_NS <= started + 180_000_000_000, "finite deadline must not extend 180")
    OUTPUT = args.output.absolute()
    need(OUTPUT.resolve(strict=False) == OUTPUT and OUTPUT.parent.is_dir() and not OUTPUT.exists(),
         "fresh private metadata output required")
    OUTPUT.mkdir(mode=0o700)
    (OUTPUT / "fixtures").mkdir(mode=0o700)
    before, modules = {}, {}
    report = {"schema": "hepta.audit.selected-installation-bridge-metadata-controls.v1",
              "status": "STARTED", "started_ns": started, "deadline_ns": DEADLINE_NS,
              "actual_python": {"executable": sys.executable, "version": sys.version},
              "project_executions": 0, "ssh_executions": 0, "mcp_executions": 0,
              "native_product_elf_executions": 0, "cargo_executions": 0, "device_executions": 0,
              "synthetic_terminal_is_business_qualification": False,
              "closure": [], "error": None}
    stream = io.StringIO()
    fields = ("st_dev", "st_ino", "st_uid", "st_gid", "st_mode", "st_nlink",
              "st_size", "st_mtime_ns", "st_ctime_ns")
    try:
        for index, (name, expected) in enumerate(PINS.items()):
            path = args.bundle.absolute() / name
            raw = path.read_bytes()
            info = path.lstat()
            before[name] = (raw, tuple(getattr(info, field) for field in fields))
            need(pin(raw) == expected and path.resolve(strict=True) == path
                 and stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                 and not info.st_mode & 0o7022, "exact complete candidate input required")
            ast.parse(raw, filename=str(path))
            spec = importlib.util.spec_from_file_location("_bridge_control_source_" + str(index), path)
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            modules[spec.name] = module
            spec.loader.exec_module(module)
        B, E, K = (modules["_bridge_control_source_" + str(index)] for index in range(3))
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(Controls)
        ids = [test.id() for test in flatten(suite)]
        need(len(ids) == len(set(ids)) and ids, "unique natural discovery required")
        report["discovered"] = ids
        result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=ObservedResult).run(suite)
        report.update(tests_run=result.testsRun,
            failures=[test.id() for test, _ in result.failures],
            errors=[test.id() for test, _ in result.errors],
            skipped=[test.id() for test, _ in result.skipped],
            expected_failures=[test.id() for test, _ in result.expectedFailures],
            unexpected_successes=[test.id() for test in result.unexpectedSuccesses])
        need(result.wasSuccessful() and result.testsRun == len(ids)
             and not result.skipped and not result.expectedFailures and not result.unexpectedSuccesses
             and [row["id"] for row in EVENTS if row["kind"] == "start"] == ids
             and [row["id"] for row in EVENTS if row["kind"] == "terminal"] == ids,
             "finite metadata controls did not all complete")
        report["status"] = "PASS_METADATA_CONTROLS_ONLY"
    except BaseException as error:
        report.update(status="FAIL", error=repr(error), traceback=traceback.format_exc())
    finally:
        for name, (raw, physical) in before.items():
            try:
                path = args.bundle.absolute() / name
                after = path.lstat()
                need(path.read_bytes() == raw and tuple(getattr(after, field) for field in fields) == physical,
                     "candidate input changed")
            except BaseException as error:
                report["closure"].append({"source": name, "error": repr(error)})
        for name, module in reversed(tuple(modules.items())):
            try:
                need(sys.modules.get(name) is module, "control module identity changed")
                sys.modules.pop(name)
            except BaseException as error:
                report["closure"].append({"module": name, "error": repr(error)})
        report["finished_ns"] = time.monotonic_ns()
        if report["closure"] or report["finished_ns"] >= DEADLINE_NS:
            report["status"] = "FAIL"
        write(OUTPUT / "TESTS.stderr", stream.getvalue().encode())
        write(OUTPUT / "EVENTS.json", wire(EVENTS))
        originals = wire({"schema": report["schema"] + ".originals",
                          "scope": "metadata-fixtures-only", "tests": CONTROL_ORIGINALS})
        write(OUTPUT / "CONTROL_ORIGINALS.json", originals)
        report["control_originals"] = pin(originals)
        write(OUTPUT / "REPORT.json", wire(report))
    print(json.dumps({"status": report["status"], "report": pin((OUTPUT / "REPORT.json").read_bytes()),
                      "tests_run": report.get("tests_run", 0)}, sort_keys=True))
    return 0 if report["status"] == "PASS_METADATA_CONTROLS_ONLY" and time.monotonic_ns() < DEADLINE_NS else 1


if __name__ == "__main__":
    raise SystemExit(main())
