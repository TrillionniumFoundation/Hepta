"""Test-only strict descendant ownership for the fixed native coordinator.

The seven original owner/FD definitions below are copied byte-for-byte from
an already executed development observer. New run_owned owns this executable
and its known complete nominal child; it does not resolve workspace semantics.
"""
from __future__ import annotations

from pathlib import Path
from hashlib import sha256
import ctypes, fcntl, json, os, resource, signal, stat, subprocess, sys, time

class WorkflowInterrupted(BaseException):
    pass


class WorkflowProcessOwner:
    """Ordinary Linux descendants; no privileged/PID-namespace isolation claim.

    Uses the repository owner's single-threaded subreaper, retained waitid
    identity and final ECHILD mechanism. This is an audit wrapper owner; the
    product's separate 180+3 second owner and its interface remain unchanged.
    """

    def __init__(self):
        self.enabled = False
        self.cleaning = False
        self.hold = False
        self.signals = []
        assert sys.platform == 'linux' and hasattr(os, 'WNOWAIT')
        assert signal.getsignal(signal.SIGCHLD) == signal.SIG_DFL
        assert not self.children(), 'fresh workflow owner already has children'
        try:
            os.waitid(os.P_ALL, 0, os.WEXITED | os.WNOHANG | os.WNOWAIT)
        except ChildProcessError:
            pass
        else:
            raise RuntimeError('fresh workflow owner lacks kernel ECHILD')
        parent = os.getppid()
        libc = ctypes.CDLL(None, use_errno=True)
        libc.prctl.restype = ctypes.c_int
        assert libc.prctl(36, 1, 0, 0, 0) == 0, 'subreaper unavailable'
        observed = ctypes.c_int()
        assert libc.prctl(37, ctypes.byref(observed), 0, 0, 0) == 0 and observed.value == 1
        self.enabled = True
        for number in (signal.SIGTERM, signal.SIGINT):
            signal.signal(number, self.interrupt)
        assert libc.prctl(1, signal.SIGTERM, 0, 0, 0) == 0, 'parent-death notification unavailable'
        assert os.getppid() == parent, 'workflow owner parent changed'

    def interrupt(self, number, _frame):
        self.signals.append(number)
        if not self.cleaning:
            raise WorkflowInterrupted('received signal %d' % number)

    @staticmethod
    def identity(pid):
        raw = Path('/proc/%d/stat' % pid).read_bytes()
        assert len(raw) <= 65536 and raw.startswith((str(pid) + ' (').encode())
        end = raw.rfind(b')')
        fields = raw[end + 2:].split()
        assert end >= 0 and len(fields) >= 20
        return {'pid': pid, 'ppid': int(fields[1]), 'pgid': int(fields[2]),
                'sid': int(fields[3]), 'start_ticks': int(fields[19])}

    @classmethod
    def children(cls):
        tasks = list(Path('/proc/self/task').iterdir())
        assert len(tasks) == 1 and tasks[0].name == str(os.getpid()), 'owner must remain single-threaded'
        entries = [p for p in Path('/proc').iterdir() if p.name.isdigit()]
        assert len(entries) <= 16384, 'process metadata enumeration bound exceeded'
        result = []
        for entry in entries:
            try:
                item = cls.identity(int(entry.name))
            except (FileNotFoundError, ProcessLookupError):
                continue
            if item['ppid'] == os.getpid():
                result.append(item)
        assert len(result) <= 4096, 'owned child bound exceeded'
        return result

    def finish(self, child=None):
        if self.hold:
            return {'complete': False, 'observed_echild': False,
                    'external_operator_unit_cleanup_required': True,
                    'error': 'earlier cleanup could not confirm the owned tree is empty'}
        began = time.monotonic()
        end = began + 3.0
        result = {'mechanism': 'Linux subreaper + waitid(WNOWAIT) + terminal ECHILD',
                  'cleanup_budget_seconds': 3, 'complete': False, 'observed_echild': False,
                  'live_children_killed': [], 'reaped': [], 'errors': []}
        signalled = set()
        self.cleaning = True
        try:
            assert self.enabled, 'subreaper was not enabled'
            while time.monotonic() < end:
                for item in self.children():
                    assert time.monotonic() < end, 'cleanup deadline expired'
                    pid, key = item['pid'], (item['pid'], item['start_ticks'])
                    # No handler/thread reaps here. The unreaped direct-child
                    # identity prevents PID reuse between observation and kill.
                    info = os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                    if info is None and key not in signalled:
                        try:
                            os.kill(pid, signal.SIGKILL)
                        except ProcessLookupError:
                            assert os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None
                        signalled.add(key)
                        result['live_children_killed'].append(item)
                while time.monotonic() < end:
                    try:
                        info = os.waitid(os.P_ALL, 0, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                    except ChildProcessError:
                        result['observed_echild'] = True
                        break
                    if info is None:
                        break
                    item = self.identity(info.si_pid)
                    assert item['ppid'] == os.getpid()
                    pid, status = os.waitpid(info.si_pid, os.WNOHANG)
                    assert pid == info.si_pid
                    code = os.waitstatus_to_exitcode(status)
                    result['reaped'].append(dict(item, returncode=code))
                    assert len(result['reaped']) <= 16384, 'cleanup event bound exceeded'
                    if child is not None and pid == child.pid:
                        child.returncode = code
                if result['observed_echild']:
                    break
                time.sleep(min(0.01, max(0.0, end - time.monotonic())))
            result['remaining_direct_children'] = self.children()
            result['complete'] = bool(result['observed_echild'] and not result['remaining_direct_children']
                                      and time.monotonic() <= end)
        except BaseException as error:
            result['errors'].append(type(error).__name__ + ': ' + str(error))
        finally:
            result['elapsed_seconds'] = time.monotonic() - began
            result['complete'] = bool(result['complete'] and not result['errors']
                                      and result['elapsed_seconds'] <= 3.0)
            result['interrupted_signals'] = list(self.signals)
            result['external_operator_unit_cleanup_required'] = not result['complete']
            self.hold = not result['complete']
            self.cleaning = False
        return result


def pin(raw):
    return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}


