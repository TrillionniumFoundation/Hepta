"""Exact retained test-data controls; no current product acceptance is changed."""
from pathlib import Path
import os
import stat
import tempfile
import unittest

from tests import hia_retained_solver_contract_data as subject

ROOT = Path(__file__).resolve().parents[1]
PRIOR = {'bytes': subject.PRIOR[0], 'sha256': subject.PRIOR[1]}
PROOF_PRIOR = {'bytes': subject.PROOF_PRIOR[0], 'sha256': subject.PROOF_PRIOR[1]}
TOOLS_PRIOR = {'bytes': subject.TOOLS_PRIOR[0], 'sha256': subject.TOOLS_PRIOR[1]}


class RetainedSolverContractDataTests(unittest.TestCase):
    def stage(self, raw=None, proof_raw=None, tools_raw=None):
        temporary = tempfile.TemporaryDirectory(prefix='hia-retained-solver-data-')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        for name in subject.INPUTS:
            actual, mode = subject._physical(ROOT / name)
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            chosen = (raw if name == subject.CONTRACT else proof_raw if name == subject.PROOF
                      else tools_raw if name == subject.TOOLS else None)
            path.write_bytes(actual if chosen is None else chosen)
            path.chmod(mode)
        captured = {name: subject._physical(root / name) for name in (subject.CONTRACT, subject.PROOF, subject.TOOLS)}
        return root, captured

    def test_exact_inverse_forward_preserves_actual_capture_and_modes(self):
        root, captured = self.stage()
        original = dict(captured)
        self.assertEqual(subject.pin(captured[subject.CONTRACT][0]), subject.CURRENT)
        with subject.prepare(root, captured, expected_prior=PRIOR, expected_proof=PROOF_PRIOR, expected_tools=TOOLS_PRIOR) as data:
            prior = data.sources[subject.CONTRACT]
            self.assertEqual(subject.pin(prior[0]), subject.PRIOR)
            self.assertEqual(prior[1], original[subject.CONTRACT][1])
            self.assertEqual(captured, original)
            self.assertEqual(subject._physical(root / subject.CONTRACT), original[subject.CONTRACT])
            replay = prior[0].replace(subject.OLD_DOC, subject.NEW_DOC, 1).replace(
                subject.ANCHOR, subject.ANCHOR + subject.ADDITION, 1)
            self.assertEqual(replay, original[subject.CONTRACT][0])
            self.assertEqual(data.report['scope'], 'PRIVATE_HISTORICAL_FIXTURE_DATA_ONLY')
            self.assertEqual(subject.pin(data.sources[subject.PROOF][0]), subject.PROOF_PRIOR)
            self.assertEqual(data.sources[subject.PROOF][1], original[subject.PROOF][1])
            self.assertEqual(subject._physical(root / subject.PROOF), original[subject.PROOF])
            self.assertTrue(data.report['proof_caller']['relation'][
                'complete_inverse_and_forward_replay_verified'])
            self.assertEqual(subject.pin(data.sources[subject.TOOLS][0]), subject.TOOLS_PRIOR)
            self.assertEqual(data.sources[subject.TOOLS][1], original[subject.TOOLS][1])
            self.assertEqual(subject._physical(root / subject.TOOLS), original[subject.TOOLS])
            self.assertTrue(data.report['deadline_caller']['relation'][
                'complete_inverse_and_forward_replay_verified'])
            for key in ('physical_capture_rewritten', 'historical_data_is_repository_source',
                        'product_qualification_transferred', 'whole_native_qualified'):
                self.assertIs(data.report[key], False)
        self.assertEqual(captured, original)

    def test_unknown_source_and_wrong_endpoints_are_refused_before_yield(self):
        original = (ROOT / subject.CONTRACT).read_bytes()
        for raw in (original + b'\n', original[:-1], original[:-1] + bytes([original[-1] ^ 1])):
            root, captured = self.stage(raw)
            with self.subTest(kind=len(raw)), self.assertRaises(ValueError):
                with subject.prepare(root, captured, expected_prior=PRIOR, expected_proof=PROOF_PRIOR, expected_tools=TOOLS_PRIOR):
                    self.fail('unreviewed source reached historical data staging')
        root, captured = self.stage()
        for endpoint in ({'bytes': PRIOR['bytes'], 'sha256': '0' * 64},
                         {'bytes': PRIOR['bytes'] + 1, 'sha256': PRIOR['sha256']},
                         {'bytes': subject.CURRENT[0], 'sha256': subject.CURRENT[1]}):
            with self.subTest(endpoint=endpoint), self.assertRaises(ValueError):
                with subject.prepare(root, captured, expected_prior=endpoint, expected_proof=PROOF_PRIOR, expected_tools=TOOLS_PRIOR):
                    self.fail('wrong predecessor reached historical data staging')

    def test_late_physical_bytes_and_modes_of_each_input_are_refused(self):
        for name in subject.INPUTS:
            for mutation in ('bytes', 'mode'):
                root, captured = self.stage()
                path = root / name
                with self.subTest(path=name, mutation=mutation), self.assertRaises(ValueError):
                    with subject.prepare(root, captured, expected_prior=PRIOR, expected_proof=PROOF_PRIOR, expected_tools=TOOLS_PRIOR):
                        if mutation == 'bytes':
                            path.write_bytes(path.read_bytes() + b'\n')
                        else:
                            path.chmod(stat.S_IMODE(path.stat().st_mode) ^ stat.S_IXUSR)

    def test_unknown_proof_source_and_wrong_original_proof_endpoint_are_refused(self):
        original = (ROOT / subject.PROOF).read_bytes()
        for raw in (original + b'\n', original[:-1], original[:-1] + bytes([original[-1] ^ 1])):
            root, captured = self.stage(proof_raw=raw)
            with self.subTest(bytes=len(raw)), self.assertRaises(ValueError):
                with subject.prepare(root, captured, expected_prior=PRIOR,
                                     expected_proof=PROOF_PRIOR, expected_tools=TOOLS_PRIOR):
                    self.fail('unknown proof caller reached private historical data')
        root, captured = self.stage()
        for endpoint in ({'bytes': PROOF_PRIOR['bytes'], 'sha256': '0' * 64},
                         {'bytes': PROOF_PRIOR['bytes'] + 1, 'sha256': PROOF_PRIOR['sha256']},
                         {'bytes': subject.PROOF_CURRENT[0], 'sha256': subject.PROOF_CURRENT[1]}):
            with self.subTest(endpoint=endpoint), self.assertRaises(ValueError):
                with subject.prepare(root, captured, expected_prior=PRIOR,
                                     expected_proof=endpoint, expected_tools=TOOLS_PRIOR):
                    self.fail('wrong proof endpoint reached private historical data')

    def test_last_callback_cannot_mutate_an_earlier_physical_input(self):
        root, captured = self.stage()
        target, last = root / subject.CONTRACT, root / subject.SOURCE
        original = target.read_bytes()
        armed = [False]
        def take(path):
            raw = path.read_bytes()
            if armed[0] and path == last:
                target.write_bytes(original + b'late callback drift')
            return raw
        with self.assertRaises(ValueError):
            with subject.prepare(root, captured, expected_prior=PRIOR, expected_proof=PROOF_PRIOR, expected_tools=TOOLS_PRIOR, take=take):
                armed[0] = True

    def test_unknown_deadline_source_and_wrong_original_endpoint_are_refused(self):
        original = (ROOT / subject.TOOLS).read_bytes()
        for raw in (original + b'\n', original[:-1], original[:-1] + bytes([original[-1] ^ 1])):
            root, captured = self.stage(tools_raw=raw)
            with self.subTest(bytes=len(raw)), self.assertRaises(ValueError):
                with subject.prepare(root, captured, expected_prior=PRIOR,
                                     expected_proof=PROOF_PRIOR, expected_tools=TOOLS_PRIOR):
                    self.fail('unknown deadline caller reached private historical data')
        root, captured = self.stage()
        for endpoint in ({'bytes': TOOLS_PRIOR['bytes'], 'sha256': '0' * 64},
                         {'bytes': TOOLS_PRIOR['bytes'] + 1, 'sha256': TOOLS_PRIOR['sha256']},
                         {'bytes': subject.TOOLS_CURRENT[0], 'sha256': subject.TOOLS_CURRENT[1]}):
            with self.subTest(endpoint=endpoint), self.assertRaises(ValueError):
                with subject.prepare(root, captured, expected_prior=PRIOR,
                                     expected_proof=PROOF_PRIOR, expected_tools=endpoint):
                    self.fail('wrong deadline endpoint reached private historical data')

    def test_capture_and_detached_mapping_changes_are_refused(self):
        root, captured = self.stage()
        saved = captured[subject.CONTRACT]
        captured[subject.CONTRACT] = (saved[0] + b'\n', saved[1])
        with self.assertRaises(ValueError):
            with subject.prepare(root, captured, expected_prior=PRIOR, expected_proof=PROOF_PRIOR, expected_tools=TOOLS_PRIOR):
                self.fail('capture mismatch reached staging')
        for selected in ('capture', 'detached', 'physical', 'report', 'root'):
            root, captured = self.stage()
            with self.subTest(selected=selected), self.assertRaises(ValueError):
                with subject.prepare(root, captured, expected_prior=PRIOR, expected_proof=PROOF_PRIOR, expected_tools=TOOLS_PRIOR) as data:
                    if selected == 'report':
                        data._report['physical_capture_rewritten'] = True
                    elif selected == 'root':
                        data.root = root.parent
                    else:
                        mapping = (captured if selected == 'capture' else data.sources
                                   if selected == 'detached' else data.physical)
                        raw, mode = mapping[subject.CONTRACT]
                        mapping[subject.CONTRACT] = (raw + b'\n', mode)

    def test_exact_retained_endpoint_remains_explicit_historical_data(self):
        previous = subject.predecessor((ROOT / subject.CONTRACT).read_bytes(), PRIOR)
        proof_previous, _ = subject._proof.predecessor((ROOT / subject.PROOF).read_bytes())
        tools_previous, _ = subject._tools.predecessor((ROOT / subject.TOOLS).read_bytes())
        root, captured = self.stage(previous, proof_previous, tools_previous)
        with subject.prepare(root, captured, expected_prior=PRIOR, expected_proof=PROOF_PRIOR, expected_tools=TOOLS_PRIOR) as data:
            self.assertEqual(data.sources, captured)
            self.assertEqual(data.report['relation'], 'EXACT_RETAINED_DATA')
            self.assertFalse(data.report['historical_data_is_repository_source'])
            self.assertFalse(data.report['product_qualification_transferred'])

    def test_fifo_alias_and_hardlinked_inputs_cannot_be_captured(self):
        for kind in ('fifo', 'symlink', 'hardlink'):
            root, captured = self.stage()
            path = root / subject.CONTRACT
            saved = path.with_suffix('.kept')
            path.rename(saved)
            if kind == 'fifo':
                os.mkfifo(path)
            elif kind == 'symlink':
                path.symlink_to(saved)
            else:
                os.link(saved, path)
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                with subject.prepare(root, captured, expected_prior=PRIOR, expected_proof=PROOF_PRIOR, expected_tools=TOOLS_PRIOR):
                    self.fail('nonprivate input reached staging')


from tests.hia_current_caller_input_profile import retained_solver_setup
RetainedSolverContractDataTests.setUp = retained_solver_setup(globals())

from tests.test_hia_retained_additive_gate_data import RetainedAdditiveGateDataTests


if __name__ == '__main__':
    unittest.main()
