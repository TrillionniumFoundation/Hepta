"""Strict fixture-scope controls; these do not qualify an NDU implementation."""
from pathlib import Path
import ast
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_ndu_optimizer as optimizer
from hepta import hia_ndu_prepared_ranker as prepared
from hepta import hia_ndu_evaluator_native as native
from tests import hia_ndu_current_transport_fixture as fixture
from tests import test_hia_ndu_optimizer_transport as transport_tests
from tests import test_hia_ndu_persistent_ranker as persistent_tests


class CurrentNduTransportFixtureTests(unittest.TestCase):
    def fixture(self, persistent=False):
        cls = persistent_tests.PersistentRankerTests if persistent else transport_tests.NDUOptimizerTransportTests
        case = cls('test_invalid_limits_and_changed_image_cannot_launch' if persistent
                   else 'test_changed_binary_refuses_before_execution')
        case.setUp()
        self.addCleanup(case.doCleanups)
        return case

    def test_admission_is_scoped_and_never_claims_native_provenance(self):
        original, prior_prepared = optimizer._bridge_identity, prepared._bridge_identity
        case = self.fixture()
        image, identity = optimizer._bridge_identity(case.bridge)
        self.assertEqual(image.data, case.binary.read_bytes())
        self.assertEqual(identity['implementation'], fixture.PROVENANCE)
        self.assertEqual(identity['source_attestation'], fixture.PROVENANCE)
        self.assertNotEqual(identity['implementation'], 'HIA')
        with patch('subprocess.Popen') as launch, self.assertRaisesRegex(
                optimizer.OptimizationRejected, 'native HIA evaluator required'):
            original(case.bridge)
        launch.assert_not_called()
        case.doCleanups()
        self.assertIs(optimizer._bridge_identity, original)
        self.assertIs(prepared._bridge_identity, prior_prepared)

    def test_active_fixture_rejects_other_same_byte_paths(self):
        case = self.fixture()
        other = case.root / 'other'
        other.write_bytes(case.binary.read_bytes())
        with self.assertRaisesRegex(optimizer.OptimizationRejected, 'owning test'):
            optimizer._bridge_identity({**case.bridge, 'binary': str(other)})

    def test_forged_matching_receipt_does_not_replace_captured_image(self):
        case = self.fixture()
        altered = case.binary.read_bytes() + b'\n# unrecorded replacement\n'
        case.binary.write_bytes(altered)
        case.receipt.write_bytes(optimizer._bytes(fixture.fixture_receipt(altered)))
        with self.assertRaisesRegex(optimizer.OptimizationRejected, 'recorded build'):
            optimizer._bridge_identity(case.bridge)

    def test_unknown_duplicate_or_noncanonical_receipt_is_rejected(self):
        case = self.fixture()
        raw = case.receipt.read_bytes()
        value = json.loads(raw)
        variants = [optimizer._bytes({**value, 'extra': True}),
                    optimizer._bytes({**value, 'provenance': 'HIA'}),
                    raw[:-1] + b',"schema":"duplicate"}',
                    json.dumps(value, indent=2).encode()]
        for bad in variants:
            with self.subTest(bytes=len(bad)):
                case.receipt.write_bytes(bad)
                with self.assertRaises(optimizer.OptimizationRejected):
                    optimizer._bridge_identity(case.bridge)
        case.receipt.write_bytes(raw)

    def test_late_binary_change_is_detected_by_actual_terminal_read(self):
        case = self.fixture()
        original = optimizer._read_file
        changed = []

        def read(path, limit):
            raw = original(path, limit)
            if Path(path) == case.binary and not changed:
                case.binary.write_bytes(raw + b'\n# late change\n')
                changed.append(True)
            return raw

        with patch.object(optimizer, '_read_file', side_effect=read):
            with self.assertRaisesRegex(optimizer.OptimizationRejected, 'changed during identity'):
                optimizer._bridge_identity(case.bridge)
        self.assertEqual(changed, [True])

    def test_one_shot_profile_changes_only_identity_and_preserves_bad_digest(self):
        case = self.fixture()
        raw = transport_tests.NDUOptimizerTransportTests.image_bytes.__wrapped__(
            case, response_changes={'request_sha256': '0' * 64})
        adapted = fixture.current_script(raw, 'one-shot')

        def literal(source):
            return next(n.args[0] for n in ast.walk(ast.parse(source))
                        if isinstance(n, ast.Call)
                        and ast.unparse(n.func) == 'sys.stdout.buffer.write')

        before, after = literal(raw), literal(adapted)
        expected = json.loads(before.value)
        expected.update(schema=native.RESPONSE_SCHEMA, entry_point=native.ENTRY_POINT,
                        reference_entry_point=native.REFERENCE_ENTRY_POINT)
        self.assertEqual(json.loads(after.value), expected)
        self.assertEqual(expected['request_sha256'], '0' * 64)
        restored = fixture._splice(adapted, [(after, repr(before.value).encode())])
        self.assertEqual(restored, raw)

    def test_persistent_profile_preserves_original_fault_injections(self):
        case = self.fixture(persistent=True)
        case.write_fixture(before_hello="hello['result_cache']=True",
                           before_response="response['request_sha256']='0'*64")
        raw = case.binary.read_bytes()
        self.assertIn(b"hello['result_cache']=True", raw)
        self.assertIn(b"response['request_sha256']='0'*64", raw)
        tree = ast.parse(raw)
        dictionaries = {node.targets[0].id: node.value for node in ast.walk(tree)
                        if isinstance(node, ast.Assign) and len(node.targets) == 1
                        and isinstance(node.targets[0], ast.Name)
                        and node.targets[0].id in {'hello', 'response'}
                        and isinstance(node.value, ast.Dict)}
        for name, node in dictionaries.items():
            values = {key.value: value for key, value in zip(node.keys, node.values)}
            self.assertEqual(values['entry_point'].value, native.ENTRY_POINT)
            self.assertEqual(values['reference_entry_point'].value, native.REFERENCE_ENTRY_POINT)
            self.assertEqual(values['schema'].value, 'hepta.hia.ndu-native-stream-hello.v1'
                             if name == 'hello' else native.RESPONSE_SCHEMA)
        self.assertEqual(set(dictionaries), {'hello', 'response'})

    def test_changed_original_module_is_not_registered(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            helper = root / fixture.SELF.name
            helper.write_bytes(fixture.SELF_BYTES)
            source = root / 'test_hia_ndu_optimizer_transport.py'
            source.write_bytes((fixture.SELF.parent / source.name).read_bytes() + b'\n# drift\n')
            with patch.object(fixture, 'SELF', helper):
                with self.assertRaisesRegex(ValueError, 'original NDU script fixture source changed'):
                    fixture.install({'__file__': str(source)})

    def test_wrong_root_and_unknown_script_kind_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'test_hia_ndu_optimizer_transport.py'
            source.write_bytes((fixture.SELF.parent / source.name).read_bytes())
            with self.assertRaisesRegex(ValueError, 'source root'):
                fixture.install({'__file__': str(source)})
        with self.assertRaisesRegex(ValueError, 'unknown NDU script fixture kind'):
            fixture.current_script(b'pass\n', 'unknown')

    def test_cleanup_restores_production_admission_even_if_source_guard_fails(self):
        original, prior_prepared = optimizer._bridge_identity, prepared._bridge_identity
        failed = transport_tests.NDUOptimizerTransportTests(
            'test_changed_binary_refuses_before_execution')
        observed = unittest.TestResult()
        with patch.object(transport_tests.NDUOptimizerTransportTests, 'write_fixture',
                          side_effect=RuntimeError('controlled fixture setup failure')):
            failed.run(observed)
        self.assertEqual(observed.testsRun, 1)
        self.assertEqual(len(observed.errors), 1)
        self.assertIn('controlled fixture setup failure', observed.errors[0][1])
        self.assertFalse(observed.failures or observed.skipped)
        self.assertIs(optimizer._bridge_identity, original)
        self.assertIs(prepared._bridge_identity, prior_prepared)
        case = self.fixture()
        cleanup, args, kwargs = case._cleanups[0]
        with tempfile.TemporaryDirectory() as directory:
            helper = Path(directory) / fixture.SELF.name
            helper.write_bytes(fixture.SELF_BYTES + b'\n# changed\n')
            with patch.object(fixture, 'SELF', helper):
                with self.assertRaisesRegex(ValueError, 'helper changed'):
                    cleanup(*args, **kwargs)
        self.assertIs(optimizer._bridge_identity, original)
        self.assertIs(prepared._bridge_identity, prior_prepared)

    def test_real_production_fifo_admission_remains_bounded(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fifo = root / 'unwritten'
            os.mkfifo(fifo)
            receipt = root / 'current-native-build.json'
            receipt.write_bytes((Path(optimizer.ROOT) / native.TEMPLATE).read_bytes())
            binary = root / 'unused'
            binary.write_bytes(b'not an admitted native image')
            script = ("import json,sys\nfrom hepta.hia_ndu_optimizer import _bridge_identity, OptimizationRejected\n"
                      "try: _bridge_identity(json.loads(sys.argv[1]))\n"
                      "except OptimizationRejected as error: print(str(error))\n"
                      "else: raise AssertionError('FIFO admitted')\n")
            for bridge in ({'binary': str(fifo), 'build_receipt': str(receipt)},
                           {'binary': str(binary), 'build_receipt': str(fifo)}):
                with self.subTest(field=next(k for k,v in bridge.items() if v == str(fifo))):
                    result = subprocess.run([sys.executable, '-B', '-c', script, json.dumps(bridge)],
                                            cwd=optimizer.ROOT, capture_output=True, timeout=2)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stderr, b'')
                    self.assertIn(b'bounded regular file', result.stdout)


if __name__ == '__main__':
    unittest.main()
