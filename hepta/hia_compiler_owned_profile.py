"""Independent compiler-owned R/W/W host-memory policy.

This module does not load an image, allocate a native region or issue ownership.
The unchanged resource-v2 artifact is evidence of code/signature only. A new
adapter must establish this policy's actual read-only and exclusive regions.
"""
from __future__ import annotations

import copy
from hashlib import sha256
import json
import re

PROFILE = 'hia.compiler-owned-rww.v1-linux-x86_64'
MEMORY_AUTHORITY = 'owned-compiler-rww-3mib.v1'
REQUEST_SCHEMA = 'hepta.audit.compiler-owned-request.v1'
RESULT_SCHEMA = 'hepta.audit.compiler-owned-result.v1'
POLICY_SCHEMA = 'hepta.hia.compiler-owned-policy.v1'
CODE_AUTHORITY = 'owned-disjoint-resource-slots.v2'
CODE_BUILD_PROFILE = 'hia.resource-module-native.v2-linux-x86_64'
CODE_PROFILE = 'hia.resource-module-kernel.v2-linux-x86_64'
CODE_KERNEL_POLICY = 'resource-u32-u64-original-cfg-tail.v2'
PARAMETERS = ('readbuf', 'mutbuf', 'mutbuf')
ROLES = ('compiler_input', 'compiler_output', 'compiler_workspace')
REGION_AUTHORITIES = ('owned-readonly.v1', 'owned-exclusive-mutbuf.v1',
                      'owned-exclusive-mutbuf.v1')
RETURN_TYPE = 'u32'
EFFECT_MASK = 14
PER_REGION_LIMIT = 1 << 20
AGGREGATE_LIMIT = 3 << 20
TARGET_SECONDS = 2
COMPILER_SOURCE_BYTES = 466227
COMPILER_SOURCE_SHA256 = 'afe63724c1df9cd8aeccdac8909c345ce2fd589815a8aea563cec45e96773b76'
SOURCE_PATHS = (
    'hepta/hia_compiler_owned_profile.py',
    'hepta/hia_compiler_owned_modules.py',
    'tests/hia_compiler_owned_adapter.py',
    'tests/test_hia_compiler_owned_profile.py',
    'docs/HIA_COMPILER_OWNED_THREE_BUFFER_V1.md',
)


def require_authority(value):
    if type(value) is not str or value != MEMORY_AUTHORITY:
        raise ValueError('explicit compiler-owned R/W/W v1 authority is required')


def require_signature(parameters, return_type, effect_mask):
    if (type(parameters) is not tuple or parameters != PARAMETERS
            or type(return_type) is not str or return_type != RETURN_TYPE
            or type(effect_mask) is not int or effect_mask != EFFECT_MASK):
        raise ValueError('only original f0 ordered readbuf/mutbuf/mutbuf -> u32 mask14 is admitted')


def validate_lengths(lengths):
    """Validate actual payload lengths before native allocation or image load."""
    if (type(lengths) is not tuple or len(lengths) != 3
            or any(type(size) is not int or not 0 <= size <= PER_REGION_LIMIT
                   for size in lengths)):
        raise ValueError('three exact payload lengths each at most 1 MiB are required')
    total = sum(lengths)
    if total > AGGREGATE_LIMIT:
        raise ValueError('compiler-owned payload total exceeds the independent 3 MiB bound')
    return total


def validate_arguments(arguments):
    """Closed logical roles and file names; raw pointers and caller slots are absent."""
    if type(arguments) is not list or len(arguments) != 3:
        raise ValueError('exactly three ordered compiler arguments are required')
    names, storages = set(), set()
    for argument, role, typ, authority in zip(
            arguments, ROLES, PARAMETERS, REGION_AUTHORITIES, strict=True):
        if (type(argument) is not dict or set(argument) != {
                'role', 'type', 'input_name', 'input_sha256', 'storage_name', 'authority'}
                or argument['role'] != role or argument['type'] != typ
                or argument['authority'] != authority):
            raise ValueError('compiler role, type or read-only/exclusive authority differs')
        name, storage = argument['input_name'], argument['storage_name']
        digest = argument['input_sha256']
        if (type(name) is not str or re.fullmatch('owned-input-[A-Za-z0-9_-]+[.]bin', name) is None
                or type(storage) is not str
                or re.fullmatch('owned-compiler-resource-[A-Za-z0-9_-]+[.]bin', storage) is None
                or type(digest) is not str or re.fullmatch('[0-9a-f]{64}', digest) is None
                or name in names or storage in storages):
            raise ValueError('distinct bounded input/storage names and exact SHA256 are required')
        names.add(name)
        storages.add(storage)
    return tuple(argument['input_name'] for argument in arguments)


def policy():
    return {
        'schema': POLICY_SCHEMA, 'profile': PROFILE, 'memory_authority': MEMORY_AUTHORITY,
        'ordered_roles': list(ROLES), 'parameters': list(PARAMETERS), 'returns': [RETURN_TYPE],
        'effect_mask': EFFECT_MASK, 'logical_slot_bytes': 16,
        'per_region_limit_bytes': PER_REGION_LIMIT,
        'aggregate_resource_limit_bytes': AGGREGATE_LIMIT,
        'owned_target_seconds': TARGET_SECONDS,
        'read_only_input': True, 'distinct_exclusive_mutable_regions': True,
        'payload_only_limit_excludes_canaries_image_slots_result_and_process_RSS': True,
        'old_v2_memory_authority': CODE_AUTHORITY, 'old_v2_aggregate_bytes': 2 << 20,
        'old_v2_authority_grants_this_policy': False,
        'descriptor_establishes_ownership': False,
    }


