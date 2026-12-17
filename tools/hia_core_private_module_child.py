"""Disposable native transport for reviewed current-Core module controls.

This stdlib-only child copies pinned bytes and makes one bounded call. It does
not parse/compile HIA, emit instructions, resolve relocations, or grant an
execution permission from an object marker. A separately reviewed caller binds
every exact target and uses the existing Linux process owner. These trusted
development inputs are not a sandbox for arbitrary executable submissions.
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
import struct
import sys
import time

MIB = 1 << 20
INITIAL_BUDGET = 3221225728
EXPLICIT_CONTROL_BUDGETS = (0, 1, INITIAL_BUDGET, (6291456 << 9) | 1, (6291456 << 9) | 2)
ELF_FLAGS = int.from_bytes(b'HCP1', 'little')
ABI_MAGIC = b'HIACPAB1'
PROFILES = {
    'bootstrap-flat': (MIB, MIB, MIB),
    'module-object-flat': (MIB, MIB, MIB),
    'module-linker-flat': (8 * MIB, 8 * MIB, 16 * MIB),
    'private-core': (MIB, MIB, MIB),
    'private-module-object': (MIB, MIB, MIB),
    'private-module-linker': (8 * MIB, 8 * MIB, 16 * MIB),
}
FIELDS = {'profile', 'image', 'image_sha256', 'source', 'source_sha256',
          'capacity', 'workspace_bytes', 'budget', 'output_fill', 'workspace_fill'}


def require(value, reason):
    if not value:
        raise ValueError(reason)


def unique(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'duplicate request key')
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs)


def identity(path):
    value = path.lstat()
    require(stat.S_ISREG(value.st_mode) and value.st_nlink == 1,
            'native input must be an ordinary single-link file')
    require(not any(part.is_symlink() for part in (path, *path.parents)),
            'native input has a symbolic-link path')
    return tuple(getattr(value, field) for field in (
        'st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink',
        'st_size', 'st_mtime_ns', 'st_ctime_ns'))


def read(path):
    before = identity(path)
    raw = path.read_bytes()
    require(before == identity(path) and len(raw) == before[6], 'native input changed during read')
    return raw, before


def shared_array(path, size, fill):
    descriptor = os.open(path, os.O_RDWR | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        os.ftruncate(descriptor, max(1, size))
        region = mmap.mmap(descriptor, max(1, size), flags=mmap.MAP_SHARED,
                           prot=mmap.PROT_READ | mmap.PROT_WRITE)
        region[:max(1, size)] = bytes([fill]) * max(1, size)
        region.flush()
    finally:
        os.close(descriptor)
    array = (ctypes.c_char * max(1, size)).from_buffer(region)
    return region, array


def private_entry(payload):
    require(4096 + 256 <= len(payload) <= 8 * MIB, 'private linked image extent differs')
    descriptor = payload[-256:]
    words = struct.unpack('<32Q', descriptor)
    require(descriptor[:8] == ABI_MAGIC and words[1] == 1 and words[2] == len(payload) - 256,
            'private descriptor framing differs')
    require(words[3] == 232 and words[6] == 256 and words[8:12] == (3, 16, 3, 14),
            'control entry is not the exact three-buffer/u32 Core signature')
    require(words[12:28] == (6, 7, 7) + (0,) * 13,
            'control entry logical types differ')
    require(words[28:] == (ELF_FLAGS, INITIAL_BUDGET, 256, 1),
            'private descriptor ABI or budget differs')
    image, offset, extent, end = payload[:-256], words[4], words[5], words[7]
    require(256 <= offset < end <= len(image) and 30 <= extent <= end - offset,
            'private entry is outside its RX text')
    require(image[:16] == b'\x7fELF\x02\x01\x01' + b'\0' * 9,
            'private image identification differs')
    require(struct.unpack_from('<HHIQQQ', image, 16) == (2, 62, 1, 4194536, 64, 0)
            and struct.unpack_from('<I6H', image, 48) == (ELF_FLAGS, 64, 56, 3, 0, 0, 0),
            'private image header differs')
    require(struct.unpack_from('<II6Q', image, 64) ==
            (1, 5, 0, 4194304, 4194304, end, end, 4096), 'private RX segment differs')
    require(struct.unpack_from('<II6Q', image, 120) ==
            (1, 6, len(image), 4194304 + len(image), 4194304 + len(image), 0, 0, 4096),
            'private image must have no runtime data segment')
    require(struct.unpack_from('<II6Q', image, 176) ==
            (1685382481, 6, 0, 0, 0, 0, 0, 16), 'private stack descriptor differs')
    require(image[232:256] == b'\x0f\x0b' + b'\0' * 22, 'process entry is not the fixed refusal')
    require(image[offset:offset + 8] == bytes.fromhex('f7c2ff0100007409'),
            'private entry does not start before the live budget guard')
    return image, offset


def main():
    require(sys.platform == 'linux' and len(sys.argv) == 3, 'fixed Linux native child arguments required')
    request_path = Path(sys.argv[1]).absolute()
    request_raw, request_stat = read(request_path)
    require(len(request_raw) <= 16384 and sha256(request_raw).hexdigest() == sys.argv[2],
            'native request pin differs')
    request = unique(request_raw)
    require(type(request) is dict and set(request) == FIELDS, 'native request keys differ')
    profile = request['profile']
    require(profile in PROFILES, 'unsupported native control profile')
    input_limit, output_limit, workspace_limit = PROFILES[profile]
    capacity, workspace_size = request['capacity'], request['workspace_bytes']
    budget = request['budget']
    require(type(capacity) is int and 0 <= capacity <= output_limit
            and type(workspace_size) is int and 0 <= workspace_size <= workspace_limit,
            'native control capacities exceed their distinct profile')
    require(type(budget) is int and budget in EXPLICIT_CONTROL_BUDGETS,
            'native control budget is not a declared positive or refusal case')
    is_private = profile.startswith('private-')
    require(is_private or budget == INITIAL_BUDGET,
            'flat wrappers own their unchanged initial budget')
    for field in ('output_fill', 'workspace_fill'):
        require(type(request[field]) is int and 0 <= request[field] <= 255, 'invalid initial fill byte')
    image_path, source_path = Path(request['image']), Path(request['source'])
    require(image_path.is_absolute() and source_path.is_absolute(), 'native inputs require absolute paths')
    payload, image_stat = read(image_path)
    source, source_stat = read(source_path)
    require(sha256(payload).hexdigest() == request['image_sha256']
            and sha256(source).hexdigest() == request['source_sha256'], 'native input pin differs')
    require(len(source) <= input_limit and 0 < len(payload) <= 8 * MIB, 'native input extent differs')

    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    libc = ctypes.CDLL(None, use_errno=True)
    libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
    libc.prctl.restype = ctypes.c_int
    require(libc.prctl(4, 0, 0, 0, 0) == 0 and libc.prctl(3, 0, 0, 0, 0) == 0,
            'cannot disable native child core dumps')
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 * MIB, 256 * MIB))
    resource.setrlimit(resource.RLIMIT_STACK, (8 * MIB, 8 * MIB))
    resource.setrlimit(resource.RLIMIT_FSIZE, (16 * MIB, 16 * MIB))
    resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))

    offset = 0
    image = payload
    if is_private:
        image, offset = private_entry(payload)
    else:
        require(len(image) <= 4 * MIB, 'flat image exceeds the original loader extent')
    mapped = mmap.mmap(-1, len(image), prot=mmap.PROT_READ | mmap.PROT_WRITE)
    mapped.write(image)
    address = ctypes.addressof(ctypes.c_char.from_buffer(mapped))
    libc.mprotect.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int]
    libc.mprotect.restype = ctypes.c_int
    if libc.mprotect(address, len(image), mmap.PROT_READ | mmap.PROT_EXEC):
        raise OSError(ctypes.get_errno(), 'mprotect reviewed native image')

    source_array = ctypes.create_string_buffer(source, max(1, len(source)))
    output_region, output = shared_array(request_path.parent / 'output.bin', capacity, request['output_fill'])
    workspace_region, workspace = shared_array(request_path.parent / 'workspace.bin', workspace_size, request['workspace_fill'])
    forbidden = sorted(name for name in sys.modules if name == 'hepta' or name.startswith(('hepta.', 'tools.', 'generate_hia_')))
    require(not forbidden, 'native child loaded project authoring or verifier modules')
    slots = (ctypes.c_uint64 * 6)(
        ctypes.addressof(source_array), len(source), ctypes.addressof(output), capacity,
        ctypes.addressof(workspace), workspace_size)
    result_slots = (ctypes.c_uint64 * 2)(0, 0)
    original_slots = tuple(slots)
    started = time.monotonic_ns()
    if is_private:
        # SysV puts these three arguments in RDI, RSI and RDX respectively.
        # The private callee's RAX is deliberately ignored.
        entry = ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint64)(address + offset)
        entry(slots, result_slots, budget)
        returned = result_slots[0]
    else:
        entry = ctypes.CFUNCTYPE(ctypes.c_uint64, *([ctypes.c_void_p, ctypes.c_uint64] * 3))(address)
        returned = entry(source_array, len(source), output, capacity, workspace, workspace_size)
    elapsed = time.monotonic_ns() - started
    output_region.flush()
    workspace_region.flush()
    output_raw, workspace_raw = output_region[:capacity], workspace_region[:workspace_size]
    require(capacity != 0 or output_region[:1] == bytes([request['output_fill']]),
            'zero-length output sentinel changed')
    require(workspace_size != 0 or workspace_region[:1] == bytes([request['workspace_fill']]),
            'zero-length workspace sentinel changed')
    require(source_array.raw[:len(source)] == source, 'native callee modified its retained read buffer')
    require(tuple(slots) == original_slots and result_slots[1] == 0,
            'private descriptor slots or unused result word changed')
    require(ctypes.string_at(address, len(image)) == image, 'native code mapping changed')
    require(read(request_path) == (request_raw, request_stat)
            and read(image_path) == (payload, image_stat)
            and read(source_path) == (source, source_stat), 'native inputs changed during the call')
    print(json.dumps({'schema': 'hia.core-private-native-child.v1', 'status': 'returned',
        'profile': profile, 'result_u64': returned, 'native_elapsed_ns': elapsed,
        'image_sha256': sha256(payload).hexdigest(), 'source_sha256': sha256(source).hexdigest(),
        'source_unchanged': True, 'image_unchanged': True, 'input_files_unchanged': True,
        'zero_length_sentinels_unchanged': True,
        'output_sha256': sha256(output_raw).hexdigest(), 'workspace_sha256': sha256(workspace_raw).hexdigest(),
        'output_bytes': capacity, 'workspace_bytes': workspace_size,
        'budget': budget, 'private_result_word1': result_slots[1] if is_private else None,
        'result_convention': 'RSI slot0; RAX unspecified' if is_private else 'original flat wrapper u64',
        'forbidden_project_modules_loaded': forbidden,
        'limits': {'cpu_seconds': 10, 'address_bytes': 256 * MIB, 'stack_bytes': 8 * MIB,
                   'core_dumpable': False, 'file_bytes': 16 * MIB},
        'loader': 'pinned byte copy; RW-to-RX; exactly one ABI call; no emission or relocation'}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

