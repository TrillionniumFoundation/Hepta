"""Capture the explicit 1912-source derivation with retained descriptor custody.

The complete source observer and product observer retain their original bodies.
Only the explicitly named authority, report selection and exact Worker record
successor are selected. These observations do not grant native qualification.
This Git-checkout CI observer is outside the installed and sdist source domain.
"""
from __future__ import annotations

import argparse
import ast
from copy import deepcopy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import capture_hia_front_word_c2_service_source_manifest as previous_capture
from tools import capture_hia_native_service_preparation_products as previous_products
from tools import hia_current_native_source_profile as current
from tools import hia_current_native_prepare as preparation

PROFILE = current.PROFILE
CAPTURE_PIN = (2113, "88b4570c2fc28dadb95f59e1cd0d4746183a039cfc39a7c9fbbeebbf93d0fe52")
PRODUCTS_PIN = (11683, "aa4d70ae5d4ab33936fc4aac7bc3cc610ab8603742e5e9f84d942feba49bf42f")
require, pin = current.require, current.pin


def selected_authority_paths(raw, profile):
    require(profile == PROFILE, "current capture requires its explicit authority selection")
    previous = current.inverse_authority(raw)
    paths = previous_capture.selected_authority_paths(previous, previous_capture.PROFILE)
    selected = json.loads(raw)["paths"]
    require(selected == sorted([*paths, current.ADAPTER]) and len(selected) == 1912,
            "complete current capture source domain differs")
    return selected


def capture_function():
    # Select the unchanged service capture body, which itself pins and retains
    # all original Git-blob, open-descriptor and terminal-readback checks.
    return current.service.retained_function(
        previous_capture, "capture_function", CAPTURE_PIN,
        {"PROFILE": PROFILE, "selected_authority_paths": selected_authority_paths})()


def capture(source, expected_head, expected_tree, output, *, authority_profile):
    require(authority_profile == PROFILE, "current capture requires its explicit authority selection")
    return capture_function()(source, expected_head, expected_tree, output,
                              authority_profile=authority_profile)


def validate_preparation_selection(report, source):
    """Read the current preparer's real selection fields without inventing old fields."""
    require(type(report) is dict
            and report.get("schema") == "hepta.hia.current-native-source-preparation.v1"
            and report.get("passed") is True and report.get("source_count") == 1912
            and report.get("phase_count") == 60
            and report.get("qualification_nodes") == 479890
            and report.get("plan_regeneration_twice_exact") is True
            and report.get("target_or_successor_compiler_used") is False
            and report.get("whole_cold_qualified") is False
            and report.get("whole_native_delivery_qualified") is False
            and report.get("source_authority") == dict(zip(("bytes", "sha256"), current.AUTHORITY_PIN)),
            "complete current preparation profile differs")
    preparation.unchanged(Path(source), report["current_native_source_successor"])
    preparation.borrowed.selection.unchanged(Path(source), report["borrowed_u64_successor"])
    return True


def _statement_successor(tree, before, after):
    """Select one complete statement and prove the entire module inverse."""
    original = deepcopy(tree)
    selected = deepcopy(tree)
    old, new = ast.parse(before).body, ast.parse(after).body
    require(len(old) == len(new) == 1, "one complete observer statement required")
    preparation._replace_statements(selected, old, new, 1)
    restored = deepcopy(selected)
    preparation._replace_statements(restored, new, old, 1)
    require(preparation.dump(restored) == preparation.dump(original),
            "complete current product observer AST inverse differs")
    return selected


def product_scope(namespace=None):
    from tools import qualify_hia_current_source_derivation as history

    require(pin(Path(previous_products.__file__).read_bytes()) == PRODUCTS_PIN,
            "complete retained service product observer differs")
    raw = Path(previous_products.prior.__file__).read_bytes()
    require(pin(raw) == current.service.PRIOR_PRODUCTS_PIN,
            "complete retained original preparation observer differs")
    selected = current.service.replace_constants(ast.parse(raw), (
        (115086, current.AUTHORITY_PIN[0], 1),
        (current.service.PRIOR_AUTHORITY_PIN[1], current.AUTHORITY_PIN[1], 1),
        ("inline-read-guarded-word-c2-1910", PROFILE, 1),
        (1910, 1912, 3),
    ))
    selected = previous_products._record_scope(selected)
    selected = _statement_successor(selected,
        'require(preparation_report.get("schema") == "hepta.hia.current-native-source-preparation.v1" '
        'and preparation_report.get("source_count") == 1912 '
        'and preparation_report.get("frontend_vm_profile") == "inline-read-guarded-word-c2-v1", '
        '"complete preparation profile differs")',
        '_current_preparation_selection(preparation_report, source)')
    relation = history.load_profile()
    records = relation["worker_records"]
    endpoints = {role: (row["after"]["bytes"], row["after"]["sha256"])
                 for role, row in records.items()}

    def record_current(body):
        expected = previous_products.CURRENT["record"]
        if pin(body) == expected:
            return history.worker_current("record", body, profile=relation)
        history.worker_predecessor("record", body, profile=relation)
        return body

    capture_record = current.service.retained_function(
        previous_products, "_capture_record", PRODUCTS_PIN,
        {"CURRENT": endpoints, "PREVIOUS": previous_products.CURRENT,
         "record_current": record_current})
    namespace = {} if namespace is None else namespace
    namespace.update(__name__="tools._current_preparation_products",
                     __file__=previous_products.prior.__file__, __package__="tools",
                     _SERVICE_RECORD=previous_products.DEVELOPMENT_RECORD,
                     _service_record_capture=capture_record,
                     _service_record_verify=previous_products._verify_record,
                     _current_preparation_selection=validate_preparation_selection)
    exec(compile(ast.fix_missing_locations(selected),
                 "<current-source-preparation-products>", "exec"), namespace)
    return namespace


def capture_products(source, preparation_path, source_input, expected_head, output):
    return product_scope()["capture"](source, preparation_path, source_input, expected_head, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inputs = commands.add_parser("capture-inputs")
    products = commands.add_parser("capture-products")
    for command in (inputs, products):
        command.add_argument("--source", type=Path, required=True)
        command.add_argument("--expected-head", required=True)
        command.add_argument("--output", type=Path, required=True)
        command.add_argument("--authority-profile", choices=(PROFILE,), required=True)
    inputs.add_argument("--expected-tree", required=True)
    products.add_argument("--preparation", type=Path, required=True)
    products.add_argument("--source-input", type=Path, required=True)
    arguments = parser.parse_args()
    if arguments.command == "capture-inputs":
        capture(arguments.source, arguments.expected_head, arguments.expected_tree, arguments.output,
                authority_profile=arguments.authority_profile)
    else:
        result = capture_products(arguments.source, arguments.preparation, arguments.source_input,
                                  arguments.expected_head, arguments.output)
        print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
