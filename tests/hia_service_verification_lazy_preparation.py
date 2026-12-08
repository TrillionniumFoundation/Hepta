"""Keep original R12 test05 and add the complete current lazy identity domain."""
from __future__ import annotations

import ast
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = 'test_05_same_frame_thread_fork_stale_context_and_escaped_lazy_generators'
ORIGINAL = {'bytes': 1010,
            'sha256': '12a1cc22a2ec793b4fff94fd9f6e4087f88dccdbe1e0c382e8f835cadce8d2e4'}


def original_method():
    raw = (ROOT / 'tests/test_hia_service_verification_native.py').read_bytes()
    tree = ast.parse(raw)
    owner = next(item for item in tree.body if isinstance(item, ast.ClassDef)
                 and item.name == 'ServiceVerificationNativeTests')
    method = next(item for item in owner.body if isinstance(item, ast.FunctionDef)
                  and item.name == NAME)
    source = b''.join(raw.splitlines(keepends=True)[method.lineno - 1:method.end_lineno])
    assert {'bytes': len(source), 'sha256': sha256(source).hexdigest()} == ORIGINAL
    return source


def bind(namespace, run_historical):
    """Bind outside the original method; neither original oracle is edited."""
    native = namespace['ServiceVerificationNativeTests']
    original_method()
    previous = getattr(native, NAME)
    identifier = native.__module__ + '.' + native.__name__ + '.' + NAME

    def historical_and_current(self):
        from tests import hia_service_verification_controls as controls
        before = original_method()
        # The current native image retains all four original creator controls.
        self.assertEqual(len(self.control('creator')['rows']), 4)
        # The complete original test05 runs in the declared historical view,
        # including its original 12-case child and its original 60 s limit.
        run_historical(self, identifier, compiler=self.compiler)
        output = self.output / 'current-lazy-generators'
        _, _, receipt = controls.run_process(self.output, 'current-lazy-generators', [
            ROOT / 'tests/hia_service_verification_lazy_current.py',
            '--manifest', self.manifest, '--output', output],
            env=controls.clean_environment(), timeout=60)
        raw = (output / 'report.json').read_bytes()
        report = json.loads(raw)
        self.assertEqual(report['status'], 'PASS')
        self.assertEqual(report['count'], 12)
        self.assertEqual(report['differences'], 0)
        self.assertEqual(report['generators_per_case'], 12)
        self.assertEqual(report['actual_vm_calls_per_case'], 4)
        self.assertEqual(report['retained_calls'], 0)
        self.assertGreater(report['actual_entries'], 0)
        self.assertTrue(report['all_original_exercise_observations_preserved'])
        self.assertTrue(report['current_immutable_snapshots_and_real_admission_preserved'])
        self.assertFalse(report['historical_R12_qualification'])
        self.assertEqual((output / 'current-reference-first.json').read_bytes(),
                         (output / 'current-reference-second.json').read_bytes())
        self.assertEqual((output / 'current-reference-first.json').read_bytes(),
                         (output / 'candidate-observations.json').read_bytes())
        self.assertEqual(original_method(), before)
        controls.write(self.output / 'current-lazy-receipt.json', {
            'child': receipt, 'report_sha256': sha256(raw).hexdigest(),
            'original_test05': ORIGINAL,
            'original_test05_executed_in_historical_view': True,
            'current_creator_controls': 4, 'current_lazy_cases': 12,
            'historical_current_domains_distinct': True})

    historical_and_current.__name__ = previous.__name__
    historical_and_current.__qualname__ = previous.__qualname__
    historical_and_current.__module__ = previous.__module__
    historical_and_current.__doc__ = previous.__doc__
    setattr(native, NAME, historical_and_current)
