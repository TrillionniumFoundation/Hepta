"""Behavioral controls for bounded independent original readers and authors."""
import concurrent.futures
import multiprocessing
import os
import json
import sys
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path
import tempfile
import threading
import time
import unittest

from tools import hia_current_release_source_view as sv
from tools import hia_current_installation_inputs as installation


def identity(value, delay=0):
    if delay:
        time.sleep(delay)
    return os.getpid(), value


def nested(value):
    owner = os.getpid()
    with sv.independent_processes(workers=4):
        rows = sv.independent_calls([(identity, (value,), {}), (identity, (value + 1,), {})])
    return owner, rows


def mark(path, value, fail=False):
    Path(path).write_text(value)
    if fail:
        raise ValueError(value)
    return value


def captured(path, mutate=False):
    capture = sv.Capture()
    raw = capture.read(path)
    if mutate:
        Path(path).write_bytes(raw + b"changed")
    capture.close()
    return raw


def terminate_worker():
    os._exit(17)



class ObservedReader:
    def __init__(self, report, reference=None, witness=None):
        self.report = report
        self.reference = reference
        self.rechecks = 0
        self.capture = sv.Capture()
        if witness is not None:
            self.capture.pinned(witness)

    def recheck(self):
        self.rechecks += 1
        self.capture.close()


def author_run(spec, output):
    if "run_error" in spec["author"]:
        raise ValueError("later-run")
    reference = {"path": str(output / "AUTHOR_REPORT.json"), "label": spec["author"]}
    return {"label": spec["author"]}, reference


def author_admit(reference, context, *, core=None):
    if "admit_error" in reference["label"]:
        raise ValueError("later-admit")
    return ObservedReader({"label": reference["label"]}, reference, context.get("witness"))


def prepared_admit(reference, context):
    report = json.loads(Path(reference["path"]).read_text()) if "path" in reference else dict(reference)
    if report.get("reader_error"):
        raise ValueError("later-reader")
    report.setdefault("compiler", {"fixture": "compiler"})
    report.setdefault("cold_report", {"fixture": "cold"})
    report.setdefault("producer_config", {"compiler": {"fixture": "compiler"}, "cold_report": {"fixture": "cold"}})
    return ObservedReader(report, reference)


def holding_reader(path):
    Path(path).write_text(str(os.getpid()))
    time.sleep(20)



def producer_select(kind, context, config):
    if config.get("select_error"):
        raise ValueError("select-" + kind)
    return ObservedReader({"kind": kind, "config": config}, witness=context.get("witness"))

def producer_prepare_old(selected, output):
    kind = selected.report["kind"]
    config = selected.report["config"]
    if config.get("prepare_error"):
        raise ValueError("prepare-" + kind)
    report = {"kind": kind, "config": config}
    return report, {"kind": kind, "config": config}

def producer_prepare_new(kind, selected, output):
    if selected.report["kind"] != kind:
        raise AssertionError("crossed producer kind")
    return producer_prepare_old(selected, output)

def producer_read(reference, context):
    kind = reference["kind"]
    config = reference["config"]
    if config.get("admit_error"):
        raise ValueError("admit-" + kind)
    report = {"kind": kind, "config": config}
    if config.get("relation_error"):
        report["changed"] = True
    return ObservedReader(report, reference, context.get("witness"))

