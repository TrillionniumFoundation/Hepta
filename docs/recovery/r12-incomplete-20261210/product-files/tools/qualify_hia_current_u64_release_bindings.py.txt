"""Check current dependency graphs and all eight original u64 binding methods.

Current physical sources and complete graphs are checked first and afterward.
The unchanged original test bodies separately read real private files for their
exact earlier graph inputs. Neither scope grants native execution, whole cold
qualification or installation qualification.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import importlib
import json
from pathlib import Path, PurePosixPath
import os
import sys
import traceback
import types
import unittest

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools import hia_native_release_dependency_binding as current
from tools import hia_ndu_release_dependency_successor as response
from tools import hia_borrowed_u64_cold_profile as cold
from tools import hia_borrowed_u64_operator_profile as operator
from tools.run_hia_unittest_gate import load_declared_suite, run_suite

SELF = "tools/qualify_hia_current_u64_release_bindings.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
ORIGINAL_MODULE = "tests.test_hia_borrowed_u64_bindings"
ORIGINAL_TEST = ORIGINAL_MODULE.replace(".", "/") + ".py"
CONTROL_MODULE = "tests.test_hia_native_release_dependency_binding"
CONTROL_COUNT = 14
CONTROL_PIN = (11258, "7e6b823bac52232f88bf59f6f3f96923fd2678f09ca72eef912cd78b76abcd02")
RESPONSE_MODULE = "tests.test_hia_ndu_release_dependency_successor"
RESPONSE_COUNT = 6
ORIGINAL_PINS = {
    ORIGINAL_TEST: (5950, "8edaac8af01ecf2d6a8056e64d77cd888b263f32884f52a232f87a5042db42da"),
    "tools/hia_borrowed_u64_release_binding.py": (12732, "61694eff32b8e4883c5cd194997a126e0721ed1607fd6be05234b6bf6b7afecc"),
    "tools/hia_borrowed_u64_cold_profile.py": (17233, "51a87b38247b76b2ce940a1fa481b68645107193e8ca7ed199fe5077dc7b3eba"),
    "tools/hia_native_toolchain_binding.py": (14359, "06dda1c502257a6728d8fb56a9fcc3ed48c0f85e8eafebe2b18220616593af76"),
    "tools/hia_native_cold_prepare.py": (13516, "51de10c4b71bbab74172d114a74126d1cb3e1c7404c3f75a88395d31d962a531"),
    "tools/run_hia_unittest_gate.py": (2935, "3adb7e277e8b5b6dbfb4b7225c84b6c1b73fa98ff7fe32f34bf01a46c74b7fa4"),
}
ORIGINAL_IDS = tuple(ORIGINAL_MODULE + ".BorrowedU64BindingTests." + name for name in (
    "test_all_fourteen_complete_graphs_recover_current_retained_lineage",
    "test_builder_comparison_cannot_gain_an_extra_consumer",
    "test_complete_graph_truncation_addition_and_unknown_stage_refuse",
    "test_complete_preparation_body_inverse_is_required",
    "test_kit_literal_cannot_be_used_as_program_data",
    "test_kit_slice_cannot_select_different_bytes",
    "test_metadata_inverse_keeps_original_budgets_claims_and_all_sixty_phases",
    "test_reference_core_changes_only_the_real_block_count_assertion",
))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identity(info):
    return [getattr(info, key) for key in (
        "st_dev", "st_ino", "st_mode", "st_nlink", "st_uid", "st_gid",
        "st_size", "st_mtime_ns", "st_ctime_ns")]


class Inputs:
    def __init__(self, root):
        self.root = Path(root).absolute()
        require(self.root == ROOT and not any(path.is_symlink()
                for path in (self.root, *self.root.parents)), "source gate came from another physical root")
        self.raw, self.rows = {}, {}
        require(self.read(SELF) == EXECUTED_SOURCE, "executing source gate changed")
        for name, (size, digest) in ORIGINAL_PINS.items():
            self.read(name, expected={"bytes": size, "sha256": digest})

    def read(self, name, expected=None, *, maximum=1 << 20):
        relative = PurePosixPath(name)
        require(type(name) is str and str(relative) == name and not relative.is_absolute()
                and not any(part in ("", ".", "..") for part in relative.parts),
                "source gate input escaped its explicit root")
        path = self.root / name
        require(not any(parent.is_symlink() for parent in (path, *path.parents)),
                "source gate input is redirected")
        before = path.lstat()
        raw = current.read_input(path, expected, maximum=maximum)
        stamp = identity(before)
        require(identity(path.lstat()) == stamp, "source input identity changed")
        row = {**current.pin(raw), "identity": stamp}
        if name in self.rows:
            require(self.rows[name] == row and self.raw[name] == raw,
                    "previously captured source changed: " + name)
        self.raw[name], self.rows[name] = raw, row
        return raw

    def imports(self):
        for name, module in tuple(sys.modules.items()):
            if not name.startswith(("tools.", "hepta.", "tests.")):
                continue
            filename = getattr(module, "__file__", None)
            if filename is None:
                continue
            path = Path(filename).absolute()
            require(path.is_relative_to(self.root) and path.suffix == ".py",
                    "source gate imported another repository: " + name)
            self.read(path.relative_to(self.root).as_posix())

    def verify(self):
        for name, row in tuple(self.rows.items()):
            self.read(name, expected={key: row[key] for key in ("bytes", "sha256")},
                      maximum=max(1 << 20, row["bytes"]))


def current_inputs(inputs):
    response_profile = response.load_profile(inputs.root, read=inputs.read)
    profile = response_profile["retained"]
    selected, replacements = [], {}
    dependency_replacements = response.source_predecessors(inputs.read, response_profile["current"])
    for stage in current.STAGES:
        name = current.BOOT + "release_stage_" + stage + ".hiastd"
        expected = (response_profile["current"]["graphs"][stage]["after"]
                    if stage in response.STAGES else profile["graphs"][stage]["after"])
        raw = inputs.read(name, expected=expected)
        require(response.bind_graph(raw, stage, profile=response_profile) == raw,
                "current complete graph admission changed bytes")
        preceding = (response.rewrite(raw, stage, profile=response_profile, reverse=True)
                     if stage in response.STAGES else raw)
        if preceding != raw:
            dependency_replacements[name] = preceding
        original = current.rewrite(preceding, stage, profile=profile, reverse=True)
        require(current.retained.bind_graph(original, stage,
                profile=profile["retained_profile"]) == original,
                "historical fixture is outside the complete original u64 authority")
        require(current.rewrite(original, stage, profile=profile) == preceding,
                "complete current graph forward replay differs")
        if original != preceding:
            replacements[name] = original
        selected.append({"stage": stage, "current": current.pin(raw),
                         "original_u64_input": current.pin(original),
                         "nodes": profile["graphs"][stage]["nodes"],
                         "comparisons": profile["graphs"][stage]["guards"],
                         "retained_identity_edits": len(profile["graphs"][stage]["edits"]),
                         "additional_identity_edits": (len(response_profile["current"]["graphs"][stage]["edits"])
                             if stage in response.STAGES else 0)})
    require(set(replacements) == {current.BOOT + "release_stage_" + stage + ".hiastd"
            for stage in profile["changed_stages"]} and len(replacements) == 4,
            "historical fixture changed more than its exact four graphs")
    previous = profile["retained_profile"]
    historical_names = {ORIGINAL_TEST, current.retained.PROFILE_PATH,
                        cold.METADATA, cold.CORE_PLAN, "tools/hia_native_cold_prepare.py"}
    for group in ("retained_profiles", "retained_authors", "current_sources"):
        historical_names.update(previous[group])
    historical_names.add(previous["construction_evidence"]["path"])
    historical_names.update(current.BOOT + "release_stage_" + stage + ".hiastd"
                            for stage in current.STAGES)
    for name in sorted(historical_names):
        inputs.read(name)
    # The unchanged original loader also binds its exact rank contract.  Keep
    # the newly captured six-source relation as separate physical fixture data.
    for name, raw in dependency_replacements.items():
        if name in response.CHANGED_SOURCES and name in historical_names:
            replacements[name] = raw
    # Preserve the exact original eight-method suite and its original metadata.
    # The new declaration is admitted by complete byte identity and a complete
    # inverse, while the physical current source remains separately captured.
    current_metadata = inputs.raw[cold.METADATA]
    retained_metadata = operator.metadata_retained(current_metadata)
    if retained_metadata != current_metadata:
        replacements[cold.METADATA] = retained_metadata
    inputs.read(CONTROL_MODULE.replace(".", "/") + ".py")
    inputs.imports()
    inputs.verify()
    return response_profile, replacements, historical_names, {
        "scope": "CURRENT_PHYSICAL_SOURCES_AND_COMPLETE_NATIVE_DERIVED_GRAPH_BINDING",
        "passed": True, "graphs": selected, "source_inputs": len(profile["source_inputs"]),
        "original_nodes": 14224, "original_comparisons": 4786,
        "complete_inverse_and_forward_verified": True, "native_execution_claimed": False,
        "operator_metadata": {"current": current.pin(current_metadata),
                              "retained": current.pin(retained_metadata),
                              "complete_inverse_verified": True},
        "retained_identity_edits": 45, "additional_identity_edits": 10,
        "additional_graphs": list(response.STAGES),
    }, dependency_replacements


def write_fixture(inputs, names, replacements, destination):
    destination.mkdir(mode=0o700)
    rows = {}
    for name in sorted(names):
        raw = replacements.get(name, inputs.raw[name])
        target = destination / name
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(raw)
        target.chmod(0o400)
        require(current.read_input(target, maximum=max(1 << 20, len(raw))) == raw,
                "physical historical fixture differs")
        rows[name] = {**current.pin(raw), "identity": identity(target.lstat())}
    return rows


def verify_fixture(destination, rows):
    for name, row in rows.items():
        path = destination / name
        current.read_input(path, expected={key: row[key] for key in ("bytes", "sha256")},
                           maximum=max(1 << 20, row["bytes"]))
        require(identity(path.lstat()) == row["identity"], "physical historical fixture changed")


class ObservedSuite(unittest.TestSuite):
    def run(self, result, debug=False):
        self.observed = result
        return super().run(result, debug=debug)


def result_record(suite, passed, identities, scope):
    result = suite.observed
    return {"scope": scope, "passed": passed, "loaded_test_ids": list(identities),
            "tests_run": result.testsRun, "failures": len(result.failures),
            "errors": len(result.errors), "skips": len(result.skipped),
            "expected_failures": len(result.expectedFailures),
            "unexpected_successes": len(result.unexpectedSuccesses),
            "native_execution_claimed": False}


def run_original(inputs, fixture, log):
    raw = inputs.read(ORIGINAL_TEST)
    size, digest = ORIGINAL_PINS[ORIGINAL_TEST]
    require((len(raw), sha256(raw).hexdigest()) == (size, digest),
            "complete original eight-method source differs")
    prior = sys.modules.get(ORIGINAL_MODULE)
    package = importlib.import_module("tests")
    attribute = ORIGINAL_MODULE.rsplit(".", 1)[1]
    missing = object()
    prior_attribute = getattr(package, attribute, missing)
    module = types.ModuleType(ORIGINAL_MODULE)
    module.__file__ = str(inputs.root / ORIGINAL_TEST)
    module.__package__ = "tests"
    try:
        sys.modules[ORIGINAL_MODULE] = module
        setattr(package, attribute, module)
        exec(compile(raw, module.__file__, "exec"), module.__dict__)
        module.ROOT = fixture
        selected, identities = load_declared_suite([ORIGINAL_MODULE])
        require(identities == ORIGINAL_IDS and selected.countTestCases() == 8,
                "complete original eight-method inventory differs")
        suite = ObservedSuite(selected)
        with log.open("x") as stream:
            passed = run_suite(suite, stream=stream)
        report = result_record(suite, passed, identities, "EXACT_HISTORICAL_FILES_ORIGINAL_EIGHT_METHODS")
        report["method_source"] = current.pin(raw)
        return report
    finally:
        if prior is None:
            sys.modules.pop(ORIGINAL_MODULE, None)
        else:
            sys.modules[ORIGINAL_MODULE] = prior
        if prior_attribute is missing:
            delattr(package, attribute)
        else:
            setattr(package, attribute, prior_attribute)


def run_controls(inputs, log, fixture):
    """Keep every original fourteen-method body on its exact physical domain."""
    name = CONTROL_MODULE.replace(".", "/") + ".py"
    raw = inputs.read(name)
    require((len(raw), sha256(raw).hexdigest()) == CONTROL_PIN,
            "complete original fourteen-method source differs")
    prior = sys.modules.get(CONTROL_MODULE)
    package = importlib.import_module("tests")
    attribute = CONTROL_MODULE.rsplit(".", 1)[1]
    missing = object()
    prior_attribute = getattr(package, attribute, missing)
    module = types.ModuleType(CONTROL_MODULE)
    module.__file__, module.__package__ = str(inputs.root / name), "tests"
    try:
        sys.modules[CONTROL_MODULE] = module
        setattr(package, attribute, module)
        exec(compile(raw, module.__file__, "exec"), module.__dict__)
        module.ROOT = fixture
        selected, identities = load_declared_suite([CONTROL_MODULE])
        require(selected.countTestCases() == CONTROL_COUNT and len(identities) == CONTROL_COUNT,
                "original dependency control inventory differs")
        inputs.imports()
        suite = ObservedSuite(selected)
        with log.open("x") as stream:
            passed = run_suite(suite, stream=stream)
        return result_record(suite, passed, identities,
                             "EXACT_AF9_PHYSICAL_FILES_ORIGINAL_FOURTEEN_METHODS")
    finally:
        if prior is None:
            sys.modules.pop(CONTROL_MODULE, None)
        else:
            sys.modules[CONTROL_MODULE] = prior
        if prior_attribute is missing:
            delattr(package, attribute)
        else:
            setattr(package, attribute, prior_attribute)


def run_response_controls(inputs, log):
    selected, identities = load_declared_suite([RESPONSE_MODULE])
    require(selected.countTestCases() == RESPONSE_COUNT and len(identities) == RESPONSE_COUNT,
            "current response dependency control inventory differs")
    inputs.imports()
    suite = ObservedSuite(selected)
    with log.open("x") as stream:
        passed = run_suite(suite, stream=stream)
    return result_record(suite, passed, identities, "CURRENT_RESPONSE_DEPENDENCY_CONTROLS")


def qualify(source, output):
    source, output = Path(source).absolute(), Path(output).absolute()
    require(not output.is_relative_to(source) and output.parent.is_dir()
            and not any(path.is_symlink() for path in (output, *output.parents)),
            "source gate requires a new physical evidence directory outside source")
    output.mkdir(mode=0o700)
    report = {"schema": "hepta.hia.current-u64-release-binding-gate.v1", "passed": False,
              "original_test_count": 8, "retained_dependency_control_count": CONTROL_COUNT,
              "current_response_control_count": RESPONSE_COUNT,
              "changed_historical_graph_inputs": 4, "native_execution_claimed": False,
              "whole_cold_qualified": False, "whole_native_delivery_qualified": False}
    inputs = None
    try:
        inputs = Inputs(source)
        profile, replacements, names, report["current"], dependency_replacements = current_inputs(inputs)
        report["changed_historical_inputs"] = len(replacements)
        fixture = output / "historical-inputs"
        fixture_rows = write_fixture(inputs, names, replacements, fixture)
        report["historical"] = run_original(inputs, fixture, output / "original-eight.log")
        require(report["historical"]["passed"], "complete original eight-method suite failed")
        dependency_fixture = output / "af9-dependency-inputs"
        dependency_rows = write_fixture(inputs, set(inputs.raw), dependency_replacements, dependency_fixture)
        report["retained_dependency_controls"] = run_controls(inputs, output / "retained-dependency-controls.log", dependency_fixture)
        require(report["retained_dependency_controls"]["passed"], "original dependency control suite failed")
        report["current_response_controls"] = run_response_controls(inputs, output / "current-response-controls.log")
        require(report["current_response_controls"]["passed"], "current response dependency control suite failed")
        verify_fixture(fixture, fixture_rows)
        verify_fixture(dependency_fixture, dependency_rows)
        after_profile, after_replacements, after_names, after_current, after_dependency = current_inputs(inputs)
        require(after_profile == profile and after_replacements == replacements
                and after_names == names and after_current == report["current"]
                and after_dependency == dependency_replacements,
                "complete current source/graph replay changed after original tests")
        inputs.verify()
        report.update(passed=True, physical_sources_unchanged=True,
                      physical_historical_inputs_unchanged=True,
                      complete_current_replay_after_original_tests=True,
                      physical_sources=inputs.rows, historical_files=fixture_rows,
                      retained_dependency_files=dependency_rows,
                      historical_replacements={name: current.pin(raw)
                                               for name, raw in sorted(replacements.items())})
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        try:
            if inputs is not None:
                inputs.verify()
        except BaseException:
            report["passed"] = False
            report["terminal_custody_error"] = traceback.format_exc()
            raise
        finally:
            (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = qualify(args.source, args.output)
    print(json.dumps({"passed": report["passed"], "graphs": 14, "original_tests": 8,
                      "retained_dependency_controls": CONTROL_COUNT,
                      "current_response_controls": RESPONSE_COUNT,
                      "native_execution_claimed": False}, sort_keys=True))


if __name__ == "__main__":
    main()
