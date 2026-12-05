"""Explicit frontend and guarded-VM preparation for the unchanged c2/2a native author chain.

The complete current preparation source is pinned and its historical source
has an exact byte inverse. This caller derives from the physical current AST,
including source-phase authoring and owned process cleanup. Its private profile
selection has a full AST inverse back to that current preparation function.
"""
import ast
import copy
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import hia_native_cold_prepare as prior
from tools import hia_front_word_c2_profile as current
from tools import hia_c2_source_history as history


def dump(node):
    return ast.dump(node, include_attributes=False)


def containing_statement(module, target):
    matches = []
    for owner in ast.walk(module):
        for _, value in ast.iter_fields(owner):
            if isinstance(value, list):
                matches.extend((value, index) for index, node in enumerate(value) if node is target)
    current.require(len(matches) == 1, "selected preparation statement location differs")
    return matches[0]


def preparation_function():
    raw = Path(prior.__file__).read_bytes()
    current.require(current.pin(raw) == current.PREPARE_PIN, "complete prior preparation caller changed")
    history.preparation_predecessor(raw)
    tree = ast.parse(raw)
    mains = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main"]
    current.require(len(mains) == 1, "prior preparation main inventory")
    original = mains[0]
    selected = copy.deepcopy(original)
    parse = ast.parse("args = parser.parse_args()").body[0]
    points = [i for i, node in enumerate(selected.body) if dump(node) == dump(parse)]
    current.require(len(points) == 1, "prior preparation argument parse differs")
    index = points[0]
    addition = ast.parse('parser.add_argument("--frontend-vm-profile", choices=("inline-read-guarded-word-c2-v1",), required=True)').body[0]
    selected.body.insert(index, addition)
    reports = [node for node in ast.walk(selected) if isinstance(node, ast.Assign)
               and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
               and node.targets[0].id == "report"]
    current.require(len(reports) == 1 and isinstance(reports[0].value, ast.Dict), "prior preparation report shape")
    reports[0].value.keys.append(ast.Constant("frontend_vm_profile"))
    reports[0].value.values.append(ast.Attribute(value=ast.Name(id="args", ctx=ast.Load()),
                                               attr="frontend_vm_profile", ctx=ast.Load()))
    expected = ast.parse('from tools.generate_hia_cold_toolchain_build import generate, encode_metadata, phase_sources, AUTHORITY, RECIPE, POST_RECIPE, BUNDLE_RECIPE').body[0]
    imports = [node for node in ast.walk(selected) if isinstance(node, ast.ImportFrom)
               and node.module == expected.module]
    current.require(len(imports) == 1 and dump(imports[0]) == dump(expected),
                    "prior preparation selected generation import differs")
    reduced = copy.deepcopy(expected)
    reduced.names = [name for name in reduced.names if name.name != "generate"]
    replacement = ast.parse('from tools.hia_front_word_c2_profile import generate').body[0]
    body, position = containing_statement(selected, imports[0])
    body[position:position + 1] = [reduced, replacement]

    restored = copy.deepcopy(selected)
    del restored.body[index]
    old_report = next(node for node in ast.walk(restored) if isinstance(node, ast.Assign)
                      and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                      and node.targets[0].id == "report")
    current.require(dump(old_report.value.keys[-1]) == dump(ast.Constant("frontend_vm_profile")),
                    "selected report field differs")
    old_report.value.keys.pop()
    old_report.value.values.pop()
    added = [node for node in ast.walk(restored) if isinstance(node, ast.ImportFrom)
             and node.module == "tools.hia_front_word_c2_profile"]
    current.require(len(added) == 1 and dump(added[0]) == dump(replacement),
                    "selected generation import inventory differs")
    body, position = containing_statement(restored, added[0])
    current.require(position > 0 and dump(body[position - 1]) == dump(reduced),
                    "retained generation helpers differ")
    body[position - 1:position + 1] = [copy.deepcopy(expected)]
    current.require(dump(restored) == dump(original), "complete prior preparation AST inverse differs")
    scope = dict(vars(prior))
    module = ast.fix_missing_locations(ast.Module(body=[selected], type_ignores=[]))
    exec(compile(module, "<explicit-front-word-c2-preparation>", "exec"), scope)
    return scope["main"]


def main():
    return preparation_function()()


if __name__ == "__main__":
    main()
