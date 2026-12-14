"""Compose the current constructor generation with ordinary release preparation.

Physical captures always retain current checkout bytes. The complete v99
inverse, its original 943-node predecessor, and the original 935-node inverse
are distinct buffers. Retained modules and their source pins stay unchanged.
This source relation does not transfer earlier execution qualifications.
"""
from __future__ import annotations

import ast
import __future__
from copy import deepcopy
from hashlib import sha256
import importlib
from pathlib import Path
import sys
from types import CodeType, FunctionType, SimpleNamespace

from tools import hia_current_constructor_consumers as constructors
from tools import hia_scalar_workspace_native_prepare as workspace
from tools import hia_native_encoder_profile as encoders
from tools import hia_enum_workspace_native_profile as enum_profile
from tools import hia_enum_workspace_source_successor as enum_source
from tools import hia_unified_runtime_native_profile as unified_profile
from tools import hia_unified_runtime_source_successor as unified_source
from tools import hia_current_prepare_compiler_binding as compiler
from tools import hia_current_publication_root_binding as root_binding
from tools import hia_current_publication_policy_binding as policy_binding

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_constructor_release_binding.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = "current-constructor-ordinary-release-v1"
require = constructors.require
pin = constructors.pin


def _outer():
    return importlib.import_module("tools.hia_native_final_proof_consumer_prepare")


def _function(function, namespace):
    selected = FunctionType(function.__code__, namespace, function.__name__,
                            function.__defaults__, function.__closure__)
    selected.__kwdefaults__ = function.__kwdefaults__
    return selected


def _namespace(module, **overrides):
    namespace = dict(vars(module), **overrides)
    for name, value in vars(module).items():
        if type(value) is FunctionType and value.__globals__ is vars(module) and name not in overrides:
            namespace[name] = _function(value, namespace)
    return namespace


def _selected(raw, edits):
    """Retain an exact complete source inverse for every declared selection."""
    require(type(raw) is bytes, "complete retained source bytes required")
    original = raw.decode("utf-8")
    selected = original
    for before, after in edits:
        require(selected.count(before) == 1 and after not in selected,
                "one exact current-constructor selection preimage required")
        selected = selected.replace(before, after, 1)
    restored = selected
    for before, after in reversed(edits):
        require(restored.count(after) == 1, "one complete selection inverse required")
        restored = restored.replace(after, before, 1)
    require(restored.encode("utf-8") == raw
            and ast.dump(ast.parse(restored), include_attributes=False)
                == ast.dump(ast.parse(original), include_attributes=False),
            "complete current-constructor source/AST inverse differs")
    return selected.encode("utf-8")


def _checked_module(module, read):
    """Reuse the complete current encoder loader, including its decorators."""
    outer = _outer()
    if module not in (workspace.catalogs, encoders.source):
        return outer._checked_ndu_module(module, read)
    path = Path(module.__file__).resolve(strict=True)
    require(sys.modules.get(module.__name__) is module and path.is_relative_to(ROOT),
            "complete retained catalog module identity differs")
    raw = read(path.relative_to(ROOT).as_posix())
    expected = ({"bytes": 33039,
        "sha256": "a4c52737f222413335c44472f0f1b7ec8b0bf87cb9fff18fe83b223a5d02b974"}
        if module is workspace.catalogs else {"bytes": 19951, "sha256": "d60e58a9cc5ee67a142de9a15efce629dc5b196e0011efe3ccd8888c63a6d514"})
    require(pin(raw) == expected, "complete retained decorated source differs")
    checker_raw = read(encoders.source.SELF)
    compiled = compile(checker_raw, encoders.source.__file__, "exec",
                       dont_inherit=True, optimize=sys.flags.optimize)
    codes = [value for value in compiled.co_consts
             if type(value) is CodeType and value.co_name == "loaded_functions"]
    checker = encoders.source.loaded_functions
    require(len(codes) == 1 and type(checker) is FunctionType
            and checker.__globals__ is vars(encoders.source)
            and outer.LOADED._code_shape(checker.__code__) == outer.LOADED._code_shape(codes[0]),
            "complete current encoder source loader differs")
    checker(module, raw)
    return raw



# Only these three development registrations changed from the complete cfa0
# encoder epoch. They are named comparison buffers, never physical inputs.
REGISTRATION_BASE = "cfa0afb0dea802671abaed5d10fb637b398dffae"
REGISTRATION_NAMES = [
    "tools/hia_current_constructor_release_binding.py",
    "tools/hia_current_prepare_c6_source_generation.py",
    "tools/generate_hia_current_prepare_c6_source_history.py",
    "tools/hia_current_prepare_c6_source_generation_binding.py",
    "tools/hia_current_constructor_component_replay.py",
    "tools/hia_current_constructor_physical_evidence.py",
    "tools/verify_hia_current_constructor_components.py",
    "tests/test_hia_current_constructor_preparation.py",
    "docs/hia_current_constructor_prepare_evidence/source-history.json.gz",
    "docs/hia_current_constructor_prepare_evidence/physical-manifest.json",
    "docs/hia_current_constructor_prepare_evidence/physical-current-components.json.gz",
    "docs/HIA_CURRENT_CONSTRUCTOR_ORDINARY_PREPARATION.md"
]
REGISTRATION_RELATIONS = {
    "MANIFEST.in": {
        "before": {
            "bytes": 239506,
            "sha256": "5bc464d88d202e9431fcb3d274ecfdf2bdeb528723b248ad76d4807c07022458"
        },
        "after": {
            "bytes": 240370,
            "sha256": "f0154b72fcac204eb4582c1006a2eb8bf8fffa09f81e5f35dbcb4b02114627ed"
        },
        "anchor": "include tools/hia_native_final_proof_consumer_prepare.py\n",
        "additions": "# Complete current constructor source relations and bounded component evidence.\ninclude tools/hia_current_constructor_release_binding.py\ninclude tools/hia_current_prepare_c6_source_generation.py\ninclude tools/generate_hia_current_prepare_c6_source_history.py\ninclude tools/hia_current_prepare_c6_source_generation_binding.py\ninclude tools/hia_current_constructor_component_replay.py\ninclude tools/hia_current_constructor_physical_evidence.py\ninclude tools/verify_hia_current_constructor_components.py\ninclude tests/test_hia_current_constructor_preparation.py\ninclude docs/hia_current_constructor_prepare_evidence/source-history.json.gz\ninclude docs/hia_current_constructor_prepare_evidence/physical-manifest.json\ninclude docs/hia_current_constructor_prepare_evidence/physical-current-components.json.gz\ninclude docs/HIA_CURRENT_CONSTRUCTOR_ORDINARY_PREPARATION.md\n"
    },
    "tools/hia_selfhost_contract.py": {
        "before": {
            "bytes": 403113,
            "sha256": "80e23290a740e69a96438eac3dd09fda2c541c561651f3faa588e9aa411ec97f"
        },
        "after": {
            "bytes": 403969,
            "sha256": "e22b56abde0a41d888cc360c9235e41c107aa0a39125f7ab70f1208af0e9ad21"
        },
        "anchor": "    'tools/hia_native_final_proof_consumer_prepare.py',\n",
        "additions": "    # Complete current constructor source relations and bounded component evidence.\n    'tools/hia_current_constructor_release_binding.py',\n    'tools/hia_current_prepare_c6_source_generation.py',\n    'tools/generate_hia_current_prepare_c6_source_history.py',\n    'tools/hia_current_prepare_c6_source_generation_binding.py',\n    'tools/hia_current_constructor_component_replay.py',\n    'tools/hia_current_constructor_physical_evidence.py',\n    'tools/verify_hia_current_constructor_components.py',\n    'tests/test_hia_current_constructor_preparation.py',\n    'docs/hia_current_constructor_prepare_evidence/source-history.json.gz',\n    'docs/hia_current_constructor_prepare_evidence/physical-manifest.json',\n    'docs/hia_current_constructor_prepare_evidence/physical-current-components.json.gz',\n    'docs/HIA_CURRENT_CONSTRUCTOR_ORDINARY_PREPARATION.md',\n"
    },
    ".github/workflows/hia-core.yml": {
        "before": {
            "bytes": 271250,
            "sha256": "6ca93ff7630263810f00628621423aafd8459160418710216522d42cc81cbad0"
        },
        "after": {
            "bytes": 271307,
            "sha256": "c3cf6e0b44a73e571b9db605a4f2110abc676a548d6b3ce4b8d5d72d67cc320f"
        },
        "anchor": "          tests.test_hia_current_publication_root_ordinary\n",
        "additions": "          tests.test_hia_current_constructor_preparation\n"
    }
}


def _registration_1885_project(name, raw, *, inverse):
    require(name in REGISTRATION_RELATIONS and type(raw) is bytes and type(inverse) is bool,
            "one closed complete development registration relation required")
    row = REGISTRATION_RELATIONS[name]
    source, target = ("after", "before") if inverse else ("before", "after")
    anchor, added = row["anchor"].encode(), row["additions"].encode()
    require(pin(raw) == row[source] and raw.count(anchor) == 1,
            "complete development registration preimage differs: " + name)
    if inverse:
        require(raw.count(anchor + added) == 1 and raw.count(added) == 1,
                "complete unique added registration block differs")
        result = raw.replace(anchor + added, anchor, 1)
    else:
        require(added not in raw, "development registration is already present")
        result = raw.replace(anchor, anchor + added, 1)
    require(pin(result) == row[target],
            "complete development registration endpoint differs: " + name)
    if name == "tools/hia_selfhost_contract.py":
        old, current = (result, raw) if inverse else (raw, result)
        tree, before = ast.parse(current), ast.parse(old)
        declarations = [node.value for node in tree.body if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "SOURCE_FILES"
                    for target in node.targets)]
        require(len(declarations) == 1 and isinstance(declarations[0], ast.Tuple),
                "one complete source registration tuple required")
        node = declarations[0]
        selected = [value.value for value in node.elts if isinstance(value, ast.Constant)]
        require(all(selected.count(path) == 1 for path in REGISTRATION_NAMES),
                "complete new source registration inventory differs")
        node.elts = [value for value in node.elts
                     if not (isinstance(value, ast.Constant) and value.value in REGISTRATION_NAMES)]
        require(ast.dump(tree, include_attributes=False) == ast.dump(before, include_attributes=False),
                "whole development registration AST inverse differs")
    return result



