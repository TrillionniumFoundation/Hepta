"""Admission controls; these fixtures never qualify a package or parent."""
from __future__ import annotations

import argparse
import copy
from hashlib import sha1, sha256
import importlib.util
import json
import os
from pathlib import Path
import shutil
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "tools/qualify_hia_installed_workspace_retained.py"
spec = importlib.util.spec_from_file_location("installed_workspace_observer_controls", PATH)
q = importlib.util.module_from_spec(spec)
spec.loader.exec_module(q)


def blob(raw):
    return sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


class PhysicalControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="workspace-admission-control-")
        self.root = Path(self.temporary.name)
        self.path = self.root / "ordinary"
        self.path.write_bytes(b"complete original bytes\n")
        self.path.chmod(0o600)

    def tearDown(self):
        self.temporary.cleanup()

    def test_complete_bytes_narrow_second_bound_and_terminal_readback(self):
        captured = q.Captures()
        row = captured.file(self.path)
        self.assertEqual(captured.file(self.path, maximum=64, mode=0o600, raw=True), self.path.read_bytes())
        self.assertEqual(row["sha256"], sha256(self.path.read_bytes()).hexdigest())
        self.assertTrue(captured.unchanged()["full_bytes_and_physical_unchanged"])

    def test_same_size_changed_bytes_are_sticky_even_after_restore(self):
        original = self.path.read_bytes(); before = self.path.stat()
        captured = q.Captures(); captured.file(self.path)
        self.path.write_bytes(bytes([original[0] ^ 1]) + original[1:])
        os.utime(self.path, ns=(before.st_atime_ns, before.st_mtime_ns))
        with self.assertRaisesRegex(ValueError, "changed after admission"):
            captured.unchanged()
        self.path.write_bytes(original)
        with self.assertRaisesRegex(ValueError, "previously failed"):
            captured.unchanged()

    def test_same_bytes_replacement_inode_is_rejected(self):
        original = self.path.read_bytes()
        captured = q.Captures(); captured.file(self.path)
        replacement = self.root / "new"; replacement.write_bytes(original); replacement.chmod(0o600)
        os.replace(replacement, self.path)
        with self.assertRaisesRegex(ValueError, "changed after admission"):
            captured.unchanged()

    def test_ordinary_mode_change_is_rejected(self):
        captured = q.Captures(); captured.file(self.path)
        self.path.chmod(0o400)
        with self.assertRaisesRegex(ValueError, "mode differs"):
            captured.unchanged()

    def test_group_writable_input_is_rejected(self):
        self.path.chmod(0o620)
        with self.assertRaisesRegex(ValueError, "writable mode"):
            q.Captures().file(self.path)

    def test_hardlinks_are_only_explicit_for_complete_package(self):
        alias = self.root / "alias"; os.link(self.path, alias)
        with self.assertRaisesRegex(ValueError, "hardlink"):
            q.Captures().file(self.path)
        captured = q.Captures(); captured.file(self.path, multiple_links=True)
        self.assertEqual(captured.unchanged()["files"], 1)
        alias.unlink()
        with self.assertRaisesRegex(ValueError, "changed after admission"):
            captured.unchanged()

    def test_ancestor_symlink_and_final_symlink_refuse(self):
        link = self.root / "dir-link"; link.symlink_to(self.root, target_is_directory=True)
        final = self.root / "file-link"; final.symlink_to(self.path)
        for path in (link / "ordinary", final):
            with self.subTest(path=path.name), self.assertRaises(OSError):
                q.Captures().file(path)

    def test_fifo_refuses_without_blocking(self):
        fifo = self.root / "pipe"; os.mkfifo(fifo, 0o600)
        with self.assertRaisesRegex(ValueError, "regular file"):
            q.Captures().file(fifo)

    def test_empty_original_log_is_fully_read(self):
        self.path.write_bytes(b"")
        captured = q.Captures(); row = captured.file(self.path)
        self.assertEqual(row["bytes"], 0)
        self.assertEqual(row["sha256"], sha256(b"").hexdigest())
        captured.unchanged()

    def test_read_bound_rejects_bool_float_and_oversize(self):
        for bound in (True, 1.0, 0, (512 << 20) + 1):
            with self.subTest(bound=bound), self.assertRaises(ValueError):
                q.Captures().file(self.path, maximum=bound)
        with self.assertRaisesRegex(ValueError, "bounded regular"):
            q.Captures().file(self.path, maximum=1)

    def test_directory_rejects_added_member(self):
        captured = q.Captures(); captured.directory(self.root, [self.path.name])
        (self.root / "extra").write_bytes(b"not a package member")
        with self.assertRaisesRegex(ValueError, "inventory differs"):
            captured.unchanged()

    def test_directory_add_then_remove_is_not_erased(self):
        captured = q.Captures(); captured.directory(self.root, [self.path.name])
        extra = self.root / "extra"; extra.write_bytes(b"changed"); extra.unlink()
        with self.assertRaisesRegex(ValueError, "changed after admission"):
            captured.unchanged()

    def test_directory_duplicate_and_traversing_names_refuse(self):
        for names in (["ordinary", "ordinary"], ["../ordinary"], ["."]):
            with self.subTest(names=names), self.assertRaises(ValueError):
                q.Captures().directory(self.root, names)