def physical(info):
    return (info.st_dev,info.st_ino,info.st_mode,info.st_nlink,info.st_uid,info.st_gid,
            info.st_size,info.st_mtime_ns,info.st_ctime_ns)


def read_file(path, limit):
    path=Path(path)
    assert path.is_absolute() and '..' not in path.parts and type(limit) is int and limit>=0
    directory=os.open('/',os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC)
    try:
        for part in path.parts[1:-1]:
            following=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=directory)
            os.close(directory);directory=following
        fd=os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=directory)
        try:
            first=os.fstat(fd)
            assert stat.S_ISREG(first.st_mode) and first.st_nlink==1 and first.st_uid in (0,os.getuid())
            assert not first.st_mode&0o022 and 0<=first.st_size<=limit
            chunks=[];left=first.st_size+1
            while left:
                raw=os.read(fd,min(left,65536))
                if not raw:break
                chunks.append(raw);left-=len(raw)
            raw=b''.join(chunks)
            assert len(raw)==first.st_size and physical(os.fstat(fd))==physical(first)
            assert physical(os.stat(path.name,dir_fd=directory,follow_symlinks=False))==physical(first)
            return raw,physical(first)
        finally:os.close(fd)
    finally:os.close(directory)


def write_new(path,raw,mode=0o600):
    path=Path(path)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_CLOEXEC,mode)
    with os.fdopen(fd,'wb') as stream:
        stream.write(raw);stream.flush();os.fsync(stream.fileno())
    assert read_file(path,len(raw))[0]==raw
    return pin(raw)


def write_json(path,value):
    return write_new(path,(json.dumps(value,sort_keys=True,indent=2)+'\n').encode())


