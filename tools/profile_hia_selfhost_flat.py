"""Six bounded original-B3 IP observations with complete dynamic RX readback.

This is a diagnostic, not a performance or cold qualification. The unchanged
1107-byte observer maps the unchanged compiler. Ptrace observes its successful
mprotect transition, then compares every compiler byte before execution and at
the exit event. Original expected source, output and workspace are compared;
only the observer's elapsed-time field is excluded from that comparison.
"""
from __future__ import annotations

import argparse
import bisect
from collections import Counter
import ctypes
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import resource
import signal
import struct
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))
from tools import hia_front_inline_mapping_observer as support

SUPPORT_SHA = '3561c083c4376fb39c329514a9fc540ed1ff86b8c64b229dcd95afdd77307917'
COMPILER_SHA = 'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'
OBSERVER_SHA = '830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30'
PTRACE_SYSCALL = 24
PTRACE_GET_SYSCALL_INFO = 0x420e
WORK = 120
CLEANUP = 3
TARGET_WALL = 20
STREAM_LIMIT = 8 << 20
LIMITS = {resource.RLIMIT_CPU: (10, 10), resource.RLIMIT_AS: (256 << 20, 256 << 20),
          resource.RLIMIT_STACK: (8 << 20, 8 << 20), resource.RLIMIT_CORE: (0, 0),
          resource.RLIMIT_FSIZE: (16 << 20, 16 << 20)}


