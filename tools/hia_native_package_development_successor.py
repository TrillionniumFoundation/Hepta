"""Exact current custody inputs and a separate retained comparison view.

The existing typed/borrowed relation records four package-only implementations
and twelve native source additions. This consumer composes those exact bytes
with unchanged historical endpoints. It transfers no execution qualification.
"""
from __future__ import annotations

import json
from pathlib import Path
from tools import hia_native_package_source_history as history

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_native_package_development_successor.py"
PROFILE = "tests/fixtures/hia_native_package_development_successor_v1.json"
TEST = "tests/test_hia_native_package_development_successor.py"
OPTIONAL_READER = "tools/hia_native_package_optional_target_successor.py"
OPTIONAL_PROFILE = "tests/fixtures/hia_native_package_optional_target_successor_v1.json"
OPTIONAL_PIN = {"bytes": 7889, "sha256": "7bd6a4d27ea9515679b48b57cb8e31429ba4c1dd8e974786d75d2d770806f1c4"}
TYPED_PROFILE = "tests/fixtures/hia_typed_borrowed_package_source_successor_v1.json"
TYPED_PIN = {"bytes": 1059803, "sha256": "eb24dce655b6c667d6e6d7ee1bee2f912baa2ff3640420c93e4f2645788a1a2e"}
CLASSIFIER = "tools/hia_native_package_custody.py"
AUTHORITY = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
COLD = "docs/HIA_COLD_NATIVE_SOURCE_FILES.json"
DEVELOPMENT = "tests/test_hia_native_package_development.py"
OPTIONAL_TEST = "tests/test_hia_native_package_optional_target_successor.py"
RELATION_PATHS = (CLASSIFIER, AUTHORITY, COLD, DEVELOPMENT, OPTIONAL_TEST)
DEVELOPMENT_ADDITIONS = (
    "examples/hia_bootstrap/selfhost_borrowed_adapter.hepta",
    "examples/hia_bootstrap/selfhost_borrowed_packer.hepta",
    "examples/hia_bootstrap/selfhost_borrowed_projector.hepta",
    "tools/hia_selfhost_borrowed_coordinator.S",
)
NATIVE_ADDITIONS = (
    "examples/hia_bootstrap/core_chain_workspace.hepta",
    "examples/hia_bootstrap/core_chain_workspace_json.hepta",
    "examples/hia_bootstrap/core_chain_workspace_materializer.hepta",
    "examples/hia_bootstrap/core_chain_workspace_projector.hepta",
    "examples/hia_bootstrap/core_typed_workspace.hepta",
    "examples/hia_bootstrap/core_typed_workspace_json.hepta",
    "examples/hia_bootstrap/core_typed_workspace_materializer.hepta",
    "examples/hia_bootstrap/core_typed_workspace_projector.hepta",
    "examples/hia_bootstrap/release_stage_typed_coordinator_v6.hiastd",
    "examples/hia_bootstrap/typed_native_coordinator_manifest.hepta",
    "examples/hia_bootstrap/typed_native_coordinator_packer.hepta",
    "tools/hia_typed_native_coordinator.S",
)
PROFILE_PIN = {'bytes': 23393, 'sha256': '9b5a5ba2b8b79ee3544eb6d50bc88cffe0e93f659698fb510bfbd8236eaf8191'}
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()
require = history.require


def pin(raw):
    value = history.pin(raw)
    return {name: value[name] for name in ("bytes", "sha256")}


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def project(raw, relation, *, reverse):
    """Complete immutable endpoints, exact splices and target offsets."""
    before, after = ("after", "before") if reverse else ("before", "after")
    old, new = ("new", "old") if reverse else ("old", "new")
    require(pin(raw) == relation[before], "complete development successor endpoint differs")
    output, cursor = bytearray(), 0
    for edit in relation["edits"]:
        require(set(edit) == {"old_offset", "new_offset", "old_hex", "new_hex"},
                "development successor splice fields differ")
        offset = edit[old + "_offset"]
        previous, following = bytes.fromhex(edit[old + "_hex"]), bytes.fromhex(edit[new + "_hex"])
        require(type(offset) is int and cursor <= offset <= len(raw)
                and raw[offset:offset + len(previous)] == previous,
                "development successor splice differs or overlaps")
        output.extend(raw[cursor:offset])
        require(len(output) == edit[new + "_offset"], "development successor target offset differs")
        output.extend(following)
        cursor = offset + len(previous)
    output.extend(raw[cursor:])
    result = bytes(output)
    require(pin(result) == relation[after], "complete reconstructed development source differs")
    return result


