"""Finite ELF layout controls; these do not execute a native release product."""
import struct
import unittest

from tools.generate_hia_current_collection_release import CollectionRecipe


def evaluate(recipe, result):
    values = {}
    for operation, identity, args, payload in recipe.nodes:
        if operation == 12: value = payload
        elif operation == 16: value = b''.join(values[x] for x in args)
        elif operation == 17: value = struct.pack('<Q', len(values[args[0]]))
        elif operation == 15: value = values[args[0]][args[1]:args[1] + args[2]]
        elif operation == 8:
            if values[args[0]] != values[args[1]]: raise AssertionError('complete finite byte comparison failed')
            continue
        else: raise AssertionError('unexpected finite layout operation')
        values[identity] = value
    return values[result]


class CollectionLayoutControls(unittest.TestCase):
    def prefix(self):
        value = bytearray(208); value[:7] = b'\x7fELF\x02\x01\x01'
        for at in (180, 188, 196): value[at - 1] = 0xe8
        return bytes(value)

    def test_repeated_policy_calls_and_complete_elf_bytes(self):
        recipe = CollectionRecipe(); first = b'POLICY'; second = b'DIGEST'
        parts = (recipe.literal(first), recipe.literal(second)); prefix = self.prefix()
        result = recipe.expected_collection_elf(prefix, {'initial': 180, 'policy': 188, 'sha': 196},
                   (('initial', 0), ('policy', 0), ('sha', 1)), parts)
        actual = evaluate(recipe, result); expected = bytearray(prefix + first + second)
        for at in (96, 104): struct.pack_into('<Q', expected, at, len(expected))
        for at, target in ((180, 208), (188, 208), (196, 208 + len(first))):
            struct.pack_into('<i', expected, at, target - at - 4)
        self.assertEqual(actual, bytes(expected))

    def test_target_outside_complete_image_domain_rejected(self):
        recipe = CollectionRecipe()
        with self.assertRaises(ValueError):
            recipe.expected_collection_elf(self.prefix(), {'policy': 180}, (('policy', 1),), (recipe.literal(b'x'),))

    def test_call_hole_without_opcode_rejected(self):
        recipe = CollectionRecipe()
        with self.assertRaises(ValueError):
            recipe.expected_collection_elf(self.prefix(), {'policy': 184}, (('policy', 0),), (recipe.literal(b'x'),))

    def test_overlapping_call_displacements_rejected(self):
        recipe = CollectionRecipe()
        with self.assertRaises(ValueError):
            recipe.expected_collection_elf(self.prefix(), {'a': 180, 'b': 180},
                                            (('a', 0), ('b', 0)), (recipe.literal(b'x'),))


if __name__ == '__main__': unittest.main()
