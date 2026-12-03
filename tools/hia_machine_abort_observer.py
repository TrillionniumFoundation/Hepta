"""Versioned observer for the original Machine Core abort matrix.

This changes only core-report generation inside each explicitly owned QA child.
It never simulates a signal, return code, native call, timeout, or VM observation.
The original test module and caller qualifier remain complete and unchanged.
"""
from __future__ import annotations

from contextlib import AbstractContextManager
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
import time
import types
import unittest

SELF = Path(__file__).resolve()
_SELF_BYTES = SELF.read_bytes()
TARGET = ('tests.test_hia_program_native.DirectExecutionTests.'
          'test_checked_failures_abort_in_isolated_native_processes')
TEST_PATH = 'tests/test_hia_program_native.py'
TEST_SHA256 = 'a2ad0811fa1c248326a8b217ae0f4520e5444bb19cd19d2be7e66256b926667b'
SCRIPT = '''import ctypes,json,resource,sys
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
lib=ctypes.CDLL(sys.argv[1]); f=getattr(lib,sys.argv[2]); types=json.loads(sys.argv[3]);
f.argtypes=[getattr(ctypes,t) for t in types]; f.restype=None; f(*json.loads(sys.argv[4]))
'''
# Linux UAPI PR_SET_DUMPABLE=4, PR_GET_DUMPABLE=3. This executes in the
# already-created ordinary test child, before its unchanged original script.
# No parent setting, system configuration, signal handler, UID, or GID changes.
PREFIX = '''def _hia_owned_qa_disable_core_report():
    import ctypes
    libc = ctypes.CDLL(None, use_errno=True)
    call = libc.prctl
    call.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
    call.restype = ctypes.c_int
    if call(4, 0, 0, 0, 0) != 0:
        raise OSError(ctypes.get_errno(), "owned QA child cannot disable core dump")
    if call(3, 0, 0, 0, 0) != 0:
        raise RuntimeError("owned QA child core dump setting did not apply")
_hia_owned_qa_disable_core_report()
del _hia_owned_qa_disable_core_report
'''
CHILD_SCRIPT = PREFIX + SCRIPT


def snapshot(path):
    """Read a complete ordinary single-link file through one stable descriptor."""
    path = Path(path)
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            raise ValueError('observer input is not a regular single-link file')
        with os.fdopen(os.dup(fd), 'rb') as stream:
            raw = stream.read()
        after = os.fstat(fd)
        def identity(value):
            return (value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
                    value.st_size, value.st_mtime_ns, value.st_ctime_ns)
        if identity(before) != identity(after) or len(raw) != before.st_size:
            raise ValueError('observer input changed during its complete read')
        return raw, identity(before)
    finally:
        os.close(fd)


def _method_code(raw, filename):
    top = compile(raw, filename, 'exec', dont_inherit=True, optimize=sys.flags.optimize)
    cls = next(value for value in top.co_consts
               if isinstance(value, types.CodeType) and value.co_name == 'DirectExecutionTests')
    return next(value for value in cls.co_consts
                if isinstance(value, types.CodeType)
                and value.co_name == TARGET.rsplit('.', 1)[1])


def child_arguments(arguments, keywords, active, executable):
    """Admit only the original matrix's exact invocation and owned library."""
    if (type(arguments) is not list or len(arguments) != 7
            or any(type(value) is not str for value in arguments)
            or arguments[:3] != [executable, '-c', SCRIPT]
            or keywords != {'capture_output': True, 'text': True, 'timeout': 10}
            or any(type(key) is not str for key in keywords)
            or type(keywords['capture_output']) is not bool
            or type(keywords['text']) is not bool
            or type(keywords['timeout']) is not int):
        raise ValueError('abort observer invocation differs from the original exact script or limits')
    name = arguments[4]
    if name not in active.paths or arguments[3] != str(active.paths[name]):
        raise ValueError('abort observer library does not belong to the actual test construction')
    path = Path(arguments[3])
    root = Path(active.root)
    if path.parent != root or path.resolve(strict=True) != path:
        raise ValueError('abort observer library escaped its actual test directory')
    return [arguments[0], arguments[1], CHILD_SCRIPT, *arguments[3:]]


class _SubprocessView:
    def __init__(self, observer):
        self.observer = observer

    def __getattr__(self, name):
        return getattr(subprocess, name)

    def run(self, arguments, *positional, **keywords):
        observer = self.observer
        if observer.active is None:
            return subprocess.run(arguments, *positional, **keywords)
        if positional:
            raise ValueError('abort observer received extra positional arguments')
        rewritten = child_arguments(arguments, keywords, observer.active, sys.executable)
        path = Path(arguments[3])
        before = snapshot(path)
        started = time.monotonic_ns()
        row = {'sequence': len(observer.calls), 'function': arguments[4],
               'original_argv': arguments, 'actual_argv': rewritten,
               'timeout_seconds': 10, 'image_bytes': len(before[0]),
               'image_sha256': sha256(before[0]).hexdigest()}
        try:
            result = subprocess.run(rewritten, **keywords)
            row.update(returncode=result.returncode, stdout=result.stdout, stderr=result.stderr)
            return result
        except BaseException as exc:
            row.update(exception_type=type(exc).__name__, exception=str(exc))
            raise
        finally:
            row['elapsed_ns'] = time.monotonic_ns() - started
            after = snapshot(path)
            row['image_unchanged'] = before == after
            observer.calls.append(row)
            observer.record(row)
            if before != after:
                raise ValueError('actual test library changed during its owned abort call')


