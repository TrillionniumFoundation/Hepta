"""Author an explicit bool-import frontend while preserving the original V5 source."""
from __future__ import annotations
import ast
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PROFILE = "hia.explicit-recursive-bool-frontend-v1"


def document():
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "experiments/hia_compiler_modules_v5"))
    import generate_compiler_module_v5
    import generate_compiler_module_v5_transport as v5
    from experiments.hia_compiler_owners_modular import generate_recursive_object as helper
    from experiments.hia_compiler_owners_modular.owner_partition import source_document
    from hepta.hia_agent_assembly import render_assembly
    from hepta.hia_program import verify_program
    before = v5.frontend_source_program()
    old, _before, names = v5.authored_document(before, "compiler_module_v5_frontend", v5.Builder)
    old = verify_program(old).as_dict()
    original = render_assembly(old).encode()
    retained, retained_core = source_document("frontend")
    if original != retained or old != retained_core:
        raise ValueError("original fixed V5 frontend does not reproduce exactly")
    anchor = "if mp_type(w, child(w, returns)) != 1 and mp_type(w, child(w, returns)) != 3:"
    after = helper.replace_once(before, anchor, anchor[:-1] + " and mp_type(w, child(w, returns)) != 5:")
    changed_names = [node.name for node in ast.parse(before).body if anchor in ast.get_source_segment(before, node)]
    if len(changed_names) != 1:
        raise ValueError("one original typed import admission function required")
    core, _unthreaded, after_names = v5.authored_document(after, "compiler_module_v5_frontend", v5.Builder)
    core = verify_program(core).as_dict()
    changed = [a["name"] for a, b in zip(old["functions"], core["functions"], strict=True) if a != b]
    if names != after_names or changed != [names[changed_names[0]]]:
        raise ValueError("bool import admission changed unrelated frontend functions")
    raw = render_assembly(core).encode()
    return raw, core, {
        "schema": "hepta.audit.explicit-bool-frontend-source.v1", "profile": PROFILE,
        "source_sha256": sha256(raw).hexdigest(), "source_bytes": len(raw),
        "original_frontend_source_sha256": sha256(original).hexdigest(),
        "changed_functions": {name: names[name] for name in changed_names},
        "counts": v5.counts(core), "internal_result_types": ["u64", "u32", "bool"],
        "original_JSON_decoder_and_Core_renderer_changed": False,
        "original_signature_parameter_and_effect_admission_changed": False,
        "wire_packet_version_changed": False, "original_capacities_changed": False,
        "original_V5_sources_changed": False, "default_profile_changed": False,
        "native_calls": 0, "target_executions": 0}


def generate():
    raw, _core, metadata = document()
    (HERE / "frontend_bool_ops.hepta").write_bytes(raw)
    (HERE / "frontend_bool_ops.json").write_text(json.dumps(metadata, sort_keys=True, indent=2) + "\n")
    return metadata


if __name__ == "__main__":
    print(json.dumps(generate(), sort_keys=True))