class HistoricalInputs:
    """Comparison bytes over an unchanged, verified physical capture."""
    def __init__(self, capture):
        self.capture = capture
        self.root = capture.root
        require(capture.take(SELF) == _EXECUTED_SOURCE
                and history._read(_EXECUTED_PATH)[0] == _EXECUTED_SOURCE,
                "development successor executing source differs")
        raw = capture.take(PROFILE)
        require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN,
                "complete development successor profile differs")
        selected = json.loads(raw)
        require(canonical(selected) == raw and set(selected) == {
            "schema", "scope", "typed_profile", "optional_profile", "development_test_relation",
            "support_sources", "original_test_ids", "original_development_method_sha256",
            "optional_test_relation", "original_optional_test_ids", "original_optional_method_sha256",
            "historical_counts", "current_counts", "physical_sources_rewritten",
            "historical_native_qualification_reused", "native_execution_claimed",
            "whole_native_delivery_qualified"}
            and selected["schema"] == "hepta.hia.native-package-development-successor.v1"
            and selected["scope"] == "EXACT_CURRENT_INVENTORY_AND_RETAINED_COMPLETE_COMPARISONS"
            and selected["typed_profile"] == {"path": TYPED_PROFILE, **TYPED_PIN}
            and selected["optional_profile"] == {"path": OPTIONAL_PROFILE, **OPTIONAL_PIN}
            and selected["historical_counts"] == {"development": 22, "native": 1912, "cold": 1911}
            and selected["current_counts"] == {"development": 26, "native": 1924, "cold": 1923}
            and all(selected[name] is False for name in ("physical_sources_rewritten",
                "historical_native_qualification_reused", "native_execution_claimed",
                "whole_native_delivery_qualified")),
            "development successor comparison scope differs")
        require(set(selected["support_sources"]) == {TEST, OPTIONAL_READER},
                "development successor support inventory differs")
        for name, expected in selected["support_sources"].items():
            require(pin(capture.take(name)) == expected,
                    "complete development successor support changed: " + name)
        typed_raw, optional_raw = capture.take(TYPED_PROFILE), capture.take(OPTIONAL_PROFILE)
        require(pin(typed_raw) == TYPED_PIN and pin(optional_raw) == OPTIONAL_PIN,
                "complete predecessor package profile differs")
        typed, optional = json.loads(typed_raw), json.loads(optional_raw)
        require(canonical(typed) == typed_raw and canonical(optional) == optional_raw
                and typed["package_only_hia_sources"] == list(DEVELOPMENT_ADDITIONS)
                and typed["native_state"]["additional_native_sources"] == list(NATIVE_ADDITIONS),
                "typed/borrowed exact source additions differ")
        self.selected = selected
        self.relations = {name: typed["source_relations"][name]
                          for name in (CLASSIFIER, AUTHORITY, COLD)}
        self.relations[DEVELOPMENT] = selected["development_test_relation"]
        self.relations[OPTIONAL_TEST] = selected["optional_test_relation"]
        self.current, self.previous = {}, {}
        for name, relation in self.relations.items():
            require(relation["path"] == name, "development successor relation path differs")
            actual = capture.take(name)
            previous = project(actual, relation, reverse=True)
            require(project(previous, relation, reverse=False) == actual,
                    "development successor complete forward replay differs")
            self.current[name], self.previous[name] = actual, previous
            original_pin = (optional["unchanged_inputs"][name] if name in (AUTHORITY, COLD)
                            else optional["support_sources"][name] if name == OPTIONAL_TEST
                            else optional["source_relations"][name]["current_source"])
            require(history.pin(previous) == original_pin,
                    "development successor does not reach the exact retained endpoint: " + name)
        anchor = b'    "tools/hia_core_unpack_transaction.S",\n'
        old_classifier = self.previous[CLASSIFIER]
        require(old_classifier.count(anchor) == 1
                and not any(name.encode() in old_classifier for name in DEVELOPMENT_ADDITIONS)
                and old_classifier.replace(anchor, anchor + b"".join(
                    ('    "' + name + '",\n').encode() for name in DEVELOPMENT_ADDITIONS))
                == self.current[CLASSIFIER], "development classifier changed another statement")
        old_authority, old_cold = (json.loads(self.previous[name]) for name in (AUTHORITY, COLD))
        authority, cold = (json.loads(self.current[name]) for name in (AUTHORITY, COLD))
        require(authority == dict(old_authority, paths=sorted([*old_authority["paths"], *NATIVE_ADDITIONS]))
                and cold == dict(old_cold, files=sorted([*old_cold["files"], *NATIVE_ADDITIONS])),
                "current native inventory differs from the twelve retained additions")
        paths, cold_paths = authority["paths"], cold["files"]
        require(len(paths) == len(set(paths)) == 1924 and len(cold_paths) == len(set(cold_paths)) == 1923
                and set(paths) == set(cold_paths) | {"docs/HIA_SELFHOST_CORE_SUPPORT.json"}
                and not set(DEVELOPMENT_ADDITIONS).intersection(paths),
                "current development and native source inventories overlap or differ")
        capture.verify()

    def take(self, name):
        physical = self.capture.take(name)
        if name in self.previous:
            require(physical == self.current[name],
                    "physical source changed during retained comparison: " + name)
            return self.previous[name]
        return physical

    def verify(self):
        self.capture.verify()


def classifier(raw, *, reverse=False, root=ROOT):
    """Compose four exact development additions around older comparisons."""
    from tools.hia_native_package_cli_history import _Capture
    view = HistoricalInputs(_Capture(root))
    result = project(raw, view.relations[CLASSIFIER], reverse=reverse)
    view.verify()
    return result