class SyscallInfo(ctypes.Structure):
    _fields_ = [('op', ctypes.c_ubyte), ('pad', ctypes.c_ubyte * 3), ('arch', ctypes.c_uint),
               ('instruction_pointer', ctypes.c_ulonglong), ('stack_pointer', ctypes.c_ulonglong),
               ('data', ctypes.c_ulonglong * 8)]


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def sealed_input(raw):
    fd = os.memfd_create('hia-original-b3-profile-input', os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    at = 0
    while at < len(raw):
        n = os.write(fd, raw[at:])
        if n <= 0:
            raise OSError('short immutable profile input write')
        at += n
    os.lseek(fd, 0, os.SEEK_SET)
    fcntl.fcntl(fd, getattr(fcntl, 'F_ADD_SEALS', 1033), 15)
    if fcntl.fcntl(fd, getattr(fcntl, 'F_GET_SEALS', 1034)) != 15:
        raise OSError('immutable profile input was not sealed')
    return fd


def bounded_output():
    fd = os.memfd_create('hia-original-b3-profile-output', os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    os.ftruncate(fd, STREAM_LIMIT)
    fcntl.fcntl(fd, getattr(fcntl, 'F_ADD_SEALS', 1033), 6)
    if fcntl.fcntl(fd, getattr(fcntl, 'F_GET_SEALS', 1034)) != 6:
        raise OSError('profile output extent was not sealed')
    return fd


def read_maps(descriptor):
    os.lseek(descriptor, 0, os.SEEK_SET)
    raw = os.read(descriptor, 65536)
    if len(raw) >= 65536:
        raise ValueError('native maps exceed the registered observation bound')
    return raw.decode()


def flat_observation(pid, memory, maps, address, expected):
    lines = read_maps(maps)
    found = []
    for line in lines.splitlines():
        fields = line.split(None, 5)
        lo, hi = (int(x, 16) for x in fields[0].split('-'))
        if lo <= address < hi:
            if (lo != address or hi < address + len(expected) or fields[1] != 'r-xp'
                    or int(fields[2], 16) != 0 or int(fields[4]) != 0):
                raise ValueError('compiler is not in the exact anonymous RX mapping')
            found.append({'start': lo, 'end': hi, 'permissions': fields[1], 'file_offset': 0})
    if len(found) != 1:
        raise ValueError('compiler anonymous RX mapping is missing or ambiguous')
    loaded = os.pread(memory, len(expected), address)
    if loaded != expected:
        raise ValueError('complete actual loaded compiler bytes differ')
    return {'pid': pid, 'mapping': found[0], 'complete_loaded_bytes': pin(loaded),
            'every_loaded_byte_equal': True}, lines


def function_for(offset, mapping):
    if not 0 <= offset < mapping['compiler_bytes']:
        return '<outside-compiler>'
    rows = mapping['functions']
    index = bisect.bisect_right([r['start'] for r in rows], offset) - 1
    return '<public-wrapper>' if index < 0 else rows[index]['name']


def stack_context(memory, maps_text, registers, address, mapping):
    bounds = []
    for line in maps_text.splitlines():
        fields = line.split(None, 5)
        if len(fields) == 6 and fields[5] == '[stack]':
            bounds.append(tuple(int(v, 16) for v in fields[0].split('-')))
    if len(bounds) != 1:
        raise ValueError('sample stack mapping is ambiguous')
    lo, hi = bounds[0]
    frame = int(registers.rbp)
    chain = []
    for _ in range(16):
        if frame % 8 or not lo <= frame <= hi - 16 or frame < int(registers.rsp):
            break
        raw = os.pread(memory, 16, frame)
        if len(raw) != 16:
            raise ValueError('short actual stack-frame read')
        following, returned = struct.unpack('<2Q', raw)
        offset = returned - address - 1
        chain.append({'frame': frame, 'return_ip': returned, 'offset': offset,
                      'function': function_for(offset, mapping)})
        if following <= frame:
            break
        frame = following
    return chain


def one(directory, executable, observer_bytes, compiler, source, wanted, mapping, interval, deadline):
    directory.mkdir(mode=0o700, exist_ok=False)
    beginning = time.monotonic()
    deadline = min(deadline, beginning + TARGET_WALL)
    payload = b'HIAOBS02' + struct.pack('<6Q', len(compiler), len(source), 1 << 20, 1 << 20, 0x5a, (1 << 64)-1) + compiler + source
    inp, out, err = sealed_input(payload), bounded_output(), bounded_output()
    identity = support.stat_id(executable)
    pid = None
    reaped = False
    memory = maps = None
    report = {'interval_us': interval, 'samples': [], 'events': [], 'passed': False,
              'performance_measurement': False, 'input': pin(payload), 'stdin_seals': 15,
              'output_extent_bytes': STREAM_LIMIT, 'output_extent_seals': 6,
              'target_limits': {str(k): list(v) for k, v in LIMITS.items()},
              'observer_intrinsic_file_limit_preserved': 16 << 20,
              'target_work_seconds': TARGET_WALL, 'cleanup_seconds': CLEANUP}
    try:
        pid = os.fork()
        if pid == 0:
            try:
                for kind, limit in LIMITS.items():
                    resource.setrlimit(kind, limit)
                (directory / 'limits.json').write_text(json.dumps({str(k): list(resource.getrlimit(k)) for k in LIMITS}, sort_keys=True) + '\n')
                os.dup2(inp, 0); os.dup2(out, 1); os.dup2(err, 2)
                os.closerange(3, 1024)
                support.ptrace(support.PTRACE_TRACEME, 0)
                os.kill(os.getpid(), signal.SIGSTOP)
                os.execve(str(executable), ['child'], {'PATH': '', 'LANG': 'C', 'LC_ALL': 'C', 'TZ': 'UTC'})
            except BaseException:
                os.write(2, traceback.format_exc().encode())
                os._exit(125)
        status = support.wait_event(pid, deadline)
        if not os.WIFSTOPPED(status) or os.WSTOPSIG(status) != signal.SIGSTOP:
            raise ValueError(('missing initial trace stop', status))
        support.ptrace(support.PTRACE_SETOPTIONS, pid, data=support.OPTIONS | 1)
        support.ptrace(support.PTRACE_CONT, pid)
        status = support.wait_event(pid, deadline)
        if not os.WIFSTOPPED(status) or os.WSTOPSIG(status) != signal.SIGTRAP or status >> 16 != 4:
            raise ValueError(('missing exact exec stop', status))
        actual = Path('/proc/%d/exe' % pid).stat()
        if (actual.st_dev, actual.st_ino) != identity[:2] or actual.st_size != len(observer_bytes):
            raise ValueError('actual observer executable identity differs')
        memory = os.open('/proc/%d/mem' % pid, os.O_RDONLY)
        maps = os.open('/proc/%d/maps' % pid, os.O_RDONLY)
        report['observer_before'] = support.memory_observation(pid, memory, maps, observer_bytes, identity[:2])
        pending = None
        address = None
        support.ptrace(PTRACE_SYSCALL, pid)
        for step in range(500):
            status = support.wait_event(pid, deadline)
            if not os.WIFSTOPPED(status) or os.WSTOPSIG(status) != (signal.SIGTRAP | 0x80) or status >> 16:
                raise ValueError(('unexpected stop before compiler mprotect', status))
            info = SyscallInfo()
            count = support.ptrace(PTRACE_GET_SYSCALL_INFO, pid, address=ctypes.sizeof(info), data=ctypes.byref(info))
            if count < 24 or info.arch != 0xc000003e or info.op not in (1, 2):
                raise ValueError('authoritative syscall entry/exit information unavailable')
            if info.op == 1:
                nr, *args = [int(x) for x in info.data[:7]]
                pending = (args[0], args[1]) if nr == 10 and args[2] == 5 and args[1] == len(compiler) else None
            elif pending is not None:
                if ctypes.c_longlong(info.data[0]).value != 0 or int(info.data[1]) & 255:
                    raise ValueError('actual compiler mprotect failed')
                address = pending[0]
                report['compiler_before'], _ = flat_observation(pid, memory, maps, address, compiler)
                report['events'].append({'kind': 'actual-mprotect-returned', 'address': address, 'bytes': pending[1], 'syscall_stops': step + 1})
                break
            support.ptrace(PTRACE_SYSCALL, pid)
        if address is None:
            raise ValueError('compiler mprotect was not observed inside the bound')
        support.ptrace(support.PTRACE_CONT, pid)
        requested = False
        tick = time.monotonic() + (interval / 1000000 if interval else 0)
        while True:
            got, status = os.waitpid(pid, os.WNOHANG)
            if not got:
                now = time.monotonic()
                if now >= deadline:
                    raise TimeoutError('original B3 diagnostic target deadline')
                if interval and not requested and now >= tick:
                    os.kill(pid, signal.SIGSTOP); requested = True
                time.sleep(0.0002)
                continue
            if os.WIFEXITED(status) or os.WIFSIGNALED(status):
                reaped = True
                report['returncode'] = os.waitstatus_to_exitcode(status)
                break
            if not os.WIFSTOPPED(status):
                raise ValueError(('unexpected target wait status', status))
            sig, event = os.WSTOPSIG(status), status >> 16
            if event == 6:
                report['compiler_after'], _ = flat_observation(pid, memory, maps, address, compiler)
                report['observer_after'] = support.memory_observation(pid, memory, maps, observer_bytes, identity[:2])
                report['events'].append({'kind': 'ptrace-exit'})
                support.ptrace(support.PTRACE_CONT, pid); requested = False
            elif sig == signal.SIGSTOP and requested:
                regs = support.Registers()
                support.ptrace(support.PTRACE_GETREGS, pid, data=ctypes.byref(regs))
                if len(report['samples']) >= 50000:
                    raise ValueError('original IP sample bound exceeded')
                offset = int(regs.rip) - address
                context = stack_context(memory, read_maps(maps), regs, address, mapping)
                report['samples'].append({'rip': int(regs.rip), 'offset': offset,
                    'function': function_for(offset, mapping), 'rsp': int(regs.rsp), 'rbp': int(regs.rbp), 'callers': context})
                support.ptrace(support.PTRACE_CONT, pid); requested = False
                tick = time.monotonic() + interval / 1000000
            else:
                raise ValueError(('unexpected sampling signal/event', sig, event))
        if report['returncode'] != 0 or 'compiler_after' not in report:
            raise ValueError('original native compiler failed or final RX readback is absent')
        streams = []
        for name, descriptor in (('stdout', out), ('stderr', err)):
            size = os.lseek(descriptor, 0, os.SEEK_CUR)
            if not 0 <= size <= STREAM_LIMIT:
                raise ValueError('actual output exceeded the sealed stream extent')
            fcntl.fcntl(descriptor, getattr(fcntl, 'F_ADD_SEALS', 1033), 15)
            raw = os.pread(descriptor, size, 0)
            if len(raw) != size:
                raise ValueError('short complete native output readback')
            (directory / name).write_bytes(raw)
            report[name] = pin(raw); streams.append(raw)
        stdout, stderr = streams
        if (stderr or len(stdout) != len(wanted) or stdout[:16] != wanted[:16]
                or stdout[24:] != wanted[24:]):
            raise ValueError('complete original source/output/workspace differs')
        if support.stat_id(executable) != identity or executable.read_bytes() != observer_bytes:
            raise ValueError('original observer file changed')
        actual_limits = json.loads((directory / 'limits.json').read_text())
        if actual_limits != {str(k): list(v) for k, v in LIMITS.items()}:
            raise ValueError('actual target limits differ')
        if interval and not report['samples']:
            raise ValueError('sampling call produced no IP observations')
        report['complete_original_semantics_equal'] = True
        report['ignored_response_bytes'] = {'offset': 16, 'length': 8, 'meaning': 'native elapsed nanoseconds only'}
        report['passed'] = True
    except BaseException:
        report['error'] = traceback.format_exc()
        raise
    finally:
        if pid and not reaped:
            cleanup = time.monotonic()
            try: os.kill(pid, signal.SIGKILL)
            except ProcessLookupError: pass
            while time.monotonic() - cleanup < CLEANUP:
                try: got, status = os.waitpid(pid, os.WNOHANG)
                except ChildProcessError: reaped = True; break
                if got:
                    if os.WIFEXITED(status) or os.WIFSIGNALED(status): reaped = True; break
                    if os.WIFSTOPPED(status):
                        try: support.ptrace(support.PTRACE_CONT, pid, data=signal.SIGKILL)
                        except OSError: pass
                time.sleep(0.001)
            report['actual_cleanup_seconds'] = time.monotonic() - cleanup
        # Failure observations retain the actual bytes written before cleanup.
        # These partial streams never substitute for a complete success receipt.
        for name, descriptor in (('stdout', out), ('stderr', err)):
            if not (directory / name).exists():
                size = os.lseek(descriptor, 0, os.SEEK_CUR)
                if 0 <= size <= STREAM_LIMIT:
                    raw = os.pread(descriptor, size, 0)
                    (directory / name).write_bytes(raw)
                    report['partial_' + name] = pin(raw)
        for fd in (inp, out, err, memory, maps):
            if fd is not None:
                try: os.close(fd)
                except OSError: pass
        report['child_reaped'] = reaped
        report['instrumented_wall_seconds'] = time.monotonic() - beginning
        (directory / 'REPORT.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    return report


def profile(inputs, output, capture_sha256):
    inputs, output = Path(inputs).resolve(), Path(output).resolve()
    if platform.machine() != 'x86_64' or ctypes.sizeof(SyscallInfo) != 88:
        raise ValueError('profile requires the declared Linux x86_64 ABI')
    if sha256(Path(support.__file__).read_bytes()).hexdigest() != SUPPORT_SHA:
        raise ValueError('complete original mapping observer support differs')
    raw = (inputs / 'CAPTURE.json').read_bytes()
    if sha256(raw).hexdigest() != capture_sha256:
        raise ValueError('frozen complete input manifest differs')
    capture = json.loads(raw)
    files = {name: (inputs / name).read_bytes() for name in capture['files']}
    if any(pin(files[name]) != expected for name, expected in capture['files'].items()):
        raise ValueError('complete frozen input readback differs')
    compiler, executable_bytes = files['B3.flat'], files['native-observer.elf']
    if (len(compiler) != 641344 or sha256(compiler).hexdigest() != COMPILER_SHA
            or len(executable_bytes) != 1107 or sha256(executable_bytes).hexdigest() != OBSERVER_SHA):
        raise ValueError('fixed original B3 or physical observer differs')
    mapping = json.loads(files['FUNCTION-MAP.json'])
    if mapping['compiler_sha256'] != COMPILER_SHA or mapping['compiler_bytes'] != len(compiler) or len(mapping['functions']) != 127:
        raise ValueError('original native function map differs')
    rows = mapping['functions']
    if (rows[0]['start'] != 62 or rows[-1]['end'] != len(compiler)
            or any(r['index'] != i or not 0 <= r['start'] < r['end'] <= len(compiler)
                   or compiler[r['start']:r['start']+32].hex() != r['prefix_hex']
                   for i, r in enumerate(rows))
            or any(a['end'] != b['start'] for a, b in zip(rows, rows[1:]))):
        raise ValueError('complete compiler function interval map differs')
    output.mkdir(mode=0o700, exist_ok=False)
    deadline = time.monotonic() + WORK
    plan = {'schema': 'hepta.hia.original-b3-ip-profile.v1', 'capture_sha256': capture_sha256,
        'calls': [{'case': case, 'interval_us': interval} for case in ('selfhost', 'renamed') for interval in (None, 1000, 1700)],
        'qualification': False, 'performance_measurement': False, 'work_seconds': WORK, 'cleanup_seconds': CLEANUP,
        'cpu_seconds': 10, 'address_bytes': 256 << 20, 'stack_bytes': 8 << 20,
        'observer_intrinsic_file_limit': 16 << 20, 'sealed_output_extent_per_stream': STREAM_LIMIT,
        'complete_dynamic_RX_before_after': True, 'function_map': pin(files['FUNCTION-MAP.json']),
        'writes_target_registers_or_memory': False}
    (output / 'FROZEN-PLAN.json').write_text(json.dumps(plan, indent=2, sort_keys=True) + '\n')
    report = {'schema': plan['schema'], 'passed': False, 'calls': [], 'performance_measurement': False, 'whole_cold_qualified': False}
    try:
        for index, call in enumerate(plan['calls']):
            case, interval = call['case'], call['interval_us']
            result = one(output / ('call-' + str(index)), inputs / 'native-observer.elf', executable_bytes,
                compiler, files[case + '.source'], files[case + '.expected'], mapping, interval, deadline)
            leaf, inclusive = Counter(), Counter()
            for sample in result['samples']:
                leaf[sample['function']] += 1
                inclusive.update({sample['function'], *(r['function'] for r in sample['callers'])} - {'<outside-compiler>', '<public-wrapper>'})
            report['calls'].append({**call, 'samples': len(result['samples']), 'leaf': leaf.most_common(),
                'inclusive': inclusive.most_common(), 'receipt': pin((output / ('call-' + str(index)) / 'REPORT.json').read_bytes())})
        if len(report['calls']) != 6 or any((inputs / name).read_bytes() != value for name, value in files.items()):
            raise ValueError('original call inventory or immutable inputs changed')
        try: os.waitpid(-1, os.WNOHANG)
        except ChildProcessError: report['echild'] = True
        else: raise ValueError('unexpected live or unreaped child after sampling')
        report['passed'] = True
    finally:
        (output / 'REPORT.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, required=True)
    parser.add_argument('--capture-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--worker', action='store_true')
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(profile(args.inputs, args.output, args.capture_sha256), sort_keys=True))
        return 0
    from tools.hia_selfhost_process_owner import run_owned
    out = args.output.resolve()
    out.mkdir(mode=0o700, exist_ok=False)
    result = run_owned([sys.executable, str(Path(__file__).resolve()), '--worker', '--inputs', str(args.inputs.resolve()),
        '--capture-sha256', args.capture_sha256, '--output', str(out / 'profile')], cwd=ROOT,
        env={'PATH': '/usr/bin:/bin', 'PYTHONPATH': str(ROOT), 'PYTHONDONTWRITEBYTECODE': '1',
             'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8', 'TMPDIR': str(out)},
        stdout_path=out / 'stdout.log', stderr_path=out / 'stderr.log', receipt_path=out / 'owner.json',
        qualification_seconds=WORK, cleanup_seconds=CLEANUP)
    print(json.dumps(result, sort_keys=True))
    return 0 if result.get('status') == 'OWNED_PROCESS_COMPLETED' and result.get('returncode') == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main())
