"""Reproduce V5 authoring and add the complete owners' three missing operations.

The separate source retains V5 wire format and capacities. It admits u32-to-u64
wrapping casts and emits checked unsigned u64 quotient/remainder. Zero divisors
reach an explicit UD2 before DIV. Existing operation branches remain unchanged.
The original sources, fixed owner selection and ordinary entry are untouched.
"""
from __future__ import annotations

import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OLD = "if (at != 1 or t != 2) and (at != 4 or t != 1) and (at != 1 or t != 4) and (at != 2 or t != 1) and (at != 1 or t != 3):"
NEW = OLD[:-1] + " and (at != 3 or t != 1):"


FIXED_AUTHORING_SHA256 = "bbd3276ef079fed7440995fd012f9951d6acc117a24c30895337def40bea4f9e"


def fixed_source_program(v5):
    """Restore fixed V5 authoring boundaries; keep the ordinary compiler current."""
    raw = (HERE / "fixed_v5_authoring.json").read_bytes()
    if sha256(raw).hexdigest() != FIXED_AUTHORING_SHA256:
        raise ValueError("fixed V5 authoring fragment identity differs")
    fragments = json.loads(raw)["functions"]
    if set(fragments) != {"read_value_name"}:
        raise ValueError("exact fixed V5 authoring fragment set required")
    source = v5.source_program()
    definitions = {node.name: node for node in ast.parse(source).body}
    for name, fragment in fragments.items():
        nodes = ast.parse(fragment).body
        if len(nodes) != 1 or not isinstance(nodes[0], ast.FunctionDef) or nodes[0].name != name:
            raise ValueError("one exact fixed V5 authoring function required")
        current = ast.get_source_segment(source, definitions[name])
        if source.count(current) != 1:
            raise ValueError("one current V5 authoring function required")
        source = source.replace(current, fragment.rstrip("\n"), 1)

    # The fixed V5 producer predates the two equivalent unsigned byte-range
    # rewrites in identifier. Restore only those known predicates for this
    # historical authoring path, not the whole current function. The final
    # complete-source byte/hash comparison still rejects all other drift.
    definitions = {node.name: node for node in ast.parse(source).body}
    node = definitions.get("identifier")
    if not isinstance(node, ast.FunctionDef):
        raise ValueError("one current V5 identifier function required")
    current = ast.get_source_segment(source, node)
    if source.count(current) != 1:
        raise ValueError("one current V5 identifier function required")
    ranges = (
        ("if ((c | 32) - 97) < 26 or c == 95:",
         "if (c >= 65 and c <= 90) or (c >= 97 and c <= 122) or c == 95:"),
        ("if i != 0 and (c - 48) < 10:",
         "if i != 0 and c >= 48 and c <= 57:"),
    )
    original = all(current.count(old) == 1 and current.count(new) == 0
                   for new, old in ranges)
    optimized = all(current.count(new) == 1 and current.count(old) == 0
                    for new, old in ranges)
    if not original and not optimized:
        raise ValueError("original V5 authoring no longer reproduces the fixed source")
    if optimized:
        restored = current
        for new, old in ranges:
            restored = restored.replace(new, old, 1)
        source = source.replace(current, restored, 1)
    return source


def fixed_document(v5, source):
    base = v5.base
    nodes = ast.parse(source).body
    names = base._source_function_names(nodes)
    signatures = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id) for n in nodes}
    total = base.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = base.Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({'name': names[node.name], 'params': [builder.param(x) for x in builder.params],
                          'returns': [builder.returns], 'effects': ['read', 'write', 'trap'],
                          'entry': 'b0', 'blocks': builder.blocks})
    before = base.compact_authoring_cfg({'schema': 'hepta.hia.program.v8',
                                        'module': 'compiler_module_object_v5', 'functions': functions})
    after = v5.thread_authoring_branches(before)
    limits = {'functions': 128, 'blocks': 1536, 'ops': 8192, 'max_function_blocks': 256,
              'max_block_params': 16, 'max_function_ssa': 2048}
    actual = v5.counts(after)
    if any(actual[key] > value for key, value in limits.items()):
        raise ValueError(f'unchanged capacities exceeded: {actual}')
    return after, before, names



