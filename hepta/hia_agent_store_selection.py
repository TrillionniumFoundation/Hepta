"""Explicit operator selection of one independent native HIA journal namespace.

Unselected callers keep SQLite. Selection never imports or migrates an existing
SQLite or unbound historical Store, and a native failure never selects SQLite.
The default import path remains portable; Linux process imports are lazy.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import stat

PROFILE = 'hia.agent-store-native-linux-x86_64.v1'
SCHEMA = 'hepta.hia.agent-store-selection.v1'
NAMESPACE = 'hepta.hia.agent-store-native-namespace.v1'
BINDING = '.hia-native-store.json'
MANIFEST = 'native-store-manifest.json'
FILES = {
    'hia-agent-store': '133d2faea38dca23389eaaa3e1616c8b3231cc93f3269738a9b35bd566e2041e',
    'hia-agent-store-init': '091475d6bb521c69541a10438f45fe17a28c58a36c6f3046c439516e6d0bd6e2',
    'module-0.bin': 'dfc3c6707417f5c2f072b5928f3ad2807e7a9f9b52b46b9c9ba17779abdafd9d',
    'module-1.bin': '1f9e39e9bed039f96aed1dc2aa11888a8a8571dfc3c3532fbb7eeed64071b338',
    'module-2.bin': '42c32ac46151bdc95ccc68b38e19b50cfeaa69416f376eed7935ffaef8781cf6',
    'module-3.bin': 'df0d20a814381c3a5a7b733e2c99bb66b6f7ad13c63a73ca6b44213644d18a39',
}
_SELECTED = ContextVar('hia_native_store_selection', default=None)


def _wire(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def manifest_value():
    return {'schema': SCHEMA, 'profile': PROFILE, 'namespace': NAMESPACE, 'files': dict(FILES)}


def selected_native_store():
    return _SELECTED.get()


def _pairs(values):
    result = {}
    for key, value in values:
        if key in result:
            raise ValueError('duplicate native Store manifest field')
        result[key] = value
    return result


def _directory(path):
    info = path.lstat()
    if (path != path.resolve(strict=True) or not stat.S_ISDIR(info.st_mode)
            or info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o500):
        raise ValueError('native Store selection requires an owned canonical sealed directory')
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_mtime_ns, info.st_ctime_ns)


class NativeStoreSelection:
    def __init__(self, manifest, expected_sha256):
        if (platform.system() != 'Linux' or platform.machine().lower() not in ('x86_64', 'amd64')
                or not hasattr(os, 'memfd_create')):
            raise ValueError('native Store requires Linux x86-64 with sealed memfd execution')
        if type(expected_sha256) is not str or re.fullmatch('[0-9a-f]{64}', expected_sha256) is None:
            raise ValueError('native Store requires an exact operator manifest SHA256')
        self.path = Path(manifest)
        if (not self.path.is_absolute() or self.path != self.path.resolve(strict=True)
                or self.path.name != MANIFEST):
            raise ValueError('native Store requires its canonical absolute manifest path')
        self.directory = self.path.parent
        self.directory_identity = _directory(self.directory)
        from .hia_native_helpers import _read
        self.manifest = _read(self.path, 16384)
        self.manifest_sha256 = sha256(self.manifest.raw).hexdigest()
        value = json.loads(self.manifest.raw, object_pairs_hook=_pairs)
        if self.manifest_sha256 != expected_sha256 or value != manifest_value():
            raise ValueError('native Store manifest pin, profile or complete image inventory differs')
        if set(os.listdir(self.directory)) != {MANIFEST, *FILES}:
            raise ValueError('native Store release contains an unexpected or missing member')
        self.images = {}
        for name, expected in FILES.items():
            captured = _read(self.directory / name, 2 << 20)
            if sha256(captured.raw).hexdigest() != expected:
                raise ValueError('native Store release image differs: ' + name)
            self.images[name] = captured
        self.images['engine'] = self.images['hia-agent-store']
        self.binding = _wire({'schema': NAMESPACE, 'profile': PROFILE,
                              'selection_sha256': self.manifest_sha256})
        self.check()

    def identity(self):
        self.check()
        return {'profile': PROFILE, 'namespace': NAMESPACE,
                'manifest_sha256': self.manifest_sha256}

    def check(self):
        from .hia_native_helpers import _read
        from .hia_agent_store_native import StoreProtocolError
        try:
            if (_directory(self.directory) != self.directory_identity
                    or set(os.listdir(self.directory)) != {MANIFEST, *FILES}):
                raise ValueError('native Store release directory changed')
            for original in (self.manifest, *(self.images[name] for name in FILES)):
                current = _read(original.path, 2 << 20)
                if current.identity != original.identity or current.raw != original.raw:
                    raise ValueError('native Store selected bytes or custody changed')
        except (ValueError, OSError) as error:
            raise StoreProtocolError('native Store selection changed; no fallback') from error

    def check_namespace(self, root, expected=None):
        from .hia_native_helpers import _read
        from .hia_agent_store_native import StoreProtocolError
        try:
            captured = _read(root / BINDING, 16384)
            if (captured.raw != self.binding
                    or (expected is not None and captured.identity != expected.identity)):
                raise ValueError('native Store namespace binding differs')
        except (ValueError, OSError) as error:
            raise StoreProtocolError('native Store requires its original bound namespace') from error
        return captured


@contextmanager
def native_store_scope(manifest=None, manifest_sha256=None):
    if (manifest is None) != (manifest_sha256 is None):
        raise ValueError('native Store selection needs both manifest and operator SHA256')
    if manifest is None:
        yield None
        return
    if selected_native_store() is not None:
        raise ValueError('native Store selection cannot be nested or replaced')
    if any(name.startswith('HEPTA_HIA_') for name in os.environ):
        raise ValueError('native Store profile does not authorize ambient native helper selectors')
    selection = NativeStoreSelection(manifest, manifest_sha256)
    token = _SELECTED.set(selection)
    try:
        yield selection
    finally:
        _SELECTED.reset(token)


def initialize_agent_store(store, root, selection):
    """Open only a new or identically bound namespace under one directory lock."""
    import fcntl
    from threading import RLock
    from .hia_agent_store_native import NativeStoreConnection, StoreProtocolError, initialize_store
    from .hia_execution_budget import admitted_execution_budget, execution_budget_store
    from .hia_native_helpers import native_helpers_identity
    if admitted_execution_budget() is not None or native_helpers_identity():
        raise ValueError('native Store cannot use SQLite-specific or independently selected helpers')
    selection.check()
    supplied = Path(root)
    if not supplied.is_absolute() or supplied != supplied.resolve():
        raise ValueError('native Store state root must be an absolute canonical path')
    supplied.mkdir(mode=0o700, parents=True, exist_ok=True)
    parent = os.open(supplied, os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_RDONLY)
    store.root, store.native_store_selection = supplied, selection
    store.lock = RLock()
    store.db = None
    try:
        fcntl.flock(parent, fcntl.LOCK_EX)
        info = os.fstat(parent)
        if (info.st_uid != os.geteuid() or stat.S_IMODE(info.st_mode) != 0o700
                or (info.st_dev, info.st_ino) != (supplied.stat().st_dev, supplied.stat().st_ino)):
            raise ValueError('native Store state root must remain owned private ordinary state')
        entries = set(os.listdir(parent))
        fresh = BINDING not in entries
        if fresh:
            if entries - {'artifacts'}:
                raise ValueError('native Store refuses SQLite, unbound historical or partial state')
            if 'artifacts' in entries:
                artifact_fd = os.open('artifacts', os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY,
                                      dir_fd=parent)
                try:
                    artifact_info = os.fstat(artifact_fd)
                    if (artifact_info.st_uid != os.geteuid()
                            or stat.S_IMODE(artifact_info.st_mode) != 0o700
                            or os.listdir(artifact_fd)):
                        raise ValueError('native Store refuses retained or nonprivate artifacts')
                finally:
                    os.close(artifact_fd)
            # Bind the operator's selection before the native initializer can
            # publish. A death after publication therefore leaves identified
            # generation-zero state, never an implicitly migrated old store.
            fd = os.open(BINDING, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_CLOEXEC | os.O_NOFOLLOW,
                         0o400, dir_fd=parent)
            with os.fdopen(fd, 'wb') as stream:
                stream.write(selection.binding)
                stream.flush()
                os.fsync(stream.fileno())
            os.fsync(parent)
            entries.add(BINDING)
        elif entries - {BINDING, 'store', 'artifacts'}:
            raise ValueError('native Store namespace contains incompatible state')
        selection.check_namespace(supplied)
        if 'store' not in entries:
            initialize_store(supplied, parent, selection.images['hia-agent-store-init'].raw)
        store.artifacts = supplied / 'artifacts'
        store.artifacts.mkdir(mode=0o700, exist_ok=True)
        artifact_info = store.artifacts.lstat()
        if (not stat.S_ISDIR(artifact_info.st_mode) or artifact_info.st_uid != os.geteuid()
                or stat.S_IMODE(artifact_info.st_mode) != 0o700):
            raise ValueError('native Store artifacts must remain an owned private directory')
        store.db = NativeStoreConnection(supplied, selection, lock=store.lock)
        from .hia_agent_store_owned import OwnedStoreConnection
        store.db = OwnedStoreConnection(store.db, fresh)
        store.execution_budgets = execution_budget_store(store, None)
        selection.check()
    except BaseException:
        if store.db is not None:
            store.db.close()
        raise
    finally:
        os.close(parent)
