"""Discover the explicit compiler-owned source route without selecting it.

This module imports only the pure product policy. It neither imports the public
builder nor installs a producer, creates a context, loads an image or runs an
owner. Only the service reports its actual administrator selection; returned
description data and profile literals never grant executable authority.
"""
from __future__ import annotations

from .hia_compiler_owned_profile import (
    PROFILE as PRODUCT_PROFILE, COMPILER_SOURCE_BYTES, COMPILER_SOURCE_SHA256,
    policy,
)


SCHEMA = 'hepta.hia.agent.compiler-owned-discovery.v1'
CAPABILITY_ID = 'hepta.hia.agent.compiler-owned-rww-source.v1'
CONTRACT_RESOURCE = 'compiler_owned_rww_contract'
GUIDE_RESOURCE = 'compiler_owned_rww_guide'
GUIDE_FILE = 'HIA_AGENT_COMPILER_OWNED_RWW_V1.md'
UNAVAILABLE_PROFILE_IDS = frozenset((CAPABILITY_ID, PRODUCT_PROFILE))


def description(*, selected=False):
    """Return fresh inert data for the actual service selection, never a token."""
    if type(selected) is not bool:
        raise TypeError("actual compiler service selection must be boolean")
    return {
        'schema': SCHEMA,
        'status': ('SELECTED_SOURCE_EXPORT_COMPILE_ONLY' if selected else 'AVAILABLE_EXPLICIT_SOURCE_EXPORT_UNSELECTED'),
        'capability_id': CAPABILITY_ID,
        'product_profile': PRODUCT_PROFILE,
        'scope': 'fixed original-f0 source-export compilation only; no installed-worker alias or target execution',
        'availability': {
            'agent_route_implemented': True,
            'administrator_selection_enabled': True,
            'caller_selectable': False,
            'backend_profile_issued': selected,
            'compile_enabled': selected,
            'evaluate_enabled': False,
            'adopt_enabled': False,
            'rollback_enabled': False,
            'live_resource_authority_issued': False,
            'installed_delivery_qualified': False,
            'native_execution_qualified': False,
        },
        'discovery': {
            'tools': ['hia_describe', 'hia_read'],
            'contract_resource': CONTRACT_RESOURCE,
            'guide_resource': GUIDE_RESOURCE,
            'caller_tool_schemas_changed': False,
            'existing_backend_selection_semantics_changed': False,
            'installation_identity_recomputed': True,
            'profile_selection_error': 'E_HIA_PROFILE',
            'selection_instruction': 'Use only a backend reference actually returned by hia_describe.',
        },
        'fixed_product_entry': {
            'source_name': 'f0',
            'compiler_source_bytes': COMPILER_SOURCE_BYTES,
            'compiler_source_sha256': COMPILER_SOURCE_SHA256,
            'function_count': 125,
            'block_count': 1470,
            'operation_count': 8136,
            'parameters': ['readbuf', 'mutbuf', 'mutbuf'],
            'returns': ['u32'],
            'effects': ['read', 'write', 'trap'],
            'parameter_meaning': 'Ordered product ABI only; these are not accepted Agent call fields.',
            'arbitrary_workspace_supported': False,
        },
        'product_memory_policy': policy(),
        'source_bridge_requirements': {
            'implemented': True,
            'public_builder': 'hepta.hia_compiler_owned_modules.build_compiler_workspace',
            'source_export_required': True,
            'installed_v1_route_reusable': False,
            'required_code_owner_roles': [
                'graph', 'resource-object-v2', 'resource-linker-v2',
                'resource-module-frontend-v2',
            ],
            'candidate_binding': 'Compare the admitted candidate with the exact original f0 workspace before and after production.',
            'source_binding': 'Retain every public-builder current_sources, cold, owner and fresh-Core check.',
            'retention': 'Retain original v2 build evidence and complete compiler-provenance.json and compiler-owned-policy.json separately.',
            'v2_unexecuted_code_grants_3mib_ownership': False,
            'new_bridge_enables_execution': False,
        },
        'current_input_boundary': {
            'compiler_owned_operator_fields': [
                'compiler_owned_source_profile', 'compiler_owned_source_root',
                'compiler_owned_source_graph_manifest', 'compiler_owned_source_graph_manifest_sha256',
                'compiler_owned_source_object_manifest', 'compiler_owned_source_object_manifest_sha256',
                'compiler_owned_source_linker_manifest', 'compiler_owned_source_linker_manifest_sha256',
                'compiler_owned_source_frontend_manifest', 'compiler_owned_source_frontend_manifest_sha256',
            ],
            'compiler_owned_caller_fields': [],
            'caller_supplied_pointers_accepted': False,
            'caller_supplied_owner_manifests_accepted': False,
            'caller_supplied_memory_authority_accepted': False,
            'profile_text_grants_authority': False,
        },
        'qualification': {
            'status': 'NOT_QUALIFIED_BY_DISCOVERY',
            'default_disabled': True,
            'automatic_activation': False,
            'old_profile_results_transfer': False,
            'new_execution_requires_separate_review': True,
            'existing_owner_limits_changed': False,
        },
    }
