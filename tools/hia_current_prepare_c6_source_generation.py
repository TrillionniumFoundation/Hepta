"""Capture current c6 inputs while retaining the complete frozen comparison.

Historical bytes are explicit data buffers. They are never substituted into a
physical capture and do not qualify current Python semantics or native execution.
The current native contract is checked by its original source-domain validator.
"""
from __future__ import annotations

import ast
from copy import deepcopy
import gzip
import json
from pathlib import Path, PurePosixPath
import sys
from types import CodeType, FunctionType

from tools import hia_current_prepare_source_generation as retained
from tools import hia_release_contract as release_contract

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_prepare_c6_source_generation.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
HISTORY = "docs/hia_current_constructor_prepare_evidence/source-history.json.gz"
HISTORY_SCHEMA = "hepta.hia.current-prepare-c6-frozen-source-history.v1"
PATHS = (
    "docs/HIA_SELFHOST_CORE_SUPPORT.json",
    "hepta/hia_core_admission_sources.py",
    "hepta/hia_nominal_program_native.py",
    "hepta/hia_nominal_program_observation.py",
    "hepta/hia_verified_input_identity.py",
    "tools/hia_selfhost_contract.py",
)
FROZEN = {
    "docs/HIA_SELFHOST_CORE_SUPPORT.json": {"bytes": 371742, "sha256": "996012f5734fab2d0ab9816aab7afe24eda6c6122ae618fd34b71ba1da8c0051"},
    "hepta/hia_core_admission_sources.py": {"bytes": 2109, "sha256": "ebec5fd12a6031bf90dae9081b0c053c821a67b8fcd5561a3ef1ed9b811f4e1b"},
    "hepta/hia_nominal_program_native.py": {"bytes": 30668, "sha256": "dff758e6b0aa2d96b2609e16dbdafe839591dd688a4506985bc28f3f309b196b"},
    "hepta/hia_nominal_program_observation.py": {"bytes": 8721, "sha256": "8782cf7052e18510336cc46724bb5d458cd337ea0d58e02aad3f76937bf9bea5"},
    "hepta/hia_verified_input_identity.py": {"bytes": 8949, "sha256": "88da8fef5671913cf9bdce47a1751e1cfdb0d8790f597ffb743c27420938ccd0"},
    "tools/hia_selfhost_contract.py": {"bytes": 399812, "sha256": "d9727456b7f0abbb303cf1dc479fcc6cd518761b087599ec816e80cd1f642014"},
}
# The old six native admission/metadata relations and all their guards remain.
NATIVE_PATHS = retained.NATIVE_PATHS
products = retained.products
retained_physical = retained.retained_physical
support = retained.support
require, pin, canonical = products.require, products.pin, products.canonical
HISTORY_AUTHOR = "tools/generate_hia_current_prepare_c6_source_history.py"
NATIVE_CHECK_SOURCES = (
    "tools/hia_release_contract.py", "tools/hia_native_worker_source_authority.py",
    "tools/generate_hia_source_release_cold_admit.py", "tools/hia_selfhost_contract.py")
SOURCES = tuple(dict.fromkeys((SELF, HISTORY, HISTORY_AUTHOR, *NATIVE_CHECK_SOURCES,
    release_contract.NATIVE_AUTHORITY, *retained.SOURCES)))


def source_predecessors(read=None):
    return retained.source_predecessors(read)


def project(name, raw, relation, *, inverse):
    require(name in PATHS and type(raw) is bytes and type(inverse) is bool,
            "one explicit whole c6 source relation is required")
    require(type(relation) is dict and set(relation) == {"before", "after", "splices"}
            and relation["before"] == FROZEN[name],
            "complete frozen c6 source identity differs")
    before, after = ("after", "before") if inverse else ("before", "after")
    require(pin(raw) == relation[before], "complete c6 source preimage differs: " + name)
    pieces, end, previous_other_end = [], 0, 0
    require(type(relation["splices"]) is list and relation["splices"],
            "complete c6 source edit inventory is empty")
    for row in relation["splices"]:
        require(type(row) is dict and set(row) == {"before_at", "after_at", "before_hex", "after_hex"},
                "closed c6 source edit shape required")
        at, other_at = row[before + "_at"], row[after + "_at"]
        old, new = bytes.fromhex(row[before + "_hex"]), bytes.fromhex(row[after + "_hex"])
        require(type(at) is int and type(other_at) is int
                and 0 <= end <= at <= len(raw) and raw[at:at + len(old)] == old
                and previous_other_end <= other_at
                and other_at - previous_other_end == at - end,
                "complete ordered c6 source edit or unchanged span differs")
        pieces.extend((raw[end:at], new))
        end, previous_other_end = at + len(old), other_at + len(new)
    result = b"".join((*pieces, raw[end:]))
    require(pin(result) == relation[after], "complete c6 source projection differs: " + name)
    return result


