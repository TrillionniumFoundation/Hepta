"""Retain six exact historical native-default controls from branch 39db0eb5.

Every current input stays descriptor-bound. A private fixture receives complete
Git-identified predecessors and executes the two unchanged historical classes.
The existing eleven current controls and the sealed native owner remain exact.
This complete-checkout CI observer changes no shipping or native source domain
and grants no current product execution or native delivery qualification.
"""
from __future__ import annotations

import argparse
import ast
from copy import deepcopy
from hashlib import sha1, sha256
import json
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tests import hia_current_caller_input_profile as custody
from tools import hia_audit_package_successor as engine
from tools import hia_native_default_observer_dependency_successor as dependency_successor

SELF = "tools/qualify_hia_native_default_retained_controls.py"
PROFILE = "tests/fixtures/hia_native_default_retained_controls_v1.json"
PROFILE_PIN = {'bytes': 381178, 'sha256': 'a4f5ce20bc899e777bd098a23839e8ec5f9c027898ce894e7f0fae4ae1d7e4dd'}
BRANCH = "39db0eb5dedd529490db23d348aa3f5d4237fd65"
CURRENT = "63ac939d0a9b8174e11aac90f165044d07ad903d"
CONTROL = "tests/test_hia_native_default_distribution.py"
CLASSES = ("NativeFrontendContinuationControls", "NativeRetainedCallerProjectionControls")
MODULES = ("tests.hia_reference_profile_history", "tests.hia_installed_resource_history",
           "tools.hia_caller_view_source_history", "tests.hia_native_default_source_history",
           "tests.hia_reference_profile_migration")
NAMES = (
    "hepta/hia_agent_runner.py", "tests/fixtures/hia_caller_view_source_history_v1.json",
    "tests/fixtures/hia_caller_view_source_history_v2.json",
    "tests/fixtures/hia_installed_resource_successors_v2.json",
    "tests/fixtures/hia_native_default_source_predecessors.json",
    "tests/fixtures/hia_reference_profile_current_sources.json",
    "tests/fixtures/hia_reference_profile_successors.json",
    "tests/hia_installed_resource_history.py", "tests/hia_native_default_source_history.py",
    "tests/hia_reference_profile_history.py", "tests/hia_reference_profile_migration.py",
    "tests/test_hia_agent_installed_resources.py", "tests/test_hia_execution_budget_native.py",
    CONTROL, "tools/hia_caller_view_source_history.py", "tools/hia_wheel_backend.py",
)
DEPENDENCIES = ("tests/__init__.py", "tests/hia_current_caller_input_profile.py",
                "tools/hia_audit_package_successor.py", "tools/build_hia_native_distribution.py",
                "tools/hia_native_sdist.py")
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin = engine.require, engine.pin