# These two independent registration blocks compose over the exact same cfa0
# source. Both complete paths to cfa0 must agree; neither is a physical read.
ENUM_SOURCE_COMMIT = "acc84f3822074ba2f614afdfe34809b7f218b47d"
ENUM_SOURCE_TREE = "bffb94b5e634c5e6ab15905637b23095794beafa"
ENUM_REGISTRATION_NAMES = [
    "docs/HIA_ENUM_WORKSPACE_V7.md",
    "examples/hia_bootstrap/core_enum_workspace.hepta",
    "examples/hia_bootstrap/core_enum_workspace_json.hepta",
    "examples/hia_bootstrap/core_enum_workspace_materializer.hepta",
    "hepta/hia_enum_workspace_json_native.py",
    "tests/fixtures/hia_enum_workspace_consumer.c",
    "tests/fixtures/hia_enum_workspace_source_successor_v1.json",
    "tests/hia_enum_workspace_cases.py",
    "tests/test_hia_enum_workspace_native.py",
    "tests/test_hia_enum_workspace_native_profile.py",
    "tools/build_hia_enum_workspace.py",
    "tools/generate_hia_enum_workspace.py",
    "tools/generate_hia_enum_workspace_json.py",
    "tools/generate_hia_enum_workspace_materializer.py",
    "tools/hia_enum_workspace_native_profile.py",
    "tools/hia_enum_workspace_source_successor.py"
]
ENUM_REGISTRATION_RELATIONS = {
    "MANIFEST.in": {
        "source_1885": {
            "bytes": 240370,
            "sha256": "f0154b72fcac204eb4582c1006a2eb8bf8fffa09f81e5f35dbcb4b02114627ed"
        },
        "enum_only": {
            "bytes": 240346,
            "sha256": "22a442f73b348abfd0d6e7738b87c0399201aa8a0aefa574de496c526cabacd8"
        },
        "combined": {
            "bytes": 241210,
            "sha256": "ef67b46f602dae0c753d8fba37dd8f99e46024c70bd3cd859953cfa673cf6255"
        },
        "anchor": "include tests/fixtures/hia_native_encoder_source_successor_v1.json\n",
        "additions": "include docs/HIA_ENUM_WORKSPACE_V7.md\ninclude examples/hia_bootstrap/core_enum_workspace.hepta\ninclude examples/hia_bootstrap/core_enum_workspace_json.hepta\ninclude examples/hia_bootstrap/core_enum_workspace_materializer.hepta\ninclude hepta/hia_enum_workspace_json_native.py\ninclude tests/fixtures/hia_enum_workspace_consumer.c\ninclude tests/fixtures/hia_enum_workspace_source_successor_v1.json\ninclude tests/hia_enum_workspace_cases.py\ninclude tests/test_hia_enum_workspace_native.py\ninclude tests/test_hia_enum_workspace_native_profile.py\ninclude tools/build_hia_enum_workspace.py\ninclude tools/generate_hia_enum_workspace.py\ninclude tools/generate_hia_enum_workspace_json.py\ninclude tools/generate_hia_enum_workspace_materializer.py\ninclude tools/hia_enum_workspace_native_profile.py\ninclude tools/hia_enum_workspace_source_successor.py\n"
    },
    "tools/hia_selfhost_contract.py": {
        "source_1885": {
            "bytes": 403969,
            "sha256": "e22b56abde0a41d888cc360c9235e41c107aa0a39125f7ab70f1208af0e9ad21"
        },
        "enum_only": {
            "bytes": 403937,
            "sha256": "64ae69bb4f522b8be49f4f8512f031200aa431f3b0f162a874d4c688d4ed0a45"
        },
        "combined": {
            "bytes": 404793,
            "sha256": "a4721df0854c61a3471fd59ae663fb72633851b7d1c872a834b70a5f5b617151"
        },
        "anchor": "    'tests/fixtures/hia_native_encoder_source_successor_v1.json',\n",
        "additions": "    'docs/HIA_ENUM_WORKSPACE_V7.md',\n    'examples/hia_bootstrap/core_enum_workspace.hepta',\n    'examples/hia_bootstrap/core_enum_workspace_json.hepta',\n    'examples/hia_bootstrap/core_enum_workspace_materializer.hepta',\n    'hepta/hia_enum_workspace_json_native.py',\n    'tests/fixtures/hia_enum_workspace_consumer.c',\n    'tests/fixtures/hia_enum_workspace_source_successor_v1.json',\n    'tests/hia_enum_workspace_cases.py',\n    'tests/test_hia_enum_workspace_native.py',\n    'tests/test_hia_enum_workspace_native_profile.py',\n    'tools/build_hia_enum_workspace.py',\n    'tools/generate_hia_enum_workspace.py',\n    'tools/generate_hia_enum_workspace_json.py',\n    'tools/generate_hia_enum_workspace_materializer.py',\n    'tools/hia_enum_workspace_native_profile.py',\n    'tools/hia_enum_workspace_source_successor.py',\n"
    }
}


def _registration_splice(name, raw, *, inverse, source, target, anchor, additions, names):
    require(type(raw) is bytes and type(inverse) is bool
            and name in ENUM_REGISTRATION_RELATIONS,
            "one complete composed registration source required")
    anchor, additions = anchor.encode(), additions.encode()
    require(pin(raw) == source and raw.count(anchor) == 1,
            "complete composed registration preimage differs: " + name)
    if inverse:
        require(raw.count(anchor + additions) == raw.count(additions) == 1,
                "complete composed registration block differs")
        result = raw.replace(anchor + additions, anchor, 1)
    else:
        require(additions not in raw, "composed registration is already present")
        result = raw.replace(anchor, anchor + additions, 1)
    require(pin(result) == target,
            "complete composed registration endpoint differs: " + name)
    if name == "tools/hia_selfhost_contract.py":
        earlier, current = (result, raw) if inverse else (raw, result)
        tree, before = ast.parse(current), ast.parse(earlier)
        declarations = [node.value for node in tree.body if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "SOURCE_FILES"
                    for target in node.targets)]
        require(len(declarations) == 1 and isinstance(declarations[0], ast.Tuple),
                "one complete composed source tuple required")
        selected = [node.value for node in declarations[0].elts if isinstance(node, ast.Constant)]
        require(all(selected.count(path) == 1 for path in names),
                "complete composed source additions differ")
        declarations[0].elts = [node for node in declarations[0].elts
            if not (isinstance(node, ast.Constant) and node.value in names)]
        require(ast.dump(tree, include_attributes=False) ==
                ast.dump(before, include_attributes=False),
                "complete composed source AST inverse differs")
    return result


def _enum_registration_project(name, raw, *, inverse):
    row = ENUM_REGISTRATION_RELATIONS[name]
    source, target = (("combined", "source_1885") if inverse
                      else ("source_1885", "combined"))
    return _registration_splice(name, raw, inverse=inverse,
        source=row[source], target=row[target], anchor=row["anchor"],
        additions=row["additions"], names=ENUM_REGISTRATION_NAMES)


def enum_registration_predecessor(name, raw):
    """Current -> exact acc84, removing only the separate constructor block."""
    row, earlier = ENUM_REGISTRATION_RELATIONS[name], REGISTRATION_RELATIONS[name]
    result = _registration_splice(name, raw, inverse=True,
        source=row["combined"], target=row["enum_only"],
        anchor=earlier["anchor"], additions=earlier["additions"],
        names=REGISTRATION_NAMES)
    require(_registration_splice(name, result, inverse=False,
        source=row["enum_only"], target=row["combined"],
        anchor=earlier["anchor"], additions=earlier["additions"],
        names=REGISTRATION_NAMES) == raw,
        "complete acc84 registration forward replay differs")
    return result


def registration_project(name, raw, *, inverse):
    if name not in ENUM_REGISTRATION_RELATIONS:
        return _registration_1885_project(name, raw, inverse=inverse)
    if inverse:
        return _registration_1885_project(name,
            _enum_registration_project(name, raw, inverse=True), inverse=True)
    return _enum_registration_project(name,
        _registration_1885_project(name, raw, inverse=False), inverse=False)


def enum_source_relation(read):
    """Check the actual 1888 profile using a named acc84 registration view."""
    _checked_module(sys.modules[__name__], read)
    for module in (enum_profile, enum_source):
        _checked_module(module, read)
    require(tuple(enum_source.SUPPORT_SOURCES) == tuple(ENUM_REGISTRATION_NAMES),
            "complete enum source support domain differs")
    captures = {name: read(name) for name in ENUM_REGISTRATION_RELATIONS}

    def comparison_read(name):
        raw = read(name)
        if name in captures:
            require(raw == captures[name], "physical combined registration changed")
            return enum_registration_predecessor(name, raw)
        return raw

    selected = enum_source.relation(comparison_read)
    for name, raw in captures.items():
        prior = registration_project(name, raw, inverse=True)
        other = enum_source.predecessor(
            enum_registration_predecessor(name, raw), name, selected)
        require(prior == other and pin(prior) == REGISTRATION_RELATIONS[name]["before"],
                "complete registration composition paths disagree")
        require(read(name) == raw, "terminal combined registration changed")
    return selected


def unified_source_relation(read):
    """Current physical inputs and separate complete A9/acc84 comparisons."""
    _checked_module(sys.modules[__name__], read)
    for module in (unified_profile, unified_source):
        _checked_module(module, read)
    selected = unified_source.relation(read)
    captures = {name: read(name) for name in unified_source.RELATIONS}

    def a9_comparison_read(name):
        actual = read(name)
        if name in captures:
            require(actual == captures[name],
                    "current unified input changed during A9 comparison: " + name)
            return unified_source.predecessor(actual, name, selected)
        return actual

    historical = enum_source_relation(a9_comparison_read)
    for name in ENUM_REGISTRATION_RELATIONS:
        a9 = a9_comparison_read(name)
        require(enum_registration_predecessor(name, a9) ==
                unified_source.enum_input(captures[name], name, selected),
                "complete unified/A9/acc84 registration paths disagree")
    require(all(read(name) == raw for name, raw in captures.items()),
            "terminal unified comparison input changed")
    return selected, historical


class DevelopmentRegistration:
    """Actual 1889 captures with separate complete A9, acc84 and cfa0 views."""
    def __init__(self, owner):
        self.owner = owner
        self.unified_relation, self.enum_relation = unified_source_relation(owner.read)
        self._unified_relation = constructors.canonical(self.unified_relation)
        self._enum_relation = constructors.canonical(self.enum_relation)
        self.current = {name: owner.read(name) for name in REGISTRATION_RELATIONS}
        self.a9 = {name: (unified_source.predecessor(raw, name, self.unified_relation)
                         if name in unified_source.RELATIONS else raw)
                   for name, raw in self.current.items()}
        self.previous = {name: registration_project(name, raw, inverse=True)
                         for name, raw in self.a9.items()}
        require(all(registration_project(name, raw, inverse=False) == self.a9[name]
                    for name, raw in self.previous.items()),
                "complete development registration forward replay differs")
        self._current, self._a9, self._previous = (
            dict(self.current), dict(self.a9), dict(self.previous))
        self.verify()

    def a9_comparison_read(self, name):
        actual = self.owner.read(name)
        require(constructors.canonical(self.unified_relation) == self._unified_relation,
                "complete unified source relation changed during comparison")
        if name in unified_source.RELATIONS:
            return unified_source.predecessor(actual, name, self.unified_relation)
        return actual

    def comparison_read(self, name):
        actual = self.owner.read(name)
        if name in self.current:
            require(actual == self.current[name], "current registration changed during comparison")
            return self.previous[name]
        return actual

    def enum_comparison_read(self, name):
        actual = self.a9_comparison_read(name)
        if name in ENUM_REGISTRATION_RELATIONS:
            require(actual == self.a9[name],
                    "A9 registration changed during enum comparison")
            return enum_registration_predecessor(name, actual)
        return actual

    def verify(self):
        require(self.current == self._current and self.a9 == self._a9
                and self.previous == self._previous
                and constructors.canonical(self.unified_relation) == self._unified_relation
                and constructors.canonical(self.enum_relation) == self._enum_relation
                and all(self.owner.read(name) == raw for name, raw in self.current.items()),
                "actual development registration capture or relation changed")
        self.owner.physical.verify()

    def record(self):
        self.verify()
        return {"schema": "hepta.hia.current-constructor-development-registration.v1",
            "retained_source_commit": REGISTRATION_BASE,
            "actual_current": {name: pin(raw) for name, raw in self.current.items()},
            "explicit_a9_comparison": {name: pin(raw) for name, raw in self.a9.items()},
            "explicit_cfa_comparison": {name: pin(raw) for name, raw in self.previous.items()},
            "complete_inverse_and_forward_replay": True,
            "source_registration_additions": [
                *REGISTRATION_NAMES, *ENUM_REGISTRATION_NAMES, *unified_source.SUPPORT_SOURCES],
            "enum_source": {"commit": ENUM_SOURCE_COMMIT, "tree": ENUM_SOURCE_TREE},
            "unified_source": {
                "predecessor_head": unified_source.BASE_HEAD,
                "predecessor_tree": unified_source.BASE_TREE,
                "relation": {"path": unified_source.PROFILE, **unified_source.PROFILE_PIN}},
            "complete_registration_composition": {
                "constructor_then_enum": "current1889 -> A9 -> constructor1885 -> cfa0",
                "enum_then_constructor": "current1889 -> A9 -> acc84 -> cfa0",
                "intermediate_inputs_are_named_comparisons": True},
            "physical_capture_rewritten": False,
            "comparison_is_current_physical_source": False,
            "historical_qualification_transferred": False}