class IndependentProcessControls(unittest.TestCase):
    def calls(self):
        return [(identity, ("slow", 0.06), {}), (identity, ("fast", 0.001), {}),
                (identity, ("last", 0.02), {})]

    def test_serial_callers_keep_process_and_result_order(self):
        rows = sv.independent_calls(self.calls())
        self.assertEqual([row[0] for row in rows], [os.getpid()] * 3)
        self.assertEqual([row[1] for row in rows], ["slow", "fast", "last"])

    def test_empty_batch_creates_no_child(self):
        before = {child.pid for child in multiprocessing.active_children()}
        with sv.independent_processes():
            self.assertEqual(sv.independent_calls([]), [])
        self.assertEqual({child.pid for child in multiprocessing.active_children()}, before)

    def test_worker_count_rejects_bool_zero_and_excess(self):
        for count in (True, False, 0, -1, 5, 1.5):
            with self.subTest(count=count), self.assertRaises(ValueError):
                with sv.independent_processes(workers=count):
                    self.fail("invalid count entered")

    def test_enabled_requires_an_exact_boolean(self):
        for enabled in (0, 1, None, "yes"):
            with self.subTest(enabled=enabled), self.assertRaises(ValueError):
                with sv.independent_processes(enabled=enabled):
                    self.fail("invalid switch entered")

    def test_call_domain_is_bounded(self):
        with self.assertRaises(ValueError):
            sv.independent_calls([(identity, (0,), {})] * 65)
        with self.assertRaises(ValueError):
            sv.independent_calls(tuple(self.calls()))

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_parallel_completion_preserves_input_order_and_worker_bound(self):
        before = {child.pid for child in multiprocessing.active_children()}
        with sv.independent_processes(workers=2):
            rows = sv.independent_calls(self.calls())
        pids = {row[0] for row in rows}
        self.assertNotIn(os.getpid(), pids)
        self.assertLessEqual(len(pids), 2)
        self.assertEqual([row[1] for row in rows], ["slow", "fast", "last"])
        self.assertEqual({child.pid for child in multiprocessing.active_children()}, before)

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_nested_reader_stays_in_its_original_worker(self):
        with sv.independent_processes(workers=2):
            rows = sv.independent_calls([(nested, (10,), {}), (nested, (20,), {})])
        for owner, inner in rows:
            self.assertNotEqual(owner, os.getpid())
            self.assertEqual({row[0] for row in inner}, {owner})

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_explicit_disabled_nested_scope_is_serial_then_restores_parent_scope(self):
        with sv.independent_processes(workers=2):
            with sv.independent_processes(enabled=False):
                rows = sv.independent_calls(self.calls())
                self.assertEqual({row[0] for row in rows}, {os.getpid()})
            rows = sv.independent_calls(self.calls())
            self.assertNotIn(os.getpid(), {row[0] for row in rows})

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_failure_waits_for_every_submitted_original_and_reaps_children(self):
        before = {child.pid for child in multiprocessing.active_children()}
        with tempfile.TemporaryDirectory() as folder:
            paths = [str(Path(folder) / name) for name in ("first", "second", "third")]
            with self.assertRaisesRegex(ValueError, "original-first"):
                with sv.independent_processes(workers=2):
                    sv.independent_calls([
                        (mark, (paths[0], "original-first", True), {}),
                        (mark, (paths[1], "original-second", True), {}),
                        (mark, (paths[2], "completed-last"), {}),
                    ])
            self.assertEqual([Path(path).read_text() for path in paths],
                             ["original-first", "original-second", "completed-last"])
        self.assertEqual({child.pid for child in multiprocessing.active_children()}, before)
        self.assertEqual({row[0] for row in sv.independent_calls(self.calls())}, {os.getpid()})

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_original_complete_capture_remains_required_after_transfer(self):
        with tempfile.TemporaryDirectory() as folder:
            paths = [Path(folder) / name for name in ("left", "right")]
            for path in paths:
                path.write_bytes(b"whole-file")
                path.chmod(0o600)
            with sv.independent_processes(workers=2):
                self.assertEqual(sv.independent_calls([(captured, (str(path),), {}) for path in paths]),
                                 [b"whole-file", b"whole-file"])

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_changed_original_bytes_fail_serial_and_parallel(self):
        for enabled in (False, True):
            with self.subTest(enabled=enabled), tempfile.TemporaryDirectory() as folder:
                paths = [Path(folder) / name for name in ("changed", "unchanged")]
                for path in paths:
                    path.write_bytes(b"before")
                    path.chmod(0o600)
                with self.assertRaises(ValueError):
                    with sv.independent_processes(enabled=enabled, workers=2):
                        sv.independent_calls([(captured, (str(paths[0]), True), {}),
                                              (captured, (str(paths[1]),), {})])

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_symlink_input_still_fails_the_original_capture(self):
        with tempfile.TemporaryDirectory() as folder:
            actual = Path(folder) / "actual"
            actual.write_bytes(b"original")
            actual.chmod(0o600)
            alias = Path(folder) / "alias"
            alias.symlink_to(actual)
            with self.assertRaises(ValueError):
                with sv.independent_processes(workers=2):
                    sv.independent_calls([(captured, (str(alias),), {}),
                                          (captured, (str(actual),), {})])

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_an_existing_thread_keeps_original_serial_checks(self):
        ready = threading.Event()
        finish = threading.Event()
        def wait_for_finish():
            ready.set()
            finish.wait(5)
        thread = threading.Thread(target=wait_for_finish)
        thread.start()
        try:
            self.assertTrue(ready.wait(2))
            with sv.independent_processes(workers=2):
                rows = sv.independent_calls(self.calls())
            self.assertEqual({row[0] for row in rows}, {os.getpid()})
        finally:
            finish.set()
            thread.join(2)
        self.assertFalse(thread.is_alive())

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_abrupt_worker_failure_is_not_a_success_or_residual_process(self):
        before = {child.pid for child in multiprocessing.active_children()}
        with self.assertRaises(concurrent.futures.process.BrokenProcessPool):
            with sv.independent_processes(workers=2):
                sv.independent_calls([(terminate_worker, (), {}), (identity, ("other",), {})])
        self.assertEqual({child.pid for child in multiprocessing.active_children()}, before)


    def binding_fixture(self, witness=None):
        binding = object.__new__(installation.Binding)
        binding.common = {"tools": {"python": {"path": sys.executable}}, "environment": {},
                          "compiler": {"fixture": "compiler"}, "cold_report": {"fixture": "cold"}}
        binding.context = {} if witness is None else {"witness": witness}
        binding.core = ObservedReader({})
        binding.capture = sv.Capture()
        binding.cold = None
        binding.observers = []
        binding.module = lambda name: None
        return binding

    def author_requests(self, folder, second):
        return [(name, ["--fixture"], {"product": str(folder / str(index) / "product")},
                 {}, folder / str(index))
                for index, name in enumerate(("tools/first.py", "tools/" + second + ".py"))]

    def assert_prior_author_is_closed(self, second, expected, mutate=False):
        for enabled in (False, True):
            with self.subTest(parallel=enabled), tempfile.TemporaryDirectory() as name:
                folder = Path(name).resolve()
                witness = None
                if mutate:
                    target = folder / "witness"
                    target.write_bytes(b"original")
                    target.chmod(0o600)
                    witness = sv.pin(b"original", target)
                binding = self.binding_fixture(witness)
                with patch.object(sv, "run_recipe_author", author_run), patch.object(sv, "admit_recipe_author", author_admit):
                    with self.assertRaisesRegex(ValueError, expected):
                        with sv.independent_processes(enabled=enabled, workers=2):
                            binding.authors(self.author_requests(folder, second),
                                            time.monotonic_ns() + 180_000_000_000)
                first = [item for label, item in binding.observers if label.startswith("tools/first.py:")]
                self.assertEqual(len(first), 1)
                if mutate:
                    target.write_bytes(b"changed")
                errors = binding.close()
                self.assertEqual(first[0].rechecks, 1)
                if mutate:
                    self.assertTrue(any(row["domain"].startswith("tools/first.py:") for row in errors))
                else:
                    self.assertEqual(errors, [])

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_binding_keeps_prior_success_when_later_author_run_fails(self):
        self.assert_prior_author_is_closed("run_error", "later-run")

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_binding_keeps_prior_success_when_later_author_admission_fails(self):
        self.assert_prior_author_is_closed("admit_error", "later-admit")

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_prior_successful_author_still_rejects_changed_input_on_failure_close(self):
        self.assert_prior_author_is_closed("run_error", "later-run", mutate=True)

    def reader_modules(self):
        old = SimpleNamespace(SCHEMA="hepta.hia.current-worker-prepared-inputs.v2",
                              KINDS=installation.GROUPS[:3], admit_prepared=prepared_admit)
        new = SimpleNamespace(SCHEMA="hepta.hia.current-worker-remaining-inputs.v1",
                              KINDS=installation.GROUPS[3:], admit_prepared=prepared_admit)
        return old, new

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_eight_reader_failure_keeps_prior_original_for_binding_close(self):
        for enabled in (False, True):
            with self.subTest(parallel=enabled):
                binding = self.binding_fixture()
                old, new = self.reader_modules()
                binding.module = lambda name: old if name.endswith("worker_prepared_inputs") else new
                references = {kind: {"kind": kind} for kind in installation.GROUPS}
                references["prerequisites"]["reader_error"] = True
                with self.assertRaisesRegex(ValueError, "later-reader"):
                    with sv.independent_processes(enabled=enabled, workers=2):
                        installation.admit_eight(binding, references)
                first = [item for label, item in binding.observers if label == "original prepared store"]
                self.assertEqual(len(first), 1)
                self.assertEqual(binding.close(), [])
                self.assertEqual(first[0].rechecks, 1)

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_first_eight_mapping_error_precedes_a_later_reader_error(self):
        for enabled in (False, True):
            with self.subTest(parallel=enabled):
                binding = self.binding_fixture()
                old, new = self.reader_modules()
                binding.module = lambda name: old if name.endswith("worker_prepared_inputs") else new
                references = {kind: {"kind": kind} for kind in installation.GROUPS}
                references["store"]["kind"] = "nominal"
                references["prerequisites"]["reader_error"] = True
                with self.assertRaisesRegex(ValueError, "prepared kind/reference mapping differs"):
                    with sv.independent_processes(enabled=enabled, workers=2):
                        installation.admit_eight(binding, references)
                self.assertEqual(binding.close(), [])

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_first_prepared_relation_error_precedes_a_later_reader_error(self):
        for enabled in (False, True):
            with self.subTest(parallel=enabled), tempfile.TemporaryDirectory() as folder:
                root = Path(folder).resolve()
                old, new = self.reader_modules()
                references, stage_paths = [], []
                for index, kind in enumerate(installation.GROUPS):
                    stages = ["capture/" + kind, "consume/" + kind]
                    stage_paths.extend(stages)
                    row = {"schema": (old if index < 3 else new).SCHEMA,
                           "kind": "nominal" if index == 0 else kind,
                           "context": {}, "compiler": {"fixture": "compiler"},
                           "cold_report": {"fixture": "cold"},
                           "producer_config": {"compiler": {"fixture": "compiler"}, "cold_report": {"fixture": "cold"}},
                           "stage_paths": stages, "stages": {name: {} for name in stages}}
                    if index == 1:
                        row["reader_error"] = True
                    path = root / (kind + ".json")
                    raw = sv.wire(row)
                    path.write_bytes(raw)
                    path.chmod(0o600)
                    references.append(sv.pin(raw, path))
                capture = sv.Capture()
                with patch.object(sv, "actual_module", side_effect=lambda core, cap, name: old if name.endswith("worker_prepared_inputs") else new):
                    with self.assertRaisesRegex(ValueError, "prepared group repeated or crossed schema"):
                        with sv.independent_processes(enabled=enabled, workers=2):
                            sv.prepared_admissions(references, {}, {"fixture": "compiler"}, {"fixture": "cold"},
                                                   {"stage_paths": stage_paths}, object(), capture)
                capture.close()

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_original_owner_reaps_live_pool_grandchildren_at_its_deadline(self):
        from tools import hia_selfhost_process_owner as owner
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name).resolve()
            paths = [folder / "left-started", folder / "right-started"]
            program = ("import sys\n"
                       + "sys.path.insert(0," + repr(str(sv.ROOT)) + ")\n"
                       + "sys.path.insert(0," + repr(str(sv.ROOT / "tests")) + ")\n"
                       + "from tools import hia_current_release_source_view as sv\n"
                       + "from test_hia_current_independent_processes import holding_reader\n"
                       + "with sv.independent_processes(workers=2):\n"
                       + " sv.independent_calls([(holding_reader,(" + repr(str(paths[0])) + ",),{}),"
                       + "(holding_reader,(" + repr(str(paths[1])) + ",),{})])\n")
            result = owner.run_owned([sys.executable, "-I", "-B", "-c", program],
                                     cwd=sv.ROOT, env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"},
                                     stdout_path=str(folder / "stdout.bin"), stderr_path=str(folder / "stderr.bin"),
                                     receipt_path=str(folder / "owner.json"), qualification_seconds=2, cleanup_seconds=3)
            self.assertTrue(all(path.is_file() for path in paths))
            self.assertEqual(result["status"], "QUALIFICATION_TIMEOUT")
            self.assertTrue(result["cleanup"]["complete"])
            self.assertTrue(result["cleanup"]["observed_echild"])
            self.assertEqual(result["cleanup"]["remaining_direct_children"], [])
            reaped = [row for row in result["events"] if row["kind"] == "owned_child_reaped"]
            self.assertGreaterEqual(len(reaped), 3)


    def product_fixture(self, folder, changes, witness=None):
        binding = self.binding_fixture(witness)
        old = SimpleNamespace(KINDS=installation.GROUPS[:3], select=producer_select,
                              prepare=producer_prepare_old, admit_prepared=producer_read)
        new = SimpleNamespace(KINDS=installation.GROUPS[3:], select=producer_select,
                              prepare=producer_prepare_new, admit_prepared=producer_read)
        binding.module = lambda name: old if name.endswith("worker_prepared_inputs") else new
        configs = {kind: {"compiler": binding.common["compiler"], "cold_report": binding.common["cold_report"],
                          **changes.get(kind, {})} for kind in installation.GROUPS}
        return binding, {"schema": installation.SCHEMA, "phase": "prepared8",
                         "common": binding.common, "producer_configurations": configs}

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_eight_preparations_keep_complete_original_domain_and_order(self):
        for enabled in (False, True):
            with self.subTest(parallel=enabled), tempfile.TemporaryDirectory() as name:
                folder = Path(name).resolve()
                binding, spec = self.product_fixture(folder, {})
                with sv.independent_processes(enabled=enabled, workers=2):
                    result = installation.prepare_eight(binding, spec, folder,
                        time.monotonic_ns() + 180_000_000_000)
                self.assertEqual(list(result["prepared_inputs"]), list(installation.GROUPS))
                self.assertEqual((result["prepared_groups"], result["prepared_stages"]), (8, 16))
                self.assertEqual([label for label, _ in binding.observers],
                    [label + kind for kind in installation.GROUPS
                     for label in ("actual producer ", "prepared ")])
                self.assertEqual(binding.close(), [])
                self.assertTrue(all(item.rechecks == 1 for _, item in binding.observers))

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_prepare_failure_preserves_selected_producer_for_closure(self):
        for enabled in (False, True):
            with self.subTest(parallel=enabled), tempfile.TemporaryDirectory() as name:
                folder = Path(name).resolve()
                binding, spec = self.product_fixture(folder, {"prerequisites": {"prepare_error": True}})
                with self.assertRaisesRegex(ValueError, "prepare-prerequisites"):
                    with sv.independent_processes(enabled=enabled, workers=2):
                        installation.prepare_eight(binding, spec, folder,
                            time.monotonic_ns() + 180_000_000_000)
                actual = dict(binding.observers)
                self.assertIn("actual producer prerequisites", actual)
                self.assertNotIn("prepared prerequisites", actual)
                self.assertIn("prepared store", actual)
                self.assertEqual(binding.close(), [])
                self.assertEqual(actual["actual producer prerequisites"].rechecks, 1)

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_admit_failure_preserves_selected_producer_for_closure(self):
        for enabled in (False, True):
            with self.subTest(parallel=enabled), tempfile.TemporaryDirectory() as name:
                folder = Path(name).resolve()
                binding, spec = self.product_fixture(folder, {"prerequisites": {"admit_error": True}})
                with self.assertRaisesRegex(ValueError, "admit-prerequisites"):
                    with sv.independent_processes(enabled=enabled, workers=2):
                        installation.prepare_eight(binding, spec, folder,
                            time.monotonic_ns() + 180_000_000_000)
                actual = dict(binding.observers)
                self.assertIn("actual producer prerequisites", actual)
                self.assertNotIn("prepared prerequisites", actual)
                self.assertEqual(binding.close(), [])
                self.assertEqual(actual["actual producer prerequisites"].rechecks, 1)

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_prepared_relation_error_precedes_later_producer_select_failure(self):
        for enabled in (False, True):
            with self.subTest(parallel=enabled), tempfile.TemporaryDirectory() as name:
                folder = Path(name).resolve()
                binding, spec = self.product_fixture(folder, {"store": {"relation_error": True},
                                                             "prerequisites": {"select_error": True}})
                with self.assertRaisesRegex(ValueError, "complete prepared report differs.*store"):
                    with sv.independent_processes(enabled=enabled, workers=2):
                        installation.prepare_eight(binding, spec, folder,
                            time.monotonic_ns() + 180_000_000_000)
                self.assertIn("actual producer store", dict(binding.observers))
                self.assertEqual(binding.close(), [])

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_first_preparation_failure_precedes_a_later_configuration_failure(self):
        for enabled in (False, True):
            with self.subTest(parallel=enabled), tempfile.TemporaryDirectory() as name:
                folder = Path(name).resolve()
                binding, spec = self.product_fixture(folder, {"store": {"prepare_error": True},
                                                             "prerequisites": {"compiler": {"changed": True}}})
                with self.assertRaisesRegex(ValueError, "prepare-store"):
                    with sv.independent_processes(enabled=enabled, workers=2):
                        installation.prepare_eight(binding, spec, folder,
                            time.monotonic_ns() + 180_000_000_000)
                self.assertIn("actual producer store", dict(binding.observers))
                self.assertEqual(binding.close(), [])

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_failed_preparation_original_still_rejects_changed_bytes_at_close(self):
        for enabled in (False, True):
            with self.subTest(parallel=enabled), tempfile.TemporaryDirectory() as name:
                folder = Path(name).resolve()
                witness_path = folder / "witness"
                witness_path.write_bytes(b"original")
                witness_path.chmod(0o600)
                binding, spec = self.product_fixture(folder, {"store": {"prepare_error": True}},
                                                      sv.pin(b"original", witness_path))
                with self.assertRaisesRegex(ValueError, "prepare-store"):
                    with sv.independent_processes(enabled=enabled, workers=2):
                        installation.prepare_eight(binding, spec, folder,
                            time.monotonic_ns() + 180_000_000_000)
                witness_path.write_bytes(b"changed!")
                errors = binding.close()
                self.assertTrue(any(row["domain"] == "actual producer store" for row in errors))
                self.assertEqual(dict(binding.observers)["actual producer store"].rechecks, 1)

    @unittest.skipUnless(sv.sys.platform == "linux", "owned Linux process path")
    def test_expired_preparation_still_rejects_before_any_producer_is_observed(self):
        for enabled in (False, True):
            with self.subTest(parallel=enabled), tempfile.TemporaryDirectory() as name:
                folder = Path(name).resolve()
                binding, spec = self.product_fixture(folder, {})
                with self.assertRaisesRegex(ValueError, "original qualification deadline expired"):
                    with sv.independent_processes(enabled=enabled, workers=2):
                        installation.prepare_eight(binding, spec, folder, time.monotonic_ns() - 1)
                self.assertEqual(binding.observers, [])
                self.assertEqual(binding.close(), [])


if __name__ == "__main__":
    unittest.main()
