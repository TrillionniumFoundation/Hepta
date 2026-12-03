"""Explicit development preparation for guarded VM plus inline-read frontends.

The complete prior preparation file stays unchanged. This caller derives its
full main AST in a private namespace, adds one required selection and report
field, and replaces only its selected generation import. The full inverse
recovers every prior statement and all original budgets and validations.
"""
from pathlib import Path
import ast
import copy
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import hia_native_cold_prepare as prior
from tools import hia_front_inline_cold_profile as current

def dump(node):
    return ast.dump(node, include_attributes=False)

def preparation_function():
    raw = Path(prior.__file__).read_bytes()
    current.require(current.pin(raw) == current.PREPARE_PIN, "complete prior preparation caller changed")
    tree = ast.parse(raw)
    mains = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "main"]
    current.require(len(mains) == 1, "prior preparation main inventory")
    original = mains[0]
    selected = copy.deepcopy(original)
    parse = ast.parse("args = parser.parse_args()").body[0]
    points = [i for i,node in enumerate(selected.body) if dump(node) == dump(parse)]
    current.require(len(points) == 1, "prior preparation argument parse differs")
    index = points[0]
    addition = ast.parse('parser.add_argument("--frontend-profile", choices=("inline-read-v1",), required=True)').body[0]
    guard = ast.parse('assert args.reference_vm_profile == "guarded-word-v1", "frontend caller requires the explicit guarded reference profile"').body[0]
    selected.body.insert(index, addition)
    selected.body.insert(index + 2, guard)
    reports = [node for node in ast.walk(selected) if isinstance(node, ast.Assign)
               and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
               and node.targets[0].id == "report"]
    current.require(len(reports) == 1 and isinstance(reports[0].value, ast.Dict), "prior preparation report shape")
    reports[0].value.keys.append(ast.Constant("frontend_profile"))
    reports[0].value.values.append(ast.Attribute(value=ast.Name(id="args",ctx=ast.Load()),attr="frontend_profile",ctx=ast.Load()))
    imports = [node for node in ast.walk(selected) if isinstance(node, ast.ImportFrom)
               and node.module == "tools.hia_reference_word_cold_profile"]
    current.require(len(imports) == 1 and dump(imports[0]) == dump(ast.parse("from tools.hia_reference_word_cold_profile import generate").body[0]),
                    "prior preparation selected generation import differs")
    imports[0].module = "tools.hia_front_inline_cold_profile"
    restored = copy.deepcopy(selected)
    del restored.body[index + 2]
    del restored.body[index]
    old_report = next(node for node in ast.walk(restored) if isinstance(node, ast.Assign)
                      and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "report")
    old_report.value.keys.pop()
    old_report.value.values.pop()
    next(node for node in ast.walk(restored) if isinstance(node, ast.ImportFrom)
         and node.module == "tools.hia_front_inline_cold_profile").module = "tools.hia_reference_word_cold_profile"
    current.require(dump(restored) == dump(original), "complete prior preparation AST inverse differs")
    scope = dict(vars(prior))
    module = ast.fix_missing_locations(ast.Module(body=[selected], type_ignores=[]))
    exec(compile(module, "<explicit-inline-read-cold-preparation>", "exec"), scope)
    return scope["main"]

def main():
    return preparation_function()()

if __name__ == "__main__":
    main()
