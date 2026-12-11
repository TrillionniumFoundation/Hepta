"""Run the actual current compiler gate and all retained current-control methods.

The eleven original current-control methods retain their complete source and
reader constants. A private physical fixture supplies eight explicitly named
NDU preimages. Actual current qualification remains a mandatory separate source
scope; neither scope confers a native, cold, installation or delivery claim.
"""
from __future__ import annotations

import argparse
from hashlib import sha1, sha256
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools import hia_current_compiler_binding_history as history
from tools import qualify_hia_current_source_compiler_binding as current
from tools.export_hia_native_cold_bootstrap import Capture, git, git_identity, physical
from tools.hia_core_host_custody import ARCHIVE_PATH, DECODER_SOURCE, capture_archive
from tools.generate_hia_core_host_custody import generated

SELF = "tools/qualify_hia_constructor_source_compiler_binding.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
ORIGINAL_MODULE = "tests.test_hia_current_source_compiler_binding"
ORIGINAL_TEST = ORIGINAL_MODULE.replace(".", "/") + ".py"
ORIGINAL_TEST_PIN = {'bytes': 10759, 'sha256': '020bc93a4ed56313ff6d63c8ce1b3d63769701c5dffeaec137a111f23ea960fd'}
ORIGINAL_IDS = ('tests.test_hia_current_source_compiler_binding.CurrentSourceCompilerBindingTests.test_actual_authors_and_strict_successor_reproduce_all_five_current_graphs',
 'tests.test_hia_current_source_compiler_binding.CurrentSourceCompilerBindingTests.test_both_scopes_pass_and_restore_the_original_module_binding',
 'tests.test_hia_current_source_compiler_binding.CurrentSourceCompilerBindingTests.test_changed_partial_appended_and_wrong_stage_current_graphs_are_refused',
 'tests.test_hia_current_source_compiler_binding.CurrentSourceCompilerBindingTests.test_complete_historical_fixture_is_fenced_after_original_methods',
 'tests.test_hia_current_source_compiler_binding.CurrentSourceCompilerBindingTests.test_current_author_must_still_reproduce_production_after_original_tests',
 'tests.test_hia_current_source_compiler_binding.CurrentSourceCompilerBindingTests.test_current_graph_cannot_mask_a_different_actual_author_output',
 'tests.test_hia_current_source_compiler_binding.CurrentSourceCompilerBindingTests.test_current_reader_successors_cannot_select_old_partial_or_foreign_bytes',
 'tests.test_hia_current_source_compiler_binding.CurrentSourceCompilerBindingTests.test_full_original_method_bytes_and_all_eleven_ids_are_preserved',
 'tests.test_hia_current_source_compiler_binding.CurrentSourceCompilerBindingTests.test_original_discovery_cannot_omit_one_method',
 'tests.test_hia_current_source_compiler_binding.CurrentSourceCompilerBindingTests.test_original_tests_authors_readers_and_old_authority_cannot_be_rewritten',
 'tests.test_hia_current_source_compiler_binding.CurrentSourceCompilerBindingTests.test_selfhost_relation_requires_complete_current_bytes_and_exact_inverse')