class ConstructorInputs:
    """One actual capture and eleven separately named complete predecessors."""

    def __init__(self, root=ROOT, read=None, *, physical=None):
        outer = _outer()
        self.root = Path(root).resolve(strict=True)
        require(self.root == ROOT, "constructor selection belongs to another executing checkout")
        self.physical = outer.Capture(self.root) if physical is None else physical
        require(type(self.physical) is outer.Capture and self.physical.root == self.root,
                "constructor physical capture owner differs")
        self.take = (lambda name: (self.root / name).read_bytes()) if read is None else read
        self.captures = {}
        self.modules = (sys.modules[__name__], constructors, workspace,
                        workspace.catalog, workspace.catalogs, encoders, encoders.source,
                        enum_profile, enum_source, unified_profile, unified_source)
        for module in self.modules:
            _checked_module(module, self.read)
        require(self.read(SELF) == EXECUTED_SOURCE, "executing constructor selection differs")
        self.namespaces = [(module, outer.HISTORY._namespace(module)) for module in self.modules]
        self.profile = constructors.source_profile(self.read)
        # The normal complete catalog author verifies all 37 stages, 153
        # publications, source membership and the exact 36-stage predecessor.
        self.registration = DevelopmentRegistration(self)
        self.unified_relation = deepcopy(self.registration.unified_relation)
        self.enum_relation = deepcopy(self.registration.enum_relation)
        self.catalog = unified_profile._catalogs(SimpleNamespace(
            take=self.read, verify=self.registration.verify))
        require(self.catalog["native_source_count"] == 1889
                and self.catalog["native_cold_source_count"] == 1888
                and self.catalog["retained_enum_domain"] ==
                    {"native_sources": 1888, "cold_sources": 1887,
                     "stages": 37, "publications": 153}
                and self.catalog["retained_encoder_domain"] ==
                    {"native_sources": 1885, "cold_sources": 1884,
                     "stages": 37, "publications": 153},
                "complete current unified catalog domain differs")
        table = self.read(constructors.TABLE)
        rows = table.splitlines(keepends=True)
        require(rows[0] == b"stage\t37\t153\n", "complete current catalog header differs")
        self.constructor_table = b"stage\t36\t152\n" + b"".join(
            row for row in rows[1:] if row.split(b"\t")[1] != b"37")
        require(pin(self.constructor_table) == self.catalog["retained_constructor_table"]
                == self.profile["relations"][constructors.TABLE]["after"],
                "normal 37-to-36 catalog relation differs")
        self.previous, selected = constructors.predecessors(self.constructor_read)
        require(selected == self.profile and set(self.previous) == set(constructors.PATHS),
                "complete eleven-source constructor domain differs")
        self.current = {name: self.read(name) for name in (*constructors.PATHS, constructors.METADATA)}
        self._current, self._previous = dict(self.current), dict(self.previous)
        self._profile = constructors.canonical(self.profile)
        self._catalog = constructors.canonical(self.catalog)
        self._enum_relation = constructors.canonical(self.enum_relation)
        self._unified_relation = constructors.canonical(self.unified_relation)
        self.verify()

    def read(self, name):
        raw = self.physical.read(name)
        require(self.take(name) == raw, "constructor callback differs from physical bytes: " + name)
        require(self.captures.setdefault(name, raw) == raw,
                "constructor physical input changed: " + name)
        return raw

    def constructor_read(self, name):
        actual = self.read(name)
        # This explicitly named old catalog is never stored in the physical
        # capture and is never described as the current file.
        return self.constructor_table if name == constructors.TABLE else actual

    def historical_read(self, name):
        actual = self.read(name)
        return self.previous.get(name, actual)

    def verify(self):
        require(self.current == self._current and self.previous == self._previous
                and constructors.canonical(self.profile) == self._profile
                and constructors.canonical(self.catalog) == self._catalog
                and constructors.canonical(self.enum_relation) == self._enum_relation
                and constructors.canonical(self.unified_relation) == self._unified_relation,
                "complete constructor maps or source relations changed")
        self.registration.verify()
        outer = _outer()
        for module, namespace in self.namespaces:
            require(sys.modules.get(module.__name__) is module, "constructor relation module changed")
            outer.HISTORY._verify_namespace(module, namespace)
        for name, raw in tuple(self.captures.items()):
            require(self.take(name) == raw, "terminal constructor callback changed: " + name)
        self.physical.verify()

    def forward(self, name, earlier):
        require(name in self.previous and earlier == self.previous[name],
                "complete constructor forward preimage differs: " + name)
        generated = constructors.generate(self.previous, self.constructor_read)
        require(set(generated) == {*constructors.PATHS, constructors.METADATA}
                and all(raw == (self.constructor_table if path == constructors.TABLE else self.current[path])
                        for path, raw in generated.items()),
                "complete current constructor author replay differs")
        require(name != constructors.TABLE, "the catalog has its separate normal author relation")
        self.verify()
        return generated[name]

    def record(self):
        self.verify()
        return {
            "schema": "hepta.hia.current-constructor-ordinary-selection.v1",
            "profile": PROFILE,
            "physical_current": {name: pin(raw) for name, raw in self.current.items()},
            "constructor_predecessors": {name: pin(raw) for name, raw in self.previous.items()},
            "development_registration": self.registration.record(),
            "normal_catalog_relation": {
                "actual_current": pin(self.current[constructors.TABLE]),
                "constructor_stage36": pin(self.constructor_table),
                "stages": 37, "publications": 153,
                "normal_complete_author_replayed": True,
                "native_source_profile": unified_profile.PROFILE,
                "native_sources": 1889, "native_cold_sources": 1888,
                "retained_enum_domain": deepcopy(self.catalog["retained_enum_domain"]),
                "retained_encoder_domain": deepcopy(self.catalog["retained_encoder_domain"]),
                "enum_workspace_source_relation": deepcopy(
                    self.catalog["enum_workspace_source_relation"]),
                "unified_runtime_source_relation": deepcopy(
                    self.catalog["unified_runtime_source_relation"])},
            "physical_inputs": {
                name: dict(pin(raw), identity=list(self.physical.rows[name][1]))
                for name, raw in sorted(self.captures.items())},
            "complete_eleven_source_inverse_and_author_replay": True,
            "physical_capture_rewritten": False,
            "historical_buffers_written_to_current_source": False,
            "historical_qualification_transferred": False,
            "native_execution_claimed": False,
            "whole_cold_qualified": False,
            "whole_native_delivery_qualified": False,
        }


def _inputs(owner):
    selected = getattr(owner, "constructor_inputs", None)
    if selected is None:
        selected = ConstructorInputs(owner.root, owner.take, physical=owner.physical)
        owner.constructor_inputs = selected
    require(type(selected) is ConstructorInputs and selected.physical is owner.physical,
            "constructor relation uses another physical owner")
    return selected


def _select_proof(owner):
    proof = _outer().PROOF
    selected = _inputs(owner)
    earlier = selected.previous[proof.RECIPE]
    require(proof.pin(earlier) == proof.CONSTANTS["graph_after"],
            "complete original 943-node graph differs")
    owner.previous = proof.predecessor(earlier, owner.physical.read)
    require(proof.pin(owner.previous) == proof.CONSTANTS["graph_before"]
            and proof.forward(owner.previous, owner.physical.read) == earlier
            and selected.forward(proof.RECIPE, earlier) == owner.current,
            "complete current-to-943-to-935 inverse and forward replay differ")


def _proof_class(original):
    outer = _outer()
    module = outer.previous.previous
    require(original is module.ProofReader, "complete original proof reader class differs")
    raw = Path(module.__file__).read_bytes()
    require(list(module.pin(raw)) == outer.previous.PREVIOUS_PIN
            and raw == module.EXECUTED_SOURCE,
            "complete original proof reader source differs")
    old = """        require(PROOF.pin(self.current) == PROOF.CONSTANTS['graph_after'],
                'current physical proof graph is not the explicit 943-node successor')
        self.previous = PROOF.predecessor(self.current, self.physical.read)
        require(PROOF.pin(self.previous) == PROOF.CONSTANTS['graph_before']
                and PROOF.forward(self.previous, self.physical.read) == self.current,
                'complete proof predecessor and forward replay differ')"""
    chosen = _selected(raw, ((old, "        _constructor_select_proof(self)"),))
    namespace = dict(vars(module), _constructor_select_proof=_select_proof)
    selected = __build_class__(FunctionType(compiler._class_code(chosen, module.__file__, "ProofReader"),
                                            namespace), "ProofReader")
    class CurrentProofReader(selected):
        def verify(self):
            super().verify()
            if getattr(self, "constructor_inputs", None) is not None:
                _inputs(self).verify()
    return CurrentProofReader


def _policy_forward(original):
    class CurrentPolicyReader(original):
        def forward_graph(self, stage, raw):
            if stage != "proof":
                return super().forward_graph(stage, raw)
            proof = _outer().PROOF
            require(raw == self.previous_files[proof.RECIPE],
                    "retained proof author did not reproduce the full 935-node graph")
            earlier = proof.forward(raw, self.physical.read)
            result = _inputs(self).forward(proof.RECIPE, earlier)
            require(result == self.current_files[proof.RECIPE],
                    "current proof graph differs from its actual complete capture")
            self.verify()
            return result
    return CurrentPolicyReader


def _consumer_predecessor(owner, current):
    selected = _inputs(owner)
    consumer = _outer().consumer
    require(current == selected.current[consumer.GRAPH] == owner.physical.read(consumer.GRAPH),
            "consumer inverse did not receive the actual complete graph")
    return consumer.predecessor(selected.previous[consumer.GRAPH], selected.historical_read)


def _consumer_forward(owner, previous):
    selected = _inputs(owner)
    consumer = _outer().consumer
    earlier = consumer.forward(previous, selected.historical_read)
    return selected.forward(consumer.GRAPH, earlier)


def _consumer_record(owner):
    selected = _inputs(owner)
    consumer = _outer().consumer
    retained = consumer.observation(selected.previous[consumer.GRAPH], selected.historical_read)
    return {"schema": "hepta.hia.current-constructor-proof-consumer-selection.v1",
            "retained_consumer_observation": retained,
            "current_constructor_selection": selected.record(),
            "actual_current": pin(owner.current_files[consumer.GRAPH]),
            "historical_predecessor": pin(owner.previous_files[consumer.GRAPH]),
            "historical_qualification_transferred": False,
            "physical_capture_rewritten": False,
            "native_execution_claimed": False,
            "whole_cold_qualified": False, "whole_native_delivery_qualified": False}


def _ndu_predecessors(owner):
    selected = _inputs(owner)
    return _outer().NDU_CONSTRUCTOR.predecessors(selected.historical_read)



