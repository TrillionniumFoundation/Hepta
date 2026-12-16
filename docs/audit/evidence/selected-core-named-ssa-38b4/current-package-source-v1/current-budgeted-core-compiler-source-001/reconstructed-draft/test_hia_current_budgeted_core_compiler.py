"""Data-only controls for an existing normal current-Core construction.

The explicit evidence directory is mandatory. No test maps an image, invokes a
component, calls a linked entry, builds a substitute fixture or skips evidence.
"""
from __future__ import annotations
import copy
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest

from hepta import hia_current_budgeted_core_compiler as compiler


class CurrentCoreCompilerDataControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        selected = os.environ.get('HIA_CURRENT_CORE_BUILD_EVIDENCE')
        if not selected:
            raise RuntimeError('the actual normal build evidence is required; no skip or synthetic image')
        cls.build = Path(selected)
        cls.temporary = tempfile.TemporaryDirectory(prefix='hia-current-compiler-data-')
        cls.directory = Path(cls.temporary.name)
        cls.raw = compiler.prepare_compiler_manifest(str(cls.build))
        cls.value = json.loads(cls.raw)
        cls.manifest = cls.directory / 'manifest.json'
        cls.manifest.write_bytes(cls.raw)
        cls.selection = compiler.CurrentCoreCompilerSelection(str(cls.manifest), compiler._pin(cls.raw)['sha256'])
        cls.core = json.loads((cls.build / '00-prepare/projection/complete-original.core.json').read_bytes())

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def test_actual_source_objects_and_full_root_signature_are_selected_without_mapping(self):
        self.selection.check()
        self.assertEqual(self.value['source']['git_blob'], '939ff2b759465793faab3d48725ef51a84fb9028')
        self.assertEqual(self.value['signature']['param_names'], ['v0', 'v1', 'v2'])
        self.assertEqual(self.value['signature']['params'], ['readbuf', 'mutbuf', 'mutbuf'])
        self.assertEqual(self.value['signature']['returns'], ['u32'])
        self.assertEqual(self.value['signature']['effects'], ['read', 'write', 'trap'])
        self.assertEqual(len(self.selection._image), self.value['image']['bytes'])
        self.assertEqual(self.selection._image[232:234], b'\x0f\x0b')
        self.assertFalse(hasattr(self.selection, '_mapping'))
        self.assertFalse(hasattr(self.selection, '_entry'))

    def test_old_profile_and_changed_image_metadata_do_not_select(self):
        for label, field, new in (
                ('old-profile', 'profile', 'hia.current-budgeted-loop-slots.v1-linux-x86_64'),
                ('changed-image', 'image', dict(self.value['image'], sha256='0' * 64))):
            value = copy.deepcopy(self.value)
            value[field] = new
            raw = compiler._wire(value)
            path = self.directory / (label + '.json')
            path.write_bytes(raw)
            with self.subTest(label=label), self.assertRaisesRegex(ValueError, 'complete actual source and build'):
                compiler.CurrentCoreCompilerSelection(str(path), compiler._pin(raw)['sha256'])

    def test_manifest_external_pin_is_required_before_source_or_image_selection(self):
        for wrong in ('0' * 64, '', None):
            with self.subTest(value=wrong), self.assertRaises(ValueError):
                compiler.CurrentCoreCompilerSelection(str(self.manifest), wrong)

    def test_frame_input_is_dense_maximum_index_not_source_suffix_or_count(self):
        functions = {fn['name']: fn for fn in self.core['functions']}
        actual = {}
        for name in ('f15', 'f37'):
            fn = functions[name]
            names = {p['name'] for p in fn['params']}
            for block in fn['blocks']:
                names.update(p['name'] for p in block['params'])
                names.update(op['out'] for op in block['ops'] if op.get('out') is not None)
            actual[name] = (len(names), compiler.frame_bytes_from_maximum_index(len(names) - 1))
        self.assertEqual(actual, {'f15': (17, 928), 'f37': (4, 720)})
        self.assertNotEqual(compiler.frame_bytes_from_maximum_index(17), actual['f15'][1])
        self.assertEqual(self.value['frame_formula'], '(maximum_allocated_ssa_index + 2) * 16 + 640')
        for value in (True, -1, 2048):
            with self.assertRaises(ValueError):
                compiler.frame_bytes_from_maximum_index(value)

    def test_complete_result_slot_separates_abi_status_and_core_length(self):
        emitted = b'normal-bytes'
        out = emitted + bytes([compiler.OUTPUT_FILL]) * (compiler.OUTPUT_LIMIT - len(emitted))
        slots = struct.pack('<6Q', 1000, 4, 2000, compiler.OUTPUT_LIMIT, 3000, compiler.WORKSPACE_BYTES)
        observed = compiler.CurrentCoreCompilation(0, struct.pack('<Q', len(emitted)) + b'\xa5' * 8,
            b'text', b'text', out, bytes(compiler.WORKSPACE_BYTES), slots, slots)
        self.assertEqual(observed.compiled_bytes(), emitted)
        self.assertEqual(len(observed.result_slot), 16)
        self.assertEqual(observed.core_status, len(emitted))
        with self.assertRaises(ValueError):
            compiler.CurrentCoreCompilation(1, observed.result_slot, b'text', b'text', out,
                observed.workspace, slots, slots).compiled_bytes()

    def test_u32_result_cannot_hide_high_word_or_reserved_slot_writes(self):
        out, work, slots = b'\xa5' * compiler.OUTPUT_LIMIT, bytes(compiler.WORKSPACE_BYTES), bytes(48)
        for slot in (struct.pack('<Q', 1 << 32) + b'\xa5' * 8, struct.pack('<QQ', 1, 0), bytes(4)):
            with self.subTest(slot=slot.hex()), self.assertRaises(ValueError):
                compiler.CurrentCoreCompilation(0, slot, b'x', b'x', out, work, slots, slots).core_status

    def test_changed_source_slots_or_tail_do_not_become_compiled_output(self):
        out = b'X' + b'\xa5' * (compiler.OUTPUT_LIMIT - 1)
        result, work, slots = struct.pack('<Q', 1) + b'\xa5' * 8, bytes(compiler.WORKSPACE_BYTES), bytes(48)
        cases = [(b'y', slots, out), (b'x', b'\x01' + slots[1:], out),
                 (b'x', slots, out[:-1] + b'\x00')]
        for source, after, output in cases:
            with self.assertRaises(ValueError):
                compiler.CurrentCoreCompilation(0, result, b'x', source, output, work, slots, after).compiled_bytes()

    def test_no_capacity_or_correctness_claim_is_added(self):
        self.assertEqual((compiler.INPUT_LIMIT, compiler.OUTPUT_LIMIT, compiler.WORKSPACE_BYTES,
                          compiler.MAX_COMPILER_IMAGE_BYTES), (1 << 20,) * 4)
        self.assertEqual((compiler.RESULT_SLOT_BYTES, compiler.RESULT_WRITE_BYTES), (16, 8))
        for key in ('manifest_establishes_compiler_correctness', 'machine_code_refinement_proved',
                    'full_language_self_bootstrap_qualified'):
            self.assertFalse(self.value[key])
        self.assertFalse(self.selection.identity['executed_python_code_attested'])
        self.assertEqual(self.selection.identity['entry']['os_entry_action'], 'trap')


if __name__ == '__main__':
    unittest.main()