GENERATED = (ARCHIVE_PATH, DECODER_SOURCE)
CHILD = r'''
import importlib, json, pathlib, sys, traceback, unittest
source, destination = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
sys.path.insert(0, str(source))
from tools import qualify_hia_constructor_source_compiler_binding as gate
from tools.run_hia_unittest_gate import load_declared_suite, run_suite
report = {"schema": "hepta.hia.compiler-binding-original-current-controls.v1",
          "scope": "NAMED_PRE_CONSTRUCTOR_DATA_ORIGINAL_ELEVEN_METHODS",
          "passed": False, "current_source_qualification": False,
          "native_execution_claimed": False, "whole_cold_qualified": False,
          "whole_native_delivery_qualified": False}
try:
    gate.require(gate.ROOT == source, "historical controls imported another source")
    raw = (source / gate.ORIGINAL_TEST).read_bytes()
    gate.require(gate.pin(raw) == gate.ORIGINAL_TEST_PIN, "complete original current methods differ")
    module = importlib.import_module(gate.ORIGINAL_MODULE)
    gate.require(pathlib.Path(module.__file__).absolute() == source / gate.ORIGINAL_TEST,
                 "original methods imported another physical source")
    selected, identities = load_declared_suite([gate.ORIGINAL_MODULE])
    gate.require(identities == gate.ORIGINAL_IDS and selected.countTestCases() == 11,
                 "complete original current eleven-method inventory differs")
    class Observed(unittest.TestSuite):
        def run(self, result, debug=False):
            self.observed = result
            return super().run(result, debug=debug)
    suite = Observed(selected)
    passed = run_suite(suite, stream=sys.stderr)
    result = suite.observed
    report.update(method_source=gate.pin(raw), loaded_test_ids=list(identities),
                  tests_run=result.testsRun, failures=len(result.failures),
                  errors=len(result.errors), skips=len(result.skipped),
                  expected_failures=len(result.expectedFailures),
                  unexpected_successes=len(result.unexpectedSuccesses))
    gate.require(passed and result.testsRun == 11 and not any(report[key] for key in
                 ("failures", "errors", "skips", "expected_failures", "unexpected_successes")),
                 "complete original current control suite failed")
    report["passed"] = True
except BaseException:
    report["error"] = traceback.format_exc()
    raise
finally:
    with destination.open("x") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")
'''


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable compiler control input required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


class CurrentSource:
    def __init__(self, source):
        self.root = physical(Path(source).absolute(), directory=True)
        require(self.root == ROOT, "combined compiler controls must execute from their physical source")
        self.initial = git_identity(self.root)
        require(not self.initial["tracked_status"], "current tracked source has uncommitted changes")
        self.capture, self.rows, self.tree_rows = Capture(), {}, {}
        self.tree_raw = git(self.root, "ls-tree", "-r", "-z", "--full-tree", self.initial["head"])
        for line in self.tree_raw.split(b"\0"):
            if not line:
                continue
            metadata, raw_name = line.split(b"\t", 1)
            mode, kind, blob = metadata.decode("ascii").split()
            name = raw_name.decode("utf-8")
            path = PurePosixPath(name)
            require(str(path) == name and not path.is_absolute() and ".." not in path.parts
                    and mode in ("100644", "100755") and kind == "blob" and name not in self.tree_rows,
                    "complete tracked source tree contains an invalid member")
            self.tree_rows[name] = {"mode": mode, "git_blob": blob}
        require(self.tree_rows and all(name in self.tree_rows for name in
                (SELF, history.SELF, current.SELF, ORIGINAL_TEST)),
                "combined current gate sources are not committed members")
        require(self.read(SELF) == EXECUTED_SOURCE
                and pin(self.read(ORIGINAL_TEST)) == ORIGINAL_TEST_PIN,
                "executing complete gate or original method source differs")
        archive, self.host_custody = capture_archive(self.root)
        require(self.read(ARCHIVE_PATH) == archive and self.read(DECODER_SOURCE) == generated(),
                "original generated complete host custody inputs differ")

    def read(self, name):
        path = PurePosixPath(name)
        require(str(path) == name and not path.is_absolute() and ".." not in path.parts,
                "current control source path escaped")
        raw = self.capture.read(self.root / name, maximum=None)
        if name in self.tree_rows:
            row = self.tree_rows[name]
            blob = sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
            require(blob == row["git_blob"]
                    and bool((self.root / name).stat().st_mode & 0o111) == (row["mode"] == "100755"),
                    "actual current source differs from its complete Git member: " + name)
        else:
            require(name in GENERATED, "unregistered generated current control input: " + name)
        self.rows[name] = pin(raw)
        return raw

    def verify(self):
        self.capture.verify()
        require(git_identity(self.root) == self.initial
                and git(self.root, "ls-tree", "-r", "-z", "--full-tree", self.initial["head"]) == self.tree_raw,
                "complete current source Git identity changed")


