"""Source controls requiring the new actual NDU construction observation.

These controls do not execute a native constructor or install a Worker.
"""
from __future__ import annotations

import ast
from contextlib import redirect_stdout
from hashlib import sha256
import io
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import hia_current_base_ndu_profile as current
from tools import hia_current_composition_ndu_profile as retained
from tools import generate_hia_ndu_package_members as original

ROOT = Path(__file__).resolve().parents[1]


class CurrentBaseNduProfileSourceTests(unittest.TestCase):
    def read(self, name):
        return (ROOT / name).read_bytes()

    def test_actual_new_observation_and_complete_original_inventory(self):
        captured = current.Capture(ROOT)
        try:
            report, rank = current.checked_observation(captured)
            self.assertEqual(report['source_head'], current.OBSERVED_HEAD)
            self.assertEqual(report['source_base'], current.OBSERVED_SOURCE_BASE)
            self.assertNotEqual(report['source_head'], retained.OBSERVED_HEAD)
            self.assertEqual(report['native_calls'], 205)
            self.assertEqual(report['products'][0], report['products'][1])
            self.assertEqual(len(rank['source_files']), 89)
            self.assertEqual(len(rank['rank_roles']), 21)
            self.assertEqual(rank['source_files']['examples/hia_bootstrap/core_admission.hepta'],
                             '43bc2e8bb490f50327427b760d0ffd5d4367cbc286bd1080e1f266ef8be5d8e3')
            private, verify = current._author_view(captured)
            rows = private['inventory'](current._Root(captured.read), profile=current.PROFILE)
            self.assertEqual(len(rows), 99)
            self.assertEqual(sum(bool(row['destination']) for row in rows), 8)
            self.assertEqual([row['name'] for row in rows[:8]], [row[1] for row in original.MEMBERS])
            self.assertEqual([row['mode'] for row in rows[:8]], [row[3] for row in original.MEMBERS])
            self.assertEqual({row['name']: {'bytes': row['bytes'], 'sha256': row['sha256']}
                              for row in rows[:8]}, report['products'][0])
            self.assertFalse(any(report[name] for name in ('historical_qualification_reused',
                'whole_cold_qualified', 'whole_native_release_qualified',
                'installed_release_qualified', 'worker_qualified')))
            verify()
        finally:
            captured.verify()

    def test_normal_policy_keeps_original_compiler_capacity(self):
        from hepta.hia_agent_assembly import assemble_program
        raw = current.package_policy(profile=current.PROFILE)
        document = assemble_program(raw).as_dict()
        self.assertEqual(document['module'], 'ndu_package_members')
        self.assertLess(sum(len(fn['blocks']) for fn in document['functions']), 1536)
        self.assertLessEqual(sum(len(block['ops']) for fn in document['functions']
                                 for block in fn['blocks']), 8192)
        self.assertNotIn(current.PROFILE, original.RANK_PROFILE_PINS)

    def test_unbound_and_unknown_selections_refuse_before_capture(self):
        with patch.object(current, 'PINS', dict(current.PINS, **{current.REPORT: None})), \
                patch.object(current, 'Capture') as capture:
            with self.assertRaisesRegex(ValueError, 'not bound'):
                current.package_policy(profile=current.PROFILE)
            capture.assert_not_called()
        for profile in (None, '', retained.PROFILE, 'unknown', 1, True):
            with self.subTest(profile=profile), patch.object(current, 'Capture') as capture:
                with self.assertRaisesRegex(ValueError, 'unknown exact'):
                    current.package_policy(profile=profile)
                capture.assert_not_called()

    def test_old_selector_and_original_default_remain_exact(self):
        self.assertEqual(sha256(self.read(retained.SELF)).hexdigest(),
                         'e9ed1229953ff5276f3555d52fbaa8a7d4b9569793738bf60dacba740ac7a9dc')
        self.assertEqual(current.pin(self.read(current.AUTHOR)), current.PINS[current.AUTHOR])
        self.assertEqual(retained.PROFILE, 'current-composition-ndu-v1')
        self.assertEqual(original.CURRENT_PROFILE, 'constructor-identity-v98')
        self.assertEqual(set(original.RANK_PROFILE_PINS), {
            'borrowed-u32-v95', 'borrowed-u64-v96',
            'strict-response-v97', 'constructor-identity-v98'})
        self.assertNotIn(current.PROFILE, original.RANK_PROFILE_PINS)
        self.assertNotEqual(current.REPORT, retained.REPORT)
        self.assertNotEqual(current.CALLS, retained.CALLS)

    def test_changed_evidence_and_sources_refuse_before_author(self):
        current._require_bound()
        names = (current.REPORT, current.CALLS, current.PREVIOUS, current.RANK,
                 current.OBSERVER, current.AUTHORITY,
                 'examples/hia_bootstrap/core_admission.hepta',
                 'examples/hia_bootstrap/json_canonical.hepta',
                 'examples/hia_bootstrap/selfhost.hepta',
                 'examples/hia_bootstrap/ndu_rank_main.hepta')
        for name in names:
            def read(path, changed=name):
                raw = self.read(path)
                return raw + b'\n' if path == changed else raw
            with self.subTest(name=name), patch.object(current, '_author_view') as author:
                with self.assertRaises(ValueError):
                    current.package_policy(profile=current.PROFILE, read=read)
                author.assert_not_called()

    def test_final_physical_pass_cannot_be_masked_by_callbacks(self):
        for change in ('callback-only', 'physical-masked', 'late-physical'):
            with self.subTest(change=change), TemporaryDirectory() as directory:
                root = Path(directory)
                values = {'one': b'first', 'two': b'second', 'three': b'third'}
                for name, raw in values.items():
                    (root / name).write_bytes(raw)
                armed, seen = False, []
                def read(name):
                    seen.append(name)
                    if armed and change == 'callback-only' and name == 'one':
                        return b'changed'
                    if armed and change == 'late-physical' and name == 'three':
                        (root / 'one').write_bytes(b'changed')
                    return values[name]
                captured = current.Capture(root, read)
                for name in values:
                    captured.read(name)
                if change == 'physical-masked':
                    (root / 'one').write_bytes(b'changed')
                armed = True
                seen.clear()
                with self.assertRaisesRegex(ValueError, 'postflight differs'):
                    captured.verify()
                self.assertEqual(seen, list(values))

    def test_worker_routes_both_profiles_without_changing_other_commands(self):
        from tools import generate_hia_native_worker_sources as worker
        authority = ROOT / worker.AUTHORITY
        selectors = {retained.PROFILE: 'tools.hia_current_composition_ndu_profile',
                     current.PROFILE: 'tools.hia_current_base_ndu_profile'}
        for selected in (None, retained.PROFILE, current.PROFILE):
            for check in (False, True):
                argv = [worker.__file__, '--native-source-authority', str(authority)]
                if selected is not None:
                    argv += ['--ndu-profile', selected]
                if check:
                    argv.append('--check')
                with self.subTest(selected=selected, check=check), patch.object(sys, 'argv', argv), \
                        patch.object(worker.subprocess, 'run') as run, redirect_stdout(io.StringIO()):
                    worker.main()
                actual = [call.args[0] for call in run.call_args_list]
                expected = []
                for module in worker.MODULES:
                    if module == 'tools.generate_hia_artifact_page_manifest':
                        legacy = [sys.executable, '-m', module, '--profile', 'legacy-scheduler-64k-v1']
                        expected.append(legacy + (['--check'] if check else []))
                    command = [sys.executable, '-m', module]
                    if module == 'tools.generate_hia_ndu_package_members' and selected is not None:
                        command = [sys.executable, '-m', selectors[selected], '--profile', selected]
                    if module == 'tools.generate_hia_artifact_page_manifest':
                        command += ['--profile', 'native-source-authority-v1']
                    if module in worker.AUTHORITY_MODULES:
                        command += ['--native-source-authority', str(authority)]
                    if check:
                        command.append('--check')
                    expected.append(command)
                self.assertEqual(actual, expected)
                self.assertEqual(len(actual), 12)
                for call in run.call_args_list:
                    self.assertEqual(call.kwargs, {'cwd': ROOT, 'check': True})

    def test_prepare_forwards_identical_selection_to_writer_and_check(self):
        tree = ast.parse(self.read('tools/hia_native_cold_prepare.py'))
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'main')
        statements = next(node for node in main.body if isinstance(node, ast.Try)).body
        index = next(i for i, node in enumerate(statements) if isinstance(node, ast.Assign)
                     and any(isinstance(target, ast.Name) and target.id == 'ndu_arguments'
                             for target in node.targets))
        initial = ast.Module(body=statements[index:index+2], type_ignores=[])
        calls = [node for node in ast.walk(main) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Name) and node.func.id == 'module'
                 and node.args and isinstance(node.args[0], ast.Constant)
                 and node.args[0].value in ('worker-native-authority', 'worker-native-authority-check')]
        self.assertEqual(len(calls), 2)
        for selected in (None, retained.PROFILE, current.PROFILE):
            environment = {'authority_path': ROOT / current.AUTHORITY,
                           'args': SimpleNamespace(ndu_profile=selected)}
            exec(compile(initial, '<actual-native-prepare-selection>', 'exec'), environment)
            expected = ['--native-source-authority', str(ROOT / current.AUTHORITY)]
            if selected is not None:
                expected += ['--ndu-profile', selected]
            for call in calls:
                self.assertEqual(call.args[1].value, 'tools.generate_hia_native_worker_sources')
                actual = eval(compile(ast.Expression(call.args[2]), '<actual-worker-call>', 'eval'), environment)
                self.assertEqual(actual, expected + (['--check'] if call.args[0].value.endswith('-check') else []))


if __name__ == '__main__':
    unittest.main()
