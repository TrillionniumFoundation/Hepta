"""Exact private decoder rewrite scope; native differential is retained separately."""
import ast
from copy import deepcopy
import unittest
from unittest.mock import patch

from tools import generate_hia_cold_master_archive as archive
from tools import generate_hia_cold_qualification_driver as driver
from tools import hia_cold_codec_loops as codec


def without_checked_copies(function, *, word_store_enabled=True):
    """Invert only the two exact additions, preserving every previous assertion."""
    expected = {
        'amount <= distance': '''if amount <= distance:
    move_within(w, 940000 + out, 940000 + out - distance, amount)
else:
    copy_forward(w, 940000 + out, 940000 + out - distance, amount, distance)
''',
        'amount < 8': '''if amount < 8:
    mask = (1 << (amount * 8)) - 1
    preserved = word_load(w, 940000 + out) & (mask ^ 18446744073709551615)
    word_store(w, 940000 + out, preserved | (word_load(w, pos) & mask))
else:
    move_within(w, 940000 + out, pos, amount)
''',
    }
    counts = {key: 0 for key in expected}

    class Restore(ast.NodeTransformer):
        def visit_If(self, node):
            condition = ast.unparse(node.test)
            if condition in expected:
                if ast.dump(node) != ast.dump(ast.parse(expected[condition]).body[0]):
                    raise AssertionError('private checked copy differs: ' + condition)
                counts[condition] += 1
                return deepcopy(node.orelse[0])
            return self.generic_visit(node)

    restored = Restore().visit(deepcopy(function))
    required = {'amount <= distance': 1, 'amount < 8': int(word_store_enabled)}
    if counts != required:
        raise AssertionError(('private copy path set differs', counts, required))
    return restored


def functions(source):
    return {node.name: node for node in ast.parse(source).body}


class ColdCheckedCopyScopeTests(unittest.TestCase):
    def test_inverse_retains_every_previous_actor_function_and_guard(self):
        for author, make_source, word in (
                (archive, archive.source, True),
                (driver, driver.policy_source, True),
                (driver, lambda: driver.policy_source(word=False), False)):
            with self.subTest(author=author.__name__, word=word):
                with patch.object(codec, 'decoder_disjoint_copies', lambda function, **kwargs: function):
                    before = functions(make_source())
                after = functions(make_source())
                self.assertEqual(set(before), set(after))
                after['unpack_chunk'] = without_checked_copies(after['unpack_chunk'], word_store_enabled=word)
                for name in before:
                    self.assertEqual(ast.dump(before[name]), ast.dump(after[name]), name)

    def test_word_store_capability_is_not_added_to_the_original_nonword_profile(self):
        for word in (False, True):
            source = driver.policy_source(word=word)
            calls = [node.func.id for node in ast.walk(functions(source)['unpack_chunk'])
                     if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)]
            self.assertEqual(calls.count('word_store'), int(word))
            if not word:
                self.assertNotIn('word_store', [node.func.id for node in ast.walk(ast.parse(source))
                                                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)])

    def test_changed_original_range_or_entry_checks_are_refused(self):
        with patch.object(driver, 'specialize', lambda source, **kwargs: source):
            original = driver.policy_source()
        changes = (
            ('length(w) != 4194304', 'length(w) != 4194303'),
            ('length(o) != 128', 'length(o) != 129'),
            ('encoded > 65536', 'encoded > 65537'),
            ('size > 65504', 'size > 65505'),
            ('distance == 0 or distance > out', 'distance > out'),
            ('amount > size - out', 'amount >= size - out'),
            ('payload != encoded - 32', 'payload != encoded - 31'),
            ('940000 + out - distance', '940001 + out - distance'),
        )
        for before, after in changes:
            with self.subTest(before=before):
                self.assertIn(before, original)
                with self.assertRaises(ValueError):
                    codec.specialize(original.replace(before, after), packing=True)

    def test_inverse_refuses_changed_copy_direction_mask_and_extra_branch(self):
        node = functions(archive.source())['unpack_chunk']
        source = ast.unparse(node)
        mutations = (
            ('amount <= distance', 'amount < distance'),
            ('amount < 8', 'amount <= 8'),
            ('940000 + out - distance', '940000 + out + distance'),
            ('mask ^ 18446744073709551615', 'mask ^ 18446744073709551614'),
            ('word_load(w, pos) & mask', 'word_load(w, pos) | mask'),
        )
        for before, after in mutations:
            with self.subTest(before=before):
                self.assertIn(before, source)
                with self.assertRaises(AssertionError):
                    without_checked_copies(ast.parse(source.replace(before, after)).body[0])


if __name__ == '__main__':
    unittest.main()
