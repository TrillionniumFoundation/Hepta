"""Compare the standalone HIA encoder to the original byte-level identity rules."""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_worker_prepare import SOURCE_PATH, document


CATALOG = b'0123456789abcdef' * 4
PROFILE = b'{"catalog_sha256":"' + CATALOG + b'","host":"worker"}'
SCHEMA = b'","schema":"hia-agent-worker-request-v1","tool":'
TOOLS = (b'hia_describe', b'hia_artifact', b'hia_read', b'hia_context', b'hia_inspect',
         b'hia_candidate', b'hia_verify', b'hia_emit', b'hia_evaluate', b'hia_adopt',
         b'hia_rollback', b'hia_resource_read')


def text_digest(data):
    return sha256(data).hexdigest().encode('ascii')


def frame(fragments, catalog=CATALOG):
    return struct.pack('<8s5Q64s', b'HIAWPR01', *map(len, fragments), catalog) + b''.join(fragments)


def reference(original, profile, normalized, tool, key):
    profile_pin = text_digest(profile)
    base = (b'{"arguments":' + normalized + b',"catalog_sha256":"' + CATALOG
            + b'","profile_sha256":"' + profile_pin)
    end = SCHEMA + tool + b'}'
    request_pin = text_digest(base + end)
    identity = (b'{"key":' + key if key else b'{"readonly_request_sha256":"' + request_pin + b'"')
    key_pin = text_digest(identity + b',"tool":' + tool + b'}')
    return (b'HIAWPO01' + text_digest(original) + profile_pin + request_pin + key_pin
            + base + b'","request_sha256":"' + request_pin + end + b'\n')


def owner_frame(milliseconds, pid, uid, job, nonce, ticks, invocation):
    job = job.encode('ascii')
    nonce = nonce.encode('ascii')
    ticks = ticks.encode('ascii')
    units = b'' if invocation is None else invocation.encode('utf-32le', errors='surrogatepass')
    count = (1 << 64) - 1 if invocation is None else len(units) // 4
    return (struct.pack('<8s6Q', b'HIAJBE01', milliseconds, pid, uid, len(job), len(ticks), count)
            + job + nonce + ticks + units)


def owner_reference(milliseconds, pid, uid, job, nonce, ticks, invocation):
    return json.dumps({
        'at_unix_ms': milliseconds, 'invocation_id': invocation, 'job_id': job, 'launch_nonce': nonce,
        'supervisor_identity': {'kind': 'proc_start_ticks', 'value': ticks},
        'supervisor_pid': pid, 'supervisor_uid': uid,
    }, sort_keys=True).encode('ascii')


class WorkerPrepareSourceTests(unittest.TestCase):
    def test_checked_in_source_matches_authoring(self):
        root = Path(__file__).resolve().parents[1]
        self.assertEqual((root / SOURCE_PATH).read_text(), render_assembly(document()))


    def test_native_compiler_edge_parameter_bound(self):
        # The ordinary source compiler admits at most 16 edge arguments.
        # Admission SHA compression previously carried 17 through its round loop.
        for function in document()['functions']:
            for block in function['blocks']:
                self.assertLessEqual(len(block['params']), 16,
                                     (function['name'], block['id']))