def _digest(value):
    if type(value) is not str or re.fullmatch('[0-9a-f]{64}', value) is None:
        raise ValueError('exact retained artifact SHA256 is required')
    return value


def require_compiler_provenance(provenance):
    """The caller must also recompute and compare the whole original workspace."""
    if (type(provenance) is not dict
            or provenance.get('schema') != 'hepta.audit.real-compiler-full-resource.v2'
            or any(type(provenance.get(key)) is not int for key in (
                'compiler_source_bytes', 'functions', 'blocks', 'operations'))
            or provenance.get('compiler_source_bytes') != COMPILER_SOURCE_BYTES
            or provenance.get('compiler_source_sha256') != COMPILER_SOURCE_SHA256
            or provenance.get('logical_entry_source_name') != 'f0'
            or provenance.get('entry_parameters') != list(PARAMETERS)
            or provenance.get('entry_returns') != [RETURN_TYPE]
            or provenance.get('declared_effects_preserved') != ['read', 'write', 'trap']
            or (provenance.get('functions'), provenance.get('blocks'),
                provenance.get('operations')) != (125, 1470, 8136)
            or provenance.get('function_source_order') != ['f' + str(n) for n in range(125)]
            or provenance.get('original_bodies_and_declarations_preserved') is not True
            or provenance.get('pointer_ownership_established') is not False
            or provenance.get('executed') is not False
            or provenance.get('whole_f0_execution_or_bootstrap_qualified') is not False):
        raise ValueError('exact original 125-function f0 provenance is required')


def make_policy_record(build, build_sha256, provenance, provenance_sha256):
    """Bind a new policy to unchanged UNEXECUTED v2 code evidence, granting no pointer."""
    _digest(build_sha256)
    _digest(provenance_sha256)
    require_compiler_provenance(provenance)
    if (type(build) is not dict
            or build.get('schema') != 'hepta.hia.resource-module-build.v2'
            or build.get('profile') != CODE_BUILD_PROFILE
            or build.get('module_object_profile') != CODE_PROFILE
            or build.get('kernel_policy') != CODE_KERNEL_POLICY
            or build.get('status') != 'NATIVE_RESOURCE_MODULES_LINKED_UNEXECUTED'
            or build.get('logical_entry_source_name') != 'f0'
            or build.get('workspace_sha256') != provenance.get('workspace_sha256')
            or build.get('memory_authority_requested') != CODE_AUTHORITY
            or build.get('memory_authority_established_by_build') is not False
            or build.get('resource_pointer_ownership_established') is not False
            or build.get('target_executed') is not False
            or type(build.get('source_manifest')) is not dict
            or not set(SOURCE_PATHS) <= build['source_manifest'].keys()):
        raise ValueError('original v2 unexecuted code proof and registered source closure differ')
    abi = build.get('entry_abi')
    if (type(abi) is not dict or abi.get('schema') != 'hepta.hia.resource-slot-entry.v2'
            or abi.get('profile') != CODE_PROFILE or abi.get('parameters') != list(PARAMETERS)
            or abi.get('returns') != [RETURN_TYPE] or abi.get('effects') != ['read', 'write', 'trap']
            or any(type(abi.get(key)) is not int
                   for key in ('logical_slot_bytes', 'descriptor_bytes'))
            or abi.get('logical_slot_bytes') != 16 or abi.get('descriptor_bytes') != 256
            or abi.get('pointer_ownership_established') is not False
            or abi.get('memory_authority_required') != CODE_AUTHORITY
            or abi.get('image_sha256') != build.get('executable_sha256')):
        raise ValueError('complete retained v2 code ABI differs from original f0')
    for key in ('core_sha256', 'workspace_sha256', 'executable_sha256'):
        _digest(build[key])
    _digest(abi['descriptor_sha256'])
    source_digest = sha256(json.dumps(
        build['source_manifest'], sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    return {
        'schema': 'hepta.hia.compiler-owned-build.v1', 'profile': PROFILE,
        'status': 'COMPILER_CODE_BOUND_UNEXECUTED',
        'policy': policy(), 'code_build_path': 'build.json', 'code_build_sha256': build_sha256,
        'compiler_provenance_path': 'compiler-provenance.json',
        'compiler_provenance_sha256': provenance_sha256,
        'compiler_original_source_sha256': COMPILER_SOURCE_SHA256,
        'compiler_original_source_bytes': COMPILER_SOURCE_BYTES,
        'original_function_count': 125, 'logical_entry_source_name': 'f0',
        'workspace_sha256': build['workspace_sha256'], 'core_sha256': build['core_sha256'],
        'image_sha256': build['executable_sha256'],
        'descriptor_sha256': abi['descriptor_sha256'],
        'source_manifest_sha256': source_digest, 'code_entry_abi': copy.deepcopy(abi),
        'memory_authority_requested': MEMORY_AUTHORITY,
        'memory_authority_established_by_build': False, 'target_executed': False,
        'old_v2_code_evidence_does_not_grant_new_memory_authority': True,
        'whole_compiler_or_bootstrap_qualified': False, 'default_or_MCP_activated': False,
    }


def require_policy_record(record, build, build_sha256, provenance, provenance_sha256):
    expected = make_policy_record(build, build_sha256, provenance, provenance_sha256)
    if type(record) is not dict:
        raise ValueError('closed compiler-owned policy object required')
    try:
        observed_wire = json.dumps(record, sort_keys=True, separators=(',', ':'), allow_nan=False)
        expected_wire = json.dumps(expected, sort_keys=True, separators=(',', ':'), allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError('closed compiler-owned policy contains a non-JSON value') from exc
    if observed_wire != expected_wire:
        raise ValueError('closed compiler-owned policy differs from actual original code/provenance')
    return expected
