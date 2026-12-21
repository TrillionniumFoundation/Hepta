"""Source/data checks for explicit v95 wiring; no native image or VM is run.

Guard fixtures are literal original v95 ABI bytes, not compiler outputs. They
exercise complete records and refusal boundaries without qualifying any G3,
current cold report, executable or product. The only child is builder --help.
"""
from __future__ import annotations

from hashlib import sha1, sha256
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import build_hia_owned_reference_cli as builder
from tools import hia_owned_reference_compiler_observation as observation
from tools import hia_selfhost_child as child
from tools import qualify_hia_selfhost as qualification
from tools.hia_native_adapter_binding import read_adapter_binding

ROOT = Path(__file__).resolve().parents[1]
# Independently retained original guard for 7 frame variables (+640 bias),
# and for 220 variables crossing one 4096-byte probe boundary.
PREFIX_7 = bytes.fromhex(
    'f7c2ff01000074094881fa0140060073020f0b4881ea01400600554889e5'
    '4881ec10030000488b0424488955f0488975f8')
PREFIX_220 = bytes.fromhex(
    'f7c2ff01000074094881fa01e0200073020f0b4881ea01e02000554889e5'
    '4881ec00100000488b04244881ec60000000488b0424488955f0488975f8')


class OwnedReferenceV95ObservationSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (ROOT / observation.SOURCE).read_bytes()
        cls.functions = observation.source_functions(cls.source)

    @classmethod
    def fixture(cls):
        """Synthetic fixed-layout data, never an admitted/native compiler result."""
        count = len(cls.functions)
        image, workspace = bytearray(64 + count * 128), bytearray(1 << 20)
        for offset, value in ((64, count), (1024, count), (56, len(image)), (240, 64)):
            struct.pack_into('<Q', workspace, offset, value)
        for index, (_, params, blocks, results) in enumerate(cls.functions):
            start, base = 64 + index * 128, 4096 + index * 320
            image[start:start + len(PREFIX_220)] = PREFIX_220
            for offset, value in ((0, start), (16, blocks), (24, params), (32, 3), (40, 220), (184, results)):
                struct.pack_into('<Q', workspace, base + offset, value)
        for index, value in enumerate((6, 7, 7, 7, 7, 7, 7)):
            struct.pack_into('<Q', workspace, 4096 + 3 * 320 + 48 + index * 8, value)
        return bytes(image), bytes(workspace)

    def test_complete_original_source_and_independent_guard_literals(self):
        raw = (ROOT / observation.COMPILER_SOURCE).read_bytes()
        self.assertEqual(len(raw), 474960)
        self.assertEqual(sha256(raw).hexdigest(), '4280fe2c1b14ee1345e92dd55927b5f4dc2cca35f34da02cca85832151a61359')
        self.assertEqual(sha1(b'blob 474960\0' + raw).hexdigest(), 'd798af72bcb3614b871c940291a3ff0407216927')
        self.assertEqual(observation.guarded_prefix(7), (PREFIX_7, 784, 409601))
        self.assertEqual(observation.guarded_prefix(220), (PREFIX_220, 4192, 2154497))
        self.assertEqual(observation.CALL_BUDGET, 0xc0000100)

    def test_full_workspace_source_order_and_private_signature(self):
        image, workspace = self.fixture()
        rows, entry, private = observation.verify_function_records(image, workspace, self.functions)
        self.assertEqual([row['name'] for row in rows], [row[0] for row in self.functions])
        self.assertEqual(len(rows), len(self.functions))
        self.assertEqual(entry, 448)
        self.assertEqual(private['parameter_types'], [6, 7, 7, 7, 7, 7, 7])
        self.assertEqual(private['frame_bytes'], 4192)
        self.assertEqual(private['packed_frame_charge'], 2154497)
        self.assertEqual(private['packed_call_budget'], 0xc0000100)
        self.assertEqual(private['checked_entry_sha256'], sha256(PREFIX_220).hexdigest())

    def test_every_original_guard_probe_and_saved_budget_byte_is_required(self):
        image, workspace = self.fixture()
        for offset in range(len(PREFIX_220)):
            with self.subTest(offset=offset):
                changed = bytearray(image)
                changed[448 + offset] ^= 1
                with self.assertRaises(ValueError):
                    observation.verify_function_records(bytes(changed), workspace, self.functions)
        changed = bytearray(workspace)
        struct.pack_into('<Q', changed, 4096 + 3 * 320, 448 + PREFIX_220.index(b'\x55\x48\x89\xe5'))
        with self.assertRaises(ValueError):
            observation.verify_function_records(image, bytes(changed), self.functions)

    def test_changed_records_counters_order_and_signature_are_refused(self):
        image, workspace = self.fixture()
        record = 4096 + 3 * 320
        offsets = (40, 56, 64, 232, 640, 1024, 4096, 4096 + 16,
                   record + 24, record + 32, record + 40, record + 184, record + 264,
                   *(record + 48 + index * 8 for index in range(7)))
        for offset in offsets:
            with self.subTest(offset=offset):
                changed = bytearray(workspace)
                value = struct.unpack_from('<Q', changed, offset)[0]
                struct.pack_into('<Q', changed, offset, value + 1)
                with self.assertRaises(ValueError):
                    observation.verify_function_records(image, bytes(changed), self.functions)
        changed = bytearray(workspace)
        changed[4096:4104], changed[4416:4424] = changed[4416:4424], changed[4096:4104]
        with self.assertRaises(ValueError):
            observation.verify_function_records(image, bytes(changed), self.functions)

    def test_truncated_workspace_and_noninteger_frame_inputs_are_refused(self):
        image, workspace = self.fixture()
        for changed in (b'', workspace[:-1], workspace + b'\0'):
            with self.assertRaises(ValueError):
                observation.verify_function_records(image, changed, self.functions)
        for variables in (True, 7.0, -1, 2049):
            with self.subTest(variables=variables), self.assertRaises(ValueError):
                observation.guarded_prefix(variables)

    def test_selection_is_explicit_and_cannot_replace_the_closed_boolean(self):
        with patch.object(qualification, 'invoke') as invoke:
            for selected in (True, False, 0, 1, (), {}, 'historical-v95-source'):
                with self.subTest(selected=selected), self.assertRaises(ValueError):
                    qualification.compile_stage('/absent', 'refused', '/absent', b'source',
                                                owned_reference_v95_compiler=selected)
            with self.assertRaises(ValueError):
                qualification.compile_stage('/absent', 'refused', '/absent', b'source',
                    compiler_function_observation=True, owned_reference_v95_compiler=True)
            with self.assertRaises(TypeError):
                qualification.compile_stage('/absent', 'refused', '/absent', b'source',
                                            compiler_function_offsets=(4096 + 3 * 320,))
            invoke.assert_not_called()

    def test_real_reader_refuses_invalid_cold_before_creating_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            generations = root / 'generations'
            generations.mkdir()
            compiler, cold, output = root / 'compiler', root / 'cold.json', root / 'output'
            compiler.write_bytes(b'nonexecutable compiler fixture')
            cold.write_text('{}')
            with patch.object(builder, 'compile_stage') as compile_stage:
                with self.assertRaisesRegex(ValueError, 'completed original-budget cold report required'):
                    builder.build(output, compiler, cold, v95_compiler_directory=generations)
                compile_stage.assert_not_called()
            self.assertFalse(output.exists())
            self.assertEqual(compiler.read_bytes(), b'nonexecutable compiler fixture')
            self.assertEqual(cold.read_text(), '{}')

    def test_constructed_selection_still_calls_original_producer_reader(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            compiler, cold = root / 'compiler', root / 'cold.json'
            compiler.write_bytes(b'nonexecutable compiler fixture')
            cold.write_text('{}')
            selected = observation.V95CompilerSelection(root, compiler, cold,
                root / 'G3.image.bin', b'not G3', b'{}', b'{}')
            with self.assertRaisesRegex(ValueError, 'completed original-budget cold report required'):
                selected.recheck()
            self.assertFalse((root / 'G3.image.bin').exists())

    def test_child_requires_actual_fixed_G3_bytes_without_entering_main(self):
        descriptor = {'schema': observation.SCHEMA, 'layout': observation.closed_layout(),
            'source_manifest_sha256': '0' * 64, 'compiler_source_sha256': observation.COMPILER_SOURCE_SHA256,
            'compiler_image_sha256': observation.COMPILER_SHA256, 'compiler_bytes': 641344,
            'input_source_sha256': sha256(self.source).hexdigest(), 'reader_sources': {}, 'producer': {}}
        request = {'format': 'flat-x86-64', 'capacity': 1 << 20, 'workspace_size': 1 << 20,
            'workspace_fill': 0, 'image_sha256': observation.COMPILER_SHA256,
            'source_sha256': sha256(self.source).hexdigest()}
        for image in (b'', bytes(641343), bytes(641344), bytes(641345)):
            with self.subTest(bytes=len(image)), self.assertRaisesRegex(ValueError, 'unsupported owned reference v95'):
                child.validate_owned_reference_v95_observation(descriptor, request, image, self.source)

    def test_actual_adapter_binding_requires_the_original_private_budget(self):
        binding = read_adapter_binding((ROOT / builder.PACKER_PATH).read_bytes(),
                                       (ROOT / builder.ADAPTER_PATH).read_bytes(), calls=2)
        self.assertEqual(len(binding[2]), 2)
        self.assertNotEqual(binding[2][0], binding[2][1])
        position = 176 + binding[2][1]
        binary = bytearray(176 + binding[1] + 16)
        binary[position - 6:position] = bytes.fromhex('ba000100c0e8')
        builder.verify_owned_call_budget(bytes(binary), binding)
        for offset in range(position - 6, position):
            with self.subTest(offset=offset):
                changed = bytearray(binary)
                changed[offset] ^= 1
                with self.assertRaises(ValueError):
                    builder.verify_owned_call_budget(bytes(changed), binding)

    def test_direct_help_from_unrelated_directory_needs_no_admission(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            result = subprocess.run([sys.executable, '-I', '-B',
                str(ROOT / 'tools/build_hia_owned_reference_cli.py'), '--help'],
                cwd=root, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stderr, '')
            for argument in ('--output', '--compiler', '--cold-report', '--v95-compiler-directory'):
                self.assertIn(argument, result.stdout)
            self.assertEqual(list(root.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