# Each retained checker is a local comparison within one actual reader
# initialization. The complete prepare source generation remains owned by
# _retained_source; local checks do not reconstruct that generation recursively.
_INITIALIZER_ATTRIBUTE = "_current_prepare_initializer"
_INITIALIZER_CHECKERS = {
    "PolicyReader": "checked_preimages",
    "ConsumerReader": "checked_preimages",
    "DepotReader": "checked_depot_preimages",
    "CurrentNduReader": "checked_ndu_preimages",
    "CurrentSidecarReader": "checked_sidecar_preimages",
}


def _initializer_method(program, name, path, checker):
    """Select one explicit self argument; invert the entire supplied program."""
    original = ast.parse(program) if type(program) is bytes else deepcopy(program)
    selected = deepcopy(original)
    classes = [node for node in selected.body
               if isinstance(node, ast.ClassDef) and node.name == name]
    require(len(classes) == 1 and _INITIALIZER_CHECKERS.get(name) == checker,
            "complete initializer checker owner differs")
    methods = [node for node in classes[0].body
               if isinstance(node, ast.FunctionDef) and node.name == "__init__"]
    require(len(methods) == 1, "complete initializer method is ambiguous")
    calls = [node for node in ast.walk(methods[0])
             if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
             and node.func.id in compiler.CHECKERS]
    require(len(calls) == 1 and calls[0].func.id == checker
            and not any(item.arg == "_constructor_reader" for item in calls[0].keywords),
            "complete initializer checker call inventory differs")
    calls[0].keywords.append(ast.keyword(arg="_constructor_reader",
                                        value=ast.Name(id="self", ctx=ast.Load())))
    restored = deepcopy(selected)
    inverse = [node for node in ast.walk(restored)
               if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
               and node.func.id == checker
               and any(item.arg == "_constructor_reader" for item in node.keywords)]
    require(len(inverse) == 1, "complete initializer call inverse is ambiguous")
    addition = inverse[0].keywords.pop()
    require(addition.arg == "_constructor_reader"
            and ast.dump(addition.value, include_attributes=False) ==
                ast.dump(ast.Name(id="self", ctx=ast.Load()), include_attributes=False)
            and ast.dump(restored, include_attributes=False) ==
                ast.dump(original, include_attributes=False),
            "complete initializer source inverse differs")
    return ast.fix_missing_locations(selected)


def _initializer_checker_class(selected, program, path, checker):
    """Only a new private class is edited; retained classes remain unchanged."""
    before = compiler._class_code(program, path, selected.__name__)
    methods = [code for code in before.co_consts
               if type(code) is CodeType and code.co_name == "__init__"]
    actual = vars(selected).get("__init__")
    require(len(methods) == 1 and type(actual) is FunctionType
            and _outer().LOADED._code_shape(actual.__code__) ==
                _outer().LOADED._code_shape(methods[0]),
            "complete rebased initializer differs before explicit owner selection")
    chosen = _initializer_method(program, selected.__name__, path, checker)
    after = compiler._class_code(chosen, path, selected.__name__)
    codes = [code for code in after.co_consts
             if type(code) is CodeType and code.co_name == "__init__"]
    require(len(codes) == 1 and codes[0].co_freevars == actual.__code__.co_freevars,
            "initializer selection changed its complete class closure")
    function = FunctionType(codes[0], actual.__globals__, actual.__name__,
                            actual.__defaults__, actual.__closure__)
    function.__kwdefaults__ = actual.__kwdefaults__
    setattr(selected, "__init__", function)
    return selected


def _initializer_comparison(original_inputs, selected_inputs):
    """Use both original complete comparison bodies on a fresh byte slice."""
    original = vars(selected_inputs).get("comparison_current")
    base = original_inputs.comparison_current
    require(type(original) is FunctionType and type(base) is FunctionType
            and original.__globals__ is globals(),
            "complete initializer comparison body differs")
    raw = Path(__file__).read_bytes()
    require(raw == EXECUTED_SOURCE, "executing initializer selection source differs")
    before = "result = " + "super().comparison_current(current)"
    after = "result = " + "_initializer_base_comparison(self, current)"
    chosen = _selected(raw, ((before, after),))

    def find(code, qualname):
        found = []
        for value in code.co_consts:
            if type(value) is CodeType:
                if value.co_qualname == qualname:
                    found.append(value)
                found.extend(find(value, qualname))
        return found

    original_codes = find(compile(raw, __file__, "exec", dont_inherit=True,
                                  optimize=sys.flags.optimize),
                          original.__code__.co_qualname)
    selected_codes = find(compile(chosen, __file__, "exec", dont_inherit=True,
                                  optimize=sys.flags.optimize),
                          original.__code__.co_qualname)
    require(len(original_codes) == len(selected_codes) == 1
            and _outer().LOADED._code_shape(original_codes[0]) ==
                _outer().LOADED._code_shape(original.__code__)
            and not selected_codes[0].co_freevars,
            "complete comparison code or explicit base-call inverse differs")
    namespace = dict(globals(), _initializer_base_comparison=base)
    return FunctionType(selected_codes[0], namespace, original.__name__,
                        original.__defaults__)



def _initializer_bindings(reader_type, input_type, comparison):
    """Snapshot actual selected classes and their complete current namespaces."""
    classes = tuple(dict.fromkeys((*reader_type.__mro__, *input_type.__mro__,
                                   _InitializerOwner, _InitializerComparison)))
    namespaces, seen = [], set()
    for cls in classes:
        for value in vars(cls).values():
            if type(value) is FunctionType and id(value.__globals__) not in seen:
                seen.add(id(value.__globals__))
                namespaces.append(dict(value.__globals__))
    if id(comparison.__globals__) not in seen:
        namespaces.append(dict(comparison.__globals__))
    return (classes, comparison, tuple(namespaces),
            _initializer_bindings, _initializer_begin, _initializer_slice,
            _initializer_selected_checker)


class _InitializerOwner:
    """One reader initializer owns immutable source pairs, never proof objects."""

    def __init__(self, reader, root, read, input_type, comparison):
        from tools import hia_current_prepare_c6_source_generation as generation
        require(_INITIALIZER_ATTRIBUTE not in vars(reader)
                and type(input_type) is type
                and compiler.CurrentPrepareInputs in input_type.__mro__
                and type(comparison) is FunctionType,
                "one fresh explicit prepare initializer is required")
        self.reader, self.root, self.read_argument = reader, Path(root).resolve(strict=True), read
        require(self.root == ROOT and self.root.resolve(strict=True) == ROOT
                and (read is None or callable(read)),
                "initializer requires the actual current checkout and callback")
        self.input_type, self.comparison = input_type, comparison
        self.closed = False
        self.primary = None
        self.current = self.previous = self.captures = ()
        self.source_read = (lambda name: (self.root / name).read_bytes()) if read is None else read
        self.guard = generation._SourceAuthorScope(self.source_read)
        _checked_module(sys.modules[__name__], self.guard.physical.read)
        self.guard_source = self.guard.physical.read(SELF)
        self.held = []
        self._owners = (reader, self.source_read, read, input_type, comparison, self.guard)
        self.binding_state = generation._author_value(
            _initializer_bindings(type(reader), input_type, comparison), set(), self.held)
        self.generation = generation
        setattr(reader, _INITIALIZER_ATTRIBUTE, self)

    def verify(self, reader):
        require(not self.closed and reader is self.reader
                and vars(reader).get(_INITIALIZER_ATTRIBUTE) is self
                and self.root == ROOT,
                "prepare initializer is closed or belongs to another reader")
        require(all(left is right for left, right in zip(
                    (self.reader, self.source_read, self.read_argument, self.input_type,
                     self.comparison, self.guard), self._owners, strict=True)),
                "complete initializer object bindings changed")
        require(self.generation._author_value(
                    _initializer_bindings(type(reader), self.input_type, self.comparison),
                    set(), []) == self.binding_state,
                "complete initializer class/function/default/closure identity changed")
        self.guard.verify()
        require(self.guard.physical.read(SELF) == self.guard_source == EXECUTED_SOURCE
                and self.source_read(SELF) == self.guard_source,
                "complete initializer source or callback changed")
        if self.primary is not None:
            require(vars(reader).get("prepare_inputs") is self.primary
                    and type(self.primary) is self.input_type
                    and self.primary.root == reader.root == self.root
                    and self.primary.physical is reader.physical
                    and self.primary.take is reader.take
                    and (self.read_argument is None or reader.take is self.read_argument),
                    "complete initializer input/capture/callback owner changed")
            require(tuple(sorted(self.primary.current.items())) == self.current
                    and tuple(sorted(self.primary.previous.items())) == self.previous
                    and tuple(sorted(self.primary.captures.items())) == self.captures,
                    "complete initializer immutable source domain changed")
            self.primary.verify()

    def bind(self, reader):
        self.verify(reader)
        if self.primary is None:
            primary = vars(reader).get("prepare_inputs")
            require(type(primary) is self.input_type
                    and primary.root == reader.root == self.root
                    and primary.physical is reader.physical
                    and primary.take is reader.take
                    and (self.read_argument is None or reader.take is self.read_argument),
                    "local checker precedes its actual complete initializer inputs")
            for values in (primary.current, primary.previous, primary.captures):
                require(type(values) is dict and values
                        and all(type(name) is str and type(raw) is bytes
                                for name, raw in values.items()),
                        "complete immutable initializer source bytes required")
            require(primary.current.keys() == primary.previous.keys()
                    and set(primary.current).issubset(primary.captures),
                    "complete initializer source pair inventory differs")
            self.primary = primary
            self.current = tuple(sorted(primary.current.items()))
            self.previous = tuple(sorted(primary.previous.items()))
            self.captures = tuple(sorted(primary.captures.items()))
        self.verify(reader)

    def close(self, reader):
        try:
            self.verify(reader)
        finally:
            self.closed = True
            if vars(reader).get(_INITIALIZER_ATTRIBUTE) is self:
                delattr(reader, _INITIALIZER_ATTRIBUTE)


class _InitializerComparison:
    """A fresh actual-read scope for one local comparison, not a cached reader."""

    def __init__(self, owner, reader, read):
        require(type(owner) is _InitializerOwner,
                "one complete current initializer owner is required")
        owner.bind(reader)
        self.owner, self.reader = owner, reader
        self.root = owner.root
        self.take = (lambda name: (self.root / name).read_bytes()) if read is None else read
        require(callable(self.take), "a local actual-source callback is required")
        self.guard = owner.generation._SourceAuthorScope(self.take)
        self.physical = self.guard.physical
        self.current, self.previous = dict(owner.current), dict(owner.previous)
        self.captures = {}
        self._maps = (dict(self.current), dict(self.previous))
        self._callback, self._physical = self.take, self.physical
        for name, raw in owner.captures:
            require(self.read(name) == raw,
                    "local checker source differs from its initializer: " + name)
        self.verify()

    def read(self, name):
        require(not self.owner.closed and self.owner.reader is self.reader
                and vars(self.reader).get(_INITIALIZER_ATTRIBUTE) is self.owner,
                "local checker read outlived its own initializer")
        raw = self.physical.read(name)
        require(self.take(name) == raw, "local checker callback is not physical: " + name)
        require(name not in self.captures or self.captures[name] == raw,
                "local checker captured source changed: " + name)
        self.captures[name] = raw
        return raw

    def comparison_current(self, current):
        self.verify()
        result = self.owner.comparison(self, current)
        self.verify()
        return result

    def verify(self):
        self.owner.verify(self.reader)
        self.guard.verify()
        require(self.take is self._callback and self.physical is self._physical
                and (self.current, self.previous) == self._maps,
                "local checker callback/capture/source mapping changed")
        for name, raw in tuple(self.captures.items()):
            require(self.take(name) == raw,
                    "local checker terminal callback differs: " + name)
        if getattr(self, "constructor_inputs", None) is not None:
            _inputs(self).verify()
        self.physical.verify()


