"""Finite interface controls for original native production; no product qualification."""
from __future__ import annotations
import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

from tools import hia_current_worker_production as production
from tools import hia_current_release_source_view as sv
from tools import hia_selfhost_process_owner as owner


def common_fixture():
    python = Path(sys.executable).resolve(strict=True)
    return {
        "schema": production.preparation.COMMON_SCHEMA,
        "context": {"path": "/fixture/context.json", "bytes": 1, "sha256": "1" * 64},
        "expected_core": {"head": "a" * 40, "tree": "b" * 40, "parent": "c" * 40},
        "compiler": {"path": "/fixture/compiler.bin", "bytes": 1, "sha256": "2" * 64},
        "cold_report": {"path": "/fixture/cold.json", "bytes": 1, "sha256": "3" * 64},
        "tools": {"python": {"path": str(python), "bytes": python.stat().st_size,
                             "sha256": sha256(python.read_bytes()).hexdigest()}},
        "environment": {"HOME": os.environ["HOME"], "GIT_OPTIONAL_LOCKS": "0",
                        "PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin"},
    }


def references_fixture(common):
    refs = {task: {"path": "/fixture/" + task + "/REPORT.json", "bytes": 1,
                   "sha256": sha256(task.encode()).hexdigest()} for task in production.TASKS}
    return {
        task: {"reference": refs[task],
               "spec": {"schema": production.SCHEMA, "task": task, "common": common,
                        "dependencies": {name: refs[name] for name in production.DEPENDENCIES[task]}},
               "result": {"task": task, "build_root": "/fixture/" + task + "/production/native",
                          "original_report": {"path": "/fixture/" + task + "/BUILD.json",
                                              "bytes": 1, "sha256": "4" * 64}}}
        for task in production.TASKS
    }


