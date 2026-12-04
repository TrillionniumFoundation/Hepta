"""Independent byte-level controls for the HIA provider admission-error owner.

The optional evidence directory retains every actual native stdin/stdout/stderr;
no foreign implementation supplies a native digest, truncation or error code.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import random
import struct
import subprocess
import time
import unittest


CHUNK = 256 << 10
CONTRACT = 'hepta.hia.agent-native.v1'
TOOLS = ('hia_describe', 'hia_artifact', 'hia_read', 'hia_context', 'hia_inspect',
         'hia_candidate', 'hia_verify', 'hia_emit', 'hia_evaluate', 'hia_adopt',
         'hia_rollback', 'hia_resource_read')


def error_frame(tool, error, digest, profile=True, observed=True, equal=True):
    tool_bytes, message = tool.encode(), error.encode()[:8192]
    prefix = tool_bytes[:17]
    return (struct.pack('<8s6Q64s', b'HIAAFR01', profile, observed, equal,
                        len(tool_bytes), len(prefix), len(message), digest)
            + prefix + message)


def reference(tool, error, digest, profile=True, observed=True, equal=True):
    changed = tool not in ('hia_describe', 'hia_resource_read') and profile and (not observed or not equal)
    value = {'contract_version': CONTRACT, 'request_id': 'hia_' + digest.decode(),
             'status': 'rejected', 'error': {
                 'code': 'HIA_CATALOG_CHANGED' if changed else 'HIA_ADMISSION_REFUSED',
                 'phase': 'runtime_admission', 'message': error[:2048],
                 'retry_action': 'refresh_context' if changed else 'correct_input',
                 'details_artifact': None}}
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'), sort_keys=True).encode()


@unittest.skipUnless(os.environ.get('HIA_TEST_WORKER_PREPARE_EXE'), 'standalone Worker encoder required')
class WorkerAdmissionExecutableTests(unittest.TestCase):
    sequence = 0

    def invoke(self, data):
        executable = Path(os.environ['HIA_TEST_WORKER_PREPARE_EXE'])
        start = time.monotonic_ns()
        run = subprocess.run([str(executable)], input=data, capture_output=True,
                             timeout=5, env={'PATH': ''})
        elapsed = time.monotonic_ns() - start
        evidence = os.environ.get('HIA_TEST_ADMISSION_EVIDENCE_DIR')
        if evidence:
            directory = Path(evidence)
            directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            label = f'{type(self).sequence:05d}'
            type(self).sequence += 1
            row = {'case': self.id(), 'executable_sha256': sha256(executable.read_bytes()).hexdigest(),
                   'returncode': run.returncode, 'elapsed_ns': elapsed, 'timeout_seconds': 5}
            for name, raw in (('stdin', data), ('stdout', run.stdout), ('stderr', run.stderr)):
                filename = label + '.' + name + '.bin'
                (directory / filename).write_bytes(raw)
                row[name] = {'path': filename, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
            (directory / (label + '.json')).write_text(json.dumps(row, sort_keys=True) + '\n')
        return run

    def accept(self, data):
        run = self.invoke(data)
        self.assertEqual((run.returncode, run.stderr), (0, b''))
        return run.stdout

    def refuse(self, data):
        run = self.invoke(data)
        self.assertEqual((run.returncode, run.stdout, run.stderr), (2, b'', b''))

    def digest(self, raw, chunk=CHUNK):
        state = (0,) * 8
        offset = 0
        while True:
            data = raw[offset:offset + chunk]
            end = offset + len(data)
            flags = int(offset == 0) | (int(end == len(raw)) << 1)
            frame = struct.pack('<8s3Q8Q', b'HIAAFH01', flags, offset, len(data), *state) + data
            output = self.accept(frame)
            magic, echoed_flags, count, *state = struct.unpack('<8s2Q8Q', output[:88])
            self.assertEqual((len(output), magic, echoed_flags, count),
                             (152, b'HIAAHO01', flags, end))
            self.assertTrue(all(value <= 0xffffffff for value in state))
            if flags & 2:
                self.assertEqual(output[88:], sha256(raw).hexdigest().encode())
                return output[88:]
            self.assertEqual(output[88:], bytes(64))
            offset = end

    def equal(self, left, right, chunk=CHUNK):
        offset = 0
        while True:
            size = min(len(left) - offset, chunk) if len(left) == len(right) else 0
            end = offset + size
            frame = (struct.pack('<8s4Q', b'HIAAFE01', len(left), len(right), offset, size)
                     + left[offset:end] + right[offset:end])
            magic, decision, count = struct.unpack('<8s2Q', self.accept(frame))
            self.assertEqual((magic, count), (b'HIAAEQ01', end))
            if decision != 2:
                self.assertIn(decision, (0, 1))
                self.assertEqual(bool(decision), left == right)
                return bool(decision)
            self.assertLess(end, len(left))
            self.assertGreater(end, offset)
            offset = end

    def test_sha_padding_and_partition_boundaries(self):
        rng = random.Random(20261204)
        for size in (0, 1, 7, 55, 56, 63, 64, 65, 119, 120, 127, 128, 129, 1024, CHUNK - 1, CHUNK, CHUNK + 1):
            self.digest(rng.randbytes(size))
        payload = rng.randbytes(4097)
        self.assertEqual(self.digest(payload, 64), self.digest(payload, 128))

    def test_request_identity_keeps_exact_serde_number_and_unicode_bytes(self):
        for fragment in (b'1e-7', b'1e+30', b'-0.0', b'18446744073709551615', b'9007199254740993',
                         b'1.2345678901234567', '"中\\n🚀"'.encode(), b'[null,true,false,{}]'):
            raw = b'{"arguments":{"value":' + fragment + b'},"tool":"hia_artifact"}'
            self.digest(raw)

    def test_rejected_preimage_larger_than_single_filter_frame_is_not_truncated(self):
        raw = b'{"arguments":{"text":"' + b'x' * (8 * 1024 * 1024 + 19) + b'"},"tool":"hia_artifact"}'
        digest = self.digest(raw)
        output = self.accept(error_frame('hia_artifact', 'request too large', digest))
        self.assertEqual(output, reference('hia_artifact', 'request too large', digest))

    def test_catalog_comparison_is_exact_and_streams_without_digest_shortcut(self):
        for left, right in ((b'', b''), (b'', b'x'), (b'a', b'b'), (b'a' * 64, b'a' * 64),
                            (b'a' * 64, b'A' * 64), (b'\0a\xff', b'\0a\xff'),
                            (b'a' * (CHUNK + 3), b'a' * (CHUNK + 3)),
                            (b'a' * CHUNK + b'xyz', b'a' * CHUNK + b'xYz')):
            self.equal(left, right)
        left = b'x' * (8 * 1024 * 1024 + 1)
        self.equal(left, left)
        self.equal(left, left[:-1] + b'y')

    def test_error_codes_exemptions_and_profile_presence(self):
        digest = self.digest(b'{"arguments":{},"tool":"hia_artifact"}')
        for tool in (*TOOLS, '', 'hia_describeX', 'hia_resource_readX', '中' * 20):
            for profile in (False, True):
                for observed in (False, True):
                    for equal in (False, True):
                        with self.subTest(tool=tool, profile=profile, observed=observed, equal=equal):
                            args = tool, 'refused', digest, profile, observed, equal
                            self.assertEqual(self.accept(error_frame(*args)), reference(*args))

    def test_unicode_scalar_truncation_and_serde_json_escaping(self):
        digest = self.digest(b'{}')
        rng = random.Random(20261205)
        alphabet = '\0\b\t\n\f\r\x1f"\\/\x7f\u0080\u07ff\u0800\ud7ff\ue000\uffff\U00010000\U0010ffff中🚀e\u0301\u2028\u2029'
        messages = ['', ''.join(map(chr, range(128))), alphabet, alphabet * 500]
        for char in ('x', '\0', 'é', '中', '🚀', '\U0010ffff'):
            messages += [char * n for n in (2047, 2048, 2049)]
        messages += [''.join(rng.choice(alphabet) for _ in range(4096)) for _ in range(12)]
        # The 8192-byte transport prefix cuts the next irrelevant scalar.
        messages += ['x' + '🚀' * 2048, 'é' + '🚀' * 2048, '中' + '🚀' * 2048]
        for message in messages:
            self.assertEqual(self.accept(error_frame('hia_artifact', message, digest)),
                             reference('hia_artifact', message, digest))

    def test_rejects_malformed_hash_and_equality_frames(self):
        valid = struct.pack('<8s3Q8Q', b'HIAAFH01', 3, 0, 3, *([0] * 8)) + b'abc'
        for invalid in (valid[:-1], valid + b'x', valid[:8] + struct.pack('<Q', 4) + valid[16:],
                        valid[:16] + struct.pack('<Q', 64) + valid[24:],
                        valid[:32] + struct.pack('<Q', 1) + valid[40:],
                        struct.pack('<8s3Q8Q', b'HIAAFH01', 1, 0, 3, *([0] * 8)) + b'abc',
                        struct.pack('<8s3Q8Q', b'HIAAFH01', 2, 0, 0, *([0] * 8)),
                        struct.pack('<8s3Q8Q', b'HIAAFH01', 2, 65, 0, *([0] * 8)),
                        struct.pack('<8s3Q8Q', b'HIAAFH01', 2, 64, 0, 1 << 32, *([0] * 7))):
            self.refuse(invalid)
        for fields, payload in (((1, 2, 1, 0), b''), ((1, 1, 2, 0), b''),
                                ((1, 1, 0, 0), b''), ((1, 1, 0, 2), b'aaaa'),
                                ((2, 2, 0, 1), b'a'), ((2, 2, 0, 1), b'aaa')):
            self.refuse(struct.pack('<8s4Q', b'HIAAFE01', *fields) + payload)

    def test_rejects_invalid_utf8_and_error_frame_metadata(self):
        digest = sha256(b'').hexdigest().encode()
        valid = error_frame('hia_artifact', '', digest)
        for raw in (b'\x80', b'\xc0\x80', b'\xe0\x80\x80', b'\xed\xa0\x80',
                    b'\xf0\x80\x80\x80', b'\xf4\x90\x80\x80', b'\xf5\x80\x80\x80',
                    b'\xc2', b'\xe0\xa0', b'\xf0\x90\x80', b'\xe0xx'):
            frame = valid[:48] + struct.pack('<Q', len(raw)) + valid[56:] + raw
            self.refuse(frame)
        for invalid in (valid[:-1], valid + b'x', valid[:8] + struct.pack('<Q', 2) + valid[16:],
                        valid[:40] + struct.pack('<Q', 13) + valid[48:],
                        valid[:56] + b'G' + valid[57:]):
            self.refuse(invalid)


if __name__ == '__main__':
    unittest.main()
