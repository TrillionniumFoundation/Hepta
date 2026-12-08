"""Recheck every physical CLI fixture input at both original guard boundaries.

Only already proved parse/hash conclusions are retained. All current source and
build bytes, POSIX modes, directory/file identities, real HEAD/clean Git and
complete original Git objects are observed again. Readonly shared mappings refer
to the live inode; they are never a copy of an earlier input. Truncation faults
fail the owning process. The original complete reader runs at capture and exit.
This is hosted qualification custody, outside the native runtime authority.
"""
from __future__ import annotations
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
from types import FunctionType, MappingProxyType

def require(ok, message):
    if not ok:
        raise ValueError(message)

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()

def stable(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_nlink, st.st_size,
            st.st_mtime_ns, st.st_ctime_ns)

def identity(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_nlink, st.st_size)

class _Frozen:
    def __setattr__(self, name, value):
        require(not getattr(self, '_sealed', False),
                'complete fixture custody records are immutable')
        object.__setattr__(self, name, value)

    def _seal(self):
        object.__setattr__(self, '_sealed', True)

class PhysicalInputs(_Frozen):
    """Immutable full bytes; descriptors are new for every observation."""
    def __init__(self, paths):
        paths = tuple(sorted({str(Path(path).absolute()) for path in paths}))
        require(paths and all('..' not in Path(path).parts for path in paths),
                'fixture snapshot requires complete absolute input paths')
        self.paths = paths
        self.rows, directories = self._read(None, None)
        self.directories = MappingProxyType(directories)
        self.passes = 1
        self._seal()

    def _read(self, expected, expected_directories):
        descriptors = {}
        directory_rows = {}
        values = []

        def directory(path):
            name = str(path)
            if name in descriptors:
                return descriptors[name]
            if path == path.parent:
                fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            else:
                parent = directory(path.parent)
                fd = os.open(path.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                             dir_fd=parent)
            info = os.fstat(fd)
            require(stat.S_ISDIR(info.st_mode), 'fixture input ancestor is not a directory')
            row = (info.st_dev, info.st_ino, info.st_mode)
            if expected_directories is not None:
                require(expected_directories.get(name) == row,
                        'fixture input directory was replaced: ' + name)
            descriptors[name] = fd
            directory_rows[name] = row
            return fd

        try:
            for index, name in enumerate(self.paths):
                path = Path(name)
                parent = directory(path.parent)
                fd = os.open(path.name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW,
                             dir_fd=parent)
                try:
                    before = os.fstat(fd)
                    require(stat.S_ISREG(before.st_mode), 'fixture input is not a regular file: ' + name)
                    if expected is not None:
                        require(identity(before) == expected[index][2],
                                'fixture input bytes, mode or path identity changed: ' + name)
                    chunks = []
                    remaining = before.st_size + 1
                    while remaining:
                        raw = os.read(fd, remaining)
                        if not raw:
                            break
                        chunks.append(raw)
                        remaining -= len(raw)
                    raw = b''.join(chunks)
                    after = os.fstat(fd)
                    require(len(raw) == before.st_size and stable(before) == stable(after),
                            'fixture input changed during its complete descriptor read: ' + name)
                    row = (name, raw, identity(before))
                    if expected is not None:
                        require(row == expected[index],
                                'fixture complete input bytes changed: ' + name)
                    else:
                        values.append(row)
                    current = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
                    require(stable(current) == stable(after),
                            'fixture input path changed during readback: ' + name)
                finally:
                    os.close(fd)
            for name, fd in descriptors.items():
                path = Path(name)
                current = (os.fstat(fd) if path == path.parent else
                           os.stat(path.name, dir_fd=descriptors[str(path.parent)],
                                   follow_symlinks=False))
                require(stat.S_ISDIR(current.st_mode)
                        and (current.st_dev, current.st_ino, current.st_mode) == directory_rows[name],
                        'fixture input parent path changed during readback: ' + name)
            if expected_directories is not None:
                require(directory_rows == expected_directories,
                        'fixture physical ancestor inventory changed')
            return tuple(values) if expected is None else expected, directory_rows
        except OSError as error:
            raise ValueError('fixture physical input is missing, redirected or unreadable') from error
        finally:
            for fd in reversed(tuple(descriptors.values())):
                os.close(fd)

    def verify(self):
        # Re-read every byte, not an mtime/stat cache.
        self._read(self.rows, self.directories)
        object.__setattr__(self, 'passes', self.passes + 1)

