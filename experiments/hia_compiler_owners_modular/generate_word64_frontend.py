"""Derive the explicit bool/word64 JSON frontend without changing the fixed V5 sources."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STEM = "frontend_bool_word64_ops"
PROFILE = "hia.explicit-recursive-bool-word64-frontend-v1"
ORIGINAL = "193a6692827a454e1eeea004582503d36c694073ac21fa6fa286d3795c8a8e7a"


def extend(before, v5, helper):
    # Parse and serialize the effects using the original mp_effects and
    # mp_prefix. Only mp_metadata can admit the two extra v9 import shapes.
    v9 = ", ".join(map(str, v5.old_frontend.frontend.packed("hepta.hia.program.v9")))
    gate = """        if mp_effects(w, field(w, item, 128)) != 14:
            return 0"""
    return helper.replace_once(before, gate, f"""        effects = mp_effects(w, field(w, item, 128))
        if effects != 14:
            if text_is(w, field(w, core, 1), {v9}) != 1:
                return 0
            if count(w, params) != 2 or mp_type(w, child(w, returns)) != 1:
                return 0
            if effects == 10:
                if mp_type(w, child(w, params)) != 6 or mp_type(w, next_node(w, child(w, params))) != 2:
                    return 0
            else:
                if effects != 12:
                    return 0
                if mp_type(w, child(w, params)) != 7 or mp_type(w, next_node(w, child(w, params))) != 1:
                    return 0""")


def document():
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "experiments/hia_compiler_modules_v5"))
    import generate_compiler_module_v5
    import generate_compiler_module_v5_transport as v5
    from experiments.hia_compiler_owners_modular import generate_recursive_object as helper
    from experiments.hia_compiler_owners_modular import generate_boolean_frontend as baseline
    from hepta.hia_agent_assembly import render_assembly
    from hepta.hia_program import verify_program

    original, old_core, facts = baseline.document()
    if (sha256(original).hexdigest() != ORIGINAL
            or original != (HERE / "frontend_bool_ops.hepta").read_bytes()
            or facts != json.loads((HERE / "frontend_bool_ops.json").read_bytes())):
        raise ValueError("the retained bool frontend must reproduce exactly")
    plain = v5.frontend_source_program()
    anchor = "if mp_type(w, child(w, returns)) != 1 and mp_type(w, child(w, returns)) != 3:"
    before = helper.replace_once(plain, anchor, anchor[:-1] + " and mp_type(w, child(w, returns)) != 5:")
    reconstructed, _, old_names = v5.authored_document(before, "compiler_module_v5_frontend", v5.Builder)
    if verify_program(reconstructed).as_dict() != old_core:
        raise ValueError("bool frontend authoring identity changed")
    after = extend(before, v5, helper)
    authored, _, names = v5.authored_document(after, "compiler_module_v5_frontend", v5.Builder)
    core = verify_program(authored).as_dict()
    changed = [a["name"] for a, b in zip(old_core["functions"], core["functions"], strict=True) if a != b]
    if names != old_names or changed != [names["mp_metadata"]]:
        raise ValueError("narrow import admission changed an unrelated frontend function")
    counts = v5.counts(core)
    limits = {"functions": 128, "blocks": 1536, "ops": 8192, "max_block_params": 16,
              "max_function_blocks": 256, "max_function_ssa": 2048}
    if any(counts[key] > limit for key, limit in limits.items()):
        raise ValueError("frontend exceeds original V5 module capacity")
    raw = render_assembly(core).encode()
    return raw, core, {
        "schema": "hepta.audit.explicit-bool-word64-frontend-source.v1", "profile": PROFILE,
        "source_sha256": sha256(raw).hexdigest(), "source_bytes": len(raw),
        "original_frontend_source_sha256": facts["original_frontend_source_sha256"],
        "original_bool_frontend_sha256": ORIGINAL, "counts": counts, "limits": limits,
        "changed_functions": {"mp_metadata": names["mp_metadata"]},
        "internal_result_types": facts["internal_result_types"],
        "v8_import_effect_mask": 14, "v9_additional_imports": [
            {"params": ["readbuf", "usize"], "returns": ["u64"], "effects": ["read", "trap"]},
            {"params": ["mutbuf", "u64"], "returns": ["u64"], "effects": ["write", "trap"]}],
        "original_JSON_decoder_and_Core_renderer_changed": False,
        "wire_packet_version_changed": False, "original_capacities_changed": False,
        "original_V5_sources_changed": False, "default_profile_changed": False,
        "native_calls": 0, "target_executions": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    raw, _, meta = document()
    for suffix, data in ((".hepta", raw), (".json", (json.dumps(meta, indent=2, sort_keys=True) + "\n").encode())):
        path = HERE / (STEM + suffix)
        if args.check:
            if path.read_bytes() != data:
                raise ValueError("frontend content differs: " + path.name)
        else:
            path.write_bytes(data)
    print(json.dumps(meta, sort_keys=True))


if __name__ == "__main__":
    main()
