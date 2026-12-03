"""Caller-local complete predecessor fixtures for the frontend extension.

The two prior test files and every test method remain unchanged. Only their
authority fixture reads are projected to the complete authenticated predecessor;
the second projection composes both exact inverses for the retained 1898 domain.
Every AST edit is reversed and compared against the entire original module.
"""
import ast
import copy
from pathlib import Path
from tools import hia_front_inline_cold_profile as current
from tools import hia_reference_word_cold_profile as reference

ROOT = Path(__file__).resolve().parents[1]
PINS = {
    "test_hia_reference_word_cold_profile.py": (6649, "7ed519acaae0c0fd3e0783823a5de6f7f82eef7f9572bdb62c64172cec575c43"),
    "test_hia_reference_word_source_capture.py": (7884, "94bd44796954db161a184f022057eaf89a54f65dc64766a114203105c213b46d"),
}

def dump(node):
    return ast.dump(node, include_attributes=False)

def original_authority(raw):
    return reference.inverse_authority(current.inverse_authority(raw))

def scope(name):
    path = ROOT / "tests" / name
    raw = path.read_bytes()
    current.require(current.pin(raw) == PINS[name], "complete prior caller tests changed")
    original = ast.parse(raw)
    selected = copy.deepcopy(original)
    fixture = (ast.parse('cls.authority = (ROOT/"docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes()').body[0]
               if name == "test_hia_reference_word_cold_profile.py"
               else ast.parse('CURRENT_RAW = (ROOT / AUTHORITY).read_bytes()').body[0])
    targets = [node for node in ast.walk(selected) if dump(node) == dump(fixture)]
    current.require(len(targets) == 1, "prior caller authority fixture inventory")
    targets[0].value = ast.Call(func=ast.Name(id="_complete_prior_authority",ctx=ast.Load()),
                               args=[targets[0].value], keywords=[])
    if name == "test_hia_reference_word_source_capture.py":
        functions = [node for node in selected.body if isinstance(node,ast.FunctionDef) and node.name == "retained_scope"]
        current.require(len(functions) == 1, "prior nested custody caller inventory")
        entries = [(node,index) for node in ast.walk(functions[0]) if isinstance(node,ast.Dict)
                   for index,key in enumerate(node.keys) if isinstance(key,ast.Constant) and key.value == "_complete_authority_inverse"]
        current.require(len(entries) == 1, "prior nested custody fixture binding inventory")
        node,index = entries[0]
        current.require(dump(node.values[index]) == dump(ast.parse("current.inverse_authority",mode="eval").body),
                        "prior nested custody fixture projection differs")
        node.values[index] = ast.Name(id="_complete_original_authority",ctx=ast.Load())
    restored = copy.deepcopy(selected)
    projections = [node for node in ast.walk(restored) if isinstance(node,ast.Call)
                   and isinstance(node.func,ast.Name) and node.func.id == "_complete_prior_authority"]
    current.require(len(projections) == 1, "current fixture projection inventory")
    assignments = [node for node in ast.walk(restored) if isinstance(node,ast.Assign) and node.value is projections[0]]
    current.require(len(assignments) == 1, "current fixture assignment inventory")
    assignments[0].value = projections[0].args[0]
    if name == "test_hia_reference_word_source_capture.py":
        entries = [(node,index) for node in ast.walk(restored) if isinstance(node,ast.Dict)
                   for index,value in enumerate(node.values) if isinstance(value,ast.Name) and value.id == "_complete_original_authority"]
        current.require(len(entries) == 1, "current nested custody projection inventory")
        entries[0][0].values[entries[0][1]] = ast.parse("current.inverse_authority",mode="eval").body
    current.require(dump(restored) == dump(original), "complete prior caller test AST inverse differs")
    namespace = {"__name__":"tests._frontend_retained_"+path.stem,"__file__":str(path),
                 "_complete_prior_authority":current.inverse_authority,
                 "_complete_original_authority":original_authority}
    exec(compile(ast.fix_missing_locations(selected),str(path),"exec"),namespace)
    return namespace
