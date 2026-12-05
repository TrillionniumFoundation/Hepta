"""Whole-source and full-inventory controls; no native execution qualification."""
import ast
import builtins
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_agent_deadline_source_history as deadline
from tools import qualify_hia_service_bootstrap_callers as producer
from tools import read_hia_service_bootstrap as reader
from tools.run_hia_unittest_gate import load_declared_suite

ROOT = Path(__file__).resolve().parents[1]


class ServiceBootstrapCurrentCallerTests(unittest.TestCase):
    def admitted(self, name='ordinary'):
        scope, proof = producer.admit_original_scope(ROOT, name)
        inventory = producer.current_caller_inventory(scope, proof)
        ids = inventory['complete_ordered_ids']
        digests = {path: pin['sha256'] for path, pin in proof['captured_files'].items()}
        inner = {'caller_source_admission': proof, 'source_before': digests,
                 'source_after': dict(digests), 'current_caller_inventory': inventory,
                 'planned': list(ids), 'started': list(ids), 'stopped': list(ids),
                 'tests_run': len(ids)}
        return scope, proof, inner

    def test_exact_deadline_addition_preserves_all_preexisting_bytes_and_methods(self):
        physical = (ROOT / deadline.CALLER).read_bytes()
        prior, review = deadline.predecessor(physical)
        self.assertEqual(len(physical), 58298)
        self.assertEqual(sha256(physical).hexdigest(),
                         '807ec3a9c8c46e482e94efa401734811f00a5d401e958207833053e61e2034d3')
        self.assertEqual(len(prior), 47052)
        self.assertEqual(sha256(prior).hexdigest(),
                         '9af14ac9dc15cafcd60be2c4e8690fafa778b41bc66c73379e9490ac67376fc2')
        pre_fixture, fixture_review = deadline.fixture_predecessor(physical)
        self.assertEqual(deadline.pin(pre_fixture), deadline.PRE_FIXTURE)
        self.assertTrue(fixture_review["complete_inverse_and_forward_replay_verified"])
        self.assertTrue(fixture_review["original_created_ns_and_wall_window_assertions_retained"])
        self.assertFalse(review["all_preexisting_source_bytes_retained"])
        self.assertTrue(review["all_preexisting_bytes_retained_after_exact_fixture_inverse"])
        old, current = ast.parse(prior), ast.parse(pre_fixture)
        added = [node for node in current.body
                 if isinstance(node, ast.ClassDef) and node.name == 'AgentRunnerDeadlineTests']
        self.assertEqual(len(added), 1)
        current.body.remove(added[0])
        self.assertEqual(ast.dump(current), ast.dump(old))
        methods = sorted(node.name for node in added[0].body
                         if isinstance(node, ast.FunctionDef) and node.name.startswith('test'))
        self.assertEqual(methods, list(deadline.ADDED_METHODS))
        self.assertEqual(len(methods), 7)
        self.assertEqual(review['additional_test_bytes'], 10182)
        self.assertFalse(review['physical_capture_rewritten'])
        self.assertFalse(review['current_product_execution_qualified'])
        for offset in (0, deadline.INSERT_OFFSET, len(physical) - 1):
            changed = bytearray(physical)
            changed[offset] ^= 1
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                deadline.predecessor(bytes(changed))
        for other in (prior, physical + b'\n', bytearray(physical)):
            with self.subTest(kind=type(other).__name__, size=len(other)), self.assertRaises(ValueError):
                deadline.predecessor(other)

    def test_full_runtime_loader_retains_original_ids_and_all_nine_additions(self):
        for name, original_count, complete_count in (
                ('ordinary', 112, 121), ('journal', 21, 21), ('context', 15, 15)):
            with self.subTest(scope=name):
                scope, proof, inner = self.admitted(name)
                suite, actual = load_declared_suite(scope['modules'])
                self.assertEqual(suite.countTestCases(), complete_count)
                self.assertEqual(list(actual), inner['planned'])
                self.assertEqual(len(scope['ordered_ids']), original_count)
                self.assertEqual([item for item in actual if item in scope['ordered_ids']],
                                 scope['ordered_ids'])
                self.assertEqual(len(inner['current_caller_inventory']['additional_ordered_ids']),
                                 complete_count - original_count)
                self.assertEqual(scope['outer_seconds'], 1800)
                original_import = builtins.__import__
                def independent(module, globals=None, locals=None, fromlist=(), level=0):
                    if (module == 'tools.qualify_hia_service_bootstrap_callers'
                            or module == 'tools' and 'qualify_hia_service_bootstrap_callers' in fromlist):
                        raise AssertionError('independent caller reader imported its producer')
                    return original_import(module, globals, locals, fromlist, level)
                captures = []
                with patch.object(builtins, '__import__', independent):
                    admitted = reader._read_caller_source_admission(name, scope, inner, captures)
                    self.assertEqual(reader._read_current_caller_inventory(scope, admitted, inner),
                                     list(actual))
                reader.unchanged(captures)

    def test_reader_rejects_resigned_missing_extra_reordered_or_duplicate_methods(self):
        scope, proof, pristine = self.admitted()
        for kind in ('only-original', 'remove-original', 'remove-addition', 'add-unreviewed',
                     'reverse', 'duplicate', 'missing-inventory', 'claim-filtered', 'raise-budget'):
            changed = deepcopy(pristine)
            ids = list(changed['planned'])
            additions = changed['current_caller_inventory']['additional_ordered_ids']
            if kind == 'only-original':
                ids = list(scope['ordered_ids'])
                changed['current_caller_inventory']['additional_ordered_ids'] = []
            elif kind == 'remove-original':
                ids.remove(scope['ordered_ids'][0])
            elif kind == 'remove-addition':
                ids.remove(additions[0])
                additions.pop(0)
            elif kind == 'add-unreviewed':
                ids.append('tests.test_hia_agent_native_tools.AgentRunnerDeadlineTests.test_unreviewed')
                additions.append(ids[-1])
            elif kind == 'reverse':
                ids.reverse()
            elif kind == 'duplicate':
                ids.append(ids[0])
            elif kind == 'missing-inventory':
                del changed['current_caller_inventory']
            elif kind == 'claim-filtered':
                changed['current_caller_inventory']['all_current_methods_unfiltered'] = False
            else:
                changed['current_caller_inventory']['original_outer_seconds'] = 1801
            for field in ('planned', 'started', 'stopped'):
                changed[field] = list(ids)
            changed['tests_run'] = len(ids)
            if 'current_caller_inventory' in changed:
                changed['current_caller_inventory']['complete_ordered_ids'] = list(ids)
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                reader._read_current_caller_inventory(scope, proof, changed)
        for field in ('planned', 'started', 'stopped', 'tests_run'):
            changed = deepcopy(pristine)
            changed[field] = 120 if field == 'tests_run' else changed[field][:-1]
            with self.subTest(field=field), self.assertRaises(ValueError):
                reader._read_current_caller_inventory(scope, proof, changed)

    def test_new_relation_is_captured_and_late_or_resigned_changes_are_rejected(self):
        scope, proof, pristine = self.admitted()
        self.assertEqual(proof['captured_files'][deadline.SELF], producer._DEADLINE_HISTORY_PIN)
        self.assertEqual(producer._DEADLINE_HISTORY_PIN, reader._DEADLINE_HISTORY_PIN)
        with tempfile.TemporaryDirectory() as directory:
            stage = Path(directory).resolve()
            for name in proof['captured_files']:
                target = stage / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / name).read_bytes())
            with patch.object(reader, 'ROOT', stage):
                captures = []
                reader._read_caller_source_admission('ordinary', scope, pristine, captures)
                for name in (deadline.CALLER, deadline.SELF):
                    target = stage / name
                    raw = target.read_bytes()
                    target.write_bytes(raw + b'\n')
                    forged = deepcopy(pristine)
                    identity = {'bytes': len(raw) + 1, 'sha256': sha256(raw + b'\n').hexdigest()}
                    forged['caller_source_admission']['captured_files'][name] = identity
                    for field in ('source_before', 'source_after'):
                        forged[field][name] = identity['sha256']
                    try:
                        with self.subTest(path=name):
                            with self.assertRaises(ValueError):
                                producer.admit_original_scope(stage, 'ordinary')
                            with self.assertRaises(ValueError):
                                reader._read_caller_source_admission('ordinary', scope, forged, [])
                            with self.assertRaises(ValueError):
                                reader.unchanged(captures)
                    finally:
                        target.write_bytes(raw)
                target = stage / deadline.SELF
                real_read, calls = Path.read_bytes, []
                def changed_on_reread(path):
                    raw = real_read(path)
                    if path == target:
                        calls.append(path)
                        if len(calls) > 1:
                            return raw + b'\n'
                    return raw
                with patch.object(Path, 'read_bytes', changed_on_reread):
                    with self.assertRaises(ValueError):
                        producer.admit_original_scope(stage, 'ordinary')
                self.assertGreaterEqual(len(calls), 2)

    def test_new_history_and_controls_are_in_whole_source_capture(self):
        from tools.hia_selfhost_contract import SOURCE_FILES
        for name in (deadline.SELF, 'tests/test_hia_service_bootstrap_current_callers.py'):
            self.assertEqual(SOURCE_FILES.count(name), 1)


if __name__ == '__main__':
    unittest.main()
