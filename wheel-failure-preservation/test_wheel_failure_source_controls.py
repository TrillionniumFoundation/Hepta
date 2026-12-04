"""Failure-custody source controls; all compiler and release calls are explicit data stubs."""
from pathlib import Path
from hashlib import sha256
from shutil import copyfile
from tempfile import TemporaryDirectory
import ast
import json
import os
import sys
import types
import unittest
from unittest import mock

BASE = Path(__file__).resolve().parent
BEFORE = BASE / "before/tools/hia_wheel_backend.py"
AFTER = BASE / "after/tools/hia_wheel_backend.py"


def backend(path, cold):
    wanted = {"_reference_distribution", "_host_binding_distribution",
              "_preserve_source_entry_failure", "build_wheel"}
    body = [n for n in ast.parse(path.read_bytes()).body
            if isinstance(n, ast.FunctionDef) and n.name in wanted]
    env = {"Path": Path, "TemporaryDirectory": TemporaryDirectory, "copyfile": copyfile,
           "_select_cold_inputs": cold}
    exec(compile(ast.Module(body=body, type_ignores=[]), str(path), "exec"), env)
    return env["build_wheel"]


class Model:
    def __init__(self, root):
        self.root = root
        self.runner = root / "runner-temp"
        self.runner.mkdir()
        self.wheels = root / "wheels"
        self.calls = []
        self.work = None
        self.cause = ValueError("original cause remains")
        self.failure = RuntimeError("original captured-source child failure")
        self.failure.__cause__ = self.cause
        self.extra_record = False
        self.nonregular = False
        self.success = False
        self.raw = {
            "request.json": b'{"request":"exact original"}\n',
            "entry.py": b"# original entry bytes\n",
            "imports.py": b"# original imports bytes\n",
            "stdout": b"\x00\xff" + bytes(range(256)),
            "stderr": b"original complete inner error\n\x80",
            "returncode.json": b'{"returncode":7}\n',
            "result.json": b"",
        }

    def cold(self, work):
        self.work = work
        self.calls.append("cold")
        return work / "compiler.bin", work / "cold.json"

    def build(self, output, compiler, report):
        self.calls.append("build")
        assert output == self.work / "release"
        if self.success:
            output.mkdir()
            wheel = output / "owned-0-py3-none-any.whl"
            wheel.write_bytes(b"opaque wheel bytes, never executed")
            return wheel
        records = [output / "component.source-entry"]
        if self.extra_record:
            records.append(self.work / "other.source-entry")
        for record in records:
            record.mkdir(parents=True)
            for name, raw in self.raw.items():
                (record / name).write_bytes(raw)
            if self.nonregular:
                (record / "not-regular").symlink_to(self.root / "absent")
        raise self.failure

    def run(self, *, before=False, runner="valid"):
        tools = types.ModuleType("tools")
        tools.__path__ = []
        sdist = types.ModuleType("tools.hia_native_sdist")
        sdist.is_portable_source = lambda: False
        sdist.run_portable_hook = lambda *a: (_ for _ in ()).throw(AssertionError("portable build attempted"))
        release = types.ModuleType("tools.build_hia_reference_release")
        release.build = self.build
        environment = dict(os.environ)
        if runner == "valid":
            environment["RUNNER_TEMP"] = str(self.runner)
        elif runner is None:
            environment.pop("RUNNER_TEMP", None)
        else:
            environment["RUNNER_TEMP"] = runner
        with mock.patch.dict(os.environ, environment, clear=True), mock.patch.dict(
            sys.modules, {m.__name__: m for m in (tools, sdist, release)}
        ):
            return backend(BEFORE if before else AFTER, self.cold)(
                self.wheels, {"hia.reference-wheel": "true"})

    def kept(self):
        return sorted(self.runner.glob("hia-wheel-failure-*"))


