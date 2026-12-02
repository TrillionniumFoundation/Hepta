"""Actual straight word authoring, unchanged prior controls and independent VM."""
import ast
from hashlib import sha256
from pathlib import Path
import struct
import unittest

from tests import test_hia_slot_fixed_words as retained
from tools import generate_hia_slot_operations as generator

ROOT = Path(__file__).resolve().parents[1]
METHOD_PINS = {'test_00_exact_source_inverse_full_generation_and_original_profile': {'bytes': 1339, 'sha256': 'd5b9ccb93c369cc7c4f91c8168c09c1af197b015d6fe0259700474a784e49695'}, 'test_01_all_270_actual_old_and_new_helper_outcomes_and_partial_buffers': {'bytes': 1004, 'sha256': '4500acf296856321521a6c913b51f6a9b810bd221de1181590e4e1ff13655e93'}, 'test_02_all_41_internal_borrow_and_argument_shape_outcomes': {'bytes': 1103, 'sha256': 'cb7fc7f0336981c808727241b2f01887313dde618bb74658ed5e7a0a972de823'}, 'test_03_all_360_complete_packet_outcomes_across_fifteen_modes': {'bytes': 3774, 'sha256': '9b2a10bd98556cbfc36280c9c8c0d26d6ff265f3d89b76b4bc61a51c73d8ba95'}, 'test_04_complete_generator_relation_refuses_unregistered_whole_sources': {'bytes': 830, 'sha256': '423f4b8a70bfde637e2d6f4dd23764ff0b9ca0efb7f4b9c1f71f4f81c296a163'}}


class SlotStraightWordSourceTests(unittest.TestCase):
    def test_complete_prior_authoring_and_five_original_control_methods_remain_exact(self):
        raw = (ROOT / retained.GENERATOR).read_bytes()
        prior = retained._retained_word_generator(raw)
        self.assertEqual(len(prior), 30910)
        self.assertEqual(sha256(prior).hexdigest(),
                         'c3ce37889a33686be4fe89f2d23428b2556ed2f28172aa4b05ffdcdb3ff21909')
        source = (ROOT / 'tests/test_hia_slot_fixed_words.py').read_text()
        methods = {node.name: ast.get_source_segment(source, node).encode()
                   for node in ast.walk(ast.parse(source))
                   if isinstance(node, ast.FunctionDef) and node.name.startswith('test_')}
        self.assertEqual(set(methods), set(METHOD_PINS))
        for name, value in methods.items():
            self.assertEqual({'bytes': len(value), 'sha256': sha256(value).hexdigest()},
                             METHOD_PINS[name], name)
        self.assertEqual((ROOT / retained.GENERATOR).read_bytes(), raw)

    def test_unknown_current_authoring_cannot_borrow_complete_prior_identity(self):
        raw = (ROOT / retained.GENERATOR).read_bytes()
        for changed in (raw + b'\n', raw[:-1], b'X' + raw[1:], bytearray(raw), None):
            with self.subTest(kind=type(changed).__name__), self.assertRaises(AssertionError):
                retained._retained_word_generator(changed)

    def test_actual_independent_VM_uses_fewer_steps_for_same_thirty_entries(self):
        from hepta.hia_agent_assembly import assemble_program, render_assembly
        from hepta.hia_program_runtime_prepared import prepare_runtime_program
        from hepta.hia_program_runtime import _Owner, _View
        from tests.hia_independent_vm import IndependentMachine
        raw = (ROOT / retained.GENERATOR).read_bytes()
        prior = retained._retained_word_generator(raw)
        namespace = {'__name__': '_hia_slot_complete_reviewed_v9',
                     '__file__': str(ROOT / retained.GENERATOR), '__package__': None}
        exec(compile(prior, str(ROOT / retained.GENERATOR), 'exec'), namespace)
        documents = (namespace['document'](), generator.document())
        programs = tuple(prepare_runtime_program(assemble_program(render_assembly(doc).encode()))
                         for doc in documents)
        native = (ROOT / generator.SOURCE_NAME).read_bytes()
        self.assertEqual(render_assembly(documents[1]).encode(), native)
        def invoke(program, buffers):
            owners = [_Owner(index + 1, bytearray(value)) for index, value in enumerate(buffers)]
            machine = IndependentMachine(program, 4_000_000, 16 << 20, None, 128)
            values = machine.invoke(machine.functions['f0'],
                                    [_View(owner, index != 0) for index, owner in enumerate(owners)])
            return (tuple(values), tuple(bytes(owner.data) for owner in owners), machine.resources()), machine.steps
        counts, ticks = 0, [0, 0]
        for mode in range(1, 16):
            request = struct.pack('<16Q', generator.REQUEST_MAGIC, 0, 0, 0, 0, mode, 17, 23, *([0] * 8))
            buffers = (request, b'X' * 96, bytes(192))
            old, old_steps = invoke(programs[0], buffers)
            new, new_steps = invoke(programs[1], buffers)
            self.assertEqual(new, old)
            self.assertLess(new_steps, old_steps)
            ticks[0] += old_steps
            ticks[1] += new_steps
            counts += 1
            state = old[1][2]
            words = struct.unpack('<24Q', state)
            claim = struct.pack('<16Q', generator.REQUEST_MAGIC, 1, words[4], words[3],
                                0, mode, 17, 23, *([0] * 8))
            old, old_steps = invoke(programs[0], (claim, b'X' * 96, state))
            new, new_steps = invoke(programs[1], (claim, b'X' * 96, state))
            self.assertEqual(new, old)
            self.assertLess(new_steps, old_steps)
            ticks[0] += old_steps
            ticks[1] += new_steps
            counts += 1
        self.assertEqual(counts, 30)
        self.assertLess(ticks[1], ticks[0])
        self.assertEqual((ROOT / generator.SOURCE_NAME).read_bytes(), native)
        self.assertEqual((ROOT / retained.GENERATOR).read_bytes(), raw)
