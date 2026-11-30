"""Exact source scopes for the original native-default/reference controls."""
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import unittest
from unittest.mock import patch

from tests import hia_native_distribution_source_fixture as fixture
from tests import test_hia_native_default_distribution as default
from tests import test_hia_reference_distribution as reference_test
from tools import hia_selfhost_program_reference as hosted


class DistributionSourceFixtureTests(unittest.TestCase):
    def setUp(self):
        self.run = subprocess.run
        self.environment = {k: v for k, v in os.environ.items() if k.startswith('HEPTA_HIA_')}
        self.private = []
        self.addCleanup(self._restored)

    def _restored(self):
        self.assertEqual(default.ROOT, fixture.ROOT)
        self.assertEqual(reference_test.ROOT, fixture.ROOT)
        self.assertIs(subprocess.run, self.run)
        self.assertIsNone(hosted._ACTIVE.get())
        self.assertEqual({k: v for k, v in os.environ.items() if k.startswith('HEPTA_HIA_')},
                         self.environment)
        self.assertTrue(all(not p.exists() for p in self.private))

    def _case(self, domain):
        row = fixture.DOMAINS[domain]
        module = default if domain == 'default-history' else reference_test
        return getattr(module, row['class'])(row['method'])

    def _invoke(self, domain='worker-reference'):
        case = self._case(domain)
        getattr(case, fixture.DOMAINS[domain]['method'])()
        return case

    def _physical(self, name):
        path = fixture.ROOT / name
        raw = path.read_bytes()
        mode = stat.S_IMODE(path.stat().st_mode)
        self.addCleanup(path.chmod, mode)
        self.addCleanup(path.write_bytes, raw)
        return path, raw, mode

    def _child(self, action=None):
        # Only source-custody refusal tests use this observer double.  The
        # original complete 19-method gate separately executes the real probe.
        def child(command, **options):
            owner = hosted._ACTIVE.get()
            self.assertEqual(owner.purpose, 'worker-manifest-source')
            self.assertEqual(owner.allowed, ())
            self.private.append(owner.private)
            self.assertEqual(command[:4], [os.sys.executable, '-I', '-S', '-c'])
            self.assertEqual(options['timeout'], 90)
            self.assertTrue(options['capture_output'])
            self.assertFalse(any(k.startswith('HEPTA_HIA_') for k in options['env']))
            self.assertEqual((owner.private / 'hepta/hia_program_native.py').read_bytes(),
                             (fixture.ROOT / hosted.REFERENCE).read_bytes())
            worker = owner.private / 'hepta/hia_agent_worker.py'
            self.assertEqual(command[-2:], [str(owner.private), sha256(worker.read_bytes()).hexdigest()])
            report = {'python_module': str(worker), 'python_module_sha256': command[-1],
                      'reference_entry': 'hepta.hia_agent_worker._reference_run',
                      'reference_entry_calls': 1, 'manifest': {'fixture_only': True}}
            if action is not None:
                action(owner)
            return subprocess.CompletedProcess(command, 0, json.dumps(report).encode(), b'')
        return child

    def test_backend_relation_keeps_the_whole_reviewed_predecessor(self):
        raw = (fixture.ROOT / fixture.BACKEND).read_bytes()
        prior = fixture.backend_predecessor(raw)
        self.assertEqual(fixture._pin(prior), fixture.BACKEND_PRIOR)
        replay = prior
        for before, after in fixture.BACKEND_RELATION:
            self.assertEqual(replay.count(before), 1)
            replay = replay.replace(before, after, 1)
        self.assertEqual(replay, raw)

    def test_backend_unknown_truncated_and_mixed_whole_sources_refuse(self):
        raw = (fixture.ROOT / fixture.BACKEND).read_bytes()
        for value in (raw[:-1], raw + b'\n', fixture.backend_predecessor(raw),
                      raw.replace(b'compiler_from_cold_report(report)', b'compiler_from_cold_report(other)', 1)):
            with self.subTest(size=len(value)), self.assertRaises(ValueError):
                fixture.backend_predecessor(value)

    def test_both_complete_original_test_sources_are_reversible(self):
        for domain, row in fixture.DOMAINS.items():
            raw = (fixture.ROOT / row['test']).read_bytes()
            original = fixture._original_test(raw, domain)
            self.assertEqual(fixture._pin(original), (row['bytes'], row['sha256']))
            with self.assertRaises(ValueError):
                fixture._original_test(raw + b'\n', domain)

    def test_original_history_method_executes_all_complete_relations(self):
        case = self._invoke('default-history')
        self.assertEqual(case._hia_distribution_source_scope['scope'],
                         'EXACT_NATIVE_DEFAULT_SOURCE_PREDECESSORS')
        self.assertFalse(case._hia_distribution_source_scope['historical_authority_changed'])

    def test_real_reference_probe_uses_complete_private_package(self):
        case = self._invoke()
        evidence = case._hia_distribution_source_scope
        self.assertEqual(evidence['scope'], 'EXPLICIT_HOSTED_WORKER_MANIFEST_SOURCE_TEST')
        self.assertEqual(evidence['child']['timeout'], 90)
        self.assertEqual(evidence['child']['returncode'], 0)
        self.assertEqual(evidence['permitted_operations'], [])
        self.assertEqual(evidence['source_fixture']['sha256'], hosted.REFERENCE_SHA256)
        self.assertFalse(evidence['current_public_native_route_replaced'])
        self.assertFalse(evidence['installed_native_qualified'])
        self.assertFalse(evidence['whole_native_stack_qualified'])

    def test_reference_child_exception_restores_globals_and_environment(self):
        def fail(owner):
            raise RuntimeError('actual reference child failed')
        with patch.object(subprocess, 'run', self._child(fail)):
            with self.assertRaisesRegex(RuntimeError, 'actual reference child failed'):
                self._invoke()

    def test_reference_selectors_are_isolated_and_restored(self):
        with patch.dict(os.environ, {'HEPTA_HIA_NATIVE_BUILD_MANIFEST': '/held'}):
            before = dict(os.environ)
            with patch.object(subprocess, 'run', self._child()):
                self._invoke()
            self.assertEqual(dict(os.environ), before)

    def test_unknown_coordinator_is_rejected_before_child(self):
        path, raw, _ = self._physical(hosted.REFERENCE)
        path.write_bytes(raw + b'\n')
        with patch.object(subprocess, 'run', side_effect=AssertionError('child entered')):
            with self.assertRaisesRegex(ValueError, 'complete fixed coordinator'):
                self._invoke()

    def test_private_coordinator_late_drift_refuses(self):
        def mutate(owner):
            path = owner.private / 'hepta/hia_program_native.py'
            path.chmod(0o600)
            path.write_bytes(path.read_bytes() + b'\n')
        with patch.object(subprocess, 'run', self._child(mutate)):
            with self.assertRaises(ValueError):
                self._invoke()

    def test_reference_late_root_and_selector_changes_are_restored(self):
        def mutate(owner):
            reference_test.ROOT = Path('/unknown-source-root')
            os.environ['HEPTA_HIA_UNKNOWN_MANIFEST'] = '/unexpected'
        with patch.object(subprocess, 'run', self._child(mutate)):
            with self.assertRaisesRegex(ValueError, 'environment changed'):
                self._invoke()

    def test_last_close_cannot_change_a_current_package_dependency(self):
        path, raw, _ = self._physical('hepta/hia_opcodes.py')
        def mutate(owner):
            original = owner.close
            def close():
                original()
                path.write_bytes(raw + b'\n')
            owner.close = close
        with patch.object(subprocess, 'run', self._child(mutate)):
            with self.assertRaisesRegex(ValueError, 'input changed after final cleanup'):
                self._invoke()

    def test_last_close_cannot_change_the_hosted_reader(self):
        path, raw, _ = self._physical(fixture.HOSTED_READER)
        def mutate(owner):
            original = owner.close
            def close():
                original()
                path.write_bytes(raw + b'\n')
            owner.close = close
        with patch.object(subprocess, 'run', self._child(mutate)):
            with self.assertRaisesRegex(ValueError, 'input changed after final cleanup'):
                self._invoke()

    def test_original_method_code_replacement_is_rejected(self):
        row = fixture.DOMAINS['worker-reference']
        original = getattr(getattr(reference_test, row['class']), row['method']).__wrapped__
        previous = original.__code__
        def unknown(self):
            raise AssertionError('unreviewed method entered')
        try:
            original.__code__ = unknown.__code__
            with self.assertRaisesRegex(ValueError, 'executed original method'):
                self._invoke()
        finally:
            original.__code__ = previous

    def test_history_callback_cannot_change_the_complete_current_backend(self):
        from tests import hia_reference_profile_history as history
        path, raw, _ = self._physical(fixture.BACKEND)
        original = history.restore
        calls = []
        def callback(*args, **kwargs):
            result = original(*args, **kwargs)
            calls.append(1)
            path.write_bytes(raw + b'\n')
            return result
        with patch.object(history, 'restore', callback):
            with self.assertRaisesRegex(ValueError, 'physical history source changed'):
                self._invoke('default-history')
        self.assertTrue(calls)

    def test_history_last_temporary_cleanup_cannot_change_an_early_source(self):
        path, raw, _ = self._physical(fixture.BACKEND)
        original = fixture.TemporaryDirectory.cleanup
        calls = []
        def cleanup(temporary):
            result = original(temporary)
            calls.append(1)
            path.write_bytes(raw + b'\n')
            return result
        with patch.object(fixture.TemporaryDirectory, 'cleanup', cleanup):
            with self.assertRaisesRegex(ValueError, 'history input changed after cleanup'):
                self._invoke('default-history')
        self.assertEqual(len(calls), 1)

    def test_history_exception_restores_the_original_source_root(self):
        from tests import hia_reference_profile_history as history
        with patch.object(history, 'restore', side_effect=RuntimeError('original history failed')):
            with self.assertRaisesRegex(RuntimeError, 'original history failed'):
                self._invoke('default-history')


    def test_reference_successors_reuse_both_complete_original_relations(self):
        from tests import hia_native_default_source_history as history
        for name, row in fixture.REFERENCE_SUCCESSORS.items():
            with self.subTest(path=name):
                raw = (fixture.ROOT / name).read_bytes()
                prior = fixture.reviewed_reference_successor(fixture.ROOT, name, raw)
                self.assertEqual(fixture._pin(prior), row['prior'])
                self.assertEqual(history.predecessor(fixture.ROOT, name, raw), prior)

    def test_reference_successors_reject_unknown_and_truncated_complete_sources(self):
        for name in fixture.REFERENCE_SUCCESSORS:
            raw = (fixture.ROOT / name).read_bytes()
            for bad in (raw[:-1], raw + b'\n'):
                with self.subTest(path=name, size=len(bad)), self.assertRaises(ValueError):
                    fixture.reviewed_reference_successor(fixture.ROOT, name, bad)
        with self.assertRaisesRegex(ValueError, 'unknown reference successor'):
            fixture.reviewed_reference_successor(fixture.ROOT, 'tests/unknown.py', b'x')

    def test_reference_successor_authorities_cannot_be_changed(self):
        authorities = (
            ('tests/test_hia_agent_installed_resources.py',
             'tests/fixtures/hia_installed_resource_successors_v2.json'),
            ('tests/test_hia_execution_budget_native.py',
             'tests/fixtures/hia_caller_view_source_history_v2.json'),
        )
        for name, authority in authorities:
            with self.subTest(path=name):
                path, raw, _ = self._physical(authority)
                try:
                    path.write_bytes(raw + b'\n')
                    with self.assertRaises(ValueError):
                        fixture.reviewed_reference_successor(fixture.ROOT, name,
                                                             (fixture.ROOT / name).read_bytes())
                finally:
                    path.write_bytes(raw)

    def test_reference_successor_last_callback_cannot_change_an_early_source(self):
        for name in fixture.REFERENCE_SUCCESSORS:
            with self.subTest(path=name):
                target, raw, _ = self._physical(name)
                calls = []
                def observe(path):
                    calls.append(path)
                    return path.read_bytes()
                fixture.reviewed_reference_successor(fixture.ROOT, name, raw, take=observe)
                count, mutations = len(calls), []
                calls.clear()
                def mutate(path):
                    value = observe(path)
                    if len(calls) == count:
                        target.write_bytes(raw + b'\n')
                        mutations.append(1)
                    return value
                try:
                    with self.assertRaises(ValueError):
                        fixture.reviewed_reference_successor(fixture.ROOT, name, raw, take=mutate)
                    self.assertEqual(mutations, [1])
                finally:
                    target.write_bytes(raw)

    def test_default_successor_outer_last_callback_has_physical_terminal_read(self):
        from tests import hia_native_default_source_history as history
        for name in fixture.REFERENCE_SUCCESSORS:
            with self.subTest(path=name):
                target, raw, _ = self._physical(name)
                calls = []
                def observe(path):
                    calls.append(path)
                    return path.read_bytes()
                history.predecessor(fixture.ROOT, name, raw, take=observe)
                count, mutations = len(calls), []
                calls.clear()
                def mutate(path):
                    value = observe(path)
                    if len(calls) == count:
                        target.write_bytes(raw + b'\n')
                        mutations.append(1)
                    return value
                try:
                    with self.assertRaisesRegex(ValueError, 'after its final callback'):
                        history.predecessor(fixture.ROOT, name, raw, take=mutate)
                    self.assertEqual(mutations, [1])
                finally:
                    target.write_bytes(raw)

    def test_reference_successor_wrong_physical_root_is_rejected(self):
        from tempfile import TemporaryDirectory
        for name in fixture.REFERENCE_SUCCESSORS:
            with self.subTest(path=name), TemporaryDirectory(prefix='hia-successor-wrong-root-') as tmp:
                with self.assertRaises((ValueError, FileNotFoundError)):
                    fixture.reviewed_reference_successor(Path(tmp), name,
                                                         (fixture.ROOT / name).read_bytes())


if __name__ == '__main__':
    unittest.main()