class WheelFailureCustodySourceControls(unittest.TestCase):
    def test_00_original_failure_record_is_deleted_by_original_temporary_cleanup(self):
        with TemporaryDirectory() as d:
            model = Model(Path(d))
            with self.assertRaises(RuntimeError) as observed:
                model.run(before=True)
            self.assertIs(observed.exception, model.failure)
            self.assertFalse(model.work.exists())
            self.assertEqual(model.kept(), [])

    def test_01_complete_original_binary_streams_survive_all_backend_cleanup(self):
        with TemporaryDirectory() as d:
            model = Model(Path(d))
            with self.assertRaises(RuntimeError) as observed:
                model.run()
            self.assertIs(observed.exception, model.failure)
            self.assertIs(observed.exception.__cause__, model.cause)
            self.assertEqual(model.calls, ["cold", "build"])
            self.assertFalse(model.work.exists())
            kept, = model.kept()
            manifest = json.loads((kept / "manifest.json").read_bytes())
            self.assertEqual(manifest["status"], "COMPLETE")
            self.assertEqual(manifest["records"], ["release/component.source-entry"])
            self.assertEqual(len(manifest["files"]), len(model.raw))
            for row in manifest["files"]:
                raw = (kept / row["path"]).read_bytes()
                self.assertEqual(raw, model.raw[Path(row["path"]).name])
                self.assertEqual(row["bytes"], len(raw))
                self.assertEqual(row["sha256"], sha256(raw).hexdigest())
            self.assertTrue(any("COMPLETE" in s and str(kept) in s for s in model.failure.__notes__))

    def test_02_original_successful_wheel_and_cleanup_are_unchanged(self):
        for before in (True, False):
            with self.subTest(before=before), TemporaryDirectory() as d:
                model = Model(Path(d))
                model.success = True
                name = model.run(before=before)
                self.assertEqual(name, "owned-0-py3-none-any.whl")
                self.assertEqual((model.wheels / name).read_bytes(), b"opaque wheel bytes, never executed")
                self.assertFalse(model.work.exists())
                self.assertEqual(model.kept(), [])
                self.assertEqual(model.calls, ["cold", "build"])

    def test_03_missing_invalid_or_redirected_runner_temp_never_masks_original_or_falls_back(self):
        for kind in ("unset", "relative", "missing", "symlink"):
            with self.subTest(kind=kind), TemporaryDirectory() as d:
                model = Model(Path(d))
                if kind == "unset":
                    runner = None
                elif kind == "relative":
                    runner = "relative-unowned-path"
                elif kind == "missing":
                    runner = str(model.root / "not-created")
                else:
                    link = model.root / "redirect"
                    link.symlink_to(model.runner, target_is_directory=True)
                    runner = str(link)
                with self.assertRaises(RuntimeError) as observed:
                    model.run(runner=runner)
                self.assertIs(observed.exception, model.failure)
                self.assertIs(observed.exception.__cause__, model.cause)
                self.assertTrue(any("preservation failed" in s for s in model.failure.__notes__))
                self.assertFalse(model.work.exists())
                self.assertEqual(model.kept(), [])
                self.assertFalse((model.root / "not-created").exists())

    def test_04_partial_record_failure_is_marked_hold_and_keeps_original_exception(self):
        with TemporaryDirectory() as d:
            model = Model(Path(d))
            model.nonregular = True
            with self.assertRaises(RuntimeError) as observed:
                model.run()
            self.assertIs(observed.exception, model.failure)
            self.assertIs(observed.exception.__cause__, model.cause)
            kept, = model.kept()
            report = json.loads((kept / "manifest.json").read_bytes())
            self.assertEqual(report["status"], "HOLD")
            self.assertEqual(report["error"]["type"], "ValueError")
            self.assertIn("non-regular", report["error"]["message"])
            self.assertFalse((kept / "release/component.source-entry/not-regular").exists())
            self.assertTrue(any("HOLD" in s and str(kept) in s for s in model.failure.__notes__))

    def test_05_each_actual_child_record_is_retained_without_inventing_missing_results(self):
        with TemporaryDirectory() as d:
            model = Model(Path(d))
            del model.raw["result.json"]
            model.extra_record = True
            with self.assertRaises(RuntimeError):
                model.run()
            kept, = model.kept()
            report = json.loads((kept / "manifest.json").read_bytes())
            self.assertEqual(report["status"], "COMPLETE")
            self.assertEqual(report["records"], ["other.source-entry", "release/component.source-entry"])
            self.assertEqual(len(report["files"]), 2 * len(model.raw))
            for record in report["records"]:
                self.assertEqual({p.name for p in (kept / record).iterdir()}, set(model.raw))
                for name, raw in model.raw.items():
                    self.assertEqual((kept / record / name).read_bytes(), raw)

    def test_06_preservation_io_failure_does_not_replace_original_failure_chain(self):
        with TemporaryDirectory() as d:
            model = Model(Path(d))
            with mock.patch("tempfile.mkdtemp", side_effect=PermissionError("explicit runner destination denied")):
                # Patch only after the original wheel TemporaryDirectory has been created.
                pass
            original_build = model.build
            def fail_after_setup(*args):
                import tempfile
                with mock.patch.object(tempfile, "mkdtemp", side_effect=PermissionError("explicit runner destination denied")):
                    try:
                        original_build(*args)
                    except RuntimeError:
                        # The actual retention runs after this method unwinds; install via outer context below.
                        raise
            original_cold = model.cold
            patches = []
            def cold(work):
                values = original_cold(work)
                p = mock.patch("tempfile.mkdtemp", side_effect=PermissionError("explicit runner destination denied"))
                p.start()
                patches.append(p)
                return values
            model.cold = cold
            try:
                with self.assertRaises(RuntimeError) as observed:
                    model.run()
            finally:
                for p in reversed(patches):
                    p.stop()
            self.assertIs(observed.exception, model.failure)
            self.assertIs(observed.exception.__cause__, model.cause)
            self.assertTrue(any("PermissionError" in s for s in model.failure.__notes__))
            self.assertEqual(model.kept(), [])

    def test_07_original_systemexit_is_preserved_and_records_are_never_executed(self):
        with TemporaryDirectory() as d:
            model = Model(Path(d))
            model.failure = SystemExit(7)
            with self.assertRaises(SystemExit) as observed:
                model.run()
            self.assertIs(observed.exception, model.failure)
            self.assertEqual(observed.exception.code, 7)
            kept, = model.kept()
            self.assertEqual(json.loads((kept / "manifest.json").read_bytes())["status"], "COMPLETE")
            self.assertEqual(model.calls, ["cold", "build"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
