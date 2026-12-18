"""Author a separate finite-recursion owner without changing the fixed V5 profile.

General local calls retain the existing typed slot staging, relative relocation,
full-width normalization, per-page native stack probes and caller-owned result
storage. The old V5 owner still rejects non-tail self calls and mutual cycles.
This source authoring is not a native qualification or a termination proof.
"""
from __future__ import annotations

import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PROFILE = "hia.explicit-recursive-object-v1"


def replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError("exact recursive extension anchor changed: " + before[:80])
    return source.replace(before, after, 1)


def definition(source, name):
    nodes = {node.name: node for node in ast.parse(source).body}
    return ast.get_source_segment(source, nodes[name])


def set_definition(source, name, value):
    return replace_once(source, definition(source, name), value.strip())


def complete_source(v5):
    # Independently reproduce the already qualified complete-owner extension
    # before adding recursion. Its rendered bytes must equal the checked-in HIA.
    from experiments.hia_compiler_owners_modular import generate_object as complete
    source = replace_once(complete.fixed_source_program(v5), complete.OLD, complete.NEW)
    instruction = definition(source, "module_instruction")
    admission = [line for line in instruction.splitlines() if line.startswith("    if op != ")]
    if len(admission) != 1:
        raise ValueError("one original operation admission predicate required")
    div_op, rem_op = v5.base.W["int.div.checked"], v5.base.W["int.rem.checked"]
    source = set_definition(source, "module_instruction", replace_once(instruction, admission[0],
        admission[0][:-1] + f" and op != {div_op} and op != {rem_op}:"))
    operations = definition(source, "module_value_operation")
    anchor = f"    if op == {v5.base.W['select']}:"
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
    return set_definition(source, "module_value_operation",
                          replace_once(operations, anchor, checked + anchor))


def recursive_source(source, v5):
    instruction = definition(source, "module_instruction")
    instruction = replace_once(instruction, """                if x == get(w, 72):
                    put(w, 256, v + 1)
                else:
                    if get(w, 48) == 0:
                        store(w, 858368 + get(w, 72) * 128 + x, 1)""", """                if get(w, 48) == 0:
                    store(w, 858368 + get(w, 72) * 128 + x, 1)""")
    instruction = replace_once(instruction, """                    if x == get(w, 72) and (at == 6 or at == 7):
                        if resource_origin(w, av, at) != i + 1:
                            return fail(w, 29)
""", "")
    before = """                if x == get(w, 72):
                    # All scalar and two-word resource arguments have been
                    # staged before any original entry slot is overwritten.
                    # Keep the same stack frame and original result pointer.
                    i = 0
                    while i < n:
                        mem(o, w, 139, 0, 5, 0 - frame(w) + i * 16)
                        store_var(o, w, i, 0)
                        at = get(w, fb + 48 + i * 8)
                        if at == 6 or at == 7:
                            mem(o, w, 139, 0, 5, 0 - frame(w) + i * 16 + 8)
                            store_var(o, w, i, 1)
                        i = i + 1
                    emit(o, w, 233)
                    relocation(o, w, 2, get(w, fb + 8))
                else:
                    mem(o, w, 141, 7, 5, 0 - frame(w))
                    mem(o, w, 141, 6, 5, 0 - frame(w) + 512)
                    emit(o, w, 232)
                    relocation(o, w, 1, x)
                    mem(o, w, 139, 0, 5, 0 - frame(w) + 512)
                    normalize(o, w, t)"""
    after = """                # Every argument is staged in the current frame before CALL.
                # The callee has its own probed frame and preserves the caller's
                # SSA locals, resource descriptors and result pointer.
                mem(o, w, 141, 7, 5, 0 - frame(w))
                mem(o, w, 141, 6, 5, 0 - frame(w) + 512)
                emit(o, w, 232)
                relocation(o, w, 1, x)
                mem(o, w, 139, 0, 5, 0 - frame(w) + 512)
                normalize(o, w, t)"""
    instruction = replace_once(instruction, before, after)
    instruction = replace_once(instruction, """    if get(w, 256) == 0:
        store_var(o, w, v, 0)
    expect(s, w, 10)
    if get(w, 256) != 0 and get(w, 8) != """ + str(v5.base.W["ret"]) + """:
        return fail(w, 59)""", """    store_var(o, w, v, 0)
    expect(s, w, 10)""")
    source = set_definition(source, "module_instruction", instruction)
    block = definition(source, "cfg_block")
    block = replace_once(block, """        if get(w, 256) != 0 and get(w, 256) != v + 1:
            return fail(w, 59)
""", "")
    block = replace_once(block, """        if get(w, 256) == 0:
            load_var(o, w, 0, v, 0)
            normalize(o, w, get(w, fb + 32))
            mem(o, w, 139, 6, 5, 18446744073709551608)
            mem(o, w, 137, 0, 6, 0)
            emit(o, w, 201)
            emit(o, w, 195)""", """        load_var(o, w, 0, v, 0)
        normalize(o, w, get(w, fb + 32))
        mem(o, w, 139, 6, 5, 18446744073709551608)
        mem(o, w, 137, 0, 6, 0)
        emit(o, w, 201)
        emit(o, w, 195)""")
    source = set_definition(source, "cfg_block", block)
    # Every edge is still checked, including imported and already visited rows.
    # Cycle admission is explicit in this new owner. Termination and available
    # native stack are not inferred from this graph. Full Core admission,
    # original frame probes and the external bounded process owner are retained.
    source = set_definition(source, "check_calls", """def check_calls(w:mutbuf) -> u64:
    n = get(w, 64)
    if n == 0 or n > 128:
        return fail(w, 55)
    f = 0
    target = 0
    edge = 0
    while f < n:
        target = 0
        while target < 128:
            edge = byte(w, 858368 + f * 128 + target)
            if edge > 1:
                return fail(w, 55)
            if edge != 0 and target >= n:
                return fail(w, 55)
            target = target + 1
        put(w, 874752 + f * 8, 1)
        f = f + 1
    return 0""")
    return source