def _complete_ast_dump(node):
    """Use the complete field representation originally pinned on Python 3.12."""
    options = {"include_attributes": False}
    if "show_empty" in (ast.dump.__kwdefaults__ or {}):
        options["show_empty"] = True
    return ast.dump(node, **options)


def checked_frozen_reader(read):
    """Keep every old guard while selecting only its complete AST serialization."""
    module = retained.support
    raw = read(module.SELF)
    require(raw == module.EXECUTED_SOURCE
            and pin(raw) == {"bytes": 13899,
                "sha256": "092498ad1e9248d115e782b33d29edd357eef2e2ba3625c724adbe7db46f0ede"}
            and pin(read(retained.SELF)) == {"bytes": 8109,
                "sha256": "f7b265de98641429592dcbe0cef060932742a15159f0da1ce0e1c6e3c344b125"},
            "complete original frozen reader/checker source differs")
    original = module.checked_frozen_reader
    before = "ast.dump(original, include_attributes=False)"
    after = "_complete_ast_dump(original)"
    text = raw.decode()
    require(text.count(before) == 1 and after not in text,
            "one complete frozen AST serialization selection required")
    chosen = text.replace(before, after, 1)
    require(chosen.replace(after, before, 1).encode() == raw,
            "complete frozen AST serialization source inverse differs")
    def code(source):
        compiled = compile(source, module.__file__, "exec", dont_inherit=True,
                           optimize=sys.flags.optimize)
        rows = [item for item in compiled.co_consts
                if type(item) is CodeType and item.co_name == "checked_frozen_reader"]
        require(len(rows) == 1, "one complete frozen checker body required")
        return rows[0]
    require(type(original) is FunctionType and original.__globals__ is vars(module)
            and sys.modules.get(module.__name__) is module
            and code(raw) == original.__code__,
            "executing complete original frozen checker differs")
    selected = FunctionType(code(chosen), dict(vars(module), _complete_ast_dump=_complete_ast_dump))
    return selected(retained.capture_frozen_source_generation, read)


def current_native_source_map(read):
    """Check the actual 1885 authority, including its separately bound contract."""
    for name in NATIVE_CHECK_SOURCES:
        read(name)
    contract = release_contract.validate_release_contract(ROOT)
    contract_raw = read(support.SUPPORT)
    authority_raw = read(release_contract.NATIVE_AUTHORITY)
    names = tuple(release_contract.load_native_source_authority(ROOT / release_contract.NATIVE_AUTHORITY))
    files = contract["source_identity"]["files"]
    require(release_contract.source_domain(contract) == "native"
            and json.loads(contract_raw) == contract
            and tuple(json.loads(authority_raw)["paths"]) == names
            and len(names) == len(set(names)) == 1885
            and type(files) is dict and len(files) == 1884
            and set(names) == set(files) | {support.SUPPORT}
            and support.SUPPORT not in files,
            "complete native authority/cold source distinction differs")
    actual = {name: pin(read(name))["sha256"] for name in names}
    require({name: digest for name, digest in actual.items() if name != support.SUPPORT} == files
            and actual[support.SUPPORT] == pin(contract_raw)["sha256"]
            and read(support.SUPPORT) == contract_raw
            and read(release_contract.NATIVE_AUTHORITY) == authority_raw,
            "actual complete native source bytes differ from the original validator")
    return actual, contract


