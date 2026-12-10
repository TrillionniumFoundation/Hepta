"""Run the production HIA observation/pending path with private fixture state.

The optional native suite takes source-bound flat images, not a live service.
Only the pure Worker prepare filter is executed as a child. No launch, remote
observation, cancellation, owner mutation, or workload execution is performed.
"""
from __future__ import annotations

import copy
import ctypes
from hashlib import sha256
import importlib
import json
import mmap
import os
from pathlib import Path
import struct
import subprocess
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_mcp_job_bridge import document
from tools.generate_hia_mcp_job_bridge_common import C, SLOT, STATE_BYTES

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / 'tests/fixtures/hia_mcp_missing_owner_observation.json'
FIXTURE_SHA = 'ebd984c0ed69817e3f0b182873f517aaeabf50eab534aca0dd5b4e9c71be2551'
JOB = '1a241b0d8ea-17bd6-1'
NONCE = '1988dfbac94d04e4b0df71b9b724c574'
DIGEST = '60819f558614d2a8596af166d69d110c6a9e9313e6d8b1a7fd40eaef23530a20'
CATALOG = sha256((ROOT / 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes()).hexdigest()


def wire(value):
    return json.dumps(value, separators=(',', ':'), sort_keys=True).encode()


class StatusSourceTests(unittest.TestCase):
    def test_complete_generated_sources_match_their_authors(self):
        for name in ('status', 'process'):
            with self.subTest(name=name):
                source = importlib.import_module('tools.generate_hia_mcp_job_bridge_' + name).source()
                expected = render_assembly(document(source, 'mcp_job_bridge_' + name)).encode()
                self.assertEqual(expected, (ROOT / ('examples/hia_bootstrap/mcp_job_bridge_' + name + '.hepta')).read_bytes())

    def test_original_control_fixture_is_byte_exact(self):
        raw = FIXTURE.read_bytes()
        self.assertEqual((len(raw), sha256(raw).hexdigest()), (685, FIXTURE_SHA))


    def test_versioned_process_inherits_current_observation_policy(self):
        from tools.generate_hia_mcp_job_control_v1 import bridge_process
        expected = render_assembly(document(bridge_process(), 'mcp_jobs_v1_bridge_process')).encode()
        self.assertEqual(expected,
                         (ROOT / 'examples/hia_bootstrap/mcp_jobs_v1_bridge_process.hepta').read_bytes())


class FlatImage:
    """Mechanical three-buffer ABI, following hia_selfhost_child's W^X maps."""
    def __init__(self, raw):
        self.mapping = mmap.mmap(-1, len(raw), prot=mmap.PROT_READ | mmap.PROT_WRITE)
        self.mapping.write(raw)
        address = ctypes.addressof(ctypes.c_char.from_buffer(self.mapping))
        libc = ctypes.CDLL(None, use_errno=True)
        libc.mprotect.argtypes = (ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int)
        libc.mprotect.restype = ctypes.c_int
        if libc.mprotect(address, len(raw), mmap.PROT_READ | mmap.PROT_EXEC):
            raise OSError(ctypes.get_errno(), 'mprotect')
        self.entry = ctypes.CFUNCTYPE(ctypes.c_uint64, *([ctypes.c_void_p, ctypes.c_uint64] * 3))(address)

    def close(self):
        self.mapping.close()

    def bytes_call(self, raw, capacity, workspace, initial=b''):
        source = ctypes.create_string_buffer(raw, max(1, len(raw)))
        with mmap.mmap(-1, capacity) as output, mmap.mmap(-1, workspace) as work:
            work[:len(initial)] = initial
            out_address = ctypes.addressof(ctypes.c_char.from_buffer(output))
            work_address = ctypes.addressof(ctypes.c_char.from_buffer(work))
            count = self.entry(source, len(raw), out_address, capacity, work_address, workspace)
            return count, output[:count] if count <= capacity else b''


class Bridge:
    """Step actual modules; stop at every external operation boundary."""
    def __init__(self, images, worker, *, baseline=False, launch='launched'):
        self.images, self.worker, self.baseline = images, worker, baseline
        self.state = mmap.mmap(-1, STATE_BYTES)
        self.address = ctypes.addressof(ctypes.c_char.from_buffer(self.state))
        self.output = ctypes.create_string_buffer(64)
        self.empty = ctypes.create_string_buffer(1)
        self.cursor = 1100000
        self.children = []
        self.events = []
        for name, value in [('job_id', JOB), ('host', 'public_native'),
                            ('request_digest', DIGEST), ('launch_state', launch),
                            ('catalog', CATALOG)]:
            self.bind(name, value.encode())
        self.put(888, 1)  # hia_describe, used only by response-schema admission.

    def close(self):
        self.state.close()

    def put(self, at, value):
        struct.pack_into('<Q', self.state, at, value & ((1 << 64) - 1))

    def get(self, at):
        return struct.unpack_from('<Q', self.state, at)[0]

    def bind(self, name, raw):
        self.state[self.cursor:self.cursor + len(raw)] = raw
        self.put(SLOT[name], self.cursor)
        self.put(SLOT[name] + 8, len(raw))
        self.cursor += len(raw) + 16

    def identity(self):
        return {name: self.state[self.get(SLOT[name]):self.get(SLOT[name]) + self.get(SLOT[name] + 8)]
                for name in ('job_id', 'host', 'request_digest', 'launch_state')}

    def step(self, module):
        name = ('baseline-' if self.baseline and module in ('status', 'process') else '') + module
        phase = self.get(0)
        result = self.images[name].entry(self.empty, 0, self.output, 64, self.address, STATE_BYTES)
        self.events.append((module, phase, result, self.get(16), self.get(0)))
        return result

    def local_action(self, action):
        assert action in (4, 5, 7), action
        name = {4: 'json', 5: 'terminal', 7: 'canonical'}[action]
        source, count, output, capacity, work, size = struct.unpack_from('<6Q', self.output)
        result = self.images[name].entry(self.address + source, count, self.address + output, capacity,
                                         self.address + work, size)
        self.put(8, result)

    def pure_child(self):
        assert self.get(16) == 4 and self.get(0) == 0
        role, count = self.get(528), self.get(536)
        raw = self.state[C['CHILD_IN']:C['CHILD_IN'] + count]
        self.children.append((role, raw))
        if role == 1:
            run = subprocess.run([str(self.worker)], input=raw, capture_output=True,
                                 env={'PATH': ''}, timeout=5, check=True)
            assert not run.stderr
            payload = run.stdout
        elif role == 9:
            count, output = self.images['report'].bytes_call(raw, (8 << 20) + 32, 64 + 262144 * 72 + (8 << 20))
            payload = struct.pack('<Q', count) + output
        elif role == 10:
            count, _ = self.images['schema'].bytes_call(raw[72:], 4 << 20,
                64 + 262144 * 56 + (8 << 20) + 8192, initial=raw[:72])
            payload = struct.pack('<Q', count)
        else:
            raise AssertionError(('unexpected effectful child', role))
        assert len(payload) <= self.get(544)
        self.state[C['CHILD_OUT']:C['CHILD_OUT'] + len(payload)] = payload
        self.put(600, 0)
        self.put(608, 0)
        self.put(624, len(payload))
        self.put(16, self.get(512))
        self.put(0, self.get(520))
        self.put(8, 0)

    def observation(self, raw, *, stage=1, system=False):
        self.put(0, 0)
        self.put(16, 9)
        self.put(1904, stage)
        self.put(C['SYSTEM_JOBCTL'], int(system))
        self.put(624, len(raw))
        self.state[C['CHILD_OUT']:C['CHILD_OUT'] + len(raw)] = raw
        return self.drive_status()

    def drive_status(self):
        for _ in range(64):
            if self.get(16) == 4:
                self.pure_child()
            assert self.get(16) == 9
            action = self.step('status')
            if action in (4, 5, 7):
                self.local_action(action)
            else:
                assert action == 6
                if self.get(16) not in (4, 9):
                    return self.get(16), self.get(0)
        raise AssertionError('bounded status transition limit')

    def response(self):
        for _ in range(32):
            module, phase = self.get(16), self.get(0)
            if (module, phase) == (0, 900):
                return json.loads(self.state[self.get(704):self.get(704) + self.get(712)])
            if module == 4:
                self.pure_child()
                continue
            assert module == 5
            action = self.step('result')
            if action == 4:
                self.local_action(action)
            elif action == 1:
                # Only the existing diagnostic timestamp syscall may be supplied.
                assert phase == 700 and struct.unpack_from('<Q', self.output)[0] == 228
                self.put(9216, 2)
                self.put(9224, 0)
                self.put(8, 0)
            else:
                assert action == 6
        raise AssertionError('bounded result transition limit')

    def terminal(self, envelope, report, *, final=None, page_report=None):
        """Replay only fixture-owned page/persistence acknowledgements.

        The production proof, page-integrity, final-observation, Worker domain
        report and response-schema modules all run. The acknowledgements do
        not establish real remote durability or whole-service qualification.
        """
        destination = self.observation(wire(envelope))
        if destination != (5, 0):
            return self.response()
        assert self.step('result') == 6
        if (self.get(16), self.get(0)) != (5, 100):
            return self.response()
        assert self.step('result') == 1 and self.get(0) == 101
        self.put(9216, 2)
        self.put(9224, 0)
        self.put(8, 0)
        assert self.step('result') == 6 and (self.get(16), self.get(0)) == (10, 0)
        body = report if page_report is None else page_report
        page = {'job_id': JOB,
                'stdout': {'offset': 0, 'next_offset': len(body), 'size': len(report), 'eof': True, 'bytes_hex': body.hex()},
                'stderr': {'offset': 0, 'next_offset': 0, 'size': 0, 'eof': True, 'bytes_hex': ''}}
        raw = wire(page)
        self.state[C['CHILD_OUT']:C['CHILD_OUT'] + len(raw)] = raw
        self.put(624, len(raw))
        self.put(16, 5)
        self.put(0, 400)
        # Feed the existing serial page receiver. Parallel transport scheduling
        # is outside this component regression; the page verifier is unchanged.
        self.put(2272, 0)
        assert self.step('result') == 4
        self.local_action(4)
        assert self.step('result') == 6
        if (self.get(16), self.get(0)) != (8, 0):
            return self.response()
        assert (self.get(1600), self.get(1608), self.get(1616)) == (5, 403, 3)
        self.put(16, 5)
        self.put(0, 403)
        assert self.step('result') == 1 and self.get(0) == 402
        self.put(9216, 3)
        self.put(8, 0)
        assert self.step('result') == 6 and (self.get(16), self.get(0)) == (3, 200)
        destination = self.observation(wire(envelope if final is None else final), stage=3)
        if destination == (5, 0):
            assert self.step('result') == 6
        return self.response()


@unittest.skipUnless(os.environ.get('HIA_TEST_MCP_STATUS_NATIVE'), 'requires source-bound native component images')
class StatusNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = Path(os.environ['HIA_TEST_MCP_STATUS_NATIVE'])
        records = json.loads((folder / 'parts.json').read_bytes())
        cls.images = {}
        for name, row in records.items():
            raw = (folder / (name + '.flat')).read_bytes()
            assert (len(raw), sha256(raw).hexdigest()) == (row['flat_bytes'], row['flat_sha256'])
            if not name.startswith('baseline-'):
                assert sha256((ROOT / row['source']).read_bytes()).hexdigest() == row['source_sha256']
            cls.images[name] = FlatImage(raw)
            cls.addClassCleanup(cls.images[name].close)
        cls.worker = Path(os.environ['HIA_TEST_WORKER_PREPARE_EXE'])

    def bridge(self, **options):
        value = Bridge(self.images, self.worker, **options)
        self.addCleanup(value.close)
        return value

    def assert_pending(self, bridge, status):
        identity = bridge.identity()
        result = bridge.response()
        self.assertEqual(result['status'], status)
        self.assertEqual(result['operation']['job_id'], JOB)
        self.assertEqual(result['operation']['host'], 'public_native')
        self.assertEqual(result['operation']['request_sha256'], DIGEST)
        self.assertEqual(bridge.identity(), identity)
        if status == 'unknown':
            self.assertEqual(result['error']['retry_action'], 'observe_original')
        return result

    def test_original_control_bytes_reproduce_old_bug_and_now_fail_closed(self):
        raw = FIXTURE.read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), FIXTURE_SHA)
        for baseline, expected in ((True, 'accepted'), (False, 'unknown')):
            with self.subTest(baseline=baseline):
                bridge = self.bridge(baseline=baseline)
                self.assertEqual(bridge.observation(raw), (5, 600))
                self.assert_pending(bridge, expected)
                self.assertEqual([request[:8] for role, request in bridge.children if role == 1],
                                 [b'HIAJOQ01', b'HIAJSS01', b'HIAJPN01'])

    def test_all_lifecycle_classifications_have_explicit_pending_policy(self):
        for stage in (0, 1):
            for state in range(1, 14):
                with self.subTest(stage=stage, state=state):
                    bridge = self.bridge()
                    bridge.put(0, 32)
                    bridge.put(16, 9)
                    bridge.put(1904, stage)
                    bridge.put(624, 16)
                    struct.pack_into('<8sQ', bridge.state, C['CHILD_OUT'], b'HIAJSV01', state)
                    destination = bridge.drive_status()
                    if stage == 0:
                        self.assertEqual(destination, (3, 200))
                        self.assertEqual(bridge.get(1912), 0 if state == 4 else 2)
                    else:
                        self.assertEqual(destination, (5, 700 if state in (6, 7, 8) else 600))
                        self.assert_pending(bridge, 'accepted' if state == 4 else 'unknown')

    def test_running_and_activating_require_live_matching_owner(self):
        for active in ('active', 'activating'):
            value = json.loads(FIXTURE.read_bytes())
            owner = value['_hia_lifecycle']['observations']
            props = value['_hia_lifecycle']['systemd']
            owner.update(starter_uid=1001, starter_pid=42, starter_job=JOB, starter_nonce=NONCE,
                         starter_kind='proc_start_ticks', starter_identity='boot:42',
                         starter_invocation='1' * 32, observed_uid=1001,
                         observed_kind='proc_start_ticks', observed_identity='boot:42')
            props.update(LoadState='loaded', ActiveState=active, SubState='start' if active == 'activating' else 'running',
                         InvocationID='1' * 32, Description='Hepta Runtime job ' + JOB + ' ' + NONCE)
            for field in (None, 'starter_nonce', 'observed_identity', 'starter_invocation'):
                with self.subTest(active=active, fault=field):
                    changed = copy.deepcopy(value)
                    if field:
                        changed['_hia_lifecycle']['observations'][field] = 'wrong'
                    bridge = self.bridge()
                    bridge.put(1912, 2)  # earlier missing owner may be resolved.
                    self.assertEqual(bridge.observation(wire(changed)), (5, 600))
                    self.assert_pending(bridge, 'unknown' if field else 'accepted')

    def test_unknown_launch_and_generic_unknown_states_are_not_accepted(self):
        for system in (False, True):
            for state in ('running', 'activating', 'owner_unknown', 'status_unavailable', 'future', 'pending', ''):
                for launch in ('launched', 'launch_unknown', 'pending', 'unknown'):
                    with self.subTest(system=system, state=state, launch=launch):
                        bridge = self.bridge(launch=launch)
                        bridge.observation(wire({'job_id': JOB, 'state': state}), system=system)
                        accepted = state in ('running', 'activating') and launch == 'launched'
                        self.assert_pending(bridge, 'accepted' if accepted else 'unknown')
            for flags in ({'status_authoritative': False}, {'effect_outcome': 'unknown'}, {'outcome': 'unknown'}):
                bridge = self.bridge()
                bridge.observation(wire(dict(job_id=JOB, state='running', **flags)), system=system)
                self.assert_pending(bridge, 'unknown')

    def test_latest_failed_projection_or_transport_cannot_reuse_old_acceptance(self):
        for raw in (b'{', wire({'job_id': 'wrong', 'state': 'running'}), wire({'job_id': JOB})):
            bridge = self.bridge()
            bridge.observation(raw, stage=1)
            self.assert_pending(bridge, 'unknown')
        bridge = self.bridge()
        bridge.put(0, 203)
        bridge.put(16, 3)
        bridge.put(1904, 1)
        bridge.put(600, 65 << 8)
        self.assertEqual(bridge.step('process'), 6)
        self.assertEqual((bridge.get(16), bridge.get(0)), (5, 600))
        self.assert_pending(bridge, 'unknown')

    def test_malformed_lifecycle_replies_and_terminal_reobservation_refuse(self):
        for raw in (b'', struct.pack('<8sQ', b'HIAJSV01', 0), struct.pack('<8sQ', b'HIAJSV01', 14),
                    struct.pack('<8sQ', b'HIAJSV02', 4), struct.pack('<8sQ', b'HIAJSV01', 4)[:-1]):
            bridge = self.bridge()
            bridge.put(0, 32)
            bridge.put(16, 9)
            bridge.put(1904, 1)
            bridge.put(624, len(raw))
            bridge.state[C['CHILD_OUT']:C['CHILD_OUT'] + len(raw)] = raw
            bridge.drive_status()
            self.assert_pending(bridge, 'unknown')
        bridge = self.bridge()
        self.assertEqual(bridge.observation(FIXTURE.read_bytes(), stage=3), (5, 700))
        self.assert_pending(bridge, 'unknown')

    def terminal_fixture(self, bridge, *, fault=None):
        from tools.generate_hia_mcp_terminal import IDENTITIES
        expected = {name: str(index) * 64 for index, name in enumerate(IDENTITIES)}
        expected.update(tool='hia_describe', request_sha256=DIGEST,
                        catalog_sha256=CATALOG, native_helpers_sha256=None)
        report = dict(expected, schema='hia-agent-worker-report-v1', complete=True)
        expected['arguments'] = {'section': 'manifest'}
        bridge.bind('expected', wire(expected))
        response = {'contract_version': 'hepta.hia.agent-native.v1', 'request_id': 'hia_' + DIGEST,
                    'status': 'rejected', 'error': {'code': 'E_TEST', 'phase': 'admission',
                    'message': 'fixture terminal result', 'retry_action': 'correct_input', 'details_artifact': None}}
        report['response'] = response
        if fault == 'report-incomplete':
            report['complete'] = False
        if fault == 'report-identity':
            report['worker_sha256'] = 'wrong'
        if fault == 'report-nonterminal':
            report['response'] = {'status': 'accepted'}
        if fault == 'report-schema':
            report['response'] = {'status': 'rejected'}
        body = wire(report)
        receipt = {'job_id': JOB, 'exit_code': 0, 'timed_out': False, 'cancelled': False,
                   'terminal_publication_protocol': 1, 'launch_nonce': NONCE, 'at_unix_ms': 1234,
                   'output_complete': True, 'output_durable': True,
                   'log_bytes': {'stdout': {'stored': len(body), 'seen': len(body)}, 'stderr': {'stored': 0, 'seen': 0}},
                   'log_truncated': {'stdout': False, 'stderr': False},
                   'log_errors': {'stdout': None, 'stderr': None}, 'log_synced': {'stdout': True, 'stderr': True}}
        if fault == 'not-durable':
            receipt['output_durable'] = False
        if fault == 'unknown-outcome':
            receipt['outcome'] = 'unknown'
        raw = wire(receipt)
        witness = {'protocol': [1, 1, 1], 'job': JOB, 'request_nonce': NONCE, 'nonce': NONCE,
                   'digest': sha256(raw).hexdigest(), 'raw': raw.hex()}
        if fault in ('job', 'nonce', 'digest'):
            witness[fault] = '0' * 32
        envelope = {'job_id': JOB, '_hia_terminal': {'confirmed': False, 'receipt': receipt, 'witness': witness}}
        return envelope, body, response

    def test_complete_original_terminal_proof_resolves_historical_unknown(self):
        for launch in ('launched', 'launch_unknown'):
            with self.subTest(launch=launch):
                bridge = self.bridge(launch=launch)
                bridge.put(1912, 7)
                identity = bridge.identity()
                envelope, report, response = self.terminal_fixture(bridge)
                self.assertEqual(bridge.terminal(envelope, report), response)
                self.assertEqual(bridge.identity(), identity)
                self.assertEqual([role for role, _ in bridge.children], [1, 1, 9, 10])

    def test_incomplete_mismatched_or_changed_terminal_evidence_stays_unknown(self):
        faults = ('job', 'nonce', 'digest', 'not-durable', 'unknown-outcome',
                  'report-incomplete', 'report-identity', 'report-nonterminal', 'report-schema',
                  'page-truncated', 'final-changed')
        for launch in ('launched', 'launch_unknown'):
            for fault in faults:
                with self.subTest(launch=launch, fault=fault):
                    self.check_terminal_fault(launch, fault)

    def check_terminal_fault(self, launch, fault):
        bridge = self.bridge(launch=launch)
        bridge.put(1912, 0 if launch == 'launched' else 7)
        identity = bridge.identity()
        envelope, report, _ = self.terminal_fixture(bridge, fault=fault)
        options = {}
        if fault == 'page-truncated':
            options['page_report'] = report[:-1]
        if fault == 'final-changed':
            final = copy.deepcopy(envelope)
            receipt = final['_hia_terminal']['receipt']
            receipt['at_unix_ms'] += 1
            raw = wire(receipt)
            final['_hia_terminal']['witness'].update(raw=raw.hex(), digest=sha256(raw).hexdigest())
            options['final'] = final
        result = bridge.terminal(envelope, report, **options)
        self.assertEqual(result['status'], 'unknown')
        self.assertEqual(result['error']['retry_action'], 'observe_original')
        self.assertEqual(result['operation']['job_id'], JOB)
        self.assertEqual(bridge.identity(), identity)



