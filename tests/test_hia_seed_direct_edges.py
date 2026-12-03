"""Independent parallel-assignment oracles for the bounded edge transform."""
from pathlib import Path
import ast
import copy
import itertools
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_worker_config_json import document
from tools.generate_hia_seed_cold_endian_shift_backend import word_read_program as endian_parent, program as endian
from tools.generate_hia_seed_cold_bulk_word_backend import word_read_program as bulk_parent, program as bulk
from tools.hia_seed_direct_edges import DIRECT_EDGE, direct_edge_program

ROOT = Path(__file__).resolve().parents[1]


def emitted_moves(slots):
    """Observe generated moves; the oracle applies tuple assignment separately."""
    instructions = []
    def word(source, offset):
        assert offset % 8 == 0 and 0 <= offset // 8 < len(source)
        return source[offset // 8]
    scope = {
        'readbuf': object, 'mutbuf': object, 'u64': int,
        'word': word,
        'value_load': lambda o, w, reg, slot: instructions.append(('load', reg, slot)),
        'value_save': lambda o, w, reg, slot: instructions.append(('save', reg, slot)),
    }
    exec(compile(ast.parse(DIRECT_EDGE), '<bounded-direct-edge-test>', 'exec'), scope)
    accepted = scope['copy_injective_edge'](slots, None, None, 0, len(slots))
    count = max([len(slots), *slots], default=0) + 2
    initial = [('original-slot', slot) for slot in range(count)]
    actual, registers = list(initial), {}
    for operation, reg, slot in instructions:
        if operation == 'load':
            registers[reg] = actual[slot]
        else:
            actual[slot] = registers[reg]
    return accepted, instructions, initial, actual


class DirectEdgeTests(unittest.TestCase):
    def assert_mapping(self, slots):
        accepted, instructions, initial, actual = emitted_moves(slots)
        internal = [slot for slot in slots if slot < len(slots)]
        expected = len(internal) == len(set(internal))
        self.assertEqual(accepted, int(expected))
        if expected:
            self.assertEqual(actual, [initial[slot] for slot in slots] + initial[len(slots):])
        else:
            self.assertEqual(instructions, [])
            self.assertEqual(actual, initial)

    def test_exhaustive_small_parallel_assignments(self):
        for count in range(6):
            for slots in itertools.product(range(count + 2), repeat=count):
                self.assert_mapping(slots)

    def test_complete_64_bit_visit_masks_and_external_sharing(self):
        for count in (1, 2, 3, 4, 16, 31, 32, 63, 64):
            identity = list(range(count))
            examples = [identity, identity[::-1], identity[1:] + identity[:1],
                        list(range(1, count)) + [2047],
                        [2047] + list(range(count - 1)), [2047] * count]
            if count >= 4:
                examples.append([1, 0, 3, 2047] + identity[4:])
            for slots in examples:
                self.assert_mapping(slots)

    def test_internal_fanout_refuses_before_emitting_any_move(self):
        for count in (2, 3, 16, 63, 64):
            for duplicate in (0, count - 1):
                slots = list(range(count))
                slots[0] = slots[1] = duplicate
                self.assert_mapping(slots)

    def test_checked_in_profiles_and_complete_original_inverse(self):
        for profile, parent, current, entry in (
            ('endian-shift', endian_parent, endian, 'seed_cold_endian_shift_backend'),
            ('bulk-word', bulk_parent, bulk, 'seed_cold_bulk_word_backend'),
        ):
            before = ast.parse(parent())
            after = ast.parse(current())
            inverse = copy.deepcopy(after)
            self.assertEqual(inverse.body.pop().name, 'copy_injective_edge')
            edge = next(node for node in inverse.body if node.name == 'edge')
            self.assertIsInstance(edge.body.pop(0), ast.If)
            self.assertEqual(ast.dump(inverse), ast.dump(before), profile)
            rendered = render_assembly(document(current(), entry)).encode()
            self.assertEqual(rendered, (ROOT / 'examples/hia_bootstrap' / (entry + '.hepta')).read_bytes())

    def test_changed_parent_unknown_profile_and_reapplication_refuse(self):
        for profile, parent in [('endian-shift', endian_parent), ('bulk-word', bulk_parent)]:
            original = parent()
            for source, selected in ((original + '\n', profile),
                                     (original.replace('def edge(', 'def other_edge('), profile),
                                     (original, 'unknown'),
                                     (direct_edge_program(original, profile=profile), profile)):
                with self.assertRaises(ValueError):
                    direct_edge_program(source, profile=selected)


# Authenticate the actual composition before this historical inverse.
from tools.hia_seed_endian_test_bridge import bind_original_inverse
bind_original_inverse(DirectEdgeTests, 'direct-edge')


if __name__ == '__main__':
    unittest.main()
