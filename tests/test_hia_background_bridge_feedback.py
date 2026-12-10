"""Native bridge return-width and HIA error-renderer feedback regressions.

The capsule tests execute its actual x86-64 bytes with controlled providers.
The policy tests execute the exact development author; they do not qualify
the complete native release or the installed background optimizer.
"""
from __future__ import annotations

import ctypes
import mmap
from pathlib import Path
import platform
import struct
import subprocess
import tempfile
import unittest

from tools import generate_hia_background_optimizer_bridge_paths as owner
from tools import generate_hia_background_optimizer_bridge_paths_packer as packer


ROOT = Path(__file__).resolve().parents[1]
ARGS = (ctypes.c_void_p, ctypes.c_uint64) * 3
POLICY = ctypes.CFUNCTYPE(ctypes.c_uint32, *ARGS)
PROVIDER = ctypes.CFUNCTYPE(ctypes.c_uint64, *ARGS)


def put(buffer, offset, value):
    struct.pack_into('<Q', buffer, offset, value)


def word(buffer, offset):
    return struct.unpack_from('<Q', buffer, offset)[0]


def author_namespace():
    values = dict(length=len, byte=lambda value, at: value[at],
                  word_load=word, word_store=put,
                  store=lambda value, at, byte: value.__setitem__(at, byte & 255),
                  choose=lambda condition, yes, no: yes if condition else no)
    exec(compile('from __future__ import annotations\n' + owner.source_program(),
                 '<exact-HIA-background-author>', 'exec'), values)
    return values


class ErrorRendererFeedbackTests(unittest.TestCase):
    def setUp(self):
        self.policy = author_namespace()

    def buffers(self, size, feedback):
        output, work = bytearray(262144), bytearray(262144)
        put(work, owner.C['ERROR_WORK'], size)
        put(output, owner.C['FEEDBACK'], feedback)
        output[owner.C['ERO']:owner.C['ERO'] + min(size, 4096)] = b'x' * min(size, 4096)
        return output, work

    def test_accepts_the_exact_nonzero_renderer_byte_count(self):
        for size in (1, 17, 4096):
            with self.subTest(size=size):
                output, work = self.buffers(size, size)
                result = self.policy['render_error'](output, work, 202)
                self.assertEqual(result, 9)
                self.assertEqual(word(output, owner.C['PHASE']), 201)
                self.assertEqual(word(output, owner.C['RQ'] + 96), size)
                self.assertEqual(output[owner.C['RQ'] + 128:owner.C['RQ'] + 128 + size],
                                 b'x' * size)

    def test_refuses_zero_stale_or_out_of_range_renderer_feedback(self):
        for size, feedback in ((17, 0), (17, 16), (17, 18), (0, 0),
                               (4097, 4097), (17, (1 << 32) + 17)):
            with self.subTest(size=size, feedback=feedback):
                output, work = self.buffers(size, feedback)
                result = self.policy['render_error'](output, work, 202)
                self.assertEqual(result, 10)
                self.assertEqual(word(output, owner.C['ERROR']), 7)
                self.assertEqual(word(output, owner.C['DETAIL']), 202)


@unittest.skipUnless(platform.machine().lower() in ('x86_64', 'amd64')
                     and platform.system() == 'Linux',
                     'the capsule has an explicit Linux x86-64 ABI')
class NativeProviderReturnTests(unittest.TestCase):
    def test_provider_feedback_keeps_all_64_return_bits(self):
        for expected in (0, 1, 0xffffffff, 0x100000000,
                         0x1234567800000001, 0xffffffffffffffff):
            with self.subTest(value=hex(expected)):
                calls, failures = [], []

                @PROVIDER
                def provider(*args):
                    calls.append(args)
                    return expected

                @POLICY
                def policy(source, source_size, output, output_size, work, work_size):
                    try:
                        buf = (ctypes.c_ubyte * output_size).from_address(output)
                        if word(buf, 256) == 0:
                            put(buf, 256, 1)
                            put(buf, 0, ctypes.cast(provider, ctypes.c_void_p).value)
                            put(buf, 8, 0)
                            for index in range(6):
                                put(buf, 16 + index * 8, index + 1)
                            return 9
                        put(buf, 128, word(buf, 3840))
                        return 0
                    except BaseException as error:
                        failures.append(repr(error))
                        return 0xfffffffd

                trampoline = b'\x48\xb8' + struct.pack(
                    '<Q', ctypes.cast(policy, ctypes.c_void_p).value) + b'\xff\xe0'
                image = packer.reference_object([trampoline])
                headers = word(image, 40)
                offset, size = struct.unpack_from('<QQ', image, headers + 64 + 24)
                self.assertEqual(offset, 64)
                text = image[offset:offset + size]
                memory = mmap.mmap(-1, len(text), prot=mmap.PROT_READ | mmap.PROT_WRITE)
                memory.write(text)
                address = ctypes.addressof(ctypes.c_char.from_buffer(memory))
                libc = ctypes.CDLL(None, use_errno=True)
                libc.mprotect.argtypes = (ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int)
                libc.mprotect.restype = ctypes.c_int
                self.assertEqual(libc.mprotect(address, len(text), mmap.PROT_READ | mmap.PROT_EXEC), 0)
                try:
                    source = ctypes.create_string_buffer(128)
                    output = ctypes.create_string_buffer(262144)
                    work = ctypes.create_string_buffer(262144)
                    result = POLICY(address)(source, 128, output, 262144, work, 262144)
                    self.assertEqual(failures, [])
                    self.assertEqual(result, 0)
                    self.assertEqual(calls, [(1, 2, 3, 4, 5, 6)])
                    self.assertEqual(word(output, 128), expected)
                finally:
                    memory.close()

    def test_complete_readable_assembly_matches_the_packed_capsule(self):
        with tempfile.TemporaryDirectory(prefix='hia-bridge-capsule-') as directory:
            output = Path(directory)
            subprocess.run(['as', '--64', '-o', str(output / 'bridge.o'),
                            str(ROOT / 'tools/hia_background_optimizer_bridge_paths_bridge.S')],
                           check=True, timeout=10, capture_output=True)
            subprocess.run(['objcopy', '-O', 'binary', '--only-section=.text',
                            str(output / 'bridge.o'), str(output / 'bridge.bin')],
                           check=True, timeout=10, capture_output=True)
            self.assertEqual((output / 'bridge.bin').read_bytes(), packer.BRIDGE)
            self.assertEqual(packer.EXPORT_SIZE, len(packer.BRIDGE))


if __name__ == '__main__':
    unittest.main()
