"""Pinned production selection for the native workspace-v6 coordinator.

This host module checks metadata, source custody and byte placement. It never
parses a workspace or resolves types. Its code belongs to the Worker's host
source domain; the product capsule's native source domain remains separate.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json, stat

from .hia_typed_native_coordinator import (
    PROFILE, WORKSPACE_SCHEMA, MANIFEST_LIMIT, EXECUTABLE_LIMIT,
    NOMINAL_LIMIT, validate_nominal, inspect_placement,
)

SCHEMA = 'hepta.hia.typed-native-coordinator-product.v1'
MANIFEST_NAME = 'hia-typed-workspace.json'
EXECUTABLE_NAME = 'hia-typed-workspace'
NOMINAL_MANIFEST_NAME = 'hia-typed-workspace-nominal.json'
NOMINAL_EXECUTABLE_NAME = 'hia-nominal-constructor'
AUTHORITY_PATH = 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
CONTRACT_PATH = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
DATA_MODES = frozenset((0o400, 0o444, 0o600, 0o644))
EXECUTABLE_MODES = frozenset((0o500, 0o555, 0o700, 0o755))

NATIVE_SOURCE_FILES = ('docs/HIA_NATIVE_SOURCE_AUTHORITY.json', 'docs/HIA_SELFHOST_CORE_SUPPORT.json', 'examples/hia_bootstrap/composite_constructor_owner.hepta', 'examples/hia_bootstrap/composite_constructor_render.hepta', 'examples/hia_bootstrap/composite_function_admit.hepta', 'examples/hia_bootstrap/composite_function_advanced.hepta', 'examples/hia_bootstrap/composite_function_records.hepta', 'examples/hia_bootstrap/composite_function_render.hepta', 'examples/hia_bootstrap/composite_function_terms.hepta', 'examples/hia_bootstrap/composite_outer_owner.hepta', 'examples/hia_bootstrap/composite_outer_render.hepta', 'examples/hia_bootstrap/composite_types.hepta', 'examples/hia_bootstrap/core_admission.hepta', 'examples/hia_bootstrap/core_chain_workspace.hepta', 'examples/hia_bootstrap/core_chain_workspace_json.hepta', 'examples/hia_bootstrap/core_chain_workspace_materializer.hepta', 'examples/hia_bootstrap/core_chain_workspace_projector.hepta', 'examples/hia_bootstrap/core_cli/source_input.hepta', 'examples/hia_bootstrap/core_edit/publication_assembly.hepta', 'examples/hia_bootstrap/core_edit/publication_frontend.hepta', 'examples/hia_bootstrap/core_edit/publication_policy.hepta', 'examples/hia_bootstrap/core_edit/publication_program.hepta', 'examples/hia_bootstrap/core_edit/publication_render.hepta', 'examples/hia_bootstrap/core_module_graph.hepta', 'examples/hia_bootstrap/core_nominal_report_json.hepta', 'examples/hia_bootstrap/elf_static_linker.hepta', 'examples/hia_bootstrap/json_canonical.hepta', 'examples/hia_bootstrap/native_controller_filter_packer.hepta', 'examples/hia_bootstrap/nominal_constructor_publication_adapters.hepta', 'examples/hia_bootstrap/nominal_constructor_transport_adapters.hepta', 'examples/hia_bootstrap/nominal_constructor_transport_tail.hepta', 'examples/hia_bootstrap/nominal_json.hepta', 'examples/hia_bootstrap/release_stage_typed_coordinator_v6.hiastd', 'examples/hia_bootstrap/selfhost.hepta', 'examples/hia_bootstrap/source_native_filter_pack.hepta', 'examples/hia_bootstrap/task_helpers.hepta', 'examples/hia_bootstrap/typed_native_coordinator_manifest.hepta', 'examples/hia_bootstrap/typed_native_coordinator_packer.hepta', 'tools/hia_typed_native_coordinator.S')
MANIFEST_FIELDS = frozenset(('cold_report_sha256', 'compiler_sha256', 'executable_bytes', 'executable_path', 'executable_sha256', 'nominal_manifest_path', 'nominal_manifest_sha256', 'nominal_profile', 'packer_image_sha256', 'profile', 'roles', 'schema', 'source_authority_sha256', 'source_contract_sha256', 'source_sha256', 'workspace_schema'))


def _digest(value):
    return (type(value) is str and len(value) == 64
            and all(c in '0123456789abcdef' for c in value))


def _source_path(name):
    from .hia_native_admission_io import source_resource_path
    return source_resource_path(__file__, name)


def _canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'),
                       ensure_ascii=False, allow_nan=False) + '\n').encode('utf-8')


class NativeTypedCoordinatorProductSelection:
    """Hold a caller-pinned current product and all 39 native source records.

    Every expected hash comes from the caller's already admitted build tuple.
    A capsule cannot supply its own expected identity. No ambient selector,
    package scan, development fallback or correctness-proof flag is accepted.
    A separate descendant-aware process owner executes captured executable
    bytes and calls check() before and after that operation.
    """
    __slots__ = ('_value', '_executable', '_nominal_executable', '_snapshots',
                 '_manifest_sha256', '_inspection', '_expected_build')

    def __init__(self, manifest_path, expected_manifest_sha256, *,
                 expected_compiler_sha256, expected_cold_report_sha256,
                 expected_source_authority_sha256, expected_source_contract_sha256):
        from .hia_program_selfhost import _read, _decode

        expected = {
            'compiler_sha256': expected_compiler_sha256,
            'cold_report_sha256': expected_cold_report_sha256,
            'source_authority_sha256': expected_source_authority_sha256,
            'source_contract_sha256': expected_source_contract_sha256,
        }
        if not _digest(expected_manifest_sha256) or any(not _digest(v) for v in expected.values()):
            raise ValueError('product selection requires all five exact external SHA256 values')
        snapshots = []

        def capture(path, limit, allowed_modes=None):
            value = _read(path, limit)
            if allowed_modes is not None and stat.S_IMODE(value.identity[2]) not in allowed_modes:
                raise ValueError('product member initial mode is outside its explicit admission set')
            snapshots.append((value, limit))
            return value

        manifest = capture(manifest_path, MANIFEST_LIMIT, DATA_MODES)
        if manifest.path.name != MANIFEST_NAME or sha256(manifest.raw).hexdigest() != expected_manifest_sha256:
            raise ValueError('product capsule basename or full bytes differ')
        value = _decode(manifest.raw)
        if (type(value) is not dict or set(value) != MANIFEST_FIELDS
                or value['schema'] != SCHEMA or value['profile'] != PROFILE
                or value['workspace_schema'] != WORKSPACE_SCHEMA
                or type(value['nominal_profile']) is not int or value['nominal_profile'] != 4
                or value['executable_path'] != EXECUTABLE_NAME
                or value['nominal_manifest_path'] != NOMINAL_MANIFEST_NAME
                or any(value[key] != expected[key] for key in expected)
                or any(not _digest(value[key]) for key in (
                    'executable_sha256', 'nominal_manifest_sha256', 'packer_image_sha256'))
                or type(value['executable_bytes']) is not int
                or not 176 < value['executable_bytes'] <= EXECUTABLE_LIMIT
                or type(value['source_sha256']) is not dict
                or set(value['source_sha256']) != set(NATIVE_SOURCE_FILES)
                or any(not _digest(digest) for digest in value['source_sha256'].values())):
            raise ValueError('unsupported or mismatched production coordinator capsule')
        if _canonical(value) != manifest.raw:
            raise ValueError('product capsule is not its exact canonical JSON encoding')
        sources = {}
        for name in NATIVE_SOURCE_FILES:
            source = capture(_source_path(name), 4 << 20)
            if sha256(source.raw).hexdigest() != value['source_sha256'][name]:
                raise ValueError('current native source differs from product capsule: ' + name)
            sources[name] = source.raw
        if (value['source_sha256'][AUTHORITY_PATH] != expected_source_authority_sha256
                or value['source_sha256'][CONTRACT_PATH] != expected_source_contract_sha256):
            raise ValueError('current source authority/contract differs from the external build tuple')
        nominal_snapshot = capture(manifest.path.parent / NOMINAL_MANIFEST_NAME, 32768, DATA_MODES)
        if sha256(nominal_snapshot.raw).hexdigest() != value['nominal_manifest_sha256']:
            raise ValueError('same-build complete nominal manifest bytes differ')
        nominal = _decode(nominal_snapshot.raw)
        if _canonical(nominal) != nominal_snapshot.raw:
            raise ValueError('nominal sidecar is not its exact canonical JSON encoding')
        validate_nominal(nominal, expected_compiler_sha256, value['source_sha256'])
        if (nominal['cold_report_sha256'] != expected_cold_report_sha256
                or nominal['executable_path'] != NOMINAL_EXECUTABLE_NAME):
            raise ValueError('nominal cold report or same-stage executable basename differs')
        nominal_executable = capture(manifest.path.parent / NOMINAL_EXECUTABLE_NAME, NOMINAL_LIMIT, EXECUTABLE_MODES)
        if (len(nominal_executable.raw) != nominal['executable_bytes']
                or sha256(nominal_executable.raw).hexdigest() != nominal['executable_sha256']):
            raise ValueError('same-build nominal executable differs from its complete manifest')
        executable = capture(manifest.path.parent / EXECUTABLE_NAME, EXECUTABLE_LIMIT, EXECUTABLE_MODES)
        if (len(executable.raw) != value['executable_bytes']
                or sha256(executable.raw).hexdigest() != value['executable_sha256']):
            raise ValueError('selected coordinator executable full bytes differ')
        inspection = inspect_placement(executable.raw, roles=value['roles'],
                                       nominal=nominal, sources=sources)
        # inspect_placement binds the complete final payload to this same
        # nominal digest/size; also compare the actual retained whole body.
        if executable.raw[-len(nominal_executable.raw):] != nominal_executable.raw:
            raise ValueError('embedded nominal body differs from the same-stage captured executable')
        self._snapshots = tuple(snapshots)
        self._value = value
        self._expected_build = expected
        self._manifest_sha256 = expected_manifest_sha256
        self._executable = executable.raw
        self._nominal_executable = nominal_executable.raw
        self._inspection = inspection
        self.check()

    @property
    def value(self):
        return deepcopy(self._value)

    @property
    def executable(self):
        return self._executable

    @property
    def nominal_executable(self):
        return self._nominal_executable

    @property
    def manifest_sha256(self):
        return self._manifest_sha256

    @property
    def inspection(self):
        return deepcopy(self._inspection)

    @property
    def expected_build(self):
        return dict(self._expected_build)

    def check(self):
        from .hia_program_selfhost import _read
        errors = []
        for before, limit in self._snapshots:
            try:
                if _read(before.path, limit) != before:
                    raise ValueError('bytes or full original physical identity changed')
            except Exception as error:
                errors.append((str(before.path), type(error).__name__, str(error)))
        if errors:
            raise ValueError('production coordinator selection changed: ' + repr(errors))


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
