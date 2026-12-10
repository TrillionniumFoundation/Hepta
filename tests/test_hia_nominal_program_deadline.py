"""Original deadline through the nominal adapter's actual sealed processes.

Selection is an explicit test double; executables only copy authored envelopes.
These controls test lifetime and budgets, not nominal semantics, compiler source
admission, self-hosting, or qualification of an installed HIA release.
"""
from contextlib import contextmanager
from hashlib import sha256
import json
import os
import struct
import unittest
from unittest.mock import patch

from hepta import hia_nominal_program_native as nominal
from hepta import hia_program_selfhost as native
from hepta.hia_program import HIAProgramRejected
from tests.test_hia_program_selfhost import _test_executable


def _reply_image(payload, status=0):
    code = bytearray.fromhex(
        '4881ec00400000' '31c031ff4889e6ba002000000f05'
        'b801000000bf01000000488d3500000000')
    displacement = len(code) - 4
    code.extend(b'\xba' + struct.pack('<I', len(payload)) + b'\x0f\x05')
    code.extend(b'\xb8\x3c\x00\x00\x00\xbf' + struct.pack('<I', status) + b'\x0f\x05')
    struct.pack_into('<i', code, displacement, len(code) - displacement - 4)
    return _test_executable(code + payload)


class NominalWholeDeadlineTests(unittest.TestCase):
    def setUp(self):
        self.clock = [1000.0]
        self.raw, self.core = b'nominal-fixture', b'core-fixture'
        self.frame = nominal.FRAME.pack(b'HIAVCF01', 0, 0, 1,
            len(self.raw), len(self.core), 0, 0) + self.raw + self.core
        self.image = _reply_image(self.frame)
        self.selected = None

    @contextmanager
    def selection(self, *, selection_seconds=0, check_seconds=0, image=None):
        class Selected:
            origin = 'explicit-process-owner-test-double'
            executable = self.image if image is None else image
            value = {'executable_sha256': sha256(executable).hexdigest(),
                     'source_sha256': {}, 'compiler_sha256': '0' * 64,
                     'cold_report_sha256': None}
            sha256 = 'f' * 64
            def check(inner):
                self.clock[0] += check_seconds

        def choose(*args):
            self.clock[0] += selection_seconds
            self.selected = Selected()
            return self.selected

        with (patch.dict(os.environ, {nominal.SELECTOR: '/explicit-test-double',
                                     nominal.PIN_SELECTOR: 'f' * 64}),
              patch.object(nominal, '_Selection', side_effect=choose),
              patch.object(native.time, 'monotonic', side_effect=lambda: self.clock[0])):
            yield

    def timeout(self, operation):
        with self.assertRaises(native.SelfhostBuildRejected) as caught:
            operation()
        self.assertEqual(caught.exception.code, 'E_HIA_SELFHOST_TIMEOUT')

    def test_expired_parent_budget_cannot_admit_a_nominal_selection(self):
        with (self.selection(), patch.object(nominal, '_Selection',
                side_effect=AssertionError('late selection'))):
            self.timeout(lambda: nominal.lower_nominal(self.raw,
                timeout_seconds=1, deadline=999.0))

    def test_nominal_selection_cost_prevents_late_seal_or_launch(self):
        with (self.selection(selection_seconds=2), patch.object(native, '_sealed_executable',
                side_effect=AssertionError('late executable capture'))):
            self.timeout(lambda: nominal.lower_nominal(self.raw, timeout_seconds=1))

    def test_real_child_receives_remaining_budget_and_original_absolute_deadline(self):
        run, budgets = native._run, []
        def observed(fd, raw, seconds, directory, **kwargs):
            budgets.append((seconds, kwargs['deadline'], kwargs['argv0']))
            return run(fd, raw, seconds, directory, **kwargs)
        with self.selection(selection_seconds=0.25), patch.object(native, '_run', observed):
            original, core, profile, receipt = nominal.lower_nominal(
                self.raw, timeout_seconds=1, deadline=1000.75)
        self.assertEqual((original, core, profile), (self.raw, self.core, 1))
        self.assertEqual(budgets, [(0.5, 1000.75, 'hia-admit-agent-json')])
        self.assertTrue(receipt['capture']['leader_reaped'])
        self.assertEqual(receipt['capture']['returncode'], 0)
        self.assertIsNone(receipt['cold_report_sha256'])

    def test_late_actual_nominal_result_is_refused(self):
        run = native._run
        def delayed(*args, **kwargs):
            result = run(*args, **kwargs)
            self.clock[0] += 2
            return result
        with self.selection(), patch.object(native, '_run', delayed):
            self.timeout(lambda: nominal.lower_nominal(self.raw, timeout_seconds=1))

    def test_expired_refusal_cannot_launch_a_fresh_diagnostic_budget(self):
        run, calls = native._run, []
        def delayed(*args, **kwargs):
            calls.append(kwargs['argv0'])
            result = run(*args, **kwargs)
            self.clock[0] += 2
            return result
        with self.selection(image=_reply_image(b'refused', 2)), patch.object(native, '_run', delayed):
            self.timeout(lambda: nominal.lower_nominal(self.raw, timeout_seconds=1))
        self.assertEqual(calls, ['hia-admit-agent-json'])

    def test_real_diagnostic_shares_remaining_budget_and_preserves_native_refusal(self):
        payload = json.dumps({'diagnostics': [{'code': 'E_DRIVER', 'phase': 'driver',
            'message': 'E_HIA_TYPE: explicit process-owner fixture'}],
            'ok': False, 'status': 'error'}).encode()
        run, budgets = native._run, []
        def measured(fd, raw, seconds, directory, **kwargs):
            budgets.append((seconds, kwargs['deadline'], kwargs['argv0']))
            result = run(fd, raw, seconds, directory, **kwargs)
            self.clock[0] += 0.25
            return result
        with (self.selection(image=_reply_image(payload, 2)),
              patch.object(native, '_run', measured), self.assertRaises(HIAProgramRejected) as caught):
            nominal.lower_nominal(self.raw, timeout_seconds=1)
        self.assertEqual(caught.exception.code, 'E_HIA_TYPE')
        self.assertEqual(budgets, [(1.0, 1001.0, 'hia-admit-agent-json'),
                                  (0.75, 1001.0, 'hia-verify-core-json')])
        self.assertTrue(caught.exception.capture['admission']['leader_reaped'])
        self.assertTrue(caught.exception.capture['diagnostic']['leader_reaped'])

    def test_final_source_read_expiry_cannot_return_success_and_seal_is_closed(self):
        seal, descriptors = native._sealed_executable, []
        def retained(raw):
            fd, seals = seal(raw)
            descriptors.append(fd)
            return fd, seals
        with self.selection(check_seconds=2), patch.object(native, '_sealed_executable', retained):
            self.timeout(lambda: nominal.lower_nominal(self.raw, timeout_seconds=1))
        self.assertEqual(len(descriptors), 1)
        with self.assertRaises(OSError):
            os.fstat(descriptors[0])

    def test_cancelled_call_keeps_original_exception_after_cleanup(self):
        def interrupted(*args, **kwargs):
            self.clock[0] += 2
            raise KeyboardInterrupt('explicit interruption fixture')
        with self.selection(), patch.object(native, '_run', interrupted), self.assertRaises(KeyboardInterrupt):
            nominal.lower_nominal(self.raw, timeout_seconds=1)

    def test_invalid_parent_deadlines_refuse_without_selection(self):
        for value in (True, '1001', float('nan'), float('inf')):
            with self.subTest(value=value), patch.object(nominal, '_Selection',
                    side_effect=AssertionError('invalid deadline selected executable')):
                with self.assertRaises(native.SelfhostBuildRejected):
                    nominal.lower_nominal(self.raw, timeout_seconds=1, deadline=value)


if __name__ == '__main__':
    unittest.main()