def historical_fixture(source, replacements, destination):
    """Copy every current Git file, changing only the named complete preimages."""
    destination.mkdir(mode=0o700)
    captured, rows, changed = Capture(), {}, set()
    names = set(source.tree_rows) | set(GENERATED)
    require(set(replacements) <= names and len(replacements) in (0, 8),
            "historical control replacement domain differs")
    for name in sorted(names):
        actual = source.read(name)
        selected = replacements.get(name, actual)
        require((selected != actual) == (name in replacements),
                "historical control changed an undeclared source")
        if selected != actual:
            changed.add(name)
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with target.open("xb") as stream:
            stream.write(selected)
        target.chmod(0o500 if source.tree_rows.get(name, {}).get("mode") == "100755" else 0o400)
        require(captured.read(target, maximum=None) == selected,
                "complete physical historical input differs")
        rows[name] = {"current": pin(actual), "historical": pin(selected)}
    require(changed == set(replacements), "historical complete file difference set changed")
    captured.verify()
    source.verify()
    return captured, rows


def qualify(source, output):
    source, output = Path(source).absolute(), Path(output).absolute()
    require(not output.is_relative_to(source), "combined compiler evidence must be outside source")
    physical(output.parent, directory=True)
    output.mkdir(mode=0o700)
    report = {"schema": "hepta.hia.constructor-source-compiler-binding-gate.v1",
              "passed": False, "original_current_test_count": 11,
              "original_native_test_count": 11, "native_execution_claimed": False,
              "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
              "historical_qualification_reused": False}
    captured, fixture_capture = None, None
    try:
        captured = CurrentSource(source)
        replacements, report["constructor_history"] = history.historical_inputs(captured.read)
        report["actual_current"] = current.qualify(source, output / "actual-current")
        require(report["actual_current"]["passed"]
                and report["actual_current"]["historical"]["tests_run"] == 11,
                "actual current compiler binding and original native methods did not pass")
        fixture = output / "pre-constructor-source"
        fixture_capture, report["complete_file_relation"] = historical_fixture(captured, replacements, fixture)
        command = [sys.executable, "-I", "-B", "-c", CHILD, str(fixture),
                   str(output / "original-current-report.json")]
        with (output / "original-current-stdout.log").open("xb") as stdout, \
                (output / "original-current-stderr.log").open("xb") as stderr:
            process = subprocess.run(command, cwd=fixture, stdout=stdout, stderr=stderr,
                                     env={name: value for name, value in os.environ.items()
                                          if not name.startswith("PYTHON")})
        report["original_current"] = json.loads((output / "original-current-report.json").read_bytes())
        require(process.returncode == 0 and report["original_current"]["passed"]
                and report["original_current"]["tests_run"] == 11
                and report["original_current"]["loaded_test_ids"] == list(ORIGINAL_IDS),
                "original current methods did not all pass in their explicit historical input scope")
        fixture_capture.verify()
        captured.verify()
        final_inputs = current.Inputs(source)
        _, final_current = current.current_inputs(final_inputs)
        require(final_current == report["actual_current"]["current"],
                "actual current binding changed after historical controls")
        final_inputs.verify()
        report.update(passed=True, source_identity=captured.initial,
                      actual_current_sources_unchanged=True,
                      physical_historical_sources_unchanged=True,
                      complete_current_replay_after_original_controls=True,
                      host_custody=captured.host_custody)
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        try:
            if fixture_capture is not None:
                fixture_capture.verify()
            if captured is not None:
                captured.verify()
        except BaseException:
            report["passed"] = False
            report["terminal_custody_error"] = traceback.format_exc()
            raise
        finally:
            with (output / "report.json").open("x") as stream:
                json.dump(report, stream, indent=2, sort_keys=True)
                stream.write("\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = qualify(args.source, args.output)
    print(json.dumps({"passed": report["passed"], "original_native_tests": 11,
                      "original_current_tests": 11, "report": str(args.output / "report.json"),
                      "native_execution_claimed": False, "whole_native_delivery_qualified": False}))


if __name__ == "__main__":
    main()
