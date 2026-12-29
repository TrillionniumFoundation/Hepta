"""Bounded sealed-ELF construction transport; this is not a Worker entry.

The source builder's original 120-second subprocess window is retained.
The surrounding original process owner has 180 seconds and cleanup3; the
child refuses before dispatch unless the entire native window still fits.
"""
from __future__ import annotations
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import stat
import struct
import subprocess
import sys
import time

SCHEMA = 'hepta.hia.current-worker-core-elf-call.v1'
CAPACITY = 64 << 20
NATIVE_SECONDS = 120
OWNER_SECONDS = 180
NATIVE = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid', 'st_gid',
          'st_size', 'st_mtime_ns', 'st_ctime_ns')

def require(value, message):
    if not value: raise ValueError(message)

def identity(st): return {key: getattr(st, key) for key in NATIVE}

def read(path, bound):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path, 'canonical ELF construction input required')
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_uid == os.geteuid()
      and not before.st_mode & 0o022 and 0 < before.st_size <= bound, 'bounded private ELF input required')
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        require(identity(os.fstat(fd)) == identity(before), 'ELF input changed on open')
        chunks, size = [], 0
        while True:
            raw = os.read(fd, min(65536, before.st_size + 1 - size))
            if not raw: break
            size += len(raw); require(size <= before.st_size, 'ELF input grew')
            chunks.append(raw)
        require(size == before.st_size and identity(before) == identity(os.fstat(fd))
          == identity(path.lstat()), 'complete ELF input changed')
        return b''.join(chunks), identity(before)
    finally: os.close(fd)

def publish(folder, name, data):
    require(Path(name).name == name and name not in ('', '.', '..') and type(data) is bytes,
            'plain complete construction output required')
    p = folder / name
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC | os.O_NOFOLLOW, 0o400)
    try:
        view = memoryview(data)
        while view:
            size = os.write(fd, view); require(size > 0, 'short ELF output write'); view = view[size:]
        require(os.fstat(fd).st_size == len(data), 'ELF output extent differs')
    finally: os.close(fd)
    return {'path': str(p), 'bytes': len(data), 'sha256': sha256(data).hexdigest()}

def unique(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, 'duplicate ELF request field'); out[key] = value
    return out

def run(path):
    raw, request_identity = read(path, 65536)
    request = json.loads(raw, object_pairs_hook=unique)
    require(type(request) is dict and set(request) == {'schema', 'operation', 'image', 'image_sha256',
      'input', 'input_sha256', 'output_directory'} and request['schema'] == SCHEMA
      and (request['operation'] is None or type(request['operation']) is str
           and request['operation'] in ('build', 'pack')), 'closed source-builder ELF request required')
    folder = Path(request['output_directory'])
    require(folder.is_absolute() and folder.resolve(strict=True) == folder and Path(path).parent == folder
      and stat.S_IMODE(folder.stat().st_mode) == 0o700, 'private ELF output directory required')
    image, image_identity = read(request['image'], CAPACITY)
    wire, input_identity = read(request['input'], CAPACITY)
    require(image.startswith(b'\x7fELF\x02\x01\x01') and len(image) >= 176
      and struct.unpack_from('<H', image, 18)[0] == 62
      and sha256(image).hexdigest() == request['image_sha256']
      and sha256(wire).hexdigest() == request['input_sha256'], 'complete selected ELF or input differs')
    owner_raw, _ = read(folder / 'owner.json.request.json', 65536)
    owned = json.loads(owner_raw, object_pairs_hook=unique)
    require(owned['qualification_seconds'] == OWNER_SECONDS and owned['cleanup_seconds'] == 3
      and owned['deadline_ns'] - time.monotonic_ns() > (NATIVE_SECONDS + 3) * 1_000_000_000,
      'complete original 120-second native window does not fit before dispatch')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (CAPACITY, CAPACITY))
    fd = os.memfd_create('hia-current-core-source-build', os.MFD_ALLOW_SEALING | os.MFD_CLOEXEC)
    try:
        view = memoryview(image)
        while view:
            count = os.write(fd, view); require(count > 0, 'short sealed ELF write'); view = view[count:]
        fcntl.fcntl(fd, getattr(fcntl, 'F_ADD_SEALS', 1033), 15)
        seals = fcntl.fcntl(fd, getattr(fcntl, 'F_GET_SEALS', 1034))
        require(seals == 15 and os.pread(fd, len(image) + 1, 0) == image, 'sealed ELF bytes differ')
        selected = '/proc/self/fd/' + str(fd)
        command = [selected] + ([] if request['operation'] is None else [request['operation']])
        out_fd = os.open(folder / 'output.bin', os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o400)
        err_fd = os.open(folder / 'native-stderr.bin', os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o400)
        try:
            require(owned['deadline_ns'] - time.monotonic_ns() > (NATIVE_SECONDS + 3) * 1_000_000_000,
                    'complete native window no longer fits immediately before dispatch')
            started = time.monotonic_ns()
            result = subprocess.run(command, input=wire, stdout=out_fd, stderr=err_fd, env={'PATH': ''},
              cwd=folder, timeout=NATIVE_SECONDS, pass_fds=(fd,))
            elapsed = time.monotonic_ns() - started
            require(result.returncode == 0 and os.fstat(err_fd).st_size == 0
              and 0 < os.fstat(out_fd).st_size <= CAPACITY,
              'native Core source construction refused or exceeded its output extent')
        finally:
            os.close(out_fd); os.close(err_fd)
        require(fcntl.fcntl(fd, getattr(fcntl, 'F_GET_SEALS', 1034)) == seals
          and os.pread(fd, len(image) + 1, 0) == image, 'selected sealed ELF changed')
    finally: os.close(fd)
    for item, expected_raw, expected_identity, bound in (
      (path, raw, request_identity, 65536), (request['image'], image, image_identity, CAPACITY),
      (request['input'], wire, input_identity, CAPACITY)):
        observed, physical = read(item, bound)
        require(observed == expected_raw and physical == expected_identity, 'ELF call input changed after return')
    produced, _ = read(folder / 'output.bin', CAPACITY)
    files = {name: {'path': str(folder / leaf), 'bytes': len(data), 'sha256': sha256(data).hexdigest()}
      for name, leaf, data in (('output', 'output.bin', produced), ('native_stderr', 'native-stderr.bin', b''))}
    receipt = {'schema': SCHEMA, 'status': 'returned', 'operation': request['operation'],
      'request_sha256': sha256(raw).hexdigest(), 'image_sha256': sha256(image).hexdigest(),
      'input_sha256': sha256(wire).hexdigest(), 'input_bytes': len(wire),
      'native_seconds': NATIVE_SECONDS, 'native_elapsed_ns': elapsed, 'returncode': result.returncode,
      'environment': {'PATH': ''}, 'seal_mask': seals, 'input_unchanged': True,
      'complete_selected_elf_rechecked': True, 'files': files,
      'native_input_identity': {'request': request_identity, 'image': image_identity, 'input': input_identity},
      'installed_worker_qualified': False}
    ref = publish(folder, 'CALL.json', (json.dumps(receipt, sort_keys=True, indent=2) + '\n').encode())
    print(json.dumps({'schema': SCHEMA, 'status': 'returned', 'receipt': ref}, sort_keys=True), flush=True)
    return 0

if __name__ == '__main__': raise SystemExit(run(Path(sys.argv[1])))
