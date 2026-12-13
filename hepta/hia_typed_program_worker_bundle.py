"""Explicit workspace-v6 product attached to one complete typed-v3 Worker.

The administrator pins this wrapper. Its product tuple is independent of the
capsule's own metadata. The original v3 constructor still admits every old
helper, Store, scheduler, Core companion and complete nominal group.
"""
from __future__ import annotations

from hashlib import sha256
import json

from . import hia_native_helpers as authority
from .hia_typed_workspace_worker_bundle import _take, _identity

SCHEMA = 'hepta.hia.typed-program-worker-bundle.v6'
BUILD_FIELDS = ('manifest_sha256', 'compiler_sha256', 'cold_report_sha256',
                'source_authority_sha256', 'source_contract_sha256')
HOST_SOURCES = (
    'hia_typed_program_worker_bundle.py', 'hia_typed_native_product.py',
    'hia_typed_native_coordinator.py', 'hia_native_helpers.py',
    'hia_typed_workspace_worker_bundle.py', 'hia_nominal_selection.py',
    'hia_selected_input.py', 'hia_release_image_custody.py',
)


def _product_identity(product):
    return json.dumps({
        'manifest_sha256': product.manifest_sha256,
        'expected_build': product.expected_build,
        'value': product.value,
        'executable_sha256': sha256(product.executable).hexdigest(),
        'nominal_executable_sha256': sha256(product.nominal_executable).hexdigest(),
    }, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def _same_nominal(product, nominal):
    value, expected = product.value, product.expected_build
    if (product.nominal_executable != nominal.executable
            or value['compiler_sha256'] != nominal.value['compiler_sha256']
            or expected['cold_report_sha256'] != nominal.value['cold_report_sha256']
            or any(value['source_sha256'].get(name) != digest
                   for name, digest in nominal.value['source_sha256'].items())):
        raise ValueError('v6 product and original Worker complete nominal authority differ')


class NativeTypedProgramWorkerBinding:
    """A distinct fixed wrapper; no user tool argument selects executable code."""

    def __init__(self, snapshot, expected_sha256):
        from .hia_typed_workspace_worker_bundle import (
            SCHEMA as V3_SCHEMA, NativeTypedWorkspaceWorkerBinding,
        )
        self._initialize(snapshot, expected_sha256, profile_schema=SCHEMA,
                         base_schema=V3_SCHEMA, base_type=NativeTypedWorkspaceWorkerBinding)

    def _initialize(self, snapshot, expected_sha256, *, profile_schema, base_schema, base_type):
        from .hia_loaded_source import loaded_source_identity
        from .hia_nominal_selection import _Selection
        from .hia_typed_native_product import NativeTypedCoordinatorProductSelection
        self._base_type = base_type

        self.owner = (authority.os.getpid(), authority.threading.get_ident())
        self.sha256 = expected_sha256
        if (not authority._digest(expected_sha256)
                or sha256(snapshot.raw).hexdigest() != expected_sha256):
            raise ValueError('v6 Worker wrapper differs from its administrator pin')
        record = authority._decode(snapshot.raw)
        if (type(record) is not dict or set(record) != {
                'schema', 'target', 'abi', 'base_bundle', 'base_bundle_sha256', 'typed_program'}
                or record['schema'] != profile_schema or record['target'] != authority.TARGET
                or record['abi'] != authority.ABI
                or not authority._digest(record['base_bundle_sha256'])):
            raise ValueError('unsupported explicit v6 Worker wrapper')
        selected = record['typed_program']
        if (type(selected) is not dict or set(selected) != {'manifest_path', *BUILD_FIELDS}
                or any(not authority._digest(selected[name]) for name in BUILD_FIELDS)):
            raise ValueError('v6 Worker needs all five external current-build hashes')
        base_path = authority._path(record['base_bundle'], snapshot.path.parent)
        if base_path == snapshot.path:
            raise ValueError('v6 Worker wrapper cannot contain a base cycle')
        base = _take(base_path, authority.MAX_BUNDLE_BYTES)
        if sha256(base.raw).hexdigest() != record['base_bundle_sha256']:
            raise ValueError('v6 Worker original v3 base identity differs')
        value = authority._decode(base.raw)
        if (type(value) is not dict or value.get('schema') != base_schema
                or value.get('target') != authority.TARGET or value.get('abi') != authority.ABI
                or not authority._digest(value.get('nominal_manifest_sha256'))):
            raise ValueError('v6 Worker requires one explicit original typed-v3 base')

        # The new capsule and its nominal correspondence are checked before
        # the retained v3 constructor is allowed to map any old helper image.
        product = NativeTypedCoordinatorProductSelection(
            authority._path(selected['manifest_path'], snapshot.path.parent),
            selected['manifest_sha256'],
            expected_compiler_sha256=selected['compiler_sha256'],
            expected_cold_report_sha256=selected['cold_report_sha256'],
            expected_source_authority_sha256=selected['source_authority_sha256'],
            expected_source_contract_sha256=selected['source_contract_sha256'])
        nominal = _Selection(authority._path(value['nominal_manifest'], base.path.parent),
                             value['nominal_manifest_sha256'])
        _same_nominal(product, nominal)
        loaded = loaded_source_identity(__name__, HOST_SOURCES)
        if _take(snapshot.path, authority.MAX_BUNDLE_BYTES) != snapshot:
            raise ValueError('v6 Worker wrapper changed before old helper mapping')
        if _take(base.path, authority.MAX_BUNDLE_BYTES) != base:
            raise ValueError('v6 Worker v3 base changed before old helper mapping')
        product.check()
        nominal.check()

        old = base_type(base, record['base_bundle_sha256'])
        if _identity(old._program) != _identity(nominal):
            raise ValueError('v6 Worker nominal preflight differs from actual original constructor')
        _same_nominal(product, old._program)
        self.snapshots = [(snapshot, authority.MAX_BUNDLE_BYTES),
                          (base, authority.MAX_BUNDLE_BYTES)]
        self._snapshots_original = tuple(self.snapshots)
        self._base = self._base_original = old
        self._product = self._product_original = product
        self._product_snapshots = tuple(product._snapshots)
        self._product_identity = _product_identity(product)
        self._nominal_identity = _identity(old._program)
        self._host_sources = loaded
        self.selections, self.images, self.bundles = old.selections, old.images, old.bundles
        self.native_store = old.native_store
        self.native_store_initializer = old.native_store_initializer
        self.native_edit_query = old.native_edit_query
        self.native_candidate_import = old.native_candidate_import
        self._importer = old.native_candidate_import
        self._selections = dict(old.selections)
        NativeTypedProgramWorkerBinding.check_files(self)

    def check_owner(self):
        if self.owner != (authority.os.getpid(), authority.threading.get_ident()):
            raise ValueError('v6 Worker belongs to its original process and thread')

    def check_files(self):
        from .hia_loaded_source import loaded_source_identity
        from .hia_typed_native_product import NativeTypedCoordinatorProductSelection

        self.check_owner()
        if (type(self._base) is not self._base_type
                or self._base is not self._base_original
                or type(self._product) is not NativeTypedCoordinatorProductSelection
                or self._product is not self._product_original
                or tuple(self._product._snapshots) != self._product_snapshots
                or tuple(self.snapshots) != self._snapshots_original):
            raise ValueError('v6 Worker lost its exact original base or product objects')
        self._base.check_files()
        self._product.check()
        if (self.native_candidate_import is not self._importer
                or self._base.native_candidate_import is not self._importer
                or self.selections is not self._base.selections
                or dict(self.selections) != self._selections
                or self.images is not self._base.images or self.bundles is not self._base.bundles
                or self.native_store != self._base.native_store
                or self.native_store_initializer is not self._base.native_store_initializer
                or self.native_edit_query is not self._base.native_edit_query
                or self._importer._nominal != self._base._program.executable
                or _identity(self._base._program) != self._nominal_identity
                or _product_identity(self._product) != self._product_identity):
            raise ValueError('v6 Worker retained authority or ordinary forwarding changed')
        _same_nominal(self._product, self._base._program)
        for before, limit in self._snapshots_original:
            if _take(before.path, limit) != before:
                raise ValueError('v6 Worker captured wrapper inputs changed')
        if loaded_source_identity(__name__, HOST_SOURCES) != self._host_sources:
            raise ValueError('v6 Worker executing source changed')

    def check(self):
        self.check_owner()
        if authority._selectors() != self.selections:
            raise ValueError('v6 Worker original helper selectors changed')
        self.check_files()

    def _current(self):
        authority._check_scope_owner()
        if authority._ACTIVE is not self or authority._SCOPE_OWNER != self.owner:
            raise ValueError('v6 product is outside its exact Worker scope')
        self.check()

    def nominal_program(self):
        self._current()
        return self._base._program

    def typed_program(self):
        self._current()
        return self._product

    def ordinary_binding(self):
        self.check_owner()
        if type(self._base) is not self._base_type or self._base is not self._base_original:
            raise ValueError('v6 Worker lost its original ordinary binding')
        return self._base.ordinary_binding()


def is_typed_program_worker_binding(active):
    if type(active) is NativeTypedProgramWorkerBinding:
        return True
    if type(active).__module__ == __package__ + '.hia_typed_current_worker_bundle':
        from .hia_typed_current_worker_bundle import NativeCurrentTypedProgramWorkerBinding
        return type(active) is NativeCurrentTypedProgramWorkerBinding
    return False


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