class CurrentProductionProtocolTests(unittest.TestCase):
    def test_complete_configuration_preserves_all_eight_original_reader_interfaces(self):
        common = common_fixture()
        rows = references_fixture(common)
        actual = production.configurations(common, rows)
        self.assertEqual(tuple(actual), ("store", "prerequisites", "mcp", "nominal", "safe",
                                         "core", "typed", "service"))
        for kind, config in actual.items():
            expected = {"compiler", "cold_report"}
            expected |= {"producers"} if kind in ("prerequisites", "mcp") else {"build_root"}
            expected |= {"nominal_root", "safe_root"} if kind == "core" else (
                {"nominal_root"} if kind == "typed" else set())
            self.assertEqual(set(config), expected)
            self.assertEqual(config["compiler"], common["compiler"])
            self.assertEqual(config["cold_report"], common["cold_report"])
        self.assertEqual(set(actual["prerequisites"]["producers"]),
                         {"owned-reference", "read-carrier", "artifact-capture"})
        self.assertEqual(set(actual["mcp"]["producers"]), {"base", "current-jobs"})
        for family in ("base", "current-jobs"):
            self.assertEqual(set(actual["mcp"]["producers"][family]), {"bridge", "audit", "service"})
            for role in ("bridge", "audit", "service"):
                self.assertEqual(actual["mcp"]["producers"][family][role],
                                 rows["mcp-" + family + "-" + role]["result"]["original_report"])
        self.assertEqual(actual["core"]["nominal_root"], actual["typed"]["nominal_root"])
        self.assertEqual(actual["core"]["nominal_root"], actual["nominal"]["build_root"])
        self.assertEqual(actual["core"]["safe_root"], actual["safe"]["build_root"])
        self.assertEqual(len(rows), 15)

    def test_dependencies_from_another_execution_or_incomplete_domain_are_refused(self):
        common = common_fixture()
        original = references_fixture(common)
        for missing in production.TASKS:
            with self.subTest(missing=missing):
                changed = copy.deepcopy(original)
                del changed[missing]
                with self.assertRaises(ValueError):
                    production.configurations(common, changed)
        for task in ("mcp-base-service", "mcp-current-jobs-service", "core", "typed"):
            for dependency in production.DEPENDENCIES[task]:
                with self.subTest(task=task, dependency=dependency):
                    changed = copy.deepcopy(original)
                    changed[task]["spec"]["dependencies"][dependency] = {
                        **changed[task]["spec"]["dependencies"][dependency],
                        "path": changed[task]["spec"]["dependencies"][dependency]["path"] + ".other-execution",
                    }
                    with self.assertRaises(ValueError):
                        production.configurations(common, changed)
        changed = copy.deepcopy(original)
        changed["mcp-base-service"]["spec"]["dependencies"]["mcp-base-bridge"] = (
            changed["mcp-current-jobs-bridge"]["reference"])
        with self.assertRaises(ValueError):
            production.configurations(common, changed)
        changed = copy.deepcopy(original)
        changed["store"]["spec"]["common"]["expected_core"]["head"] = "d" * 40
        with self.assertRaises(ValueError):
            production.configurations(common, changed)

    def test_task_request_rejects_ambient_or_missing_dependencies_before_construction(self):
        common = common_fixture()
        rows = references_fixture(common)
        for task, row in rows.items():
            with self.subTest(task=task):
                self.assertIs(production.task_shape(row["spec"]), row["spec"])
                changed = copy.deepcopy(row["spec"])
                changed["unrequested_builder"] = "another_module"
                with self.assertRaises(ValueError):
                    production.task_shape(changed)
                changed = copy.deepcopy(row["spec"])
                changed["dependencies"]["ambient"] = rows["store"]["reference"]
                with self.assertRaises(ValueError):
                    production.task_shape(changed)
        for task in ("mcp-base-service", "mcp-current-jobs-service", "core", "typed"):
            changed = copy.deepcopy(rows[task]["spec"])
            changed["dependencies"] = {}
            with self.assertRaises(ValueError):
                production.task_shape(changed)
        for task in ("", "current-jobs", "mcp-base-audit/../../core", True, 1):
            changed = copy.deepcopy(rows["store"]["spec"])
            changed["task"] = task
            with self.assertRaises(ValueError):
                production.task_shape(changed)
        changed = copy.deepcopy(rows["store"]["spec"])
        changed["common"]["environment"]["PYTHONPATH"] = "/fixture/ambient"
        with self.assertRaises(ValueError):
            production.task_shape(changed)

    def test_real_completed_owner_cannot_be_relabelled_as_a_producer(self):
        common = common_fixture()
        with tempfile.TemporaryDirectory(prefix="hia-production-protocol-") as temporary:
            base = Path(temporary).resolve(strict=True)
            output = base / "task"
            output.mkdir(mode=0o700)
            environment = {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C",
                           "HOME": os.environ["HOME"], "PYTHONDONTWRITEBYTECODE": "1",
                           "GIT_OPTIONAL_LOCKS": "0"}
            common["environment"] = environment
            spec = {"schema": production.SCHEMA, "task": "store", "common": common, "dependencies": {}}
            input_ref = sv.new_file(base / "INPUT.json", sv.wire(spec), mode=0o600)
            paths = {key: str(output / name) for key, name in (
                ("stdout_path", "stdout.bin"), ("stderr_path", "stderr.bin"),
                ("receipt_path", "owner.json"))}
            command = [sys.executable, "-I", "-S", "-B", "-c", "raise SystemExit(0)"]
            returned = owner.run_owned(command, cwd=production.ROOT, env=environment, **paths,
                                       qualification_seconds=180, cleanup_seconds=3)
            self.assertEqual(returned["status"], "OWNED_PROCESS_COMPLETED")
            self.assertTrue(returned["cleanup"]["complete"])
            self.assertTrue(returned["cleanup"]["observed_echild"])
            files = {**paths, "request": paths["receipt_path"] + ".request.json",
                     "owner_stdout": paths["receipt_path"] + ".stdout.log",
                     "owner_stderr": paths["receipt_path"] + ".stderr.log"}
            report = {"schema": production.SCHEMA, "task": "store",
                      "status": "PASS_CURRENT_PRODUCTION_TASK", "input": input_ref,
                      "preflight_completed": True, "error": None, "closure": [],
                      "owner_returned": returned,
                      "owner_files": {name: sv.pin(Path(path).read_bytes(), path)
                                      for name, path in files.items()},
                      **production.SCOPE}
            reference = sv.new_file(output / "REPORT.json", sv.wire(report), mode=0o600)
            binding = SimpleNamespace(capture=sv.Capture(), common=common)
            try:
                with self.assertRaisesRegex(ValueError, "owner argv/environment/path/implementation/budget differs"):
                    production.admit_task(binding, reference, "store")
            finally:
                binding.capture.close()
            sv.new_file(base / "PROBE_SCOPE.json", sv.wire({
                "actual_completed_process_owners": 1, "actual_native_producer_calls": 0,
                "wrong_completed_command_rejected": True, "installation_qualified": False}), mode=0o600)

    def test_scope_fields_do_not_inherit_installation_or_runtime_qualification(self):
        self.assertTrue(production.scope_is_closed(dict(production.SCOPE)))
        for name, expected in production.SCOPE.items():
            with self.subTest(field=name):
                changed = dict(production.SCOPE)
                del changed[name]
                self.assertFalse(production.scope_is_closed(changed))
                changed = dict(production.SCOPE)
                changed[name] = {"core": "unqualified"} if expected is None else not expected
                self.assertFalse(production.scope_is_closed(changed))


    def test_graph_preserves_full_task_windows_before_starting_any_child(self):
        import time
        from tools import hia_current_worker_production_graph as graph
        common = common_fixture()
        spec = {"schema": graph.SCHEMA, "common": common, "parallel_tasks": 4}
        self.assertIs(graph.shape(spec), spec)
        for value in (0, 5, True, "4"):
            with self.subTest(parallel_tasks=value):
                with self.assertRaises(ValueError):
                    graph.shape({**spec, "parallel_tasks": value})
        with tempfile.TemporaryDirectory(prefix="hia-production-protocol-") as temporary:
            output = Path(temporary).resolve(strict=True)
            binding = SimpleNamespace(capture=sv.Capture(), common=common)
            try:
                with self.assertRaisesRegex(ValueError, "original native producer graph is incomplete"):
                    graph.execute_dag(binding, spec, output,
                                      time.monotonic_ns() + 572_000_000_000)
                result = sv.document((output / "TASKS.json").read_bytes())
                self.assertEqual(result["attempted"], [])
                self.assertEqual(result["completed_task_reports"], {})
                self.assertFalse(result["all_fifteen_completed"])
                self.assertEqual(set(result["records"]), set(production.TASKS))
                for task, row in result["records"].items():
                    expected = ("BLOCKED_BY_FAILED_DEPENDENCY" if production.DEPENDENCIES[task]
                                else "NOT_STARTED_INSUFFICIENT_SHARED_BUDGET")
                    self.assertEqual(row["status"], expected)
                self.assertEqual(list((output / "tasks").iterdir()), [])
            finally:
                binding.capture.close()

    def test_graph_runs_independent_real_preflight_failures_once_and_blocks_only_dependants(self):
        import time
        from tools import hia_current_worker_production_graph as graph
        common = common_fixture()
        spec = {"schema": graph.SCHEMA, "common": common, "parallel_tasks": 4}
        self.assertFalse(Path(common["context"]["path"]).exists())
        independent = [task for task in production.TASKS if not production.DEPENDENCIES[task]]
        self.assertEqual(len(independent), 11)
        with tempfile.TemporaryDirectory(prefix="hia-production-protocol-") as temporary:
            output = Path(temporary).resolve(strict=True)
            binding = SimpleNamespace(capture=sv.Capture(), common=common)
            try:
                with self.assertRaisesRegex(ValueError, "original native producer graph is incomplete"):
                    graph.execute_dag(binding, spec, output,
                                      time.monotonic_ns() + 600_000_000_000)
                result = sv.document((output / "TASKS.json").read_bytes())
                self.assertEqual(result["attempted"], independent)
                self.assertEqual(len(set(result["attempted"])), 11)
                self.assertEqual(result["completed_task_reports"], {})
                self.assertIsNone(result["scheduler_error"])
                self.assertFalse(result["all_fifteen_completed"])
                for task, row in result["records"].items():
                    if task in independent:
                        self.assertEqual(row["status"], "FAILED")
                        self.assertEqual(row["returncode"], 1)
                        self.assertGreater(row["wrapper_pid"], 0)
                        original = sv.document(Path(row["original_task_report"]["path"]).read_bytes())
                        self.assertEqual(original["status"], "FAIL")
                        self.assertFalse(original["preflight_completed"])
                        self.assertIsNone(original["owner_returned"])
                        self.assertEqual(original["owner_files"], {})
                    else:
                        self.assertEqual(row["status"], "BLOCKED_BY_FAILED_DEPENDENCY")
                observations = [sv.document(path.read_bytes())
                                for path in sorted(output.glob("SCHEDULER-*.json"))]
                self.assertTrue(observations)
                self.assertLessEqual(max(len(row["active_tasks"]) for row in observations), 4)
                self.assertEqual(observations[-1]["active_tasks"], [])
                sv.new_file(output / "SCHEDULER_SCOPE.json", sv.wire({
                    "actual_preflight_wrappers": 11, "dependent_tasks_not_started": 4,
                    "actual_native_producer_calls": 0, "successful_producer_tasks": 0,
                    "installation_qualified": False}), mode=0o600)
            finally:
                binding.capture.close()


if __name__ == "__main__":
    unittest.main()
