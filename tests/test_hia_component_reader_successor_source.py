"""Separate controls for the complete resource-reader successor comparison."""
from contextlib import contextmanager
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests import hia_component_authoring_history as component
from tests import hia_installed_resource_history as history
from tools import hia_component_reader_source as subject

ROOT = Path(__file__).resolve().parents[1]


class ComponentReaderSuccessorSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.current = (ROOT / subject.COMPONENT).read_bytes()
        cls.original, cls.admission = subject.prepare(ROOT, cls.current)
        cls.files = dict(cls.admission.captured)
        cls.retained = {
            name: history._reverse(cls.files[name][0], record)
            for name, record in subject._SOURCE_SUCCESSORS.items()}

    @classmethod
    def tearDownClass(cls):
        subject.verify_unchanged(cls.admission)

    def stage(self):
        owner = tempfile.TemporaryDirectory(prefix='hia-component-successor-source-')
        self.addCleanup(owner.cleanup)
        root = Path(owner.name)
        for name, (raw, mode) in self.files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(mode)
        return root

    @contextmanager
    def rollback(self, root, name):
        path = root / name
        raw, mode = self.files[name]
        path.write_bytes(self.retained[name])
        try:
            yield
        finally:
            path.write_bytes(raw)
            path.chmod(mode)

    def test_complete_retained_group_is_data_and_agrees_with_the_live_predecessor(self):
        real = history.component_authoring_predecessor
        with patch.object(history, 'component_authoring_predecessor', wraps=real) as live:
            with patch('builtins.exec', side_effect=AssertionError('recovered Python was executed')):
                with patch('builtins.eval', side_effect=AssertionError('recovered Python was evaluated')):
                    original, admission = subject.prepare(ROOT, self.current)
        live.assert_called_once()
        self.assertEqual(live.call_args.args, (subject.COMPONENT, self.current))
        self.assertEqual(original, self.original)
        self.assertEqual(set(admission.captured), {
            subject.COMPONENT, subject.HISTORY, subject.FIXTURE, subject.SOURCE})
        self.assertEqual({name: subject.pin(raw) for name, raw in self.retained.items()},
                         subject._RETAINED_INPUTS)
        fixed = json.loads(self.retained[subject.FIXTURE])
        self.assertEqual(history._reverse(self.retained[subject.COMPONENT], fixed['relation']), original)
        self.assertEqual(subject._RETAINED_INPUTS[subject.COMPONENT]['bytes'], 8720)
        self.assertEqual(subject.pin(original), subject.ORIGINAL)
        self.assertFalse(admission.review['historical_bytes_executed'])
        self.assertFalse(admission.review['native_distribution_qualified'])
        subject.verify_unchanged(admission)

    def test_exact_previous_component_and_each_partial_previous_authority_are_rejected(self):
        reads = []
        def forbidden(path):
            reads.append(path)
            raise AssertionError('old extension borrowed the new authority')
        with self.assertRaises(ValueError):
            subject.prepare(ROOT, self.retained[subject.COMPONENT], take=forbidden)
        self.assertEqual(reads, [])
        root = self.stage()
        for name in subject._RETAINED_INPUTS:
            with self.subTest(path=name), self.rollback(root, name):
                with self.assertRaises(ValueError):
                    subject.prepare(root, self.current)
        subject.prepare(root, self.current)

    def test_inline_relations_require_the_complete_exact_current_and_retained_group(self):
        changes = []
        for name in subject._SOURCE_SUCCESSORS:
            row = copy.deepcopy(subject._SOURCE_SUCCESSORS)
            del row[name]
            changes.append(('missing-' + name, row))
            for key in ('original', 'current'):
                row = copy.deepcopy(subject._SOURCE_SUCCESSORS)
                row[name][key]['sha256'] = '0' * 64
                changes.append((key + '-' + name, row))
            row = copy.deepcopy(subject._SOURCE_SUCCESSORS)
            row[name]['splices'].pop()
            changes.append(('partial-' + name, row))
        row = copy.deepcopy(subject._SOURCE_SUCCESSORS)
        row['unreviewed.py'] = copy.deepcopy(next(iter(row.values())))
        changes.append(('extra', row))
        for label, changed in changes:
            with self.subTest(change=label), patch.object(subject, '_SOURCE_SUCCESSORS', changed):
                with self.assertRaises(ValueError):
                    subject.prepare(ROOT, self.current)

    def test_each_recovered_authority_and_final_old_fixture_result_is_independently_pinned(self):
        real = history._reverse
        fixed = json.loads(self.retained[subject.FIXTURE])
        targets = list(subject._SOURCE_SUCCESSORS.items()) + [('old-fixture', fixed['relation'])]
        for name, selected in targets:
            reached = []
            def wrong(data, record):
                result = real(data, record)
                if record == selected:
                    reached.append(True)
                    return result + b'\n'
                return result
            with self.subTest(path=name), patch.object(history, '_reverse', wrong):
                with self.assertRaisesRegex(ValueError, 'retained'):
                    subject.prepare(ROOT, self.current)
            self.assertEqual(reached, [True])


if __name__ == '__main__':
    unittest.main()