def capture_source_generation(read, report):
    """Run the full frozen reader on named history, then bind actual new inputs."""
    require(read(SELF) == EXECUTED_SOURCE, "executing c6 source-generation reader differs")
    checked_frozen_reader(read)
    for name in SOURCES:
        read(name)
    packed = read(HISTORY)
    raw = gzip.decompress(packed)
    history = json.loads(raw)
    require(canonical(history) == raw and history["schema"] == HISTORY_SCHEMA
            and set(history) == {"schema", "scope", "origins", "relations",
                                 "physical_capture_rewritten", "execution_qualified"}
            and history["scope"] == "COMPLETE_FROZEN_SOURCE_DATA_COMPARISON_ONLY"
            and history["physical_capture_rewritten"] is False
            and history["execution_qualified"] is False
            and set(history["relations"]) == set(PATHS)
            and set(history["origins"]) == set(PATHS),
            "complete c6 frozen-source history domain differs")
    actual = {name: read(name) for name in PATHS}
    previous = {}
    for name in PATHS:
        row = history["relations"][name]
        previous[name] = project(name, actual[name], row, inverse=True)
        require(project(name, previous[name], row, inverse=False) == actual[name],
                "complete current c6 source replay differs")
        origin = history["origins"][name]
        require(type(origin) is dict and set(origin) == {"commit", "path"}
                and origin["path"] == name and type(origin["commit"]) is str
                and len(origin["commit"]) == 40
                and all(c in "0123456789abcdef" for c in origin["commit"]),
                "complete public historical source identity differs")
    captures = {}

    def comparison_read(name):
        value = read(name)
        require(captures.setdefault(name, value) == value,
                "physical c6 comparison input changed")
        return previous.get(name, value)

    historical = {}
    retained.capture_frozen_source_generation(comparison_read, historical)
    frozen = json.loads(read(retained.FREEZE))
    domains = {}
    for field, count in (("production_files", 18), ("native_qualification_inputs", 57),
                         ("source_control_files", 4)):
        require(type(frozen[field]) is dict and len(frozen[field]) == count,
                "complete retained nominal input inventory differs")
        domains[field] = {}
        for name in frozen[field]:
            path = PurePosixPath(name)
            require(not path.is_absolute() and ".." not in path.parts and path.as_posix() == name,
                    "canonical current source name required")
            value = read(name)
            domains[field][name] = pin(value)
            if name not in PATHS:
                require(domains[field][name] == frozen[field][name],
                        "an unregistered frozen input changed: " + name)
    native_sources, contract = current_native_source_map(read)
    require(pin(read(support.SUPPORT)) == pin(actual[support.SUPPORT]),
            "complete current native source contract differs")
    # The original validator excludes the contract itself from its 1884-entry
    # files map. Its complete 1885-entry authority binds that contract separately.
    # This does not transfer the old Python or native execution qualification.
    for name, value in captures.items():
        require(read(name) == value, "terminal c6 physical comparison input changed")
    require(read(HISTORY) == packed
            and all(read(name) == raw for name, raw in actual.items()),
            "complete c6 current/history buffers changed")
    report["source_generation"] = {
        "schema": "hepta.hia.current-prepare-source-generation-inputs.c6-v1",
        "actual_current_inputs": domains,
        "frozen_reader_serialization": {
            "original_complete_ast_sha256": retained.support.FROZEN_READER_AST,
            "empty_fields_preserved": True, "whole_old_checker_source_inverse": True,
            "old_reader_and_checker_files_changed": False,
            "old_reader_execution_code_checked": True},
        "selfhost_contract": {"path": retained.CONTRACT, "identity": pin(actual[retained.CONTRACT])},
        "native_contract": {"path": support.SUPPORT, "identity": pin(actual[support.SUPPORT]),
            "authority": {"path": release_contract.NATIVE_AUTHORITY,
                          "identity": pin(read(release_contract.NATIVE_AUTHORITY))},
            "source_files": 1884, "authority_paths": 1885,
            "complete_native_source_map": pin(canonical(native_sources)),
            "separately_bound_contract": pin(actual[support.SUPPORT]),
            "normal_source_domain_check_passed": True},
        "history": {"path": HISTORY, "compressed": pin(packed), "expanded": pin(raw)},
        "complete_history_relations": deepcopy(history["relations"]),
        "retained_complete_frozen_comparison": {
            "record": historical, "actual_current_capture": False,
            "current_python_semantics_qualified": False,
            "current_physical_execution_qualification": False},
        "reference_comparisons": {
            "original_construction": retained._capture_comparison(
                read, products.construction(read), products.RECORDED_SOURCE, 158),
            "previous_physical_replay": retained._capture_comparison(
                read, retained_physical._REPORT_VALUE, retained_physical.RECORDED_SOURCE, 162)},
        "historical_records_requalified": False,
        "nominal_native_qualification_transferred": False,
        "nominal_source_controls_reexecuted": False,
        "physical_capture_rewritten": False,
        "predecessor_buffers_used_only_for_named_comparison": True,
    }
    report["historical_reference_role"] = historical["historical_reference_role"]
