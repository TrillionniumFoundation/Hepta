"""Run retained NDU controls in named historical and actual current scopes.

The complete original ten-method suite runs in its exact physical source tree.
Eight source/profile controls also run against the actual current checkout.
Two additional current controls exercise every current relation and all fourteen
production graph authors; no current capture is relabelled as a 26-path tree.
"""
from __future__ import annotations
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]
HISTORICAL_COMMIT = "0a03b07ad853278b5eb4b5da2fdbf606b5faf63c"
TEST_SOURCE = "tests/test_hia_current_ndu_release_binding.py"
ORIGINAL_PIN = (8854, "d19e081098780ac4e1d107b9a019fadba8c0cc1aa4b254c965ce14de84c8f06e")
SELECTION = '''
def load_tests(loader, tests, pattern):
    from tests.hia_current_ndu_release_scope import select
    return select(loader, tests, pattern, CurrentNduReleaseBindingTests)

'''
ANCHOR = '\nif __name__ == "__main__":\n    unittest.main()\n'
HISTORICAL_METHODS = {
    "test_current_reader_preserves_nineteen_rows_and_adds_exact_seven",
    "test_current_prepare_runs_all_fourteen_bindings_and_both_original_loader_checks",
}


def original_source():
    current = (ROOT / TEST_SOURCE).read_bytes()
    chosen, anchor = SELECTION.encode(), ANCHOR.encode()
    if current.count(chosen) != 1 or current.count(anchor) != 1:
        raise ValueError("the one explicit NDU unittest selection differs")
    original = current.replace(chosen, b"", 1)
    if (len(original), sha256(original).hexdigest()) != ORIGINAL_PIN:
        raise ValueError("complete original ten NDU test methods or module changed")
    if original.replace(anchor, chosen + anchor, 1) != current:
        raise ValueError("complete NDU unittest source inverse/replay differs")
    return original


