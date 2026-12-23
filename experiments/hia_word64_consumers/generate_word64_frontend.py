"""Author the explicit word64 import-effect frontend; old V5/bool bytes stay fixed.

This owner encodes the eight existing read/write/trap subsets verbatim. It does
not admit function bodies, relax resource signatures, or authorize a call.
The complete word64 object still checks each operation and callee effect.
"""
from __future__ import annotations
import argparse
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PROFILE = "hia.explicit-word64-import-effects-frontend.v1"
SOURCE_NAME = "word64_sources/frontend_import_effects.hepta"
METADATA_NAME = "word64_sources/frontend_import_effects.json"
EFFECT_MASKS = (0, 2, 4, 6, 8, 10, 12, 14)


def documents():
    raw, _core, metadata = document()
    return {SOURCE_NAME: raw, METADATA_NAME: (json.dumps(metadata, sort_keys=True, indent=2) + "\n").encode()}


def document():
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "experiments/hia_compiler_modules_v5"))
    import generate_compiler_module_v5
    import generate_compiler_module_v5_transport as v5
    from experiments.hia_compiler_owners_modular import generate_boolean_frontend as baseline
    from experiments.hia_compiler_owners_modular import generate_recursive_object as helper
    from hepta.hia_agent_assembly import render_assembly
    from hepta.hia_program import verify_program

    original, original_core, old_metadata = baseline.document()
    source = v5.frontend_source_program()
    anchor = "if mp_type(w, child(w, returns)) != 1 and mp_type(w, child(w, returns)) != 3:"
    source = helper.replace_once(source, anchor, anchor[:-1] + " and mp_type(w, child(w, returns)) != 5:")
    before, _unthreaded, names = v5.authored_document(source, "compiler_module_v5_frontend", v5.Builder)
    before = verify_program(before).as_dict()
    if (before != original_core or render_assembly(before).encode() != original
            or (baseline.HERE / "frontend_bool_ops.hepta").read_bytes() != original
            or json.loads((baseline.HERE / "frontend_bool_ops.json").read_bytes()) != old_metadata):
        raise ValueError("complete original bool frontend must reproduce unchanged")
    parsed = ast.parse(source)
    metadata_node = next(node for node in parsed.body if node.name == "mp_metadata")
    guards = [node for node in ast.walk(metadata_node) if isinstance(node, ast.If)
        and isinstance(node.test, ast.Compare) and len(node.test.ops) == 1
        and isinstance(node.test.ops[0], ast.NotEq)
        and isinstance(node.test.left, ast.Call) and isinstance(node.test.left.func, ast.Name)
        and node.test.left.func.id == "mp_effects"
        and len(node.test.comparators) == 1
        and isinstance(node.test.comparators[0], ast.Constant) and node.test.comparators[0].value == 14]
    if len(guards) != 1:
        raise ValueError("one original exact-mask import guard required")
    # mp_effects remains identical: 16 means non-array, too many members,
    # unknown label or duplicate label. Valid returns are exactly EFFECT_MASKS.
    guards[0].test.ops = [ast.Eq()]
    guards[0].test.comparators = [ast.Constant(16)]
    after_source = ast.unparse(ast.fix_missing_locations(parsed)) + "\n"
    after, _unthreaded, after_names = v5.authored_document(
        after_source, "compiler_module_v5_frontend", v5.Builder)
    after = verify_program(after).as_dict()
    changed = [old["name"] for old, new in zip(before["functions"], after["functions"], strict=True) if old != new]
    if names != after_names or changed != [names["mp_metadata"]]:
        raise ValueError("import-effect frontend changed an unrelated full function")
    limits = {"functions": 128, "blocks": 1536, "ops": 8192,
        "max_function_blocks": 256, "max_block_params": 16, "max_function_ssa": 2048}
    counts = v5.counts(after)
    if any(counts[key] > value for key, value in limits.items()):
        raise ValueError("import-effect frontend exceeds unchanged capacities")
    raw = render_assembly(after).encode()
    return raw, after, {
        "schema": "hepta.audit.word64-import-effects-frontend-source.v1",
        "profile": PROFILE, "source_sha256": sha256(raw).hexdigest(), "source_bytes": len(raw),
        "original_bool_source_sha256": sha256(original).hexdigest(),
        "changed_functions": {"mp_metadata": names["mp_metadata"]},
        "accepted_import_effect_masks": list(EFFECT_MASKS),
        "unknown_and_duplicate_effects_refused": True,
        "original_effect_decoder_changed": False,
        "original_signature_parameter_and_return_admission_changed": False,
        "original_JSON_decoder_and_Core_renderer_changed": False,
        "wire_packet_version_changed": False, "encoded_import_effects_preserved": True,
        "original_V5_and_bool_sources_changed": False, "default_profile_changed": False,
        "object_operation_and_callee_admission_changed": False,
        "public_resource_ABI_changed": False, "counts": counts, "limits": limits,
        "native_calls": 0, "target_executions": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    values = documents()
    for name, raw in values.items():
        path = HERE / name
        if args.check:
            if path.read_bytes() != raw:
                raise ValueError("complete word64 import-effect source differs: " + name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
    print(json.dumps({"status": "WORD64_FRONTEND_SOURCE_CHECKED" if args.check else "WORD64_FRONTEND_SOURCE_GENERATED",
        "files": {name: sha256(raw).hexdigest() for name, raw in values.items()}}, sort_keys=True))


if __name__ == "__main__":
    main()