class GitInputs(_Frozen):
    def __init__(self, root, custody, additional=None):
        from tools.hia_component_input_custody import _git, _git_object, _tree_entries
        self.root, self._git = Path(root), _git
        self.head, self.tree = custody['source_head'], custody['source_tree']
        self.identity = (str(self.root) + '\n' + self.head + '\n').encode()
        self._state()
        objects = {self.head: ('commit', _git_object(self.root, self.head, 'commit'))}
        directories = {}
        rows = {**custody['native_inputs'], **custody['host_authoring_inputs']}
        for name, row in (additional or {}).items():
            require(name not in rows or rows[name] == row,
                    'fixture original and additional Git inputs disagree: ' + name)
            rows[name] = row
        for name, record in sorted(rows.items()):
            parent = self.tree
            for index, part in enumerate(name.split('/')):
                if parent not in directories:
                    raw = _git_object(self.root, parent, 'tree')
                    objects[parent] = ('tree', raw)
                    directories[parent] = _tree_entries(self.root, parent)
                mode, obj = directories[parent][part.encode('ascii')]
                if index + 1 < len(name.split('/')):
                    require(mode == '40000', 'fixture Git parent is not a directory')
                    parent = obj
                else:
                    require(mode == record['git_mode'] and obj == record['git_blob'],
                            'fixture Git authoring closure differs from complete admission')
                    objects[obj] = ('blob', _git_object(self.root, obj, 'blob'))
        names = sorted(objects)
        self.request = ''.join(name + '\n' for name in names).encode()
        self.batch = b''.join((name + ' ' + objects[name][0] + ' '
                              + str(len(objects[name][1])) + '\n').encode()
                             + objects[name][1] + b'\n' for name in names)
        self.object_count = len(names)
        self.passes = 0
        self.verify()
        self._seal()

    def _state(self):
        require(self._git(self.root, 'rev-parse', '--show-toplevel', '--verify',
                          'HEAD^{commit}') == self.identity,
                'fixture source root or HEAD differs from its exact native campaign')
        require(self._git(self.root, 'status', '--porcelain=v1', '-z',
                          '--untracked-files=no') == b'',
                'fixture source has uncommitted tracked changes')

    def verify(self):
        self._state()
        require(self._git(self.root, 'cat-file', '--batch', input_bytes=self.request) == self.batch,
                'fixture raw Git commit/tree/blob inputs changed')
        self._state()
        object.__setattr__(self, 'passes', self.passes + 1)


import mmap
import ctypes
import sys
from types import FunctionType, MappingProxyType
class _Buffer(ctypes.Structure):
    _fields_ = [('buf', ctypes.c_void_p), ('obj', ctypes.c_void_p),
                ('len', ctypes.c_ssize_t), ('itemsize', ctypes.c_ssize_t),
                ('readonly', ctypes.c_int), ('ndim', ctypes.c_int),
                ('format', ctypes.c_char_p), ('shape', ctypes.POINTER(ctypes.c_ssize_t)),
                ('strides', ctypes.POINTER(ctypes.c_ssize_t)),
                ('suboffsets', ctypes.POINTER(ctypes.c_ssize_t)),
                ('internal', ctypes.c_void_p)]
_GET_BUFFER = ctypes.pythonapi.PyObject_GetBuffer
_GET_BUFFER.argtypes = [ctypes.py_object, ctypes.POINTER(_Buffer), ctypes.c_int]
_GET_BUFFER.restype = ctypes.c_int
_RELEASE_BUFFER = ctypes.pythonapi.PyBuffer_Release
_RELEASE_BUFFER.argtypes = [ctypes.POINTER(_Buffer)]
_RELEASE_BUFFER.restype = None
_COMPARE = ctypes.CDLL(None).memcmp
_COMPARE.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_size_t]
_COMPARE.restype = ctypes.c_int

