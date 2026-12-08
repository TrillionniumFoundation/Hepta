"""Package-owned ordinary SQLite defaults with explicit native/source custody.

The portable source profile remains available when no native package was
installed. A declared native package cannot fall back after a missing resource,
dependency mismatch, or lifecycle failure. The original explicit v6 selector
and its development admission remain separate.
"""
from __future__ import annotations

import base64
import csv
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile
import threading
import weakref

from .hia_store_lifecycle_native import LifecycleFrame, StoreLifecycleUnknown

PACKAGE_SCHEMA = 'hepta.hia.sqlite-default-package.v1'
BUILD_SCHEMA = 'hepta.hia.sqlite-connection-native-package-build.v1'
BUILD_STATUS = 'NATIVE_COLD_AND_GIT_PACKAGE_SQLITE_CONNECTION_BUILT'
TARGET = 'linux-x86_64-lp64'
DIRECTORY = '_data/native/default/sqlite'
BUNDLE_RESOURCE = DIRECTORY + '/bundle.json'
CONNECTION_RESOURCE = DIRECTORY + '/connection/build.json'
COMPILER_RESOURCE = DIRECTORY + '/compiler.flat'
COLD_RESOURCE = DIRECTORY + '/cold-report.json'
IMAGE_LABELS = ('driver', 'canonical', 'agent', 'policy', 'journal',
                'sha-stream', 'preflight', 'data-json', 'binary64')
ROLE_SOURCES = {
    'lifecycle': 'examples/hia_bootstrap/store_lifecycle.hepta',
    'budget': 'examples/hia_bootstrap/execution_budget.hepta',
}
ROLE_SCHEMAS = {
    'lifecycle': 'hepta.hia.store-lifecycle-native.v1',
    'budget': 'hepta.hia.execution-budget-native.v1',
}
PACKAGE_INPUTS = (
    'hepta/hia_sqlite_default.py',
    'hepta/hia_sqlite_cold_admission.py',
    'tools/hia_native_cold_admission.py',
    'tools/generate_hia_native_observer.py',
    'docs/HIA_SELFHOST_CORE_SUPPORT.json',
    'docs/HIA_NATIVE_SELFHOST_METADATA.json',
    'docs/HIA_NATIVE_SOURCE_AUTHORITY.json',
    'hepta/hia_store_lifecycle_selection.py',
    'hepta/hia_native_delivery.py',
    'hepta/hia_budget_resource_custody.py',
    'hepta/hia_json_preflight_native.py',
    'hepta/hia_native_admission_io.py',
    'hepta/hia_native_helpers.py',
    'hepta/hia_loaded_source.py',
    'tools/hia_sqlite_package.py',
    'tools/build_hia_store_lifecycle.py',
    'tools/build_hia_execution_budget.py',
    'examples/hia_bootstrap/store_lifecycle.hepta',
    'examples/hia_bootstrap/execution_budget.hepta',
)
EXECUTED_MODULES = (
    'hia_sqlite_default.py', 'hia_sqlite_cold_admission.py', 'hia_sqlite_store_native.py',
    'hia_sqlite_connection_native.py', 'hia_sqlite_connection_selection.py',
    'hia_agent_store.py', 'hia_agent_store_native.py',
    'hia_store_lifecycle_native.py', 'hia_store_lifecycle_selection.py',
    'hia_execution_budget.py', 'hia_execution_budget_native.py',
    'hia_native_helpers.py', 'hia_json_preflight_native.py',
)
SELF_PATH = Path(__file__).absolute()
SELF_BYTES = SELF_PATH.read_bytes()
_BINDINGS = {}
_BINDING_LOCK = threading.RLock()


def _pairs(items):
    value = {}
    for name, item in items:
        if name in value:
            raise ValueError('duplicate SQLite package field')
        value[name] = item
    return value


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _hash_pin(value):
    return (type(value) is str and len(value) == 64
            and all(c in '0123456789abcdef' for c in value))


def resource_names():
    return (CONNECTION_RESOURCE,
            DIRECTORY + '/connection/hia-sqlite-connection',
            *(DIRECTORY + '/connection/' + name + '.image' for name in IMAGE_LABELS),
            *(DIRECTORY + '/' + role + '/' + name
              for role in ROLE_SOURCES for name in ('manifest.json', 'image.bin')),
            COMPILER_RESOURCE, COLD_RESOURCE)


