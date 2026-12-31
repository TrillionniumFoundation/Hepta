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



class CurrentOrderedParentsProtocolTests(unittest.TestCase):
    """Finite identity controls; mocked Core/cold boundaries grant no qualification."""

    def common(self, parents=...):
        value = common_fixture()
        value["schema"] = production.preparation.COMMON_SCHEMA_V2
        value["expected_core"] = {
            "head": "a" * 40, "tree": "b" * 40,
            "parents": ["c" * 40, "d" * 40] if parents is ... else parents,
        }
        return value

    def capture_spec(self, common):
        from tools import hia_current_input_capture as capture
        schema = (capture.SCHEMA if common["schema"] == production.preparation.COMMON_SCHEMA
                  else capture.SCHEMA_V2)
        return {"schema": schema, "expected_core": copy.deepcopy(common["expected_core"]),
                "raw_commit": copy.deepcopy(common["context"]),
                "source_rows": copy.deepcopy(common["context"]),
                **{name: copy.deepcopy(common[name]) for name in
                   ("compiler", "cold_report", "tools", "environment")}}

    def material(self, root, actual, declared=None, *, legacy=False):
        from hashlib import sha1
        from tools import hia_current_input_capture as capture
        data = b"actual finite source bytes\n"
        rows = {"finite.txt": {"mode": "100644", "bytes": len(data),
                               "sha256": sv.digest(data), "blob": sv.blob(data)}}
        tree = sv.tree_hash(rows)
        raw = (("tree " + tree + "\n") +
               "".join("parent " + parent + "\n" for parent in actual) +
               "author Finite Test <finite@example.invalid> 1 +0000\n"
               "committer Finite Test <finite@example.invalid> 1 +0000\n\nfinite\n").encode()
        head = sha1(b"commit " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        row_ref = sv.new_file(root / "ROWS.json", sv.wire(rows), mode=0o600)
        raw_ref = sv.new_file(root / "COMMIT.raw", raw, mode=0o600)
        expected_parents = list(actual if declared is None else declared)
        common = common_fixture() if legacy else self.common(expected_parents)
        common["expected_core"] = {"head": head, "tree": tree,
                                   **({"parent": expected_parents[0]} if legacy
                                      else {"parents": expected_parents})}
        common["compiler"] = sv.new_file(root / "compiler.bin", b"finite-compiler", mode=0o600)
        common["cold_report"] = sv.new_file(root / "cold.json", b"finite-cold", mode=0o600)
        context = {"schema": sv.CONTEXT_SCHEMA, "core": {
            "root": str(production.preparation.ROOT), "head": head, "tree": tree,
            "raw_commit": raw_ref, "source_rows": row_ref}, "native_sources": row_ref}
        common["context"] = sv.new_file(root / "CONTEXT.json", sv.wire(context), mode=0o600)
        spec = self.capture_spec(common)
        spec.update(raw_commit=raw_ref, source_rows=row_ref)
        capture.shape(spec)
        return common, spec, rows, raw

    def binding_boundary(self, common, rows):
        from unittest import mock
        preparation = production.preparation
        binding = preparation.Binding(common)
        core = SimpleNamespace(root=preparation.ROOT, rows=rows, recheck=mock.Mock())
        cold = {name: row["sha256"] for name, row in rows.items()}
        modules = {
            "tools.hia_current_worker_products":
                SimpleNamespace(compiler_api=SimpleNamespace(ROOT=preparation.ROOT)),
            "tools.build_hia_json_preflight":
                SimpleNamespace(ROOT=preparation.ROOT,
                                admit_cold_build=mock.Mock(return_value=cold)),
        }
        return binding, core, modules

    def test_original_v1_shape_and_cross_version_rejections_are_preserved(self):
        preparation = production.preparation
        old = common_fixture()
        self.assertIs(preparation.checked_common_shape(old), old)
        changed = copy.deepcopy(old)
        changed["expected_core"]["parents"] = [changed["expected_core"]["parent"]]
        with self.assertRaises(ValueError):
            preparation.checked_common_shape(changed)
        changed = copy.deepcopy(old)
        changed["schema"] = preparation.COMMON_SCHEMA_V2
        with self.assertRaises(ValueError):
            preparation.checked_common_shape(changed)
        changed = self.common()
        changed["schema"] = preparation.COMMON_SCHEMA
        with self.assertRaises(ValueError):
            preparation.checked_common_shape(changed)
        for schema in ("", "hepta.hia.public-current-installation-common.v3", None, 2):
            changed = copy.deepcopy(old)
            changed["schema"] = schema
            with self.subTest(schema=schema), self.assertRaises(ValueError):
                preparation.checked_common_shape(changed)

    def test_v2_requires_exact_typed_nonempty_unique_ordered_parent_identity(self):
        preparation = production.preparation
        for parents in (["c" * 40], ["c" * 40, "d" * 40],
                        ["d" * 40, "c" * 40, "e" * 40]):
            common = self.common(parents)
            self.assertIs(preparation.checked_common_shape(common), common)
            self.assertEqual(common["expected_core"]["parents"], parents)
        for parents in ([], None, "c" * 40, ("c" * 40,), {"parent": "c" * 40},
                        True, 1, ["c" * 40, "c" * 40], ["a" * 40],
                        [False], [0], [True], [1], [None], [[]], [""],
                        ["C" * 40], ["g" * 40], ["c" * 39], ["c" * 41]):
            with self.subTest(parents=parents), self.assertRaises(ValueError):
                preparation.checked_common_shape(self.common(parents))
        for key in ("head", "tree", "parents"):
            changed = self.common()
            del changed["expected_core"][key]
            with self.subTest(missing=key), self.assertRaises(ValueError):
                preparation.checked_common_shape(changed)
        for key in ("parent", "selected_parent", "extra"):
            changed = self.common()
            changed["expected_core"][key] = "c" * 40
            with self.subTest(extra=key), self.assertRaises(ValueError):
                preparation.checked_common_shape(changed)

    def test_capture_version_is_explicit_and_never_inferred_from_parent_fields(self):
        from tools import hia_current_input_capture as capture
        preparation = production.preparation
        for common, expected in ((common_fixture(), preparation.COMMON_SCHEMA),
                                 (self.common(), preparation.COMMON_SCHEMA_V2)):
            spec = self.capture_spec(common)
            self.assertIs(capture.shape(spec), spec)
            self.assertEqual(capture.common_schema(spec["schema"]), expected)
            changed = copy.deepcopy(spec)
            changed["schema"] = capture.SCHEMA_V2 if spec["schema"] == capture.SCHEMA else capture.SCHEMA
            with self.assertRaises(ValueError):
                capture.shape(changed)
        for mutation in ("missing", "extra", "unknown"):
            spec = self.capture_spec(self.common())
            if mutation == "missing":
                del spec["schema"]
            elif mutation == "extra":
                spec["parent"] = "c" * 40
            else:
                spec["schema"] = "hepta.hia.public-current-input-capture.v3"
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                capture.shape(spec)

    def test_published_rows_accept_all_actual_parents_and_keep_v1_single_parent(self):
        from tools import hia_current_input_capture as capture
        for legacy, parents in ((True, ["c" * 40]), (False, ["c" * 40]),
                                (False, ["d" * 40, "c" * 40]),
                                (False, ["e" * 40, "c" * 40, "d" * 40])):
            with self.subTest(legacy=legacy, parents=parents), tempfile.TemporaryDirectory() as folder:
                _, spec, rows, _ = self.material(Path(folder), parents, legacy=legacy)
                held = sv.Capture()
                try:
                    self.assertEqual(capture.published_rows(held, spec), rows)
                finally:
                    held.close()

    def test_published_rows_reject_missing_extra_reordered_duplicate_and_bad_parent_rows(self):
        from tools import hia_current_input_capture as capture
        expected = ["c" * 40, "d" * 40]
        for actual in ([], expected[:1], expected + ["e" * 40], list(reversed(expected)),
                       ["c" * 40, "c" * 40], ["c" * 40, "D" * 40],
                       ["c" * 40, "d" * 40 + " extra"]):
            with self.subTest(actual=actual), tempfile.TemporaryDirectory() as folder:
                _, spec, _, _ = self.material(Path(folder), actual, expected)
                held = sv.Capture()
                try:
                    with self.assertRaisesRegex(ValueError, "complete ordered parents"):
                        capture.published_rows(held, spec)
                finally:
                    held.close()
        with tempfile.TemporaryDirectory() as folder:
            _, spec, _, _ = self.material(Path(folder), expected, [expected[0]], legacy=True)
            held = sv.Capture()
            try:
                with self.assertRaisesRegex(ValueError, "sole parent"):
                    capture.published_rows(held, spec)
            finally:
                held.close()

    def test_v2_keeps_whole_raw_commit_hash_and_complete_tree_checks(self):
        from tools import hia_current_input_capture as capture
        for field in ("head", "tree"):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as folder:
                _, spec, _, _ = self.material(Path(folder), ["c" * 40, "d" * 40])
                spec["expected_core"][field] = "f" * 40
                held = sv.Capture()
                try:
                    with self.assertRaisesRegex(ValueError, "complete raw commit|raw commit tree"):
                        capture.published_rows(held, spec)
                finally:
                    held.close()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            _, spec, rows, _ = self.material(root, ["c" * 40, "d" * 40])
            changed = copy.deepcopy(rows)
            changed["finite.txt"]["blob"] = "f" * 40
            spec["source_rows"] = sv.new_file(root / "OTHER_ROWS.json", sv.wire(changed), mode=0o600)
            held = sv.Capture()
            try:
                with self.assertRaisesRegex(ValueError, "complete selected Git tree"):
                    capture.published_rows(held, spec)
            finally:
                held.close()

    def test_binding_checks_all_raw_parent_rows_before_any_cold_or_tool_module(self):
        from unittest import mock
        preparation = production.preparation
        for legacy, actual, expected in (
            (False, ["c" * 40, "d" * 40], ["d" * 40, "c" * 40]),
            (False, ["c" * 40], ["c" * 40, "d" * 40]),
            (False, ["c" * 40, "d" * 40, "e" * 40], ["c" * 40, "d" * 40]),
            (True, ["c" * 40, "d" * 40], ["c" * 40]),
        ):
            with self.subTest(legacy=legacy, actual=actual), tempfile.TemporaryDirectory() as folder:
                common, _, rows, _ = self.material(Path(folder), actual, expected, legacy=legacy)
                binding, core, _ = self.binding_boundary(common, rows)
                with mock.patch.object(sv, "capture_core", return_value=core), \
                     mock.patch.object(binding, "module") as module:
                    with self.assertRaisesRegex(ValueError, "parent"):
                        binding.admit()
                    module.assert_not_called()
                    self.assertEqual(binding.close(), [])

    def test_binding_retains_full_declared_identity_and_rereads_captured_commit(self):
        from unittest import mock
        for legacy, parents in ((True, ["c" * 40]), (False, ["c" * 40, "d" * 40])):
            with self.subTest(legacy=legacy), tempfile.TemporaryDirectory() as folder:
                common, _, rows, _ = self.material(Path(folder), parents, legacy=legacy)
                binding, core, modules = self.binding_boundary(common, rows)
                with mock.patch.object(sv, "capture_core", return_value=core), \
                     mock.patch.object(binding, "module", side_effect=modules.__getitem__) as module:
                    binding.admit()
                    self.assertEqual(module.call_count, 2)
                    self.assertTrue(sv.same(binding.cold_relation["selected_core"], common["expected_core"]))
                    self.assertEqual(binding.close(), [])
                    core.recheck.assert_called_once()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            common, _, rows, raw = self.material(root, ["c" * 40, "d" * 40])
            binding, core, modules = self.binding_boundary(common, rows)
            with mock.patch.object(sv, "capture_core", return_value=core), \
                 mock.patch.object(binding, "module", side_effect=modules.__getitem__):
                binding.admit()
                (root / "COMMIT.raw").write_bytes(raw + b"changed after admission")
                errors = binding.close()
                self.assertTrue(any(row["domain"] == "complete captured inputs" for row in errors))

    def test_all_public_request_shapes_preserve_the_same_explicit_common_v2(self):
        from tools import hia_current_worker_production_graph as graph
        from tools import hia_current_native_installation as native
        from tools import hia_current_worker_config_qualification as full37
        preparation = production.preparation
        common = self.common()
        common["tools"]["strace"] = copy.deepcopy(common["tools"]["python"])
        refs = references_fixture(common)
        for task in production.TASKS:
            self.assertIs(production.task_shape(refs[task]["spec"]), refs[task]["spec"])
        graph_spec = {"schema": graph.SCHEMA, "common": common, "parallel_tasks": 1}
        self.assertIs(graph.shape(graph_spec), graph_spec)
        phases = [
            {"schema": preparation.SCHEMA, "phase": "prepared8", "common": common,
             "producer_configurations": {name: {} for name in preparation.GROUPS}},
            {"schema": preparation.SCHEMA, "phase": "source27", "common": common},
            {"schema": preparation.SCHEMA, "phase": "dynamic21", "common": common,
             "prepared_inputs": {name: common["context"] for name in preparation.GROUPS},
             "source27_author": common["context"],
             "stage_order": ["stage-" + str(index) for index in range(21)],
             "additional_core_paths": []},
        ]
        for phase in phases:
            self.assertIs(preparation.validate_phase_shape(phase), phase)
        native_spec = {"schema": native.SCHEMA, "common": common,
                       "dynamic_preparation": common["context"], "source_view": common["context"],
                       "artifact_roots": [], "configuration": common["context"], "release_name": "finite",
                       "source_profile": "current-native-manifest-v1",
                       "execution_protocols": dict(native.PROTOCOLS)}
        self.assertIs(native.checked_spec(native_spec), native_spec)
        full_spec = {"schema": full37.SCHEMA, "common": common,
                     "installation_report": common["context"], "qualifier": common["context"],
                     "source_profile": "current-native-manifest-v1",
                     "execution_protocols": dict(native.PROTOCOLS)}
        self.assertIs(full37.checked_spec(full_spec), full_spec)
        self.assertEqual(common["expected_core"]["parents"], ["c" * 40, "d" * 40])
        self.assertFalse(preparation.SCOPE["complete_201_17_installation_qualified"])
        self.assertIsNone(preparation.SCOPE["final_tuple"])

    def test_complete_common_comparison_and_collection_refuse_parent_or_version_rebinding(self):
        preparation = production.preparation
        common = self.common()
        refs = references_fixture(common)
        self.assertEqual(tuple(production.configurations(common, refs)), preparation.GROUPS)
        variants = []
        for parents in (["d" * 40, "c" * 40], ["c" * 40], ["c" * 40, "d" * 40, "e" * 40]):
            changed = copy.deepcopy(common)
            changed["expected_core"]["parents"] = parents
            variants.append(changed)
        legacy = copy.deepcopy(common)
        legacy["schema"] = preparation.COMMON_SCHEMA
        legacy["expected_core"] = {key: common["expected_core"][key] for key in ("head", "tree")}
        legacy["expected_core"]["parent"] = "c" * 40
        variants.append(legacy)
        for changed in variants:
            with self.subTest(identity=changed["expected_core"]):
                with self.assertRaisesRegex(ValueError, "complete current input binding changed"):
                    preparation.same_common(common, changed)
                altered = copy.deepcopy(refs)
                altered["store"]["spec"]["common"] = changed
                with self.assertRaises(ValueError):
                    production.configurations(common, altered)

    def test_retained_dynamic_and_installation_reports_cannot_rebind_parents(self):
        import time
        from tools import hia_current_native_installation as native
        from tools import hia_current_worker_config_qualification as full37
        preparation = production.preparation
        common = self.common()
        changed = copy.deepcopy(common)
        changed["expected_core"]["parents"].reverse()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            dynamic = {"schema": preparation.SCHEMA, "phase": "dynamic21",
                       "status": "PASS_PUBLIC_INPUT_PREPARATION", "error": None, "closure": [],
                       "common": changed, **preparation.SCOPE}
            reference = sv.new_file(root / "dynamic.json", sv.wire(dynamic), mode=0o600)
            binding = SimpleNamespace(capture=sv.Capture(), common=common)
            try:
                with self.assertRaisesRegex(ValueError, "complete current input binding changed"):
                    native.admit_prepared_chain(binding, {"common": common,
                                                         "dynamic_preparation": reference})
            finally:
                binding.capture.close()
            retained = {"schema": native.SCHEMA, "status": "PASS_CURRENT_NATIVE_INSTALLATION",
                        "error": None, "closure": [], "common": changed,
                        "qualification_seconds": 3600, "cleanup_seconds": 3,
                        "outer_transport_seconds": 3660, "complete_201_member_release_executed": True,
                        "complete_17_stage_worker_installation_executed": True, **native.SCOPE}
            reference = sv.new_file(root / "REPORT.json", sv.wire(retained), mode=0o600)
            binding = SimpleNamespace(capture=sv.Capture(), common=common)
            try:
                with self.assertRaisesRegex(ValueError, "actual complete current installation success"):
                    full37.completed_installation(binding, reference,
                                                  time.monotonic_ns() + 30_000_000_000)
            finally:
                binding.capture.close()

    def test_capture_publishes_v2_common_and_report_without_relabelling_v1(self):
        import time
        from unittest import mock
        from tools import hia_current_input_capture as capture
        preparation = production.preparation
        for legacy, parents in ((True, ["c" * 40]), (False, ["c" * 40, "d" * 40])):
            with self.subTest(legacy=legacy), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                common, spec, rows, _ = self.material(root, parents, legacy=legacy)
                native = {"schema": sv.NATIVE_SCHEMA,
                          "source_inputs": {name: common["context"] for name in rows}}
                authority = SimpleNamespace(
                    ROOT=capture.ROOT, SOURCE_PATH=capture.AUTHORITY_PATH,
                    admit=lambda raw, cold, selected: tuple(native["source_inputs"]))
                manifest = SimpleNamespace(
                    current_model=lambda held, context: {
                        "core": common["expected_core"]["head"],
                        "core_tree": common["expected_core"]["tree"]})
                admitted = SimpleNamespace(
                    core=SimpleNamespace(rows=rows, snapshot={}, git={}),
                    cold={name: row["sha256"] for name, row in rows.items()},
                    cold_relation={}, capture=SimpleNamespace(records={}),
                    context=None, admit=mock.Mock(), close=mock.Mock(return_value=[]),
                    module=lambda name: {
                        "tools.generate_hia_current_native_source_authority": authority,
                        "tools.hia_current_worker_manifest": manifest}[name])
                observed_common = []
                def create_binding(value):
                    observed_common.append(copy.deepcopy(value))
                    return admitted
                with mock.patch.object(capture, "native_map", return_value=(b"finite-authority", native)), \
                     mock.patch.object(preparation, "Binding", side_effect=create_binding):
                    result, reference = capture.capture_current(
                        spec, root / "captured", deadline_ns=time.monotonic_ns() + 30_000_000_000)
                self.assertEqual(result["status"], "CAPTURED_CURRENT_INPUTS")
                self.assertEqual(result["schema"], spec["schema"])
                published = sv.document(Path(result["common"]["path"]).read_bytes())
                self.assertEqual(published["schema"], common["schema"])
                self.assertTrue(sv.same(published["expected_core"], common["expected_core"]))
                self.assertEqual(observed_common, [published])
                self.assertEqual(sv.document(Path(reference["path"]).read_bytes())["schema"], spec["schema"])
                admitted.admit.assert_called_once()
                admitted.close.assert_called_once()

if __name__ == "__main__":
    unittest.main()
