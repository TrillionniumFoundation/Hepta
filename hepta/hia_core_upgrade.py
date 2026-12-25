"""Explicit, reverified adapters for the historical HIA wire formats.

The old primitive bulk-v2 and nominal-v2 producers shared a wire spelling.
Neither a version label nor a receipt authenticates a producer. The caller
must select one adapter; its entire source grammar, operations and resource
flow are checked before conversion, then the selected primitive result is
checked. The legacy nominal import retains its v6 target; explicit primitive
upgrades to v6/v7 retain the operational payload and reverify both versions.
No adapter accepts HSIR, raw Resource IR, or unverified external evidence.
"""
from __future__ import annotations

from hashlib import sha256

from .hia_program import (
    HIAProgramRejected, SCHEMA, SCHEMA_V2, SCHEMA_V3, SCHEMA_V4,
    SCHEMA_V5, SCHEMA_V6, VerifiedProgram, _decode, _keys, verify_program,
)
from .hia_schema import (
    COMPOSITE_SCHEMA, LEGACY_COMPOSITE_PROFILE, LEGACY_COMPOSITE_SCHEMA,
    PROFILE_V2, profile_for_schema,
)


_SAFE_UPGRADE_SOURCES = frozenset({SCHEMA, SCHEMA_V3, SCHEMA_V4, SCHEMA_V5, SCHEMA_V6})


def upgrade_core_to_v6(document: object, *, legacy_profile: str | None = None
                       ) -> tuple[VerifiedProgram, dict]:
    """Map only identical, reverified operational SSA to canonical v6.

    The program is standalone and source-free: no SHA, author string, or
    self-asserted validation field is evidence of producer identity or safety.
    A primitive legacy-v2 caller must select PROFILE_V2 explicitly. A nominal
    legacy-v2 document instead requires import_legacy_composite_v2. Selecting
    the profile never skips verification or enables a newer instruction.
    """
    source = verify_program(document)
    old = source.as_dict()
    schema = old["schema"]
    if legacy_profile is not None and (schema != SCHEMA_V2 or legacy_profile != PROFILE_V2):
        raise HIAProgramRejected("legacy profile does not match this adapter/source",
                                 "E_HIA_VERSION_COLLISION")
    if schema == SCHEMA_V2 and legacy_profile != PROFILE_V2:
        raise HIAProgramRejected(
            "v2 has incompatible historical producer semantics; explicit adapter required",
            "E_HIA_VERSION_COLLISION",
        )
    if schema not in _SAFE_UPGRADE_SOURCES and schema != SCHEMA_V2:
        raise HIAProgramRejected("not an admitted HIA Core family", "E_HIA_UPGRADE")
    if schema == SCHEMA_V6:
        upgraded = source
    else:
        equivalent = dict(old)
        equivalent["schema"] = SCHEMA_V6
        upgraded = verify_program(equivalent)
    after = upgraded.as_dict()
    expected = dict(old)
    expected["schema"] = SCHEMA_V6
    if after != expected:
        raise HIAProgramRejected("upgrade changed operations/CFG/effects", "E_HIA_UPGRADE")
    report = {
        "schema": "hepta.hia.core-upgrade.v1", "ok": True,
        "source_schema": schema, "target_schema": SCHEMA_V6,
        "source_input_schema": source.normalization_report["input_schema"],
        "source_input_sha256": source.input_sha256,
        "source_profile": profile_for_schema(schema),
        "target_profile": profile_for_schema(SCHEMA_V6),
        "selected_legacy_profile": legacy_profile,
        "source_program_sha256": source.sha256,
        "target_program_sha256": upgraded.sha256,
        "source_functions": len(old["functions"]),
        "claims": {
            "source_hia_program_reverified": True,
            "target_hia_program_reverified": True,
            "operational_payload_unchanged_excluding_schema": True,
            "legacy_v2_wire_ambiguity_resolved": schema == SCHEMA_V2 and legacy_profile == PROFILE_V2,
            "producer_source_authenticated": False,
            "source_to_core_refinement_proved": False,
            "llvm_backend_refinement_proved": False,
            "whole_language_soundness_proved": False,
        },
    }
    return upgraded, report