class VersionedProcessNativeTests(unittest.TestCase):
    """Actual v1 process/result images, ending at the pure pending formatter.

    These fixtures do not launch workloads, perform remote observation, or
    qualify a complete installation. The original image is a retained failure
    control; the two current images must match the current source bytes.
    """
    bundle = None
    worker = None

    @classmethod
    def setUpClass(cls):
        folder = cls.bundle or os.environ.get('HIA_TEST_MCP_V1_PROCESS_NATIVE')
        worker = cls.worker or os.environ.get('HIA_TEST_WORKER_PREPARE_EXE')
        if folder is None or worker is None:
            raise unittest.SkipTest('provide source-bound v1 process images and the pure Worker formatter')
        folder = Path(folder)
        records = json.loads((folder / 'parts.json').read_bytes())
        if set(records) != {'original', 'regenerated', 'result'}:
            raise AssertionError('unexpected v1 process fixture inventory')
        cls.images = {}
        sources = {
            'original': folder / 'original.hepta',
            'regenerated': ROOT / 'examples/hia_bootstrap/mcp_jobs_v1_bridge_process.hepta',
            'result': ROOT / 'examples/hia_bootstrap/mcp_jobs_v1_bridge_result.hepta',
        }
        for name, row in records.items():
            source = sources[name].read_bytes()
            if sha256(source).hexdigest() != row['source_sha256']:
                raise AssertionError(('v1 process source changed', name))
            if name == 'original' and row['source_sha256'] != (
                    '326811706c4fe5cdcc79913103c8c276dc60de8109a55973baec12013692c4f7'):
                raise AssertionError('original failure control changed')
            raw = (folder / (name + '.flat')).read_bytes()
            if (len(raw), sha256(raw).hexdigest()) != (row['flat_bytes'], row['flat_sha256']):
                raise AssertionError(('v1 process image changed', name))
            image = FlatImage(raw)
            cls.images[{'original': 'baseline-process', 'regenerated': 'process',
                        'result': 'result'}[name]] = image
            cls.addClassCleanup(image.close)
        cls.worker = Path(worker)
        cls.worker_pin = sha256(cls.worker.read_bytes()).hexdigest()

    def phase(self, *, baseline=False, mode=0, flags=0, stage=1, failed=True):
        bridge = Bridge(self.images, self.worker, baseline=baseline)
        try:
            identity = bridge.identity()
            bridge.put(0, 203)
            bridge.put(16, 3)
            bridge.put(61000, mode)
            bridge.put(1904, stage)
            bridge.put(1912, flags)
            bridge.put(600, 65 << 8 if failed else 0)
            bridge.put(608, 3 if failed else 0)
            self.assertEqual(bridge.step('process'), 6)
            result = {'destination': (bridge.get(16), bridge.get(0)),
                      'flags': bridge.get(1912)}
            self.assertEqual(bridge.identity(), identity)
            if result['destination'] == (5, 600) and mode == 0:
                self.assertEqual(bridge.step('result'), 6)
                self.assertEqual((bridge.get(16), bridge.get(0)), (4, 0))
                self.assertEqual(bridge.get(528), 1)
                frame = bytes(bridge.state[C['CHILD_IN']:C['CHILD_IN'] + bridge.get(536)])
                self.assertEqual(frame[:8], b'HIAJPN01')
                self.assertEqual(struct.unpack_from('<QQ', frame, 8), (0, result['flags']))
                self.assertEqual(sha256(self.worker.read_bytes()).hexdigest(), self.worker_pin)
                child = subprocess.run([str(self.worker)], input=frame, capture_output=True,
                                       env={'PATH': ''}, timeout=5)
                self.assertEqual((child.returncode, child.stderr), (0, b''))
                self.assertEqual(sha256(self.worker.read_bytes()).hexdigest(), self.worker_pin)
                response = json.loads(child.stdout)
                self.assertEqual(response['operation'], {
                    'host': 'public_native', 'job_id': JOB, 'report_artifact': None,
                    'request_sha256': DIGEST,
                })
                self.assertEqual(response['request_id'], 'hia_' + DIGEST)
                result['response'] = response
            return result
        finally:
            bridge.close()

    def assert_unknown(self, result):
        self.assertEqual(result['destination'], (5, 600))
        self.assertEqual(result['response']['status'], 'unknown')
        self.assertEqual(result['response']['error']['code'], 'HIA_OPERATION_UNKNOWN')
        self.assertEqual(result['response']['error']['retry_action'], 'observe_original')

    def test_original_failed_observation_reproduces_false_acceptance(self):
        for mode in (0, 1, 2):
            with self.subTest(mode=mode):
                original = self.phase(baseline=True, mode=mode)
                self.assertEqual(original['flags'], 0)
                if mode == 0:
                    self.assertEqual(original['response']['status'], 'accepted')
                fixed = self.phase(mode=mode)
                self.assertEqual(fixed['flags'], 2)
                self.assertEqual(fixed['destination'], (5, 600))
                if mode == 0:
                    self.assert_unknown(fixed)

    def test_failed_observation_preserves_existing_unknown_reasons(self):
        for mode in (0, 1, 2):
            for before, after in ((1, 3), (4, 6), (7, 7)):
                with self.subTest(mode=mode, flags=before):
                    result = self.phase(mode=mode, flags=before)
                    self.assertEqual(result['flags'], after)
                    self.assertEqual(result['destination'], (5, 600))
                    if mode == 0:
                        self.assert_unknown(result)

    def test_other_observation_destinations_and_flags_are_preserved(self):
        controls = ((0, True, (3, 200), 6), (2, True, (5, 700), 4),
                    (3, True, (5, 700), 4), (1, False, (9, 0), 4))
        for stage, failed, destination, flags in controls:
            for baseline in (True, False):
                with self.subTest(stage=stage, failed=failed, baseline=baseline):
                    result = self.phase(baseline=baseline, flags=4, stage=stage, failed=failed)
                    self.assertEqual(result, {'destination': destination, 'flags': flags})


if __name__ == '__main__':
    unittest.main()
