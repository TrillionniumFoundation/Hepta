"""Owned execution of the current Worker's pinned workspace-v6 product.

This is a Linux single-request Worker process owner, not a general sandbox.
It refuses threads, pre-existing children, an inactive Worker or arbitrary
executable bytes. The capsule's native nominal deadline remains 30 seconds;
the separate process envelope is 35 seconds including successful cleanup.
An interrupted or unclosed call never becomes an admitted result.
"""
from __future__ import annotations

import ctypes
import fcntl
from hashlib import sha256
import os
from pathlib import Path
import selectors
import signal
import subprocess
import sys
import threading
import time

MAX_INPUT_BYTES = 8 << 20
MAX_OUTPUT_BYTES = 8 << 20
MAX_ERROR_BYTES = (64 << 10) + 32
CALL_SECONDS = 35
CLEANUP_SECONDS = 3
REQUIRED_SEALS = 15
_POISONED = False


class TypedProgramInterrupted(BaseException):
    pass


class TypedProgramRunFailure(ValueError):
    def __init__(self, message, report, stdout, stderr):
        super().__init__(message)
        self.report, self.stdout, self.stderr = report, stdout, stderr


def _require(value, message):
    if not value:
        raise ValueError(message)


def _pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _single_thread():
    _require(sys.platform == 'linux' and threading.current_thread() is threading.main_thread(),
             'typed program requires the original Linux main-thread Worker')
    _require(set(os.listdir('/proc/self/task')) == {str(os.getpid())},
             'typed program refuses a multithreaded Worker')


def _identity(pid):
    raw = Path('/proc/%d/stat' % pid).read_bytes()
    end = raw.rfind(b')')
    fields = raw[end + 2:].split()
    _require(len(raw) <= 65536 and raw.startswith((str(pid) + ' (').encode())
             and end > 0 and len(fields) >= 20, 'invalid owned-child identity')
    return {'pid': pid, 'ppid': int(fields[1]), 'pgid': int(fields[2]),
            'sid': int(fields[3]), 'start_ticks': int(fields[19])}


def _children():
    _single_thread()
    pid = os.getpid()
    try:
        raw = Path('/proc/self/task/%d/children' % pid).read_bytes()
    except FileNotFoundError:
        entries = [path for path in Path('/proc').iterdir() if path.name.isdigit()]
        _require(len(entries) <= 16384, 'process metadata enumeration bound exceeded')
        result = []
        for entry in entries:
            try:
                item = _identity(int(entry.name))
            except (FileNotFoundError, ProcessLookupError):
                continue
            if item['ppid'] == pid:
                result.append(item)
        _require(len(result) <= 4096, 'owned-child metadata bound exceeded')
        return result
    _require(len(raw) <= 65536, 'owned-child metadata bound exceeded')
    names = raw.split()
    _require(len(names) <= 4096 and len(names) == len(set(names))
             and all(name.isdigit() for name in names), 'invalid owned-child list')
    result = []
    for name in names:
        item = _identity(int(name))
        _require(item['ppid'] == pid, 'child no longer belongs to this Worker')
        result.append(item)
    return result


def _echild():
    try:
        os.waitid(os.P_ALL, 0, os.WEXITED | os.WNOHANG | os.WNOWAIT)
    except ChildProcessError:
        return True
    return False


