"""Exact retained CLI-reader successor controls; original four-domain tests stay unchanged."""
from copy import deepcopy
import stat
import unittest

from tests import hia_retained_caller_source_fixture as subject
from tests import test_hia_retained_caller_source_fixture as controls
from tests.test_hia_retained_caller_source_fixture import changed
from tools import hia_frozen_component_sources as engine


class RetainedControlReaderSuccessorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        controls.RetainedCallerSourceFixtureTests.setUpClass()
        cls.original = controls.RetainedCallerSourceFixtureTests.original
        cls.authority = controls.RetainedCallerSourceFixtureTests.authority

    @classmethod
    def tearDownClass(cls):
        controls.RetainedCallerSourceFixtureTests.tearDownClass()

    def setUp(self):
        controls.RetainedCallerSourceFixtureTests.setUp(self)

    def fixture(self, domain='store-transaction', **kwargs):
        return subject.Fixture(self.root, domain, **kwargs)

    def test_complete_reader_inverse_and_forward_keep_both_fixed_endpoints(self):
        name = subject.RETAINED_CONTROL_READER
        relation = subject.RETAINED_CONTROL_READER_SUCCESSOR
        raw = (self.root / name).read_bytes()
        old_pin = {'bytes': 12459,
                   'sha256': '0258fec32ac5e53942eb6a4e1c8e98534a57363041822e4e97a7267ae20d3f8c'}
        new_pin = {'bytes': 15453,
                   'sha256': '7e27a64fcab4827a1d5c576721eb7d66e96b37fb3618dde061c9756a2cba7ae1'}
        self.assertEqual(subject._pin(raw), new_pin)
        prior = engine.history_inverse(raw, relation, old_pin)
        self.assertEqual(subject._pin(prior), old_pin)
        replay = prior
        for hunk in reversed(relation['hunks']):
            start = hunk['old_offset']
            old, new = bytes.fromhex(hunk['old_hex']), bytes.fromhex(hunk['new_hex'])
            self.assertEqual(replay[start:start + len(old)], old)
            replay = replay[:start] + new + replay[start + len(old):]
        self.assertEqual(replay, raw)
        for domain in ('artifact-terminal', 'store-transaction'):
            with self.subTest(domain=domain):
                held = self.fixture(domain)
                try:
                    report = held.report
                    self.assertEqual(report['physical_current'][name]['sha256'], new_pin['sha256'])
                    self.assertEqual(report['historical_data'][name]['sha256'], old_pin['sha256'])
                    self.assertEqual(report['current_source_successors']['complete_prior_sources'][name], old_pin)
                    self.assertEqual((held.stage / name).read_bytes(), prior)
                    held.verify()
                finally:
                    held.close()

    def test_actual_reader_bytes_modes_and_final_callback_remain_bound(self):
        path = self.root / subject.RETAINED_CONTROL_READER
        held = self.fixture()
        try:
            for mutation in ({'raw': path.read_bytes() + b'\n'},
                             {'mode': stat.S_IMODE(path.stat().st_mode) ^ stat.S_IXUSR}):
                with self.subTest(mutation=tuple(mutation)), changed(path, **mutation), self.assertRaises(ValueError):
                    held.verify()
        finally:
            held.close()
        armed = [False]
        trigger = [None]
        original = path.read_bytes()
        def take(selected):
            raw = selected.read_bytes()
            if armed[0] and selected == trigger[0]:
                path.write_bytes(original + b'callback drift')
            return raw
        held = self.fixture(take=take)
        trigger[0] = self.root / sorted(held.captured)[-1]
        self.assertNotEqual(trigger[0], path)
        try:
            armed[0] = True
            with self.assertRaises(ValueError):
                held.verify()
        finally:
            armed[0] = False
            path.write_bytes(original)
            held.close()
        with changed(path, path.read_bytes() + b'\n'), self.assertRaises(ValueError):
            self.fixture()

    def test_relation_mutation_and_old_current_mixed_group_are_refused(self):
        name = subject.RETAINED_CONTROL_READER
        relation = subject.RETAINED_CONTROL_READER_SUCCESSOR
        raw = (self.root / name).read_bytes()
        old_pin = {'bytes': relation['old_bytes'], 'sha256': relation['old_sha256']}
        for field in ('old_sha256', 'new_sha256'):
            bad = deepcopy(relation)
            bad[field] = '0' * 64
            with self.subTest(field=field), self.assertRaises(ValueError):
                engine.history_inverse(raw, bad, old_pin)
        bad = deepcopy(relation)
        bad['hunks'][0]['old_hex'] += '00'
        with self.assertRaises(ValueError):
            engine.history_inverse(raw, bad, old_pin)
        selected = self.authority['domains']['store-transaction']
        physical = {key: (self.root / key).read_bytes() for key in selected['current']}
        class Read:
            def __init__(self, values):
                self.values = values
            def read(self, key):
                return self.values.get(key, (self.root / key).read_bytes())
        state = Read(physical)
        state.root = self.root
        prior, review = subject._current_source_predecessors(state, selected, physical, engine)
        self.assertEqual({key: subject._pin(value) for key, value in prior.items()},
                         selected['current'])
        mixed = dict(prior)
        mixed[name] = raw
        state = Read(mixed)
        state.root = self.root
        with self.assertRaisesRegex(ValueError, 'complete current source differs: ' + name):
            subject._current_source_predecessors(state, selected, mixed, engine)
        # The formerly admitted current group with its old reader remains valid.
        with changed(self.root / name, prior[name]):
            held = self.fixture()
            try:
                held.verify()
                self.assertEqual(held.report['physical_current'][name]['sha256'], old_pin['sha256'])
            finally:
                held.close()


from tests.test_hia_retained_fixture_ndu_reader_source import RetainedFixtureNduReaderSourceTests
from tests.test_hia_retained_stdio_source import RetainedStdioSourceTests
from tests.test_hia_component_ndu_reader_source import ComponentNduReaderSourceTests


if __name__ == '__main__':
    unittest.main()
