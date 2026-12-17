"""Reproduce V5 authoring, adding the one required unsigned widening cast.

The new source retains the V5 object wire format and original capacities. Only
the operation admission predicate gains (u32, u64); machine emission is reused.
Nothing changes the original sources, fixed owners or ordinary compiler entry.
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


def document():
    sys.path.insert(0, str(ROOT / "experiments/hia_compiler_modules_v5"))
    import generate_compiler_module_v5 as v5
    from hepta.hia_agent_assembly import render_assembly
    from hepta.hia_program import verify_program
    from tools.hia_authoring_cfg import thread_authoring_branches
    from experiments.hia_compiler_modules_v5_workspace.owner_selection import ROLES

    baseline, _before, original_names = v5.document()
    original = render_assembly(verify_program(baseline).as_dict()).encode()
    expected = (ROOT / ROLES["object"][0]).read_bytes()
    if original != expected or sha256(original).hexdigest() != ROLES["object"][1]:
        raise ValueError("original V5 authoring no longer reproduces the fixed source")
    source = v5.source_program()
    if source.count(OLD) != 1:
        raise ValueError("exactly one V5 cast admission predicate required")
    source = source.replace(OLD, NEW)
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
    if len(predicate_owners) != 1 or changed != [names[predicate_owners[0]]]:
        raise ValueError("cast repair changed more than operation admission: " + repr(changed))
    return source_raw, checked, {
        "schema": "hepta.audit.owner-cast-admission-repair.v1",
        "original_source_sha256": sha256(original).hexdigest(),
        "source_sha256": sha256(source_raw).hexdigest(), "source_bytes": len(source_raw),
        "changed_functions": changed, "added_cast_pair": ["u32", "u64"],
        "original_counts": v5.counts(baseline), "counts": actual, "limits": limits,
        "original_V5_sources_changed": False, "machine_emission_changed": False,
        "default_profile_changed": False, "native_calls": 0, "target_executions": 0}


def generate():
    raw, _core, report = document()
    (HERE / "object_u32_widen.hepta").write_bytes(raw)
    (HERE / "object_u32_widen.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    return report


if __name__ == "__main__":
    print(json.dumps(generate(), sort_keys=True))
