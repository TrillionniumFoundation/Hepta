"""Retained observer custody and prelaunch controls with original test bodies.

The fixed original transport suite remains unchanged. These four controls are
qualified separately against the current observer and the frozen v64 oracle.
"""
from pathlib import Path
import importlib.util
from hashlib import sha256
import json
import platform
import shutil
import struct
import tempfile
import unittest
from unittest.mock import patch
from tools import hia_selfhost_native_observer as observer
from tools.hia_selfhost_native_observer import frame
from tests import test_hia_selfhost_native_observer as _original_controls


def _reference_observer():
    """Frozen complete 5831f52 observer, with its original frame/invoke body."""
    path = Path(__file__).with_name('hia_native_observer_v64_reference.py')
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != '1fff85eb393143133cee3140d365fd4d111cee57dd4f6807aae766003d151cf4':
        raise AssertionError('the frozen v64 observer reference source changed')
    spec = importlib.util.spec_from_file_location('hia_observer_v64_test_reference', path)
    module = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module



class ObserverFrameDifferentialTests(unittest.TestCase):
    def test_complete_frame_bytes_and_all_field_refusals_match_frozen_reference(self):
        old = _reference_observer()
        valid = [
            (b'\xc3', b'', 0, 0, 0, None),
            (b'\xc3', b'\0\xffA', 1, 7, 255, 3),
            (b'\xc3'*17, b'B'*19, 1 << 20, 1 << 20, 90, 2147483647),
            (b'\xc3'*(4 << 20), b'S'*(1 << 20), 0, 0, 0, None),
        ]
        for row in valid:
            self.assertEqual(frame(*row), old.frame(*row))
        base = [b'\xc3', b'A', 1, 8, 90, None]
        invalids = [
            [None, b'', bytearray(b'A'), 'A', b'x' * ((4 << 20) + 1)],
            [None, bytearray(b'A'), 'A', b'x' * ((1 << 20) + 1)],
            [-1, True, False, 1.0, None, (1 << 20) + 1, 1 << 80],
            [-1, True, False, 1.0, None, (1 << 20) + 1, 1 << 80],
            [-1, True, False, 0.0, None, 256, 1 << 80],
            [-1, 0, 1, 2, True, False, 3.0, '3', 2147483648],
        ]
        for position, choices in enumerate(invalids):
            for bad in choices:
                row = list(base); row[position] = bad
                outcomes = []
                for fn in (old.frame, frame):
                    try:
                        fn(*row)
                    except BaseException as exc:
                        outcomes.append((type(exc), str(exc)))
                    else:
                        self.fail(('invalid frame accepted', position, type(bad).__name__))
                self.assertEqual(outcomes[0], outcomes[1], (position, type(bad).__name__))

    def test_byte_subclass_hooks_and_prelaunch_exception_order_are_preserved(self):
        import tools.hia_selfhost_native_observer as current
        old = _reference_observer()
        class Source(bytes):
            def __radd__(self, left):
                raise RuntimeError('source subclass concatenation before preimage check')
        with tempfile.TemporaryDirectory(prefix='hia-observer-frame-order-') as root:
            root = Path(root)
            image = root/'image'; image.write_bytes(b'\xc3')
            observer = root/'observer'; observer.write_bytes(b'not executed')
            rows = [(Source(b'A'), 0, b'BAD'), (b'A', True, b'BAD'), (b'A', 0, b'BAD')]
            for source, capacity, initial in rows:
                outcomes = []
                for module in (old, current):
                    called = []
                    def forbidden(*args, **kwargs):
                        called.append('unexpected prelaunch operation')
                        raise AssertionError('prelaunch failure entered shared_output or execute')
                    with patch.object(module, 'shared_output', new=forbidden), patch.object(module, 'execute', new=forbidden):
                        try:
                            module.invoke(root, 'case', observer, image, source, capacity=capacity,
                                          workspace_size=0, workspace_fill=0, output_initial=initial)
                        except BaseException as exc:
                            outcomes.append((type(exc), str(exc)))
                        else:
                            self.fail('prelaunch control was accepted')
                    self.assertEqual(called, [])
                self.assertEqual(outcomes[0], outcomes[1])
            self.assertEqual(rows[0][0], b'A')


@unittest.skipUnless(platform.system() == 'Linux' and platform.machine().lower() in ('x86_64', 'amd64')
    and shutil.which('ld'), 'Linux x86-64 bootstrap required')
class NativeObserverTests(unittest.TestCase):
    setUpClass = classmethod(_original_controls.NativeObserverTests.setUpClass.__func__)
    tearDownClass = classmethod(_original_controls.NativeObserverTests.tearDownClass.__func__)

    def test_actual_builder_rejects_source_and_compiler_change_after_native_compile(self):
        import tools.qualify_hia_selfhost as qualification
        real_compile = qualification.compile_stage
        outcomes = []
        for target in ('source', 'compiler'):
            directory = self.root / ('build-race-' + target)
            directory.mkdir()
            source = directory / 'source.hiaasm'
            source.write_bytes(observer.PACKER.read_bytes())
            compiler = directory / 'compiler.bin'
            compiler.write_bytes(self.compiler.read_bytes())
            calls = []
            def mutate_after_real_compile(*args, **kwargs):
                image, receipt = real_compile(*args, **kwargs)
                calls.append(receipt)
                path = source if target == 'source' else compiler
                path.write_bytes(path.read_bytes() + b'\n')
                return image, receipt
            with patch.object(observer, 'PACKER', source), patch.object(qualification,
                    'compile_stage', mutate_after_real_compile):
                with self.assertRaisesRegex(AssertionError, 'source or compiler changed'):
                    observer.build(directory, compiler, self.reference)
            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0]['status'], 'returned')
            self.assertFalse((directory / 'native-observer.elf').exists())
            self.assertFalse((directory / 'native-observer-build.json').exists())
            outcomes.append({'target': target, 'actual_native_compilations': len(calls),
                'actual_compile': calls[0], 'changed_source_sha256': sha256(source.read_bytes()).hexdigest(),
                'changed_compiler_sha256': sha256(compiler.read_bytes()).hexdigest(),
                'refused_before_emission_or_publication': True})
        (self.root / 'actual-builder-input-races.json').write_text(json.dumps(outcomes, indent=2, sort_keys=True) + '\n')

    def test_independent_VM_uses_one_source_snapshot_and_rejects_late_change(self):
        import hepta.hia_agent_assembly as assembly
        directory = self.root / 'reference-source-race'
        directory.mkdir()
        source = directory / 'source.hiaasm'
        original = observer.PACKER.read_bytes()
        source.write_bytes(original)
        real_assemble = assembly.assemble_program
        wrappers = []
        def mutate_after_real_assembly(raw):
            checked = real_assemble(raw)
            wrappers.append(sha256(raw).hexdigest())
            self.assertTrue(raw.endswith(original.split(b'\n', 1)[1]))
            if len(wrappers) == 1:
                source.write_bytes(original + b'\n')
            return checked
        with patch.object(observer, 'PACKER', source), patch.object(assembly,
                'assemble_program', mutate_after_real_assembly):
            with self.assertRaisesRegex(AssertionError, 'reference source changed'):
                observer.independent_reference()
        self.assertEqual(len(wrappers), len(self.reference['vm_windows']))
        (directory / 'result.json').write_text(json.dumps({'actual_VM_windows': len(wrappers),
            'wrappers_sha256': wrappers, 'one_original_source_snapshot': True,
            'final_source_change_refused': True}, indent=2, sort_keys=True) + '\n')

