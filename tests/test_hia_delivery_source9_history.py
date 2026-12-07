"""Whole-group and late-read controls for the explicit original Delivery Source9."""
from copy import deepcopy
import ast
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_current_source_generation as current
from tools import hia_delivery_source9_history as subject

ROOT = Path(__file__).resolve().parents[1]


class DeliverySource9HistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, history = current.prepare(ROOT, project_reader=True)
        cls.frozen = (ROOT / subject.FIXTURE).read_bytes()
        cls.relation = subject.relation(cls.frozen)
        names = sorted(set(cls.relation['files']) | {subject.SELF, subject.FIXTURE, subject.ENGINE})
        cls.prior, _, _ = subject.prepare(history, names)
        current.verify_unchanged(history)
        cls.sources = dict(history.captures)
        # These original controls exercise the immutable 153-file endpoint.
        # Keep that fixture distinct from the current physical proof caller;
        # the added composition controls exercise the physical successor.
        caller = current.PROOF_CALLER_SOURCE
        expected = {key: cls.relation['files'][caller]['new'][key]
                    for key in ('bytes', 'sha256')}
        if current.pin(cls.sources[caller]) != expected:
            cls.sources[caller], _ = current.proof_caller_source_predecessor(
                history, cls.sources[caller])
        if current.pin(cls.sources[caller]) != expected:
            raise ValueError('original Delivery Source9 fixture has another complete caller')
        current.verify_unchanged(history)
        cls.modes = {name: row[1] for name, row in history._initial.items()}

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-delivery-source9-control-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / 'source'
        self.root.mkdir()
        for name, raw in self.sources.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(self.modes[name])
        self.names = sorted(self.sources)
        self.serial = 0

    def view(self, **options):
        self.serial += 1
        return current.original_source_view(
            self.root, self.root.parent / ('view-' + str(self.serial)), self.names,
            project_delivery_source9=True, **options)

    def group(self):
        # The original methods test the immutable 153-file relation endpoint.
        # Keep the staged current files and their actual captures separate.
        _, history = current.prepare(self.root, project_reader=True)
        sources, modes = subject.current_endpoints(history, self.names)
        current.verify_unchanged(history)
        return sources, modes

    def test_all_153_whole_sources_replay_both_directions_and_keep_all_original_controls(self):
        sources, modes = self.group()
        prior, value = subject.restore_group(sources, modes, self.frozen)
        self.assertEqual(prior, self.prior)
        self.assertEqual(len(prior), 153)
        self.assertEqual(sum('relation' in row for row in value['files'].values()), 49)
        for name, row in value['files'].items():
            self.assertEqual(subject.blob(prior[name]), row['old']['blob'], name)
            self.assertEqual(subject.blob(sources[name]), row['new']['blob'], name)
            if 'relation' in row:
                self.assertEqual(subject._independent_forward(prior[name], row['relation']), sources[name], name)
        for name in subject.CONTROL_PATHS:
            self.assertEqual(prior[name], sources[name])
        with self.view() as (view, record, history):
            for name, raw in self.sources.items():
                self.assertEqual(history.captures[name], raw, name)
                self.assertEqual((view / name).read_bytes(), self.prior.get(name, raw), name)
            self.assertEqual(len(record['materialized_projection_paths']), 49)
            self.assertFalse(record['delivery_source9_history']['current_product_execution_qualified'])
            self.assertFalse(record['terminal_reread_identical'])
        self.assertTrue(record['terminal_reread_identical'])
        self.assertEqual(record['complete_physical_sources'], record['actual_after'])

    def test_every_changed_or_unchanged_input_rejects_drift_omission_modes_and_mixed_old_bytes(self):
        sources, modes = self.group()
        for name in sources:
            for variant in ('bytes', 'missing', 'mode'):
                changed, changed_modes = dict(sources), dict(modes)
                if variant == 'bytes': changed[name] += b'\n'
                elif variant == 'missing': del changed[name]
                else: changed_modes[name] ^= 0o100
                with self.subTest(path=name, variant=variant), self.assertRaises(ValueError):
                    subject.restore_group(changed, changed_modes, self.frozen)
            if self.prior[name] != sources[name]:
                changed = dict(sources, **{name: self.prior[name]})
                with self.subTest(path=name, variant='old-in-current-group'), self.assertRaises(ValueError):
                    subject.restore_group(changed, modes, self.frozen)
        for changed in (dict(sources, foreign=b'x'), self.prior):
            with self.assertRaises(ValueError):
                subject.restore_group(changed, modes, self.frozen)
        one = next(iter(sources))
        with self.assertRaises(ValueError):
            subject.restore_group(dict(sources, **{one: bytearray(sources[one])}), modes, self.frozen)

    def test_fixed_authority_executing_reader_and_independent_forward_cannot_be_replaced(self):
        sources, modes = self.group()
        for raw in (self.frozen + b'\n', self.frozen[:-1], bytearray(self.frozen)):
            with self.assertRaises(ValueError):
                subject.restore_group(sources, modes, raw)
        with patch.object(subject, '_independent_forward', lambda raw, row: raw), self.assertRaises(ValueError):
            subject.restore_group(sources, modes, self.frozen)
        for name in (subject.SELF, subject.FIXTURE, subject.ENGINE):
            path = self.root / name
            try:
                path.write_bytes(self.sources[name] + b'\n')
                with self.subTest(path=name), self.assertRaises(ValueError):
                    with self.view(): pass
            finally:
                path.write_bytes(self.sources[name])

    def test_complete_physical_and_retained_bytes_modes_reviews_and_late_callback_close(self):
        for name in ('tests/test_hia_agent_native_tools.py', 'hepta/hia_agent_service.py'):
            path = self.root / name
            for kind in ('bytes', 'mode'):
                try:
                    with self.subTest(path=name, kind=kind), self.assertRaises(ValueError):
                        with self.view():
                            if kind == 'bytes': path.write_bytes(self.sources[name] + b'\n')
                            else: path.chmod(0o600)
                finally:
                    path.write_bytes(self.sources[name]); path.chmod(self.modes[name])
        for kind in ('view-bytes', 'view-mode', 'review', 'capture'):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                with self.view() as (view, record, held):
                    if kind == 'review': record['delivery_source9_history']['complete_source_count'] = 152
                    elif kind == 'capture': held.captures['hepta/hia_agent_service.py'] += b'\n'
                    elif kind == 'view-bytes': (view / subject.CONTROL_PATHS[0]).write_bytes(b'foreign')
                    else: (view / subject.CONTROL_PATHS[0]).chmod(0o600)
        real_verify = current.verify_unchanged
        armed = False
        target = subject.CONTROL_PATHS[0]
        def after_last_callback(held):
            real_verify(held)
            if armed: (self.root / target).write_bytes(self.sources[target] + b'\n')
        with patch.object(current, 'verify_unchanged', after_last_callback), self.assertRaises(ValueError):
            with self.view(): armed = True

    def test_explicit_nine_scope_cannot_mix_other_domains_or_omit_complete_inputs(self):
        for flag in ('project_registration', 'project_store_sources', 'project_qualifier_caller',
                     'project_caller_entries', 'project_artifact_inventory'):
            with self.subTest(flag=flag), self.assertRaises(ValueError):
                with self.view(**{flag: True}): pass
        names = self.names
        for changed in (names + [names[0]], [name for name in names if name != subject.FIXTURE],
                        [name for name in names if name != subject.CONTROL_PATHS[0]]):
            self.names = changed
            with self.assertRaises(ValueError):
                with self.view(): pass
        self.names = names
        with self.assertRaises(ValueError):
            with current.original_source_view(self.root, self.root.parent / 'bad-flag', names,
                                              project_delivery_source9=1): pass


