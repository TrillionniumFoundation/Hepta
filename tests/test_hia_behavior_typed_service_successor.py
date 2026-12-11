"""Positive source relations only; process creation and native loading are blocked."""
from __future__ import annotations

import ast
import base64
from contextlib import ExitStack
import ctypes
import json
import mmap
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import zlib

from tools import hia_audit_package_successor as engine
from tools import hia_behavior_typed_service_successor as successor
from tools import hia_bootstrap_carrier_predecessor as carrier

ROOT = Path(__file__).resolve().parents[1]
UNCHANGED = {
    'tools/hia_behavior_source_history.py': {'bytes': 7856, 'sha256': 'b8118ce79cd80711e1d6a2e170fcdc5e99b9aa104eee38571ceed423e8c92b7a'},
    'tests/fixtures/hia_behavior_input_history_v7.json': {'bytes': 378805, 'sha256': '6215141499231dca05b9edf889d8113ea0745dbfe081d2f6db7c1224adbc215c'},
    'tools/qualify_hia_behavior_imports.py': {'bytes': 16427, 'sha256': '5414e0add324a7a86dbe59fd025a6c032d09867dc111f2e9510086018ec10272'},
    'tests/test_hia_behavior_import_gate.py': {'bytes': 9693, 'sha256': 'f2c845fbbcfd9f217325953a55ba31285fbcff40f372e53ed1a4ae138bd89d16'},
    'tests/test_hia_behavior_verification_source_gate.py': {'bytes': 9874, 'sha256': '9d153cb07cd6a27f27d5357eca9460a9ca617722aad6bf839ed1a0a03e4eefd2'},
    'tests/hia_behavior_original_preparation.py': {'bytes': 4798, 'sha256': 'fbe6d2ba4a75ec1502266a8518ffd7fba9bb0e773d8028e91ae62c87f62a674d'},
}


