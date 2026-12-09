"""Current custody and exact six-case historical branch retention controls."""
import ast
from contextlib import redirect_stdout
from copy import deepcopy
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import qualify_hia_native_default_retained_controls as retained


class NativeDefaultRetainedControlsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        capture = retained.custody.Capture(retained.ROOT)
        cls.profile, cls.historical = retained.inputs(capture)
        cls.physical = {name: raw for name, (raw, _) in capture.rows.items()}
        capture.verify()

    def fixture(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-native-default-current-control-")
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name).resolve()
        for name, raw in self.physical.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)
        return root

    def test_all_six_exact_git_predecessors_and_current_eleven_controls_are_retained(self):
        self.assertEqual(len(self.historical), 16)
        self.assertEqual(sum(bool(row["edits"]) for row in self.profile["source_relations"].values()), 9)
        ids = retained.validate_scope(self.physical, self.historical, self.profile)
        self.assertEqual(ids, self.profile["selected_test_ids"])
        self.assertEqual(len(ids), 6)
        self.assertEqual(len(self.profile["current_unchanged_test_ids"]), 11)
        for name, raw in self.historical.items():
            row = self.profile["source_relations"][name]
            self.assertEqual(retained.pin(raw), row["before"])
            self.assertEqual(retained.blob(raw), row["branch_git_blob"])
            self.assertEqual(retained.engine.project(raw, row, reverse=False), self.physical[name])

    def test_every_current_input_and_observer_dependency_is_physically_captured(self):
        root = self.fixture()
        capture = retained.custody.Capture(root)
        profile, original = retained.inputs(capture)
        self.assertEqual(original, self.historical)
        self.assertEqual(set(capture.rows), {retained.SELF, retained.PROFILE,
                                            *retained.NAMES, *retained.DEPENDENCIES})
        self.assertEqual(profile["shipping_source_members_added"], 0)
        self.assertEqual(profile["native_source_members_added"], 0)
        self.assertIs(profile["native_execution_claimed"], False)
        self.assertIs(profile["current_product_qualification_granted"], False)
        capture.verify()

    def test_complete_authority_cannot_be_relabelled_reordered_or_partly_selected(self):
        root = self.fixture()
        path = root / retained.PROFILE
        mutations = []
        for key in ("branch_commit", "current_source_commit", "scope"):
            value = deepcopy(self.profile)
            value[key] += "x"
            mutations.append(retained.canonical(value))
        value = deepcopy(self.profile)
        value["source_relations"].pop(retained.CONTROL)
        mutations.extend((retained.canonical(value), path.read_bytes() + b"\n"))
        for raw in mutations:
            with self.subTest(size=len(raw)):
                path.write_bytes(raw)
                with self.assertRaises(ValueError):
                    retained.inputs(retained.custody.Capture(root))

    def test_all_sixteen_physical_sources_refuse_changed_and_missing_bytes(self):
        root = self.fixture()
        for name in retained.NAMES:
            path = root / name
            for missing in (False, True):
                with self.subTest(path=name, missing=missing):
                    if missing:
                        path.unlink()
                    else:
                        path.write_bytes(self.physical[name] + b"\n")
                    with self.assertRaises((ValueError, OSError)):
                        retained.inputs(retained.custody.Capture(root))
                    path.write_bytes(self.physical[name])

    def test_old_branch_bytes_cannot_be_relabelled_as_the_current_physical_source(self):
        root = self.fixture()
        for name, raw in self.historical.items():
            if raw == self.physical[name]:
                continue
            with self.subTest(path=name):
                path = root / name
                path.write_bytes(raw)
                with self.assertRaises(ValueError):
                    retained.inputs(retained.custody.Capture(root))
                path.write_bytes(self.physical[name])

    def test_false_or_incomplete_inverse_cannot_recreate_an_unreviewed_branch(self):
        for name, row in self.profile["source_relations"].items():
            if not row["edits"]:
                continue
            for kind in ("delete", "offset", "bytes", "git"):
                value = deepcopy(row)
                if kind == "delete":
                    value["edits"].pop()
                elif kind == "offset":
                    value["edits"][0]["new_offset"] += 1
                elif kind == "bytes":
                    value["edits"][0]["old_hex"] += "00"
                else:
                    value["branch_git_blob"] = "0" * 40
                with self.subTest(path=name, kind=kind), self.assertRaises(ValueError):
                    retained.predecessor(self.physical[name], value)

    def test_branch_methods_cannot_disappear_or_be_replaced_by_other_case_ids(self):
        for kind in ("remove", "reorder", "duplicate", "other"):
            value = deepcopy(self.profile)
            ids = value["selected_test_ids"]
            if kind == "remove":
                ids.pop()
            elif kind == "reorder":
                ids.reverse()
            elif kind == "duplicate":
                ids[-1] = ids[0]
            else:
                ids[-1] += "_substitute"
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                retained.validate_scope(self.physical, self.historical, value)

    def test_original_current_assertions_and_sealed_owner_checks_stay_exact(self):
        changed = dict(self.physical)
        changed[retained.CONTROL] = changed[retained.CONTROL].replace(b"self.assertTrue(", b"self.assertFalse(", 1)
        with self.assertRaisesRegex(ValueError, "existing current control"):
            retained.validate_scope(changed, self.historical, self.profile)
        changed = dict(self.physical)
        name = "hepta/hia_agent_runner.py"
        tree = ast.parse(changed[name])
        function = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                        and node.name == "_sealed_native_functions")
        function.body.append(ast.Pass())
        changed[name] = ast.unparse(tree).encode()
        with self.assertRaisesRegex(ValueError, "historical native owner body"):
            retained.validate_scope(changed, self.historical, self.profile)

    def test_terminal_current_bytes_modes_and_replaced_inodes_are_refused(self):
        names = (retained.PROFILE, retained.SELF, "tests/hia_native_default_source_history.py",
                 "tests/fixtures/hia_reference_profile_current_sources.json", "tools/hia_wheel_backend.py",
                 "tests/test_hia_execution_budget_native.py")
        root = self.fixture()
        for name in names:
            for kind in ("bytes", "mode", "inode"):
                capture = retained.custody.Capture(root)
                retained.inputs(capture)
                path = root / name
                if kind == "bytes":
                    path.write_bytes(self.physical[name] + b"\n")
                elif kind == "mode":
                    path.chmod(0o600)
                else:
                    replacement = path.with_name(path.name + ".replacement")
                    replacement.write_bytes(self.physical[name])
                    replacement.replace(path)
                with self.subTest(path=name, kind=kind), self.assertRaises(ValueError):
                    capture.verify()
                path.write_bytes(self.physical[name])
                path.chmod(0o644)

    def test_no_partial_duplicate_skip_or_expected_failure_can_pass(self):
        expected = self.profile["selected_test_ids"]
        report = dict(started=list(expected), ended=list(expected), tests_run=6,
                      failures=0, errors=0, skips=0, expected_failures=0, unexpected_successes=0)
        self.assertTrue(retained.complete_results(report, expected))
        for key in ("failures", "errors", "skips", "expected_failures", "unexpected_successes"):
            for value in (1, False):
                with self.subTest(key=key, value=value):
                    self.assertFalse(retained.complete_results({**report, key: value}, expected))
        for key in ("started", "ended"):
            for ids in (expected[:-1], expected[::-1], [*expected[:-1], expected[0]]):
                self.assertFalse(retained.complete_results({**report, key: ids}, expected))
        self.assertFalse(retained.complete_results({**report, "tests_run": True}, expected))

    def test_actual_original_six_methods_execute_without_rewriting_the_source_tree(self):
        with tempfile.TemporaryDirectory(prefix="hia-native-default-original-six-") as directory:
            with redirect_stdout(io.StringIO()):
                report = retained.qualify(retained.ROOT, Path(directory)/"result")
            self.assertTrue(report["passed"])
            self.assertEqual(report["historical"]["started"], self.profile["selected_test_ids"])
            self.assertEqual(report["historical"]["tests_run"], 6)
            self.assertEqual(report["existing_current_controls_preserved"], 11)
            self.assertIs(report["physical_capture_rewritten"], False)
            self.assertIs(report["current_product_qualification_granted"], False)

    def test_late_historical_fixture_change_cannot_publish_a_pass(self):
        run = retained.subprocess.run
        def changed(arguments, **kwargs):
            result = run(arguments, **kwargs)
            fixture = Path(arguments[6])
            path = fixture / retained.CONTROL
            path.write_bytes(path.read_bytes() + b"\n")
            return result
        with tempfile.TemporaryDirectory(prefix="hia-native-default-late-fixture-") as directory:
            output = Path(directory)/"result"
            with patch.object(retained.subprocess, "run", changed), self.assertRaises(ValueError):
                retained.qualify(retained.ROOT, output)
            self.assertFalse((output/"report.json").exists())

    def test_nonzero_process_cannot_publish_a_successful_case_report(self):
        run = retained.subprocess.run
        def failed(arguments, **kwargs):
            result = run(arguments, **kwargs)
            result.returncode = 1
            return result
        with tempfile.TemporaryDirectory(prefix="hia-native-default-bad-process-") as directory:
            with patch.object(retained.subprocess, "run", failed), self.assertRaises(ValueError):
                retained.qualify(retained.ROOT, Path(directory)/"result")


if __name__ == "__main__":
    unittest.main()