def upgrade_core_to_v7(document: object, *, legacy_profile: str | None = None
                       ) -> tuple[VerifiedProgram, dict]:
    """Explicitly reverify an unchanged primitive program under the v7 grammar.

    Old programs cannot acquire chain types/opcodes before this conversion:
    source verification happens first.  The v6 adapter remains version-fixed.
    A canonical Core conversion does not rewrite the original nominal source.
    """
    from .hia_schema import SCHEMA_V7
    source = verify_program(document)
    old = source.as_dict()
    if old["schema"] == SCHEMA_V7:
        if legacy_profile is not None:
            raise HIAProgramRejected("legacy profile does not match v7", "E_HIA_VERSION_COLLISION")
        upgraded = source
    else:
        # Preserve the existing explicit selection rule for ambiguous old v2.
        upgrade_core_to_v6(source, legacy_profile=legacy_profile)
        equivalent = dict(old)
        equivalent["schema"] = SCHEMA_V7
        upgraded = verify_program(equivalent)
    expected = dict(old)
    expected["schema"] = SCHEMA_V7
    if upgraded.as_dict() != expected:
        raise HIAProgramRejected("upgrade changed operational payload", "E_HIA_UPGRADE")
    return upgraded, {
        "schema": "hepta.hia.core-upgrade.v2", "ok": True,
        "source_schema": old["schema"], "target_schema": SCHEMA_V7,
        "source_profile": profile_for_schema(old["schema"]),
        "target_profile": profile_for_schema(SCHEMA_V7),
        "source_input_schema": source.normalization_report["input_schema"],
        "source_input_sha256": source.input_sha256,
        "source_program_sha256": source.sha256, "target_program_sha256": upgraded.sha256,
        "selected_legacy_profile": legacy_profile,
        "claims": {"source_hia_program_reverified": True, "target_hia_program_reverified": True,
                   "operational_payload_unchanged_excluding_schema": True,
                   "original_nominal_source_rewritten": False,
                   "source_to_core_refinement_proved": False,
                   "llvm_backend_refinement_proved": False,
                   "whole_language_soundness_proved": False},
    }


def import_legacy_composite_v2(document: object) -> tuple[VerifiedProgram, dict]:
    """Explicitly import the historical finite nominal profile into composite v1.

    Old nominal programs had only primitive-v1 memory operations after
    expansion. Rechecking that old output first is essential: merely changing
    the wire name would silently let a legacy document gain v6 operations.
    The returned object retains the new unambiguous structured input and is
    re-elaborated/rechecked by all existing consumers. The legacy source hash
    in the report records provenance; it grants no execution authority.
    """
    from .hia_program_composite import elaborate_program

    source, source_bytes = _decode(document)
    _keys(source, {"schema", "module", "types", "functions"}, "legacy nominal program")
    if source["schema"] != LEGACY_COMPOSITE_SCHEMA:
        raise HIAProgramRejected("explicit nominal-v2 adapter requires nominal-v2 input",
                                 "E_HIA_VERSION_COLLISION")
    renamed = dict(source)
    renamed["schema"] = COMPOSITE_SCHEMA
    old_payload = elaborate_program(renamed, legacy=True)
    old_payload["schema"] = SCHEMA
    old_core = verify_program(old_payload)
    imported = verify_program(renamed)
    expected = old_core.as_dict()
    expected["schema"] = SCHEMA_V6
    if imported.as_dict() != expected:
        raise HIAProgramRejected("nominal adapter changed primitive operations/CFG/effects",
                                 "E_HIA_UPGRADE")
    return imported, {
        "schema": "hepta.hia.legacy-composite-import.v1", "ok": True,
        "source_schema": LEGACY_COMPOSITE_SCHEMA,
        "source_profile": LEGACY_COMPOSITE_PROFILE,
        "source_input_sha256": sha256(source_bytes).hexdigest(),
        "source_primitive_schema": SCHEMA,
        "source_primitive_sha256": old_core.sha256,
        "target_schema": COMPOSITE_SCHEMA,
        "target_input_sha256": imported.input_sha256,
        "target_core_schema": SCHEMA_V6,
        "target_core_sha256": imported.sha256,
        "claims": {
            "explicit_nominal_profile_selected": True,
            "legacy_v1_instruction_set_reverified": True,
            "nominal_resource_flow_reverified": True,
            "target_v6_core_reverified": True,
            "primitive_payload_unchanged_excluding_schema": True,
            "producer_source_authenticated": False,
            "whole_language_soundness_proved": False,
            "backend_refinement_proved": False,
        },
    }


