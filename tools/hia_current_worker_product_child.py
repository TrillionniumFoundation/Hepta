"""Disposable flat-ABI loader for six closed native construction views.

The views preserve the original static-object, embedder, linker and packer
capacities. This is a build transport, not a Worker entry or an installation
authority. The ordinary one-MiB compiler loader is not modified.
"""
from __future__ import annotations
import ctypes
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import resource
import stat
import sys
import time

SCHEMA = 'hepta.hia.current-worker-product-call.v1'
MIB = 1 << 20
VIEWS = {
    'nominal-object': (8, 72 + 65536, 0),
    'nominal-embed': (MIB, MIB, 0),
    'nominal-link': (64 * MIB, 8 * MIB, 16 * MIB),
    'safe-seven-pack': (64 + 8 * MIB, 8 * MIB, 0),
    'typed-coordinator': ((14 * MIB) + 65536, (14 * MIB) + 65536, 16384),
    'typed-manifest': (131072, (14 * MIB) + 65536, 16384),
}
CANARY = b'\xd7' * 32
NATIVE = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_uid', 'st_gid',
          'st_size', 'st_mtime_ns', 'st_ctime_ns')

def require(value, message):
    if not value:
        raise ValueError(message)

def identity(st):
    return {key: getattr(st, key) for key in NATIVE}

def read(path, bound):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path,
            'canonical construction input required')
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and before.st_uid == os.geteuid() and not before.st_mode & 0o022
            and 0 < before.st_size <= bound, 'bounded owned construction input required')
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        require(identity(os.fstat(fd)) == identity(before), 'opened input changed')
        parts, count = [], 0
        while True:
            raw = os.read(fd, min(65536, before.st_size + 1 - count))
            if not raw:
                break
            count += len(raw)
            require(count <= before.st_size, 'construction input grew')
            parts.append(raw)
        require(count == before.st_size and identity(os.fstat(fd)) == identity(before)
                == identity(path.lstat()), 'complete input identity changed')
        return b''.join(parts), identity(before)
    finally:
        os.close(fd)

def publish(folder, name, data):
    require(Path(name).name == name and name not in ('', '.', '..'), 'plain output required')
    path = folder / name
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o400)
    try:
        view = memoryview(data)
        while view:
            n = os.write(fd, view)
            require(n > 0, 'short construction output write')
            view = view[n:]
        require(os.fstat(fd).st_size == len(data), 'construction output extent differs')
    finally:
        os.close(fd)
    return {'path': str(path), 'bytes': len(data), 'sha256': sha256(data).hexdigest()}

def run(path):
    request_raw, request_identity = read(path, 65536)
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, 'duplicate construction request field')
            result[key] = value
        return result
    request = json.loads(request_raw, object_pairs_hook=unique)
    require(type(request) is dict and set(request) == {
        'schema', 'view', 'image', 'image_sha256', 'input', 'input_sha256', 'output_directory'}
        and request['schema'] == SCHEMA and request['view'] in VIEWS,
        'closed construction request required')
    folder = Path(request['output_directory'])
    require(folder.is_absolute() and folder.resolve(strict=True) == folder
            and Path(path).parent == folder and stat.S_IMODE(folder.stat().st_mode) == 0o700,
            'private construction directory required')
    wire_limit, capacity, workspace_size = VIEWS[request['view']]
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 * MIB, 256 * MIB))
    resource.setrlimit(resource.RLIMIT_STACK, (8 * MIB, 8 * MIB))
    resource.setrlimit(resource.RLIMIT_FSIZE, (64 * MIB, 64 * MIB))
    resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))
    libc = ctypes.CDLL(None, use_errno=True)
    libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
    libc.prctl.restype = ctypes.c_int
    require(libc.prctl(4, 0, 0, 0, 0) == 0 and libc.prctl(3, 0, 0, 0, 0) == 0,
            'disposable loader core dump suppression failed')
    image, image_identity = read(request['image'], MIB)
    wire, wire_identity = read(request['input'], wire_limit)
    require(sha256(image).hexdigest() == request['image_sha256']
            and sha256(wire).hexdigest() == request['input_sha256'], 'selected construction bytes differ')
    mapped = mmap.mmap(-1, len(image), prot=mmap.PROT_READ | mmap.PROT_WRITE)
    mapped.write(image)
    address = ctypes.addressof(ctypes.c_char.from_buffer(mapped))
    libc.mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
    libc.mprotect.restype = ctypes.c_int
    require(libc.mprotect(address, len(image), mmap.PROT_READ | mmap.PROT_EXEC) == 0,
            'construction image RX transition failed')
    entry = ctypes.CFUNCTYPE(ctypes.c_uint64, *([ctypes.c_void_p, ctypes.c_uint64] * 3))(address)
    buffers = [bytearray(CANARY + wire + CANARY),
               bytearray(CANARY + bytes(capacity) + CANARY),
               bytearray(CANARY + bytes(workspace_size) + CANARY)]
    pointers = [ctypes.addressof(ctypes.c_ubyte.from_buffer(raw)) + len(CANARY) for raw in buffers]
    forbidden = [name for name in sys.modules if name.startswith('hepta.') or name.startswith('generate_hia_')]
    require(not forbidden, 'construction child imported a language implementation')
    started = time.monotonic_ns()
    result = int(entry(pointers[0], len(wire), pointers[1], capacity,
                       pointers[2] if workspace_size else None, workspace_size))
    elapsed = time.monotonic_ns() - started
    require(0 < result <= capacity and result < 1 << 32,
            'native construction refused its original bounded view')
    require(all(raw[:32] == CANARY and raw[-32:] == CANARY for raw in buffers)
            and memoryview(buffers[0])[32:-32] == wire
            and not any(memoryview(buffers[1])[32 + result:-32]),
            'native construction changed an immutable input, canary or output tail')
    for name, original in ((path, request_identity), (request['image'], image_identity),
                           (request['input'], wire_identity)):
        require(identity(Path(name).lstat()) == original, 'construction input pathname identity changed')
    files = {
        'output': publish(folder, 'output.bin', memoryview(buffers[1])[32:-32]),
        'source_after': publish(folder, 'source-after.bin', memoryview(buffers[0])[32:-32]),
        'workspace': publish(folder, 'workspace.bin', memoryview(buffers[2])[32:-32]),
    }
    receipt = {'schema': SCHEMA, 'status': 'returned', 'view': request['view'],
        'request_sha256': sha256(request_raw).hexdigest(), 'image_sha256': sha256(image).hexdigest(),
        'input_sha256': sha256(wire).hexdigest(), 'input_bytes': len(wire),
        'result_u64': result, 'abi_status': 0, 'core_u32': result,
        'native_elapsed_ns': elapsed, 'input_unchanged': True, 'all_canaries_unchanged': True,
        'output_tail_zero': True, 'forbidden_compiler_modules_loaded': forbidden,
        'limits': {'cpu_seconds': 10, 'address_bytes': 256 * MIB, 'stack_bytes': 8 * MIB,
                   'input_limit': wire_limit, 'output_capacity': capacity,
                   'workspace_bytes': workspace_size}, 'files': files,
        'native_input_identity': {'request': request_identity, 'image': image_identity, 'input': wire_identity},
        'installation_qualified': False}
    publish(folder, 'CALL.json', (json.dumps(receipt, sort_keys=True, indent=2) + '\n').encode())
    print(json.dumps({'schema': SCHEMA, 'status': 'returned', 'result_u64': result,
                      'receipt': str(folder / 'CALL.json')}, sort_keys=True), flush=True)
    return 0

if __name__ == '__main__':
    raise SystemExit(run(Path(sys.argv[1])))
