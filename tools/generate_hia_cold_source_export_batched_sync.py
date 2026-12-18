"""Generate an explicit HIA exporter; no default or qualification is selected."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from tools import generate_hia_cold_source_export as original
from tools import hia_cold_source_export_batched_sync as profile

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = "examples/hia_bootstrap/cold_source_export_batched_sync.hepta"
MODULE = "cold_source_export_batched_sync"

def rendered():
    source = original.source()
    current = profile.transform(source)
    prior = original.document(source, "cold_source_export")
    prior_raw = original.render_assembly(prior).encode()
    profile.require(profile.pin(prior_raw) == profile.PARENT_HIA,
                    "complete retained exporter HIA differs")
    document = original.document(current, MODULE)
    names = list(profile.functions(source))
    changed = tuple(names[i] for i, (a, b) in enumerate(
        zip(prior["functions"], document["functions"], strict=True)) if a != b)
    profile.require(changed == profile.CHANGED_FUNCTIONS,
                    "unrelated complete Core function changed")
    raw = original.render_assembly(document).encode()
    restored = original.document(profile.restore(current), "cold_source_export")
    profile.require(restored == prior and original.render_assembly(restored).encode() == prior_raw,
                    "whole original Core and assembly reconstruction differs")
    proof = {"schema": "hia.source-export-batched-sync-source.v1", "profile": profile.PROFILE,
        "original_pseudo": profile.pin(source.encode()), "current_pseudo": profile.pin(current.encode()),
        "original_hia": profile.pin(prior_raw), "current_hia": profile.pin(raw),
        "functions": len(document["functions"]),
        "blocks": sum(len(f["blocks"]) for f in document["functions"]),
        "operations": sum(len(b["ops"]) for f in document["functions"] for b in f["blocks"]),
        "changed_functions": list(changed), "full_source_inverse": True,
        "whole_original_core_reconstructed": True, "retained_exporter_changed": False,
        "sync_before_first_success_receipt_byte": True,
        "per_file_sync_retained_in_final_traversal": True,
        "partial_copy_recovery_qualified": False, "whole_cold_qualified": False,
        "native_calls": 0}
    return raw, proof

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    raw, proof = rendered()
    target = ROOT / OUTPUT
    if args.check:
        profile.require(target.read_bytes() == raw, "complete generated exporter source changed")
    else:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    print(json.dumps(proof, sort_keys=True))

if __name__ == "__main__":
    main()
