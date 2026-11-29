"""Explicit ordinary AgentStore selection for the HIA SQLite connection.

This selector does not substitute global providers. Existing lifecycle images
keep their original policy and ports; only the actual connection operation uses
this captured native build. All other ordinary Store methods remain unchanged.
"""
from __future__ import annotations
import os
from pathlib import Path
import stat
import threading

from .hia_sqlite_connection_native import _BuildInputs, NativeSqliteConnection
from .hia_store_lifecycle_native import LifecycleFrame, StoreLifecycleUnknown


class NativeSqliteSelection:
    def __init__(self, manifest, *, evidence, allow_development=False, _package_custody=None):
        if type(allow_development) is not bool:
            raise TypeError('development selection must be explicit')
        self._admitted = _BuildInputs(manifest, allow_development=allow_development,
                                      package_custody=_package_custody)
        self._package_custody = _package_custody
        self.manifest = self._admitted._manifest
        self.evidence = Path(evidence).absolute()
        self.allow_development = allow_development
        self._creator = os.getpid()
        self._lock = threading.RLock()
        self._serial = 0

    def check(self):
        if os.getpid() != self._creator:
            raise ValueError('SQLite selection belongs to its creator process')
        current = _BuildInputs(self.manifest, allow_development=self.allow_development,
                               package_custody=self._package_custody)
        original = self._admitted
        if (current._manifest_bytes != original._manifest_bytes
                or current.binary != original.binary
                or current.binary_identity != original.binary_identity
                or current.dependency_identities != original.dependency_identities
                or current._captured_sources != original._captured_sources):
            raise ValueError('selected SQLite build changed')
        return current

    def connect(self, database, *, isolation_level=None, timeout=10, check_same_thread=False):
        if isolation_level is not None or type(timeout) is not int or timeout != 10 or check_same_thread is not False:
            raise ValueError('ordinary AgentStore connection parameters differ')
        self.check()
        with self._lock:
            self.evidence.mkdir(mode=0o700, parents=True, exist_ok=True)
            info = self.evidence.lstat()
            if (not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid()
                    or info.st_mode & 0o077):
                raise ValueError('connection evidence requires an owned private directory')
            selected = self.evidence / ('connection-%08d' % self._serial)
            self._serial += 1
        return NativeSqliteConnection(self.manifest, database, evidence=selected,
            allow_development=self.allow_development,
            _expected_manifest=self._admitted._manifest_bytes,
            _package_custody=self._package_custody)


class _SelectedLifecycleFrame(LifecycleFrame):
    def __init__(self, image, store, root, selection):
        if type(selection) is not NativeSqliteSelection:
            raise TypeError('ordinary SQLite requires its captured selection')
        self._connection_selection = selection
        super().__init__(image, 1, store, root)

    def effect(self, port):
        if port != 23:
            return super().effect(port)
        # This is the original single connection effect under the same actual
        # state-root claim. The HIA lifecycle still determines when it occurs.
        ns = self.namespace
        connect = self._connection_selection.connect
        claim = ns['_claim_state_directory'] if self.live_namespace else None
        from contextlib import nullcontext
        with nullcontext() if claim is None else claim(self.store.root):
            if claim is not None and ns['os'].path.lexists(self.store.root / 'store' / 'namespace.bin'):
                ns['reject']('E_HIA_STORE', 'this state root belongs to the explicitly selected native Store')
            self.store.db = connect(self.database, isolation_level=None, timeout=10, check_same_thread=False)


def initialize_agent_store(store, root, selection, *, native_store=None):
    from . import hia_agent_store as ordinary
    from .hia_store_lifecycle_selection import capture_store_lifecycle, bind_store_lifecycle
    if type(selection) is not NativeSqliteSelection:
        raise TypeError('ordinary SQLite requires an explicit captured selection')
    if native_store is not None:
        ordinary.reject('E_HIA_STORE', 'native Store and native SQLite are distinct state domains')
    selection.check()
    owner = capture_store_lifecycle()
    bind_store_lifecycle(store, owner)
    if owner is None:
        with ordinary._store_resource_scope(store):
            return ordinary._NATIVE_STORE_INITIALIZE_REFERENCE(store, root, native_sqlite=selection)
    import sqlite3
    store.database_error = sqlite3.Error
    store._native_backend = False
    store._artifact_code = store._capture_code = None
    owner.check_store(store)
    frame = _SelectedLifecycleFrame(owner.image, store, root, selection)
    if type(frame) is not _SelectedLifecycleFrame or frame.image is not owner.image:
        raise StoreLifecycleUnknown('selected SQLite lifecycle belongs to a different owner')
    del store, root, selection
    return frame.finish()

# Retain this module's executing code and source for installed-package admission.
from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
