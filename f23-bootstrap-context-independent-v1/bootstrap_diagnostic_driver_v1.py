"""One fresh bootstrap diagnostic; immutable product, outer-process-only trace.

Preparation does not import or execute this module. Runtime requires the exact
separately reviewed request, containing this complete file's SHA-256.
"""
import argparse
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import struct
import subprocess
import sys
import time

SAFE_ENV = {'PATH': '', 'LANG': 'C', 'LC_ALL': 'C', 'TZ': 'UTC'}
TRACE = ('execve,execveat,getpid,getppid,getuid,clock_gettime,openat,close,'
         'fstat,newfstatat,fcntl,wait4,memfd_create,fchmod,read,pread64,'
         'write,pwrite64,lseek,ftruncate,fsync,mkdirat,sendfile,fork,'
         'vfork,clone,clone3,prctl,exit,exit_group')

def require(value, message):
    if not value:
        raise ValueError(message)

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()

def create(path, raw):
    handle = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(handle, 'wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())

def stamp(value):
    return {name: getattr(value, 'st_' + name) for name in
            ('dev', 'ino', 'nlink', 'mode', 'uid', 'gid', 'rdev', 'size', 'mtime_ns', 'ctime_ns')}

def absolute(path):
    path = Path(path)
    require(path.is_absolute() and '..' not in path.parts, 'nonabsolute or parent-traversing path')
    for part in (path, *path.parents):
        if part.exists() or part.is_symlink():
            require(not part.is_symlink(), 'symlink path: ' + str(part))
    return path

def read_bound(path, maximum=None):
    path = absolute(path)
    before = stamp(path.lstat())
    require(stat.S_ISREG(before['mode']) and before['nlink'] == 1, 'nonregular or multiply linked file')
    if maximum is not None:
        require(before['size'] <= maximum, 'file exceeds exact read bound')
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(descriptor, 'rb') as stream:
        require(stamp(os.fstat(stream.fileno())) == before, 'opened file identity changed')
        raw = stream.read(before['size'] + 1)
        require(len(raw) == before['size'], 'file extent changed')
        require(stamp(os.fstat(stream.fileno())) == before, 'file changed while read')
    require(stamp(path.lstat()) == before, 'file path changed while read')
    return raw, before

def git(source, *arguments):
    return subprocess.check_output(
        ['/usr/bin/git', '--no-replace-objects', '-C', str(source), *arguments],
        env=dict(SAFE_ENV, GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0'),
        timeout=30)

def source_inventory(source, request):
    require(git(source, 'rev-parse', 'HEAD').decode().strip() == request['source_head'], 'source head changed')
    require(git(source, 'rev-parse', 'HEAD^{tree}').decode().strip() == request['source_tree'], 'source tree changed')
    require(git(source, 'status', '--porcelain') == b'', 'source checkout is not clean')
    listing = git(source, 'ls-tree', '-r', '-z', '-l', '--full-tree', 'HEAD')
    rows = []
    for entry in listing.split(b'\0'):
        if not entry:
            continue
        header, raw_name = entry.split(b'\t', 1)
        mode, kind, expected, raw_size = header.split()
        name = raw_name.decode('utf-8')
        require(mode in (b'100644', b'100755') and kind == b'blob', 'unexpected source entry type')
        require(not name.startswith('/') and all(x not in ('', '.', '..') for x in name.split('/')), 'source path escaped')
        raw, metadata = read_bound(source / name, int(raw_size))
        identity = pin(raw)
        require(identity['bytes'] == int(raw_size) and identity['git_blob'] == expected.decode(), 'source bytes differ: ' + name)
        require(bool(metadata['mode'] & 0o111) == (mode == b'100755'), 'source executable mode differs')
        rows.append({'path': name, **identity, 'stat': metadata})
    require(len(rows) == request['source_files'], 'source file count changed')
    require(sum(row['bytes'] for row in rows) == request['source_bytes'], 'source byte count changed')
    return rows

def directory_inventory(root):
    root = absolute(root)
    rows = []
    for directory, names, files in os.walk(root, followlinks=False):
        for name in sorted(names):
            path = Path(directory) / name
            require(stat.S_ISDIR(path.lstat().st_mode) and not path.is_symlink(), 'output directory redirected')
        for name in sorted(files):
            path = Path(directory) / name
            raw, metadata = read_bound(path)
            rows.append({'path': str(path.relative_to(root)), **pin(raw), 'stat': metadata})
    return sorted(rows, key=lambda row: row['path'])

def load_request(path):
    raw, _ = read_bound(path, 262144)
    request = json.loads(raw)
    require(request['schema'] == 'hia.f23.bootstrap-rc74-diagnostic.request.v1', 'request schema differs')
    require(request['source_head'] == '9bc700ad066756e89f02071f6796804fd7fb21d9', 'unreviewed product')
    require(request['source_tree'] == '3bec677c931562458f2351f4bb98c9ef02bd0c32', 'unreviewed product tree')
    require(request['owner_seconds'] == 180 and request['cleanup_seconds'] == 3, 'original owner budgets differ')
    require(request['native_inner_owner_seconds'] == 180 and request['native_inner_cleanup_seconds'] == 3, 'native budget declaration differs')
    require(request['trace_syscalls'] == TRACE and request['follow_forks'] is False, 'trace scope differs')
    require(pin(Path(__file__).read_bytes())['sha256'] == request['driver_sha256'], 'driver differs from request')
    return request, raw

def launch_image(request):
    """The single traced PID retains its identity across this execveat."""
    source = absolute(request['source_path'])
    output = absolute(request['output_path'])
    image = source / request['entry']['path']
    raw, original = read_bound(image, request['entry']['bytes'])
    expected = {name: request['entry'][name] for name in ('bytes', 'sha256', 'git_blob')}
    require(pin(raw) == expected, 'bootstrap image differs')
    require(os.execve in os.supports_fd, 'fd execve unavailable; no pathname fallback')
    descriptor = os.memfd_create('hia-cold-build', os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    cursor = 0
    while cursor < len(raw):
        amount = os.write(descriptor, raw[cursor:])
        require(amount > 0, 'short image write')
        cursor += amount
    os.fchmod(descriptor, 0o500)
    fcntl.fcntl(descriptor, fcntl.F_ADD_SEALS, 15)
    require(fcntl.fcntl(descriptor, fcntl.F_GET_SEALS) == 15, 'image seals differ')
    require(os.pread(descriptor, len(raw) + 1, 0) == raw, 'sealed image readback differs')
    # Product stdout/stderr are separate from launcher/tracer diagnostics.
    for number, name in ((1, 'native.stdout'), (2, 'native.stderr')):
        target = output / name
        require(target.lstat().st_size == 0 and stat.S_ISREG(target.lstat().st_mode), 'native stream is not fresh')
        handle = os.open(target, os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW | os.O_CLOEXEC)
        os.dup2(handle, number)
        os.close(handle)
    stat_raw = Path('/proc/self/stat').read_bytes()
    fields = stat_raw[stat_raw.rfind(b')') + 2:].split()
    identity = {'pid': os.getpid(), 'ppid': os.getppid(), 'start_ticks': int(fields[19]),
                'pgid': os.getpgrp(), 'sid': os.getsid(0), 'monotonic_ns': time.monotonic_ns(),
                'image': expected, 'source_image_stat': original,
                'memfd_stat': stamp(os.fstat(descriptor)), 'memfd_number': descriptor, 'seals': 15,
                'trace_scope': 'this PID only; no fork following; same PID executes exact sealed image',
                'argv': ['hia-cold-build', '--source', str(source), '--bootstrap',
                         str(source / 'native/bootstrap/linux-x86_64/bin'), '--output', str(output / 'toolchain')],
                'environment': SAFE_ENV}
    create(output / 'entry-launch.json', wire(identity))
    os.execve(descriptor, identity['argv'], SAFE_ENV)
    raise AssertionError('fd execve returned')

def extract_packets(trace_raw, output):
    """Read complete, nontruncated pread bytes; never fill an absent byte."""
    pattern = re.compile(r'pread64\((\d+)(?:<[^>]*>)?, "((?:\\x[0-9a-f]{2})*)"(\.\.\.)?, (\d+), (\d+)\) += (\d+)')
    pending = {}
    packets = []
    for line_number, line in enumerate(trace_raw.decode('utf-8', 'strict').splitlines(), 1):
        closed = re.search(r'\bclose\((\d+)(?:<[^>]*>)?\)', line)
        if closed is not None:
            pending.pop(int(closed.group(1)), None)
        allocated = re.search(r'\b(?:openat|memfd_create)\(.*\) += (\d+)', line)
        if allocated is not None:
            pending.pop(int(allocated.group(1)), None)
        match = pattern.search(line)
        if match is None:
            continue
        fd, text, truncated, requested, offset, result = match.groups()
        fd, offset, result = int(fd), int(offset), int(result)
        payload = bytes.fromhex(text.replace('\\x', ''))
        if truncated is not None or len(payload) != result:
            continue
        if offset == 0 and result <= 256:
            pending[fd] = {'kind': None, 'extent': None, 'data': bytearray(), 'lines': []}
        record = pending.get(fd)
        if record is None or offset != len(record['data']):
            continue
        record['data'].extend(payload)
        record['lines'].append(line_number)
        if record['extent'] is None:
            if len(record['data']) < 8:
                continue
            magic = record['data'][:8]
            if magic == b'HIATBIK1':
                record.update(kind='inner-stdout', extent=128)
            elif magic == b'HIACOR01':
                record.update(kind='owner-header', extent=256)
            else:
                del pending[fd]
                continue
        if len(record['data']) == record['extent']:
            name = '%s-%02d.bin' % (record['kind'], len(packets))
            packet = bytes(record['data'])
            create(output / name, packet)
            packets.append({'kind': record['kind'], 'fd': fd, 'trace_lines': record['lines'],
                            'path': name, **pin(packet)})
            del pending[fd]
        elif len(record['data']) > record['extent']:
            del pending[fd]
    return {'packets': packets,
            'inner_128_captured': any(row['kind'] == 'inner-stdout' for row in packets),
            'owner_256_captured': any(row['kind'] == 'owner-header' for row in packets),
            'limitation': 'Only bytes actually returned by traced pread calls are extracted. A failure before the original read leaves the packet NOT_CAPTURED; no CI/old run bytes or guessed zero padding are substituted.'}

def run(request_path):
    request, request_raw = load_request(request_path)
    source = absolute(request['source_path'])
    output = absolute(request['output_path'])
    old = absolute(request['original_failed_output'])
    require(not output.exists(), 'diagnostic output already exists; no reuse')
    require(output.parent.is_dir() and stat.S_IMODE(output.parent.stat().st_mode) & 0o022 == 0, 'diagnostic parent is not privately owned')
    require(output.parent.stat().st_uid == os.geteuid(), 'diagnostic parent owner differs')
    output.mkdir(mode=0o700)
    create(output / 'request.json', request_raw)
    before = source_inventory(source, request)
    create(output / 'source.before.json', wire(before))
    old_before = directory_inventory(old)
    require(len(old_before) == 67, 'original failed output inventory changed')
    create(output / 'original-failed.before.json', wire(old_before))
    for name in ('native.stdout', 'native.stderr'):
        create(output / name, b'')
    owner_path = source / 'tools/hia_selfhost_process_owner.py'
    owner_raw, _ = read_bound(owner_path, 17601)
    require(pin(owner_raw)['git_blob'] == '6f600ab75894859b9840c0311cc8891a67b6c53a', 'original owner implementation changed')
    spec = importlib.util.spec_from_file_location('original_bootstrap_diagnostic_owner', owner_path)
    owner_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(owner_module)
    trace_path = output / 'outer-entry.syscalls.trace'
    command = ['/usr/bin/strace', '-qq', '-ttt', '-T', '-v', '-s', '256', '-xx', '-yy',
               '-e', 'trace=' + TRACE, '-o', str(trace_path), '--', sys.executable, '-I', '-S', '-B',
               str(Path(__file__).absolute()), '--request', str(Path(request_path).absolute()), '--launch-image']
    require('-f' not in command and '-ff' not in command and '-D' not in command, 'trace must not follow or detach')
    create(output / 'command.json', wire({'argv': command, 'env': SAFE_ENV, 'cwd': str(source),
                                        'owner_seconds': 180, 'cleanup_seconds': 3}))
    started = time.monotonic_ns()
    result = {'schema': 'hia.f23.bootstrap-rc74-diagnostic.result.v1', 'source_head': request['source_head'],
              'source_tree': request['source_tree'], 'request': pin(request_raw),
              'whole_original_ci_qualified': False, 'original_failure_reclassified': False,
              'qualification_granted_by_diagnostic': False, 'complete': False}
    try:
        observed = owner_module.run_owned(command, cwd=source, env=SAFE_ENV,
            stdout_path=output / 'observer.stdout', stderr_path=output / 'observer.stderr',
            receipt_path=output / 'diagnostic.owner.json', qualification_seconds=180, cleanup_seconds=3)
        result['owner'] = observed
        result['elapsed_ns'] = time.monotonic_ns() - started
        if trace_path.exists():
            trace_raw, _ = read_bound(trace_path)
            result['trace'] = pin(trace_raw)
            result['extracted'] = extract_packets(trace_raw, output)
            exit_codes = re.findall(rb'\bexit(?:_group)?\((\d+)\)', trace_raw)
            result['last_traced_exit_syscall'] = int(exit_codes[-1]) if exit_codes else None
            create(output / 'outer-entry.trace-tail.txt', b'\n'.join(trace_raw.splitlines()[-96:]) + b'\n')
        result['complete'] = True
    except BaseException as error:
        result['error'] = type(error).__name__ + ': ' + str(error)
        raise
    finally:
        result['elapsed_ns'] = time.monotonic_ns() - started
        result['source_all_bytes_and_recorded_metadata_unchanged'] = False
        result['original_failed_all_bytes_and_recorded_metadata_unchanged'] = False
        result['post_observation_errors'] = []
        try:
            after = source_inventory(source, request)
            create(output / 'source.after.json', wire(after))
            result['source_all_bytes_and_recorded_metadata_unchanged'] = after == before
        except BaseException as error:
            result['post_observation_errors'].append({'scope': 'source', 'error': type(error).__name__ + ': ' + str(error)})
        try:
            old_after = directory_inventory(old)
            create(output / 'original-failed.after.json', wire(old_after))
            result['original_failed_all_bytes_and_recorded_metadata_unchanged'] = old_after == old_before
        except BaseException as error:
            result['post_observation_errors'].append({'scope': 'original-failed-output', 'error': type(error).__name__ + ': ' + str(error)})
        result['native_streams'] = {name: pin((output / name).read_bytes()) for name in ('native.stdout', 'native.stderr')}
        try:
            result['new_output_files'] = directory_inventory(output / 'toolchain') if (output / 'toolchain').exists() else []
        except BaseException as error:
            result['post_observation_errors'].append({'scope': 'new-toolchain-output', 'error': type(error).__name__ + ': ' + str(error)})
        result['limitations'] = [
            'Fresh output path, supervisor and process IDs differ from the original failed invocation.',
            'The exact original bootstrap image is loaded through a fresh sealed memfd; the frontend coordinator and its 360-second stage wrapper are not rerun.',
            'The original native inner owner keeps 180 seconds plus 3 seconds cleanup. The additional original Python owner also caps this diagnostic at 180 plus 3; that cap is diagnostic, not a replacement qualification budget.',
            'ptrace and complete trace writes consume real time. No original deadline is paused or extended; descendant compilation is not traced.',
            'No unobserved live phase is invented. Last syscalls and complete returned packets permit a phase attribution only when the original source path is unambiguous.',
            'strace decodes stat fields but does not preserve unnamed raw struct padding; this observation does not prove equality of unrecorded padding.',
            'Success here cannot turn the original rc74 or the full cold/interface/install gates into PASS.'
        ]
        if result['post_observation_errors']:
            result['complete'] = False
        create(output / 'result.json', wire(result))
        require(result['source_all_bytes_and_recorded_metadata_unchanged'], 'source identity is not confirmed unchanged')
        require(result['original_failed_all_bytes_and_recorded_metadata_unchanged'], 'original failed output identity is not confirmed unchanged')
    print(json.dumps({'output': str(output), 'complete': result['complete'], 'owner_status': result.get('owner', {}).get('status'),
                      'whole_original_ci_qualified': False, 'result': pin((output / 'result.json').read_bytes())}, sort_keys=True), flush=True)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--request', required=True, type=Path)
    parser.add_argument('--launch-image', action='store_true')
    arguments = parser.parse_args()
    if arguments.launch_image:
        launch_image(load_request(arguments.request)[0])
    else:
        run(arguments.request)
