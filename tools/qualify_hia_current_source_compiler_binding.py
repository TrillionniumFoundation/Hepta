"""Check current author/successor graphs and the complete original binding suite.

The current five production graphs are admitted through the unchanged, pinned
u64 successor. Separately, all eleven original tests read actual private files
containing their exact earlier inputs. No production graph, original method,
old receipt or qualification claim is rewritten by this hosted source gate.

The current F7 and strict-NDU readers have separate exact source-successor
relations. Their complete old bytes remain checked against ORIGINAL_PINS;
their complete current bytes execute only in the separately named current
scope. The original eleven-method source and its six data inputs are retained.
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

from tools import hia_borrowed_u64_ndu as ndu
from tools import hia_borrowed_u64_release_binding as successor
from tools import hia_native_release_dependencies as dependencies
from tools import hia_native_toolchain_binding as previous
from tools import hia_proof_constructor_successor as proof_constructor
from tools import hia_current_compiler_binding_history as constructor_history
from tools.export_hia_native_cold_bootstrap import Capture, physical
from tools.hia_core_host_custody import ARCHIVE_PATH
from tools.run_hia_unittest_gate import load_declared_suite, run_suite
from tools.hia_audit_package_successor import project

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
# Exact current reader-source succession; original authority pins above remain unchanged.
READER_SUCCESSORS = {'tools/hia_borrowed_u64_ndu.py': {'after': {'bytes': 18227,
                                             'sha256': '71d1f4540a104459020282210af6bc3edb192147c6c60d4892fcb72cfdfb89ca'},
                                   'before': {'bytes': 17011,
                                              'sha256': 'fef5471f804dbade938448d2b94c81d3ce7e4efe2e8212b2c6155c536778464c'},
                                   'edits': [{'new_hex': '2c202a2c207374726963745f62696e64696e673d54727565',
                                              'new_offset': 6787,
                                              'old_hex': '',
                                              'old_offset': 6787},
                                             {'new_hex': '202020207374726963745f70726f66696c65203d204e6f6e650a202020206966207374726963745f62696e64696e673a0a202020202020202066726f6d20746f6f6c7320696d706f7274206869615f6e64755f62696e64696e675f737563636573736f72206173207374726963740a20202020202020207374726963745f696e707574732c207374726963745f70726f66696c65203d207374726963742e7072656465636573736f72732872656164290a2020202020202020706879736963616c5f72656164203d20726561640a202020202020202072656164203d206c616d626461206e616d653a207374726963745f696e707574735b6e616d655d206966206e616d6520696e207374726963745f696e7075747320656c736520706879736963616c5f72656164286e616d65290a',
                                              'new_offset': 6895,
                                              'old_hex': '',
                                              'old_offset': 6871},
                                             {'new_hex': '202020206966207374726963745f70726f66696c65206973206e6f74204e6f6e653a0a202020202020202073656c6563746564203d207b2a2a73656c65637465642c20227374726963745f62696e64696e675f737563636573736f72223a207374726963745f70726f66696c657d0a',
                                              'new_offset': 8874,
                                              'old_hex': '',
                                              'old_offset': 8546},
                                             {'new_hex': '20202020696620227374726963745f62696e64696e675f737563636573736f722220696e2073656c65637465643a0a202020202020202066726f6d20746f6f6c7320696d706f7274206869615f6e64755f62696e64696e675f737563636573736f72206173207374726963740a202020202020202072657475726e207374726963742e696e76656e746f72795f737563636573736f7228726573756c742c2073656c65637465645b227374726963745f62696e64696e675f737563636573736f72225d290a',
                                              'new_offset': 10416,
                                              'old_hex': '',
                                              'old_offset': 9977},
                                             {'new_hex': '72656164203d2072656164206f7220286c616d626461206e616d653a2028524f4f54202f206e616d65292e726561645f62797465732829290a2020202066726f6d20746f6f6c7320696d706f7274206869615f6e64755f62696e64696e675f737563636573736f72206173207374726963740a20202020726563697065203d207374726963742e67726170685f7072656465636573736f72287265636970652c20726561643d72656164290a2020202073656c6563746564203d2070726f66696c652872656164',
                                              'new_offset': 10762,
                                              'old_hex': '73656c6563746564203d2070726f66696c652872656164206f7220286c616d626461206e616d653a2028524f4f54202f206e616d65292e726561645f6279746573282929',
                                              'old_offset': 10126},
                                             {'new_hex': '2020202066726f6d20746573747320696d706f7274206869615f63757272656e745f63616c6c65725f696e7075745f70726f66696c652061732063616c6c65720a',
                                              'new_offset': 13010,
                                              'old_hex': '',
                                              'old_offset': 12243},
                                             {'new_hex': '63616c6c65722e',
                                              'new_offset': 13153,
                                              'old_hex': '686973746f72792e5f',
                                              'old_offset': 12321},
                                             {'new_hex': '20202020202020207265717569726528636170747572652e726561642863616c6c65722e53454c4629203d3d2063616c6c65722e5f45584543555445445f534f555243450a20202020202020202020202020202020616e642063616c6c65722e5f726561642863616c6c65722e5f45584543555445445f50415448295b305d203d3d2063616c6c65722e5f45584543555445445f534f555243452c0a2020202020202020202020202020202027657865637574696e672063757272656e7420696e76656e746f7279206361707475726520736f75726365206469666665727327290a',
                                              'new_offset': 13189,
                                              'old_hex': '',
                                              'old_offset': 12359},
                                             {'new_hex': '202020202020202066726f6d20746f6f6c732e6869615f66375f7061636b6167655f737563636573736f7220696d706f7274206d616e69666573745f7072656465636573736f720a20202020202020207061636b6167655f6d616e6966657374203d206d616e69666573745f7072656465636573736f72287061636b6167655f6d616e69666573742c20636170747572652e72656164290a',
                                              'new_offset': 14656,
                                              'old_hex': '',
                                              'old_offset': 13600},
                                             {'new_hex': '636170747572652e',
                                              'new_offset': 16013,
                                              'old_hex': '',
                                              'old_offset': 14805}],
                                   'path': 'tools/hia_borrowed_u64_ndu.py'},
 'tools/hia_borrowed_u64_release_binding.py': {'after': {'bytes': 12997,
                                                         'sha256': 'a96414490ef19dcc15b0586b4625318475faa4c2f0d032b3b2ad69bbc49bd369'},
                                               'before': {'bytes': 12732,
                                                          'sha256': '61694eff32b8e4883c5cd194997a126e0721ed1607fd6be05234b6bf6b7afecc'},
                                               'edits': [{'new_hex': '61775f736f75726365203d2028726f6f74202f206e616d65292e726561645f627974657328290a20202020202020206966206e616d65203d3d2022646f63732f4849415f4e41544956455f4e44555f52414e4b5f4255494c442e6a736f6e223a0a20202020202020202020202066726f6d20746f6f6c732e6869615f6e64755f62696e64696e675f737563636573736f7220696d706f72742072657461696e65645f636f6e74726163740a2020202020202020202020207261775f736f75726365203d2072657461696e65645f636f6e7472616374287261775f736f757263652c20726561643d6c616d62646120706174683a2028726f6f74202f2070617468292e726561645f62797465732829290a2020202020202020726571756972652870696e287261775f736f75726365',
                                                          'new_offset': 9141,
                                                          'old_hex': '6571756972652870696e2828726f6f74202f206e616d65292e726561645f62797465732829',
                                                          'old_offset': 9141}],
                                               'path': 'tools/hia_borrowed_u64_release_binding.py'}}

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


def reader_predecessor(name, raw):
    """Recover one exact original reader without treating it as current source."""
    require(name in READER_SUCCESSORS, "unregistered current reader source")
    relation = READER_SUCCESSORS[name]
    require(relation["path"] == name and pin(raw) == relation["after"],
            "complete current reader source differs: " + name)
    previous_raw = project(raw, relation, reverse=True)
    original_bytes(name, previous_raw)
    require(project(previous_raw, relation, reverse=False) == raw,
            "complete reader source inverse/forward differs: " + name)
    return previous_raw


def current_reader_original(name, raw):
    """Compose the new complete reader relation with the unchanged old relation."""
    selected = constructor_history.prior_reader(raw) if name == constructor_history.READER else raw
    return reader_predecessor(name, selected)


def current_source_bytes(name, raw):
    """Capture current sources; validate original and successor domains separately."""
    if name in READER_SUCCESSORS:
        current_reader_original(name, raw)
    else:
        original_bytes(name, raw)
    return raw


def current_graph(stage, physical_raw, authored_raw, *, profile, prior_profile, read=None):
    """Bind the complete proof constructor around every retained u64 check."""
    require(stage in STAGES, "unregistered source-compiler graph")
    current_raw = physical_raw
    if stage == "proof":
        require(pin(physical_raw) == proof_constructor.CONSTANTS["graph_after"],
                "current production graph differs: " + stage)
        proof_constructor.metadata(read)
        physical_raw = proof_constructor.predecessor(physical_raw, read)
        require(proof_constructor.forward(physical_raw, read) == current_raw,
                "complete current proof constructor inverse/forward differs")
    require(pin(physical_raw) == profile["graphs"][stage]["current"],
            "current production graph differs: " + stage)
    require(successor.bind_graph(physical_raw, stage, profile=profile) == physical_raw,
            "current graph did not survive complete successor admission")
    restored = successor.reverse(physical_raw, stage, profile=profile)
    require(pin(restored) == prior_profile["graphs"][stage]["current"],
            "source-compiler inverse is not the exact retained V3 input")
    require(authored_raw == restored,
            "actual current author did not reproduce the complete retained input")
    replayed = successor.bind_graph(authored_raw, stage, profile=profile)
    require(replayed == physical_raw,
            "actual author and strict successor did not reproduce current production")
    if stage == "proof":
        require(proof_constructor.forward(replayed, read) == current_raw,
                "actual author and complete proof successor did not reproduce current production")
    return restored

class Inputs:
    def __init__(self, root):
        self.root = physical(Path(root).absolute(), directory=True)
        require(self.root == ROOT, "source gate must execute from the selected physical source")
        self.capture, self.raw = Capture(), {}
        require(self.read(SELF) == EXECUTED_SOURCE, "executing source gate bytes changed")
        require(self.read(constructor_history.SELF) == constructor_history.EXECUTED_SOURCE,
                "executing complete constructor history bytes changed")
        for name in ORIGINAL_PINS:
            current_source_bytes(name, self.read(name))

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
    for name in (proof_constructor.SELF, proof_constructor.METADATA, proof_constructor.OLD_METADATA):
        inputs.read(name)
    declared = json.loads(inputs.read(successor.PROFILE_PATH))
    for name in (*declared["retained_profiles"], *declared["retained_authors"],
                 *declared["current_sources"], declared["construction_evidence"]["path"]):
        inputs.read(name)
    profile = constructor_history.binding_profile(inputs.root, inputs.read)
    prior_profile = previous.load_profile(inputs.root)
    historical_sources, ndu_profile = ndu.predecessors(inputs.read)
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
        old = current_graph(stage, raw, authored, profile=profile, prior_profile=prior_profile, read=inputs.read)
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
    report = {"schema": "hepta.hia.current-source-compiler-binding-gate.v2", "passed": False,
              "original_test_count": 11, "changed_historical_inputs": 6,
              "native_execution_claimed": False, "whole_cold_qualified": False,
              "whole_native_delivery_qualified": False}
    inputs = None
    try:
        inputs = Inputs(source)
        report["reader_source_successors"] = {
            name: {"current": pin(inputs.read(name)),
                   "retained_original": pin(current_reader_original(name, inputs.read(name))),
                   "complete_inverse_and_forward_verified": True}
            for name in READER_SUCCESSORS}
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
