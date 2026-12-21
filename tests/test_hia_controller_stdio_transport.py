"""Controller transport compatibility; tiny payloads are test fixtures only.

Production payloads are compiled and packed by HIA. These tests isolate the
restored syscall/descriptor boundary and do not qualify a complete controller.
"""
from __future__ import annotations

import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import struct
import subprocess
import tempfile
import unittest

from tools import generate_hia_controller_stdio_packer as author

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / 'tests/fixtures/hia_controller_stdio_prefixes.json'
# Linux UAPI values also work with Python builds that omit the named constants.
F_ADD_SEALS = getattr(fcntl, 'F_ADD_SEALS', 1033)
F_GET_SEALS = getattr(fcntl, 'F_GET_SEALS', 1034)
REQUIRED_SEALS = 15


class ControllerStdioSourceTests(unittest.TestCase):
    def test_all_five_transports_equal_the_original_bytes(self):
        record = json.loads(FIXTURE.read_bytes())
        self.assertEqual(record['original_commit'],
                         'a0d6c384250da3d19dccc235c46e303cb98a553d')
        self.assertEqual(record['original_author_blob'],
                         'f89e13e550acce93cc4a9ff1b7114ee3763b6240')
        self.assertEqual(tuple(row['mode'] for row in record['modes']),
                         author.PACK_MODES)
        for row in record['modes']:
            with self.subTest(mode=row['mode']):
                prefix, call = author.template(row['mode'])
                self.assertEqual(prefix, bytes.fromhex(row['prefix_hex']))
                self.assertEqual(sha256(prefix).hexdigest(), row['prefix_sha256'])
                self.assertEqual((len(prefix), call),
                                 (row['bytes'], row['call_offset']))

    def test_all_ten_controller_filters_keep_the_original_modes(self):
        self.assertEqual(author.MODES, {
            'mcp-request': 0, 'mcp-reply': 1, 'mcp-terminal': 1,
            'mcp-catalog': 1, 'job-terminal-receipt': 1,
            'mcp-negotiation': 2, 'mcp-uri': 3,
            'mcp-input-schema': 6, 'mcp-response-schema': 6,
            'mcp-proof-schema': 6,
        })
        for mode in (-1, 4, 5, 7, 22, True, '1'):
            with self.subTest(mode=mode):
                with self.assertRaises(ValueError):
                    author.template(mode)

    def test_the_retained_hia_source_replays_with_current_core(self):
        from hepta.hia_agent_assembly import assemble_program

        source = (ROOT / author.SOURCE).read_text()
        self.assertEqual(source, author.render())
        assemble_program(source)


@unittest.skipUnless(platform.system() == 'Linux' and platform.machine() == 'x86_64',
                     'the original controller transport is Linux x86-64')
class ControllerStdioNativeTransportTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix='hia-controller-stdio-')
        self.addCleanup(self.directory.cleanup)

    def executable(self, mode, payload):
        # This fixture packer is never a production constructor.
        prefix, call = author.template(mode)
        body = bytearray(prefix + payload)
        struct.pack_into('<QQ', body, 96, len(body), len(body))
        struct.pack_into('<i', body, call, len(prefix) - call - 4)
        path = Path(self.directory.name) / ('transport-' + str(mode))
        path.write_bytes(body)
        path.chmod(0o700)
        return path

    def run_image(self, mode, payload, data=b'{}', *, size=None, seal=True,
                  extra=(), stdout=subprocess.PIPE):
        path = self.executable(mode, payload)
        fd = os.memfd_create('hia-controller-input', os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
        try:
            os.write(fd, data)
            if size is not None:
                os.ftruncate(fd, size)
            os.lseek(fd, 0, os.SEEK_SET)
            if seal:
                fcntl.fcntl(fd, F_ADD_SEALS, REQUIRED_SEALS)
                self.assertEqual(fcntl.fcntl(fd, F_GET_SEALS) & REQUIRED_SEALS,
                                 REQUIRED_SEALS)
            return subprocess.run([str(path), *extra], stdin=fd, stdout=stdout,
                                  stderr=subprocess.PIPE, timeout=3, check=False,
                                  env={})
        finally:
            os.close(fd)

    @staticmethod
    def returning(value):
        return b'\xb8' + struct.pack('<I', value) + b'\xc3'

    def test_fixed_descriptors_append_only_the_exact_declared_extent(self):
        for mode, length in ((0, 88), (2, 112), (3, 24)):
            for value in (length, length - 1, length + 1, 0xfffffff0):
                with self.subTest(mode=mode, value=value):
                    result = self.run_image(mode, self.returning(value))
                    expected = struct.pack('<Q', value)
                    if value == length:
                        expected += bytes(length)
                    self.assertEqual((result.returncode, result.stdout, result.stderr),
                                     (0, expected, b''))

    def test_variable_results_keep_status_only_and_body_boundaries(self):
        capacity = author.INPUT_MAX + 32
        for value in (0, 1, 2, 19, capacity, capacity + 1, 0xfffffff0):
            with self.subTest(value=value):
                result = self.run_image(1, self.returning(value))
                length = value if 2 <= value <= capacity else 0
                self.assertEqual(result.returncode, 0)
                self.assertEqual(result.stderr, b'')
                self.assertEqual(result.stdout, struct.pack('<Q', value) + bytes(length))

    def test_schema_header_moves_all_nine_words_before_the_hia_call(self):
        code, jumps = bytearray(), []

        def check(value):
            code.extend(bytes.fromhex(value))
            code.extend(b'\x0f\x85')
            jumps.append(len(code))
            code.extend(bytes(4))

        check('48 83 fe 02')
        check('80 3f 7b')
        check('48 81 f9 00 00 40 00')
        check('49 81 f9 ' + struct.pack('<I', author.SCHEMA_ARENA_BYTES).hex(' '))
        check('49 83 38 0c')
        code.extend(b'\x48\xb8' + b'a' * 8)
        check('49 39 40 08')
        check('49 39 40 40')
        code.extend(b'\x31\xc0\xc3')
        failure = len(code)
        code.extend(self.returning(37))
        for at in jumps:
            struct.pack_into('<i', code, at, failure - at - 4)
        data = struct.pack('<Q', 12) + b'a' * 64 + b'{}'
        result = self.run_image(6, code, data)
        self.assertEqual((result.returncode, result.stdout, result.stderr),
                         (0, bytes(8), b''))
        for value in (1, 2, 4 << 20, 0xfffffff0):
            with self.subTest(value=value):
                result = self.run_image(6, self.returning(value), data)
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (0, struct.pack('<Q', value), b''))

    def test_only_the_core_u32_is_used_in_the_eight_byte_header(self):
        payload = b'\x48\xb8' + struct.pack('<Q', 0xfeedface00000001) + b'\xc3'
        for mode in (0, 1, 2, 3, 6):
            data = bytes(72) + b'{}' if mode == 6 else b'{}'
            result = self.run_image(mode, payload, data)
            self.assertEqual((result.returncode, result.stdout),
                             (0, struct.pack('<Q', 1)))

    def test_original_frame_extents_refuse_before_entering_the_payload(self):
        for mode in author.PACK_MODES:
            minimum = 74 if mode == 6 else 2
            maximum = author.INPUT_MAX + (72 if mode == 6 else 0)
            for size in (0, minimum - 1, maximum + 1):
                with self.subTest(mode=mode, size=size):
                    result = self.run_image(mode, b'\x0f\x0b', data=b'', size=size)
                    self.assertEqual((result.returncode, result.stdout, result.stderr),
                                     (2, b'', b''))

    def test_unsealed_and_pipe_input_refuse_before_entering_the_payload(self):
        result = self.run_image(0, b'\x0f\x0b', seal=False)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b''))
        path = self.executable(0, b'\x0f\x0b')
        result = subprocess.run([str(path)], input=b'{}', capture_output=True,
                                timeout=3, env={}, check=False)
        self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b''))

    def test_extra_arguments_refuse_before_entering_the_payload(self):
        result = self.run_image(0, b'\x0f\x0b', extra=('extra',))
        self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b''))

    def test_output_io_failure_has_the_original_exit_code(self):
        with open('/dev/full', 'wb') as stream:
            result = self.run_image(0, self.returning(0), stdout=stream)
        self.assertEqual((result.returncode, result.stderr), (4, b''))


if __name__ == '__main__':
    unittest.main()