class DeliverySource9CurrentCompositionTests(unittest.TestCase):
    """Actual current captures composed through the existing complete relations."""

    BASELINE_PATHS = (
        current.JOURNAL_TOOLCHAIN_SOURCE,
        current.PROOF_CALLER_SOURCE,
        current.DEADLINE_CALLER_SOURCE,
        'tools/qualify_hia_emission_callers.py',
        'tools/qualify_hia_native_build_admission_callers.py',
        'tools/qualify_hia_store_artifact_profile_callers.py',
    )

    @classmethod
    def setUpClass(cls):
        _, history = current.prepare(ROOT, project_reader=True)
        cls.frozen = (ROOT / subject.FIXTURE).read_bytes()
        cls.relation = subject.relation(cls.frozen)
        names = sorted(set(cls.relation['files']) | {subject.SELF, subject.FIXTURE, subject.ENGINE})
        cls.prior, _, cls.proof = subject.prepare(history, names)
        current.verify_unchanged(history)
        cls.sources = dict(history._initial)

    def stage(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-source9-current-')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name).resolve()
        for name, (raw, mode) in self.sources.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(mode)
        return root

    def admit(self, root):
        _, history = current.prepare(root, project_reader=True)
        result = subject.prepare(history, sorted(self.sources))
        current.verify_unchanged(history)
        return result, history

    def test_actual_current_group_reaches_the_unchanged_complete_153_endpoint(self):
        with patch.object(subject, 'restore_group', wraps=subject.restore_group) as original:
            (restored, value, proof), history = self.admit(ROOT)
        original.assert_called_once()
        selected, modes, frozen = original.call_args.args
        self.assertEqual(frozen, self.frozen)
        self.assertEqual(set(selected), set(value['files']))
        self.assertEqual(len(selected), 153)
        self.assertEqual(sum('relation' in row for row in value['files'].values()), 49)
        self.assertEqual(restored, self.prior)
        for name, row in value['files'].items():
            self.assertEqual(subject.pin(selected[name]),
                             {key: row['new'][key] for key in ('bytes', 'sha256')})
            self.assertEqual(subject.blob(selected[name]), row['new']['blob'])
            self.assertEqual(modes[name], 0o755 if row['new']['mode'] == '100755' else 0o644)
        for name in self.BASELINE_PATHS:
            self.assertEqual(history.captures[name], self.sources[name][0])
            self.assertNotEqual(selected[name], history.captures[name])
        self.assertIsNotNone(proof['additive_proof_caller_source_history'])
        self.assertTrue(all(row is not None for row in proof['baseline_endpoint_preparations'].values()))
        gates = proof['baseline_endpoint_preparations']['complete_additive_caller_gate_group']
        self.assertEqual(len(gates['complete_physical_sources']), 13)
        self.assertFalse(proof['physical_capture_rewritten'])
        self.assertFalse(proof['current_product_execution_qualified'])
        self.assertFalse(proof['whole_native_stack_qualified'])

    def test_each_actual_baseline_member_and_original_reader_is_required(self):
        root = self.stage()
        names = (*self.BASELINE_PATHS, current.PROOF_CALLER_HISTORY,
                 current.DEADLINE_CALLER_HISTORY, current.ADDITIVE_GATE_HISTORY)
        for name in names:
            path = root / name
            raw, mode = self.sources[name]
            for change in ('missing', 'bytes'):
                try:
                    if change == 'missing':
                        path.unlink()
                    else:
                        path.write_bytes(raw + b'\n')
                    with self.subTest(path=name, change=change), self.assertRaises((ValueError, OSError)):
                        self.admit(root)
                finally:
                    path.write_bytes(raw)
                    path.chmod(mode)

    def test_all_thirteen_caller_gates_are_admitted_before_selected_predecessors(self):
        from tools import hia_additive_caller_gate_history as gates
        root = self.stage()
        name = next(name for name in gates.SOURCES if name not in self.relation['files'])
        path = root / name
        raw, mode = self.sources[name]
        frozen = (root / gates.FIXTURE).read_bytes()
        relation = __import__('json').loads(frozen)
        prior = gates._splice(raw, relation['files'][name]['splices'], reverse=True)
        self.assertNotEqual(prior, raw)
        for replacement in (None, raw + b'\n', prior):
            try:
                if replacement is None:
                    path.unlink()
                else:
                    path.write_bytes(replacement)
                with self.subTest(missing=replacement is None), self.assertRaises((ValueError, OSError)):
                    self.admit(root)
            finally:
                path.write_bytes(raw)
                path.chmod(mode)
        self.admit(root)

    def test_existing_complete_readers_cannot_be_bypassed(self):
        for name in ('journal_toolchain_source_predecessor', 'proof_caller_source_predecessor',
                     '_retained_deadline_caller_source', 'additive_caller_gate_predecessors'):
            with self.subTest(reader=name), patch.object(current, name, side_effect=ValueError('fixed predecessor refused')):
                with self.assertRaisesRegex(ValueError, 'fixed predecessor refused'):
                    self.admit(ROOT)

    def test_all_current_bytes_modes_and_new_review_fields_remain_terminal_inputs(self):
        root = self.stage()
        for name in self.BASELINE_PATHS:
            path = root / name
            raw, mode = self.sources[name]
            for change in ('bytes', 'mode'):
                _, history = self.admit(root)
                try:
                    if change == 'bytes':
                        path.write_bytes(raw + b'\n')
                    else:
                        path.chmod(mode ^ 0o100)
                    with self.subTest(path=name, change=change), self.assertRaises(ValueError):
                        current.verify_unchanged(history)
                finally:
                    path.write_bytes(raw)
                    path.chmod(mode)
        with tempfile.TemporaryDirectory(prefix='hia-source9-review-') as directory:
            with self.assertRaisesRegex(ValueError, 'source review changed'):
                with subject.original_source_view(root, Path(directory) / 'view', sorted(self.sources)) as (_, record, _):
                    row = record['delivery_source9_history']['baseline_endpoint_preparations']
                    row['complete_additive_caller_gate_group']['current_product_execution_qualified'] = True

    def test_original_complete_algorithms_and_all_five_control_methods_are_unchanged(self):
        def definitions(raw, class_name=None):
            tree, lines = ast.parse(raw), raw.splitlines(keepends=True)
            body = (tree.body if class_name is None else next(
                node.body for node in tree.body if isinstance(node, ast.ClassDef) and node.name == class_name))
            return {node.name: b''.join(lines[node.lineno - 1:node.end_lineno])
                    for node in body if isinstance(node, ast.FunctionDef)}
        algorithms = {
            'relation': (2661, '574fc6df5ec1881029018c97b346fd26427fe18048ccdc7ef7abd1976871d237'),
            '_independent_forward': (445, 'db6f66dacbbf6d74cd0914512a1677304fb3a57a4c452afccddeea29253ca87a'),
            'restore_group': (1523, '49bbb8ced894848a530854cb94ad7925a7d412bd30f38d86d3a4ebccbd63cb6e'),
        }
        methods = {
            'test_all_153_whole_sources_replay_both_directions_and_keep_all_original_controls':
                (1507, '1738eded1e4669ba1363fe42a17b8ef8f3ffc71b47b16ca5351100b1a6b344bf'),
            'test_every_changed_or_unchanged_input_rejects_drift_omission_modes_and_mixed_old_bytes':
                (1301, 'd9b82b4d5f7178cc4a9487e0c91f563bf8965feda52f534348489eb7dffaf2a6'),
            'test_fixed_authority_executing_reader_and_independent_forward_cannot_be_replaced':
                (878, 'fcb1db693e6b1f3be060f6bddb4dbb7c542425f87d27a1046e640a916926b7c3'),
            'test_complete_physical_and_retained_bytes_modes_reviews_and_late_callback_close':
                (1677, '8de3cc031af42608ba6051dbdc2c5ce52ec7fe2ecda1da4e2779511c8df1e06f'),
            'test_explicit_nine_scope_cannot_mix_other_domains_or_omit_complete_inputs':
                (968, 'f23eec4f1f0ad6054c0dc4aa66409d1c21f828044df21c46402a93452d0cbea2'),
        }
        for path, class_name, expected in (
                (subject.SELF, None, algorithms),
                ('tests/test_hia_delivery_source9_history.py', 'DeliverySource9HistoryTests', methods)):
            actual = definitions((ROOT / path).read_bytes(), class_name)
            for name, wanted in expected.items():
                self.assertEqual((len(actual[name]), sha256(actual[name]).hexdigest()), wanted)


if __name__ == '__main__':
    unittest.main()