def canonical(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def blob(raw):
    return sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def load_profile(capture):
    raw = capture.read(PROFILE)
    require(pin(raw) == PROFILE_PIN, "complete native-default retained authority differs")
    value = json.loads(raw)
    require(canonical(value) == raw and value["schema"] == "hepta.hia.native-default-retained-controls.v1"
            and value["branch_commit"] == BRANCH and value["current_source_commit"] == CURRENT
            and value["scope"] == "complete-git-checkout-historical-controls"
            and value["selected_classes"] == list(CLASSES)
            and set(value["source_relations"]) == set(NAMES)
            and set(value["observer_dependencies"]) == set(DEPENDENCIES)
            and value["current_production_retained_functions"] == {
                "hepta/hia_agent_runner.py": ["_sealed_native_functions", "main"]}
            and value["native_execution_claimed"] is False
            and value["current_product_qualification_granted"] is False
            and type(value["shipping_source_members_added"]) is int
            and value["shipping_source_members_added"] == 0
            and type(value["native_source_members_added"]) is int
            and value["native_source_members_added"] == 0,
            "native-default retained authority changed its exact historical scope")
    require(capture.read(SELF) == EXECUTED_SOURCE and Path(__file__).read_bytes() == EXECUTED_SOURCE,
            "native-default retained observer differs from its executing source")
    comparison = dependency_successor.comparison(capture, value, EXECUTED_SOURCE)
    for name, expected in value["observer_dependencies"].items():
        require(pin(comparison.source(name, capture.read(name))) == expected,
                "retained observer dependency differs: " + name)
    for module, name in ((custody, "tests/hia_current_caller_input_profile.py"),
                         (engine, "tools/hia_audit_package_successor.py")):
        require(Path(module.__file__).read_bytes() == capture.read(name),
                "retained observer imported another dependency")
    comparison.verify()
    return value


def predecessor(raw, row):
    result = engine.project(raw, row, reverse=True)
    require(engine.project(result, row, reverse=False) == raw
            and blob(result) == row["branch_git_blob"] and row["branch_mode"] == "100644",
            "complete historical source does not reproduce its fixed Git object")
    return result


def _ast(node):
    return ast.dump(node, include_attributes=False)


def validate_scope(physical, retained, profile):
    """Prove all eleven current controls and both unique production bodies stay exact."""
    previous = ast.parse(retained[CONTROL])
    selected = [node for node in previous.body if isinstance(node, ast.ClassDef) and node.name in CLASSES]
    require([node.name for node in selected] == list(CLASSES), "historical selected class inventory differs")
    expected = ["retained_native_default_39db." + node.name + "." + name
                for node in selected for name in sorted(item.name for item in node.body
                    if isinstance(item, ast.FunctionDef) and item.name.startswith("test_"))]
    require(len(expected) == len(set(expected)) == 6 and expected == profile["selected_test_ids"],
            "complete historical six-control inventory differs")
    reduced = deepcopy(previous)
    reduced.body = [node for node in reduced.body
        if not (isinstance(node, ast.ClassDef) and node.name in CLASSES)
        and not (isinstance(node, ast.Import) and
                 [(item.name, item.asname) for item in node.names] == [("copy", None)])]
    actual = ast.parse(physical[CONTROL])
    require(_ast(reduced) == _ast(actual), "an existing current control or helper changed")
    current_ids = sorted(node.name + "." + item.name for node in actual.body if isinstance(node, ast.ClassDef)
        for item in node.body if isinstance(item, ast.FunctionDef) and item.name.startswith("test_"))
    require(len(current_ids) == 11 and current_ids == profile["current_unchanged_test_ids"],
            "complete current eleven-control inventory differs")
    for name, functions in profile["current_production_retained_functions"].items():
        def selected_functions(raw):
            nodes = [node for node in ast.parse(raw).body if isinstance(node, ast.FunctionDef)
                     and node.name in functions]
            require([node.name for node in nodes] == functions, "retained native owner function inventory differs")
            return {node.name: _ast(node) for node in nodes}
        require(selected_functions(physical[name]) == selected_functions(retained[name]),
                "a unique historical native owner body is absent from current production")
    return expected


def inputs(capture):
    profile = load_profile(capture)
    physical = {name: capture.read(name) for name in NAMES}
    retained = {name: predecessor(raw, profile["source_relations"][name]) for name, raw in physical.items()}
    validate_scope(physical, retained, profile)
    capture.verify()
    dependency_successor.verify(capture)
    return profile, retained


def complete_results(report, expected):
    return (type(report) is dict and type(report.get("tests_run")) is int
            and report["tests_run"] == len(expected) == 6
            and report.get("started") == report.get("ended") == list(expected)
            and len(set(expected)) == 6
            and all(type(report.get(key)) is int and report[key] == 0 for key in
                    ("failures", "errors", "skips", "expected_failures", "unexpected_successes")))


CHILD = r'''
from pathlib import Path
import importlib.util, json, sys, unittest
source, fixture, output = map(Path, sys.argv[1:4])
expected, modules = json.loads(sys.argv[4]), json.loads(sys.argv[5])
sys.path.insert(0, str(source))
import tests, tools
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    sys.modules[name] = value
    parent, _, attr = name.rpartition('.')
    if parent:
        setattr(sys.modules[parent], attr, value)
    spec.loader.exec_module(value)
    return value
for name in modules:
    load(name, fixture / (name.replace('.', '/') + '.py'))
original = load('retained_native_default_39db', fixture / 'tests/test_hia_native_default_distribution.py')
cases = [case for name in ('NativeFrontendContinuationControls', 'NativeRetainedCallerProjectionControls')
         for case in unittest.defaultTestLoader.loadTestsFromTestCase(getattr(original, name))]
if [case.id() for case in cases] != expected:
    raise ValueError('exact original native-default method discovery differs')
class Observed(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.started, self.ended = [], []
    def startTest(self, test):
        self.started.append(test.id())
        super().startTest(test)
    def stopTest(self, test):
        self.ended.append(test.id())
        super().stopTest(test)
result = unittest.TextTestRunner(verbosity=2, resultclass=Observed).run(unittest.TestSuite(cases))
report = dict(started=result.started, ended=result.ended, tests_run=result.testsRun,
    failures=len(result.failures), errors=len(result.errors), skips=len(result.skipped),
    expected_failures=len(result.expectedFailures), unexpected_successes=len(result.unexpectedSuccesses))
output.write_text(json.dumps(report, indent=2) + '\n')
raise SystemExit(0 if result.wasSuccessful() else 1)
'''


def qualify(source, output):
    source, output = Path(source).resolve(strict=True), Path(output).absolute()
    require(source == ROOT and not output.exists() and not output.is_relative_to(source),
            "retained native-default controls require their source and a new external output")
    capture = custody.Capture(source)
    profile, retained = inputs(capture)
    output.mkdir(mode=0o700, parents=True)
    with tempfile.TemporaryDirectory(prefix="hia-native-default-retained-", dir=output) as directory:
        fixture = Path(directory)
        for name, raw in retained.items():
            path = fixture / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)
        historical = custody.Capture(fixture)
        require({name: historical.read(name) for name in retained} == retained,
                "complete historical native-default fixture differs")
        result = subprocess.run([sys.executable, "-I", "-B", "-c", CHILD, str(source), str(fixture),
            str(output / "historical-results.json"), json.dumps(profile["selected_test_ids"]), json.dumps(MODULES)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
        (output / "historical.stdout").write_bytes(result.stdout)
        (output / "historical.stderr").write_bytes(result.stderr)
        (output / "historical-process.json").write_bytes(canonical({"returncode": result.returncode,
            "stdout": pin(result.stdout), "stderr": pin(result.stderr)}))
        require((output / "historical-results.json").is_file(),
                "complete original native-default controls did not finish")
        observed = json.loads((output / "historical-results.json").read_bytes())
        historical.verify()
        capture.verify()
        dependency_successor.verify(capture)
        repeated_profile, repeated = inputs(capture)
        require(repeated == retained and repeated_profile == profile,
                "current native-default relation changed during historical execution")
    report = {"schema": "hepta.hia.native-default-retained-controls-result.v1",
        "branch_commit": BRANCH, "historical": observed,
        "sources": {name: {"physical": pin(capture.rows[name][0]), "historical": pin(raw),
                            "historical_git_blob": blob(raw)} for name, raw in retained.items()},
        "existing_current_controls_preserved": 11, "current_sealed_owner_functions_preserved": 2,
        "dependency_comparison": dependency_successor.review(capture),
        "physical_capture_rewritten": False, "native_execution_claimed": False,
        "current_product_qualification_granted": False,
        "passed": result.returncode == 0 and complete_results(observed, profile["selected_test_ids"])}
    (output / "report.json").write_bytes(canonical(report))
    require(report["passed"], "exact historical native-default controls failed; see historical.stderr")
    print(json.dumps({"passed": True, "historical_tests": 6, "current_tests_preserved": 11}))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    qualify(arguments.source, arguments.output)


if __name__ == "__main__":
    main()
