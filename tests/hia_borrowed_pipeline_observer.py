"""Isolated owned-buffer observer for the explicit borrowed logical-slot ABI.

This file imports only the standard library. It accepts bytes and u64 values,
allocates every pointer itself and observes the complete u64 result in separate
guarded storage. It neither compiles source nor invokes the ELF OS trap entry.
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


def require(value, message):
    if not value:
        raise ValueError(message)


def signature(value):
    return tuple(getattr(value, name) for name in ('st_dev', 'st_ino', 'st_mode', 'st_nlink',
                 'st_uid', 'st_gid', 'st_size', 'st_mtime_ns', 'st_ctime_ns'))


def capture(path, maximum):
    path = Path(path)
    require(path.is_absolute() and '..' not in path.parts, 'absolute ordinary input required')
    fds, directories = [], []
    descriptor = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    fds.append(descriptor)
    try:
        for part in path.parts[1:-1]:
            value = os.fstat(descriptor)
            directories.append((value.st_dev, value.st_ino, value.st_mode, value.st_uid, value.st_gid))
            descriptor = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=descriptor)
            fds.append(descriptor)
        value = os.fstat(descriptor)
        directories.append((value.st_dev, value.st_ino, value.st_mode, value.st_uid, value.st_gid))
        leaf = os.open(path.name, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK,
                       dir_fd=descriptor)
        fds.append(leaf)
        before = os.fstat(leaf)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_uid in (0, os.geteuid()) and before.st_mode & 0o022 == 0
                and 0 <= before.st_size <= maximum, 'bounded independent input file required')
        chunks, size = [], 0
        while True:
            block = os.read(leaf, min(65536, maximum + 1 - size))
            if not block:
                break
            chunks.append(block)
            size += len(block)
            require(size <= maximum, 'input exceeded its bound')
        raw = b''.join(chunks)
        require(len(raw) == before.st_size and signature(before) == signature(os.fstat(leaf))
                == signature(os.stat(path.name, dir_fd=descriptor, follow_symlinks=False)),
                'input identity changed during complete read')
        return raw, signature(before), tuple(directories)
    finally:
        for fd in reversed(fds):
            os.close(fd)


def main():
    require(len(sys.argv) == 3 and sys.flags.isolated == 1 and sys.dont_write_bytecode,
            'isolated explicit borrowed observation required')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    request_path = Path(sys.argv[1])
    request_capture = capture(request_path, 65536)
    require(sha256(request_capture[0]).hexdigest() == sys.argv[2], 'complete request differs')
    request = json.loads(request_capture[0])
    require(type(request) is dict and set(request) == {'schema', 'payload', 'buffer', 'producer',
            'scalars_u64', 'expected_u64', 'entry_module_index', 'expected_sigill'}
            and request['schema'] == 'hepta.hia.borrowed-pipeline-owned-observation.v1',
            'closed borrowed observation request required')
    captured = {}
    for name, maximum in (('payload', 8 << 20), ('buffer', 1 << 20), ('producer', 8 << 20)):
        row = request[name]
        require(type(row) is dict and set(row) == {'path', 'bytes', 'sha256'}, 'closed artifact binding required')
        held = capture(row['path'], maximum)
        require(len(held[0]) == row['bytes'] and sha256(held[0]).hexdigest() == row['sha256'],
                'complete observed artifact differs: ' + name)
        captured[name] = held
    payload, buffer = captured['payload'][0], captured['buffer'][0]
    require(4352 <= len(payload) <= 8 << 20, 'complete linked borrowed payload required')
    image, descriptor = payload[:-256], payload[-256:]
    words = struct.unpack('<32Q', descriptor)
    argc, offset, extent = words[8], words[4], words[7]
    require(words[0] == int.from_bytes(b'HIABABI1', 'little') and words[1] == 1
            and words[2] == len(image) and words[3] == 232 and words[5] == 13
            and words[6] == 256 and 1 <= argc <= 16 and words[9:12] == (16, 1, 14)
            and words[12:28] == (7, *((1,) * (argc - 1)), *((0,) * (16 - argc)))
            and words[28] == int.from_bytes(b'HBR1', 'little')
            and type(request['entry_module_index']) is int and words[29] == request['entry_module_index']
            and words[30] == 256 and words[31] > 0
            and 256 <= offset <= extent - 13 and extent <= len(image)
            and len(image) % 4096 == 0, 'complete borrowed descriptor differs')
    require(image[:7] == b'\x7fELF\x02\x01\x01'
            and struct.unpack_from('<HHI', image, 16) == (2, 62, 1)
            and struct.unpack_from('<Q', image, 24)[0] == 4194304 + 232
            and struct.unpack_from('<I', image, 48)[0] == words[28]
            and image[232:234] == b'\x0f\x0b'
            and image[offset:offset + 5] == b'\x55\x48\x89\xe5\xe8'
            and image[offset + 9:offset + 13] == b'\x31\xc0\xc9\xc3',
            'actual ELF or separately resolved callable wrapper differs')
    target = offset + 9 + struct.unpack_from('<i', image, offset + 5)[0]
    require(256 <= target < extent, 'borrowed callable target lies outside actual RX code')
    scalars = request['scalars_u64']
    require(type(scalars) is list and len(scalars) == argc - 1
            and all(type(value) is int and 0 <= value < 1 << 64 for value in scalars)
            and type(request['expected_u64']) is int and 0 <= request['expected_u64'] < 1 << 64
            and type(request['expected_sigill']) is bool, 'complete u64 fixture values required')
    input_storage = ctypes.create_string_buffer(b'\xa7' * 16 + buffer + b'\x7a' * 16, len(buffer) + 32)
    slots = ctypes.create_string_buffer(argc * 16)
    result_storage = ctypes.create_string_buffer(b'\x93' * 8 + b'\xa5' * 8 + b'\x39' * 8, 24)
    struct.pack_into('<2Q', slots, 0, ctypes.addressof(input_storage) + 16, len(buffer))
    for index, value in enumerate(scalars, 1):
        struct.pack_into('<2Q', slots, index * 16, value, 0)
    input_before, slots_before = input_storage.raw, slots.raw
    mapped = mmap.mmap(-1, len(image), prot=mmap.PROT_READ | mmap.PROT_WRITE)
    mapped[:] = image
    storage = (ctypes.c_ubyte * len(image)).from_buffer(mapped)
    address = ctypes.addressof(storage)
    libc = ctypes.CDLL(None, use_errno=True)
    protect = libc.mprotect
    protect.argtypes = (ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int)
    protect.restype = ctypes.c_int
    require(protect(address, len(image), mmap.PROT_READ | mmap.PROT_EXEC) == 0,
            'actual code mapping did not become read/execute')
    require(ctypes.string_at(address, len(image)) == image, 'complete RX image differs before entry')
    for name, held in captured.items():
        require(capture(request[name]['path'], len(held[0])) == held,
                'observed input changed before native entry')
    function = ctypes.CFUNCTYPE(ctypes.c_uint32, ctypes.c_void_p, ctypes.c_void_p)(address + offset)
    status = function(ctypes.addressof(slots), ctypes.addressof(result_storage) + 8)
    actual = struct.unpack_from('<Q', result_storage.raw, 8)[0]
    require(status == 0 and input_storage.raw == input_before and slots.raw == slots_before
            and result_storage.raw[:8] == b'\x93' * 8 and result_storage.raw[16:] == b'\x39' * 8
            and ctypes.string_at(address, len(image)) == image,
            'actual borrowed result storage, guards or RX mapping changed')
    for name, held in captured.items():
        require(capture(request[name]['path'], len(held[0])) == held,
                'observed input changed after native entry')
    require(capture(request_path, 65536) == request_capture, 'complete request changed after entry')
    require(not request['expected_sigill'] and actual == request['expected_u64'],
            'actual complete u64 result differs')
    print(json.dumps({'status': 'MATCH', 'actual_u64': actual, 'abi_status': status,
                      'logical_arguments': argc, 'payload_sha256': request['payload']['sha256'],
                      'buffer_sha256': request['buffer']['sha256'], 'producer_sha256': request['producer']['sha256'],
                      'native_calls': 1, 'all_owned_storage_unchanged': True, 'result_guards_unchanged': True,
                      'complete_rx_unchanged': True, 'file_identity_unchanged': True,
                      'os_entry_called': False, 'whole_native_delivery_qualified': False}, sort_keys=True), flush=True)
    del function, storage
    mapped.close()


if __name__ == '__main__':
    main()