def _initializer_begin(reader, root, read, input_type, comparison):
    return _InitializerOwner(reader, root, read, input_type, comparison)


def _initializer_slice(reader, read, input_type):
    owner = vars(reader).get(_INITIALIZER_ATTRIBUTE)
    require(type(owner) is _InitializerOwner,
            "local comparison requires its still-open explicit initializer")
    require(owner.input_type is input_type,
            "local checker selected a different initializer input class")
    return _InitializerComparison(owner, reader, read)


def _initializer_selected_checker(original):
    # This complete body is selected into the private compiler namespace.
    # Keep the sole original closure so RootRebase can choose the same checker.
    def checked(current, old, *args, _constructor_reader=None, **kwargs):
        read = args[0] if args else kwargs.get("read")
        selected = (CurrentPrepareInputs(ROOT, read) if _constructor_reader is None
                    else _initializer_slice(_constructor_reader, read, CurrentPrepareInputs))
        try:
            return original(selected.comparison_current(current), old, *args, **kwargs)
        finally:
            selected.verify()
    return checked


class ConstructorRebase(root_binding.RootRebase):
    """Retain original reader methods except named full-source selections."""

    def __init__(self, outer):
        super().__init__(outer)
        rooted = _root_input_namespace()
        self.namespace.update({name: rooted[name] for name in (
            "_root4_depot_inputs", "_root4_depot_preimages", "_root4_verify",
            "_root4_forward_graph", "_root4_depot_record", "_root4_stage24_comparison")})
        raw = (ROOT / outer.SELF).read_bytes()
        edits = (
            ("self.previous_files[consumer.GRAPH] = consumer.predecessor(raw, self.physical.read)",
             "self.previous_files[consumer.GRAPH] = _constructor_consumer_predecessor(self, raw)"),
            ("result = consumer.forward(raw, self.physical.read)",
             "result = _constructor_consumer_forward(self, raw)"),
            ("record = consumer.observation(self.current_files[consumer.GRAPH], self.physical.read)",
             "record = _constructor_consumer_record(self)"),
            ("self.previous, self.constructor_profile = NDU_CONSTRUCTOR.predecessors(self.read)",
             "self.previous, self.constructor_profile = _constructor_ndu_predecessors(self)"),
        )
        # Apply the new selections to the full actual outer source, while the
        # existing Root4 selections independently keep their complete inverse.
        self.constructor_program = _selected(raw, edits)
        additions = dict(_constructor_consumer_predecessor=_consumer_predecessor,
                         _constructor_consumer_forward=_consumer_forward,
                         _constructor_consumer_record=_consumer_record,
                         _constructor_ndu_predecessors=_ndu_predecessors)
        self.namespace.update(additions)
        code = compiler._class_code(self.constructor_program, outer.__file__, "CurrentNduInputs")
        selected = __build_class__(FunctionType(code, self.namespace), "CurrentNduInputs")
        class CurrentNduInputs(selected):
            def verify(self):
                super().verify()
                if getattr(self, "constructor_inputs", None) is not None:
                    _inputs(self).verify()

            def record(self):
                result = super().record()
                result["current_constructor_selection"] = _inputs(self).record()
                return result
        self.namespace["CurrentNduInputs"] = CurrentNduInputs

    def __call__(self, original, base, namespace, outer):
        selected = dict(namespace)
        for name in compiler.CHECKERS:
            if name in selected:
                selected[name] = self._checker(selected[name])
        selected.update({name: value for name, value in self.namespace.items()
                         if name.startswith("_constructor_") or name == "CurrentNduInputs"})
        if original is outer.ConsumerReader:
            program = self.constructor_program
            code = compiler._class_code(program, outer.__file__, "ConsumerReader")
            result = __build_class__(FunctionType(code, selected), "ConsumerReader", base)
        else:
            result = super().__call__(original, base, selected, outer)
            module = sys.modules[original.__module__]
            program = (self.program if original is outer.DepotReader
                       else Path(module.__file__).read_bytes())
        checker = _INITIALIZER_CHECKERS.get(original.__name__)
        if checker is not None:
            result = _initializer_checker_class(result, program,
                sys.modules[original.__module__].__file__, checker)
        return result


def _prepare_reader(preparation, outer, *, base, rebase_class):
    # Keep the existing source-generation and product-forward factories. Only
    # the selected compiler factory gets an explicit earlier proof class and
    # current graph comparisons. No retained module global is mutated.
    def selection_namespace():
        selected = preparation._selection_namespace(rebase_class=rebase_class)
        original_inputs = selected["CurrentPrepareInputs"]
        class CurrentConstructorComparisons(original_inputs):
            def comparison_current(self, current):
                result = super().comparison_current(current)
                inputs = _inputs(self)
                for name in (_outer().PROOF.RECIPE, _outer().consumer.GRAPH):
                    if name in result:
                        require(current[name] == inputs.current[name],
                                "constructor comparison lost actual complete graph: " + name)
                        result[name] = inputs.previous[name]
                inputs.verify()
                return result
        selected["CurrentPrepareInputs"] = CurrentConstructorComparisons
        comparison = _initializer_comparison(original_inputs, CurrentConstructorComparisons)
        selected["_initializer_slice"] = _initializer_slice
        selected["_selected_checker"] = FunctionType(
            _initializer_selected_checker.__code__, selected,
            _initializer_selected_checker.__name__)
        original_initializer = "        def __init__(self, root=ROOT, read=None):\n            self.prepare_inputs = None\n            self._prepare_maps = None\n            super().__init__(root, read)\n            require(self.prepare_inputs is not None, \"complete prepare comparison scope was not used\")\n            before = set(self.current_files)\n            require(before == set(self.previous_files)\n                    and before & set(NATIVE_PATHS) == set(OVERLAPPING_PATHS),\n                    \"prepare source overlap with retained history differs\")\n            for name in ADDITIONAL_PATHS:\n                self.current_files[name] = self.prepare_inputs.current[name]\n                self.previous_files[name] = self.prepare_inputs.previous[name]\n            require(set(self.current_files) == before | set(NATIVE_PATHS)\n                    and len(self.current_files) == len(before) + 2,\n                    \"two additional complete source buffers required\")\n            self.prepare_base_paths = tuple(sorted(before))\n            self._prepare_maps = (dict(self.current_files), dict(self.previous_files))\n            self.verify()\n"
        selected_initializer = "        def __init__(self, root=ROOT, read=None):\n            _initializer_owner = _constructor_initializer_begin(\n                self, root, read, CurrentPrepareInputs, _constructor_comparison)\n            try:\n                self.prepare_inputs = None\n                self._prepare_maps = None\n                super().__init__(root, read)\n                require(self.prepare_inputs is not None, \"complete prepare comparison scope was not used\")\n                before = set(self.current_files)\n                require(before == set(self.previous_files)\n                        and before & set(NATIVE_PATHS) == set(OVERLAPPING_PATHS),\n                        \"prepare source overlap with retained history differs\")\n                for name in ADDITIONAL_PATHS:\n                    self.current_files[name] = self.prepare_inputs.current[name]\n                    self.previous_files[name] = self.prepare_inputs.previous[name]\n                require(set(self.current_files) == before | set(NATIVE_PATHS)\n                        and len(self.current_files) == len(before) + 2,\n                        \"two additional complete source buffers required\")\n                self.prepare_base_paths = tuple(sorted(before))\n                self._prepare_maps = (dict(self.current_files), dict(self.previous_files))\n                self.verify()\n            finally:\n                _initializer_owner.close(self)\n"
        raw = Path(compiler.__file__).read_bytes()
        chosen = _selected(raw, (
            ('"PolicyReader", policy.previous.ProofReader)',
             '"PolicyReader", _constructor_proof_class(policy.previous.ProofReader))'),
            ('    ancestors = list(base.__mro__)',
             '    retained = _constructor_initializer_checker(retained, program, policy.__file__, "checked_preimages")\n'
             '    retained = _constructor_policy_forward(retained)\n    ancestors = list(base.__mro__)'),
            (original_initializer, selected_initializer),
        ))
        selected.update(_constructor_proof_class=_proof_class,
                        _constructor_policy_forward=_policy_forward,
                        _constructor_initializer_checker=_initializer_checker_class,
                        _constructor_initializer_begin=_initializer_begin,
                        _constructor_comparison=comparison)
        code = compile(chosen, compiler.__file__, "exec", dont_inherit=True,
                       optimize=sys.flags.optimize)
        functions = [value for value in code.co_consts
                     if type(value) is CodeType and value.co_name == "make_reader"]
        require(len(functions) == 1, "complete compiler reader factory differs")
        function = FunctionType(functions[0], selected, "make_reader", (None,))
        function.__kwdefaults__ = {"base": None}
        selected["make_reader"] = function
        return selected
    namespace = preparation._retained_namespace()
    namespace["_selection_namespace"] = selection_namespace
    return namespace["make_reader"](outer, base=base)


def _ordinary_ndu_namespace(outer):
    """Select the existing current NDU class for the separate loader factory."""
    require(outer is _outer(),
            "ordinary NDU factory selected another executing outer module")
    namespace = outer._ndu_namespace(outer._sidecar_view)
    require(namespace["CurrentNduInputs"] is outer.CurrentNduInputs,
            "ordinary NDU factory was already selected")
    rebase = ConstructorRebase(outer)
    selected = rebase.namespace["CurrentNduInputs"]
    require(type(selected) is type and selected is not outer.CurrentNduInputs
            and selected.__init__.__globals__ is rebase.namespace
            and selected.__init__.__globals__["_constructor_ndu_predecessors"]
                is _ndu_predecessors,
            "complete current NDU factory input author differs")
    namespace["CurrentNduInputs"] = selected
    return namespace


def _root_namespace():
    original = _root_input_namespace()
    namespace = dict(original, RootRebase=ConstructorRebase)
    for name, value in original.items():
        if type(value) is FunctionType and value.__globals__ is original:
            namespace[name] = _function(value, namespace)
    raw = Path(root_binding.__file__).read_bytes()
    before = """    selected = _prepare(preparation).make_reader(outer, base=base or outer.CurrentSidecarReader,
                                                rebase_class=rebase_class)"""
    after = """    selected = _constructor_prepare_reader(_prepare(preparation), outer,
        base=base or outer.CurrentSidecarReader, rebase_class=rebase_class)"""
    chosen = _selected(raw, ((before, after),))
    code = compile(chosen, root_binding.__file__, "exec", dont_inherit=True,
                   optimize=sys.flags.optimize)
    candidates = [value for value in code.co_consts
                  if type(value) is CodeType and value.co_name == "make_reader"]
    require(len(candidates) == 1, "complete Root4 reader factory differs")
    namespace["_constructor_prepare_reader"] = _prepare_reader
    function = FunctionType(candidates[0], namespace, "make_reader", (None,))
    function.__kwdefaults__ = {"base": None, "preparation": None}
    namespace["make_reader"] = function
    # This separate loader factory is not created by make_reader. Keep its
    # complete Root4 body while selecting the same current NDU class author.
    selected_view = _selected(raw, ((
        "    namespace = outer._ndu_namespace(outer._sidecar_view)",
        "    namespace = _constructor_ordinary_ndu_namespace(outer)",
    ),))
    view_code = _bridge_code(selected_view, root_binding.__file__, "view")
    namespace["_constructor_ordinary_ndu_namespace"] = _ordinary_ndu_namespace
    view = FunctionType(view_code, namespace, "view", (None,))
    view.__kwdefaults__ = {"preparation": None}
    namespace["view"] = view
    return namespace



