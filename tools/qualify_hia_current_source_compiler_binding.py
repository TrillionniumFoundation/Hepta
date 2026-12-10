"""Check current author/successor graphs and the complete original binding suite.

The current five production graphs are admitted through the unchanged, pinned
u64 successor. Separately, all eleven original tests read actual private files
containing their exact earlier inputs. No production graph, original method,
old receipt or qualification claim is rewritten by this hosted source gate.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import importlib
import json
from pathlib import Path, PurePosixPath
import sys
import traceback
import types
import unittest

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools import hia_borrowed_u64_ndu as retained_ndu
from tools import hia_ndu_response_binding_successor as response
from tools import hia_borrowed_u64_release_binding as retained_successor
from tools import hia_ndu_release_dependency_successor as response_dependencies
from tools import hia_native_release_dependencies as dependencies
from tools import hia_native_toolchain_binding as previous
from tools.export_hia_native_cold_bootstrap import Capture, physical
from tools.hia_core_host_custody import ARCHIVE_PATH
from tools.run_hia_unittest_gate import load_declared_suite, run_suite

SELF = "tools/qualify_hia_current_source_compiler_binding.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
ORIGINAL_MODULE = "tests.test_hia_native_source_compiler_binding"
ORIGINAL_TEST = ORIGINAL_MODULE.replace(".", "/") + ".py"
AUTHORITY = "docs/HIA_NATIVE_SOURCE_COMPILER_BINDING_V2.json"
SELFHOST = "examples/hia_bootstrap/selfhost.hepta"
STAGES = ("value", "llvm_engine", "llvm_budget", "llvm_public", "proof")
ORIGINAL_PINS = {
    ORIGINAL_TEST: (12159, "7b278063a2b8827ba0bd45f2378ead2f7af0d3339cd25857e247ac85ad422b30"),
    AUTHORITY: (6603, "b96299e8480015c0241d95efec6d0263496ee7ac7bb22ed6177dbc51842453a1"),
    "tools/hia_borrowed_u64_release_binding.py": (12732, "61694eff32b8e4883c5cd194997a126e0721ed1607fd6be05234b6bf6b7afecc"),
    "tools/hia_borrowed_u64_ndu.py": (17011, "fef5471f804dbade938448d2b94c81d3ce7e4efe2e8212b2c6155c536778464c"),
    "tools/hia_native_toolchain_binding.py": (14359, "06dda1c502257a6728d8fb56a9fcc3ed48c0f85e8eafebe2b18220616593af76"),
    "tools/export_hia_native_cold_bootstrap.py": (48009, "5774c1bd2549576790fe04a1b979dc1a57f87d2a3d8e4d2c927c2088ac7feb5d"),
    "tools/run_hia_unittest_gate.py": (2935, "3adb7e277e8b5b6dbfb4b7225c84b6c1b73fa98ff7fe32f34bf01a46c74b7fa4"),
    "tools/generate_hia_value_native_release.py": (4369, "ade6b587136d85143be7e24d1f5da1471b1f584dc7ac9c52118740e5f874839f"),
    "tools/generate_hia_program_llvm_engine_native_release.py": (4213, "060f7f1473c1114f00ffda78191c14caf1cedfc9125649a5a441ce861050be12"),
    "tools/generate_hia_program_llvm_budget_native_release.py": (4766, "646003a701fbe65efb0e09d4b63cf92273a9c15a4b9075cf8f5da219cc1d4a3c"),
    "tools/generate_hia_program_llvm_public_native_release.py": (5197, "6a29ae96d40154c1466789726d7793c67aae34a7fbc85c5481321f75f5a628d0"),
    "tools/generate_hia_proof_native_release.py": (12938, "4a62ff518ff0f93c5da5ef933b4a18f06011dc606219cc41a11ece1da27cf765"),
}
ORIGINAL_IDS = tuple(ORIGINAL_MODULE + "." + name for name in (
    "NativeSourceCompilerBindingCompositionTests.test_changed_business_literal_cannot_be_hidden_by_the_inverse",
    "NativeSourceCompilerBindingCompositionTests.test_current_caller_requires_the_complete_frozen_profile",
    "NativeSourceCompilerBindingCompositionTests.test_current_stage_cannot_be_substituted_or_named_outside_the_original_domain",
    "NativeSourceCompilerBindingTests.test_actual_producer_inputs_are_exact_and_rebuild_is_not_relabelled",
    "NativeSourceCompilerBindingTests.test_all_five_authors_reproduce_complete_retained_successors",
    "NativeSourceCompilerBindingTests.test_binding_does_not_mutate_the_historical_argument",
    "NativeSourceCompilerBindingTests.test_explicit_v2_profile_retains_construction_only_scope",
    "NativeSourceCompilerBindingTests.test_only_both_executing_compiler_literals_change",
    "NativeSourceCompilerBindingTests.test_original_complete_recipes_and_frozen_receipts_remain",
    "NativeSourceCompilerBindingTests.test_source_publication_domains_and_required_authorities_are_preserved",
    "NativeSourceCompilerBindingTests.test_unknown_historical_construction_identity_is_refused",
))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "immutable complete source bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def original_bytes(name, raw):
    size, digest = ORIGINAL_PINS[name]
    require(pin(raw) == {"bytes": size, "sha256": digest},
            "complete retained implementation or authority changed: " + name)
    return raw


def current_profile(root, *, read=None):
    """Admit actual current sources before selecting the unchanged five-stage view."""
    def captured(name, expected=None, *, maximum=1 << 20):
        raw = read(name)
        require(type(maximum) is int and 0 < maximum <= 64 << 20
                and len(raw) <= maximum and (expected is None or pin(raw) == expected),
                "current source-compiler capture extent or identity differs")
        return raw
    selected = response_dependencies.load_profile(
        root, read=captured if read is not None else None)
    return selected["retained"]["retained_profile"]


def current_bind_graph(raw, stage, *, profile):
    require(stage in STAGES, "unregistered source-compiler graph")
    return retained_successor.bind_graph(raw, stage, profile=profile)


def current_reverse(raw, stage, *, profile):
    require(stage in STAGES, "unregistered source-compiler graph")
    return retained_successor.reverse(raw, stage, profile=profile)


def current_ndu_predecessors(read):
    original, selected = response.predecessors(read)
    return original, selected["retained"]


# These local comparison interfaces never replace the unchanged modules or
# admit the two changed background DAGs through their older profile.
successor = types.SimpleNamespace(PROFILE_PATH=retained_successor.PROFILE_PATH,
    load_profile=current_profile, bind_graph=current_bind_graph, reverse=current_reverse)
ndu = types.SimpleNamespace(predecessors=current_ndu_predecessors,
    source_predecessor=retained_ndu.source_predecessor)


def current_graph(stage, physical_raw, authored_raw, *, profile, prior_profile):
    """Admit the complete current graph and its actual author, in both directions."""
    require(stage in STAGES, "unregistered source-compiler graph")
    require(pin(physical_raw) == profile["graphs"][stage]["current"],
            "current production graph differs: " + stage)
    require(successor.bind_graph(physical_raw, stage, profile=profile) == physical_raw,
            "current graph did not survive complete successor admission")
    restored = successor.reverse(physical_raw, stage, profile=profile)
    require(pin(restored) == prior_profile["graphs"][stage]["current"],
            "source-compiler inverse is not the exact retained V3 input")
    require(authored_raw == restored,
            "actual current author did not reproduce the complete retained input")
    require(successor.bind_graph(authored_raw, stage, profile=profile) == physical_raw,
            "actual author and strict successor did not reproduce current production")
    return restored


class Inputs:
    def __init__(self, root):
        self.root = physical(Path(root).absolute(), directory=True)
        require(self.root == ROOT, "source gate must execute from the selected physical source")
        self.capture, self.raw = Capture(), {}
        require(self.read(SELF) == EXECUTED_SOURCE, "executing source gate bytes changed")
        for name in ORIGINAL_PINS:
            original_bytes(name, self.read(name))

    def read(self, name):
        p = PurePosixPath(name)
        require(type(name) is str and str(p) == name and not p.is_absolute()
                and ".." not in p.parts, "source gate input escaped")
        raw = self.capture.read(self.root / name)
        require(name not in self.raw or self.raw[name] == raw, "source gate input changed")
        self.raw[name] = raw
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
                    "source gate imported another physical repository: " + name)
            self.read(path.relative_to(self.root).as_posix())

    def verify(self):
        self.capture.verify()


def current_inputs(inputs):
    declared = json.loads(inputs.read(successor.PROFILE_PATH))
    for name in (*declared["retained_profiles"], *declared["retained_authors"],
                 *declared["current_sources"], declared["construction_evidence"]["path"]):
        inputs.read(name)
    profile = successor.load_profile(inputs.root, read=inputs.read)
    prior_profile = previous.load_profile(inputs.root)
    historical_sources, response_profile = response.predecessors(inputs.read)
    ndu_profile = response_profile["retained"]
    authority = json.loads(inputs.read(AUTHORITY))
    require(tuple(row["path"].removeprefix(previous.BOOT + "release_stage_")
                  .removesuffix(".hiastd") for row in authority["recipes"]) == STAGES,
            "complete five-recipe source-compiler domain differs")
    replacements, current = {}, []
    for stage, row in zip(STAGES, authority["recipes"], strict=True):
        raw = inputs.read(row["path"])
        module = importlib.import_module(row["author_module"])
        require(Path(module.__file__).absolute() == inputs.root /
                (row["author_module"].replace(".", "/") + ".py"),
                "current author came from another repository")
        inputs.read(module.RECEIPT)
        if stage == "proof":
            inputs.read(module.PROOF_SHA_PATH)
        authored = module.build_recipe()[0].binary()
        old = current_graph(stage, raw, authored, profile=profile, prior_profile=prior_profile)
        replacements[row["path"]] = old
        current.append({"stage": stage, "path": row["path"],
                        "author": row["author_module"], "author_output": pin(authored),
                        "historical_input": pin(old), "current_production": pin(raw),
                        "strict_forward_and_inverse_equal": True})
        inputs.read(row["predecessor_fixture"])
        inputs.read(row["frozen_receipt"]["path"])
    original_selfhost = historical_sources[SELFHOST]
    relation = ndu_profile["source_relations"][SELFHOST]
    require(ndu.source_predecessor(inputs.read(SELFHOST), relation) == original_selfhost,
            "selfhost complete inverse/forward relation differs")
    replacements[SELFHOST] = original_selfhost
    for name, digest in authority["producer"]["source_sha256"].items():
        raw = replacements.get(name, inputs.read(name))
        require(sha256(raw).hexdigest() == digest,
                "original producer input is not its complete retained bytes: " + name)
    for name in (dependencies.OWNER, dependencies.TABLE, dependencies.AUTHORITY,
                 dependencies.COLD_FILES, ARCHIVE_PATH):
        inputs.read(name)
    for stage in dependencies.registered_dags(inputs.root):
        inputs.read(previous.BOOT + "release_stage_" + stage + ".hiastd")
    dependencies.check_authorities(inputs.root,
        dependencies.release_dependencies(inputs.root)["required_sources"])
    inputs.imports()
    inputs.verify()
    require(len(replacements) == 6 and all(inputs.raw[name] != raw
            for name, raw in replacements.items()), "exact six historical changes required")
    return replacements, {"scope": "CURRENT_AUTHOR_THROUGH_PINNED_U64_SUCCESSOR",
        "passed": True, "graphs": current,
        "selfhost": {"current": pin(inputs.raw[SELFHOST]), "historical": pin(original_selfhost),
                     "complete_inverse_and_forward_verified": True},
        "native_execution_claimed": False}


def write_fixture(inputs, replacements, destination):
    destination.mkdir(mode=0o700)
    captured = Capture()
    for name, current in sorted(inputs.raw.items()):
        raw = replacements.get(name, current)
        path = destination / name
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(raw)
        path.chmod(0o400)
        require(captured.read(path) == raw, "physical historical fixture differs")
    captured.verify()
    inputs.verify()
    return captured


class ObservedSuite(unittest.TestSuite):
    def run(self, result, debug=False):
        self.observed = result
        return super().run(result, debug=debug)


def run_original(inputs, fixture, log):
    """Use every original method and the original strict runner, with real files."""
    raw = original_bytes(ORIGINAL_TEST, inputs.read(ORIGINAL_TEST))
    retained = sys.modules.get(ORIGINAL_MODULE)
    package = importlib.import_module("tests")
    attribute = ORIGINAL_MODULE.rsplit(".", 1)[1]
    missing = object()
    retained_attribute = getattr(package, attribute, missing)
    module = types.ModuleType(ORIGINAL_MODULE)
    module.__file__ = str(inputs.root / ORIGINAL_TEST)
    module.__package__ = "tests"
    try:
        sys.modules[ORIGINAL_MODULE] = module
        setattr(package, attribute, module)
        exec(compile(raw, module.__file__, "exec"), module.__dict__)
        module.ROOT = fixture
        selected, identities = load_declared_suite([ORIGINAL_MODULE])
        require(identities == ORIGINAL_IDS and selected.countTestCases() == 11,
                "complete original eleven-method inventory changed")
        suite = ObservedSuite(selected)
        with log.open("x") as stream:
            passed = run_suite(suite, stream=stream)
        result = suite.observed
        report = {"scope": "EXACT_HISTORICAL_INPUTS_ORIGINAL_ELEVEN_METHODS",
                  "passed": passed, "method_source": pin(raw),
                  "loaded_test_ids": list(identities), "tests_run": result.testsRun,
                  "failures": len(result.failures), "errors": len(result.errors),
                  "skips": len(result.skipped), "expected_failures": len(result.expectedFailures),
                  "unexpected_successes": len(result.unexpectedSuccesses),
                  "native_execution_claimed": False}
        return report
    finally:
        if retained is None:
            sys.modules.pop(ORIGINAL_MODULE, None)
        else:
            sys.modules[ORIGINAL_MODULE] = retained
        if retained_attribute is missing:
            delattr(package, attribute)
        else:
            setattr(package, attribute, retained_attribute)


def qualify(source, output):
    source, output = Path(source).absolute(), Path(output).absolute()
    require(not output.is_relative_to(source), "source gate evidence must be outside source")
    physical(output.parent, directory=True)
    output.mkdir(mode=0o700)
    report = {"schema": "hepta.hia.current-source-compiler-binding-gate.v1", "passed": False,
              "original_test_count": 11, "changed_historical_inputs": 6,
              "native_execution_claimed": False, "whole_cold_qualified": False,
              "whole_native_delivery_qualified": False}
    inputs = None
    try:
        inputs = Inputs(source)
        replacements, report["current"] = current_inputs(inputs)
        before = dict(inputs.raw)
        fixture = output / "historical-inputs"
        historical_capture = write_fixture(inputs, replacements, fixture)
        report["historical"] = run_original(inputs, fixture, output / "original-tests.log")
        require(report["historical"]["passed"], "complete original source-compiler suite failed")
        historical_capture.verify()
        after_replacements, after_current = current_inputs(inputs)
        require(after_replacements == replacements and after_current == report["current"],
                "current author/graph full forward replay changed after original tests")
        require(all(inputs.raw[name] == raw for name, raw in before.items()),
                "complete current physical inputs changed")
        report["physical_sources"] = {name: dict(pin(raw), identity=inputs.capture.rows[
            str(source / name)]["identity"]) for name, raw in sorted(inputs.raw.items())}
        report["historical_replacements"] = {name: pin(raw) for name, raw in sorted(replacements.items())}
        inputs.verify()
        report.update(passed=True, physical_sources_unchanged=True,
                      physical_historical_inputs_unchanged=True,
                      complete_current_forward_replay_after_original_tests=True)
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
            with (output / "report.json").open("x") as stream:
                json.dump(report, stream, sort_keys=True, indent=2)
                stream.write("\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = qualify(args.source, args.output)
    print(json.dumps({"passed": report["passed"], "current_graphs": len(report["current"]["graphs"]),
                      "historical_tests": report["historical"]["tests_run"],
                      "report": str(args.output / "report.json"), "native_execution_claimed": False}))


if __name__ == "__main__":
    main()