class BehaviorTypedServiceSourceTests(unittest.TestCase):
    def setUp(self):
        stack = self.enterContext(ExitStack())
        self.blocked = []
        for module, name in ((subprocess, 'Popen'), (ctypes, 'CDLL'),
                             (ctypes, 'PyDLL'), (ctypes, '_dlopen'), (mmap, 'mmap')):
            self.blocked.append(stack.enter_context(patch.object(
                module, name, side_effect=AssertionError('source test cannot create a child or load native code'))))
        for name in ('system', 'fork', 'forkpty', 'posix_spawn', 'posix_spawnp',
                     'execl', 'execle', 'execlp', 'execlpe', 'execv', 'execve', 'execvp',
                     'execvpe', 'spawnl', 'spawnle', 'spawnlp', 'spawnlpe', 'spawnv',
                     'spawnve', 'spawnvp', 'spawnvpe'):
            if hasattr(os, name):
                self.blocked.append(stack.enter_context(patch.object(
                    os, name, side_effect=AssertionError('source test cannot start a process'))))

    def tearDown(self):
        for blocked in self.blocked:
            blocked.assert_not_called()

    def test_full_carrier_inverse_preserves_original_readers_and_control_modules(self):
        raw = (ROOT / carrier.SELF).read_bytes()
        selected = json.loads((ROOT / successor.PROFILE).read_bytes())
        self.assertEqual(successor.pin(successor.canonical(selected)), successor.PROFILE_PIN)
        previous = successor.carrier_predecessor(raw, selected, engine)
        self.assertEqual(successor.identity(previous), successor.CARRIER_PRIOR)
        self.assertEqual(engine.project(previous, selected['carrier_relation'], reverse=False), raw)
        def functions(value):
            return {node.name: ast.dump(node, include_attributes=False)
                    for node in ast.parse(value).body
                    if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
        old, current = functions(previous), functions(raw)
        self.assertEqual(set(old), set(current))
        changed = {name for name in old if old[name] != current[name]}
        self.assertEqual(changed, {'prepare', 'verify_unchanged'})
        for name, expected in UNCHANGED.items():
            self.assertEqual(successor.pin((ROOT / name).read_bytes()), expected, name)
        self.assertEqual(successor.pin((ROOT / successor.ENGINE).read_bytes()), successor.ENGINE_PIN)
        self.assertEqual(successor.pin((ROOT / successor.TYPED_PROFILE).read_bytes()),
                         successor.TYPED_PROFILE_PIN)

    def test_complete_current_capture_reaches_fixed_v7_with_four_extra_inputs(self):
        before = (ROOT / successor.SERVICE).read_bytes()
        view, history = carrier.prepare(ROOT)
        selection = history._typed_service_input
        self.assertEqual(selection.actual, before)
        self.assertEqual(successor.identity(selection.comparison), successor.COMPARISON)
        self.assertEqual(history['captures'][successor.SERVICE][0], before)
        self.assertEqual(successor.identity(before), successor.CURRENT)
        report = history['preparation'][successor.REPORT_KEY]
        self.assertEqual(report['scope'], successor.SCOPE)
        self.assertEqual(report['retained_scope'], carrier.SCOPE)
        self.assertEqual(report['retained_physical_source_count'], 502)
        self.assertEqual(len(history['captures']), 502)
        self.assertEqual(report['extra_support_source_count'], 4)
        self.assertEqual(set(report['extra_support_sources']), set(successor.EXTRA_SUPPORT))
        self.assertFalse(set(history['captures']).intersection(report['extra_support_sources']))
        self.assertEqual(report['total_observed_source_count'], 506)
        self.assertEqual(report['retained_stage_files'], 472)
        self.assertEqual(report['retained_entries'], 12)
        self.assertEqual(len(history['entries']), 12)
        for name, expected in report['extra_support_sources'].items():
            raw, mode = selection.extra_sources[name]
            self.assertEqual(raw, (ROOT / name).read_bytes())
            self.assertEqual({**successor.identity(raw), 'mode': mode}, expected)
        fixture = json.loads((ROOT / carrier.BEHAVIOR_FIXTURE).read_bytes())
        self.assertEqual(len(fixture['stage_files']), 472)
        self.assertEqual(history['entries'], tuple(fixture['entries']))
        for name, row in fixture['entries'].items():
            if row['old'] is None:
                self.assertNotIn(name, view)
            else:
                original = zlib.decompress(base64.b64decode(row['old']['zlib_base64']))
                self.assertEqual(view[name], original, name)
        discovery = history['preparation']['discovery_service_source_history']
        self.assertEqual(discovery['physical_current_source'], successor.CURRENT)
        self.assertEqual(discovery['comparison_source'], successor.COMPARISON)
        self.assertFalse(discovery['comparison_is_physical_source'])
        self.assertEqual(discovery['prepared_source'], carrier.DISCOVERY_SERVICE_RELATION['prior'])
        self.assertEqual(report['qualification'], successor.QUALIFICATION)
        for name in ('physical_capture_rewritten', 'original_assertions_rewritten',
                     'historical_qualification_transferred'):
            self.assertIs(report[name], False)
        selection.verify()
        carrier.verify_unchanged(history)
        self.assertEqual((ROOT / successor.SERVICE).read_bytes(), before)
        self.assertFalse(history['preparation']['current_semantics_qualified'])
        self.assertFalse(history['preparation']['whole_native_stack_qualified'])

    def test_retained_discovery_input_keeps_its_original_domain_and_assertions(self):
        current_view, current_history = carrier.prepare(ROOT)
        comparison = current_history._typed_service_input.comparison
        with TemporaryDirectory(prefix='hia-typed-service-retained-positive-') as directory:
            retained_root = Path(directory)
            for name, (raw, mode) in current_history['captures'].items():
                destination = retained_root / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                # Explicit historical fixture, never a current-input callback.
                destination.write_bytes(comparison if name == successor.SERVICE else raw)
                destination.chmod(mode)
            old_view, old_history = carrier.prepare(retained_root)
            self.assertEqual(old_view, current_view)
            self.assertEqual(old_history['scope'], carrier.SCOPE)
            self.assertEqual(old_history['entries'], current_history['entries'])
            self.assertEqual(len(old_history['captures']), 502)
            self.assertNotIn(successor.REPORT_KEY, old_history['preparation'])
            self.assertFalse(hasattr(old_history, '_typed_service_input'))
            old_step = old_history['preparation']['discovery_service_source_history']
            self.assertEqual(old_step['actual_source'], successor.COMPARISON)
            self.assertEqual(old_step['prepared_source'], carrier.DISCOVERY_SERVICE_RELATION['prior'])
            self.assertTrue(old_step['complete_inverse_verified'])
            self.assertTrue(old_step['complete_forward_replay_verified'])
            self.assertFalse(old_step['qualification_granted'])
            carrier.verify_unchanged(old_history)
        carrier.verify_unchanged(current_history)


if __name__ == '__main__':
    unittest.main()