def _bridge_cell(value):
    return (lambda: value).__closure__[0]


def _bridge_code(raw, filename, qualname, *, flags=0):
    """Locate one complete retained function body, including nested bodies."""
    compiled = compile(raw, filename, "exec", flags=flags, dont_inherit=True,
                       optimize=sys.flags.optimize)
    found, pending = [], [compiled]
    while pending:
        code = pending.pop()
        if code.co_qualname == qualname:
            found.append(code)
        pending.extend(value for value in code.co_consts if type(value) is CodeType)
    require(len(found) == 1, "complete retained bridge body is ambiguous")
    return found[0]


def _bridge_layers(bridge, reader):
    """Bind the four actual views; no reader or profile is constructed here."""
    outer = _outer()
    require(type(reader) is type, "one actual bridge reader class is required")
    roles = (
        (policy_binding, "bridge_view.<locals>.load_profile", "reader"),
        (outer, "_current_sidecar_bridge_view.<locals>.load_profile", "CurrentSidecarReader"),
        (outer, "_current_depot_bridge_view.<locals>.load_profile", "DepotReader"),
        (outer.previous, "bridge_view.<locals>.load_profile", "ProofReader"),
    )
    layers = []
    current = bridge
    for index, (module, qualname, symbol) in enumerate(roles):
        require(type(current) is SimpleNamespace and type(current.load_profile) is FunctionType,
                "complete retained bridge view shape differs")
        function = current.load_profile
        raw = (ROOT / module.SELF).read_bytes()
        require(raw == module.EXECUTED_SOURCE,
                "complete retained bridge source changed")
        if index == 3:
            raw = module.bridge_program()
            filename = "<whole-policy-bridge-view>"
        else:
            filename = module.__file__
        # The retained policy factory compiles this extracted function under
        # its defining module's explicit future-annotations setting.
        flags = __future__.annotations.compiler_flag if index == 3 else 0
        expected = _bridge_code(raw, filename, qualname, flags=flags)
        require(outer.LOADED._code_shape(function.__code__) ==
                    outer.LOADED._code_shape(expected)
                and function.__defaults__ == (ROOT,)
                and function.__kwdefaults__ == {"read": None},
                "complete retained bridge load body or signature differs: " + str(index))
        cells = dict(zip(function.__code__.co_freevars,
                         (cell.cell_contents for cell in function.__closure__ or ()), strict=True))
        require((cells.get(symbol) if index == 0 else function.__globals__.get(symbol)) is reader,
                "nested bridge selected another actual reader class")
        expected_cells = {"base", "reader"} if index == 0 else ({"base"} if index < 3 else set())
        require(set(cells) == expected_cells,
                "complete retained bridge closure inventory differs")
        layers.append(current)
        if index < 3:
            current = cells["base"]
    # The two other repeated constructors are in the original predecessor chain.
    for index, qualname in enumerate((
            "bridge_view.<locals>.predecessors",
            "_current_sidecar_bridge_view.<locals>.predecessors",
            "_current_depot_bridge_view.<locals>.predecessors")):
        function = layers[index].predecessors
        module = policy_binding if index == 0 else outer
        require(type(function) is FunctionType
                and outer.LOADED._code_shape(function.__code__) ==
                    outer.LOADED._code_shape(_bridge_code(
                        (ROOT / module.SELF).read_bytes(), module.__file__, qualname))
                and function.__defaults__ is None and function.__kwdefaults__ is None,
                "complete retained predecessor bridge body or signature differs")
        cells = dict(zip(function.__code__.co_freevars,
                         (cell.cell_contents for cell in function.__closure__ or ()), strict=True))
        expected_cells = ({"base", "original_profile", "reader"} if index == 0
                          else ({"base"} if index == 1 else set()))
        require(set(cells) == expected_cells,
                "complete retained predecessor closure inventory differs")
        if index == 0:
            original_profile = cells["original_profile"]
            require(type(original_profile) is FunctionType
                    and outer.LOADED._code_shape(original_profile.__code__) ==
                        outer.LOADED._code_shape(_bridge_code(
                            (ROOT / module.SELF).read_bytes(), module.__file__,
                            "bridge_view.<locals>.original_profile"))
                    and original_profile.__defaults__ is None
                    and original_profile.__kwdefaults__ is None
                    and original_profile.__closure__ is None,
                    "complete retained predecessor profile transform differs")
        symbol = ("reader", "CurrentSidecarReader", "DepotReader")[index]
        require((cells.get(symbol) if index == 0 else function.__globals__.get(symbol)) is reader
                and (index == 2 or cells.get("base") is layers[index + 1]),
                "complete retained predecessor bridge owner differs")
    return tuple(layers)


def _bridge_execution_bindings(reader, layers):
    """Snapshot actual classes, their closures and defining private namespaces."""
    pending = [reader, _BridgeOperationOwner]
    pending.extend(function for layer in layers for function in vars(layer).values()
                   if type(function) is FunctionType)
    seen, classes, functions, namespaces, views = set(), [], [], [], []
    namespace_ids = set()
    while pending:
        value = pending.pop()
        if id(value) in seen:
            continue
        seen.add(id(value))
        require(len(seen) <= 8192, "complete bridge owner graph is not bounded")
        if type(value) is type:
            classes.append(value)
            pending.extend(value.__mro__[1:])
            pending.extend(vars(value).values())
        elif type(value) is FunctionType:
            functions.append(value)
            if id(value.__globals__) not in namespace_ids:
                namespace_ids.add(id(value.__globals__))
                namespaces.append((id(value.__globals__), dict(value.__globals__)))
                pending.extend(item for item in value.__globals__.values()
                               if type(item) is SimpleNamespace)
            pending.extend(cell.cell_contents for cell in value.__closure__ or ())
            pending.extend((value.__defaults__, value.__kwdefaults__))
        elif type(value) is SimpleNamespace:
            views.append((id(value), dict(vars(value))))
            pending.extend(vars(value).values())
        elif type(value) in (staticmethod, classmethod):
            pending.append(value.__func__)
        elif type(value) is property:
            pending.extend((value.fget, value.fset, value.fdel))
        elif type(value) in (tuple, list):
            pending.extend(value)
        elif type(value) is dict:
            pending.extend(value.values())
    return (tuple(classes), tuple(functions), tuple(namespaces), tuple(views),
            tuple(dict(vars(layer)) for layer in layers),
            _bridge_code, _bridge_layers, _bridge_execution_bindings,
            _bridge_clone, _bridge_scoped_call, _bridge_operation_view)


class _BridgeOperationOwner:
    """One synchronous bridge call owns one complete current source reader.

    Every original layer still executes and verifies the same reader. No
    verification result, native receipt or reader survives into another call.
    """
    def __init__(self, layers, reader, root, read, operation, binding, held):
        from tools import hia_current_prepare_c6_source_generation as generation
        require(operation in ("load_profile", "predecessors")
                and len(layers) == 4 and type(reader) is type,
                "one closed repeated bridge operation is required")
        require(_bridge_layers(layers[0], reader) == layers,
                "complete bridge operation layer inventory changed")
        self.layers, self.factory = layers, reader
        require(generation._author_value(_bridge_execution_bindings(reader, layers), set(), []) == binding,
                "complete bridge factory changed since its private view was created")
        self.root = Path(root).resolve(strict=True)
        require(self.root == ROOT and (read is None or callable(read)),
                "bridge operation requires its actual checkout and callback")
        self.read_argument = read
        self.take = (lambda name: (self.root / name).read_bytes()) if read is None else read
        self.operation, self.closed, self.calls = operation, False, 0
        self.selected = None
        self._reader_owners = self._maps = None
        self.generation = generation
        self.guard = generation._SourceAuthorScope(self.take)
        for module in (sys.modules[__name__], policy_binding, root_binding,
                       compiler, _outer(), _outer().previous):
            _checked_module(module, self.guard.physical.read)
        self.source = self.guard.physical.read(SELF)
        self.held = list(held)
        self.state = binding
        self._owners = (layers, reader, read, self.take, operation, self.guard, generation)
        self.verify()

    def verify(self):
        require(not self.closed and self.root == ROOT,
                "bridge operation owner is closed")
        require(all(left is right for left, right in zip(
                    (self.layers, self.factory, self.read_argument, self.take,
                     self.operation, self.guard, self.generation),
                    self._owners, strict=True)),
                "complete bridge operation bindings changed")
        require(self.generation._author_value(
                    _bridge_execution_bindings(self.factory, self.layers), set(), []) == self.state,
                "complete bridge reader/class/namespace identity changed")
        self.guard.verify()
        require(self.guard.physical.read(SELF) == self.source == EXECUTED_SOURCE
                and self.take(SELF) == self.source,
                "complete bridge owner source or callback changed")
        if self.selected is not None:
            selected = self.selected
            require(type(selected) is self.factory and selected.root == self.root
                    and all(left is right for left, right in zip(
                        (selected, selected.physical, selected.take), self._reader_owners, strict=True))
                    and (self.read_argument is None or selected.take is self.read_argument)
                    and (selected.current_files, selected.previous_files) == self._maps,
                    "complete owned bridge reader/capture/source maps changed")
            selected.verify()

    def acquire(self, root=ROOT, read=None):
        self.verify()
        require(Path(root).resolve(strict=True) == self.root and read is self.read_argument,
                "bridge operation cannot reuse another root or callback")
        require(self.calls < (4 if self.operation == "load_profile" else 3),
                "complete original bridge constructor inventory exceeded")
        if self.selected is None:
            selected = self.factory(root, read)
            require(type(selected) is self.factory,
                    "actual complete bridge constructor returned another owner")
            self.selected = selected
            self._reader_owners = (selected, selected.physical, selected.take)
            self._maps = (dict(selected.current_files), dict(selected.previous_files))
        self.calls += 1
        self.verify()
        return self.selected

    def close(self):
        try:
            self.verify()
        finally:
            self.closed = True
            self.selected = self._reader_owners = self._maps = None
            self.held.clear()


def _bridge_clone(layers, owner, operation, index=0):
    """Keep each complete original function body and its original finally."""
    if operation == "predecessors" and index == 3:
        return layers[index]
    original = getattr(layers[index], operation)
    namespace = dict(original.__globals__)
    cells = dict(zip(original.__code__.co_freevars,
                     (cell.cell_contents for cell in original.__closure__ or ()), strict=True))
    if "base" in cells:
        require(index < 3 and cells["base"] is layers[index + 1],
                "complete nested bridge parent changed")
        cells["base"] = _bridge_clone(layers, owner, operation, index + 1)
    symbol = ("reader", "CurrentSidecarReader", "DepotReader", "ProofReader")[index]
    if index == 0:
        require(cells.get("reader") is owner.factory,
                "complete bridge closure selected another factory")
        cells["reader"] = owner.acquire
    else:
        require(namespace.get(symbol) is owner.factory,
                "complete bridge namespace selected another factory")
        namespace[symbol] = owner.acquire
    closure = tuple(_bridge_cell(cells[name]) for name in original.__code__.co_freevars)
    selected = FunctionType(original.__code__, namespace, original.__name__,
                            original.__defaults__, closure or None)
    selected.__kwdefaults__ = original.__kwdefaults__
    require(selected.__code__ is original.__code__
            and selected.__defaults__ is original.__defaults__
            and selected.__kwdefaults__ is original.__kwdefaults__,
            "complete original bridge function or defaults changed")
    return SimpleNamespace(**dict(vars(layers[index]), **{operation: selected}))