class OwnedAbortObserver(AbstractContextManager):
    def __init__(self, root, directory):
        self.root = Path(root).resolve(strict=True)
        self.directory = Path(directory)
        self.active = None
        self.calls = []
        self.started = []
        self.stopped = []
        self.stream = None
        self.before = {}
        self._entered = False
        self._restored = False
        self.module = None
        self.method = None
        self._module_patched = False
        self._original_module = None

    def record(self, row):
        if self.stream is None:
            self.stream = (self.directory / 'abort-children.jsonl').open('x', buffering=1)
        self.stream.write(json.dumps(row, sort_keys=True) + '\n')

    def __enter__(self):
        if sys.platform != 'linux':
            raise ValueError('owned abort core-report observer requires Linux')
        if SELF != self.root / 'tools/hia_machine_abort_observer.py':
            raise ValueError('abort observer helper has a different source root')
        for path in (SELF, self.root / TEST_PATH):
            self.before[path] = snapshot(path)
        if (self.before[SELF][0] != _SELF_BYTES
                or sha256(self.before[self.root / TEST_PATH][0]).hexdigest() != TEST_SHA256):
            raise ValueError('abort observer or original test whole source differs')
        self._start = unittest.TextTestResult.startTest
        self._stop = unittest.TextTestResult.stopTest
        self.view = _SubprocessView(self)

        def start(result, test):
            answer = self._start(result, test)
            if test.id() == TARGET:
                if self.active is not None or self.started:
                    raise ValueError('original abort matrix started more than once')
                self.begin_matrix(test)
            return answer

        def stop(result, test):
            try:
                return self._stop(result, test)
            finally:
                if test.id() == TARGET:
                    self.end_matrix(test)

        self._start_wrapper, self._stop_wrapper = start, stop
        unittest.TextTestResult.startTest = start
        unittest.TextTestResult.stopTest = stop
        self._entered = True
        return self

    def begin_matrix(self, test):
        # The original loader has now imported this module in its original
        # group order. Do not import it earlier in the qualifier lifecycle.
        self.module = sys.modules['tests.test_hia_program_native']
        if (Path(self.module.__file__).resolve(strict=True) != self.root / TEST_PATH
                or type(test) is not self.module.DirectExecutionTests):
            raise ValueError('abort observer selected a different actual test class or root')
        self.method = getattr(self.module.DirectExecutionTests, TARGET.rsplit('.', 1)[1])
        expected = _method_code(self.before[self.root / TEST_PATH][0], str(self.root / TEST_PATH))
        if (self.method.__code__ != expected or self.method.__globals__ is not vars(self.module)
                or self.module.subprocess is not subprocess):
            raise ValueError('abort observer original executed method or subprocess binding differs')
        self._original_module = self.module.subprocess
        self.module.subprocess = self.view
        self._module_patched = True
        self.active = test
        self.started.append(test.id())

    def end_matrix(self, test):
        mismatch = (self.active is not test or not self._module_patched
                    or self.module.subprocess is not self.view)
        if self._module_patched:
            self.module.subprocess = self._original_module
            self._module_patched = False
        self.active = None
        self.stopped.append(test.id())
        if mismatch:
            raise ValueError('original abort matrix lifecycle or subprocess binding differs')

    def __exit__(self, exc_type, exc, tb):
        mismatch = (unittest.TextTestResult.startTest is not self._start_wrapper
                    or unittest.TextTestResult.stopTest is not self._stop_wrapper)
        if self._module_patched:
            mismatch = mismatch or self.module.subprocess is not self.view
            self.module.subprocess = self._original_module
            self._module_patched = False
        if self.module is not None:
            mismatch = mismatch or self.module.subprocess is not self._original_module
        unittest.TextTestResult.startTest = self._start
        unittest.TextTestResult.stopTest = self._stop
        if self.stream is not None:
            self.stream.close()
        self._restored = True
        if mismatch:
            raise ValueError('owned abort observer binding changed')
        self.verify_sources()
        return False

    def verify_sources(self):
        if not self._entered:
            raise ValueError('owned abort observer was never entered')
        for path, value in self.before.items():
            if snapshot(path) != value:
                raise ValueError('owned abort observer source changed: ' + str(path))
        if self.module is not None and getattr(self.module.DirectExecutionTests, TARGET.rsplit('.', 1)[1]) is not self.method:
            raise ValueError('original abort method changed during observation')

    def finish(self):
        self.verify_sources()
        if (not self._restored or self.active is not None
                or self.started != [TARGET] or self.stopped != [TARGET]
                or len(self.calls) != 66
                or any(row.get('returncode') != -signal.SIGABRT
                       or not row.get('image_unchanged') for row in self.calls)):
            raise ValueError('complete original 66-child abort matrix did not pass')
        return {'schema': 'hepta.hia.machine-abort-observer.v1',
                'status': 'PASS', 'scope': 'OWNED_QA_CHILD_CORE_REPORT_DISABLED_ONLY',
                'target': TARGET, 'children': len(self.calls),
                'original_test_sha256': TEST_SHA256,
                'original_script_sha256': sha256(SCRIPT.encode()).hexdigest(),
                'actual_script_sha256': sha256(CHILD_SCRIPT.encode()).hexdigest(),
                'observer_sha256': sha256(_SELF_BYTES).hexdigest(),
                'child_timeout_seconds': 10, 'signals_simulated': False,
                'test_bodies_changed': False, 'system_configuration_changed': False,
                'all_original_sigabrt_observed': True, 'source_unchanged': True,
                'child_calls_elapsed_ns': sum(row['elapsed_ns'] for row in self.calls)}
