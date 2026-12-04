"""Reject mixed and replaced VM inputs while retaining the complete old relation."""
from pathlib import Path
import hashlib
import json
import tempfile
import unittest

from tools import hia_source8_dispatch_binding_history as binding
from tools import hia_bootstrap_carrier_predecessor as carrier

ROOT = Path(binding.__file__).resolve().parents[1]
REFERENCE = Path(__file__).resolve().parent / 'reference'


class ExactComparisonHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dispatch = (ROOT / binding.DISPATCH).read_bytes()
        cls.runtime = (ROOT / binding.RUNTIME).read_bytes()
        cls.frozen = (ROOT / binding.FIXTURE).read_bytes()
        cls.old_dispatch = (REFERENCE / 'hia_program_runtime_dispatch.py').read_bytes()
        cls.old_runtime = (REFERENCE / 'hia_program_runtime.py').read_bytes()
        assert hashlib.sha256(cls.old_dispatch).hexdigest() == 'e81ed17349ca0e62e3a6d8d08a4ab0eab178d14d513ce93536e70fcf5db01264'
        assert hashlib.sha256(cls.old_runtime).hexdigest() == '639eb998926598a5af1268098667c419591c3b5da983f008d30e6f9c01f226ca'
        _, history = binding.prepare(ROOT, {binding.BUILDER: (ROOT / binding.BUILDER).read_bytes()})
        try:
            cls.inputs = dict(history._initial)
            binding.verify_unchanged(history)
        finally:
            history._projection.cleanup()

    def copied_inputs(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-f29-binding-negative-')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name).resolve(strict=True)
        for name, (raw, mode) in self.inputs.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(mode)
        return root

    def prepare(self, root, **kwargs):
        projected, history = binding.prepare(root, {binding.BUILDER: self.inputs[binding.BUILDER][0]}, **kwargs)
        self.addCleanup(history._projection.cleanup)
        return projected, history

    def test_new_pair_recovers_both_independent_complete_predecessors(self):
        self.assertEqual(binding.restore_exact_comparison(self.dispatch, self.runtime),
                         (self.old_dispatch, self.old_runtime))

    def test_new_and_retained_pairs_reach_identical_complete_original_dispatch(self):
        old = binding.restore_dispatch(self.old_dispatch, self.old_runtime, self.frozen)
        new = binding.restore_dispatch(self.dispatch, self.runtime, self.frozen)
        self.assertEqual(old, new)
        self.assertEqual(binding.pin(new), binding.PRIOR_DISPATCH)

    def test_each_mixed_pair_refuses(self):
        for dispatch, runtime in ((self.dispatch, self.old_runtime), (self.old_dispatch, self.runtime)):
            with self.subTest(dispatch_bytes=len(dispatch), runtime_bytes=len(runtime)):
                with self.assertRaises(ValueError):
                    binding.restore_dispatch(dispatch, runtime, self.frozen)

    def test_each_changed_truncated_or_extended_complete_source_refuses(self):
        originals = [self.dispatch, self.runtime, self.frozen]
        for index, original in enumerate(originals):
            changed = bytes([original[0] ^ 1]) + original[1:]
            for variant in (original[:-1], original + b'\n', changed):
                with self.subTest(input=index, bytes=len(variant)):
                    values = list(originals)
                    values[index] = variant
                    with self.assertRaises(ValueError):
                        binding.restore_dispatch(*values)

    def test_partial_dispatch_repairs_refuse(self):
        for before, after in binding._COMPARISON_DISPATCH_EDITS:
            self.assertEqual(self.dispatch.count(after), 1)
            with self.assertRaises(ValueError):
                binding.restore_dispatch(self.dispatch.replace(after, before, 1), self.runtime, self.frozen)

    def test_mutable_complete_inputs_refuse(self):
        originals = [self.dispatch, self.runtime, self.frozen]
        for index, original in enumerate(originals):
            values = list(originals)
            values[index] = bytearray(original)
            with self.subTest(input=index):
                with self.assertRaises(ValueError):
                    binding.restore_dispatch(*values)

    def test_actual_review_labels_the_complete_physical_pair(self):
        root = self.copied_inputs()
        _, history = self.prepare(root)
        report = history.review()
        self.assertEqual(report['dispatch_binding']['current'], binding.pin(self.dispatch))
        self.assertEqual(report['dispatch_binding']['runtime'], binding.pin(self.runtime))
        self.assertEqual(report['dispatch_binding']['retained_current'], binding.pin(self.old_dispatch))
        self.assertEqual(report['dispatch_binding']['retained_runtime'], binding.pin(self.old_runtime))
        self.assertFalse(report['current_product_execution_qualified'])
        self.assertFalse(report['physical_capture_rewritten'])

    def test_old_callback_cannot_replace_either_current_physical_source(self):
        for name, previous in ((binding.DISPATCH, self.old_dispatch), (binding.RUNTIME, self.old_runtime)):
            root = self.copied_inputs()
            def forged(path):
                return previous if path == root / name else path.read_bytes()
            with self.subTest(path=name):
                with self.assertRaises(ValueError):
                    self.prepare(root, take=forged)

    def test_late_complete_pair_replacement_refuses(self):
        root = self.copied_inputs()
        _, history = self.prepare(root)
        (root / binding.DISPATCH).write_bytes(self.old_dispatch)
        (root / binding.RUNTIME).write_bytes(self.old_runtime)
        with self.assertRaises(ValueError):
            binding.verify_unchanged(history)

    def test_late_current_source_mode_change_refuses(self):
        for name in (binding.DISPATCH, binding.RUNTIME):
            root = self.copied_inputs()
            _, history = self.prepare(root)
            (root / name).chmod(0o600)
            with self.subTest(path=name):
                with self.assertRaises(ValueError):
                    binding.verify_unchanged(history)

    def test_retained_runtime_cannot_be_relabelled_as_physical_capture(self):
        root = self.copied_inputs()
        _, history = self.prepare(root)
        history.captures[binding.RUNTIME] = self.old_runtime
        with self.assertRaises(ValueError):
            binding.verify_unchanged(history)

    def test_carrier_inverse_reaches_original_complete_runtime(self):
        prior = carrier.runtime_predecessor(self.runtime)
        self.assertEqual(carrier.identity(prior), carrier.RUNTIME_PRIOR)
        self.assertEqual(hashlib.sha256(prior).hexdigest(), '76f184195ffc37dab2e327a2170e0999aa51349b9e1f62475084719d675686f4')
        self.assertEqual(prior.replace(carrier._RUNTIME_OLD, carrier._RUNTIME_NEW, 1), self.runtime)


if __name__ == '__main__':
    unittest.main()