def _migration_implementations():
    """The closed adapter/target table used by discovery and every new entry."""
    from .hia_schema import SCHEMA_V7
    common = sorted(_SAFE_UPGRADE_SOURCES | {SCHEMA_V2})
    return (
        (upgrade_core_to_v6, SCHEMA_V6, common, [None, PROFILE_V2]),
        (upgrade_core_to_v7, SCHEMA_V7, sorted(set(common) | {SCHEMA_V7}), [None, PROFILE_V2]),
        (import_legacy_composite_v2, SCHEMA_V6, [SCHEMA], [None]),
    )


def migration_declaration() -> dict:
    """Detached availability, grammar and relation metadata; never a receipt."""
    rows = []
    for function, target, sources, profiles in _migration_implementations():
        nominal = function is import_legacy_composite_v2
        rows.append({
            "adapter": function.__name__,
            "target_core_schema": target,
            "target_core_profile": profile_for_schema(target),
            "source_core_schemas": list(sources),
            "source_input": (
                "explicit historical nominal-v2; its original primitive-v1 expansion is reverified"
                if nominal else
                "verified primitive input or unambiguous current composite input whose canonical Core is in source_core_schemas"
            ),
            "legacy_profiles": list(profiles),
            "ambiguous_primitive_v2_requires": None if nominal else PROFILE_V2,
            "adapter_source_profile": LEGACY_COMPOSITE_PROFILE if nominal else None,
            "adapter_relation": (
                "primitive_payload_unchanged_excluding_schema" if nominal
                else "operational_payload_unchanged_excluding_schema"
            ),
            "source_mapping": {
                "supported": not nominal,
                "source_format": "direct primitive Core JSON in original UTF-8 bytes",
                "nominal_expansion_origins_supported": False,
            },
            "behavior_equivalence_proved": False,
        })
    return {
        "schema": "hepta.hia.explicit-migration-declaration.v1",
        "adapters": rows,
        "selection": {
            "adapter_required": True, "target_core_schema_required": True,
            "legacy_profile_default": None, "implicit_adapter_selection": False,
            "input_digest": "SHA256 of submitted UTF-8 bytes, or detached canonical JSON for object inputs",
            "adapter_input_digest": "the original adapter receipt retains its separate normalized input digest",
        },
        "source_mapping": {
            "option": "source_map", "default": False, "input_schema": {"type": "boolean"},
            "map_schema": "hepta.hia.migration-source-map.v1",
            "index_schema": "hepta.hia.migration-source-map-index.v1",
            "source_and_target_position_arenas": "independently bound original UTF-8 and canonical Core JSON",
            "schema_token_origin": "explicit adapter target; not an unchanged source token",
            "scope": "existing primitive structural locations with identical subtrees excluding the schema",
            "full_json_token_coverage": False, "mapping_grants_admission": False,
            "original_wire_required": True, "nominal_expansion_origins_supported": False,
        },
        "entrypoints": {
            "sdk": {"supported": True, "function": "hepta.hia_core_api.migrate_core",
                    "implementation": "hosted-reference"},
            "cli": {"supported": True, "action": "migrate",
                    "command": ["hia", "migrate", "INPUT", "--adapter", "ADAPTER",
                                "--target-core-schema", "SCHEMA"],
                    "help_command": ["hia", "migrate", "--help"],
                    "optional_arguments": ["--legacy-profile", "--output", "--source-map"],
                    "implementation": "hosted-reference"},
            "mcp": {"supported": True, "tool": "hia_candidate", "change_kind": "migrate",
                    "implementation": "hosted-reference",
                    "operator_selected_native_or_producer_modes_supported": False},
            "native_cli": {"supported": False, "fallback": False,
                           "original_action_grammar_unchanged": True},
        },
        "guarantees": {
            "source_and_target_reverified": True,
            "relation": "the selected original adapter's retained receipt, checked independently of target admission",
            "behavior_relation": "not_performed",
            "schema_header_relabel_is_migration": False,
            "context_supplies_overflow_effects_ownership_or_release": False,
            "original_nominal_input_rewritten": False,
            "registry_grants_admission": False, "registry_grants_execution": False,
        },
        "unsupported": [
            "automatic adapter inference for the historical v2 collision",
            "upgrades to Core v8/v9 or arbitrary target versions",
            "native CLI migration and selected native/producer Worker migration",
            "machine-code, backend or whole-language equivalence from target admission",
            "exact migration origins for nominal expansion or object-only inputs without original wire",
        ],
        "self_hosting_remaining": {
            "responsibility": "explicit migration dispatch, original adapters and result publication",
            "owner": "hosted Python",
            "native_migration_implemented": False,
            "native_migration_qualified": False,
        },
    }


