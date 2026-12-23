"""Derive a complete recursive/bool object owner with direct HIA v9 word access.

The original owner is reproduced before extension. No target function, block,
call, resource descriptor or operation is lowered through a target helper.
The new authoring helper emits both full-width bounds checks before one native
word access; it is compiler code, not an extra frame in the compiled target.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PROFILE = "hia.explicit-recursive-bool-word64-object.v1"
SOURCE_NAME = "word64_sources/object_recursive_bool_word64.hepta"
METADATA_NAME = "word64_sources/object_recursive_bool_word64.json"
SCHEMA_STATE = (1 << 20) - 8
CHANGED = ("compile", "module_frame", "module_function", "module_instruction",
           "module_value_operation", "borrowed_store_instruction",
           "signature_resources", "resource_block", "resource_edge")


def original_source(v5, prior):
    source = prior.recursive_source(prior.complete_source(v5), v5)
    for name in ("borrowed_signature", "module_frame"):
        body = prior.definition(source, name)
        body = prior.replace_once(body, "if count > 16 or (result != 1 and result != 3):",
                                  "if count > 16 or (result != 1 and result != 3 and result != 5):")
        source = prior.set_definition(source, name, body)
    return source


def extend(source, v5, prior):
    # The internal module interface admits exactly the existing read/write/trap
    # subsets, including pure functions. Per-operation and call-site inclusion
    # checks remain in the complete original emitter; public exports still
    # require the original three-resource ABI and the full effect mask.
    for name, old, new in (
        ("module_frame", "if effects != 14:", "if (effects & 14) != effects:"),
        ("module_function", "if effects != 14 or borrowed_signature(w, fb, count, rt) != 1:",
         "if (effects & 14) != effects or borrowed_signature(w, fb, count, rt) != 1:"),
    ):
        body = prior.definition(source, name)
        source = prior.set_definition(source, name, prior.replace_once(body, old, new))
    # There is at most one readbuf formal. A block may discard it without
    # inventing an origin or changing the required mutable-capability order.
    # Absent readbuf slots keep the original all-ones marker; every later
    # argument/use must still match resource_origin exactly.
    mandatory = prior.definition(source, "signature_resources")
    mandatory = prior.replace_once(mandatory, "if t == 6 or t == 7:", "if t == 7:")
    source = prior.set_definition(source, "signature_resources", mandatory)
    for name in ("resource_block", "resource_edge"):
        body = prior.definition(source, name)
        old = "get(w, fb + 48 + formal * 8) != 6 and get(w, fb + 48 + formal * 8) != 7"
        body = prior.replace_once(body,
            "            while formal < get(w, fb + 24) and " + old + ":",
            "            while formal < get(w, fb + 24) and get(w, fb + 48 + formal * 8) != 7 and (get(w, fb + 48 + formal * 8) != 6 or t == 7):")
        body = prior.replace_once(body,
            "    while formal < get(w, fb + 24) and " + old + ":",
            "    while formal < get(w, fb + 24) and get(w, fb + 48 + formal * 8) != 7:")
        source = prior.set_definition(source, name, body)
    words = v5.base.W
    load_le, load_be = words["buffer.load.u64.le"], words["buffer.load.u64.be"]
    store_le, store_be = words["buffer.store.u64.le"], words["buffer.store.u64.be"]
    header = prior.definition(source, "compile")
    header = prior.replace_once(header, f"        expect(s, w, {words['hepta.hia.program.v8']})",
        f"""        put(w, {SCHEMA_STATE}, 8)
        if get(w, 8) == {words['hepta.hia.program.v9']}:
            put(w, {SCHEMA_STATE}, 9)
            expect(s, w, {words['hepta.hia.program.v9']})
        else:
            expect(s, w, {words['hepta.hia.program.v8']})""")
    source = prior.set_definition(source, "compile", header)
    instruction = prior.definition(source, "module_instruction")
    admission = [line for line in instruction.splitlines() if line.startswith("    if op != ")]
    if len(admission) != 1:
        raise ValueError("one original value-operation admission predicate required")
    instruction = prior.replace_once(instruction, admission[0],
        admission[0][:-1] + f" and op != {load_le} and op != {load_be}:")
    source = prior.set_definition(source, "module_instruction", instruction)
    operation = prior.definition(source, "module_value_operation")
    anchor = f"    if op == {words['buffer.load']}:"
    load = f"""    if op == {load_le} or op == {load_be}:
        if (at != 6 and at != 7) or resource_argument(w, a, at) != 1 or bt != 2 or t != 1:
            return fail(w, 29)
        require_effects(w, 10)
        if get(w, 40) != 0:
            return 0
        return module_word_memory(o, w, op, a, b, 0)
