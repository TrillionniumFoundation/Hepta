"""Fresh import controls with real clean Git fixtures, without native qualification."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
IMPORTS = "tools/hia_native_package_imports.py"
ENTRY = "tools/hia_native_package_entry.py"

BUILDER = r'''from pathlib import Path
from hashlib import sha256
import importlib
import json
import subprocess
import sys
import types

ROOT = Path(__file__).resolve().parents[1]
MODE = @MODE@

def build(output, compiler, cold_report):
    from tools.hia_native_package_imports import active_context
    context = active_context(ROOT)
    if context is None:
        raise ValueError("fixture has no real captured import context")
    path = ROOT / "tools/payload.py"
    original = context.inputs["tools/payload.py"]
    if MODE == "temporary-disk-replacement":
        path.write_bytes(b"def value():\n    return 999\n")
    if MODE == "untracked-module":
        (ROOT / "tools/untracked.py").write_text("value = 1\n")
        importlib.import_module("tools.untracked")
    try:
        from tools import payload
        value = payload.value()
    finally:
        if MODE == "temporary-disk-replacement":
            path.write_bytes(original)
    if MODE == "late-file":
        path.write_bytes(original + b"# late modification\n")
    elif MODE == "unloaded-file":
        (ROOT / "tools/unloaded.py").write_text("changed = True\n")
    elif MODE == "replace-module":
        foreign = types.ModuleType("tools.payload")
        foreign.__file__ = str(path)
        sys.modules["tools.payload"] = foreign
    elif MODE == "foreign-alias":
        foreign = types.ModuleType("foreign_payload")
        foreign.__file__ = str(path)
        sys.modules["foreign_payload"] = foreign
    elif MODE == "loader-replacement":
        payload.__loader__ = None
    elif MODE == "namespace-path":
        sys.modules["tools"].__path__.append(str(ROOT.parent))
    elif MODE == "package-path":
        import hepta
        hepta.__path__.append(str(ROOT.parent))
    elif MODE == "finder-removed":
        sys.meta_path.remove(context)
    elif MODE == "changed-head":
        subprocess.run(["git", "-C", str(ROOT), "commit", "--allow-empty", "-qm", "changed head"], check=True)
    elif MODE == "late-entry":
        target = ROOT / "tools/hia_native_package_entry.py"
        target.write_bytes(target.read_bytes() + b"# late entry\n")
    elif MODE == "late-import-owner":
        target = ROOT / "tools/hia_native_package_imports.py"
        target.write_bytes(target.read_bytes() + b"# late owner\n")
    context.verify()
    output = Path(output)
    output.mkdir(mode=0o700)
    wheel = output / "fixture-0-py3-none-any.whl"
    raw = ("HOST_SOURCE_EXECUTION_FIXTURE_ONLY:" + str(value)).encode()
    wheel.write_bytes(raw)
    (output / "build.json").write_text(json.dumps({
        "wheel_sha256": sha256(raw).hexdigest(),
        "scope": "HOST_SOURCE_EXECUTION_FIXTURE_ONLY",
        "native_execution": False, "wheel_qualification": False,
        "value": value, "host_source_head": context.head,
        "execution": context.receipt}, sort_keys=True) + "\n")
    return wheel
'''

class NativePackageImportsTests(unittest.TestCase):
    def setUp(self):
        records = os.environ.get("HIA_PACKAGE_IMPORT_TEST_RECORDS")
        if records:
            base = Path(records).resolve(strict=True)
            self.root = Path(tempfile.mkdtemp(prefix=self._testMethodName + "-", dir=base)).resolve()
        else:
            temporary = tempfile.TemporaryDirectory(prefix="hia-captured-imports-")
            self.addCleanup(temporary.cleanup)
            self.root = Path(temporary.name).resolve()

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.root), *args], stderr=subprocess.PIPE)

    def fixture(self, mode="normal"):
        files = {
            IMPORTS: (ROOT / IMPORTS).read_bytes(),
            ENTRY: (ROOT / ENTRY).read_bytes(),
            "tools/build_hia_default_release.py": BUILDER.replace("@MODE@", repr(mode)).encode(),
            "tools/payload.py": b"def value():\n    return 1\n",
            "tools/unloaded.py": b"not_imported = True\n",
            "hepta/__init__.py": b"# ordinary package path control\n",
        }
        for name, raw in files.items():
            target = self.root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
            target.chmod(0o644)
        self.git("init", "-q")
        self.git("config", "user.name", "Captured import controls")
        self.git("config", "user.email", "captured-imports@example.invalid")
        self.git("add", "--all")
        self.git("commit", "-qm", "captured source fixture")
        return files

    def launch(self, mode="normal", *, preload=False):
        files = self.fixture(mode)
        path = self.root / ENTRY
        script = ("__file__=" + repr(str(path))
                  + "\n_CAPTURING_ENTRY_BYTES=" + repr(files[ENTRY])
                  + "\n_CAPTURING_IMPORT_BYTES=" + repr(files[IMPORTS]))
        if preload:
            script += "\nimport sys,types;sys.modules['tools']=types.ModuleType('tools')"
        script += "\nexec(compile(_CAPTURING_ENTRY_BYTES,__file__,'exec',dont_inherit=True,optimize=0),globals())"
        request = {"root": str(self.root), "output": str(self.root / "out"),
                   "compiler": str(self.root / "fixture.compiler"),
                   "cold_report": str(self.root / "fixture.cold"),
                   "result": str(self.root / "result.json")}
        (self.root / "intent.json").write_text(json.dumps({
            "scope": "HOST_SOURCE_EXECUTION_FIXTURE_ONLY", "request": request,
            "mode": mode, "preloaded_tools": preload, "native_execution": False,
            "wheel_qualification": False}, sort_keys=True) + "\n")
        run = subprocess.run([sys.executable, "-I", "-B", "-c", script, json.dumps(request)],
                             capture_output=True, timeout=30)
        (self.root / "stdout").write_bytes(run.stdout)
        (self.root / "stderr").write_bytes(run.stderr)
        (self.root / "terminal.json").write_text(json.dumps({"returncode": run.returncode}) + "\n")
        return run

    def refusal(self, mode, message):
        run = self.launch(mode)
        self.assertNotEqual(run.returncode, 0, run.stdout)
        self.assertIn(message, run.stderr.decode())
        self.assertFalse((self.root / "result.json").exists())

    def test_fresh_entry_executes_complete_captured_git_sources(self):
        run = self.launch()
        self.assertEqual(run.returncode, 0, run.stderr.decode())
        result = json.loads((self.root / "result.json").read_bytes())
        report = json.loads((self.root / "out/build.json").read_bytes())
        self.assertEqual(report["value"], 1)
        self.assertFalse(report["native_execution"])
        self.assertFalse(report["wheel_qualification"])
        self.assertEqual(result["host_source_head"], self.git("rev-parse", "HEAD").decode().strip())
        self.assertEqual(len(result["host_execution"]["captured_python_sources"]), 6)
        self.assertFalse(result["host_execution"]["preloaded_implementation_modules_allowed"])

    def test_import_executes_captured_bytes_during_temporary_disk_replacement(self):
        run = self.launch("temporary-disk-replacement")
        self.assertEqual(run.returncode, 0, run.stderr.decode())
        self.assertEqual(json.loads((self.root / "out/build.json").read_bytes())["value"], 1)
        self.assertEqual((self.root / "tools/payload.py").read_bytes(), b"def value():\n    return 1\n")

    def test_preloaded_implementation_is_refused(self):
        run = self.launch(preload=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("fresh implementation namespace", run.stderr.decode())

    def test_late_executed_source_change_is_refused(self):
        self.refusal("late-file", "source became dirty")

    def test_late_unloaded_source_change_is_refused(self):
        self.refusal("unloaded-file", "source became dirty")

    def test_replaced_loaded_module_is_refused(self):
        self.refusal("replace-module", "bypassed captured execution")

    def test_external_alias_of_source_is_refused(self):
        self.refusal("foreign-alias", "alias bypassed captured execution")

    def test_changed_loader_is_refused(self):
        self.refusal("loader-replacement", "loader or location changed")

    def test_changed_namespace_path_is_refused(self):
        self.refusal("namespace-path", "package search path changed")

    def test_changed_ordinary_package_path_is_refused(self):
        self.refusal("package-path", "package search path changed")

    def test_removed_captured_finder_is_refused(self):
        self.refusal("finder-removed", "owner is not active")

    def test_untracked_python_cannot_fall_back_to_disk_loader(self):
        self.refusal("untracked-module", "outside captured source")

    def test_changed_commit_is_refused(self):
        self.refusal("changed-head", "Git head changed")

    def test_late_entry_is_refused(self):
        self.refusal("late-entry", "source became dirty")

    def test_late_import_owner_is_refused(self):
        self.refusal("late-import-owner", "source became dirty")

    def test_real_entry_and_import_owner_are_registered_host_inputs(self):
        from tools.hia_selfhost_contract import SOURCE_FILES
        lines = (ROOT / "MANIFEST.in").read_text().splitlines()
        for name in (IMPORTS, ENTRY, "tests/test_hia_native_package_imports.py"):
            self.assertEqual(SOURCE_FILES.count(name), 1)
            self.assertEqual(lines.count("include " + name), 1)

    def test_long_lived_old_import_delegates_to_actual_new_clean_source(self):
        self.fixture()
        script = r'''from pathlib import Path
import json,sys,subprocess
root=Path(sys.argv[1])
sys.path.insert(0,str(root))
from tools import payload
from tools.hia_native_package_imports import run_clean_build
assert payload.value()==1
old_head=subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"]).decode().strip()
(root/"tools/payload.py").write_bytes(b"def value():\n    return 2\n")
subprocess.run(["git","-C",str(root),"add","tools/payload.py"],check=True)
subprocess.run(["git","-C",str(root),"commit","-qm","real current source version two"],check=True)
new_head=subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"]).decode().strip()
assert new_head != old_head and payload.value()==1
wheel=run_clean_build(root,root/"out",root/"fixture.compiler",root/"fixture.cold")
report=json.loads((root/"out/build.json").read_bytes())
assert report["value"]==2 and payload.value()==1
assert report["host_source_head"]==new_head
(root/"long-lived-result.json").write_text(json.dumps({
    "old_head":old_head,"actual_child_head":new_head,"old_loaded_value":1,
    "actual_fresh_value":report["value"],"native_execution":False,
    "wheel_qualification":False})+"\n")
'''
        run = subprocess.run([sys.executable, "-I", "-B", "-c", script, str(self.root)],
                             capture_output=True, timeout=30)
        (self.root / "long-lived.stdout").write_bytes(run.stdout)
        (self.root / "long-lived.stderr").write_bytes(run.stderr)
        self.assertEqual(run.returncode, 0, run.stderr.decode())
        row = json.loads((self.root / "long-lived-result.json").read_bytes())
        self.assertEqual((row["old_loaded_value"], row["actual_fresh_value"]), (1, 2))

if __name__ == "__main__":
    unittest.main()