def migration_change_schemas(artifact_schema: dict) -> list[dict]:
    """Project the same closed selections into the existing candidate tool."""
    from copy import deepcopy
    schemas = []
    for row in migration_declaration()["adapters"]:
        profiles = [value for value in row["legacy_profiles"] if value is not None]
        legacy = ({"anyOf": [{"type": "string", "enum": profiles}, {"type": "null"}]}
                  if profiles else {"type": "null"})
        schemas.append({
            "type": "object",
            "properties": {
                "kind": {"const": "migrate"},
                "adapter": {"const": row["adapter"]},
                "source": deepcopy(artifact_schema),
                "target_core_schema": {"const": row["target_core_schema"]},
                "legacy_profile": legacy,
                "source_map": deepcopy(migration_declaration()["source_mapping"]["input_schema"]),
            },
            "required": ["kind", "adapter", "source", "target_core_schema"],
            "additionalProperties": False,
        })
    return schemas


def select_migration(*, adapter, target_core_schema, legacy_profile=None) -> dict:
    """Validate explicit selectors before parsing, publishing or executing input."""
    if type(adapter) is not str or type(target_core_schema) is not str:
        raise HIAProgramRejected("explicit migration adapter and target are required",
                                 "E_HIA_MIGRATION_SELECTION")
    rows = [row for row in migration_declaration()["adapters"] if row["adapter"] == adapter]
    if len(rows) != 1 or rows[0]["target_core_schema"] != target_core_schema:
        raise HIAProgramRejected("unsupported migration adapter/target pair",
                                 "E_HIA_MIGRATION_SELECTION")
    if (legacy_profile is not None and type(legacy_profile) is not str
            or legacy_profile not in rows[0]["legacy_profiles"]):
        raise HIAProgramRejected("legacy profile does not match the selected adapter",
                                 "E_HIA_VERSION_COLLISION")
    return rows[0]


def require_hosted_migration() -> None:
    """An unsupported selected owner is a refusal, never a hosted fallback."""
    from .hia_scalar_call_execution_scope import (
        require_reference_selection, selected_scalar_call_execution,
    )
    from .hia_macos_scalar_scope import selected_macos_scalar_execution
    try:
        require_reference_selection()
        if selected_scalar_call_execution() is not None or selected_macos_scalar_execution() is not None:
            raise ValueError("an execution owner is already selected")
    except ValueError as error:
        raise HIAProgramRejected("migration requires the explicit hosted reference entry",
                                 "E_HIA_MIGRATION_PROFILE") from error


