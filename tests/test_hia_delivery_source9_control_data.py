"""Current-source and negative controls for the Source9 comparison fixture."""
import gc
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests import hia_delivery_source9_control_data as subject
from tools import hia_current_source_generation as current
from tools import hia_delivery_source9_history as delivery
from tools import hia_merge_source_history as merged

ROOT = Path(__file__).resolve().parents[1]


class DeliverySource9ControlDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with subject.fixture_data(ROOT) as data:
            cls.data = data
            cls.canonical_sources = {name: (data['canonical_root'] / name).read_bytes()
                                     for name in subject.D_SUCCESSORS}
        # Current source capture callbacks retain their own history in a cycle.
        # Only immutable comparison bytes are needed by the following controls.
        gc.collect()

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-source9-current-control-')
        self.addCleanup(gc.collect)
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / 'actual-source'
        self.root.mkdir()
        for name, raw in self.data['actual_sources'].items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(self.data['actual_modes'][name])

    def test_actual_current_captures_remain_distinct_from_both_historical_data_groups(self):
        data = self.data
        self.assertEqual(data['actual_sources'][current.SERVICE],
                         (ROOT / current.SERVICE).read_bytes())
        self.assertEqual(delivery.pin(data['retained_d_sources'][current.SERVICE]),
                         current.CURRENT[current.SERVICE])
        self.assertEqual(len(data['retained_d_sources']), 153)
        self.assertEqual(set(data['retained_d_sources']), set(data['relation']['files']))
        self.assertEqual({name for name in data['retained_d_sources']
                          if data['retained_d_sources'][name] != data['sources'][name]},
                         set(subject.D_SUCCESSORS))
        self.assertEqual(len(subject.D_SUCCESSORS), 6)
        for name, row in subject.D_SUCCESSORS.items():
            self.assertEqual(delivery.blob(data['retained_d_sources'][name]), row['blob'])
            self.assertEqual(self.canonical_sources[name], data['sources'][name])
        original = data['review']['original_source9_reader']
        self.assertEqual(len(original['materialized_projection_paths']), 49)
        self.assertTrue(original['terminal_reread_identical'])
        self.assertEqual(original['delivery_source9_history']['original_method_count'], 9)
        for flag in ('original_complete_test_methods_modified',
                     'original_fixed_authorities_modified', 'physical_capture_rewritten',
                     'historical_data_is_current_source', 'current_product_execution_qualified',
                     'whole_native_stack_qualified'):
            self.assertIs(data['review'][flag], False)
        self.assertIs(data['review']['terminal_reread_identical'], True)
        if delivery.pin(data['actual_sources'][current.SERVICE]) == merged.CURRENT_SERVICE:
            self.assertNotEqual(data['actual_sources'][current.SERVICE],
                                data['retained_d_sources'][current.SERVICE])
            self.assertNotEqual(data['actual_sources'][current.DEADLINE_CALLER_SOURCE],
                                data['retained_d_sources'][current.DEADLINE_CALLER_SOURCE])

    def test_complete_d_tuple_rejects_every_drift_omission_mode_and_mixed_older_endpoint(self):
        sources, modes, frozen = (self.data['retained_d_sources'],
                                 self.data['retained_d_modes'], self.data['frozen'])
        self.assertEqual(subject.admit_complete_d_group(sources, modes, frozen),
                         self.data['relation'])
        for name in sources:
            for kind in ('bytes', 'missing', 'mode'):
                changed, changed_modes = dict(sources), dict(modes)
                if kind == 'bytes': changed[name] += b'\n'
                elif kind == 'missing': del changed[name]
                else: changed_modes[name] ^= 0o100
                with self.subTest(path=name, kind=kind), self.assertRaises(ValueError):
                    subject.admit_complete_d_group(changed, changed_modes, frozen)
        for name in subject.D_SUCCESSORS:
            changed = dict(sources, **{name: self.data['sources'][name]})
            with self.subTest(path=name, kind='old-in-D'), self.assertRaises(ValueError):
                subject.admit_complete_d_group(changed, modes, frozen)
        name = next(iter(sources))
        for changed in (dict(sources, foreign=b'x'),
                        dict(sources, **{name: bytearray(sources[name])}),
                        {n: self.data['sources'][n] for n in sources}):
            with self.assertRaises(ValueError):
                subject.admit_complete_d_group(changed, modes, frozen)
        with patch.dict(subject.D_SUCCESSORS, {name: {'bytes': 0}}), self.assertRaises(ValueError):
            subject.admit_complete_d_group(sources, modes, frozen)

    def test_unknown_physical_helpers_authorities_and_current_sources_are_refused(self):
        for name in (subject.SELF, delivery.SELF, delivery.FIXTURE, delivery.ENGINE,
                     current.SERVICE, current.JOURNAL_TOOLCHAIN_SOURCE,
                     current.PROOF_CALLER_HISTORY, current.DEADLINE_CALLER_HISTORY,
                     current.ADDITIVE_GATE_HISTORY):
            path = self.root / name
            raw = path.read_bytes()
            try:
                path.write_bytes(raw + b'\n')
                with self.subTest(path=name), self.assertRaises(ValueError):
                    with subject.fixture_data(self.root):
                        self.fail('an unknown physical source was admitted')
            finally:
                path.write_bytes(raw)
                gc.collect()

    def test_published_maps_bindings_reviews_and_separate_fixture_cannot_be_rewritten(self):
        for kind in ('actual-map', 'D-map', 'comparison-map', 'result-binding',
                     'review', 'canonical-bytes', 'canonical-mode', 'canonical-extra'):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                with subject.fixture_data(self.root) as data:
                    name = current.JOURNAL_TOOLCHAIN_SOURCE
                    if kind == 'actual-map': data['actual_sources'][name] += b'\n'
                    elif kind == 'D-map': data['retained_d_sources'][name] += b'\n'
                    elif kind == 'comparison-map': data['sources'][name] += b'\n'
                    elif kind == 'result-binding': data['sources'] = dict(data['sources'])
                    elif kind == 'review': data['review']['current_product_execution_qualified'] = True
                    elif kind == 'canonical-bytes': (data['canonical_root'] / name).write_bytes(b'foreign')
                    elif kind == 'canonical-mode': (data['canonical_root'] / name).chmod(0o600)
                    else: (data['canonical_root'] / 'undeclared').write_bytes(b'foreign')
            self.assertIs(data['review']['terminal_reread_identical'], False)
            gc.collect()

    def test_physical_changes_after_yield_and_after_the_last_outer_callback_are_refused(self):
        target = self.root / current.JOURNAL_TOOLCHAIN_SOURCE
        raw, mode = target.read_bytes(), target.stat().st_mode & 0o777
        for kind in ('bytes', 'mode'):
            try:
                with self.subTest(kind=kind), self.assertRaises(ValueError):
                    with subject.fixture_data(self.root) as data:
                        if kind == 'bytes': target.write_bytes(raw + b'\n')
                        else: target.chmod(0o600)
                self.assertIs(data['review']['terminal_reread_identical'], False)
            finally:
                target.write_bytes(raw); target.chmod(mode)
                gc.collect()
        reader = (merged if delivery.pin(self.data['actual_sources'][current.SERVICE])
                  == merged.CURRENT_SERVICE else current)
        original_verify = reader.verify_unchanged
        armed = False
        def after_last_callback(held):
            original_verify(held)
            if armed and held.root == self.root:
                target.write_bytes(raw + b'\n')
        try:
            with patch.object(reader, 'verify_unchanged', after_last_callback), self.assertRaises(ValueError):
                with subject.fixture_data(self.root) as data:
                    armed = True
            self.assertIs(data['review']['terminal_reread_identical'], False)
        finally:
            target.write_bytes(raw); target.chmod(mode)
            gc.collect()

    def test_the_original_public_source9_reader_remains_required(self):
        def refuse(*args, **kwargs):
            raise ValueError('original public Source9 reader negative control')
        with patch.object(current, 'original_source_view', refuse), self.assertRaisesRegex(
                ValueError, 'original public Source9 reader negative control'):
            with subject.fixture_data(self.root):
                self.fail('the original Source9 data reader was bypassed')


if __name__ == '__main__':
    unittest.main()