def source_names():
    from .hia_sqlite_connection_native import REQUIRED_SOURCE_NAMES
    return tuple(sorted(set(REQUIRED_SOURCE_NAMES) | set(PACKAGE_INPUTS)))


def _record_path(directory):
    from . import __version__
    return directory.parent / ('hia_core-' + __version__ + '.dist-info/RECORD')


def _read(path, maximum=64 << 20):
    from .hia_native_helpers import _read as read
    return read(path, maximum)


def _records(raw):
    result = {}
    for row in csv.reader(io.StringIO(raw.decode('utf-8'))):
        _require(len(row) == 3 and row[0] not in result,
                 'SQLite package RECORD is malformed or repeated')
        result[row[0]] = row[1:]
    return result


def _recorded(records, name, raw):
    expected = 'sha256=' + base64.urlsafe_b64encode(
        sha256(raw).digest()).rstrip(b'=').decode('ascii')
    _require(records.get(name) == [expected, str(len(raw))],
             'SQLite package resource differs from installed RECORD: ' + name)


class PackageSqliteCapture:
    """One physical installed package; never an arbitrary JSON admission token."""
    def __init__(self, directory, record, bundle):
        from .hia_native_helpers import _SCOPE_OWNER, _check_scope_owner
        _check_scope_owner()
        _require(_SCOPE_OWNER is None,
                 'SQLite package default is outside the explicit Worker helper scope')
        import ctypes
        import platform
        _require(platform.system() == 'Linux' and platform.machine() == 'x86_64'
                 and ctypes.sizeof(ctypes.c_void_p) == 8,
                 'SQLite default requires Linux x86-64 LP64')
        self.directory = Path(directory)
        _require(self.directory == SELF_PATH.parent
                 and self.directory.resolve(strict=True) == self.directory,
                 'SQLite default must use its own installed package')
        _require(record.path == _record_path(self.directory)
                 and bundle.path == self.directory / BUNDLE_RESOURCE,
                 'SQLite package records must belong to its own installation')
        self.creator = os.getpid()
        self.snapshots = {record.path: record, bundle.path: bundle}
        self.records = _records(record.raw)
        _recorded(self.records, 'hepta/' + BUNDLE_RESOURCE, bundle.raw)
        value = json.loads(bundle.raw, object_pairs_hook=_pairs)
        _require(type(value) is dict and set(value) == {
            'schema', 'target', 'scope', 'compiler_sha256', 'cold_report_sha256',
            'cold_source_head', 'host_source_head', 'host_source_tree',
            'resources', 'sources', 'host_package_is_native_qualified',
            'whole_native_delivery_qualified'}
            and value['schema'] == PACKAGE_SCHEMA and value['target'] == TARGET
            and value['scope'] == 'NATIVE_COLD_AND_GIT_PACKAGE'
            and value['host_package_is_native_qualified'] is False
            and value['whole_native_delivery_qualified'] is False,
            'unsupported SQLite default package')
        for name in ('compiler_sha256', 'cold_report_sha256'):
            _require(_hash_pin(value[name]), 'invalid SQLite package digest')
        for name in ('cold_source_head', 'host_source_head', 'host_source_tree'):
            _require(type(value[name]) is str and len(value[name]) == 40
                     and all(c in '0123456789abcdef' for c in value[name]),
                     'invalid SQLite package source identity')
        _require(type(value['resources']) is dict
                 and set(value['resources']) == set(resource_names())
                 and type(value['sources']) is dict
                 and set(value['sources']) == set(source_names()),
                 'SQLite package has an incomplete fixed resource inventory')
        self.value = value
        for name, expected in value['resources'].items():
            self._resource(name, expected)
        for name, expected in value['sources'].items():
            self._resource('_data/' + name, expected)
            if name.startswith('hepta/') and name.endswith('.py'):
                ordinary = name.removeprefix('hepta/')
                self._resource(ordinary, expected)
        _require(self.snapshots[SELF_PATH].raw == SELF_BYTES,
                 'SQLite default source differs from its executed input')
        compiler = self.snapshots[self.directory / COMPILER_RESOURCE].raw
        cold = self.snapshots[self.directory / COLD_RESOURCE].raw
        _require(sha256(compiler).hexdigest() == value['compiler_sha256']
                 and sha256(cold).hexdigest() == value['cold_report_sha256'],
                 'SQLite package compiler/cold records differ')
        from .hia_sqlite_cold_admission import (
            CONTRACT_SOURCE, METADATA_SOURCE, AUTHORITY_SOURCE, admit_installed_cold,
            ORIGINAL_ADMISSION_SHA256, ORIGINAL_OBSERVER_SHA256,
        )
        def source_bytes(name):
            return self.snapshots[self.directory / '_data' / name].raw
        _require(sha256(source_bytes('tools/hia_native_cold_admission.py')).hexdigest()
                     == ORIGINAL_ADMISSION_SHA256
                 and sha256(source_bytes('tools/generate_hia_native_observer.py')).hexdigest()
                     == ORIGINAL_OBSERVER_SHA256,
                 'SQLite package cold reader/reference source relationship differs')
        self.cold_sources = admit_installed_cold(
            compiler, cold, contract_bytes=source_bytes(CONTRACT_SOURCE),
            metadata_bytes=source_bytes(METADATA_SOURCE),
            authority_bytes=source_bytes(AUTHORITY_SOURCE))
        for name, expected in value['sources'].items():
            if name in self.cold_sources or Path(name).suffix in ('.hepta', '.S', '.s', '.inc', '.hiastd'):
                _require(self.cold_sources.get(name) == expected['sha256'],
                         'SQLite native dependency is outside its actual cold: ' + name)
        self.manifest = self.directory / CONNECTION_RESOURCE
        raw = self.snapshots[self.manifest].raw
        self.connection = json.loads(raw, object_pairs_hook=_pairs)
        self.verify_build(self.manifest, raw)
        self.role_manifests = {}
        for role, source in ROLE_SOURCES.items():
            name = DIRECTORY + '/' + role + '/manifest.json'
            metadata = json.loads(self.snapshots[self.directory / name].raw,
                                  object_pairs_hook=_pairs)
            body = self.snapshots[self.directory / DIRECTORY / role / 'image.bin'].raw
            _require(type(metadata) is dict and set(metadata) == {
                'schema', 'source_sha256', 'image_path', 'image_sha256', 'compiler_sha256'}
                and metadata['schema'] == ROLE_SCHEMAS[role]
                and metadata['image_path'] == 'image.bin'
                and metadata['image_sha256'] == sha256(body).hexdigest()
                and metadata['source_sha256'] == value['sources'][source]['sha256']
                and metadata['source_sha256'] == self.cold_sources.get(source)
                and metadata['compiler_sha256'] == value['compiler_sha256'],
                'SQLite package control image binding differs: ' + role)
            self.role_manifests[role] = metadata
        self.verify_unchanged()

    def _resource(self, name, expected):
        _require(type(expected) is dict and set(expected) == {'bytes', 'sha256'}
                 and type(expected['bytes']) is int and expected['bytes'] > 0
                 and _hash_pin(expected['sha256']), 'invalid SQLite resource pin')
        path = self.directory / name
        _require(path.resolve(strict=True) == path,
                 'SQLite package resource has a symbolic path: ' + name)
        captured = _read(path, expected['bytes'])
        _require(len(captured.raw) == expected['bytes']
                 and sha256(captured.raw).hexdigest() == expected['sha256'],
                 'SQLite package source/image bytes differ: ' + name)
        _recorded(self.records, 'hepta/' + name, captured.raw)
        self.snapshots[path] = captured

    def verify_build(self, manifest, raw):
        _require(os.getpid() == self.creator,
                 'SQLite package capture belongs to its creator process')
        _require(Path(manifest).absolute() == self.manifest
                 and raw == self.snapshots[self.manifest].raw,
                 'SQLite connection belongs to another captured package')
        value = json.loads(raw, object_pairs_hook=_pairs)
        _require(value.get('schema') == BUILD_SCHEMA
                 and value.get('status') == BUILD_STATUS
                 and value.get('closed_platform_effect_abi') == 6
                 and value.get('current_source_cold_qualified') is False
                 and value.get('current_source_contract_validated') is False
                 and value.get('native_source_cold_qualified') is True
                 and value.get('host_package_is_native_qualified') is False
                 and value.get('compiler_sha256') == self.value['compiler_sha256']
                 and value.get('cold_report_sha256') == self.value['cold_report_sha256']
                 and value.get('compiler_source_manifest') == self.cold_sources,
                 'SQLite connection lacks its distinct native/package source admission')
        custody = value.get('package_input_custody')
        _require(type(custody) is dict
                 and custody.get('schema') == 'hepta.hia.native-package-source-custody.v1'
                 and all(custody.get(name) == self.value[name] for name in (
                     'cold_source_head', 'host_source_head', 'host_source_tree',
                     'compiler_sha256', 'cold_report_sha256'))
                 and custody.get('host_package_is_native_qualified') is False,
                 'SQLite package does not bind its actual construction source')
        expected_executable = self.value['resources'][DIRECTORY + '/connection/hia-sqlite-connection']
        _require(value.get('executable_path') == 'hia-sqlite-connection'
                 and value.get('executable_bytes') == expected_executable['bytes']
                 and value.get('executable_sha256') == expected_executable['sha256']
                 and type(value.get('images')) is dict and set(value['images']) == set(IMAGE_LABELS),
                 'SQLite package executable or image inventory differs')
        for label in IMAGE_LABELS:
            expected = self.value['resources'][DIRECTORY + '/connection/' + label + '.image']
            _require(value['images'][label] == {'path': label + '.image', **expected},
                     'SQLite package component image differs: ' + label)
        from .hia_sqlite_connection_native import RUNTIME_SOURCES
        _require(all(value.get('runtime_source_sha256', {}).get(name)
                     == self.cold_sources.get(name)
                     == self.value['sources'][name]['sha256'] for name in RUNTIME_SOURCES),
                 'SQLite connection HIA sources are outside its actual cold domain')

    def _verify_executed(self):
        from .hia_loaded_source import loaded_source_identity
        observed = loaded_source_identity(__name__, EXECUTED_MODULES)
        _require(all(observed[name] == self.value['sources']['hepta/' + name]['sha256']
                     for name in observed),
                 'SQLite package executing adapters differ from captured source')

    def check_identity(self):
        from .hia_native_helpers import _SCOPE_OWNER, _check_scope_owner
        _check_scope_owner()
        _require(_SCOPE_OWNER is None, 'SQLite package default cannot enter another Worker scope')
        _require(os.getpid() == self.creator,
                 'SQLite package capture belongs to its creator process')
        fields = ('st_dev', 'st_ino', 'st_size', 'st_mtime_ns', 'st_ctime_ns',
                  'st_mode', 'st_uid', 'st_nlink')
        for path, captured in self.snapshots.items():
            info = path.lstat()
            _require(tuple(getattr(info, name) for name in fields) == captured.identity,
                     'SQLite package identity changed: ' + str(path))

    def verify_unchanged(self):
        self.check_identity()
        self._verify_executed()
        _require(os.getpid() == self.creator,
                 'SQLite package capture belongs to its creator process')
        for path, captured in self.snapshots.items():
            _require(_read(path, len(captured.raw)) == captured,
                     'installed SQLite package changed: ' + str(path))
        _require(_read(SELF_PATH, len(SELF_BYTES)).raw == SELF_BYTES,
                 'executed SQLite default source changed')

    def image(self, role):
        from .hia_store_lifecycle_native import NativeStoreLifecycleImage
        from .hia_execution_budget_native import NativeExecutionBudgetImage
        self.verify_unchanged()
        factory = {'lifecycle': NativeStoreLifecycleImage,
                   'budget': NativeExecutionBudgetImage}[role]
        raw = self.snapshots[self.directory / DIRECTORY / role / 'image.bin'].raw
        result = factory(raw, self.role_manifests[role]['image_sha256'])
        self.verify_unchanged()
        return result


