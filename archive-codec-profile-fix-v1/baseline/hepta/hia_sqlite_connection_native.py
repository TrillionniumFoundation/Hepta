"""Captured-value transport for the separate ordinary SQLite connection owner.

SQL matching, binding, stepping, transaction state, row extents and affected-row
observations are performed by HIA. This adapter does not open SQLite. It provides
the fixed DB-API-shaped vocabulary used by AgentStore; it is not a general SQL
or arbitrary cursor provider. Development selection must remain explicit.
"""
from __future__ import annotations
from hashlib import sha256
import fcntl
import json
import os
from pathlib import Path
import sqlite3
import stat
import struct
import subprocess
import threading

from .hia_agent_store import AgentRejected, _agent_resource_path
from . import hia_sqlite_store_native as previous

SCHEMA = 'hepta.hia.sqlite-connection-build.v1'
REQUEST_MAGIC = int.from_bytes(b'HIASQCQ2', 'little')
EVENT_MAGIC = int.from_bytes(b'HIASQCE2', 'little')
EFFECT_MAGIC = int.from_bytes(b'HIASQCF2', 'little')
READY = b'HIASQCK2'
ROWS = b'HIASQRS2'
GROW = b'HIASQCG2'
HEADER, WORD, TRACE = previous.HEADER, previous.WORD, previous.TRACE
RUNTIME_SOURCES = (
    'examples/hia_bootstrap/sqlite_connection.hepta',
    'examples/hia_bootstrap/json_canonical.hepta',
    'examples/hia_bootstrap/sqlite_agent_transaction.hepta',
    'examples/hia_bootstrap/sqlite_rollback_policy.hepta',
    'examples/hia_bootstrap/agent_journal.hepta',
    'examples/hia_bootstrap/sha256_stream.hepta',
    'examples/hia_bootstrap/json_preflight.hepta',
    'examples/hia_bootstrap/agent_data_json.hepta',
    'examples/hia_bootstrap/agent_binary64.hepta',
)
REQUIRED_SOURCE_NAMES = (
    'tools/generate_hia_sqlite_store.py',
    'examples/hia_bootstrap/sqlite_store.hepta',
    'examples/hia_bootstrap/sqlite_agent_transaction.hepta',
    'examples/hia_bootstrap/sqlite_rollback_policy.hepta',
    'tools/generate_hia_agent_data_json.py',
    'tools/generate_hia_worker_request.py',
    'tools/generate_hia_json_preflight.py',
    'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json',
    'examples/hia_bootstrap/agent_journal.hepta',
    'tools/generate_hia_agent_journal.py',
    'tools/hia_sqlite_platform.S',
    'tools/build_hia_sqlite_store.py',
    'hepta/hia_sqlite_store_native.py',
    'tests/test_hia_sqlite_store.py',
    'tests/test_hia_sqlite_store_integration.py',
    'docs/HIA_SQLITE_PLATFORM.md',
    'examples/hia_bootstrap/json_canonical.hepta',
    'tools/generate_hia_json_canonical.py',
    'tools/generate_hia_json_decode.py',
    'examples/hia_bootstrap/sha256_stream.hepta',
    'tools/generate_hia_sha256_stream.py',
    'tools/generate_hia_sha256.py',
    'examples/hia_bootstrap/json_preflight.hepta',
    'examples/hia_bootstrap/agent_data_json.hepta',
    'examples/hia_bootstrap/agent_binary64.hepta',
    'tools/generate_hia_agent_binary64.py',
    'tools/generate_hia_sqlite_connection.py',
    'tools/hia_sqlite_connection_source.py.txt',
    'tools/generate_hia_sqlite_connection_platform.py',
    'tools/hia_sqlite_connection_platform.S',
    'tools/build_hia_sqlite_connection.py',
    'examples/hia_bootstrap/sqlite_connection.hepta',
    'docs/HIA_SQLITE_CONNECTION_CATALOG.json',
    'hepta/hia_sqlite_connection_native.py',
    'hepta/hia_agent_store_native.py',
    'hepta/hia_agent_store.py',
    'hepta/hia_execution_budget.py',
    'hepta/hia_store_lifecycle_native.py',
    'hepta/hia_execution_budget_native.py',
    'hepta/hia_sqlite_connection_selection.py',
    'tests/test_hia_sqlite_connection.py',
    'tests/test_hia_sqlite_agent_store_connection.py',
    'docs/HIA_SQLITE_CONNECTION.md',
)


