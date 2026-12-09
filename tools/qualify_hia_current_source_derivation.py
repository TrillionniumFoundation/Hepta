"""Check current derivation inputs and execute unchanged historical controls.

Historical workflow, authority, compiler, phase and Worker inputs are complete
byte predecessors in a private fixture. They never replace physical production
captures and do not qualify the current native execution. The original three
control modules execute in full, with their original IDs and all refusals.
The observer is invoked from a complete Git checkout; it adds no installed or
sdist source member and is not a native constructor dependency.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import hia_audit_package_successor as splices
from tools import hia_current_native_source_profile as current
from tools import capture_hia_native_service_preparation_products as worker

WORKFLOW = ".github/workflows/hia-native-source-derivation.yml"
PROFILE = "tests/fixtures/hia_current_source_derivation_v1.json"
PROFILE_PIN = {'bytes': 14924, 'sha256': '87d2d376ace6be0f43781364e364356025bade91a2b34ddbe55e9c068b743677'}
PRIOR_WORKFLOW = {"bytes": 33297, "sha256": "ec7763e516cb16cd4ed52bfeac307145186d2590414b087cb6c967bd9b63173c"}
MODULES = ("tests.test_hia_service_source_capture",
           "tests.test_hia_native_service_entry_preparation",
           "tests.test_hia_native_service_entry_binding")
TEST_PINS = {
    "tests/test_hia_service_source_capture.py": (4416, "1519062499c2016844eefe66a4748ae5c785c57348e8078b8a699b86dfdc15ba"),
    "tests/test_hia_native_service_entry_preparation.py": (20814, "81f3ba325f17aaabd3b4b31481bec1d36350e3789776e63baf35fbf14ebf706d"),
    "tests/test_hia_native_service_entry_binding.py": (23559, "5bbf3266d72314d1304435e2cd83828a47d61da91fa3497074f2889499981ddc"),
}
NESTED_CONTROLS = (
    ("tests/test_hia_native_generation_catalog_binding.py", "original_catalog_service_entry_tests",
     "CatalogBindingTests", 11, 13588, "1546c1d18cf1c381f62a9df05bd5502139f1bac4a2ad43375dec410286c8b54c"),
    ("tests/test_hia_native_generation_composite_binding.py", "original_composite_catalog_tests",
     "CompositeBindingTests", 9, 13166, "5e18abb84f96d4316eb282daa30a86261f5eb8224bc23184e93f77129e73b078"),
    ("tests/test_hia_native_source_builder_binding.py", "original_source_builder_composite_tests",
     "SourceBuilderBindingTests", 8, 10872, "8dae427a7d11856a72c0e91640ae1e9f98a7288225ce87a0a737490c9085783c"),
    ("tests/test_hia_native_toolchain_binding.py", "original_v3_source_builder_tests",
     "NativeToolchainBindingTests", 4, 5017, "069bf8840c439a78d997e2921ff061575e6d0cdeab47b9a15897c9d70d817f3f"),
)
WORKER_PATHS = {"record": worker.DEVELOPMENT_RECORD, "table": worker.TABLE, "policy": worker.POLICY}
SUPPORT = (PROFILE, "tests/test_hia_current_source_derivation.py",
           "tools/hia_current_source_derivation.py", "tools/qualify_hia_current_source_derivation.py")
require, pin = splices.require, splices.pin


class PhysicalInputs:
    """Bound descriptor identities and whole-byte pins without retaining a second tree in RAM."""
    def __init__(self, root):
        from tests.hia_current_caller_input_profile import _read
        self.root = Path(root).absolute()
        require(self.root == self.root.resolve(strict=True), "derivation source root is redirected")
        self._root = self.root
        info = self.root.stat()
        self._identity = info.st_dev, info.st_ino
        self._read = _read
        self.rows, self._initial = {}, {}

    def read(self, name):
        relative = Path(name)
        require(type(name) is str and relative.as_posix() == name and not relative.is_absolute()
                and ".." not in relative.parts and "\\" not in name and "\0" not in name,
                "derivation source name is noncanonical")
        raw, identity = self._read(self.root / name)
        record = len(raw), sha256(raw).hexdigest(), identity
        require(name not in self._initial or self._initial[name] == record,
                "derivation physical source changed: " + name)
        self.rows[name] = record
        self._initial[name] = record
        return raw

    def verify(self):
        info = self.root.stat()
        require(self.root == self._root and (info.st_dev, info.st_ino) == self._identity
                and self.rows == self._initial, "derivation physical capture owner changed")
        for name in tuple(self._initial):
            self.read(name)


def canonical(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()


def load_profile(root=ROOT):
    raw = (Path(root) / PROFILE).read_bytes()
    require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN,
            "complete current derivation relation differs")
    value = json.loads(raw)
    require(canonical(value) == raw
            and value["schema"] == "hepta.hia.current-source-derivation.v1"
            and value["predecessor_commit"] == "fd4146a16703b4833682bcc5d733e85a279b4831"
            and value["scope"] == "complete-git-checkout-ci-observers"
            and value["sdist_support_added"] is False
            and value["workflow"]["path"] == WORKFLOW
            and value["workflow"]["before"] == PRIOR_WORKFLOW
            and value["retained_modules"] == list(MODULES)
            and value["retained_tests"] == {name: dict(zip(("bytes", "sha256"), endpoint))
                                             for name, endpoint in TEST_PINS.items()}
            and set(value["worker_records"]) == set(WORKER_PATHS)
            and value["native_execution_claimed"] is False
            and value["whole_native_delivery_qualified"] is False,
            "current derivation relation changed its exact source-only scope")
    for role, name in WORKER_PATHS.items():
        row = value["worker_records"][role]
        require(row["path"] == name
                and row["before"] == dict(zip(("bytes", "sha256"), worker.CURRENT[role])),
                "complete retained Worker endpoint differs")
    return value


def predecessor(raw, relation):
    previous = splices.project(raw, relation, reverse=True)
    require(splices.project(previous, relation, reverse=False) == raw,
            "complete derivation inverse and forward replay differ")
    return previous


def workflow_predecessor(raw, *, profile=None):
    return predecessor(raw, (load_profile() if profile is None else profile)["workflow"])


def worker_predecessor(role, raw, *, profile=None):
    require(role in WORKER_PATHS, "registered Worker derivation role required")
    selected = load_profile() if profile is None else profile
    previous = predecessor(raw, selected["worker_records"][role])
    if role == "record":
        before, after = json.loads(previous), json.loads(raw)
        restored = deepcopy(after)
        for field in ("table_bytes", "table_sha256", "source_sha256"):
            restored[field] = before[field]
        for domain, expected in ((restored["sources"]["native_source_authority"]["paths"], 1912),
                                 (restored["sources"]["runtime_files"], 1722)):
            require(type(domain) is list and len(domain) == expected
                    and domain == sorted(set(domain)) and domain.count(current.ADAPTER) == 1,
                    "current Worker record source domain differs")
            domain.remove(current.ADAPTER)
        require(restored == before, "Worker record changed another original field")
        for field, role_name, endpoint_field in (("table_bytes", "table", "bytes"),
                                                ("table_sha256", "table", "sha256"),
                                                ("source_sha256", "policy", "sha256")):
            require(after[field] == selected["worker_records"][role_name]["after"][endpoint_field],
                    "Worker record differs from the complete current source endpoint")
    return previous


def worker_current(role, raw, *, profile=None):
    selected = load_profile() if profile is None else profile
    relation = selected["worker_records"][role]
    result = splices.project(raw, relation, reverse=False)
    require(worker_predecessor(role, result, profile=selected) == raw,
            "complete Worker derivation forward replay differs")
    return result


def current_inputs(capture):
    """Validate actual current data before deriving any historical test view."""
    from tools import hia_borrowed_u64_cold_profile as cold
    from tools import hia_borrowed_u64_ndu as ndu
    from tools import hia_borrowed_u64_release_binding as release
    from tools import hia_background_error_status as background

    root, read = capture.root, capture.read
    selected = load_profile(root)
    require(read(PROFILE) == canonical(selected), "derivation profile changed during capture")
    replacements = {WORKFLOW: workflow_predecessor(read(WORKFLOW), profile=selected),
                    current.AUTHORITY: current.inverse_authority(read(current.AUTHORITY))}
    for name, expected in TEST_PINS.items():
        require(current.pin(read(name)) == expected, "complete original derivation test source differs: " + name)
    native = background.prepare(root)
    require(native["retained_graphs_replayed"] == 14 and native["native_limits_changed"] is False,
            "current derivation omitted an original release graph")
    profile = release.load_profile(root)
    graphs = []
    for stage in release.STAGES:
        name = release.BOOT + "release_stage_" + stage + ".hiastd"
        raw = read(name)
        retained = background.retained_graph(stage, root=root)
        require(release.bind_graph(retained, stage, profile=profile) == retained,
                "current complete release graph does not replay its u64 relation")
        original = release.reverse(retained, stage, profile=profile)
        require(pin(original) == profile["graphs"][stage]["previous"],
                "original complete release graph endpoint differs")
        replacements[name] = original
        graphs.append({"stage": stage, "physical": pin(raw), "historical": pin(original)})
    sources, _ = ndu.predecessors(read)
    name = "examples/hia_bootstrap/selfhost.hepta"
    replacements[name] = sources[name]
    replacements[ndu.RANK] = sources[ndu.RANK]
    cold.checked_sources(root)
    replacements[cold.METADATA] = cold.metadata_predecessor(read(cold.METADATA))
    replacements[cold.CORE_PLAN] = cold.plan_predecessor(read(cold.CORE_PLAN))
    replacements[cold.BUNDLE] = cold.bundle_predecessor(read(cold.BUNDLE))
    old_catalog = deepcopy(json.loads(read(cold.CATALOG)))
    next(row for row in old_catalog if row["id"] == "reference-core")["plan_sha256"] = cold.PREVIOUS_PLAN[1]
    require(old_catalog == json.loads(replacements[cold.METADATA])["native_cold_qualification"]["phase_plan_catalog"],
            "complete historical metadata and physical phase catalog disagree")
    replacements[cold.CATALOG] = (json.dumps(old_catalog, indent=2) + "\n").encode()
    require(current.pin(replacements[cold.CATALOG]) == cold.PREVIOUS_CATALOG,
            "complete physical phase catalog predecessor differs")
    for role, name in WORKER_PATHS.items():
        replacements[name] = worker_predecessor(role, read(name), profile=selected)
    capture.verify()
    return replacements, {"graphs": graphs, "native_sources": 1912,
                          "historical_native_sources": 1911, "qualification_phases": 60,
                          "changed_test_sources": [], "native_execution_claimed": False}


def source_inventory(raw):
    """Expand the complete static tuple, including every declared starred domain."""
    import ast
    tree = ast.parse(raw)
    assignments = {}
    for index, node in enumerate(tree.body):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    assignments.setdefault(target.id, []).append((index, node.value))

    def expand(name, before, pending):
        rows = assignments.get(name, [])
        require(name not in pending and len(rows) == 1 and rows[0][0] < before,
                "source inventory has a missing, reordered, repeated or cyclic tuple domain: " + name)
        index, node = rows[0]
        require(isinstance(node, ast.Tuple), "source inventory domain is not a complete tuple: " + name)
        values = []
        for item in node.elts:
            if isinstance(item, ast.Constant) and type(item.value) is str:
                values.append(item.value)
            else:
                require(isinstance(item, ast.Starred) and isinstance(item.value, ast.Name),
                        "source inventory contains an undeclared computed member")
                values.extend(expand(item.value.id, index, (*pending, name)))
        return tuple(values)

    result = expand("SOURCE_FILES", len(tree.body), ())
    # Preserve the declaration's eleven repeated entries too. Physical fixture
    # paths are deduplicated only by fixture_names, exactly as the old suite did.
    require(result, "source inventory is empty")
    return result


def fixture_names(capture):
    """Keep the complete support domain expected by the unchanged old suite."""
    manifest = capture.read("MANIFEST.in")
    names = set(splices._names(manifest))
    names.update(source_inventory(capture.read("tools/hia_selfhost_contract.py")))
    names.update(json.loads(capture.read(current.AUTHORITY))["paths"])
    names.update(("MANIFEST.in", *TEST_PINS, *SUPPORT,
                  WORKFLOW, ".github/workflows/hia-release-input-custody.yml"))
    names.update(path.relative_to(capture.root).as_posix()
                 for path in (capture.root / "hepta").rglob("*.py"))
    return sorted(names)


def write_fixture(capture, replacements, destination):
    destination.mkdir(mode=0o700)
    records = {}
    for name in fixture_names(capture):
        physical = capture.read(name)
        raw = replacements.get(name, physical)
        mode = stat.S_IMODE((capture.root / name).stat().st_mode)
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        target.chmod(mode)
        records[name] = (pin(raw), mode)
    require(set(replacements) <= set(records), "complete historical replacement was not materialized")
    for name in TEST_PINS:
        require((destination / name).read_bytes() == capture.read(name),
                "complete original test source was edited in its historical fixture")
    return records


def nested_control_ids(read):
    """Derive exactly the original 11+9+8+4 IDs from four complete pinned modules."""
    import ast
    identities = []
    for path, module, class_name, count, size, digest in NESTED_CONTROLS:
        raw = read(path)
        require(current.pin(raw) == (size, digest), "complete nested original control differs: " + path)
        classes = [node for node in ast.parse(raw).body
                   if isinstance(node, ast.ClassDef) and node.name == class_name]
        require(len(classes) == 1, "complete nested original class inventory differs")
        methods = sorted(node.name for node in classes[0].body
                         if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"))
        require(len(methods) == len(set(methods)) == count, "complete nested original method inventory differs")
        identities.extend(module + "." + class_name + "." + name for name in methods)
    require(len(identities) == len(set(identities)) == 32, "complete nested original 32-control domain differs")
    return identities


def complete_results(report, expected_ids):
    """Require the exact pinned domain and balanced nested case lifetimes."""
    started, ended = report["started"], report["ended"]
    require(type(started) is list and all(type(name) is str and name for name in started)
            and type(ended) is list and type(report["tests_run"]) is int and expected_ids,
            "historical test observation shape differs")
    stack, seen_start, seen_stop = [], [], []
    for event, identity in report["events"]:
        if event == "start":
            stack.append(identity)
            seen_start.append(identity)
        elif event == "stop" and stack and stack[-1] == identity:
            stack.pop()
            seen_stop.append(identity)
        else:
            return False
    return (report["tests_run"] == len(expected_ids) == len(started) == len(set(started))
            and started == list(expected_ids) and sorted(ended) == sorted(started)
            and len(ended) == len(set(ended)) and not stack
            and seen_start == started and seen_stop == ended
            and all(type(report[key]) is int and report[key] == 0 for key in (
                "failures", "errors", "skips", "expected_failures", "unexpected_successes")))


CHILD = r'''
from pathlib import Path
from hashlib import sha256
import json, sys, unittest
root, output, modules, pins = Path(sys.argv[1]), Path(sys.argv[2]), json.loads(sys.argv[3]), json.loads(sys.argv[4])
sys.path.insert(0, str(root))
for name, expected in pins.items():
    raw = (root / name).read_bytes()
    if [len(raw), sha256(raw).hexdigest()] != expected:
        raise ValueError('complete original derivation test source differs: ' + name)
from tools.run_hia_unittest_gate import load_declared_suite
from tools.qualify_hia_current_source_derivation import complete_results, nested_control_ids
suite, ids = load_declared_suite(modules)
expected = suite.countTestCases()
nested_ids = nested_control_ids(lambda name: (root / name).read_bytes())
expected_ids = [*ids, *nested_ids]
if expected != len(expected_ids) or len(set(expected_ids)) != expected:
    raise ValueError('complete original static and nested test inventory differs')
class Observed(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.started, self.ended, self.events = [], [], []
    def startTest(self, test):
        self.started.append(test.id())
        self.events.append(['start', test.id()])
        super().startTest(test)
    def stopTest(self, test):
        self.ended.append(test.id())
        self.events.append(['stop', test.id()])
        super().stopTest(test)
result = unittest.TextTestRunner(verbosity=2, resultclass=Observed).run(suite)
report = dict(declared_ids=ids, nested_ids=nested_ids, expected_ids=expected_ids,
              expected_tests=expected, ids=result.started,
              started=result.started, ended=result.ended, events=result.events, tests_run=result.testsRun,
              failures=len(result.failures), errors=len(result.errors), skips=len(result.skipped),
              expected_failures=len(result.expectedFailures), unexpected_successes=len(result.unexpectedSuccesses))
report['passed'] = complete_results(report, expected_ids) and result.wasSuccessful()
output.write_text(json.dumps(report, indent=2) + '\n')
raise SystemExit(0 if report['passed'] else 1)
'''


def qualify(source, output):
    source, output = Path(source).resolve(strict=True), Path(output).absolute()
    require(source == ROOT and not output.exists() and not output.is_relative_to(source),
            "current derivation requires its executing source and a new external output")
    output.mkdir(mode=0o700, parents=True)
    capture = PhysicalInputs(source)
    replacements, current_record = current_inputs(capture)
    with tempfile.TemporaryDirectory(prefix="hia-current-derivation-", dir=output) as folder:
        fixture = Path(folder) / "source"
        records = write_fixture(capture, replacements, fixture)
        temporary = Path(folder) / "temporary"
        temporary.mkdir(mode=0o700)
        result = subprocess.run([sys.executable, "-I", "-B", "-c", CHILD,
            str(fixture), str(output / "historical-results.json"), json.dumps(MODULES), json.dumps(TEST_PINS)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=240,
            env={**os.environ, "TMPDIR": str(temporary), "PYTHONDONTWRITEBYTECODE": "1"})
        (output / "historical.stdout").write_bytes(result.stdout)
        (output / "historical.stderr").write_bytes(result.stderr)
        (output / "historical-process.json").write_bytes(canonical({
            "returncode": result.returncode,
            "stdout": pin(result.stdout), "stderr": pin(result.stderr),
            "completed_report": (output / "historical-results.json").is_file(),
        }))
        require((output / "historical-results.json").is_file(),
                "complete historical derivation controls did not finish (returncode "
                + str(result.returncode) + "):\n" + result.stderr.decode("utf-8", "replace"))
        observed = json.loads((output / "historical-results.json").read_bytes())
        for name, (expected, mode) in records.items():
            path = fixture / name
            require(pin(path.read_bytes()) == expected and stat.S_IMODE(path.stat().st_mode) == mode,
                    "historical derivation fixture changed at terminal readback: " + name)
        capture.verify()
        repeated, _ = current_inputs(capture)
        require(repeated == replacements, "current derivation changed after historical execution")
    report = {"schema": "hepta.hia.current-source-derivation-gate.v1",
              "current": current_record, "historical": observed,
              "historical_data": {name: {"physical": dict(zip(("bytes", "sha256"), capture.rows[name][:2])),
                                         "historical": pin(raw)}
                                  for name, raw in replacements.items()},
              "passed": result.returncode == 0 and observed["passed"] is True,
              "physical_capture_rewritten": False, "native_execution_claimed": False,
              "whole_native_delivery_qualified": False}
    (output / "report.json").write_bytes(canonical(report))
    require(report["passed"], "original derivation controls failed; see historical.stderr")
    print(json.dumps({"passed": True, "current_graphs": 14, "original_tests": observed["tests_run"]}))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    arguments = parser.parse_args()
    qualify(arguments.source, arguments.output)


if __name__ == "__main__":
    main()