def capture_default_package():
    directory = SELF_PATH.parent
    bundle_path = directory / BUNDLE_RESOURCE
    record_path = _record_path(directory)
    try:
        record = _read(record_path, 64 << 20)
    except FileNotFoundError:
        _require(not os.path.lexists(bundle_path.parent),
                 'SQLite default resources lack their installed RECORD')
        return None
    records = _records(record.raw)
    declared = [name for name in records if name.startswith('hepta/' + DIRECTORY + '/')]
    try:
        bundle = _read(bundle_path, 64 << 20)
    except FileNotFoundError:
        _require(not declared and not os.path.lexists(bundle_path.parent),
                 'installed SQLite default declaration is missing')
        return None
    expected = {'hepta/' + name for name in (*resource_names(), BUNDLE_RESOURCE)}
    _require(set(declared) == expected,
             'installed SQLite default has missing or extra recorded resources')
    return PackageSqliteCapture(directory, record, bundle)


class _DefaultLifecycleFrame(LifecycleFrame):
    def __init__(self, image, mode, store, root, binding):
        self._sqlite_binding = binding
        super().__init__(image, mode, store, root)

    def effect(self, port):
        binding = self._sqlite_binding
        if port == 1:
            result = super().effect(port)
            if self.budget_admission is None:
                self.budget_admission = binding['budget']
            return result
        if port != 23:
            return super().effect(port)
        binding['package'].verify_unchanged()
        ns = self.namespace
        from contextlib import nullcontext
        claim = ns['_claim_state_directory'] if self.live_namespace else None
        with nullcontext() if claim is None else claim(self.store.root):
            if claim is not None and ns['os'].path.lexists(self.store.root / 'store' / 'namespace.bin'):
                ns['reject']('E_HIA_STORE',
                             'this state root belongs to the explicitly selected native Store')
            # Evidence is a private transport output, created only at the
            # existing connect effect. It supplies no DB/path authority.
            temporary = Path(tempfile.mkdtemp(prefix='hia-sqlite-connection-'))
            binding['temporary'] = temporary
            info = temporary.lstat()
            binding['temporary_identity'] = (info.st_dev, info.st_ino)
            from .hia_sqlite_connection_selection import NativeSqliteSelection
            selection = NativeSqliteSelection(binding['package'].manifest,
                evidence=temporary, _package_custody=binding['package'])
            binding['selection'] = selection
            self.store.db = selection.connect(self.database, isolation_level=None,
                                               timeout=10, check_same_thread=False)


