"""Read the complete original bootstrap evidence for the explicit u64 successor.

Only the exact current metadata is mapped to its complete retained predecessor
for the original metadata/catalog assertion. All physical source reads, native
producer evidence, source manifests, root derivations, seven stage receipts,
process ownership, deadlines and output checks remain in the original reader.
The selected preparation's physical source record is additionally checked
against both current Git objects and the commit that performed preparation.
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
from tools import export_hia_native_cold_bootstrap as retained
from tools import hia_borrowed_u64_cold_profile as cold
from tools import hia_borrowed_u64_operator_profile as operator
from tools import hia_borrowed_u64_preparation_receipt as selection

SELF = "tools/export_hia_borrowed_u64_bootstrap.py"
RETAINED = (48009, "5774c1bd2549576790fe04a1b979dc1a57f87d2a3d8e4d2c927c2088ac7feb5d")
EXECUTED_SOURCES = {
    SELF: Path(__file__).read_bytes(),
    "tools/hia_borrowed_u64_cold_profile.py": Path(cold.__file__).read_bytes(),
    "tools/hia_borrowed_u64_operator_profile.py": Path(operator.__file__).read_bytes(),
    "tools/hia_borrowed_u64_preparation_receipt.py": Path(selection.__file__).read_bytes(),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def dump(node):
    return ast.dump(node, include_attributes=False)


def _statement(module, expected):
    hits = []
    for parent in ast.walk(module):
        for _, values in ast.iter_fields(parent):
            if type(values) is list:
                for index, node in enumerate(values):
                    if isinstance(node, ast.stmt) and dump(node) == dump(expected):
                        hits.append((values, index))
    require(len(hits) == 1, "complete retained export selection anchor differs")
    return hits[0]


def reviewed_metadata(raw):
    previous = operator.metadata_predecessor(raw)
    # This is the complete original reader, including its exact metadata pin,
    # complete ordered catalog pin, sixty phases and original node count.
    result = retained.reviewed_preparation_metadata(previous)
    require(result == retained.CURRENT_QUALIFICATION_NODES,
            "u64 metadata changed the original qualification domain")
    return result


def check_executed_sources(source):
    require(source.root == ROOT, "u64 export loaded another source checkout")
    for name, raw in EXECUTED_SOURCES.items():
        require(source.read(name) == raw, "u64 export reader differs from its executing source: " + name)
    raw = source.read("tools/export_hia_native_cold_bootstrap.py")
    require((len(raw), sha256(raw).hexdigest()) == RETAINED,
            "complete original export reader differs")


def check_preparation_selection(source, prep):
    require("borrowed_u64_successor" in prep,
            "actual u64 preparation selection receipt is required")
    record = prep["borrowed_u64_successor"]
    selection.verify_committed(record, source.read,
        lambda name: retained.git(source.root, "show", prep["base_commit"] + ":" + name))
    # The same physical checkout performed preparation. Its source identities,
    # including modes and inode identity, must remain the actual captured ones.
    selection.unchanged(source.root, record)


def select_program(raw):
    require(type(raw) is bytes and (len(raw), sha256(raw).hexdigest()) == RETAINED,
            "complete original bootstrap export source differs")
    tree = ast.parse(raw)
    functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                 and node.name in ("check_preparation", "main")]
    require([node.name for node in functions] == ["check_preparation", "main"],
            "complete original export function inventory differs")
    original = ast.Module(body=functions, type_ignores=[])
    selected = deepcopy(original)
    changes = []

    def change(before, after):
        old, new = ast.parse(before).body, ast.parse(after).body
        require(len(old) == 1, "one retained export statement required")
        body, index = _statement(selected, old[0])
        body[index:index + 1] = deepcopy(new)
        changes.append((old, new))

    change("args = parser.parse_args()",
           'parser.add_argument("--source-profile", choices=("' + selection.PROFILE + '",), required=True)\n'
           "args = parser.parse_args()")
    change("selected.read('tools/export_hia_native_cold_bootstrap.py')",
           "selected.read('tools/export_hia_native_cold_bootstrap.py')\n"
           "_check_u64_export_sources(selected)")
    change("git(source.root, 'merge-base', '--is-ancestor', base, source.head)",
           "git(source.root, 'merge-base', '--is-ancestor', base, source.head)\n"
           "_check_u64_preparation_selection(source, prep)")
    change("need(prep['qualification_nodes'] == reviewed_preparation_metadata(metadata_raw),\n"
           "     'preparation node count differs from its complete reviewed catalog')",
           "need(prep['qualification_nodes'] == _reviewed_u64_metadata(metadata_raw),\n"
           "     'preparation node count differs from its complete reviewed catalog')")
    restored = deepcopy(selected)
    for old, new in reversed(changes):
        body, index = _statement(restored, new[0])
        require([dump(node) for node in body[index:index + len(new)]] == [dump(node) for node in new],
                "complete export selection statement sequence differs")
        body[index:index + len(new)] = deepcopy(old)
    require(dump(restored) == dump(original),
            "complete original bootstrap export reader inverse differs")
    return selected


def export_function():
    selected = select_program(Path(retained.__file__).read_bytes())
    scope = dict(vars(retained))
    scope.update(_check_u64_export_sources=check_executed_sources,
                 _check_u64_preparation_selection=check_preparation_selection,
                 _reviewed_u64_metadata=reviewed_metadata)
    exec(compile(ast.fix_missing_locations(selected), "<borrowed-u64-bootstrap-export-selection>", "exec"), scope)
    return scope["main"]


def main():
    return export_function()()


if __name__ == "__main__":
    main()
