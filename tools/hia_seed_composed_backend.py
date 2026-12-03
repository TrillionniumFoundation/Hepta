"""Compose three guarded native seed optimizations without sharing live scratch.

Every original parent guard executes. Private literal scratch is relocated by
an exact six-constant AST mapping after its original transform; the 520 bytes
follow liveness storage and remain within the original 1 MiB workspace.
"""
import ast
import copy

from tools.hia_seed_direct_edges import direct_edge_program
from tools.hia_seed_private_literals import HELPERS as PRIVATE_HELPERS, private_literal_program
from tools.hia_seed_scalar_liveness import HELPERS as LIVE_HELPERS, scalar_liveness_direct_edge_program

PRIVATE_LAYOUT = {"function_end": (1001320, 1001328), "queue": (1001328, 1001840)}
_RELOCATE = {850000: 1001320, 850008: 1001328}
_ENTER = "at == get(w, 272 + owner * 32)"
_INSERT = ast.parse("stop = get(w,48)\nif owner + 1 < get(w,72):\n    stop = get(w,304+owner*32)\nput(w,850000,stop)").body
_GUARD = ast.parse("if private_shift_literal(s,w,at) == 1:\n    return 0").body[0]


def _same(left, right):
    return ast.dump(left) == ast.dump(right)


def _functions(module):
    if not all(isinstance(node, ast.FunctionDef) for node in module.body):
        raise ValueError("composed seed has a non-function statement")
    result = {node.name: node for node in module.body}
    if len(result) != len(module.body):
        raise ValueError("composed seed function collision")
    return result


def _enter(generate):
    matches = [node for node in ast.walk(generate)
               if isinstance(node, ast.If) and ast.unparse(node.test) == _ENTER]
    if len(matches) != 1:
        raise ValueError("composed seed function-entry insertion differs")
    return matches[0]


def _relocate(module, reverse=False):
    mapping = {value: key for key, value in _RELOCATE.items()} if reverse else _RELOCATE
    counts = {key: 0 for key in mapping}
    class Relocate(ast.NodeTransformer):
        def visit_Constant(self, node):
            if type(node.value) is int and node.value in mapping:
                counts[node.value] += 1
                return ast.copy_location(ast.Constant(mapping[node.value]), node)
            return node
    result = Relocate().visit(copy.deepcopy(module))
    if sorted(counts.values()) != [2, 4]:
        raise ValueError("private literal workspace relocation differs")
    return result


def _attach_private(base, original, private):
    before, old, specific = _functions(base), _functions(original), _functions(private)
    helper_names = {node.name for node in ast.parse(PRIVATE_HELPERS).body}
    changed = {name for name in old if not _same(old[name], specific[name])}
    if changed != {"generate", "instruction"} or set(specific) - set(old) != helper_names:
        raise ValueError("original private literal transform differs")
    original_entry = _enter(old["generate"])
    private_entry = _enter(specific["generate"])
    if ([ast.dump(n) for n in private_entry.body] !=
            [ast.dump(n) for n in _INSERT + original_entry.body]):
        raise ValueError("private literal function-entry prefix differs")
    inverse_instruction = copy.deepcopy(specific["instruction"])
    arms = [node for node in ast.walk(inverse_instruction)
            if isinstance(node, ast.If) and ast.unparse(node.test) == "op == 32"]
    if len(arms) != 1 or not _same(arms[0].body.pop(0), _GUARD):
        raise ValueError("private literal instruction prefix differs")
    if not _same(inverse_instruction, old["instruction"]) or not _same(before["instruction"], old["instruction"]):
        raise ValueError("private literal instruction composition differs")
    if set(before) & helper_names:
        raise ValueError("private literal helper collision")
    combined = copy.deepcopy(base)
    functions = _functions(combined)
    entry = _enter(functions["generate"])
    if [ast.dump(n) for n in entry.body] != [ast.dump(n) for n in original_entry.body]:
        raise ValueError("private literal insertion overlaps another entry change")
    entry.body[:0] = copy.deepcopy(_INSERT)
    combined.body = [copy.deepcopy(specific["instruction"]) if node.name == "instruction" else node
                     for node in combined.body]
    combined.body.extend(copy.deepcopy(node) for node in private.body if node.name in helper_names)
    # No original function contains these private workspace constants.
    if any(isinstance(node, ast.Constant) and type(node.value) is int and node.value in _RELOCATE
           for node in ast.walk(base)):
        raise ValueError("private literal addresses occur in another component")
    relocated = _relocate(combined)
    if not _same(_relocate(relocated, reverse=True), combined):
        raise ValueError("private literal address inverse differs")
    inverse = _relocate(relocated, reverse=True)
    inverse.body = [copy.deepcopy(old["instruction"]) if node.name == "instruction" else node
                    for node in inverse.body if node.name not in helper_names]
    del _enter(_functions(inverse)["generate"]).body[:3]
    if not _same(inverse, base):
        raise ValueError("complete private literal inverse differs")
    return relocated


def composed_seed_program(source, *, liveness=True):
    if type(liveness) is not bool:
        raise ValueError("exact composed seed profile required")
    original = ast.parse(source)
    live_edges = ast.parse(scalar_liveness_direct_edge_program(source))
    edges = ast.parse(direct_edge_program(source, profile="endian-shift"))
    private = ast.parse(private_literal_program(source))
    base = live_edges if liveness else edges
    combined = _attach_private(base, original, private)
    # Removing all scalar/direct changes recovers the complete original private
    # transform, with only the declared reversible address relocation remaining.
    inverse = copy.deepcopy(combined)
    old = _functions(original)
    removed = {"copy_injective_edge"} | ({node.name for node in ast.parse(LIVE_HELPERS).body} if liveness else set())
    inverse.body = [copy.deepcopy(old[node.name]) if node.name in ({"edge", "scalar"} if liveness else {"edge"}) else node
                    for node in inverse.body if node.name not in removed]
    if liveness:
        generate = _functions(inverse)["generate"]
        positions = [i for i, node in enumerate(generate.body) if ast.unparse(node) == "spill_prepare(s, w)"]
        if len(positions) != 1:
            raise ValueError("scalar preparation inverse differs")
        del generate.body[positions[0]]
    if not _same(_relocate(inverse, reverse=True), private):
        raise ValueError("complete scalar/direct inverse differs")
    return ast.unparse(ast.fix_missing_locations(combined)) + "\n"


def private_edge_program(source):
    return composed_seed_program(source, liveness=False)