def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError('duplicate native connection metadata field')
        result[key] = value
    return result


def packet(operation, fields=(), *, role=0):
    fields = tuple(bytes(value) for value in fields)
    size = sum(map(len, fields))
    words = (REQUEST_MAGIC, operation, 0, 0, 0, 0, 0, 0, role, 0, 0, 0,
             size, len(fields), 0, 0)
    return HEADER.pack(*words) + b''.join(WORD.pack(len(raw)) for raw in fields) + b''.join(fields)


def trace_records(raw):
    cursor, result = 0, []
    while cursor < len(raw):
        if len(raw) - cursor < 16:
            raise ValueError('truncated connection trace')
        kind, size = TRACE.unpack_from(raw, cursor)
        cursor += 16
        if size > len(raw) - cursor:
            raise ValueError('connection trace frame exceeds its extent')
        body = raw[cursor:cursor + size]
        cursor += size
        if kind == 5:
            if size != 64:
                raise ValueError('connection growth frame differs')
            fields = struct.unpack('<8s7Q', body)
            if (fields[0:2] != (GROW, 1) or fields[6:] != (0, 0)
                    or fields[2] < fields[4] or fields[3] < fields[5]
                    or fields[2:4] == fields[4:6]):
                raise ValueError('connection growth receipt is not strict')
            result.append({'kind': kind, 'size': size, 'growth': fields, 'raw': body})
            continue
        if kind not in (1, 2, 3, 4):
            raise ValueError('unknown connection trace kind')
        magic = REQUEST_MAGIC if kind == 1 else EVENT_MAGIC if kind == 3 else EFFECT_MAGIC
        words, fields = previous.decode_packet(body, magic)
        result.append({'kind': kind, 'size': size, 'words': words, 'fields': fields, 'raw': body})
    return result