def _bridge_scoped_call(layers, reader, binding, held, operation, root, read, profile=None):
    owner = _BridgeOperationOwner(layers, reader, root, read, operation, binding, held)
    try:
        selected = _bridge_clone(layers, owner, operation)
        if operation == "load_profile":
            result = selected.load_profile(root, read=read)
        else:
            result = selected.predecessors(read, profile=profile)
        require(owner.calls == (4 if operation == "load_profile" else 3),
                "complete original bridge constructor order was not consumed")
        owner.verify()
        return result
    finally:
        owner.close()


def _bridge_operation_view(base, reader):
    """Factor repeated custody construction inside one original bridge call."""
    from tools import hia_current_prepare_c6_source_generation as generation
    layers = _bridge_layers(base, reader)
    held = []
    binding = generation._author_value(_bridge_execution_bindings(reader, layers), set(), held)
    def load_profile(root=ROOT, *, read=None):
        return _bridge_scoped_call(layers, reader, binding, held, "load_profile", root, read)
    def predecessors(read, *, profile):
        return _bridge_scoped_call(layers, reader, binding, held, "predecessors", ROOT, read, profile)
    return SimpleNamespace(**dict(vars(base), load_profile=load_profile,
                                   predecessors=predecessors))


def _profile_original_bindings(original):
    """Bind the exact original profile author and its actual selected Root class."""
    outer = _outer()
    require(type(original) is FunctionType
            and original.__defaults__ is None and original.__kwdefaults__ is None
            and original.__closure__ is None
            and outer.LOADED._code_shape(original.__code__) ==
                outer.LOADED._code_shape(_bridge_code(
                    policy_binding.EXECUTED_SOURCE, policy_binding.__file__,
                    "bridge_view.<locals>.original_profile")),
            "complete original publication profile transform differs")
    namespace = original.__globals__
    rooted = namespace.get("root_binding")
    require(type(rooted) is SimpleNamespace and namespace.get("ROOT") == ROOT,
            "publication profile requires its complete original namespace")
    root_class = getattr(rooted, "CurrentPublicationRootInputs", None)
    policy_class = namespace.get("CurrentPublicationPolicyInputs")
    require(root_class is _root_input_namespace()["CurrentPublicationRootInputs"]
            and type(policy_class) is type and policy_class.__mro__ == (policy_class, object)
            and policy_class.__init__.__globals__ is namespace
            and outer.LOADED._code_shape(policy_class.__init__.__code__) ==
                outer.LOADED._code_shape(_bridge_code(
                    policy_binding.EXECUTED_SOURCE, policy_binding.__file__,
                    "CurrentPublicationPolicyInputs.__init__")),
            "publication profile selected another complete Root or policy class")
    function = namespace.get("retained_bridge_profile")
    require(type(function) is FunctionType and function.__globals__ is namespace
            and function.__defaults__ is None and function.__kwdefaults__ is None
            and function.__closure__ is None
            and outer.LOADED._code_shape(function.__code__) ==
                outer.LOADED._code_shape(_bridge_code(
                    policy_binding.EXECUTED_SOURCE, policy_binding.__file__,
                    "retained_bridge_profile")),
            "complete retained policy profile body or namespace differs")
    return (original, policy_class, id(namespace), dict(namespace),
            _bridge_execution_bindings(root_class, (rooted,)),
            _ProfileOperationOwner, _profile_original_bindings,
            _profile_selected_function, _profile_scoped_original,
            _profile_operation_view)


def _profile_selected_function(original, owner):
    """Select only two constructor expressions with full byte and AST inverses."""
    namespace = original.__globals__
    rooted = namespace["root_binding"]
    root_namespace = dict(vars(rooted))
    for name, value in vars(rooted).items():
        if type(value) is FunctionType and value.__globals__ is vars(rooted):
            root_namespace[name] = _function(value, root_namespace)
    root_raw = (ROOT / root_binding.SELF).read_bytes()
    require(root_raw == root_binding.EXECUTED_SOURCE,
            "complete retained profile Root source differs")
    root_selected = _selected(root_raw, ((
        "    selected = CurrentPublicationRootInputs(ROOT)\n",
        "    selected = _profile_root_constructor(ROOT)\n"),))
    root_namespace["_profile_root_constructor"] = owner.acquire_root
    root_namespace["retained_bridge_profile"] = FunctionType(
        _bridge_code(root_selected, root_binding.__file__, "retained_bridge_profile"),
        root_namespace, "retained_bridge_profile")
    selected_root = SimpleNamespace(**root_namespace)
    policy_namespace = dict(namespace, root_binding=selected_root)
    for name, value in namespace.items():
        if type(value) is FunctionType and value.__globals__ is namespace:
            policy_namespace[name] = _function(value, policy_namespace)
    policy_raw = (ROOT / policy_binding.SELF).read_bytes()
    require(policy_raw == policy_binding.EXECUTED_SOURCE,
            "complete retained profile policy source differs")
    policy_selected = _selected(policy_raw, ((
        "        self.custody = root_binding.CurrentPublicationRootInputs(root, read) \\\n",
        "        self.custody = _profile_root_constructor(root, read) \\\n"),))
    policy_namespace["_profile_root_constructor"] = owner.acquire_root
    policy_namespace["CurrentPublicationPolicyInputs"] = __build_class__(
        FunctionType(compiler._class_code(policy_selected, policy_binding.__file__,
            "CurrentPublicationPolicyInputs"), policy_namespace),
        "CurrentPublicationPolicyInputs")
    selected = _function(original, policy_namespace)
    require(selected.__code__ is original.__code__
            and selected.__defaults__ is original.__defaults__
            and selected.__kwdefaults__ is original.__kwdefaults__
            and selected.__closure__ is original.__closure__,
            "complete original profile author code or signature changed")
    return selected, (root_namespace, vars(selected_root), policy_namespace)


class _ProfileOperationOwner:
    """One original_profile call owns one actual Root, with three checked acquisitions.

    No Root or verified result is retained across profiles or graph operations.
    Each original policy/root author and each original finally still executes.
    """
    def __init__(self, original, binding, held):
        from tools import hia_current_prepare_c6_source_generation as generation
        self.original, self.generation = original, generation
        self.closed, self.calls, self.root_builds = False, 0, 0
        self.selected = self._root_owners = self._maps = None
        self.take = lambda name: (ROOT / name).read_bytes()
        self.guard = generation._SourceAuthorScope(self.take)
        require(generation._author_value(
                    _profile_original_bindings(original), set(), []) == binding,
                "complete publication profile authors changed since view creation")
        for module in (sys.modules[__name__], policy_binding, root_binding):
            _checked_module(module, self.guard.physical.read)
        self.source = self.guard.physical.read(SELF)
        self.factory = original.__globals__["root_binding"].CurrentPublicationRootInputs
        self.function, self.namespaces = _profile_selected_function(original, self)
        self.held = list(held)
        self.state = binding
        self.private_state = generation._author_value(
            (self.function, self.namespaces), set(), self.held)
        self._owners = (original, generation, self.take, self.guard, self.factory,
                        self.function, self.namespaces)
        self.verify()

    def verify(self):
        require(not self.closed, "publication profile owner is closed")
        require(all(left is right for left, right in zip(
                    (self.original, self.generation, self.take, self.guard,
                     self.factory, self.function, self.namespaces),
                    self._owners, strict=True)),
                "complete publication profile owner bindings changed")
        require(self.generation._author_value(
                    _profile_original_bindings(self.original), set(), []) == self.state
                and self.generation._author_value(
                    (self.function, self.namespaces), set(), []) == self.private_state,
                "complete publication profile class/function/namespace changed")
        self.guard.verify()
        require(self.guard.physical.read(SELF) == self.source == EXECUTED_SOURCE
                and self.take(SELF) == self.source,
                "complete publication profile source or callback changed")
        require(0 <= self.calls <= 3 and self.root_builds in (0, 1)
                and (self.selected is None) == (self.root_builds == 0)
                and (self.calls == 0) == (self.root_builds == 0),
                "complete publication profile constructor inventory differs")
        if self.selected is not None:
            selected = self.selected
            require(type(selected) is self.factory and selected.root == ROOT
                    and all(left is right for left, right in zip(
                        (selected, selected.physical, selected.take),
                        self._root_owners, strict=True))
                    and (selected.current, selected.previous) == self._maps,
                    "complete publication profile Root/capture/source maps changed")
            selected.verify()

    def acquire_root(self, root=ROOT, read=None):
        self.verify()
        require(Path(root).absolute() == ROOT == Path(root).resolve(strict=True)
                and read is None,
                "publication profile cannot reuse another root or callback")
        require(self.calls < 3,
                "complete publication profile constructor inventory exceeded")
        if self.selected is None:
            selected = self.factory(root, read)
            require(type(selected) is self.factory,
                    "complete actual Root constructor returned another owner")
            self.selected = selected
            self._root_owners = (selected, selected.physical, selected.take)
            self._maps = (dict(selected.current), dict(selected.previous))
            self.root_builds += 1
        self.calls += 1
        self.verify()
        return self.selected

    def is_closed(self):
        return self.closed

    def close(self):
        try:
            self.verify()
        finally:
            self.closed = True
            self.selected = self._root_owners = self._maps = None
            self.held.clear()


def _profile_scoped_original(original, binding, held, profile):
    owner = _ProfileOperationOwner(original, binding, held)
    try:
        result = owner.function(profile)
        require(owner.calls == 3 and owner.root_builds == 1,
                "complete original profile constructor order was not consumed")
        owner.verify()
        return result
    finally:
        owner.close()


def _profile_operation_view(base):
    """Close the profile owner before each original graph/reader dispatch."""
    from tools import hia_current_prepare_c6_source_generation as generation
    operations = ("retained_reader", "retained_graph", "bind_graph")
    originals, profile = {}, None
    for operation in operations:
        function = getattr(base, operation)
        require(type(function) is FunctionType
                and function.__defaults__ is None
                and function.__kwdefaults__ is None
                and _outer().LOADED._code_shape(function.__code__) ==
                    _outer().LOADED._code_shape(_bridge_code(
                        policy_binding.EXECUTED_SOURCE, policy_binding.__file__,
                        "bridge_view.<locals>." + operation)),
                "complete original publication bridge dispatch differs")
        cells = dict(zip(function.__code__.co_freevars,
                         (cell.cell_contents for cell in function.__closure__ or ()),
                         strict=True))
        require(set(cells) == {"base", "original_profile"},
                "complete original publication bridge dispatch closure differs")
        if profile is None:
            profile = cells["original_profile"]
        require(cells["original_profile"] is profile,
                "publication bridge dispatch selected another profile author")
        originals[operation] = (function, cells)
    held = []
    binding = generation._author_value(
        _profile_original_bindings(profile), set(), held)
    def selected_profile(value):
        return _profile_scoped_original(profile, binding, held, value)
    selected = {}
    for operation, (function, cells) in originals.items():
        cells = dict(cells, original_profile=selected_profile)
        closure = tuple(_bridge_cell(cells[name]) for name in function.__code__.co_freevars)
        value = FunctionType(function.__code__, function.__globals__, function.__name__,
                             function.__defaults__, closure)
        value.__kwdefaults__ = function.__kwdefaults__
        require(value.__code__ is function.__code__
                and value.__defaults__ is function.__defaults__
                and value.__kwdefaults__ is function.__kwdefaults__,
                "complete original publication bridge dispatch body changed")
        selected[operation] = value
    return SimpleNamespace(**dict(vars(base), **selected))