@unittest.skipUnless(os.environ.get('HIA_TEST_WORKER_PREPARE_EXE'), 'standalone Worker encoder required')
class WorkerPrepareExecutableTests(unittest.TestCase):
    def invoke(self, data):
        return subprocess.run([os.environ['HIA_TEST_WORKER_PREPARE_EXE']], input=data,
                              capture_output=True, timeout=5, env={'PATH': ''})

    def encode(self, fragments):
        result = self.invoke(frame(fragments))
        self.assertEqual((result.returncode, result.stderr), (0, b''))
        self.assertEqual(result.stdout, reference(*fragments))
        return result.stdout


    def test_admission_hash_preserves_bytes_across_chunk_boundaries(self):
        lengths = (0, 1, 55, 56, 63, 64, 65, 119, 120, 127, 128, 129,
                   4095, 4096, 4097, 262143, 262144, 262145, 524339)
        for size in lengths:
            original = bytes((index * 29 + 7) & 255 for index in range(size))
            steps = (64, 4096) if size <= 4097 else (4096, 262144)
            for step in steps:
                with self.subTest(size=size, step=step):
                    prior = 0
                    state = (0,) * 8
                    while True:
                        chunk = original[prior:prior + step]
                        terminal = prior + len(chunk) == size
                        flags = int(prior == 0) | (2 if terminal else 0)
                        wire = (struct.pack('<8s11Q', b'HIAAFH01', flags, prior,
                                            len(chunk), *state) + chunk)
                        result = self.invoke(wire)
                        self.assertEqual((result.returncode, result.stderr), (0, b''))
                        self.assertEqual(len(result.stdout), 152)
                        magic, observed_flags, total, *state = struct.unpack_from('<8s10Q', result.stdout)
                        self.assertEqual((magic, observed_flags, total),
                                         (b'HIAAHO01', flags, prior + len(chunk)))
                        self.assertTrue(all(word <= 0xffffffff for word in state))
                        if terminal:
                            expected = text_digest(original)
                            self.assertEqual(result.stdout[88:], expected)
                            digest = b''.join(word.to_bytes(4, 'big') for word in state)
                            self.assertEqual(digest.hex().encode('ascii'), expected)
                            break
                        self.assertEqual(result.stdout[88:], bytes(64))
                        prior = total

    def test_admission_hash_refuses_invalid_chunk_state(self):
        def wire(chunk=b'abc', *, flags=3, prior=0, state=(0,) * 8, declared=None):
            return (struct.pack('<8s11Q', b'HIAAFH01', flags, prior,
                                len(chunk) if declared is None else declared, *state) + chunk)

        valid = wire()
        invalid = (
            valid[:-1], valid + b'x', b'badmagic' + valid[8:],
            wire(flags=4), wire(flags=2, prior=1), wire(b'x' * 64, flags=1, prior=64),
            wire(flags=2), wire(flags=1), wire(b'', flags=1),
            wire(b'x' * 65, flags=0, prior=64), wire(state=(1,) + (0,) * 7),
            wire(flags=2, prior=64, state=(1 << 32,) + (0,) * 7),
            wire(b'x' * 64, flags=2, prior=(1 << 64) - 64),
            wire(b'x' * 262145), wire(declared=4),
        )
        for index, malformed in enumerate(invalid):
            with self.subTest(case=index):
                result = self.invoke(malformed)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b''))


    def test_owner_record_matches_existing_immutable_bytes(self):
        job, nonce = 'job-42', '0123456789abcdef' * 2
        ticks = '12345678-1234-4abc-9def-123456789abc:123456'
        for milliseconds, pid, uid, invocation in (
                (0, 2, 0, None), (9, 10, 99, ''), (10, 100, 1000, nonce),
                (1795448317457, 3240941, 1000, 'unit'),
                ((1 << 64) - 1, (1 << 31) - 1, (1 << 32) - 1,
                 '"\\\b\t\n\f\r\x00\x1f\x7f\xff\udcff\u4e2d\U0001f680')):
            fields = milliseconds, pid, uid, job, nonce, ticks, invocation
            result = self.invoke(owner_frame(*fields))
            self.assertEqual((result.returncode, result.stderr), (0, b''))
            self.assertEqual(result.stdout, owner_reference(*fields))
        fields = 0, 2, 0, job, nonce, ticks, 'ok'
        valid = owner_frame(*fields)
        for invalid in (valid[:-1], valid + b'x', valid[:-4] + struct.pack('<I', 0x110000),
                        owner_frame(0, 1, 0, job, nonce, ticks, None),
                        owner_frame(0, 2, 1 << 32, job, nonce, ticks, None),
                        owner_frame(0, 2, 0, '', nonce, ticks, None),
                        owner_frame(0, 2, 0, '"', nonce, ticks, None),
                        owner_frame(0, 2, 0, job, 'g' * 32, ticks, None),
                        owner_frame(0, 2, 0, job, nonce, ticks[:-1] + 'x', None)):
            result = self.invoke(invalid)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b''))

    def test_owner_record_preserves_large_linux_environment_values(self):
        ticks = '12345678-1234-4abc-9def-123456789abc:1'
        for invocation in ('x' * 131071, chr(0xdcff) * 131071, chr(0x10ffff) * 32767):
            fields = 0, 2, 0, 'job', '0123456789abcdef' * 2, ticks, invocation
            result = self.invoke(owner_frame(*fields))
            self.assertEqual((result.returncode, result.stderr), (0, b''))
            self.assertEqual(result.stdout, owner_reference(*fields))

    def test_owner_lock_checks_before_and_after_exclusive_custody(self):
        import stat

        def guard(phase=0, mode=stat.S_IFREG | 0o600, uid=1000, caller=1000, links=1, existing=0):
            frame = struct.pack('<8s6Q', b'HIAJLK01', phase, mode, uid, caller, links, existing)
            result = self.invoke(frame)
            if result.returncode:
                self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b''))
                return None
            magic, admitted = struct.unpack('<8sQ', result.stdout)
            self.assertEqual((magic, result.stderr), (b'HIAJLR01', b''))
            return admitted

        for mode in (stat.S_IFREG | 0o600, stat.S_IFREG | 0o400, stat.S_IFREG | 0o700,
                     stat.S_IFREG | 0o640, stat.S_IFDIR | 0o700, stat.S_IFLNK | 0o700):
            for phase in (0, 1):
                self.assertEqual(guard(phase=phase, mode=mode), stat.S_ISREG(mode) and mode & 0o077 == 0)
        for links in (0, 2, 1 << 35):
            self.assertEqual(guard(links=links), 0)
        self.assertEqual(guard(caller=1001), 0)
        self.assertEqual(guard(uid=0, caller=0), 1)
        for mask in range(32):
            self.assertEqual(guard(phase=1, existing=mask), int(mask == 0))
        for invalid in ({'phase': 2}, {'mode': 1 << 16}, {'uid': 1 << 32},
                        {'caller': 1 << 32}, {'existing': 1}, {'phase': 1, 'existing': 32}):
            self.assertIsNone(guard(**invalid))

    def test_terminal_witness_pins_the_exact_immutable_receipt(self):
        nonce = b'0123456789abcdef' * 2
        raw = b'{ "exit_code":0, "output_durable":true }'
        identity = b'original-job'
        fields = (identity, identity, identity, nonce, nonce, nonce, text_digest(raw), raw)

        def observe(values, protocols=(1, 1, 1)):
            request = struct.pack('<8s11Q', b'HIAJWC01', *protocols, *map(len, values)) + b''.join(values)
            run = self.invoke(request)
            self.assertEqual((run.returncode, run.stderr), (0, b''))
            return struct.unpack('<8sQ', run.stdout)

        self.assertEqual(observe(fields), (b'HIAJWR01', 0))
        self.assertEqual(observe(fields, (0, 1, 1)), (b'HIAJWR01', 0))
        self.assertEqual(observe(fields, (1, 0, 1)), (b'HIAJWR01', 1))
        self.assertEqual(observe(fields, (1, 1, 3)), (b'HIAJWR01', 4))
        for index in range(1, len(fields)):
            with self.subTest(index=index):
                changed = list(fields)
                changed[index] = b'X' + changed[index][1:]
                self.assertEqual(observe(changed), (b'HIAJWR01', 2 if index in (1, 3, 4) else 3))

    def test_cancel_requires_frozen_owner_then_same_kernel_process(self):
        job = b'original-job'
        nonce = b'0123456789abcdef' * 2
        kind = b'proc_start_ticks'
        identity = b'boot:1234'
        fields = (job, job, job, nonce, nonce, kind, identity, nonce, kind, identity)

        def observe(values=fields, *, phase=1, frozen_uid=123, observed_uid=123,
                    pid=42, systemd=1):
            data = (struct.pack('<8s16Q', b'HIAJCX01', phase, 123, frozen_uid, pid,
                                observed_uid, systemd, *map(len, values)) + b''.join(values))
            result = self.invoke(data)
            self.assertEqual((result.returncode, result.stderr), (0, b''))
            magic, decision = struct.unpack('<8sQ', result.stdout)
            self.assertEqual(magic, b'HIAJCY01')
            return decision

        self.assertEqual(observe(fields[:-2] + (b'', b''), phase=0), 1)
        self.assertEqual(observe(), 4)
        self.assertEqual(observe(systemd=0), 3)
        self.assertEqual(observe(observed_uid=124), 2)
        self.assertEqual(observe(frozen_uid=124), 0)
        self.assertEqual(observe(pid=1), 0)
        for field in range(1, 10):
            with self.subTest(field=field):
                changed = list(fields)
                changed[field] = b''
                self.assertEqual(observe(changed), 2 if field >= 8 else 0)

    def test_supervision_drains_or_signals_before_reaping_the_original_leader(self):
        def observe(stage, *facts):
            value = sum(1 << index for index, fact in enumerate(facts) if fact)
            result = self.invoke(struct.pack('<8s2Q', b'HIAJLQ01', stage, value))
            self.assertEqual((result.returncode, result.stderr), (0, b''))
            magic, decision = struct.unpack('<8sQ', result.stdout)
            self.assertEqual(magic, b'HIAJLO01')
            return decision

        # An already observed exit wins over the concurrent process timeout.
        self.assertEqual(observe(0, True, False, False, True), 6)
        self.assertEqual(observe(0, False, False, False, True), 9)
        # Cancelling an existing drain must not arm another grace period.
        self.assertEqual(observe(0, True, False, True, True, True), 2)
        self.assertEqual(observe(0, False, True, False, True, False, True, True), 17)
        self.assertEqual(observe(0, True, True, False, True, False, True, True, True), 33)
        # A late EOF cannot turn an expired join into natural completion.
        self.assertEqual(observe(1, True, True, False, True), 2)
        self.assertEqual(observe(1, True, True, True, True), 1)
        self.assertEqual(observe(2, True, False, False, True, False, True, True), 4)
        self.assertEqual(observe(2, False, False, False, True, False, True, True), 7)
        self.assertEqual(observe(2, False, True, True, True, False, True, True), 4)

    def test_every_tool_preserves_serde_fragments(self):
        original = ('{"escaped":"\\t\\n\\u0000🌍","number":1e+20,'
                    '"subnormal":5e-324,"zero":-0.0}').encode()
        for tool in TOOLS:
            with self.subTest(tool=tool):
                token = b'"' + tool + b'"'
                self.encode((original, PROFILE, original, token, b''))
                self.encode((original, PROFILE, original, token, '"雪\\tkey"'.encode()))

    def test_live_owner_binding_admits_only_matching_raw_observations(self):
        job = b'original-job'
        nonce = b'0123456789abcdef' * 2
        invocation = b'abc0' * 8
        fields = (job, job, job, nonce, nonce, b'proc_start_ticks', b'proc_start_ticks',
                  b'boot:123', b'proc_start_ticks', b'boot:123', invocation, invocation,
                  b'Hepta Runtime job ' + job + b' ' + nonce)
        numbers = (1000, 1000, 2000, 1000)

        def packet(strings, integers=numbers):
            return struct.pack('<8s17Q', b'HIAJOQ01', *integers, *map(len, strings)) + b''.join(strings)

        def verify(strings, expected, integers=numbers):
            run = self.invoke(packet(strings, integers))
            self.assertEqual((run.returncode, run.stderr), (0, b''))
            self.assertEqual(struct.unpack('<8s3Q', run.stdout), (b'HIAJOR01', *expected))

        verify(fields, (1, 1, 1))
        for index, replacement, decisions in (
                (2, b'other-job', (0, 1, 1)), (4, nonce.upper(), (0, 1, 1)),
                (7, b'', (0, 1, 2)), (9, b'boot:124', (1, 1, 2)),
                (11, b'0' * 32, (1, 0, 1)), (12, fields[12] + b' ', (1, 0, 1))):
            with self.subTest(index=index):
                changed = list(fields)
                changed[index] = replacement
                verify(changed, decisions)
        verify(fields, (0, 1, 2), (1001, 1000, 2000, 1000))
        verify(fields, (0, 1, 1), (1000, 1000, 1, 1000))
        invalid = self.invoke(packet(fields) + b'\0')
        self.assertEqual((invalid.returncode, invalid.stdout, invalid.stderr), (2, b'', b''))

    def test_witness_publisher_keeps_the_exact_terminal_snapshot_hash_and_wire(self):
        nonce = b'0123456789abcdef' * 2
        job = b'job-1@actual.worker'
        receipt = b'{"exit_code": 0, "note": "escaped \\n or  spaced " }\n'

        def packet(identity, binding, raw):
            return struct.pack('<8sQ32s', b'HIAJWE01', len(identity), binding) + identity + raw

        for raw in (receipt, b'{}\n', b'{"x":"' + b'x' * ((1 << 20) - 9) + b'"}\n'):
            with self.subTest(size=len(raw)):
                run = self.invoke(packet(job, nonce, raw))
                expected = {'exit_sha256': text_digest(raw).decode(), 'job_id': job.decode(),
                            'launch_nonce': nonce.decode(), 'terminal_publication_protocol': 1}
                self.assertEqual((run.returncode, run.stdout, run.stderr),
                                 (0, (json.dumps(expected, sort_keys=True) + '\n').encode(), b''))
        for raw in (packet(b'bad"name', nonce, receipt), packet(job, nonce.upper(), receipt),
                    packet(job, nonce, receipt[:-1]), packet(job, nonce, receipt + b'x')):
            run = self.invoke(raw)
            self.assertEqual((run.returncode, run.stdout, run.stderr), (2, b'', b''))

    def test_identity_separates_original_spelling_from_worker_normalization(self):
        canonical = b'{"source":{"path":"/root/source"}}'
        uri = b'{"source":{"path":"ssh://worker/root/source"}}'
        key = b'"fixed"'
        baseline = self.encode((canonical, PROFILE, canonical, b'"hia_artifact"', key))
        alternate = self.encode((uri, PROFILE, canonical, b'"hia_artifact"', key))
        changed = self.encode((uri, PROFILE, uri, b'"hia_artifact"', key))
        self.assertNotEqual(baseline[8:72], alternate[8:72])
        self.assertEqual(baseline[72:], alternate[72:])
        self.assertNotEqual(alternate[136:200], changed[136:200])
        self.assertEqual(alternate[200:264], changed[200:264])

    def test_readonly_key_follows_payload_and_profile(self):
        original = (b'{}', PROFILE, b'{}', b'"hia_describe"', b'')
        baseline = self.encode(original)
        changed_profile = self.encode((b'{}', b'{"host":"other"}', *original[2:]))
        changed_payload = self.encode((b'{}', PROFILE, b'{"more":true}', *original[3:]))
        self.assertNotEqual(baseline[200:264], changed_profile[200:264])
        self.assertNotEqual(baseline[200:264], changed_payload[200:264])

    def test_size_limit_includes_newline(self):
        raw = b'{"data":""}'
        tool = b'"hia_candidate"'
        overhead = len(reference(raw, PROFILE, raw, tool, b'')[264:])
        exact = b'{"data":"' + b'a' * ((512 << 10) - overhead) + b'"}'
        accepted = self.encode((exact, PROFILE, exact, tool, b''))
        self.assertEqual(len(accepted) - 264, 512 << 10)
        excess = exact[:-2] + b'a"}'
        rejected = self.invoke(frame((excess, PROFILE, excess, tool, b'')))
        self.assertEqual((rejected.returncode, rejected.stdout, rejected.stderr), (3, b'', b''))

    def test_job_identity_keeps_the_original_durable_binding_bytes(self):
        binding = (b'{"args":["-B","-m","hepta.hia_agent_worker"],'
                   b'"cpu_quota_percent":100,"cwd":"/workspace","env":{"LC_ALL":"C.UTF-8"},'
                   b'"executable":"/python","host":"worker","memory_max_bytes":1073741824,'
                   b'"nice":0,"stdin":"'
                   + b'a' * (1 << 20) + b'","timeout_seconds":120}')
        for body in (binding, binding.replace(b'"worker"', b'"other"'), b'{}'):
            answer = self.invoke(b'HIAJID01' + body)
            self.assertEqual((answer.returncode, answer.stderr), (0, b''))
            self.assertEqual(answer.stdout, b'HIAJDO01' + text_digest(body))
        for body in (b'', b'[]', b'{}\n'):
            answer = self.invoke(b'HIAJID01' + body)
            self.assertEqual((answer.returncode, answer.stdout, answer.stderr), (2, b'', b''))

    def test_operation_receipt_keeps_only_the_exact_original_job(self):
        binding = text_digest(b'original durable process binding')
        request = text_digest(b'original Worker request')
        names = [b'job-1@a.b_c', b'worker-1', b'worker-1', b'durable-key', b'durable-key']
        digests = [binding, binding, request]

        def packet(parts, hashes):
            return struct.pack('<8s5Q', b'HIAJOP01', *map(len, parts)) + b''.join(hashes + parts)

        for identifier in (names[0], b'x' * 128):
            parts = [identifier, *names[1:]]
            actual = self.invoke(packet(parts, digests))
            expected = {'host': 'worker-1', 'job_id': identifier.decode(),
                        'report_artifact': None, 'request_sha256': request.decode()}
            self.assertEqual((actual.returncode, actual.stdout, actual.stderr),
                             (0, json.dumps(expected, separators=(',', ':')).encode(), b''))
        for invalid in (
            packet([b'job/"bad', *names[1:]], digests),
            packet([b'x' * 129, *names[1:]], digests),
            packet([names[0], names[1], b'worker-2', *names[3:]], digests),
            packet([*names[:4], b'wrong--key'], digests),
            packet(names, [binding, binding[:-1] + bytes([binding[-1] ^ 1]), request]),
            packet(names, [binding.upper(), binding.upper(), request]),
            packet(names, [binding, binding, b'g' * 64]),
            packet(names, digests) + b'\0',
        ):
            actual = self.invoke(invalid)
            self.assertEqual((actual.returncode, actual.stdout, actual.stderr), (2, b'', b''))

    def test_nonterminal_receipts_have_only_the_original_operation(self):
        request = text_digest(b'original request')
        job, host = b'job-1', b'worker'
        operation = {'host': host.decode(), 'job_id': job.decode(), 'report_artifact': None,
                     'request_sha256': request.decode()}
        diagnostic = b'stage=admission cause=invalid_request'
        reasons = (
            ('HIA_OPERATION_UNKNOWN', 'The original job has no confirmed terminal outcome. '
             'Observe this same tool and request key; do not allocate a replacement.'),
            ('HIA_OWNER_BINDING_MISMATCH', 'Original native output binding changed; '
             'keep this request unchanged and observe it.'),
            ('HIA_WORKER_TERMINATED', 'Original worker terminated without a successful bound '
             'domain report. Its operation remains available through process_status/read; '
             'do not relaunch it.'),
            ('HIA_REQUEST_UNKNOWN', 'The worker retained an uncertain durable intent or could '
             'not confirm native-child termination. Its original operation is preserved; '
             'do not repeat the effect with a new key.'),
            ('HIA_REPORT_INVALID', 'Original worker report is incomplete, mismatched or outside '
             'the declared schema. No domain success is admitted; retain and inspect this original job.'),
            ('HIA_OBSERVATION_UNAVAILABLE', 'Complete terminal output could not be authenticated. '
             + diagnostic.decode() + '. Observe this exact original request; a disconnected '
             'observation does not establish termination.'),
        )

        def packet(reason, unknown, details=b'', *, digest=request, identity=job, owner=host):
            return (struct.pack('<8s5Q', b'HIAJPN01', reason, unknown, len(identity), len(owner),
                                len(details)) + digest + identity + owner + details)

        accepted = {'contract_version': 'hepta.hia.agent-native.v1', 'operation': operation,
                    'request_id': 'hia_' + request.decode(), 'status': 'accepted'}
        cases = [(packet(0, 0), accepted)]
        for reason, (code, message) in enumerate(reasons):
            flags = range(1, 8) if reason == 0 else (0,)
            for flag in flags:
                body = dict(accepted, status='unknown', error={
                    'code': code, 'details_artifact': None, 'message': message,
                    'phase': 'runtime_observation', 'retry_action': 'observe_original',
                })
                cases.append((packet(reason, flag, diagnostic if reason == 5 else b''), body))
        for raw, expected in cases:
            result = self.invoke(raw)
            encoded = json.dumps(expected, sort_keys=True, separators=(',', ':')).encode()
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, encoded, b''))

        for raw in (packet(6, 0), packet(0, 8), packet(1, 1), packet(4, 0, b'unexpected'),
                    packet(5, 0), packet(5, 0, b'invalid"json'), packet(5, 0, b'a' * 3073),
                    packet(5, 0, bytes([10])), packet(5, 0, bytes([92])),
                    packet(0, 0, digest=b'Z' * 64), packet(0, 0, identity=b''),
                    packet(0, 0, owner=b'host/path'), packet(0, 0) + b'x'):
            result = self.invoke(raw)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b''))

    def test_job_reuse_requires_both_original_bindings_without_promoting_legacy_records(self):
        digest = text_digest(b'{"binding":"original"}')
        fingerprint = int(digest[:16], 16)
        different_tail = b'1' if digest.endswith(b'0') else b'0'
        for prefix, present, observed, decision in (
            (fingerprint, 1, digest, 0),
            (fingerprint, 1, digest[:-1] + different_tail, 1),
            (fingerprint ^ 1, 1, digest, 1),
            (fingerprint, 1, digest[:-1], 1),
            (fingerprint, 1, b'', 1),
            (fingerprint, 0, b'', 2),
        ):
            with self.subTest(present=present, prefix=prefix, length=len(observed), decision=decision):
                result = self.invoke(struct.pack('<8s2Q', b'HIAJRE01', prefix, present) + digest + observed)
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (0, struct.pack('<8sQ', b'HIAJRO01', decision), b''))
        for invalid in (
            struct.pack('<8s2Q', b'HIAJRE01', fingerprint, 2) + digest,
            struct.pack('<8s2Q', b'HIAJRE01', fingerprint, 0) + digest + b'x',
            struct.pack('<8s2Q', b'HIAJRE01', fingerprint, 1) + b'Z' * 64 + digest,
        ):
            result = self.invoke(invalid)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b''))

    def test_session_scope_never_substitutes_stdio_or_switches_existing_credentials(self):
        owner = text_digest(b'trusted session owner')
        replaced = owner[:-1] + (b'1' if owner.endswith(b'0') else b'0')
        for mode, prior, current, incumbent, verdict in (
            (0, 0, owner, b'', 0), (1, 0, owner, b'', 0),
            (0, 1, owner, owner, 0), (1, 2, owner, owner, 0),
            (0, 2, owner, owner, 3), (1, 1, owner, owner, 3),
            (0, 1, replaced, owner, 3), (1, 2, replaced, owner, 3),
            (1, 2, b'', owner, 1), (0, 1, b'', owner, 2),
            (0, 0, b'G' * 64, b'', 2), (1, 0, b'a' * 65, b'', 1),
        ):
            frame = struct.pack('<8s3Q64s64s', b'HIASCO01', mode, len(current), prior, current, incumbent)
            result = self.invoke(frame)
            self.assertEqual((result.returncode, result.stdout, result.stderr),
                             (0, struct.pack('<8sQ', b'HIASCR01', verdict), b''))
        for invalid in (
            struct.pack('<8s3Q64s64s', b'HIASCO01', 2, 64, 0, owner, b''),
            struct.pack('<8s3Q64s64s', b'HIASCO01', 0, 64, 3, owner, owner),
            struct.pack('<8s3Q64s64s', b'HIASCO01', 0, 64, 1, owner, b'X' * 64),
        ):
            result = self.invoke(invalid)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b''))

    def test_durable_transition_never_relaunches_uncertain_operator_or_observation_paths(self):
        states = (b'launched', b'pending', b'launch_failed', b'launch_unknown', b'cancelled', b'future')
        for flags in range(8):
            for state in states:
                with self.subTest(flags=flags, state=state):
                    wanted = 0
                    if state == b'launched':
                        wanted = 1
                    elif flags == 7 and state in (b'pending', b'launch_failed'):
                        wanted = 2
                    frame = struct.pack('<8s2Q56s', b'HIAJTR01', flags, len(state), state)
                    result = self.invoke(frame)
                    self.assertEqual((result.returncode, result.stdout, result.stderr),
                                     (0, struct.pack('<8sQ', b'HIAJTO01', wanted), b''))
        for flags, size in ((8, 0), (0, 57)):
            result = self.invoke(struct.pack('<8s2Q56s', b'HIAJTR01', flags, size, b''))
            self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b''))

    def test_http_auth_returns_only_a_verdict_and_checks_the_entire_digest(self):
        for size in (32, 55, 56, 63, 64, 65, 4096):
            known = (b'isolated-private-header-credential-' * 132)[:size]
            expected = text_digest(known)
            different_digest = expected[:-1] + (b'1' if expected.endswith(b'0') else b'0')
            different_token = known[:-1] + (b'+' if known.endswith(b'-') else b'-')
            for digest, supplied, verdict in (
                    (expected, known, 1), (different_digest, known, 0),
                    (expected, different_token, 0)):
                with self.subTest(length=size, verdict=verdict):
                    result = self.invoke(b'HIAHAT01' + digest + supplied)
                    self.assertEqual((result.returncode, result.stdout, result.stderr),
                                     (0, struct.pack('<8sQ', b'HIAHAO01', verdict), b''))
        for invalid in (b'', b'x' * 31, b'x' * 4097):
            result = self.invoke(b'HIAHAT01' + b'0' * 64 + invalid)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b''))

    def test_launch_ack_binds_whole_job_and_unit_and_distinguishes_unknowns(self):
        job = b'job-' + b'7' * 64
        unit = job + b'.service'

        def frame(flags, backend, *, actual_job=b'', actual_unit=b'', state=b'', pid=0):
            fields = (backend, actual_job, job, actual_unit, unit, state)
            return struct.pack('<8s2Q', b'HIAJAK01', flags, pid) + b''.join(
                struct.pack('<Q256s', len(field), field) for field in fields
            )

        for supplied, wanted in (
            (frame(0, b'systemd', actual_unit=unit), 0),
            (frame(1, b'systemd', actual_unit=unit), 1),
            (frame(1, b'systemd', actual_unit=unit[:-1] + b'X'), 0),
            (frame(1, b'systemd_system'), 0),
            (frame(3, b'systemd_system'), 1),
            (frame(11, b'systemd_system'), 0),
            (frame(11, b'systemd_system', actual_job=job), 1),
            (frame(11, b'systemd_system', actual_job=job[:-1] + b'X'), 0),
            (frame(7, b'systemd_system', state=b'launched'), 1),
            (frame(7, b'systemd_system', state=b'launch_failed'), 2),
            (frame(7, b'systemd_system', state=b'pending'), 3),
            (frame(7, b'systemd_system', state=b'cancelled'), 4),
            (frame(7, b'systemd_system', state=b'cancelledX'), 5),
            (frame(7, b'systemd_system'), 5),
            (frame(1, b'detached', pid=0), 0),
            (frame(1, b'detached', pid=1), 1),
            (frame(1, b'detached', pid=(1 << 31) - 1), 1),
            (frame(1, b'detached', pid=1 << 31), 0),
            (frame(1, b'completed'), 0),
            (frame(5, b'completed'), 1),
            (frame(5, b'launch_failed'), 2),
            (frame(5, b'launch_failedX'), 0),
        ):
            with self.subTest(flags=supplied[8], backend=supplied[32:48], wanted=wanted):
                result = self.invoke(supplied)
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (0, struct.pack('<8sQ', b'HIAJAO01', wanted), b''))
        for invalid in (frame(16, b'systemd'), frame(1, b'x' * 257), frame(1, b'systemd')[:-1]):
            result = self.invoke(invalid)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b''))

    def test_job_poll_obeys_the_original_monotonic_window_and_exact_state(self):
        def poll(stage, wait, age=0, state=b'', size=None, unconfirmed=0):
            extent = len(state) if size is None else size
            return struct.pack('<8s5Q24s', b'HIAJPL01', stage, wait, age, extent, unconfirmed, state)

        for wait in (0, 1, 29, 30, 31, (1 << 64) - 1):
            answer = self.invoke(poll(0, wait))
            self.assertEqual((answer.returncode, answer.stdout, answer.stderr),
                             (0, struct.pack('<8s2Q', b'HIAJPO01', 0, min(wait, 30)), b''))
        for wait, age, state, delay in (
            (0, 0, b'running', 0),
            (1, 0, b'running', 100),
            (1, 999999999, b'running', 100),
            (1, 1000000000, b'running', 0),
            (30, 29999999999, b'running', 100),
            (30, 30000000000, b'running', 0),
            (30, (1 << 64) - 1, b'running', 0),
            (1, 0, b'runningx', 0),
            (1, 0, b'running\x00', 0),
            (1, 0, b'RUNNING', 0),
            (1, 0, b'exited', 0),
            (1, 0, b'', 0),
        ):
            answer = self.invoke(poll(1, wait, age, state))
            self.assertEqual((answer.returncode, answer.stdout, answer.stderr),
                             (0, struct.pack('<8s2Q', b'HIAJPO01', 1, delay), b''))
        for state, age, unconfirmed, decision in (
            (b'activating', 0, 0, 100),
            (b'activating', 1000000000, 0, 0),
            (b'finalizing', 999999999, 0, 100),
            (b'finalizing', 1000000000, 0, 101),
            (b'finalizing', 1000000000, 1, 0),
            (b'completed_unknown', 999999999, 1, 100),
            (b'completed_unknown', 1000000000, 0, 101),
            (b'completed_unknown', 1000000000, 1, 0),
            (b'completed_unknownx', 1000000000, 0, 0),
            (b'owner_unknown', 0, 0, 0),
            (b'publication_pending', 0, 0, 0),
        ):
            answer = self.invoke(poll(2, 1, age, state, unconfirmed=unconfirmed))
            self.assertEqual((answer.returncode, answer.stdout, answer.stderr),
                             (0, struct.pack('<8s2Q', b'HIAJPO01', 2, decision), b''))
        answer = self.invoke(poll(1, 1, 1000000000, b'finalizing'))
        self.assertEqual((answer.returncode, answer.stdout, answer.stderr),
                         (0, struct.pack('<8s2Q', b'HIAJPO01', 1, 0), b''))
        for invalid in (poll(3, 1), poll(0, 1, 1), poll(0, 1, state=b'running'),
                        poll(1, 31), poll(1, 30, size=25), poll(0, 1, unconfirmed=1),
                        poll(2, 1, unconfirmed=2), poll(0, 1)[:-1]):
            answer = self.invoke(invalid)
            self.assertEqual((answer.returncode, answer.stdout, answer.stderr), (2, b'', b''))

    def test_terminal_state_keeps_unknown_precedence_and_legacy_receipts(self):
        for facts, state in (
            ((1, 1, 1, 0, 0, 0), 1),
            ((0, 1, 1, 0, 2, 2), 2),
            ((0, 0, 1, 0, 2, 2), 3),
            ((0, 0, 0, 0, 2, 2), 0),
            ((0, 0, 0, 2, 0, 0), 4),
            ((0, 0, 0, 1, 2, 1), 4),
            ((0, 0, 0, 1, 1, 2), 4),
            ((0, 0, 0, 1, 0, 0), 5),
            ((0, 0, 0, 1, 1, 0), 5),
            ((0, 0, 0, 1, 0, 1), 5),
            ((0, 0, 0, 1, 1, 1), 5),
        ):
            result = self.invoke(struct.pack('<8s6Q', b'HIAJTS01', *facts))
            self.assertEqual((result.returncode, result.stdout, result.stderr),
                             (0, struct.pack('<8sQ', b'HIAJTV01', state), b''))
        for index, upper in enumerate((1, 1, 1, 2, 2, 2)):
            facts = [0, 0, 0, 1, 0, 0]
            facts[index] = upper + 1
            result = self.invoke(struct.pack('<8s6Q', b'HIAJTS01', *facts))
            self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b''))

    def test_capture_path_keeps_component_boundaries_and_protected_precedence(self):
        roots = ((b'/worker/in',), (b'/worker',), (b'/worker/in/private',))

        def frame(path, groups=roots, *, same_host=1, explicit=0):
            fields = [(role, value) for role, group in enumerate(groups, 1) for value in group]
            return (struct.pack('<8s4Q', b'HIACPQ01', same_host, explicit, len(path), len(fields))
                    + path + b''.join(struct.pack('<2Q', role, len(value)) + value
                                      for role, value in fields))

        for case, allowed in (
            (frame(b'/worker/in'), True),
            (frame(b'//worker///in//'), True),
            (frame('/worker/in/雪'.encode()), True),
            (frame(b'/worker/in/private2/x'), True),
            (frame(b'/worker/in/' + b'a' * (4096 - len(b'/worker/in/'))), True),
            (frame(b'/worker/in/' + b'a' * (4097 - len(b'/worker/in/'))), False),
            (frame(b'/worker/in2'), False),
            (frame(b'/worker/in/private'), False),
            (frame(b'//worker/in//private/x'), False),
            (frame(b'/worker/in/../in'), False),
            (frame(b'/worker/./in'), False),
            (frame(b'/worker/in/.hidden'), True),
            (frame(b'worker/in'), False),
            (frame(b'/worker/in/x\x00'), False),
            (frame(b'/worker/in/x\r'), False),
            (frame(b'/worker/in/x\n'), False),
            (frame(b'/worker/in', same_host=0), False),
            (frame(b'/worker/in', explicit=1), False),
            (frame(b'/worker/in', (roots[0], (), ())), False),
            (frame(b'/worker/in', (roots[0], roots[1], (b'',))), False),
            (frame(b'/worker/in', (roots[0], (b'/',), (b'worker', b'/worker/../in'))), True),
            (frame(b'/', ((b'/',), (b'',), ())), True),
        ):
            with self.subTest(path=case[40:65], allowed=allowed):
                result = self.invoke(case)
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (0, struct.pack('<8sQ', b'HIACPV01', allowed), b''))
        normal = frame(b'/worker/in')
        unknown_role = 40 + len(b'/worker/in')
        for case in (normal[:-1], normal + b'x', frame(b'/worker/in', explicit=2),
                     normal[:unknown_role] + struct.pack('<Q', 4) + normal[unknown_role + 8:]):
            result = self.invoke(case)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b''))

    def test_native_workspace_policy_checks_real_path_components_not_prefixes(self):
        def request(path, roots):
            return (struct.pack('<8s4Q', b'HIAJCQ01', len(path), len(roots), 0, 0) + path +
                    b''.join(struct.pack('<Q', len(root)) + root for root in roots))

        for path, roots, admitted in (
            (b'/allowed', (b'/allowed',), True),
            (b'/allowed/subdir', (b'/other', b'/allowed'), True),
            (b'/allowedX', (b'/allowed',), False),
            (b'/allowed/../escape', (b'/allowed',), False),
            (b'/allowed/./nested', (b'/allowed',), False),
            (b'/allowed/\xfe\n', (b'/allowed',), True),
            (b'/allowed/bad\0name', (b'/allowed',), False),
            (b'/ordinary', (), True),
            (b'/ordinary', (b'/',), True),
            (b'ordinary', (), False),
        ):
            with self.subTest(path=path, roots=roots):
                result = self.invoke(request(path, roots))
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (0, struct.pack('<8sQ', b'HIAJCO01', admitted), b''))
        valid = request(b'/allowed', (b'/allowed',))
        for malformed in (valid[:-1], valid + b'x', request(b'/allowed', (b'relative',)),
                          request(b'/allowed', (b'',)), request(b'/allowed', (b'/allowed/..',))):
            result = self.invoke(malformed)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b''))

    def test_native_live_lifecycle_preserves_incarnation_and_witness_precedence(self):
        def frame(facts, properties):
            return struct.pack('<8s9Q', b'HIAJSS01', *facts, *map(len, properties)) + b''.join(properties)

        for facts, properties, expected in (
            ((0, 1, 1, 1, 1, 1), (b'loaded', b'active', b'running'), 1),
            ((1, 0, 0, 1, 1, 1), (b'loaded', b'active', b'running'), 2),
            ((1, 0, 0, 2, 1, 1), (b'not-foundx', b'active', b'running'), 2),
            ((1, 1, 0, 2, 0, 0), (b'loaded', b'active', b'running'), 3),
            ((1, 1, 0, 0, 0, 0), (b'loaded', b'active', b'running'), 3),
            ((1, 1, 1, 1, 0, 0), (b'loaded', b'active', b'running'), 4),
            ((1, 0, 1, 1, 0, 0), (b'not-found', b'activating', b'start'), 4),
            ((1, 1, 1, 0, 0, 0), (b'loaded', b'failed', b'dead'), 5),
            ((1, 1, 1, 0, 1, 1), (b'loaded', b'active', b'exited'), 5),
            ((1, 1, 0, 0, 0, 0), (b'loaded', b'failed', b'dead'), 6),
            ((1, 1, 0, 0, 1, 1), (b'loaded', b'active', b'exited'), 7),
            ((1, 1, 0, 0, 1, 0), (b'loaded', b'active', b'exited'), 8),
            ((1, 1, 0, 0, 0, 0), (b'loaded', b'active', b'exited'), 9),
            ((1, 0, 1, 0, 0, 0), (b'not-found', b'inactive', b'dead'), 10),
            ((1, 0, 0, 0, 0, 0), (b'not-found', b'inactive', b'dead'), 11),
            ((1, 1, 1, 0, 0, 0), (b'loaded', b'deactivating', b'dead'), 12),
            ((1, 1, 1, 1, 0, 0), (b'loaded', b'active', b'dead'), 12),
            ((1, 1, 0, 0, 0, 0), (b'loaded', b'deactivating', b'dead'), 13),
            ((1, 1, 0, 0, 0, 0), (b'loaded', b'', b''), 13),
        ):
            with self.subTest(facts=facts, properties=properties):
                result = self.invoke(frame(facts, properties))
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (0, struct.pack('<8sQ', b'HIAJSV01', expected), b''))
        ordinary = frame((1, 1, 0, 1, 0, 0), (b'loaded', b'active', b'running'))
        for invalid in (ordinary[:-1], ordinary + b'x',
                        frame((2, 1, 0, 1, 0, 0), (b'loaded', b'active', b'running')),
                        frame((1, 1, 0, 3, 0, 0), (b'loaded', b'active', b'running')),
                        frame((1, 1, 0, 1, 0, 0), (b'loaded', b'a' * 129, b''))):
            result = self.invoke(invalid)
            self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b''))

    def test_native_supervisor_reduces_raw_wait_status_and_output_lifecycle(self):
        for status, flags, output, expected in (
            (0, 0, (3, 0, 0, 3), (0, 0, 0, 1, 1)),
            (0, 0, (3, 0, 0, 1), (0, 0, 74, 1, 0)),
            (0, 0, (1, 0, 0, 3), (0, 0, 74, 0, 0)),
            (0, 0, (3, 2, 0, 3), (0, 0, 74, 0, 0)),
            (0, 0, (3, 0, 1, 3), (0, 0, 74, 0, 0)),
            (7 << 8, 0, (3, 1, 0, 3), (7, 7, 7, 0, 0)),
            (255 << 8, 0, (3, 0, 0, 3), (255, 255, 255, 1, 1)),
            (15, 0, (3, 0, 0, 3), (-15, -15, 1, 1, 1)),
            (128 | 11, 0, (3, 0, 0, 3), (-11, -11, 1, 1, 1)),
            (9, 1, (3, 0, 0, 3), (-9, 124, 124, 1, 1)),
            (0, 3, (3, 0, 0, 3), (0, 125, 125, 0, 0)),
        ):
            with self.subTest(status=status, flags=flags, output=output):
                request = struct.pack('<8s6Q', b'HIAJSQ01', status, flags, *output)
                result = self.invoke(request)
                response = struct.pack('<8s2q3Q', b'HIAJSO01', *expected)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (0, response, b''))
        for status, flags, eof in ((0x137f, 0, 3), (128, 0, 3), (0xffff, 0, 3),
                                   (256 | 9, 0, 3), (1 << 16, 0, 3), (0, 4, 3), (0, 0, 4)):
            result = self.invoke(struct.pack('<8s6Q', b'HIAJSQ01', status, flags, eof, 0, 0, 3))
            self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b''))

    def test_invalid_frames_leave_stdout_empty(self):
        normal = frame((b'{}', PROFILE, b'{}', b'"hia_describe"', b''))
        for invalid in (b'', normal[:111], normal[:-1], normal + b'z',
                        b'notmagic' + normal[8:],
                        normal[:8] + struct.pack('<Q', (1 << 64) - 1) + normal[16:],
                        frame((b'{}', PROFILE, b'{}', b'"hia_describe"', b''), b'G' * 64),
                        frame((b'{}', PROFILE, b'[]', b'"hia_describe"', b'')),
                        frame((b'{}', PROFILE, b'{}', b'hia_describe', b''))):
            with self.subTest(frame_bytes=len(invalid)):
                result = self.invoke(invalid)
                self.assertEqual((result.returncode, result.stdout, result.stderr), (2, b'', b''))


if __name__ == '__main__':
    unittest.main()
