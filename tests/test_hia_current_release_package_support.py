"""Negative controls for the separate current and retained package gate."""
from __future__ import annotations

from copy import deepcopy
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest

from tools import hia_release_package_support as support
from tools import qualify_hia_current_release_package_support as gate


class CurrentReleasePackageSupportTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='hia-current-package-controls-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def physical(self, name, raw, mode=0o644):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        path.chmod(mode)
        return path

    @staticmethod
    def result(ids):
        return {'tests': len(ids), 'ids': list(ids), 'passed': True,
                'failures': 0, 'errors': 0, 'skips': 0,
                'expected_failures': 0, 'unexpected_successes': 0,
                'bytecode_writes_disabled': True, 'pycache_prefix_still_empty': True}

    def legacy(self):
        eleven = ['retained.Package.test_%02d' % index for index in range(11)]
        twenty_seven = ['retained.Original.test_%02d' % index for index in range(27)]
        calls = [{'label': label, 'timeout_seconds': 120, 'status': 'completed',
                  'returncode': 0, 'expected_count': len(ids), 'result': self.result(ids)}
                 for label, ids in zip(('current-package-controls', 'original-package27'),
                                      (eleven, twenty_seven), strict=True)]
        report = {'schema': 'hepta.hia.release-package-support-qualification.v1',
                  'passed': True, 'qualifier_import_cache_still_empty': True,
                  'current_native_execution_claimed': False, 'whole_cold_qualified': False,
                  'whole_installation_qualified': False, 'calls': calls,
                  'historical_fixture': {'original_tests_passed': True,
                      'terminal_fixture_verified': True,
                      'actual_current_capture_rewritten': False,
                      'current_product_execution_qualified': False,
                      'complete_original_test_ids': list(twenty_seven)}}
        return report, eleven, twenty_seven

    def test_complete_retained_domain_is_fixed_and_keeps_original_qualifier(self):
        profile = (gate.ROOT / gate.OLD_PROFILE).read_bytes()
        reader = (gate.ROOT / gate.OLD_SUPPORT).read_bytes()
        rows = gate.retained_domain(profile, reader)
        self.assertEqual(len(rows), 5489)
        self.assertEqual(sum(row['bytes'] for row in rows.values()), 443214054)
        self.assertEqual(gate.pin(gate.wire(rows))['sha256'], gate.RETAINED_DOMAIN_SHA256)
        self.assertEqual(gate.pin((gate.ROOT / gate.OLD_QUALIFIER).read_bytes()),
                         gate.OLD_PINS[gate.OLD_QUALIFIER])
        self.assertEqual({key: rows[gate.OLD_QUALIFIER][key] for key in ('bytes', 'sha256')},
                         gate.OLD_PINS[gate.OLD_QUALIFIER])
        self.assertEqual(gate.OLD_COUNTS, (11, 12, 15))
        self.assertEqual((gate.WRAPPER_SECONDS, gate.CURRENT_CONTROL_SECONDS), (600, 120))

    def test_retained_authority_cannot_be_replaced_or_reformatted(self):
        profile = (gate.ROOT / gate.OLD_PROFILE).read_bytes()
        reader = (gate.ROOT / gate.OLD_SUPPORT).read_bytes()
        for before, helper in ((profile + b' ', reader),
                               (gate.wire(json.loads(profile)), reader),
                               (profile, reader + b'\n')):
            with self.subTest(profile_bytes=len(before), reader_bytes=len(helper)):
                with self.assertRaises(ValueError):
                    gate.retained_domain(before, helper)

    def test_historical_comparison_never_replaces_actual_physical_capture(self):
        name = 'tests/source.py'
        path = self.physical(name, b'actual current source\n')
        preceding = b'complete retained source\n'
        endpoint = {**gate.pin(preceding), 'mode': 0o644}
        capture = support.Inputs(self.root)
        restored, mode = gate.selected_historical_file(capture, name, endpoint, {name: preceding})
        self.assertEqual((restored, mode), (preceding, 0o644))
        self.assertEqual(capture.rows[name][0], b'actual current source\n')
        self.assertEqual(path.read_bytes(), b'actual current source\n')
        capture.verify()
        path.write_bytes(b'late changed current source\n')
        with self.assertRaises(ValueError):
            capture.verify()

    def test_unknown_complete_endpoint_and_mode_drift_are_refused(self):
        name = 'tests/source.py'
        path = self.physical(name, b'actual source\n')
        endpoint = {**gate.pin(b'fixed historical source\n'), 'mode': 0o644}
        for previous in ({}, {name: b'fixed historical source\n '}, {name: b''}):
            with self.subTest(previous=previous):
                with self.assertRaises(ValueError):
                    gate.selected_historical_file(support.Inputs(self.root), name, endpoint, previous)
        path.chmod(0o600)
        with self.assertRaises(ValueError):
            gate.selected_historical_file(support.Inputs(self.root), name, endpoint,
                                          {name: b'fixed historical source\n'})

    def test_equal_byte_inode_replacement_stays_a_terminal_failure(self):
        name = 'source.py'
        raw = b'complete unchanged bytes\n'
        path = self.physical(name, raw)
        capture = support.Inputs(self.root)
        gate.selected_historical_file(capture, name, {**gate.pin(raw), 'mode': 0o644}, {})
        replacement = self.physical('replacement.py', raw)
        os.replace(replacement, path)
        with self.assertRaises(ValueError):
            capture.verify()

    def test_declared_method_domain_cannot_drop_or_duplicate_a_method(self):
        source = b'class A:\n def test_one(self): pass\n def test_two(self): pass\n'
        self.assertEqual(gate.declared_ids('tests.example', source, 2),
                         ['tests.example.A.test_one', 'tests.example.A.test_two'])
        for changed in (source.replace(b'test_two', b'not_a_test'),
                        source.replace(b'test_two', b'test_one')):
            with self.assertRaises(ValueError):
                gate.declared_ids('tests.example', changed, 2)

    def test_incomplete_skipped_or_loosely_typed_current_results_are_refused(self):
        ids = ['current.A.test_one', 'current.A.test_two']
        correct = self.result(ids)
        gate.complete_result(correct, ids)
        changes = [{'tests': True}, {'tests': 1}, {'ids': [ids[0], ids[0]]},
                   {'skips': 1}, {'expected_failures': 1}, {'unexpected_successes': 1},
                   {'passed': 1}, {'failures': False}, {'errors': 0.0},
                   {'bytecode_writes_disabled': False}, {'pycache_prefix_still_empty': False}]
        for change in changes:
            with self.subTest(change=change), self.assertRaises(ValueError):
                gate.complete_result({**correct, **change}, ids)

    def test_original_counts_budgets_and_historical_scope_cannot_be_relaxed(self):
        correct, eleven, twenty_seven = self.legacy()
        gate.complete_legacy_report(correct, eleven, twenty_seven)
        mutations = []
        for key in ('current_native_execution_claimed', 'whole_cold_qualified',
                    'whole_installation_qualified'):
            changed = deepcopy(correct)
            changed[key] = True
            mutations.append(changed)
        for key, value in (('timeout_seconds', 121), ('timeout_seconds', 120.0),
                           ('status', 'started'), ('returncode', False), ('expected_count', 26)):
            changed = deepcopy(correct)
            changed['calls'][1][key] = value
            mutations.append(changed)
        for key, value in (('actual_current_capture_rewritten', True),
                           ('current_product_execution_qualified', True),
                           ('terminal_fixture_verified', False)):
            changed = deepcopy(correct)
            changed['historical_fixture'][key] = value
            mutations.append(changed)
        changed = deepcopy(correct)
        changed['calls'].pop()
        mutations.append(changed)
        changed = deepcopy(correct)
        changed['qualifier_import_cache_still_empty'] = False
        mutations.append(changed)
        for index, changed in enumerate(mutations):
            with self.subTest(index=index), self.assertRaises(ValueError):
                gate.complete_legacy_report(changed, eleven, twenty_seven)

    def test_original_raw_child_outputs_are_rechecked_against_parent_report(self):
        report, eleven, twenty_seven = self.legacy()
        for row in report['calls']:
            label = row['label']
            for suffix in ('stdout', 'stderr'):
                raw = (label + '.' + suffix + '\n').encode()
                row[suffix] = gate.pin(raw)
                self.physical(label + '.' + suffix, raw)
            self.physical(label + '.json', gate.wire(row['result']))
        gate.complete_legacy_report(report, eleven, twenty_seven)
        gate.verify_legacy_outputs(self.root, report)
        path = self.root / 'original-package27.stderr'
        original = path.read_bytes()
        path.write_bytes(original + b'changed')
        with self.assertRaises(ValueError):
            gate.verify_legacy_outputs(self.root, report)
        path.write_bytes(original)
        path = self.root / 'original-package27.json'
        changed = json.loads(path.read_bytes())
        changed['ids'] = changed['ids'][:-1]
        path.write_bytes(gate.wire(changed))
        with self.assertRaises(ValueError):
            gate.verify_legacy_outputs(self.root, report)

    def test_expired_wrapper_does_not_publish_success_or_launch_a_child(self):
        now = time.monotonic()
        report = {'passed': True}
        gate.publish_report(self.root, report, now - 2, now - 1)
        observed = json.loads((self.root / 'report.json').read_bytes())
        self.assertIs(observed['passed'], False)
        self.assertIs(observed['wrapper_deadline_exceeded'], True)
        marker = self.root / 'must-not-launch'
        row = {}
        with self.assertRaises(TimeoutError):
            gate.run_child([sys.executable, '-c', 'from pathlib import Path; Path(%r).touch()' % str(marker)],
                           cwd=self.root, env=dict(os.environ), output=self.root,
                           label='expired', deadline=now - 1, limit=120, row=row)
        self.assertFalse(marker.exists())
        self.assertEqual(row, {})

    def test_actual_child_failure_and_timeout_keep_complete_raw_logs(self):
        cases = [('failure', 'import sys; print("out",flush=True); print("err",file=sys.stderr,flush=True); sys.exit(7)', 3),
                 ('timeout', 'import sys,time; print("out",flush=True); print("err",file=sys.stderr,flush=True); time.sleep(4)', 0.5)]
        for label, code, limit in cases:
            row = {}
            with self.subTest(label=label), self.assertRaises(ValueError):
                gate.run_child([sys.executable, '-I', '-B', '-c', code], cwd=self.root,
                               env=dict(os.environ), output=self.root, label=label,
                               deadline=time.monotonic() + 10, limit=limit, row=row)
            for suffix, expected in (('stdout', b'out\n'), ('stderr', b'err\n')):
                raw = (self.root / (label + '.' + suffix)).read_bytes()
                self.assertEqual(raw, expected)
                self.assertEqual(row[suffix], gate.pin(raw))
            if label == 'failure':
                self.assertEqual(row['returncode'], 7)
            else:
                self.assertEqual(row['status'], 'timeout')
            self.assertIs(row['owner']['cleanup']['observed_echild'], True)
            self.assertIs(row['owner']['cleanup']['complete'], True)
            self.assertEqual(row['owner']['cleanup']['remaining_direct_children'], [])
            self.assertEqual(row['owner_receipt'], gate.pin((self.root / (label + '.owner.json')).read_bytes()))

    def test_real_setsid_descendant_is_reaped_after_leader_exit_or_timeout(self):
        for ending in ('exit', 'timeout'):
            with self.subTest(ending=ending):
                marker = self.root / (ending + '.child.json')
                code = '''import json,os,pathlib,time
marker=pathlib.Path(%r)
child=os.fork()
if child == 0:
 os.setsid()
 raw=pathlib.Path('/proc/self/stat').read_bytes()
 marker.write_text(json.dumps({'pid':os.getpid(),'start_ticks':int(raw[raw.rfind(b')')+2:].split()[19])}))
 time.sleep(30)
 os._exit(0)
while not marker.exists():time.sleep(0.001)
if %r == 'timeout':time.sleep(30)
''' % (str(marker), ending)
                row = {}
                with self.assertRaises(ValueError):
                    gate.run_child([sys.executable, '-I', '-B', '-c', code], cwd=self.root,
                                   env=dict(os.environ), output=self.root, label='setsid-' + ending,
                                   deadline=time.monotonic() + 10, limit=1, row=row)
                child = json.loads(marker.read_bytes())
                observed = row['owner']
                self.assertEqual(row['returncode'], 0 if ending == 'exit' else -9)
                self.assertIs(observed['cleanup']['complete'], True)
                self.assertIs(observed['cleanup']['observed_echild'], True)
                self.assertEqual(observed['cleanup']['remaining_direct_children'], [])
                self.assertTrue(any(event['kind'] == 'owned_child_sigkill'
                                    and event['pid'] == child['pid']
                                    and event['start_ticks'] == child['start_ticks']
                                    for event in observed['events']))
                self.assertTrue(any(event['kind'] == 'owned_child_reaped'
                                    and event['pid'] == child['pid'] and event['returncode'] == -9
                                    for event in observed['events']))
                stat_path = Path('/proc') / str(child['pid']) / 'stat'
                if stat_path.exists():
                    raw = stat_path.read_bytes()
                    self.assertNotEqual(int(raw[raw.rfind(b')') + 2:].split()[19]), child['start_ticks'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