def _policy_namespace():
    rooted = SimpleNamespace(**_root_namespace())
    namespace = _namespace(policy_binding, root_binding=rooted)
    raw = Path(policy_binding.__file__).read_bytes()
    require(raw == policy_binding.EXECUTED_SOURCE,
            "complete retained publication policy selector differs")
    # Classes keep their defining globals. Rebuild both complete retained
    # bodies in the same private namespace as the selected factory functions,
    # preserving the exact custody type and physical/callback identity checks.
    for name in ("CurrentPublicationPolicyInputs", "CurrentPublicationPolicyReader"):
        code = compiler._class_code(raw, policy_binding.__file__, name)
        namespace[name] = __build_class__(FunctionType(code, namespace), name)
    original_bridge = namespace["bridge_view"]
    def selected_bridge(base, reader):
        selected = _bridge_operation_view(original_bridge(base, reader), reader)
        return _profile_operation_view(selected)
    namespace["bridge_view"] = selected_bridge
    return namespace


def make_reader(outer=None, *, preparation=None):
    outer = _outer() if outer is None else outer
    require(outer is _outer(), "current constructor selected another ordinary outer module")
    preparation = _current_preparation(preparation)
    return _policy_namespace()["make_reader"](outer, preparation=preparation)


def view(outer=None, *, preparation=None):
    outer = _outer() if outer is None else outer
    require(outer is _outer(), "current constructor selected another ordinary outer module")
    preparation = _current_preparation(preparation)
    return _policy_namespace()["view"](outer, preparation=preparation)


class ConstructorRootRelation:
    """A complete typed source edge; this does not qualify native execution."""
    GRAPH = "examples/hia_bootstrap/release_stage_generation_root.hiastd"
    BEFORE = {"bytes": 107716,
        "sha256": "c5f20e4523dc59762f5014299ace8281fe0c6cf1ccf1c02fb892bface21f0e8a"}
    AFTER = {"bytes": 107716,
        "sha256": "5afcbcc3ebb247501cb2fd6aef14b59a96396bb6f5d1b58a96775ed7ad6ecefc"}
    CHANGED_FIELDS = frozenset((
        ("proof_catalog_source", "sha256"), ("proof_catalog_source", "bytes"),
        ("proof_catalog_flat", "sha256"),
        ("constructor_catalog_source", "sha256"), ("constructor_catalog_source", "bytes"),
        ("constructor_catalog_flat", "sha256"),
        ("global_packet", "sha256"), ("global_object", "sha256"),
        ("global_capsule_packet", "sha256"), ("global_capsule", "sha256"),
        ("background_packet", "sha256"), ("background_object", "sha256"),
        ("background_capsule_packet", "sha256"), ("background_capsule", "sha256"),
        ("root_packet", "sha256"), ("root_object", "sha256"), ("root_image", "sha256"),
    ))

    def __init__(self, inputs):
        from tools import hia_current_generation_depot_successor as depot_root
        require(type(inputs) is ConstructorInputs, "complete physical constructor inputs required")
        self.inputs = inputs
        self.release, self.depot_root = root_binding.release, depot_root
        self.modules = (self.release, self.release.previous,
                        self.release.previous.constructor, depot_root)
        outer = _outer()
        for module in self.modules:
            _checked_module(module, inputs.read)
        self.namespaces = [(module, outer.HISTORY._namespace(module)) for module in self.modules]
        generated, predecessors, recorded = self.release.generated(inputs.read)
        self.retained_current = dict(generated)
        self.current = {name: inputs.read(name) for name in self.release.NATIVE_PATHS}
        self.original_predecessors = dict(predecessors)
        self.recorded = recorded
        self._recorded = constructors.canonical(recorded)
        require(set(self.current) == set(self.retained_current)
                == set(self.original_predecessors) == set(self.release.NATIVE_PATHS)
                and len(self.current) == 4
                and all(self.current[name] == generated[name]
                        for name in self.current if name != self.GRAPH)
                and pin(generated[self.GRAPH]) == self.BEFORE
                and pin(self.current[self.GRAPH]) == self.AFTER,
                "complete retained/current root endpoints differ")
        before_publications, before = constructors.parse_graph(generated[self.GRAPH])
        after_publications, after = constructors.parse_graph(self.current[self.GRAPH])
        require(before_publications == after_publications == 1
                and len(before) == len(after) == 1867
                and sum(row[0] == 8 for row in before) == 578
                and constructors.encode_graph(before_publications, before) == generated[self.GRAPH]
                and constructors.encode_graph(after_publications, after) == self.current[self.GRAPH],
                "complete canonical root graph domain differs")
        before_bindings, after_bindings = depot_root._bindings(before), depot_root._bindings(after)
        require(before_bindings == after_bindings,
                "typed root identity users or operand topology changed")
        bindings = {row["node"]: row for row in before_bindings.values()}
        self.edits = []
        for index, (old, new) in enumerate(zip(before, after, strict=True)):
            require(old[:3] == new[:3], "root operation, handle or operands changed")
            if old[3] == new[3]:
                continue
            require(index in bindings, "root changed an unregistered complete identity")
            row = bindings[index]
            require((row["role"], row["field"]) in self.CHANGED_FIELDS
                    and old[0] == new[0] == 12 and old[2] == new[2] == ()
                    and len(old[3]) == len(new[3]) == (32 if row["field"] == "sha256" else 8),
                    "root changed a nonidentity payload")
            self.edits.append(dict(row, before_hex=old[3].hex(), after_hex=new[3].hex()))
        require(len(self.edits) == 17
                and {(row["role"], row["field"]) for row in self.edits} == self.CHANGED_FIELDS,
                "complete seventeen-field root relation differs")
        for name, role in ((constructors.depots.PROOF, "proof_catalog_source"),
                           (constructors.depots.CONSTRUCTOR, "constructor_catalog_source")):
            for current, graph in ((False, before), (True, after)):
                expected = inputs.current[name] if current else inputs.previous[name]
                identity = pin(expected)
                for field in ("sha256", "bytes"):
                    row = next(row for row in before_bindings.values()
                               if row["role"] == role and row["field"] == field)
                    payload = graph[row["node"]][3]
                    want = bytes.fromhex(identity[field]) if field == "sha256" else identity[field].to_bytes(8, "little")
                    require(payload == want,
                            "complete Q2 source identity is not bound to its v99 source relation")
        self._maps = (dict(self.current), dict(self.retained_current), dict(self.original_predecessors))
        self._edits = constructors.canonical(self.edits)
        self.verify()
        require(self.forward(generated[self.GRAPH]) == self.current[self.GRAPH]
                and self.predecessor(self.current[self.GRAPH]) == generated[self.GRAPH],
                "complete current root inverse and author replay differ")

    def _transform(self, raw, *, inverse):
        expected = self.AFTER if inverse else self.BEFORE
        target = self.BEFORE if inverse else self.AFTER
        require(type(raw) is bytes and pin(raw) == expected,
                "complete root transformation endpoint differs")
        publications, nodes = constructors.parse_graph(raw)
        result = list(nodes)
        for row in self.edits:
            old = bytes.fromhex(row["after_hex" if inverse else "before_hex"])
            new = bytes.fromhex(row["before_hex" if inverse else "after_hex"])
            index = row["node"]
            require(result[index] == (12, row["handle"], (), old),
                    "complete typed root transformation preimage differs")
            result[index] = (12, row["handle"], (), new)
        value = constructors.encode_graph(publications, result)
        require(pin(value) == target, "complete root transformation result differs")
        self.verify()
        return value

    def predecessor(self, raw):
        return self._transform(raw, inverse=True)

    def forward(self, raw):
        return self._transform(raw, inverse=False)

    def verify(self):
        require((self.current, self.retained_current, self.original_predecessors) == self._maps
                and constructors.canonical(self.edits) == self._edits
                and constructors.canonical(self.recorded) == self._recorded,
                "complete root relation state changed")
        for module, namespace in self.namespaces:
            require(sys.modules.get(module.__name__) is module,
                    "complete root relation module identity changed")
            _outer().HISTORY._verify_namespace(module, namespace)
        self.inputs.verify()

    def record(self):
        self.verify()
        return {
            "schema": "hepta.hia.current-constructor-root-source-relation.v1",
            "actual_current": {name: pin(raw) for name, raw in self.current.items()},
            "retained_four_source_current": {
                name: pin(raw) for name, raw in self.retained_current.items()},
            "original_four_source_predecessors": {
                name: pin(raw) for name, raw in self.original_predecessors.items()},
            "typed_identity_edits": deepcopy(self.edits),
            "nodes": 1867, "comparisons": 578, "publications": 1,
            "unrelated_root_sources_unchanged": True,
            "whole_forward_and_inverse_checked": True,
            "physical_capture_rewritten": False,
            "historical_component_record_is_current_execution": False,
            "native_execution_claimed": False,
            "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
        }

def _constructor_root_generated(owner):
    """Replay both complete author relations before selecting current buffers."""
    inputs = ConstructorInputs(owner.root, owner.take, physical=owner.physical)
    selected = ConstructorRootRelation(inputs)
    owner.constructor_root = selected
    return dict(selected.current), dict(selected.original_predecessors), selected.recorded


def _build_root_input_namespace():
    """Keep every original Root4 check around one additional typed root edge."""
    raw = Path(root_binding.__file__).read_bytes()
    chosen = _selected(raw, (
        ("        generated, old, record = release.generated(self.read)",
         "        generated, old, record = _constructor_root_generated(self)"),
        ("        return self.previous.get(name, actual)",
         "        return self.previous.get(name, self.constructor_root.inputs.previous.get(name, actual))"),
        ("        graph = release.metadata_graph(intermediate[release.previous.GRAPH],\n"
         "                                       self.current[release.METADATA])",
         "        retained_current = release.metadata_graph(intermediate[release.previous.GRAPH],\n"
         "                                       self.current[release.METADATA])\n"
         "        graph = self.constructor_root.forward(retained_current)"),
        ("                and release.metadata_graph(graph, self.current[release.METADATA], inverse=True)",
         "                and release.metadata_graph(self.constructor_root.predecessor(graph),\n"
         "                                           self.current[release.METADATA], inverse=True)"),
        ("            self._read9(name, raw)\n        self.physical.verify()",
         "            self._read9(name, raw)\n        self.constructor_root.verify()\n        self.physical.verify()"),
    ))
    namespace = _namespace(root_binding, _constructor_root_generated=_constructor_root_generated)
    code = compiler._class_code(chosen, root_binding.__file__, "CurrentPublicationRootInputs")
    selected = __build_class__(FunctionType(code, namespace), "CurrentPublicationRootInputs")
    namespace["CurrentPublicationRootInputs"] = selected
    code = compiler._class_code(raw, root_binding.__file__, "CurrentPublicationRootReader")
    namespace["CurrentPublicationRootReader"] = __build_class__(
        FunctionType(code, namespace), "CurrentPublicationRootReader")
    return namespace


def _root_input_namespace():
    return _ROOT_INPUT_NAMESPACE


def _current_preparation(selected):
    current = importlib.import_module("tools.hia_current_prepare_c6_source_generation_binding")
    require(selected is None or selected is current,
            "the current constructor requires its complete c6 physical source selection")
    return current


_ROOT_INPUT_NAMESPACE = _build_root_input_namespace()