def _migration_input_bytes(document: object) -> tuple[bytes, str]:
    """Freeze one bounded input before the original adapter sees it."""
    from .hia_program import MAX_BYTES, _bounded_input_utf8_bytes
    if type(document) is bytes:
        if len(document) > MAX_BYTES:
            raise HIAProgramRejected("program exceeds byte budget", "E_HIA_LIMIT")
        return document, "submitted-utf8"
    if type(document) is str:
        try:
            _bounded_input_utf8_bytes(document)
            return document.encode("utf-8"), "submitted-utf8"
        except UnicodeError as error:
            raise HIAProgramRejected("invalid/deep UTF-8 JSON", "E_HIA_FORMAT") from error
    # A mutable object has no submitted wire. Capture the original verifier's
    # bounded detached canonical representation exactly once and pass those
    # same immutable bytes to the unchanged adapter.
    _, raw = _decode(document)
    return raw, "detached-canonical-json"


def migrate_program(document: object, *, adapter, target_core_schema,
                    legacy_profile=None, source_map=False,
                    source_name="<memory>") -> tuple[VerifiedProgram, dict]:
    """Dispatch an original adapter; optionally map only unchanged primitive locations."""
    selected = select_migration(adapter=adapter, target_core_schema=target_core_schema,
                                legacy_profile=legacy_profile)
    require_hosted_migration()
    if type(source_map) is not bool:
        raise HIAProgramRejected("source_map must be an explicit boolean",
                                 "E_HIA_MIGRATION_SELECTION")
    raw, representation = _migration_input_bytes(document)
    if source_map and (representation != "submitted-utf8"
                       or not selected["source_mapping"]["supported"]):
        raise HIAProgramRejected("exact migration spans require original primitive JSON bytes",
                                 "E_HIA_MIGRATION_MAP_UNSUPPORTED")
    function = next(function for function, _, _, _ in _migration_implementations()
                    if function.__name__ == adapter)
    if function is import_legacy_composite_v2:
        program, receipt = function(raw)
        source_core_schema = receipt["source_primitive_schema"]
        source_core_sha256 = receipt["source_primitive_sha256"]
    else:
        program, receipt = function(raw, legacy_profile=legacy_profile)
        source_core_schema = receipt["source_schema"]
        source_core_sha256 = receipt["source_program_sha256"]
    if program.as_dict()["schema"] != target_core_schema:
        raise HIAProgramRejected("adapter result differs from the explicit target",
                                 "E_HIA_MIGRATION_SELECTION")
    report = {
        "schema": "hepta.hia.explicit-migration.v1", "ok": True,
        "selection": {"adapter": adapter, "target_core_schema": target_core_schema,
                      "legacy_profile": legacy_profile},
        "source": {
            "input_schema": receipt.get("source_input_schema", receipt["source_schema"]),
            "input_sha256": sha256(raw).hexdigest(),
            "input_representation": representation,
            "adapter_source_input_sha256": receipt["source_input_sha256"],
            "adapter_source_profile": receipt["source_profile"],
            "canonical_core_schema": source_core_schema,
            "canonical_core_sha256": source_core_sha256,
        },
        "target": {
            "core_schema": target_core_schema, "core_profile": profile_for_schema(target_core_schema),
            "core_sha256": program.sha256,
            "retained_input_schema": program.normalization_report["input_schema"],
            "retained_input_sha256": program.input_sha256,
        },
        "admission": {"source_reverified": True, "target_reverified": True,
                      "verifier": "hepta.hia_program.verify_program"},
        "adapter_relation": {"status": "checked_by_original_adapter", "receipt": receipt},
        "behavior_relation": {"status": "not_performed", "behavior_equivalence_proved": False},
        "claims": {"execution_authority_granted": False, "installation_qualified": False,
                   "backend_refinement_proved": False, "whole_language_soundness_proved": False},
    }
    if source_map:
        from .hia_core_json_source_map import mapping_for_migrated_core
        mapping = mapping_for_migrated_core(program, raw, source_name,
            adapter=adapter, target_core_schema=target_core_schema,
            legacy_profile=legacy_profile, adapter_receipt=receipt)
        report["selection"]["source_map"] = True
        report["source_map"] = mapping
    return program, report