class MappedPhysicalInputs(_Frozen):
    """Retain live readonly file mappings; reopen each actual path on every pass."""
    def __init__(self, paths):
        original = PhysicalInputs(paths)
        self.paths, self.rows = original.paths, original.rows
        self.directories = MappingProxyType(original.directories)
        self.names = tuple((name, os.path.dirname(name), os.path.basename(name))
                           for name in self.paths)
        self.directory_names = tuple((name, os.path.dirname(name), os.path.basename(name))
                                     for name in sorted(self.directories, key=lambda x:(x.count('/'),x)))
        self.maps = []
        self.passes = original.passes
        try:
            for name, raw, expected in self.rows:
                fd = os.open(name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
                try:
                    before = os.fstat(fd)
                    require(identity(before) == expected, 'mapping input changed before capture')
                    if raw:
                        options = {'trackfd': False} if sys.version_info >= (3, 13) else {}
                        live = mmap.mmap(fd, len(raw), flags=mmap.MAP_SHARED,
                                         prot=mmap.PROT_READ, **options)
                        view = _Buffer()
                        require(_GET_BUFFER(live, ctypes.byref(view), 0) == 0 and
                                view.readonly == 1 and view.len == len(raw),
                                'mapping is not the complete readonly current file')
                        self.maps.append((live, view))
                        require(_COMPARE(view.buf, raw, len(raw)) == 0,
                                'mapping complete bytes differ at capture')
                    else:
                        self.maps.append((None, None))
                        require(os.read(fd, 1) == b'', 'empty mapping input was extended')
                    require(stable(before) == stable(os.fstat(fd)),
                            'mapping input changed during capture')
                finally:
                    os.close(fd)
            self.maps = tuple(self.maps)
            self.verify()
            self._seal()
        except BaseException:
            self.close()
            raise

    def close(self):
        for live, view in self.maps:
            if live is not None and not live.closed:
                _RELEASE_BUFFER(ctypes.byref(view))
                live.close()

    def verify(self):
        descriptors = {}
        try:
            for name, parent, base in self.directory_names:
                if name == parent:
                    fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
                else:
                    fd = os.open(base, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                                 dir_fd=descriptors[parent])
                descriptors[name] = fd
                info = os.fstat(fd)
                require((info.st_dev, info.st_ino, info.st_mode) == self.directories[name],
                        'fixture input directory was replaced: ' + name)
            for row, names, pair in zip(self.rows, self.names, self.maps, strict=True):
                name, raw, expected = row
                _, parent, base = names
                live, view = pair
                fd = os.open(base, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW,
                             dir_fd=descriptors[parent])
                try:
                    before = os.fstat(fd)
                    require(stat.S_ISREG(before.st_mode) and identity(before) == expected,
                            'fixture input bytes, mode or path identity changed: ' + name)
                    if live is None:
                        require(not raw and os.read(fd, 1) == b'',
                                'fixture complete empty input bytes changed: ' + name)
                    else:
                        require(not live.closed and view.readonly == 1 and view.len == len(raw),
                                'fixture live mapping is no longer complete and readonly')
                        require(_COMPARE(view.buf, raw, len(raw)) == 0,
                                'fixture complete mapped input bytes changed: ' + name)
                    after = os.fstat(fd)
                    require(stable(before) == stable(after),
                            'fixture input changed during its complete mapped read: ' + name)
                    current = os.stat(base, dir_fd=descriptors[parent], follow_symlinks=False)
                    require(stable(current) == stable(after),
                            'fixture input path changed during readback: ' + name)
                finally:
                    os.close(fd)
            for name, parent, base in self.directory_names:
                current = (os.fstat(descriptors[name]) if name == parent else
                           os.stat(base, dir_fd=descriptors[parent], follow_symlinks=False))
                require((current.st_dev, current.st_ino, current.st_mode) == self.directories[name],
                        'fixture input parent path changed during readback: ' + name)
            object.__setattr__(self, 'passes', self.passes + 1)
        except OSError as error:
            raise ValueError('fixture physical input is missing, redirected or unreadable') from error
        finally:
            for fd in reversed(tuple(descriptors.values())):
                os.close(fd)

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_cli_fixture_snapshot.py'
QUALIFIER = 'tools/qualify_hia_cli_discovery_json.py'
QUALIFIER_PIN = (17269, 'd400d2fc0c2092ce0d14956b0ab1c5327048e0b1bfece17fb2143849ea63fa5c')
_EXECUTED_SOURCE = Path(__file__).read_bytes()


def _rows(value):
    require(type(value) is dict and value, 'complete current CLI source rows required')
    result = []
    for name, row in sorted(value.items()):
        require(type(name) is str and name and not name.startswith('/')
                and all(p not in ('', '.', '..', '.git') for p in name.split('/'))
                and type(row) is tuple and len(row) == 2 and type(row[0]) is bytes
                and type(row[1]) is int and 0 <= row[1] <= 0o7777,
                'invalid complete current CLI source row')
        result.append((name, row[0], row[1]))
    return tuple(result)


def _reader(root, rows):
    captured = {name: raw for name, raw, mode in rows}
    require(captured.get(SELF) == _EXECUTED_SOURCE
            and root / SELF == Path(__file__).absolute(),
            'CLI fixture reader is not the selected complete physical source')
    raw = captured.get(QUALIFIER)
    require(type(raw) is bytes and (len(raw), sha256(raw).hexdigest()) == QUALIFIER_PIN,
            'complete original CLI fixture admission changed')
    namespace = {'__name__': 'tools._hia_cli_complete_fixture_reader',
                 '__package__': 'tools', '__file__': str(root / QUALIFIER)}
    exec(compile(raw, str(root / QUALIFIER), 'exec'), namespace)
    # The fixed reader imports these functions directly; it never binds a
    # module named custody. Check their real module and globals without adding
    # names to, or replacing any part of, the complete reader.
    from tools import hia_cli_discovery_custody as custody
    custody_path = root / 'tools/hia_cli_discovery_custody.py'
    require(namespace['ROOT'] == root and custody.ROOT == root
            and Path(custody.__file__).absolute() == custody_path
            and custody_path.resolve(strict=True) == custody_path,
            'complete original CLI fixture admission selected another source root')
    imported = ('admit_cold', 'admit_compilation', 'binding', 'check_bindings',
                'encoded', 'guard_authority', 'owner_sources', 'publish',
                'read_json', 'require')
    require(all(isinstance(namespace[name], FunctionType)
                and namespace[name] is getattr(custody, name)
                and namespace[name].__globals__ is vars(custody)
                and namespace[name].__code__.co_filename == str(custody_path)
                for name in imported),
            'complete original CLI fixture custody imports changed')
    return namespace['admit_fixture']


class _NativeFixture(_Frozen):
    def __init__(self, root, path, original, first, source_rows):
        from tools.hia_cli_discovery_custody import OWNER_FILES
        from tools.hia_cold_compiler import NATIVE_CUSTODY_INPUTS
        from tools.hia_component_input_custody import _git_inputs
        from tools.hia_native_worker_source_authority import SOURCE_SUFFIXES
        self.root, self.path, self.original = root, path, original
        self.original_calls, self.calls, self.finished = 1, 0, False
        self.value = canonical(first)
        custody = first['authority'].get('component_input_custody')
        require(type(custody) is dict and custody.get('host_authoring_is_native_qualified') is False
                and custody.get('whole_native_delivery_qualified') is False,
                'fixed fixture requires original separate native and authoring custody')
        sources, owner = first['authority']['source_manifest'], first['owner_sources']
        require(set(owner) == set(OWNER_FILES), 'fixture owner inventory is not complete')
        captured = {name: raw for name, raw, mode in source_rows}
        for name, raw in captured.items():
            require(sources.get(name) == sha256(raw).hexdigest() if name in sources
                    else Path(name).suffix not in SOURCE_SUFFIXES,
                    'current fixture support contains an unqualified native source')
        head, tree, additional = _git_inputs(root, captured)
        require((head, tree) == (custody['source_head'], custody['source_tree']),
                'current fixture support differs from the original exact Git campaign')
        self.git = GitInputs(root, custody, additional)
        paths = {path, *(root / name for name in sources),
                 *(root / name for name in (*OWNER_FILES, *NATIVE_CUSTODY_INPUTS)),
                 *(root / name for name in captured)}
        bindings = first['authority']['input_bindings'] + first['build']['input_bindings']
        paths.update(Path(row['path']) for row in bindings)
        self.physical = MappedPhysicalInputs(paths)
        try:
            rows = {name: (raw, ident) for name, raw, ident in self.physical.rows}
            for name, digest in {**sources, **owner}.items():
                require(sha256(rows[str(root / name)][0]).hexdigest() == digest,
                        'fixture snapshot differs from an admitted source: ' + name)
            for row in bindings:
                raw, ident = rows[row['path']]
                require(len(raw) == row['bytes'] and sha256(raw).hexdigest() == row['sha256']
                        and stat.S_IMODE(ident[2]) == row['mode'],
                        'fixture snapshot differs from an original complete input binding')
            for name, raw, mode in source_rows:
                observed, ident = rows[str(root / name)]
                require(observed == raw and stat.S_IMODE(ident[2]) == mode,
                        'fixture support differs from its complete source capture: ' + name)
            self.additional_inputs = tuple((name, raw, mode) for name, raw, mode in source_rows)
            self.verify()
            require(canonical(original(path)) == self.value,
                    'complete original fixture changed after snapshot creation')
            self.original_calls += 1
            self.verify()
            self._seal()
        except BaseException:
            self.physical.close()
            raise

    def verify(self):
        self.git.verify()
        self.physical.verify()
        self.physical.verify()
        self.git.verify()

    def check(self, path):
        require(not self.finished and Path(path).absolute() == self.path,
                'fixed fixture selection changed or was already closed')
        self.git.verify()
        self.physical.verify()
        # The only selected call site is a complete ast.Expr whose return is
        # discarded. No parsed result is exposed or mutable across observations.
        self.physical.verify()
        self.git.verify()
        object.__setattr__(self, 'calls', self.calls + 1)

    def finish(self):
        if self.finished:
            return
        try:
            self.verify()
            require(canonical(self.original(self.path)) == self.value,
                    'complete original fixture differs at terminal admission')
            object.__setattr__(self, 'original_calls', self.original_calls + 1)
            self.verify()
            object.__setattr__(self, 'finished', True)
        finally:
            self.physical.close()

    def report(self):
        return {'scope': 'IMMUTABLE_COMPLETE_INPUT_RELATION_NOT_NEW_COLD_AUTHORITY',
                'guard_calls': self.calls, 'full_original_admissions': self.original_calls,
                'physical_paths': len(self.physical.rows),
                'physical_bytes_per_pass': sum(len(raw) for _, raw, _ in self.physical.rows),
                'complete_physical_passes': self.physical.passes,
                'git_objects_per_pass': self.git.object_count, 'git_passes': self.git.passes,
                'additional_host_inputs': {name: {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
                                                 'mode': mode}
                                           for name, raw, mode in self.additional_inputs},
                'terminal_original_admission_completed': self.finished,
                'whole_native_delivery_qualified': False}


class FixtureGuards:
    """Select a fixed complete-input relation only for the actual native fixture.

    Legacy fixtures and hosts without the reviewed readonly mapping interface
    retain complete original admission on every call. This class never creates
    a cold report and never alters the native source map or its acceptance.
    """
    def __init__(self, root, source_rows):
        self.root = Path(root).absolute()
        require(self.root == ROOT and self.root.resolve(strict=True) == self.root,
                'current fixture support must use its exact physical source root')
        self.rows = _rows(source_rows)
        self.original = _reader(self.root, self.rows)
        self.fixtures = {}
        self.full_fallback_calls = 0
        self.closed = False
        import sys
        self.mapped_host = (sys.platform == 'linux' and sys.implementation.name == 'cpython'
                            and sys.version_info >= (3, 13))

    def check(self, path, source_rows):
        require(not self.closed and _rows(source_rows) == self.rows,
                'current fixture source inventory changed or was already closed')
        path = Path(path).absolute()
        require(path.resolve(strict=True) == path, 'current fixture path is redirected')
        if path not in self.fixtures:
            first = self.original(path)
            if not self.mapped_host or type(first['authority'].get('component_input_custody')) is not dict:
                self.full_fallback_calls += 1
                return
            self.fixtures[path] = _NativeFixture(self.root, path, self.original, first, self.rows)
        self.fixtures[path].check(path)

    def finish(self):
        if self.closed:
            return
        # A failed terminal read raises; no success record is synthesized.
        try:
            for fixture in self.fixtures.values():
                fixture.finish()
        finally:
            for fixture in self.fixtures.values():
                fixture.physical.close()
        self.closed = True

    def report(self):
        return {'scope': 'DISCARDED_ORIGINAL_GUARD_RETURN_COMPLETE_INPUT_RELATION',
                'fallback_complete_original_calls': self.full_fallback_calls,
                'fixtures': {str(path): value.report() for path, value in sorted(self.fixtures.items())},
                'terminal_complete': self.closed,
                'whole_native_delivery_qualified': False}