def document():
    sys.path.insert(0, str(ROOT / "experiments/hia_compiler_modules_v5"))
    import generate_compiler_module_v5 as v5
    from hepta.hia_agent_assembly import render_assembly
    from hepta.hia_program import verify_program
    from tools.hia_authoring_cfg import thread_authoring_branches
    from experiments.hia_compiler_modules_v5_workspace.owner_selection import ROLES

    source = fixed_source_program(v5)
    baseline, _before, original_names = fixed_document(v5, source)
    original = render_assembly(verify_program(baseline).as_dict()).encode()
    expected = (ROOT / ROLES["object"][0]).read_bytes()
    if original != expected or sha256(original).hexdigest() != ROLES["object"][1]:
        raise ValueError("original V5 authoring no longer reproduces the fixed source")
    if source.count(OLD) != 1:
        raise ValueError("exactly one V5 cast admission predicate required")
    source = source.replace(OLD, NEW)
    definitions = {node.name: node for node in ast.parse(source).body}
    instruction = ast.get_source_segment(source, definitions["module_instruction"])
    admission = [line for line in instruction.splitlines() if line.startswith("    if op != ")]
    if len(admission) != 1:
        raise ValueError("exact original operation whitelist required")
    div_op, rem_op = v5.base.W["int.div.checked"], v5.base.W["int.rem.checked"]
    extended = admission[0][:-1] + f" and op != {div_op} and op != {rem_op}:"
    source = source.replace(instruction, instruction.replace(admission[0], extended))
    operations = ast.get_source_segment(source, {n.name: n for n in ast.parse(source).body}["module_value_operation"])
    anchor = f"    if op == {v5.base.W['select']}:"
    if operations.count(anchor) != 1:
        raise ValueError("exact original value-operation dispatch required")
    # test RCX,RCX; jnz +2; UD2; xor EDX,EDX; div RCX; optionally mov RAX,RDX.
    # The dividend is unsigned u64 with an explicitly zero high half. Therefore
    # every nonzero u64 divisor has an in-range quotient; signed MIN/-1 is not
    # part of this profile. Both type and trap-effect admission precede emission.
    guard = int.from_bytes(bytes.fromhex("48 85 c9 75 02 0f 0b"), "little")
    divide = int.from_bytes(bytes.fromhex("31 d2 48 f7 f1"), "little")
    remainder = int.from_bytes(bytes.fromhex("48 89 d0"), "little")
    checked = f"""    if op == {div_op} or op == {rem_op}:
        if n != 2 or at != 1 or bt != 1 or t != 1:
            return fail(w, 34)
        require_effects(w, 8)
        if get(w, 40) != 0:
            return 0
        load_var(o, w, 0, a, 0)
        load_var(o, w, 1, b, 0)
        emit_bytes(o, w, {guard}, 7)
        emit_bytes(o, w, {divide}, 5)
        if op == {rem_op}:
            emit_bytes(o, w, {remainder}, 3)
        return 0
"""
    source = source.replace(operations, operations.replace(anchor, checked + anchor))
    nodes = ast.parse(source).body
    base = v5.base
    names = base._source_function_names(nodes)
    if names != original_names:
        raise ValueError("cast repair changed function identity")
    signatures = {n.name: ([a.annotation.id for a in n.args.args], n.returns.id) for n in nodes}
    total = base.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = base.Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({"name": names[node.name], "params": [builder.param(x) for x in builder.params],
                          "returns": [builder.returns], "effects": ["read", "write", "trap"],
                          "entry": "b0", "blocks": builder.blocks})
    core = thread_authoring_branches(base.compact_authoring_cfg({
        "schema": "hepta.hia.program.v8", "module": baseline["module"], "functions": functions}))
    limits = {"functions": 128, "blocks": 1536, "ops": 8192, "max_function_blocks": 256,
              "max_block_params": 16, "max_function_ssa": 2048}
    actual = v5.counts(core)
    if any(actual[key] > value for key, value in limits.items()):
        raise ValueError("cast repair exceeds unchanged V5 capacities")
    checked = verify_program(core).as_dict()
    source_raw = render_assembly(checked).encode()
    changed = [left["name"] for left, right in zip(baseline["functions"], core["functions"], strict=True)
               if left != right]
    predicate_owners = [node.name for node in nodes if NEW in ast.get_source_segment(source, node)]
    expected_changes = {names[predicate_owners[0]], names["module_value_operation"]} if len(predicate_owners) == 1 else set()
    if set(changed) != expected_changes or len(changed) != 2:
        raise ValueError("complete-owner repair changed an unrelated function: " + repr(changed))
    return source_raw, checked, {
        "schema": "hepta.audit.owner-operation-admission-repair.v2",
        "original_source_sha256": sha256(original).hexdigest(),
        "source_sha256": sha256(source_raw).hexdigest(), "source_bytes": len(source_raw),
        "changed_functions": changed, "added_cast_pair": ["u32", "u64"],
        "added_operations": ["int.div.checked", "int.rem.checked"], "checked_arithmetic_types": ["u64"],
        "zero_divisor_action": "UD2", "signed_arithmetic_added": False,
        "original_counts": v5.counts(baseline), "counts": actual, "limits": limits,
        "original_V5_sources_changed": False, "machine_emission_changed": True,
        "old_machine_emission_branches_changed": False,
        "default_profile_changed": False, "native_calls": 0, "target_executions": 0}


def generate():
    raw, _core, report = document()
    (HERE / "object_complete_ops.hepta").write_bytes(raw)
    (HERE / "object_complete_ops.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    return report


if __name__ == "__main__":
    print(json.dumps(generate(), sort_keys=True))