"""
    operation = prior.replace_once(operation, anchor, load + anchor)
    # The existing CMP/unsigned-SETcc sequence also applies to the normalized
    # unsigned usize/u32/u8 lanes. Match types exactly; bool remains EQ/NE only.
    operation = prior.replace_once(operation,
        f"if at != 1 and (at != 5 or (op != {words['compare.eq']} and op != {words['compare.ne']})):",
        f"if (at < 1 or at > 4) and (at != 5 or (op != {words['compare.eq']} and op != {words['compare.ne']})):")
    source = prior.set_definition(source, "module_value_operation", operation)
    store = prior.definition(source, "borrowed_store_instruction")
    store = prior.replace_once(store,
        f"    if op != {words['buffer.store']} and op != {words['buffer.fill_range']}:",
        f"    if op != {words['buffer.store']} and op != {words['buffer.fill_range']} and op != {store_le} and op != {store_be}:")
    anchor = f"    if op == {words['buffer.fill_range']}:"
    store = prior.replace_once(store, anchor, f"""    if op == {store_le} or op == {store_be}:
        if n != 3 or variable(w, value) != 1:
            return fail(w, 30)
        module_word_memory(o, w, op, a, b, value)
        expect(s, w, 10)
        return 0
""" + anchor)
    source = prior.set_definition(source, "borrowed_store_instruction", store)
    # The final word of the existing 1 MiB workspace is beyond the complete
    # module import/export tables. It is set on every parsing/emission round.
    source += f"""

def module_word_memory(o:mutbuf, w:mutbuf, op:u64, a:u64, b:u64, value:u64) -> u64:
    if get(w, {SCHEMA_STATE}) != 9:
        return fail(w, 68)
    load_var(o, w, 1, b, 0)
    load_var(o, w, 2, a, 1)
    # cmp rcx,rdx; jbe +2; ud2. Preserve all offset bits.
    emit_bytes(o, w, 0x0b0f0276d13948, 7)
    # sub rdx,rcx; cmp rdx,8; jae +2; ud2.
    emit8(o, w, 0x7308fa8348ca2948)
    emit_bytes(o, w, 0x0b0f02, 3)
    load_var(o, w, 0, a, 0)
    # Neither address formation nor memory access precedes both guards.
    emit_bytes(o, w, 0xc80148, 3)
    if op == {load_le} or op == {load_be}:
        emit_bytes(o, w, 0x008b48, 3)
        if op == {load_be}:
            emit_bytes(o, w, 0xc80f48, 3)
    else:
        load_var(o, w, 2, value, 0)
        if op == {store_be}:
            emit_bytes(o, w, 0xca0f48, 3)
        emit_bytes(o, w, 0x108948, 3)
    return 0