class _BuildInputs:
    """Capture the complete fixed native build before any database effects."""
    def __init__(self, manifest, *, allow_development=False, package_custody=None):
        self._manifest=Path(manifest).absolute()
        self._manifest_bytes=self._manifest.read_bytes()
        metadata=json.loads(self._manifest_bytes,object_pairs_hook=_pairs)
        package_schema = 'hepta.hia.sqlite-connection-native-package-build.v1'
        if metadata.get('schema') == package_schema:
            from .hia_sqlite_default import PackageSqliteCapture
            if type(package_custody) is not PackageSqliteCapture or allow_development:
                raise ValueError('packaged SQLite requires its actual installed package custody')
            package_custody.verify_build(self._manifest, self._manifest_bytes)
            package_custody.verify_unchanged()
        else:
            if package_custody is not None:
                raise ValueError('ordinary component cannot borrow package source custody')
            if metadata.get('schema')!=SCHEMA or metadata.get('closed_platform_effect_abi')!=6:
                raise ValueError('unknown native SQLite store build')
            development=metadata.get('current_source_cold_qualified') is False
            if development:
                if not allow_development or metadata.get('status')!='DEVELOPMENT_NATIVE_SQLITE_CONNECTION_BUILT':
                    raise ValueError('development SQLite store is not a qualified distribution')
            elif (metadata.get('current_source_cold_qualified') is not True
                  or metadata.get('status')!='SOURCE_QUALIFIED_NATIVE_SQLITE_CONNECTION_BUILT'):
                raise ValueError('platform build has no explicit source admission')
        for name in RUNTIME_SOURCES:
            path = _agent_resource_path(name)
            if previous._hash(path.read_bytes())!=metadata.get('runtime_source_sha256',{}).get(name):
                raise ValueError('platform runtime source differs from build')
        sources = metadata.get('source_manifest')
        if type(sources) is not dict or set(sources) != set(REQUIRED_SOURCE_NAMES):
            raise ValueError('connection source closure is incomplete')
        self._captured_sources = {}
        for source, digest in sources.items():
            path = _agent_resource_path(source)
            info = path.lstat()
            raw = path.read_bytes()
            after = path.lstat()
            if (not stat.S_ISREG(info.st_mode) or info.st_mode & 0o022
                    or (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
                    != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
                    or sha256(raw).hexdigest() != digest):
                raise ValueError('connection captured source differs: ' + source)
            self._captured_sources[source] = (path, raw)
        catalog_raw = self._captured_sources['docs/HIA_SQLITE_CONNECTION_CATALOG.json'][1]
        if sha256(catalog_raw).hexdigest() != metadata.get('catalog_sha256'):
            raise ValueError('connection catalog bytes differ')
        self.catalog = json.loads(catalog_raw, object_pairs_hook=_pairs)
        if (self.catalog.get('schema') != 'hepta.hia.sqlite-connection-catalog.v1'
                or self.catalog.get('module_sha256') != metadata['runtime_source_sha256'][RUNTIME_SOURCES[0]]):
            raise ValueError('connection catalog image source differs')
        name=metadata.get('executable_path')
        if type(name) is not str or Path(name).name!=name:
            raise ValueError('platform executable is not a local build member')
        expected={'bytes':metadata['executable_bytes'],'sha256':metadata['executable_sha256']}
        binary,self.binary_identity=previous._pin_file(self._manifest.parent/name,expected)
        dependencies=metadata.get('system_dependencies')
        if type(dependencies) is not dict or not dependencies:
            raise ValueError('platform system dependencies are not bound')
        self.dependency_identities={}
        for path,item in dependencies.items():
            _,identity=previous._pin_file(path,item)
            self.dependency_identities[path]=identity
        self.metadata=metadata
        self.binary = binary
        self._package_custody = package_custody


class _Transport(previous.NativeSqliteStore):
    """One admitted child and one serialized HIA authority for both DB roles."""
    def __init__(self,manifest,database,*,evidence,allow_development=False,expected_manifest=None,
                 package_custody=None):
        self._lock=threading.RLock()
        self._owner_pid=os.getpid()
        self.process=None
        self._closed=False
        admitted = _BuildInputs(manifest, allow_development=allow_development,
                                package_custody=package_custody)
        self._package_custody = package_custody
        if expected_manifest is not None and admitted._manifest_bytes != expected_manifest:
            raise ValueError('selected connection manifest changed before startup')
        for name in ('_manifest', '_manifest_bytes', '_captured_sources', 'catalog',
                     'binary_identity', 'dependency_identities', 'metadata'):
            setattr(self, name, getattr(admitted, name))
        binary = admitted.binary
        # No state-root/DB existence/mode/row check occurs in this host adapter.
        # Those observations and decisions belong to the native protocol.
        self.database=os.fsencode(Path(database).absolute())
        evidence=Path(evidence).absolute()
        evidence.mkdir(mode=0o700)
        self.evidence=evidence
        self._trace=(evidence/'native-trace.bin').open('xb')
        fd=os.memfd_create('hia-sqlite-platform',os.MFD_CLOEXEC|os.MFD_ALLOW_SEALING)
        try:
            position=0
            while position<len(binary):
                position+=os.write(fd,binary[position:])
            os.fchmod(fd,0o500)
            seals=sum(getattr(fcntl,name,value) for name,value in
                      (('F_SEAL_SEAL',1),('F_SEAL_SHRINK',2),
                       ('F_SEAL_GROW',4),('F_SEAL_WRITE',8)))
            fcntl.fcntl(fd,getattr(fcntl,'F_ADD_SEALS',1033),seals)
            if fcntl.fcntl(fd,getattr(fcntl,'F_GET_SEALS',1034))&seals!=seals:
                raise ValueError('platform executable is not completely sealed')
            self.process=subprocess.Popen(['/proc/self/fd/'+str(fd)],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self._trace,
                pass_fds=(fd,),cwd=evidence,
                env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8'})
            if self._read_exact(8)!=READY:
                raise ValueError('native platform loader handshake differs')
            self.child_identity=previous._child_identity(self.process.pid)
            self._observe_dependencies()
            self._exchange(packet(0,(self.database,)))
        except BaseException as error:
            try:
                if self.process is not None and self.process.poll() is None:
                    self.close()
                else:
                    self._abort()
            except BaseException as cleanup:
                error.add_note('native constructor resource cleanup: '+repr(cleanup))
                self._abort()
            raise
        finally:
            os.close(fd)
        self._sequence=0


    def _check(self):
        super()._check()
        if self._package_custody is not None:
            self._package_custody.check_identity()

    def _verify_sources(self):
        if self._package_custody is not None:
            self._package_custody.verify_unchanged()
        for name, (path, raw) in self._captured_sources.items():
            if path.read_bytes() != raw:
                raise ValueError('connection source changed: ' + name)

    def _exchange(self, raw):
        self._check()
        self._write(raw)
        size = WORD.unpack(self._read_exact(8))[0]
        returned = self._read_exact(size)
        words, fields = previous.decode_packet(returned, EFFECT_MAGIC)
        if words[1] != 0 or words[4:8] != (0, 0, 0, 0) or len(fields) != 1:
            raise ValueError('unexpected native connection response')
        status, code = words[8], words[9]
        if status == 4:
            raise AgentRejected('E_HIA_STORE', 'native journal identity or private-file admission failed')
        if status == 5:
            error = sqlite3.IntegrityError if code & 255 == 19 else sqlite3.OperationalError
            value = error('native SQLite operation returned ' + str(code))
            value.sqlite_errorcode = code
            raise value
        if status == 6:
            raise AgentRejected('E_HIA_SLOT_NATIVE_CUSTODY', 'native SQLite connection is fenced or malformed')
        if status == 7:
            raise OverflowError('Python int too large to convert to SQLite INTEGER')
        if status in (8, 9):
            raise sqlite3.ProgrammingError('native SQLite rejected the captured binding type')
        if status == 10:
            raise sqlite3.ProgrammingError('statement is outside the closed Agent SQLite vocabulary')
        if status == 11:
            raise sqlite3.ProgrammingError('incorrect number of SQLite bindings')
        if status == 12:
            raise sqlite3.OperationalError('budget connection cannot run during the main transaction')
        if status != 0:
            raise ValueError('unknown native connection response status')
        return fields[0], returned

    def close(self):
        with self._lock:
            if self._closed:
                return
            try:
                self._check()
                self._write(packet(2))
                if self.process.stdout.read(1) != b'':
                    raise ValueError('unexpected connection close output')
                code = self.process.wait()
                self._trace.close()
                self._closed = True
                if code != 0:
                    raise RuntimeError('native connection close failed with ' + str(code))
                records = trace_records((self.evidence / 'native-trace.bin').read_bytes())
                if not records or records[-1]['kind'] != 2 or records[-1]['words'][1] != 12:
                    raise ValueError('connection lacks its actual orderly resource exit')
                for path, identity in self.dependency_identities.items():
                    previous._pin_file(path, identity)
                self._verify_sources()
            except BaseException:
                self._abort()
                raise


class Row(tuple):
    """Immutable named row representation; all cell values are supplied by HIA."""
    def __new__(cls, values, names):
        result = super().__new__(cls, values)
        result.names = tuple(names)
        return result

    def __getitem__(self, key):
        if isinstance(key, str):
            for index, name in enumerate(self.names):
                if key == name or (key.isascii() and name.isascii() and key.lower() == name.lower()):
                    return super().__getitem__(index)
            raise IndexError('No item with that key')
        return super().__getitem__(key)

    def keys(self):
        return list(self.names)


class Cursor:
    def __init__(self, raw, catalog, row_factory):
        self._raw, self._at, self._remaining = raw, 64, 0
        self._names, self._row_factory = (), row_factory
        self.description, self.rowcount, self.lastrowid = None, -1, None
        if not raw:
            return
        if len(raw) < 64:
            raise ValueError('short native connection row header')
        magic, version, statement, rows, columns, affected, total, zero = struct.unpack_from('<8s7Q', raw)
        info = catalog['statements'].get(str(statement))
        if (magic != ROWS or version != 1 or zero or total != len(raw)
                or type(info) is not dict or columns != len(info['columns'])
                or (rows and not columns) or rows > (len(raw) - 64) // 16):
            raise ValueError('native connection row declaration differs')
        self._names = tuple(info['columns'])
        self._remaining = rows
        self.rowcount = affected if affected < (1 << 63) else affected - (1 << 64)
        if columns:
            self.description = tuple((name, None, None, None, None, None, None) for name in self._names)
        # Validate structural framing without decoding later text cells early.
        at = 64
        for _ in range(rows):
            for _ in range(columns):
                if len(raw) - at < 16:
                    raise ValueError('short native row cell')
                kind, size = struct.unpack_from('<2Q', raw, at)
                at += 16
                if (size > len(raw) - at or kind not in (1, 2, 3, 4, 5)
                        or (kind in (1, 2) and size != 8) or (kind == 5 and size)):
                    raise ValueError('native row cell type or extent differs')
                at += size
        if at != len(raw):
            raise ValueError('native rows have trailing data')

    def fetchone(self):
        if not self._remaining:
            return None
        values, at = [], self._at
        for name in self._names:
            kind, size = struct.unpack_from('<2Q', self._raw, at)
            at += 16
            body = self._raw[at:at + size]
            if kind == 1:
                value = struct.unpack('<q', body)[0]
            elif kind == 2:
                value = struct.unpack('<d', body)[0]
            elif kind == 3:
                try:
                    value = body.decode('utf-8')
                except UnicodeDecodeError:
                    raise sqlite3.OperationalError("Could not decode to UTF-8 column '" + name + "'") from None
            elif kind == 4:
                value = body
            else:
                value = None
            values.append(value)
            at += size
        self._at, self._remaining = at, self._remaining - 1
        return Row(values, self._names) if self._row_factory is not None else tuple(values)

    def fetchall(self):
        return list(self)

    def __iter__(self):
        return self

    def __next__(self):
        row = self.fetchone()
        if row is None:
            raise StopIteration
        return row


class NativeSqliteConnection:
    """Ordinary AgentStore's complete fixed statement vocabulary.

    Both role views share one native process and one serial effect stream.
    The budget view cannot acquire write authority while the main transaction
    is active. A native error never falls back to a Python SQLite connection.
    """
    def __init__(self, manifest, database, *, evidence, allow_development=False, _expected_manifest=None,
                 _package_custody=None):
        self._transport = _Transport(manifest, database, evidence=evidence,
                                     allow_development=allow_development, expected_manifest=_expected_manifest,
                                     package_custody=_package_custody)
        self._role, self._closed, self._row_factory = 1, False, None
        self._budget = None

    @property
    def row_factory(self):
        return self._row_factory

    @row_factory.setter
    def row_factory(self, value):
        if value not in (None, Row, sqlite3.Row):
            raise TypeError('ordinary Agent SQLite supports its named row representation')
        self._row_factory = value

    def _check(self):
        if self._closed:
            raise sqlite3.ProgrammingError('Cannot operate on a closed database.')
        self._transport._check()

    def execute(self, sql, parameters=()):
        values = tuple(parameters)
        fields = (previous._typed(sql), *(previous._typed(value) for value in values))
        with self._transport._lock:
            self._check()
            body, _ = self._transport._exchange(packet(7, fields, role=self._role))
            return Cursor(body, self._transport.catalog, self._row_factory)

    def executescript(self, sql):
        with self._transport._lock:
            self._check()
            body, _ = self._transport._exchange(packet(9, (previous._typed(sql),), role=self._role))
            return Cursor(body, self._transport.catalog, self._row_factory)

    @property
    def in_transaction(self):
        with self._transport._lock:
            self._check()
            raw, _ = self._transport._exchange(packet(8, role=self._role))
            if len(raw) != 8 or WORD.unpack(raw)[0] not in (0, 1):
                raise ValueError('native autocommit observation differs')
            return WORD.unpack(raw)[0] == 0

    def commit(self):
        if self.in_transaction:
            self.execute('COMMIT')

    def rollback(self):
        if self.in_transaction:
            self.execute('ROLLBACK')

    def budget_connection(self):
        with self._transport._lock:
            self._check()
            if self._role != 1:
                raise ValueError('only the main connection can expose its budget role')
            if self._budget is None:
                result = object.__new__(NativeSqliteConnection)
                result._transport = self._transport
                result._role, result._closed, result._row_factory = 2, False, self._row_factory
                result._budget = None
                self._budget = result
            if self._budget._closed:
                raise sqlite3.ProgrammingError('Cannot reopen a closed budget connection.')
            return self._budget

    def close(self):
        with self._transport._lock:
            if self._closed:
                return
            if self._role == 1:
                self._transport.close()
            elif not self._transport._closed:
                self._transport._exchange(packet(10, role=2))
            self._closed = True

    def __enter__(self):
        self._check()
        return self

    def __exit__(self, kind, value, traceback):
        if kind is None:
            self.commit()
        else:
            self.rollback()

# Retain this module's executing code and source for installed-package admission.
from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
