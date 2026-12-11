"""Real wheel entry points run without checkout imports or native substitutes."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from hepta.hia_agent_macro_policy import wire
from tests.test_hia_agent_macro_policy import comparison, state

ROOT = Path(__file__).resolve().parents[1]

# This guard belongs only to the disposable installed interpreter. A fresh
# isolated child must not borrow source-tree imports or launch a substitute.
ISOLATION_GUARD = '''
import importlib.abc
import sys
class NoCheckoutImports(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname in {"tools", "tests"} or fullname.startswith(("tools.", "tests.")):
            raise AssertionError("installed CLI imported checkout code: " + fullname)
sys.meta_path.insert(0, NoCheckoutImports())
def refuse_child(event, arguments):
    if event == "subprocess.Popen":
        raise AssertionError("installed CLI launched an unavailable native substitute")
sys.addaudithook(refuse_child)
'''


class MacroInstalledCliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-macro-wheel-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.root = Path(cls.temporary.name)
        cls.source = cls.root / "source"
        cls.source.mkdir()
        # Build an actual release wheel, while leaving the audited checkout
        # untouched. No build output is later available on the import path.
        for name in ("hepta", "docs", "examples/hia_bootstrap"):
            shutil.copytree(ROOT / name, cls.source / name,
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        for name in ("setup.py", "pyproject.toml", "MANIFEST.in",
                     "tools/hia_artifact_publication_syscalls.S",
                     "tools/generate_hia_artifact_publication.py",
                     "tests/fixtures/hia_compiler_rename_reference.json.gz"):
            destination = cls.source / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, destination)
        cls.environment = {key: value for key, value in os.environ.items()
                           if key not in {"PYTHONPATH", "PYTHONHOME"}
                           and not key.startswith(("HEPTA_", "HIA_TRANSPORT_"))}
        cls.environment.update(PYTHONDONTWRITEBYTECODE="1", PIP_DISABLE_PIP_VERSION_CHECK="1",
                               PIP_CONFIG_FILE=os.devnull)

        def setup_run(argv):
            result = subprocess.run(argv, cwd=cls.root, env=cls.environment,
                                    capture_output=True, text=True, timeout=90)
            if result.returncode:
                raise AssertionError((argv, result.returncode, result.stdout, result.stderr))
            return result

        wheels = cls.root / "wheels"
        setup_run([sys.executable, "-B", "-m", "pip", "wheel", "--no-deps",
                   "--no-build-isolation", "--no-index", "--no-cache-dir",
                   "--wheel-dir", str(wheels), str(cls.source)])
        wheel, = wheels.glob("*.whl")
        cls.venv = cls.root / "venv"
        setup_run([sys.executable, "-B", "-m", "venv", "--without-pip", str(cls.venv)])
        cls.python = cls.venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        setup_run([sys.executable, "-B", "-m", "pip", "--python", str(cls.python),
                   "install", "--no-deps", "--no-index", "--no-cache-dir", "--no-compile", str(wheel)])
        paths = json.loads(setup_run([str(cls.python), "-I", "-B", "-c",
            "import json,sysconfig; print(json.dumps(sysconfig.get_paths()))"]).stdout)
        cls.site = Path(paths["purelib"])
        cls.console = Path(paths["scripts"]) / ("hia-macro.exe" if os.name == "nt" else "hia-macro")
        (cls.site / "sitecustomize.py").write_text(ISOLATION_GUARD)
        cls.cwd = cls.root / "unrelated"
        cls.cwd.mkdir()
        # Matching spellings in cwd cannot repair an incomplete installed
        # native selection or become executable imports.
        for name in ("rust/hia-ndu-bridge/upstream.json", "tools/build_hia_ndu_bridge.py"):
            path = cls.cwd / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("not the selected package's build asset\n")

    def invoke(self, mode, data, *, console=False, extra=()):
        directory = Path(tempfile.mkdtemp(prefix="case-", dir=self.root))
        source, output = directory / "input.json", directory / "result.json"
        source.write_bytes(wire(data))
        entry = [str(self.console)] if console else ["-m", "hepta.hia_agent_macro_cli"]
        # Executing the console script with its installed interpreter also
        # works when the temporary filesystem disallows direct script exec.
        command = [str(self.python), "-I", "-B", *entry, mode,
                   "--input", str(source), "--output", str(output), *map(str, extra)]
        process = subprocess.run(command, cwd=self.cwd, env=self.environment,
                                 capture_output=True, text=True, timeout=20)
        self.assertEqual(process.stderr, "", process.stderr)
        self.assertTrue(output.is_file(), (process.returncode, process.stdout))
        return process, json.loads(output.read_bytes()), output

    def test_installed_module_and_discovery_do_not_require_repository_tools(self):
        process, result, output = self.invoke("ordinary", state())
        self.assertEqual(process.returncode, 0, process.stdout)
        self.assertEqual(result["status"], "ADVISORY")
        self.assertEqual(result["selected_id"], "measure")
        self.assertFalse(result["native_ndu_evaluated"])
        self.assertFalse(result["execution_authorized"])
        self.assertGreater(result["controller_wall_ns"], 0)
        if os.name != "nt":
            self.assertEqual(output.stat().st_mode & 0o777, 0o600)
        child = subprocess.run([str(self.python), "-I", "-B", "-c", '''
import importlib.metadata,json,sys
import hepta.hia_agent_macro_cli as cli
from hepta.hia_agent_macro_discovery import macro_policy_guidance
entry = [x.value for x in importlib.metadata.distribution("hia-core").entry_points
         if x.group == "console_scripts" and x.name == "hia-macro"]
print(json.dumps({"module":cli.__file__,"entry":entry,"guidance":macro_policy_guidance({}),
                  "sys_path":sys.path}))
'''], cwd=self.cwd, env=self.environment, capture_output=True, text=True, timeout=20)
        self.assertEqual(child.returncode, 0, child.stderr)
        observed = json.loads(child.stdout)
        self.assertEqual(observed["module"], str(self.site / "hepta/hia_agent_macro_cli.py"))
        self.assertEqual(observed["entry"], ["hepta.hia_agent_macro_cli:main"])
        self.assertNotIn(str(ROOT), observed["sys_path"])
        self.assertNotIn(str(self.source), observed["sys_path"])
        guidance = observed["guidance"]
        self.assertTrue(guidance["entrypoint"].startswith("python -m hepta.hia_agent_macro_cli "))
        self.assertFalse(guidance["mcp_tool_registered"])
        self.assertFalse(guidance["entrypoint_delivery"]["native_bridge_packaged"])
        self.assertFalse(guidance["entrypoint_delivery"]["repository_tools_import_required"])

    @unittest.skipIf(os.name == "nt", "Windows console launcher is a native executable")
    def test_real_installed_console_entry_runs_the_same_ordinary_policy(self):
        process, result, _ = self.invoke("ordinary", state(), console=True)
        self.assertEqual(process.returncode, 0, process.stdout)
        self.assertEqual(result["policy"], "full_budget_argmin")
        self.assertEqual(result["next_action"], "evaluate")
        self.assertFalse(result["net_benefit_established"])

    def test_installed_advice_retains_a_charged_missing_bridge_result(self):
        process, result, _ = self.invoke("advise", state())
        self.assertEqual(process.returncode, 2)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["reason"], "native_bridge_unavailable")
        self.assertFalse(result["native_ndu_evaluated"])
        self.assertFalse(result["execution_authorized"])
        self.assertGreater(result["ledger_entry"]["wall_ns"], 0)

    def test_installed_native_advice_requires_its_source_assets_and_never_borrows_cwd(self):
        process, result, _ = self.invoke("advise", state(), extra=(
            "--native-binary", self.cwd / "unavailable-native",
            "--native-build-receipt", self.cwd / "unavailable-receipt"))
        self.assertEqual(process.returncode, 2)
        self.assertEqual(result["status"], "BLOCKED")
        self.assertEqual(result["reason"], "native_evaluator_rejected")
        self.assertIn("matching source checkout", result["native_error"])
        self.assertFalse(result["native_ndu_evaluated"])
        self.assertFalse(result["net_benefit_established"])
        self.assertGreater(result["ledger_entry"]["wall_ns"], 0)

    def test_installed_assessment_preserves_hold_for_unqualified_fixture_evidence(self):
        process, result, _ = self.invoke("assess", comparison())
        self.assertEqual(process.returncode, 2)
        self.assertEqual(result["p1_acceptance"], "HOLD")
        self.assertFalse(result["economic_benefit_established"])
        self.assertFalse(result["observed_scope_positive"])
        self.assertFalse(result["execution_authorized"])
        self.assertIn("original_receipts_not_independently_authenticated", result["reasons"])


if __name__ == "__main__":
    unittest.main()