class _Descendants:
    """Temporarily own only a verified otherwise-childless Worker process."""

    def __init__(self):
        _single_thread()
        _require(not _POISONED and hasattr(os, 'WNOWAIT') and hasattr(os, 'pidfd_open'),
                 'typed program process owner is unavailable or previously unclosed')
        _require(signal.getsignal(signal.SIGCHLD) == signal.SIG_DFL,
                 'typed program cannot share a SIGCHLD reaper')
        _require(not _children() and _echild(), 'typed program refuses existing Worker children')
        self.owner = (os.getpid(), threading.get_ident())
        self.parent = os.getppid()
        self.signals, self.cleaning, self.changed = [], False, False
        self.libc = ctypes.CDLL(None, use_errno=True)
        self.libc.prctl.restype = ctypes.c_int
        self.prior_subreaper = self.get(37)
        self.prior_death_signal = self.get(2)
        self.death_signal = self.prior_death_signal or signal.SIGTERM
        self.handlers = {number: signal.getsignal(number)
                         for number in (signal.SIGTERM, signal.SIGINT)}
        try:
            self.changed = True
            self.set(36, 1)
            for number in self.handlers:
                signal.signal(number, self.interrupt)
            # Preserve an existing stronger parent-death policy. Only an
            # unset notification receives this owner's caught SIGTERM.
            self.set(1, self.death_signal)
            _require(self.get(37) == 1 and self.get(2) == self.death_signal
                     and os.getppid() == self.parent, 'Worker ownership setup changed')
        except BaseException:
            self.restore(require_current=False)
            raise

    def get(self, operation):
        value = ctypes.c_int()
        _require(self.libc.prctl(operation, ctypes.byref(value), 0, 0, 0) == 0,
                 'cannot read Worker prctl state')
        return value.value

    def set(self, operation, value):
        _require(self.libc.prctl(operation, value, 0, 0, 0) == 0,
                 'cannot set Worker prctl state')

    def interrupt(self, number, _frame):
        self.signals.append(number)

    def check_interrupted(self):
        # The signal handler records only. Raise synchronously inside the
        # caller's protected execution block, never across its cleanup edge.
        if self.signals:
            raise TypedProgramInterrupted('typed program interrupted by signals %s' % self.signals)

    def restore(self, *, require_current=True):
        _require(self.owner == (os.getpid(), threading.get_ident()), 'Worker process owner changed')
        _single_thread()
        _require(not _children() and _echild(), 'cannot release ownership with live or unreaped children')
        if require_current:
            _require(self.get(37) == 1 and self.get(2) == self.death_signal
                     and signal.getsignal(signal.SIGCHLD) == signal.SIG_DFL
                     and all(signal.getsignal(number) == self.interrupt for number in self.handlers),
                     'Worker ownership settings changed during native execution')
        if self.changed:
            self.set(1, self.prior_death_signal)
            self.set(36, self.prior_subreaper)
            for number, handler in self.handlers.items():
                signal.signal(number, handler)
            _require(self.get(37) == self.prior_subreaper
                     and self.get(2) == self.prior_death_signal
                     and all(signal.getsignal(number) == handler for number, handler in self.handlers.items()),
                     'Worker ownership settings were not restored')
            self.changed = False

    def finish(self, process):
        global _POISONED
        began, signalled = time.monotonic(), set()
        end = began + CLEANUP_SECONDS
        report = {'mechanism': 'single-thread subreaper + retained waitid + terminal ECHILD',
                  'cleanup_budget_seconds': CLEANUP_SECONDS, 'complete': False,
                  'observed_echild': False, 'live_children_killed': [], 'reaped': [],
                  'errors': [], 'settings_restored': False}
        self.cleaning = True
        try:
            while time.monotonic() < end:
                for item in _children():
                    _require(time.monotonic() < end, 'typed program cleanup deadline expired')
                    pid, identity = item['pid'], (item['pid'], item['start_ticks'])
                    info = os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                    if info is None and identity not in signalled:
                        # No other reaper/thread is admitted. Keep the direct
                        # child unreaped while using its retained identity.
                        try:
                            os.kill(pid, signal.SIGKILL)
                        except ProcessLookupError:
                            _require(os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                                     is not None, 'owned child disappeared before cleanup')
                        signalled.add(identity)
                        report['live_children_killed'].append(item)
                while time.monotonic() < end:
                    try:
                        info = os.waitid(os.P_ALL, 0, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                    except ChildProcessError:
                        report['observed_echild'] = True
                        break
                    if info is None:
                        break
                    item = _identity(info.si_pid)
                    _require(item['ppid'] == os.getpid(), 'cleanup child identity changed')
                    pid, status = os.waitpid(info.si_pid, os.WNOHANG)
                    _require(pid == info.si_pid, 'cleanup failed to retain wait identity')
                    code = os.waitstatus_to_exitcode(status)
                    report['reaped'].append(dict(item, returncode=code))
                    _require(len(report['reaped']) <= 16384, 'cleanup event limit exceeded')
                    if process is not None and pid == process.pid:
                        process.returncode = code
                if report['observed_echild']:
                    break
                time.sleep(min(0.01, max(0, end - time.monotonic())))
            report['remaining_direct_children'] = _children()
            _require(report['observed_echild'] and not report['remaining_direct_children']
                     and time.monotonic() <= end, 'typed program descendants did not close')
            self.restore()
            report['settings_restored'] = True
            report['complete'] = True
        except BaseException as error:
            report['errors'].append(type(error).__name__ + ': ' + str(error))
        finally:
            report['elapsed_seconds'] = time.monotonic() - began
            report['interrupted_signals'] = list(self.signals)
            report['complete'] = bool(report['complete'] and not report['errors']
                                      and report['elapsed_seconds'] <= CLEANUP_SECONDS)
            report['external_operator_unit_cleanup_required'] = not report['complete']
            if not report['complete']:
                _POISONED = True
            self.cleaning = False
        return report


def _sealed_input(raw):
    fd = os.memfd_create('hia-typed-workspace-input', os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    try:
        position = 0
        while position < len(raw):
            count = os.write(fd, raw[position:])
            _require(count > 0, 'short typed input capture')
            position += count
        os.fchmod(fd, 0o400)
        from .hia_program_selfhost import F_ADD_SEALS, F_GET_SEALS
        fcntl.fcntl(fd, F_ADD_SEALS, REQUIRED_SEALS)
        _require(fcntl.fcntl(fd, F_GET_SEALS) == REQUIRED_SEALS
                 and os.pread(fd, len(raw) + 1, 0) == raw, 'typed input seal or full bytes differ')
        os.lseek(fd, 0, os.SEEK_SET)
        return fd
    except BaseException:
        os.close(fd)
        raise


def run_workspace(product, raw):
    """Return complete bounded streams only from the active pinned v6 product."""
    from . import hia_native_helpers as helpers
    from .hia_loaded_source import loaded_source_identity
    from .hia_program_selfhost import _sealed_executable
    from .hia_typed_native_product import NativeTypedCoordinatorProductSelection
    from .hia_typed_program_worker_bundle import is_typed_program_worker_binding, _product_identity

    started = time.monotonic()
    _require(type(raw) is bytes and 0 < len(raw) <= MAX_INPUT_BYTES,
             'typed program input must be immutable bytes within 8 MiB')
    helpers._check_scope_owner()
    active, scope_owner = helpers._ACTIVE, helpers._SCOPE_OWNER
    _require(is_typed_program_worker_binding(active)
             and type(product) is NativeTypedCoordinatorProductSelection
             and active.typed_program() is product, 'typed program differs from the current Worker')
    source_names = ('hia_typed_program_worker_runner.py', 'hia_typed_program_worker_bundle.py',
                    'hia_typed_native_product.py', 'hia_typed_native_coordinator.py',
                    'hia_program_selfhost.py', 'hia_native_helpers.py',
                    'hia_selected_input.py', 'hia_process_ownership.py', 'hia_sealed_execution.py')
    loaded = loaded_source_identity(__name__, source_names)
    identity = _product_identity(product)
    executable = product.executable
    product.check()
    owner = None
    process = None
    executable_fd = input_fd = None
    captured = {'stdout': bytearray(), 'stderr': bytearray()}
    error = None
    failures = []
    report = {'schema': 'hepta.hia.typed-program-worker-execution.v1',
              'input': _pin(raw), 'executable': _pin(executable),
              'product_manifest_sha256': product.manifest_sha256,
              'outer_call_seconds': CALL_SECONDS, 'native_nominal_seconds': 30,
              'stdout_limit': MAX_OUTPUT_BYTES, 'stderr_limit': MAX_ERROR_BYTES,
              'environment': {'PATH': '', 'LANG': 'C'}, 'source': loaded,
              'arbitrary_user_executable': False, 'native_semantics_hosted': False}
    try:
        owner = _Descendants()
        owner.check_interrupted()
        executable_fd, seals = _sealed_executable(executable)
        _require(seals == REQUIRED_SEALS, 'typed executable exact seal differs')
        input_fd = _sealed_input(raw)
        report['executable_seals'] = report['input_seals'] = REQUIRED_SEALS
        _require(time.monotonic() < started + CALL_SECONDS, 'typed call admission exceeded envelope')
        owner.check_interrupted()
        _require(not _children() and _echild(), 'Worker acquired unrelated children before native start')
        path = '/proc/self/fd/' + str(executable_fd)
        process = subprocess.Popen([path], executable=path, stdin=input_fd,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd='/',
            env=report['environment'], pass_fds=(executable_fd,),
            close_fds=True, start_new_session=True)
        report['leader'] = _identity(process.pid)
        with selectors.DefaultSelector() as selection:
            for name, stream in (('stdout', process.stdout), ('stderr', process.stderr)):
                os.set_blocking(stream.fileno(), False)
                selection.register(stream, selectors.EVENT_READ, name)
            while True:
                owner.check_interrupted()
                remaining = started + CALL_SECONDS - time.monotonic()
                _require(remaining > 0, 'typed native process exceeded its call envelope')
                terminal = process.poll()
                if terminal is not None and not selection.get_map():
                    report['returncode'] = terminal
                    break
                for key, _event in selection.select(min(0.02, remaining)):
                    stream, name = key.fileobj, key.data
                    limit = MAX_OUTPUT_BYTES if name == 'stdout' else MAX_ERROR_BYTES
                    try:
                        chunk = os.read(stream.fileno(), min(65536, limit + 1 - len(captured[name])))
                    except BlockingIOError:
                        continue
                    if not chunk:
                        selection.unregister(stream)
                        stream.close()
                    else:
                        captured[name].extend(chunk)
                        _require(len(captured[name]) <= limit, 'typed native ' + name + ' exceeded bound')
    except BaseException as caught:
        error = caught
        report['primary_error'] = type(caught).__name__ + ': ' + str(caught)
    finally:
        report['process_owner'] = owner.finish(process) if owner is not None else {
            'complete': False, 'observed_echild': False, 'settings_restored': False,
            'live_children_killed': [], 'interrupted_signals': [],
            'errors': ['process ownership admission did not complete'],
            'external_operator_unit_cleanup_required': True}
        if process is not None:
            report['returncode'] = process.returncode
            for stream in (process.stdout, process.stderr):
                if stream is not None:
                    try:
                        stream.close()
                    except Exception as caught:
                        failures.append(('stream-close', repr(caught)))
        for descriptor in (input_fd, executable_fd):
            if descriptor is not None:
                try:
                    os.close(descriptor)
                except Exception as caught:
                    failures.append(('descriptor-close', repr(caught)))
        # Keep each terminal evidence domain independent. No successful call
        # can ignore an error, mutation, interrupted signal or cleanup kill.
        for name, action in (
            ('product', product.check),
            ('worker', active.check),
            ('scope', lambda: _require(helpers._ACTIVE is active and helpers._SCOPE_OWNER == scope_owner,
                                       'typed Worker scope changed during native execution')),
            ('identity', lambda: _require(_product_identity(product) == identity,
                                          'typed product metadata changed during native execution')),
            ('executing-source', lambda: _require(loaded_source_identity(__name__, source_names) == loaded,
                                                  'typed executing source changed'))):
            try:
                action()
            except BaseException as caught:
                failures.append((name, type(caught).__name__ + ': ' + str(caught)))
        report['terminal_errors'] = failures
        report['wall_seconds'] = time.monotonic() - started
        for name, data in captured.items():
            report[name] = _pin(bytes(data))
    stdout, stderr = bytes(captured['stdout']), bytes(captured['stderr'])
    clean = report['process_owner']
    valid = (error is None and not failures and clean['complete'] and clean['observed_echild']
             and clean['settings_restored'] and not clean['errors']
             and not clean['live_children_killed'] and not clean['interrupted_signals']
             and report['wall_seconds'] <= CALL_SECONDS)
    if not valid:
        failure = TypedProgramRunFailure('typed program execution or terminal custody failed',
                                        report, stdout, stderr)
        if error is not None:
            raise failure from error
        raise failure
    return stdout, stderr, report


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
