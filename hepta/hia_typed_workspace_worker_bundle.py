"""Explicit typed-v3 Worker custody without ambient nominal selectors.

The original Worker import profile remains the base. This separately named
operator contract closes six typed roles plus the complete nominal program
and its five source/image groups before an Agent request can use them.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path

from . import hia_native_helpers as authority

SCHEMA = 'hepta.hia.typed-workspace-worker-bundle.v3'
REQUIRED = (
    'HEPTA_HIA_TYPED_JSON_FACTS_MANIFEST',
    'HEPTA_HIA_TYPED_WORKSPACE_MANIFEST',
    'HEPTA_HIA_CORE_MODULE_GRAPH_MANIFEST',
    'HEPTA_HIA_TYPED_JSON_MATERIALIZER_MANIFEST',
    'HEPTA_HIA_TYPED_JSON_PROJECTOR_MANIFEST',
    'HEPTA_HIA_CORE_ADMISSION_MANIFEST',
    'HEPTA_HIA_AGENT_INSPECTION_MANIFEST',
)


def _take(path, limit):
    from .hia_program_selfhost import _read
    captured = _read(path, limit)
    # Keep the existing bundle snapshot representation while using the
    # descriptor-relative reader for every new custody boundary.
    identity = captured.identity
    return authority._Snapshot(captured.path, captured.raw,
        tuple(identity[i] for i in (0, 1, 5, 6, 7, 2, 3, 4)))


def _identity(program):
    return json.dumps({'manifest_sha256': program.sha256,
                       'executable_sha256': sha256(program.executable).hexdigest(),
                       'manifest': program.value}, sort_keys=True, separators=(',', ':')).encode()


class NativeTypedWorkspaceWorkerBinding:
    def __init__(self, snapshot, expected_sha256):
        from .hia_worker_store_profile import IMPORT_SCHEMA
        self._initialize(snapshot, expected_sha256, profile_schema=SCHEMA, store_schema=IMPORT_SCHEMA)

    def _initialize(self, snapshot, expected_sha256, *, profile_schema, store_schema):
        from .hia_worker_store_profile import NativeWorkerStoreBinding
        from .hia_nominal_program_native import (
            _Selection, _relative_member, LEGACY_SELECTORS, SEMANTIC_SOURCES,
        )

        self.owner = (authority.os.getpid(), authority.threading.get_ident())
        self.sha256 = expected_sha256
        self.snapshots = [(snapshot, authority.MAX_BUNDLE_BYTES)]
        if (not authority._digest(expected_sha256)
                or sha256(snapshot.raw).hexdigest() != expected_sha256):
            raise ValueError('typed Worker bundle identity mismatch')
        record = authority._decode(snapshot.raw)
        if (type(record) is not dict or set(record) != {
                'schema', 'target', 'abi', 'worker_bundle', 'worker_bundle_sha256',
                'nominal_manifest', 'nominal_manifest_sha256', 'nominal_groups'}
                or record['schema'] != profile_schema or record['target'] != authority.TARGET
                or record['abi'] != authority.ABI
                or not authority._digest(record['worker_bundle_sha256'])
                or not authority._digest(record['nominal_manifest_sha256'])
                or type(record['nominal_groups']) is not list
                or len(record['nominal_groups']) != len(LEGACY_SELECTORS)):
            raise ValueError('unsupported typed-v3 Worker bundle')

        base = self.capture(authority._path(record['worker_bundle'], snapshot.path.parent),
                            authority.MAX_BUNDLE_BYTES, record['worker_bundle_sha256'])
        base_record = authority._decode(base.raw)
        if (type(base_record) is not dict or base_record.get('schema') != store_schema
                or base_record.get('target') != authority.TARGET or base_record.get('abi') != authority.ABI):
            raise ValueError('typed Worker requires the original native import profile')
        helpers, helper_record = self.helper_base(self.capture(
            authority._path(base_record['base_bundle'], base.path.parent),
            authority.MAX_BUNDLE_BYTES, base_record['base_bundle_sha256']))
        if (type(helper_record) is not dict or set(helper_record) != {'schema', 'target', 'abi', 'helpers'}
                or helper_record['schema'] != authority.SCHEMA
                or type(helper_record['helpers']) is not list):
            raise ValueError('typed Worker requires its explicit single-image helper leaf')
        rows = helper_record['helpers']
        if (any(type(row) is not dict or set(row) != {'selector', 'manifest_path', 'manifest_sha256'}
                or type(row['selector']) is not str for row in rows)
                or len({row['selector'] for row in rows}) != len(rows)
                or not set(REQUIRED) <= {row['selector'] for row in rows}):
            raise ValueError('typed Worker requires every typed and inspection role before mapping')

        nominal_path = authority._path(record['nominal_manifest'], snapshot.path.parent)
        program = _Selection(nominal_path, record['nominal_manifest_sha256'])
        pins = program.value.get('semantic_image_sha256')
        if type(pins) is not dict or set(pins) != set(SEMANTIC_SOURCES):
            raise ValueError('typed Worker nominal program requires all eleven semantic image pins')
        sources = program.value['source_sha256']
        groups = {}
        for selector, row in zip(LEGACY_SELECTORS, record['nominal_groups'], strict=True):
            if (type(row) is not dict or set(row) != {'selector', 'manifest_path', 'manifest_sha256'}
                    or row['selector'] != selector or not authority._digest(row['manifest_sha256'])):
                raise ValueError('typed Worker nominal groups must be complete and ordered')
            captured = self.capture(authority._path(row['manifest_path'], snapshot.path.parent),
                                    65536, row['manifest_sha256'])
            groups[selector] = captured, authority._decode(captured.raw)
        outer_snapshot, outer = groups[LEGACY_SELECTORS[4]]
        member = outer.get('complete_program') if type(outer) is dict else None
        if (type(member) is not dict or set(member) != {'manifest_path', 'manifest_sha256'}
                or member['manifest_sha256'] != program.sha256
                or (outer_snapshot.path.parent / _relative_member(member['manifest_path'])).resolve(strict=True)
                    != program.snapshots[0][0].path):
            raise ValueError('typed Worker outer group differs from the exact nominal program')

        def image(manifest, value, label, schema):
            fields = {'schema', 'source_sha256', 'image_path', 'image_sha256', 'compiler_sha256'}
            if (type(value) is not dict or set(value) != fields or value['schema'] != schema
                    or value['source_sha256'] != sources[SEMANTIC_SOURCES[label]]
                    or value['compiler_sha256'] != program.value['compiler_sha256']
                    or value['image_sha256'] != pins[label]):
                raise ValueError('typed Worker nominal image identity differs: ' + label)
            self.capture(manifest.path.parent / _relative_member(value['image_path']),
                         authority.MAX_IMAGE_BYTES, pins[label])

        for index, stem, labels, dependencies in (
            (0, 'composite-constructor', {'owner': 'owner', 'render': 'render'},
             {'types_source_sha256': sources[SEMANTIC_SOURCES['types']]}),
            (2, 'composite-functions', {key: 'function-render' if key == 'render' else key
                for key in ('admit', 'records', 'advanced', 'terms', 'render')},
             {'types_source_sha256': sources[SEMANTIC_SOURCES['types']],
              'helpers_source_sha256': sources[SEMANTIC_SOURCES['helpers']]}),
            (4, 'composite-outer', {'owner': 'outer-owner', 'render': 'outer-render'},
             {'types_source_sha256': sources[SEMANTIC_SOURCES['types']],
              'helpers_source_sha256': sources[SEMANTIC_SOURCES['helpers']],
              'function_sources_sha256': {key: sources[SEMANTIC_SOURCES[
                  'function-render' if key == 'render' else key]]
                  for key in ('admit', 'records', 'advanced', 'terms', 'render')},
              'complete_program': member}),
        ):
            manifest, value = groups[LEGACY_SELECTORS[index]]
            if (type(value) is not dict or set(value) != {'schema', 'kernels', *dependencies}
                    or value['schema'] != 'hepta.hia.' + stem + '-native.v1'
                    or type(value['kernels']) is not dict or set(value['kernels']) != set(labels)
                    or any(value[key] != expected for key, expected in dependencies.items())):
                raise ValueError('typed Worker nominal group contract differs: ' + stem)
            kernel_stem = 'composite-function' if index == 2 else stem
            for key, label in labels.items():
                captured = self.capture(manifest.path.parent / _relative_member(value['kernels'][key]), 16384)
                image(captured, authority._decode(captured.raw), label,
                      'hepta.hia.' + kernel_stem + '-' + key + '-native.v1')
        for index, label, stem in ((1, 'types', 'composite-types'), (3, 'helpers', 'task-helpers')):
            manifest, value = groups[LEGACY_SELECTORS[index]]
            image(manifest, value, label, 'hepta.hia.' + stem + '-native.v1')
        for row in rows:
            if row['selector'] in REQUIRED:
                manifest = self.capture(authority._path(row['manifest_path'], helpers.path.parent),
                                        authority.MAX_MANIFEST_BYTES, row['manifest_sha256'])
                if authority._decode(manifest.raw).get('compiler_sha256') != program.value['compiler_sha256']:
                    raise ValueError('typed Worker roles require the exact nominal compiler identity')

        # Capture the exact existing import executable before any new mapping;
        # this equality is between the same complete program, not six roles.
        from .hia_agent_store_native import capture_release_image
        release = authority._path(base_record['release_path'], base.path.parent)
        captured = capture_release_image(release, 'hia-nominal-constructor', 8 << 20,
                                         base_record['json_admission_sha256'])
        stronger = self.capture(captured.path, 8 << 20, base_record['json_admission_sha256'])
        if stronger != captured:
            raise ValueError('typed Worker captured import pathname changed')
        if captured.raw != program.executable:
            raise ValueError('typed Worker nominal program differs from its captured import executable')
        self._program = program
        self._program_original = program
        self._program_identity = _identity(program)
        self._program_snapshots = tuple(program.snapshots)
        self._snapshots_original = tuple(self.snapshots)
        program.check()
        for captured, limit in self.snapshots:
            if _take(captured.path, limit) != captured:
                raise ValueError('typed Worker inputs changed before mapping')

        base_binding = NativeWorkerStoreBinding(base, record['worker_bundle_sha256'], base_record)
        self._base_binding = base_binding
        self._base_binding_original = base_binding
        self.selections, self.images = base_binding.selections, base_binding.images
        self.bundles = base_binding.bundles
        self.native_store = base_binding.native_store
        self.native_store_initializer = base_binding.native_store_initializer
        self.native_edit_query = base_binding.native_edit_query
        self.native_candidate_import = base_binding.native_candidate_import
        self._importer = self.native_candidate_import
        self._selections = dict(self.selections)
        NativeTypedWorkspaceWorkerBinding.check_files(self)

    def helper_base(self, captured):
        """Read only the finite, existing base schema graph before mapping.

        These are additional capture/preflight checks. The original Worker,
        Core/Page, scheduler and report constructors still enforce every
        complete source/image/runtime contract; this method replaces none.
        """
        v1, v2, v3 = authority.SCHEMA, 'hepta.hia.native-helpers.v2', 'hepta.hia.native-helpers.v3'
        page, core = 'hepta.hia.artifact-page-worker-bundle.v1', 'hepta.hia.core-companion-worker-bundle.v1'
        edges = {core: ('base_bundle', (v3, page)),
                 page: ('base_bundle', (v1, v2, v3)),
                 v3: ('base_bundle', (v1, v2)), v2: ('helpers_bundle', (v1,))}
        allowed, seen = (v1, v2, v3, page, core), set()
        for _ in range(5):
            if captured.path in seen:
                raise ValueError('typed Worker base cycle is outside the fixed schema graph')
            seen.add(captured.path)
            value = authority._decode(captured.raw)
            if (type(value) is not dict or value.get('schema') not in allowed
                    or value.get('target') != authority.TARGET or value.get('abi') != authority.ABI):
                raise ValueError('typed Worker base schema or identity is outside the fixed graph')
            schema = value['schema']
            if schema == v1:
                return captured, value
            field, allowed = edges[schema]
            if field not in value or field + '_sha256' not in value:
                raise ValueError('typed Worker base identity requires its explicit original edge')
            path = authority._path(value[field], captured.path.parent)
            if path in seen:
                raise ValueError('typed Worker base cycle is outside the fixed schema graph')
            captured = self.capture(path, authority.MAX_BUNDLE_BYTES, value[field + '_sha256'])
        raise ValueError('typed Worker base schema exceeds the fixed graph')

    def capture(self, path, limit, expected=None):
        captured = _take(path, limit)
        if expected is not None and (
                not authority._digest(expected) or sha256(captured.raw).hexdigest() != expected):
            raise ValueError('typed Worker captured input identity mismatch')
        self.snapshots.append((captured, limit))
        return captured

    def check_owner(self):
        if self.owner != (authority.os.getpid(), authority.threading.get_ident()):
            raise ValueError('typed Worker belongs to its original process and thread')

    def check_files(self):
        from .hia_nominal_program_native import _Selection
        from .hia_worker_store_profile import NativeWorkerStoreBinding
        self.check_owner()
        if (type(self._base_binding) is not NativeWorkerStoreBinding
                or self._base_binding is not self._base_binding_original):
            raise ValueError('typed Worker lost its original import binding')
        if tuple(self.snapshots) != self._snapshots_original:
            raise ValueError('typed Worker captured input domain changed')
        self._base_binding.base_binding.check_files()
        self._base_binding._check_release()
        if (type(self._program) is not _Selection or self._program is not self._program_original
                or self.native_candidate_import is not self._importer
                or self._base_binding.native_candidate_import is not self._importer
                or self._importer._nominal != self._program.executable
                or dict(self.selections) != self._selections
                or self.selections is not self._base_binding.selections
                or self.images is not self._base_binding.images
                or self.bundles is not self._base_binding.bundles
                or self.native_store != self._base_binding.native_store
                or self.native_store_initializer is not self._base_binding.native_store_initializer
                or self.native_edit_query is not self._base_binding.native_edit_query
                or _identity(self._program) != self._program_identity
                or tuple(self._program.snapshots) != self._program_snapshots):
            raise ValueError('typed Worker lost its original import or nominal authority')
        self._program.check()
        for original, limit in self._snapshots_original:
            if _take(original.path, limit) != original:
                raise ValueError('typed Worker captured inputs changed')

    def check(self):
        self.check_owner()
        if authority._selectors() != self.selections:
            raise ValueError('typed Worker selectors changed during the original request')
        self.check_files()

    def nominal_program(self):
        authority._check_scope_owner()
        if authority._ACTIVE is not self or authority._SCOPE_OWNER != self.owner:
            raise ValueError('typed nominal program is outside its exact Worker scope')
        self.check()
        return self._program

    def ordinary_binding(self):
        # The original scheduler/Core accessors receive the same original
        # Store binding and keep their exact-type checks, input rereads and
        # lookup depth. This accessor does not replace their source guards.
        from .hia_worker_store_profile import NativeWorkerStoreBinding
        self.check_owner()
        if (type(self._base_binding) is not NativeWorkerStoreBinding
                or self._base_binding is not self._base_binding_original):
            raise ValueError('typed Worker lost its original import binding')
        return self._base_binding


def is_typed_workspace_worker_binding(active):
    if type(active) is NativeTypedWorkspaceWorkerBinding:
        return True
    if type(active).__module__ == __package__ + '.hia_typed_current_worker_bundle':
        from .hia_typed_current_worker_bundle import NativeCurrentTypedWorkspaceWorkerBinding
        return type(active) is NativeCurrentTypedWorkspaceWorkerBinding
    return False


def is_typed_worker_binding(active):
    if is_typed_workspace_worker_binding(active):
        return True
    if type(active).__module__ in (__package__ + '.hia_typed_program_worker_bundle',
                                  __package__ + '.hia_typed_current_worker_bundle'):
        from .hia_typed_program_worker_bundle import is_typed_program_worker_binding
        return is_typed_program_worker_binding(active)
    return False


def require_nominal_program(program):
    active = authority._ACTIVE
    if (not is_typed_worker_binding(active)
            or active.nominal_program() is not program):
        raise ValueError('nominal program is not the explicitly selected typed Worker authority')
    return program


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