class RetainedSourceControls(unittest.TestCase):
    def test_exact_original_modules_preserve_all_45_method_bodies(self):
        captured = q.Captures()
        ids, rows = q.original_test_ids(ROOT, captured)
        self.assertEqual(len(ids), 45)
        self.assertEqual([len(row["ids"]) for row in rows], [16, 8, 21])
        self.assertTrue(all(row["git_blob"] == declared[2] for row, declared in zip(rows, q.TESTS)))
        captured.unchanged()

    def test_whitespace_change_in_original_test_is_rejected_before_import(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); (root / "tests").mkdir()
            for module, _, _ in q.TESTS:
                relative = module.replace(".", "/") + ".py"
                shutil.copyfile(ROOT / relative, root / relative)
            path = root / (q.TESTS[0][0].replace(".", "/") + ".py")
            path.write_bytes(path.read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "retained test module was changed"):
                q.original_test_ids(root, q.Captures())

    def test_source_byte_map_rejects_wrong_blob_even_with_clean_git_metadata(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path = root / "source.py"; path.write_bytes(b"actual bytes\n"); path.chmod(0o644)
            head, tree = "a" * 40, "b" * 40
            table = b"100644 blob " + blob(b"other bytes\n").encode() + b"\tsource.py\0"
            def fixture_git(_root, *argv):
                return {("rev-parse", "HEAD"): (head + "\n").encode(),
                        ("rev-parse", "HEAD^{tree}"): (tree + "\n").encode(),
                        ("status", "--porcelain", "--untracked-files=no"): b"",
                        ("ls-tree", "-rz", "--full-tree", "HEAD"): table}[argv]
            with patch.object(q, "git", side_effect=fixture_git), self.assertRaisesRegex(ValueError, "full bytes differ"):
                q.source_inventory(root, (head, tree), q.Captures())

    def test_same_source_head_with_other_tree_refuses_before_files(self):
        with patch.object(q, "git", side_effect=[(q.HEPTA[0] + "\n").encode(), b"0" * 40 + b"\n"]), \
             self.assertRaisesRegex(ValueError, "head/tree differs"):
            q.source_inventory(Path("/not-read"), q.HEPTA, q.Captures())

    def test_duplicate_json_and_nonfinite_values_refuse(self):
        for raw in (b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":Infinity}'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                q.parse(raw)

    def test_digest_and_absolute_path_types_are_strict(self):
        for value in (True, 0, "A" * 64, "a" * 63, "a" * 65):
            with self.subTest(value=value), self.assertRaises(ValueError):
                q.exact_sha(value)
        for value in (True, "relative", "/tmp/../different"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                q.absolute(value)


class BindingControls(unittest.TestCase):
    def fixture(self, folder, installed_raw=None):
        folder = Path(folder)
        raw = b"\x7fELF\x02\x01\x01" + bytes(57)
        generated = folder / "generated"; generated.write_bytes(raw); generated.chmod(0o700)
        installed = folder / "installed"; installed.write_bytes(raw if installed_raw is None else installed_raw); installed.chmod(0o500)
        class Neutral:
            setups = 0
            @classmethod
            def setUpClass(cls):
                cls.setups += 1
                cls.executable = generated
        return Neutral, generated, installed

    def test_original_setup_once_then_tests_select_the_installed_path(self):
        with tempfile.TemporaryDirectory() as folder:
            cls, generated, installed = self.fixture(folder)
            captures, rows = q.Captures(), []
            original = q.bind_pipeline_class(cls, installed, captures, rows)
            cls.setUpClass()
            self.assertEqual(cls.setups, 1)
            self.assertEqual(cls.executable, installed)
            self.assertEqual(rows[0]["normal_generated"], str(generated))
            self.assertTrue(rows[0]["before_first_native_case"])
            captures.unchanged()
            cls.setUpClass = original

    def test_different_installed_bytes_refuse_before_any_business_case(self):
        with tempfile.TemporaryDirectory() as folder:
            cls, generated, installed = self.fixture(folder, b"other bytes")
            rows = []; q.bind_pipeline_class(cls, installed, q.Captures(), rows)
            with self.assertRaisesRegex(ValueError, "differs from installed"):
                cls.setUpClass()
            self.assertEqual(cls.executable, generated)
            self.assertEqual(rows, [])

    def test_equal_nonelf_bytes_cannot_be_promoted(self):
        with tempfile.TemporaryDirectory() as folder:
            cls, generated, installed = self.fixture(folder)
            generated.write_bytes(b"same non ELF"); installed.chmod(0o600); installed.write_bytes(b"same non ELF"); installed.chmod(0o500)
            rows = []; q.bind_pipeline_class(cls, installed, q.Captures(), rows)
            with self.assertRaisesRegex(ValueError, "native ELF"):
                cls.setUpClass()
            self.assertEqual(rows, [])

    def test_original_setup_failure_is_not_skipped(self):
        class Refusal:
            @classmethod
            def setUpClass(cls):
                raise RuntimeError("original setup failed")
        rows = []; q.bind_pipeline_class(Refusal, Path("/not-opened"), q.Captures(), rows)
        with self.assertRaisesRegex(RuntimeError, "original setup failed"):
            Refusal.setUpClass()
        self.assertEqual(rows, [])

    def test_missing_or_nonclassmethod_setup_cannot_be_injected(self):
        for cls in (type("Missing", (), {}), type("Other", (), {"setUpClass": lambda self: None})):
            with self.subTest(cls=cls), self.assertRaises(ValueError):
                q.bind_pipeline_class(cls, Path("/not-opened"), q.Captures(), [])

    def test_skip_error_expected_failure_and_missing_case_are_not_pass(self):
        def result():
            return types.SimpleNamespace(testsRun=45, errors=[], failures=[], skipped=[], expectedFailures=[],
                                         unexpectedSuccesses=[], wasSuccessful=lambda: True)
        self.assertTrue(q.closed_suite_result(result(), 45))
        for field in ("errors", "failures", "skipped", "expectedFailures", "unexpectedSuccesses"):
            value = result(); setattr(value, field, ["original anomaly"])
            self.assertFalse(q.closed_suite_result(value, 45), field)
        value = result(); value.testsRun = 44
        self.assertFalse(q.closed_suite_result(value, 45))


class OwnerControls(unittest.TestCase):
    def setUp(self):
        self.request = {"qualification_seconds": 1800, "cleanup_seconds": 3,
                        "started_ns": 123, "deadline_ns": 1800_000_000_123}
        self.raw = q.encoded(self.request)
        self.result = {"schema": "hepta.hia.selfhost-process-owner.v1", "request_sha256": sha256(self.raw).hexdigest(),
            "implementation_sha256": q.OWNER_SHA256, "supervisor_pid": 1234, "status": "OWNED_PROCESS_COMPLETED",
            "qualification_seconds": 1800, "cleanup_seconds": 3,
            "returncode": 0, "timed_out": False, "exit_observed_before_deadline": True,
            "subreaper_enabled": True, "event_overflow": False,
            "cleanup": {"complete": True, "observed_echild": True, "deadline_exceeded": False,
                        "leader_reaped": True, "errors": [], "remaining_direct_children": [], "elapsed_ns": 1000}}

    def check(self, result=None, raw=None):
        return q.checked_owner_result(self.result if result is None else result,
                                      self.raw if raw is None else raw, 1234, 0)

    def test_exact_fixed_workspace_budget_and_terminal_shape(self):
        self.assertTrue(self.check())
        self.assertTrue(q.owner_cleanup_closed(self.result))

    def test_only_explicit_tool_and_interpreter_environment_is_forwarded(self):
        supplied = {"PATH": "/usr/bin", "LD_LIBRARY_PATH": "/private/python/lib", "LANG": "C",
                    "UNRELATED_CREDENTIAL": "fixture-value", "PYTHONPATH": "/unadmitted",
                    "HEPTA_HIA_CORE_MODULE_GRAPH_COLD_REPORT": "/other/cold.json", "SSH_AUTH_SOCK": "/other/socket"}
        with patch.dict(os.environ, supplied, clear=True):
            actual = q.workspace_environment()
        self.assertEqual(actual, {"PATH": "/usr/bin", "LD_LIBRARY_PATH": "/private/python/lib",
                                  "LANG": "C", "PYTHONDONTWRITEBYTECODE": "1"})

    def test_cold_or_extended_budget_is_not_workspace_authority(self):
        for key, value in (("qualification_seconds", 180), ("qualification_seconds", 1801),
                           ("qualification_seconds", 1800.0), ("cleanup_seconds", True),
                           ("cleanup_seconds", 4), ("deadline_ns", self.request["deadline_ns"] + 1)):
            request = dict(self.request); request[key] = value; raw = q.encoded(request)
            result = copy.deepcopy(self.result); result["request_sha256"] = sha256(raw).hexdigest()
            with self.subTest(key=key, value=value), self.assertRaisesRegex(ValueError, "budget differs"):
                self.check(result, raw)

    def test_result_cannot_relabel_original_request_budget(self):
        for key, value in (("qualification_seconds", 180), ("qualification_seconds", 1800.0),
                           ("cleanup_seconds", 4), ("cleanup_seconds", True)):
            result = copy.deepcopy(self.result); result[key] = value
            with self.subTest(key=key, value=value), self.assertRaisesRegex(ValueError, "result budget differs"):
                self.check(result)

    def test_boolean_exit_and_unobserved_deadline_are_not_success(self):
        for key, value in (("returncode", False), ("timed_out", True), ("exit_observed_before_deadline", False),
                           ("subreaper_enabled", 1), ("event_overflow", True)):
            result = copy.deepcopy(self.result); result[key] = value
            self.assertFalse(self.check(result), key)

    def test_owner_wrong_request_source_pid_is_rejected(self):
        for key, value in (("request_sha256", "0" * 64), ("implementation_sha256", "0" * 64),
                           ("supervisor_pid", 1235), ("supervisor_pid", True)):
            result = copy.deepcopy(self.result); result[key] = value
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "identity differs"):
                self.check(result)

    def test_unconfirmed_cleanup_never_becomes_known_success(self):
        self.assertFalse(q.owner_cleanup_closed(None))
        for key, value in (("complete", False), ("observed_echild", False), ("deadline_exceeded", True),
                           ("leader_reaped", False), ("errors", ["unknown"]), ("remaining_direct_children", [77]),
                           ("elapsed_ns", 3_000_000_001), ("elapsed_ns", False)):
            result = copy.deepcopy(self.result); result["cleanup"][key] = value
            self.assertFalse(self.check(result), key)
            self.assertFalse(q.owner_cleanup_closed(result), key)

    def test_actual_original_owner_reaps_early_source_refusal(self):
        # Real Linux subreaper and child; no product source/parent is fabricated,
        # and the child must fail before loading any HIA/native test or image.
        with tempfile.TemporaryDirectory(prefix="workspace-owner-control-") as folder:
            root = Path(folder); hepta = root / "source"; (hepta / "tools").mkdir(parents=True)
            runtime = root / "runtime"; runtime.mkdir()
            parent_dir = root / "parent"; parent_dir.mkdir()
            owner = (ROOT / q.OWNER_PATH).read_bytes()
            self.assertEqual(sha256(owner).hexdigest(), q.OWNER_SHA256)
            (hepta / q.OWNER_PATH).write_bytes(owner)
            output = root / "observation"
            args = argparse.Namespace(hepta=hepta, runtime_source=runtime,
                parent_report=parent_dir / "absent-parent.json", parent_report_sha256="0" * 64,
                observer_sha256=sha256(PATH.read_bytes()).hexdigest(), output=output)
            with patch.object(q, "git", return_value=owner):
                self.assertEqual(q.launch(args), 1)
            summary = q.parse((output / "SUMMARY.json").read_bytes())
            self.assertEqual(summary["status"], "FAILED")
            terminal = summary["owner_result"]
            self.assertTrue(q.owner_cleanup_closed(terminal))
            self.assertEqual(terminal["status"], "QUALIFICATION_FAILED")
            self.assertEqual(terminal["returncode"], 1)
            self.assertTrue(terminal["exit_observed_before_deadline"])
            child = q.parse((output / "qualification/RESULT.json").read_bytes())
            self.assertEqual(child["status"], "FAILED")
            self.assertIn("Git source identity unavailable", child["error"]["message"])
            self.assertNotIn("tests", child)
            self.assertEqual(summary["scope"]["new_MCP_or_model_calls"], 0)
            evidence = os.environ.get("HEPTA_INSTALLED_WORKSPACE_CONTROL_EVIDENCE")
            if evidence is not None:
                retained = Path(evidence)
                self.assertTrue(retained.is_absolute())
                shutil.copytree(output, retained / "neutral-owner-early-refusal")


if __name__ == "__main__":
    unittest.main()