def git(*args):
    return subprocess.check_output(["git", "-c", "core.fsmonitor=false",
                                   "-c", "protocol.allow=never", "-c", "protocol.file.allow=always", *args],
                                   cwd=ROOT, timeout=120,
                                   env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0"))


def historical_fixture(destination):
    """Extract every tracked byte from the exact successful original commit."""
    commit = git("rev-parse", HISTORICAL_COMMIT + "^{commit}").decode().strip()
    if commit != HISTORICAL_COMMIT or git("show", commit + ":" + TEST_SOURCE) != original_source():
        raise ValueError("complete historical NDU test source provenance differs")
    # The original custody author checks actual HEAD, index and Git objects.
    # Keep that contract by creating ordinary Git metadata for this exact
    # historical tree before independently extracting every archived byte.
    command = ["git", "-c", "core.fsmonitor=false", "-c", "protocol.allow=never",
               "-c", "protocol.file.allow=always"]
    environment = dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0")
    subprocess.run([*command, "clone", "--shared", "--no-checkout", str(ROOT), str(destination)],
                   env=environment, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    # A shallow clone transfers referenced tips only. Import this separately
    # supplied original tip and its boundary through ordinary local Git.
    imported = subprocess.run([*command, "-C", str(destination), "fetch", "--no-tags", "--update-shallow",
                               str(ROOT), commit], env=environment, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, timeout=120)
    if imported.returncode != 0:
        raise ValueError("explicit local historical Git import failed: " +
                         (imported.stdout + imported.stderr).decode(errors="replace"))
    process = subprocess.Popen([*command, "archive", "--format=tar", commit],
                               cwd=ROOT, env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    names = []
    try:
        with tarfile.open(fileobj=process.stdout, mode="r|") as archive:
            for member in archive:
                name = Path(member.name)
                if name.is_absolute() or ".." in name.parts or not member.name:
                    raise ValueError("historical source has a noncanonical member path")
                target = destination / name
                if member.isdir():
                    target.mkdir(parents=True, exist_ok=True)
                elif member.isfile():
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with target.open("xb") as stream:
                        shutil.copyfileobj(archive.extractfile(member), stream, length=1 << 20)
                    # Git tree modes describe a normal 0644/0755 checkout;
                    # archive's default tar.umask can add group write access.
                    target.chmod(0o755 if member.mode & 0o111 else 0o644)
                    names.append(member.name)
                else:
                    raise ValueError("historical fixture requires complete regular source files")
        stderr = process.stderr.read()
        if process.wait(timeout=120) != 0 or stderr:
            raise ValueError("complete historical source extraction failed: " + stderr.decode(errors="replace"))
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
    expected = git("ls-tree", "-r", "--name-only", commit).decode().splitlines()
    if sorted(names) != sorted(expected) or (destination / TEST_SOURCE).read_bytes() != original_source():
        raise ValueError("complete historical fixture inventory differs")
    reset = subprocess.run([*command, "-C", str(destination), "reset", "--mixed", commit],
                           env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=120)
    if reset.returncode != 0:
        raise ValueError("original historical Git checkout failed: " +
                         (reset.stdout + reset.stderr).decode(errors="replace"))
    actual = subprocess.check_output([*command, "-C", str(destination), "rev-parse", "HEAD"],
                                     env=environment, timeout=30).decode().strip()
    if actual != commit:
        raise ValueError("historical Git checkout does not select the complete original commit")
    # Both files are prerequisites authored by the original checkout. They are
    # never substituted into the actual current tree or its physical captures.
    custody = subprocess.run([sys.executable, "-B", "-m", "tools.generate_hia_core_host_custody"],
                             cwd=destination, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             timeout=120)
    if custody.returncode != 0:
        raise ValueError("original historical host-custody author failed: " +
                         (custody.stdout + custody.stderr).decode(errors="replace"))
    return len(names)


class CurrentNduProductionScopeTests(unittest.TestCase):
    def test_complete_original_ten_controls_in_exact_historical_physical_fixture(self):
        with TemporaryDirectory(prefix="hia-ndu-original-ten-", dir=ROOT.parent) as path:
            fixture = Path(path)
            count = historical_fixture(fixture)
            result = subprocess.run([sys.executable, "-B", "tools/run_hia_unittest_gate.py",
                                     "tests.test_hia_current_ndu_release_binding"],
                                    cwd=fixture, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    timeout=900)
            observation = (result.stdout + result.stderr).decode(errors="replace")
            self.assertEqual(result.returncode, 0, observation)
            self.assertIn("Ran 10 tests", observation)
            self.assertTrue(observation.rstrip().endswith("OK"), observation)
            print(observation, end="" if observation.endswith("\n") else "\n", flush=True)
            print("\n" + json.dumps({
                "scope": "HISTORICAL_PHYSICAL_SOURCE_ONLY", "commit": HISTORICAL_COMMIT,
                "complete_tracked_files": count, "original_methods": 10,
                "original_methods_changed": False, "current_qualification_transferred": False,
                "current_physical_capture_rewritten": False, "passed": True}, sort_keys=True), flush=True)

    def test_actual_current_reader_keeps_the_complete_component_domain(self):
        from tools import hia_native_final_proof_consumer_prepare as current
        from tools import hia_current_prepare_product_binding as admission
        selected = current.component_reader(ROOT)
        expected = set(current.SIDECAR_CURRENT_PATHS) | set(admission.NATIVE_PATHS)
        self.assertEqual(set(current.COMPONENT_CURRENT_PATHS), expected)
        self.assertEqual(set(selected.current_files), expected)
        self.assertEqual(set(selected.previous_files), expected)
        self.assertEqual(len(expected), 33)
        self.assertEqual(len(current.NDU_CURRENT_PATHS), 26)
        self.assertEqual(len(current.SIDECAR_CURRENT_PATHS), 31)
        for name in expected:
            self.assertEqual(selected.current_files[name], (ROOT / name).read_bytes())
            self.assertEqual(selected.physical.rows[name][0], selected.current_files[name])
            self.assertEqual(selected.read(name), selected.previous_files[name])
        self.assertEqual(len(selected.ndu_record()["historical_predecessors"]), 7)
        self.assertEqual(selected.prepare_compiler_record()["complete_unique_paths"], 33)
        self.assertEqual(selected.prepare_compiler_record()["complete_relation_edges"], 37)
        self.assertEqual(selected.prepare_compiler_record()["complete_source_edges"], 6)
        selected.verify()

    def test_actual_current_prepare_runs_all_fourteen_graphs_and_original_loader_checks(self):
        from tools import hia_native_final_proof_consumer_prepare as current
        captured = current.Capture(ROOT)
        for name in current.COMPONENT_CURRENT_PATHS:
            captured.read(name)
        result = current.prepare(ROOT, write=False)
        self.assertEqual(result["retained_preparation"]["retained_graphs_replayed"], 14)
        self.assertEqual(result["native_final_ndu_binding_selection"]["retained_loader_checks"], 2)
        self.assertEqual(len(result["native_final_ndu_source_selection"]["historical_predecessors"]), 7)
        self.assertEqual(result["native_final_prepare_compiler_selection"]["complete_unique_paths"], 33)
        self.assertEqual(result["native_final_prepare_compiler_selection"]["complete_relation_edges"], 37)
        actual = result["native_final_prepare_compiler_selection"]["complete_physical_graph_construction"]
        self.assertEqual(actual["native_calls"], 104)
        self.assertEqual(actual["complete_actual_source_captures"], 162)
        self.assertIs(actual["actual_current_metadata_and_graphs_bound"], True)
        self.assertIn("native_final_sidecar_source_selection", result)
        self.assertIs(result["physical_capture_rewritten"], False)
        captured.verify()


def select(loader, tests, pattern, original_class):
    original_source()
    methods = set(loader.getTestCaseNames(original_class))
    if len(methods) != 10 or not HISTORICAL_METHODS <= methods:
        raise ValueError("complete original ten-method NDU inventory differs")
    suite = unittest.TestSuite(original_class(name) for name in sorted(methods - HISTORICAL_METHODS))
    suite.addTests(loader.loadTestsFromTestCase(CurrentNduProductionScopeTests))
    if suite.countTestCases() != 11:
        raise ValueError("eight current original and three explicit scope controls are required")
    return suite
