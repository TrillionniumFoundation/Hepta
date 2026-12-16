"""Validate the complete certificate-extended selected export before projection.

The complete production text and five-field map are evidence inputs.  This
adapter reconstructs their exact extension from the pinned proof sources; it
does not execute Lean or assert the retained fixed-specification theorem.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from tools import hia_selected_certificate as certificate
from tools import hia_selected_named_binding as named

SCHEMA = "hepta.hia.selected-complete-export-adapter.v1"
FORMAT = "certificate-extended-selected-export-v1"
REGISTER_FIELDS = ("function", "input_registers", "instructions", "result_register")
CERTIFICATE_FIELDS = (
    "schema", "preparation_only", "data_sha256", "original_export_sha256",
    "combined_lean_sha256", "proof_sources", "certificate_theorems",
    "generic_theorem", "python_exporter_refinement_proved",
    "llvm_or_native_refinement_proved",
)
SOURCE_FILES = (
    "tools/hia_selected_certificate.py",
    "tools/hia_selected_complete_export.py",
    "docs/audit/components/selected_ssa_reflection_v1/HiaSelectedSsaReflection.lean",
    "docs/audit/components/selected_ssa_certificate_soundness_v1/HiaSsaCertificateSoundness.lean",
)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def imported_sources(root):
    """Check normal source origins; this is not executed-code attestation."""
    root = Path(root)
    for module, relative in (
        (certificate, "tools/hia_selected_certificate.py"),
        (named, "tools/hia_selected_named_binding.py"),
    ):
        named.require(Path(module.__file__).resolve() == root / relative,
                      "complete-export dependency source path differs")


def adapt(root, raw, generated, mapping, model):
    """Return only the checked original declaration/map, with a data receipt.

    Four-field historical exports are intentionally not an alternative input
    format.  The old grammar is used only after the entire current five-field
    export has passed deterministic reconstruction.  Wrong map positions are
    never repaired.  No Lean process or fixed-specification gate runs here.
    """
    document, _ = named.decode_projection(raw)
    named.require(type(generated) is str and
                  0 < len(generated.encode("utf-8")) <= named.MAX_INPUT,
                  "complete production export extent/type differs")
    named.fields(mapping, REGISTER_FIELDS + ("ssa_certificate",),
                 "complete production mapping")
    named.fields(mapping["ssa_certificate"], CERTIFICATE_FIELDS,
                 "complete selected-certificate metadata")
    original_map = {key: deepcopy(mapping[key]) for key in REGISTER_FIELDS}
    prefix = model + "\nnamespace HiaSelectedCore\n"
    named.require(generated.startswith(prefix),
                  "complete production export model prefix differs")
    boundary = generated.find(named.ORIGINAL_SUFFIX, len(prefix))
    named.require(boundary >= len(prefix), "complete original export boundary is absent")
    original = generated[:boundary + len(named.ORIGINAL_SUFFIX)]
    declaration, target = named.extract_actual_target(original, model)

    # The unchanged helper re-reads all four exact proof-source sizes/hashes.
    # Full equality checks every appended model, theorem, print and metadata
    # field; a matching prefix/hash alone does not authorize ignored tail text.
    expected_text, expected_map = certificate.extend_export(
        Path(root), document, original, original_map)
    named.require(generated == expected_text,
                  "complete certificate extension differs from pinned reconstruction")
    named.require(canonical(mapping) == canonical(expected_map),
                  "complete selected-certificate metadata differs from reconstruction")
    named.compare_production_mapping(document, original_map, target)
    receipt = {
        "schema": SCHEMA, "format": FORMAT,
        "complete_generated_text": pin(generated.encode("utf-8")),
        "complete_mapping_canonical_json": pin(canonical(mapping).encode("utf-8")),
        "original_export": pin(original.encode("utf-8")),
        "register_declaration": pin(declaration.encode("utf-8")),
        "register_mapping_canonical_json": pin(canonical(original_map).encode("utf-8")),
        "proof_sources": deepcopy(expected_map["ssa_certificate"]["proof_sources"]),
        "complete_extension_and_metadata_reconstructed": True,
        "fixed_specification_kernel_checked": False,
        "certificate_kernel_checked": False,
        "python_exporter_refinement_proved": False,
        "receipt_authorizes_execution": False,
    }
    return declaration, target, original_map, receipt