def _binding(store):
    with _BINDING_LOCK:
        value = _BINDINGS.get(id(store))
        return value[1] if value is not None and value[0]() is store else None


def _bind(store, value):
    key = id(store)
    def released(reference):
        with _BINDING_LOCK:
            current = _BINDINGS.get(key)
            if current is not None and current[0] is reference:
                del _BINDINGS[key]
    with _BINDING_LOCK:
        _require(_binding(store) is None, 'Store already has a SQLite package owner')
        _BINDINGS[key] = (weakref.ref(store, released), value)


def _retire_transport_files(binding):
    temporary = binding.get('temporary')
    if temporary is None:
        return
    info = temporary.lstat()
    _require(stat.S_ISDIR(info.st_mode)
             and (info.st_dev, info.st_ino) == binding['temporary_identity'],
             'SQLite transport output directory changed before retirement')
    shutil.rmtree(temporary)
    binding.pop('temporary')
    binding.pop('temporary_identity')


def initialize_default_agent_store(store, root):
    # Package defaults cannot add executables to a Worker-owned helper scope.
    # Select before capturing a package; a selected package still keeps all of
    # PackageSqliteCapture's strict owner, source and installed RECORD checks.
    from .hia_native_helpers import _SCOPE_OWNER, _check_scope_owner
    _check_scope_owner()
    if _SCOPE_OWNER is not None:
        return False
    package = capture_default_package()
    if package is None:
        return False
    from .hia_store_lifecycle_native import NativeStoreLifecycleOwner
    from .hia_store_lifecycle_selection import capture_store_lifecycle, bind_store_lifecycle
    owner = capture_store_lifecycle()
    if owner is None:
        owner = NativeStoreLifecycleOwner(package.image('lifecycle'))
    binding = {'package': package, 'owner': owner,
               'budget': package.image('budget'), 'closed': False}
    bind_store_lifecycle(store, owner)
    _bind(store, binding)
    import sqlite3
    store.database_error = sqlite3.Error
    store._native_backend = False
    store._artifact_code = store._capture_code = None
    owner.check_store(store)
    frame = _DefaultLifecycleFrame(owner.image, 1, store, root, binding)
    try:
        frame.finish()
        package.verify_unchanged()
    except BaseException:
        # The original HIA lifecycle decides whether the connection can close.
        # An unconfirmed frame retains its existing resource custody.
        connection = getattr(store, 'db', None)
        transport = getattr(connection, '_transport', None)
        if transport is None or transport._closed:
            _retire_transport_files(binding)
        raise
    return True


def close_default_agent_store(store):
    binding = _binding(store)
    if binding is None:
        return False
    package, owner = binding['package'], binding['owner']
    package.verify_unchanged()
    owner.check_store(store)
    frame = _DefaultLifecycleFrame(owner.image, 2, store, None, binding)
    frame.finish()
    package.verify_unchanged()
    binding['closed'] = True
    _retire_transport_files(binding)
    return True

# Retain this module's executing code and source for installed-package admission.
from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
