"""Explicit bool-result extension of the separately qualified recursive owner.

Only two scalar result admission predicates change. Existing bool type checks,
return and call normalization, resource origin checks, relocations, frame probes
and all original budgets remain unchanged. Source generation is not qualification.
"""
from __future__ import annotations
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
PROFILE = "hia.explicit-recursive-bool-object-v1"


def document():
    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "experiments/hia_compiler_modules_v5"))
    import generate_compiler_module_v5 as v5
    from experiments.hia_compiler_owners_modular import generate_recursive_object as prior
    original, original_core, original_metadata = prior.document()
    before = prior.recursive_source(prior.complete_source(v5), v5)
    rendered, checked, names = prior.build(before, v5)
    if rendered != original or checked != original_core or (HERE / "object_recursive_ops.hepta").read_bytes() != original:
        raise ValueError("original recursive owner no longer reproduces exactly")
    after = before
    changed_names = ("borrowed_signature", "module_frame")
    for name in changed_names:
        body = prior.definition(after, name)
        body = prior.replace_once(body, "if count > 16 or (result != 1 and result != 3):",
                                  "if count > 16 or (result != 1 and result != 3 and result != 5):")
        after = prior.set_definition(after, name, body)
    raw, core, after_names = prior.build(after, v5)
    changed = [a["name"] for a, b in zip(original_core["functions"], core["functions"], strict=True) if a != b]
    if names != after_names or set(changed) != {names[name] for name in changed_names}:
        raise ValueError("bool result extension changed unrelated complete functions")
    counts, limits = v5.counts(core), original_metadata["limits"]
    if any(counts[key] > bound for key, bound in limits.items()):
        raise ValueError("bool result extension exceeds original native capacities")
    normalizer = prior.definition(before, "normalize")
    if "t == 5" not in normalizer or prior.definition(after, "normalize") != normalizer:
        raise ValueError("existing canonical bool normalizer changed")
    return raw, core, {
        "schema": "hepta.audit.explicit-recursive-bool-object-source.v1", "profile": PROFILE,
        "source_sha256": sha256(raw).hexdigest(), "source_bytes": len(raw),
        "recursive_owner_source_sha256": sha256(original).hexdigest(),
        "changed_functions": {name: names[name] for name in changed_names},
        "counts": counts, "limits": limits,
        "internal_result_types": ["u64", "u32", "bool"],
        "public_entry_parameters": ["readbuf", "mutbuf", "mutbuf"], "public_entry_returns": ["u32"],
        "native_bool_return_and_call_normalization_changed": False,
        "existing_normalizer_source_sha256": sha256(normalizer.encode()).hexdigest(),
        "resource_origin_duplicate_alias_and_exact_type_checks_changed": False,
        "recursive_CALL_frame_storage_and_relocation_changed": False,
        "native_stack_page_probe_bytes": 4096, "stack_probe_implementation_changed": False,
        "all_input_machine_refinement_proved": False, "per_call_memory_safety_proved": False,
        "all_input_termination_proved": False, "default_profile_changed": False,
        "original_V5_sources_changed": False, "native_calls": 0, "target_executions": 0,
        "triggering_complete_consumer": {
            "source_sha256": "baa5bee200a9b642bed22e42122ce237d36d98c2f01c2a3e8878c247705054db",
            "functions": 72, "blocks": 949, "ops": 8230,
            "existing_bool_functions": ["f1", "f5", "f13", "f14", "f18", "f19", "f23", "f25"],
            "old_workspace_admission_native_calls": 0}}


def generate():
    raw, _core, metadata = document()
    (HERE / "object_recursive_bool_ops.hepta").write_bytes(raw)
    (HERE / "object_recursive_bool_ops.json").write_text(json.dumps(metadata, sort_keys=True, indent=2) + "\n")
    return metadata


if __name__ == "__main__":
    print(json.dumps(generate(), sort_keys=True))