def run_owned(executable, wire, output, *, arguments=(), timeout=35,
              fd_limit=None, stop_nominal=False):
    """Run admitted bytes and record complete streams plus strict child closure.

    The two failure controls alter only this new child process: a descriptor
    ceiling forces a post-fork pidfd failure, or a retained actual nominal pidfd
    is SIGSTOPped to exercise the original absolute 30-second native timer.
    Neither control changes an image, a compiler/nominal limit or a source.
    """
    from hepta.hia_program_selfhost import F_ADD_SEALS, F_GET_SEALS, _sealed_executable

    assert type(executable) is bytes and type(wire) is bytes
    assert timeout == 35 and fd_limit in (None, 9)
    assert not (stop_nominal and fd_limit is not None)
    output = Path(output)
    output.mkdir(mode=0o700)
    assert output.is_absolute() and stat.S_IMODE(output.stat().st_mode) == 0o700
    write_new(output / 'input.json', wire)
    report = {'schema': 'hia.typed-native-coordinator-call-owner.v1',
              'input': pin(wire), 'executable': pin(executable),
              'argv_extra': list(arguments), 'outer_call_seconds': timeout,
              'native_nominal_seconds': 30, 'environment': {'PATH': '', 'LANG': 'C'},
              'fd_limit': fd_limit, 'stop_actual_nominal': stop_nominal}
    owner = WorkflowProcessOwner()
    process = None
    executable_fd = input_fd = None
    parent_fd3_before = None
    primary_error = None
    evidence_errors = []
    captured = {}
    began = time.monotonic()
    deadline = began + timeout
    try:
        executable_fd, executable_seals = _sealed_executable(executable)
        report['executable_fd'] = executable_fd
        report['executable_seals'] = executable_seals
        child_executable_fd = executable_fd
        retained_fds = (executable_fd,)
        executable_identity = physical(os.fstat(executable_fd))
        if fd_limit is not None:
            # Only the single-threaded fork child replaces fd 3. The parent
            # may already own fd 3; its binding and descriptor flags are held
            # and checked below, never closed or replaced by this control.
            assert executable_fd >= 3
            parent_fd3_before = {'identity': list(physical(os.fstat(3))[:6]),
                                 'flags': fcntl.fcntl(3, fcntl.F_GETFD)}
            report['parent_fd3_before'] = parent_fd3_before
            child_executable_fd = 3
            retained_fds = tuple(sorted({3, executable_fd}))
            report['child_fd_layout'] = {'source_executable_fd': executable_fd,
                'exec_path_fd': 3, 'retained_at_exec': [3],
                'preexec_completed': False, 'parent_fd3_replaced': False}
        input_fd = os.memfd_create('hia-coordinator-input', os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
        position = 0
        while position < len(wire):
            count = os.write(input_fd, wire[position:])
            assert count > 0
            position += count
        os.fchmod(input_fd, 0o400)
        fcntl.fcntl(input_fd, F_ADD_SEALS, 15)
        assert fcntl.fcntl(input_fd, F_GET_SEALS) == 15
        assert os.pread(input_fd, len(wire) + 1, 0) == wire
        os.lseek(input_fd, 0, os.SEEK_SET)
        report['input_seals'] = 15

        def restrict_descriptors():
            # CPython calls this after stdio duplication and before its
            # close_fds sweep. Both 3 and the original sealed fd are included
            # in pass_fds; only this child closes the obsolete original fd.
            if executable_fd != 3:
                os.dup2(executable_fd, 3, inheritable=True)
                os.close(executable_fd)
            else:
                os.set_inheritable(3, True)
            assert physical(os.fstat(3)) == executable_identity
            assert fcntl.fcntl(3, F_GET_SEALS) == 15
            assert os.get_inheritable(3)
            # At exec only 0/1/2/3 remain. The native adapter then owns 4..8
            # before pidfd_open; the original limit 9 forces EMFILE there.
            resource.setrlimit(resource.RLIMIT_NOFILE, (fd_limit, fd_limit))

        executable_path = '/proc/self/fd/' + str(child_executable_fd)
        with (output / 'stdout').open('xb') as stdout, (output / 'stderr').open('xb') as stderr:
            os.fchmod(stdout.fileno(), 0o600)
            os.fchmod(stderr.fileno(), 0o600)
            process = subprocess.Popen([executable_path, *arguments], executable=executable_path,
                stdin=input_fd, stdout=stdout, stderr=stderr,
                cwd=output, env=report['environment'], close_fds=True,
                pass_fds=retained_fds, start_new_session=True,
                preexec_fn=restrict_descriptors if fd_limit is not None else None)
            if fd_limit is not None:
                report['child_fd_layout']['preexec_completed'] = True
            report['leader'] = owner.identity(process.pid)
            if stop_nominal:
                observed = None
                until = min(deadline, time.monotonic() + 5)
                while time.monotonic() < until and process.poll() is None:
                    children_path = Path('/proc/%d/task/%d/children' % (process.pid, process.pid))
                    try:
                        raw_children = children_path.read_bytes()
                    except FileNotFoundError:
                        # Some Linux procfs implementations omit task/children.
                        # Use the same bounded stat identity observations as
                        # the owner, selecting only this coordinator's children.
                        entries = [p for p in Path('/proc').iterdir() if p.name.isdigit()]
                        assert len(entries) <= 16384, 'process metadata enumeration bound exceeded'
                        child_pids = []
                        for entry in entries:
                            try:
                                identity = owner.identity(int(entry.name))
                            except (FileNotFoundError, ProcessLookupError):
                                continue
                            if identity['ppid'] == process.pid:
                                child_pids.append(identity['pid'])
                        assert len(child_pids) <= 4096, 'owned child bound exceeded'
                    else:
                        assert len(raw_children) <= 65536
                        child_pids = [int(raw_pid) for raw_pid in raw_children.split()]
                    for pid in child_pids:
                        pidfd = None
                        try:
                            before = owner.identity(pid)
                            if before['ppid'] != process.pid:
                                continue
                            command = Path('/proc/%d/cmdline' % pid).read_bytes()
                            if command != b'hia-admit-agent-json\0':
                                continue
                            pidfd = os.pidfd_open(pid, 0)
                            assert owner.identity(pid) == before
                            signal.pidfd_send_signal(pidfd, signal.SIGSTOP)
                            observed = dict(before, argv0='hia-admit-agent-json', signal='SIGSTOP')
                            break
                        except (FileNotFoundError, ProcessLookupError):
                            continue
                        finally:
                            if pidfd is not None:
                                os.close(pidfd)
                    if observed is not None:
                        break
                    time.sleep(0.001)
                assert observed is not None, 'actual complete nominal child was not captured; control did not run'
                report['stopped_actual_child'] = observed
            remaining = deadline - time.monotonic()
            assert remaining > 0, 'call envelope exhausted before wait'
            report['returncode'] = process.wait(timeout=remaining)
            stdout.flush()
            stderr.flush()
            os.fsync(stdout.fileno())
            os.fsync(stderr.fileno())
    except BaseException as error:
        primary_error = error
        report['primary_error'] = type(error).__name__ + ': ' + str(error)
    finally:
        report['process_owner'] = owner.finish(process)
        if process is not None:
            report['returncode'] = process.returncode
        if parent_fd3_before is not None:
            try:
                parent_fd3_after = {'identity': list(physical(os.fstat(3))[:6]),
                                    'flags': fcntl.fcntl(3, fcntl.F_GETFD)}
                report['parent_fd3_after'] = parent_fd3_after
                assert parent_fd3_after == parent_fd3_before, 'parent fd 3 binding/flags changed'
            except Exception as error:
                evidence_errors.append({'domain': 'parent-fd3', 'error': repr(error)})
        for descriptor in (input_fd, executable_fd):
            if descriptor is not None:
                try:
                    os.close(descriptor)
                except OSError as error:
                    evidence_errors.append({'domain': 'close', 'error': repr(error)})
        for name, limit in (('stdout', 8 << 20), ('stderr', (64 << 10) + 32)):
            try:
                raw, identity = read_file(output / name, limit)
                captured[name] = raw
                report[name] = dict(pin(raw), physical=list(identity))
            except Exception as error:
                evidence_errors.append({'domain': name, 'error': repr(error)})
        report['wall_seconds'] = time.monotonic() - began
        report['evidence_errors'] = evidence_errors
        try:
            write_json(output / 'RESULT.json', report)
        except Exception as error:
            if primary_error is None:
                raise
            primary_error.add_note('independent call report also failed: ' + repr(error))
    if primary_error is not None:
        raise primary_error
    cleanup = report['process_owner']
    assert (cleanup['complete'] and cleanup['observed_echild'] and not cleanup['errors']
            and not cleanup['live_children_killed'] and not cleanup['remaining_direct_children']), report
    assert not evidence_errors, report
    assert report['wall_seconds'] <= timeout, report
    return captured['stdout'], captured['stderr'], report