def build(source, v5):
    from tools.hia_authoring_cfg import thread_authoring_branches
    from hepta.hia_program import verify_program
    from hepta.hia_agent_assembly import render_assembly
    nodes = ast.parse(source).body
    base = v5.base
    names = base._source_function_names(nodes)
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
        "schema": "hepta.hia.program.v8", "module": "compiler_module_object_v5", "functions": functions}))
    checked = verify_program(core).as_dict()
    return render_assembly(checked).encode(), checked, names


def document():
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "experiments/hia_compiler_modules_v5"))
    import generate_compiler_module_v5 as v5
    from experiments.hia_compiler_owners_modular.generate_object import document as original_document
    original, original_core, original_report = original_document()
    before = complete_source(v5)
    raw_before, core_before, names = build(before, v5)
    if raw_before != original or core_before != original_core or (HERE / "object_complete_ops.hepta").read_bytes() != original:
        raise ValueError("complete-owner baseline no longer reproduces exactly")
    after = recursive_source(before, v5)
    raw, core, after_names = build(after, v5)
    if names != after_names:
        raise ValueError("recursive extension changed function identities")
    changed = [left["name"] for left, right in zip(core_before["functions"], core["functions"], strict=True)
               if left != right]
    changed_names = ("cfg_block", "module_instruction", "check_calls")
    if set(changed) != {names[name] for name in changed_names}:
        raise ValueError("recursive extension changed unrelated function bodies: " + repr(changed))
    limits = original_report["limits"]
    actual = v5.counts(core)
    if any(actual[key] > value for key, value in limits.items()):
        raise ValueError("recursive extension exceeds unchanged module capacities")
    return raw, core, {
        "schema": "hepta.audit.explicit-recursive-object-source.v1", "profile": PROFILE,
        "source_sha256": sha256(raw).hexdigest(), "source_bytes": len(raw),
        "complete_owner_source_sha256": sha256(original).hexdigest(),
        "changed_functions": {name: names[name] for name in changed_names},
        "counts": actual, "limits": limits, "all_callee_edges_range_checked": True,
        "self_and_mutual_cycles_admitted": True, "strict_tail_self_specialization_removed": True,
        "native_CALL_and_per_frame_SSA_storage_retained": True,
        "resource_origin_and_duplicate_alias_admission_retained": True,
        "native_stack_page_probe_bytes": 4096, "stack_probe_implementation_changed": False,
        "per_call_memory_safety_proved": False, "all_input_termination_proved": False,
        "original_V5_sources_changed": False, "default_profile_changed": False,
        "native_calls": 0, "target_executions": 0,
        "triggering_real_consumer_refusal": {
            "consumer": "complete_sdk_request", "source_sha256": "0b5d0c5ab127b13f7a61ab7abb4ae0d9af90070df64520608fcc715a87c56ea6",
            "report_sha256": "575400c78fccc0128d9157aef57c9e2023363e2798e889974d441ebfb57247a6",
            "native_sequence": 4, "packet_bytes": 73734,
            "packet_sha256": "4d21ecf6f6434b64bf283996f17fbedb1ba94caec194b2f92f5b41a0ab90e489",
            "core_u32": 4294967295, "scratch_error_offset": 40, "scratch_error": 59,
            "function_ordinal": 8, "packet_cursor": 16903, "unused_output_unchanged": True}}


def generate():
    raw, _core, metadata = document()
    (HERE / "object_recursive_ops.hepta").write_bytes(raw)
    (HERE / "object_recursive_ops.json").write_text(json.dumps(metadata, sort_keys=True, indent=2) + "\n")
    return metadata


if __name__ == "__main__":
    print(json.dumps(generate(), sort_keys=True))
