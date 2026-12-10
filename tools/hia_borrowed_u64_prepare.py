"""Select the u64 source/kit successor in the complete native cold preparer.

The full original preparation body, subprocess ownership, native contract
producer, source recapture, sixty phases and deadlines remain intact. The
selection adds the complete release dependency binding, the current C2
construction author and their independent data-only controls. The original
eight-method suite retains its exact historical graph inputs, while a separate
current-source gate checks the entire selected dependency successor before and
afterward. The entire original main AST must be
recovered by the inverse before the selected program can execute.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import hia_native_cold_prepare as retained
from tools.hia_borrowed_u64_cold_profile import PROFILE
from tools import hia_borrowed_u64_preparation_receipt as selection

RETAINED = (13516, "51de10c4b71bbab74172d114a74126d1cb3e1c7404c3f75a88395d31d962a531")
EXECUTED_SOURCE = Path(__file__).read_bytes()
SELECTION_SOURCE = Path(selection.__file__).read_bytes()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def dump(node):
    # Comparison is between two ASTs parsed by the same active interpreter;
    # the complete original source-byte pin is the cross-version authority.
    return ast.dump(node, include_attributes=False)


def _find_statement(module, expected):
    hits = []
    for parent in ast.walk(module):
        for _, value in ast.iter_fields(parent):
            if type(value) is list:
                for index, node in enumerate(value):
                    if isinstance(node, ast.stmt) and dump(node) == dump(expected):
                        hits.append((value, index))
    require(len(hits) == 1, "complete preparation selection anchor differs")
    return hits[0]


def select_main(raw):
    require(type(raw) is bytes and (len(raw), sha256(raw).hexdigest()) == RETAINED,
            "complete original native preparation source differs")
    source = ast.parse(raw)
    functions = [node for node in source.body if isinstance(node, ast.FunctionDef) and node.name == "main"]
    require(len(functions) == 1, "complete preparation main inventory differs")
    original = ast.Module(body=functions, type_ignores=[])
    selected = deepcopy(original)
    changes = []

    def change(before, after):
        old = ast.parse(before).body
        new = ast.parse(after).body
        require(len(old) == 1, "one original statement required")
        body, index = _find_statement(selected, old[0])
        body[index:index + 1] = deepcopy(new)
        changes.append((old, new))

    change('args = parser.parse_args()',
           'parser.add_argument("--frontend-vm-profile", choices=("' + PROFILE + '",), required=True)\n'
           'args = parser.parse_args()')
    change('def save():\n    (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\\n")',
           'report["borrowed_u64_successor"] = _capture_u64_selection(source)\n'
           'def save():\n    (output / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\\n")')
    change('from tools.generate_hia_cold_toolchain_build import generate, encode_metadata, phase_sources, AUTHORITY, RECIPE, POST_RECIPE, BUNDLE_RECIPE',
           'from tools.generate_hia_cold_toolchain_build import encode_metadata, phase_sources, AUTHORITY, RECIPE, POST_RECIPE, BUNDLE_RECIPE\n'
           'from tools.hia_borrowed_u64_operator_profile import generate')
    change('module("worker-native-authority", "tools.generate_hia_native_worker_sources", ["--native-source-authority", str(authority_path)])',
           'module("u64-release-bindings", "tools.hia_native_release_dependency_binding", ["--root", str(source), "--write"])\n'
           'module("worker-native-authority", "tools.generate_hia_native_worker_sources", ["--native-source-authority", str(authority_path)])')
    change('module("release-contract-check", "tools.generate_hia_selfhost_contract", ["--check"])',
           'module("release-contract-check", "tools.generate_hia_selfhost_contract", ["--check"])\n'
           'module("u64-release-bindings-check", "tools.hia_native_release_dependency_binding", ["--root", str(source)])\n'
           'module("u64-c2-construction-check", "tools.hia_borrowed_u64_operator_profile", ["--source", str(source)])\n'
           'module("u64-data-binding-controls", "tools.qualify_hia_current_u64_release_bindings", ["--source", str(source), "--output", str(output / "u64-data-binding-controls")])')
    change('assert authority_path.read_bytes() == authority_raw and metadata_path.read_bytes() == metadata_raw',
           '_unchanged_u64_selection(source, report["borrowed_u64_successor"])\n'
           'assert authority_path.read_bytes() == authority_raw and metadata_path.read_bytes() == metadata_raw')
    change('write_json(output / "after-source-pins.json", after)',
           'write_json(output / "after-source-pins.json", after)\n'
           '_unchanged_u64_selection(source, report["borrowed_u64_successor"])')
    restored = deepcopy(selected)
    for old, new in reversed(changes):
        body, index = _find_statement(restored, new[0])
        require([dump(node) for node in body[index:index + len(new)]] == [dump(node) for node in new],
                "complete selected preparation statement sequence differs")
        body[index:index + len(new)] = deepcopy(old)
    require(dump(restored) == dump(original), "complete original preparation main inverse differs")
    return selected


def capture_selection(source):
    source = Path(source)
    require(source == ROOT and Path(selection.__file__).resolve() == source / "tools/hia_borrowed_u64_preparation_receipt.py",
            "u64 selection imported another physical reader")
    record = selection.capture_selection(source)
    require(selection.read_source(source, "tools/hia_borrowed_u64_prepare.py")[0] == EXECUTED_SOURCE
            and selection.read_source(source, "tools/hia_borrowed_u64_preparation_receipt.py")[0] == SELECTION_SOURCE,
            "u64 preparation selection differs from its executing source")
    return record


def preparation_function():
    selected = select_main(Path(retained.__file__).read_bytes())
    scope = dict(vars(retained))
    scope["_capture_u64_selection"] = capture_selection
    scope["_unchanged_u64_selection"] = selection.unchanged
    exec(compile(ast.fix_missing_locations(selected), "<borrowed-u64-native-preparation-selection>", "exec"), scope)
    return scope["main"]


def main():
    return preparation_function()()


if __name__ == "__main__":
    main()