"""
    return source


def document():
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "experiments/hia_compiler_modules_v5"))
    import generate_compiler_module_v5 as v5
    from experiments.hia_compiler_owners_modular import generate_recursive_object as prior
    from experiments.hia_compiler_owners_modular import generate_boolean_object as baseline
    original, original_core, old_metadata = baseline.document()
    before = original_source(v5, prior)
    old_raw, old_core, old_names = prior.build(before, v5)
    if old_raw != original or old_core != original_core:
        raise ValueError("complete recursive/bool owner no longer reproduces exactly")
    if (baseline.HERE / "object_recursive_bool_ops.hepta").read_bytes() != original:
        raise ValueError("current complete recursive/bool owner source changed")
    after = extend(before, v5, prior)
    raw, core, names = prior.build(after, v5)
    if any(names[name] != value for name, value in old_names.items()):
        raise ValueError("word access extension changed an original function identity")
    original_by_name = {fn["name"]: fn for fn in original_core["functions"]}
    current_by_name = {fn["name"]: fn for fn in core["functions"]}
    changed = {name for name, fn in original_by_name.items() if current_by_name[name] != fn}
    if changed != {names[name] for name in CHANGED}:
        raise ValueError("word access extension changed an unrelated original function")
    if set(current_by_name) - set(original_by_name) != {names["module_word_memory"]}:
        raise ValueError("word access extension added or removed an unrelated function")
    counts, limits = v5.counts(core), old_metadata["limits"]
    if any(counts[key] > bound for key, bound in limits.items()):
        raise ValueError("complete word64 owner exceeds unchanged native module capacity")
    # Check the authoritative export-table allocation, not a hand-written new
    # capacity. The schema slot occupies unused bytes in the original arena.
    module_source = prior.definition(after, "module_frame")
    if "1041856" not in module_source or 1041856 + 128 * 32 > SCHEMA_STATE:
        raise ValueError("original module table layout changed")
    return raw, core, {
        "schema": "hepta.audit.explicit-recursive-bool-word64-object-source.v1",
        "profile": PROFILE, "source_sha256": sha256(raw).hexdigest(), "source_bytes": len(raw),
        "recursive_bool_owner_source_sha256": sha256(original).hexdigest(),
        "changed_functions": {name: names[name] for name in CHANGED},
        "added_function": {"module_word_memory": names["module_word_memory"]},
        "counts": counts, "limits": limits, "accepted_target_schemas": ["hepta.hia.program.v8", "hepta.hia.program.v9"],
        "word_operations_require_schema_v9": True, "schema_state_offset": SCHEMA_STATE,
        "word_operations": ["buffer.load.u64.le", "buffer.load.u64.be", "buffer.store.u64.le", "buffer.store.u64.be"],
        "complete_width_checked_before_address_and_access": True,
        "target_helpers_or_frames_added": False, "target_CFG_or_operations_changed": False,
        "resource_origin_duplicate_alias_and_exact_type_checks_retained": True,
        "internal_effects": ["read", "write", "trap"],
        "internal_effect_subsets_admitted": True,
        "operation_and_callee_effect_inclusion_checks_retained": True,
        "public_export_full_effect_mask_retained": True,
        "unsigned_comparison_types": ["u64", "usize", "u32", "u8"],
        "comparison_opcode_sequence_changed": False,
        "bool_comparison_profile_unchanged": True,
        "blocks_may_discard_the_single_readbuf": True,
        "mutable_block_resources_required_in_original_order": True,
        "discarded_readbuf_reintroduction_refused": True,
        "arbitrary_resource_phi_supported": False,
        "recursive_CALL_frame_storage_and_relocation_changed": False,
        "native_stack_page_probe_bytes": 4096, "stack_probe_implementation_changed": False,
        "public_entry_parameters": ["readbuf", "mutbuf", "mutbuf"], "public_entry_returns": ["u32"],
        "all_input_machine_refinement_proved": False, "all_input_termination_proved": False,
        "default_profile_changed": False, "native_calls": 0, "target_executions": 0}


def documents():
    raw, _core, metadata = document()
    return {SOURCE_NAME: raw, METADATA_NAME: (json.dumps(metadata, sort_keys=True, indent=2) + "\n").encode()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    values = documents()
    for name, raw in values.items():
        path = HERE / name
        if args.check:
            if path.read_bytes() != raw:
                raise ValueError("complete word64 source differs: " + name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
    print(json.dumps({"status": "WORD64_OBJECT_SOURCE_CHECKED" if args.check else "WORD64_OBJECT_SOURCE_GENERATED",
                      "files": {name: sha256(raw).hexdigest() for name, raw in values.items()}}, sort_keys=True))


if __name__ == "__main__":
    main()
