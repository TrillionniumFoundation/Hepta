"""Guard the optional closed-component lowering without changing public lowering."""
import ast
import unittest

from tools.generate_hia_system_jobctl_request import compact_component_source


ALIASES = '''
def get(w:mutbuf, at:u64) -> u64:
    return word_load(w, at)
def put(w:mutbuf, at:u64, value:u64) -> u64:
    word_store(w, at, value)
    return 0
def getn(w:mutbuf, at:u64, size:u64) -> u64:
    if size == 8:
        return word_load(w, at)
    value = 0
    index = 0
    while index < size:
        value = value | (byte(w, at + index) << (8 * index))
        index = index + 1
    return value
'''
ENTRY = '''def entry(w:mutbuf) -> u64:
    put(w, 16, get(w, 0))
    return getn(w, 8, 8)
'''


class ClosedJobctlComponentTests(unittest.TestCase):
    def lower(self, entry=ENTRY, tail=ALIASES):
        return ast.parse(compact_component_source(entry + tail, 'entry'))

    def names(self, tree):
        return [node.name for node in tree.body]

    def test_exact_word_aliases_keep_argument_order(self):
        tree = self.lower()
        self.assertEqual(self.names(tree), ['entry'])
        expected = ast.parse('''def entry(w:mutbuf) -> u64:
    word_store(w, 16, word_load(w, 0))
    return word_load(w, 8)
''')
        self.assertEqual(ast.dump(tree), ast.dump(expected))

    def test_value_context_put_preserves_zero_result_and_one_effect(self):
        tree = self.lower('''def entry(w:mutbuf) -> u64:
    return get(w, put(w, 8, 3))
''')
        self.assertEqual(self.names(tree), ['entry', 'put'])
        expected = ast.parse('word_load(w, put(w, 8, 3))', mode='eval').body
        self.assertEqual(ast.dump(tree.body[0].body[0].value), ast.dump(expected))
        self.assertEqual(ast.dump(tree.body[1]), ast.dump(ast.parse(ALIASES).body[1]))

    def test_narrow_and_dynamic_reads_keep_original_branch(self):
        tree = self.lower('''def entry(w:mutbuf) -> u64:
    return getn(w, 0, 7) + getn(w, 8, get(w, 24))
''')
        self.assertEqual(self.names(tree), ['entry', 'getn'])
        self.assertEqual(ast.dump(tree.body[1]), ast.dump(ast.parse(ALIASES).body[2]))

    def test_recursive_reachable_function_and_order_survive(self):
        extra = '''def keep(w:mutbuf, left:u64) -> u64:
    if left == 0:
        return get(w, 0)
    return keep(w, left - 1)
def unused(w:mutbuf) -> u64:
    return getn(w, 0, 7)
'''
        tree = self.lower('def entry(w:mutbuf) -> u64:\n    return keep(w, 3)\n', ALIASES + extra)
        self.assertEqual(self.names(tree), ['entry', 'keep'])
        self.assertEqual(tree.body[1].body[1].value.func.id, 'keep')

    def test_source_string_is_preserved(self):
        source = ENTRY + ALIASES
        original = source.encode()
        first = compact_component_source(source, 'entry')
        self.assertEqual(source.encode(), original)
        self.assertEqual(compact_component_source(source, 'entry'), first)

    def test_changed_get_alias_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'word alias changed: get'):
            self.lower(tail=ALIASES.replace('return word_load(w, at)', 'return word_load(w, at) + 1', 1))

    def test_changed_put_result_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'word alias changed: put'):
            self.lower(tail=ALIASES.replace('    return 0\ndef getn', '    return 1\ndef getn', 1))

    def test_changed_eight_byte_branch_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'eight-byte read branch changed'):
            self.lower(tail=ALIASES.replace('if size == 8:', 'if size == 7:'))

    def test_primitive_shadowing_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'primitives must not be shadowed'):
            self.lower(tail=ALIASES + 'def word_load(w:mutbuf, at:u64) -> u64:\n    return 0\n')

    def test_local_alias_shadowing_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'locally shadowed'):
            self.lower('def entry(w:mutbuf) -> u64:\n    get = 1\n    return get\n')

    def test_function_value_cannot_hide_a_reachable_function(self):
        with self.assertRaisesRegex(ValueError, 'function used as a value: get'):
            self.lower('def entry(w:mutbuf) -> u64:\n    alias = get\n    return 0\n')

    def test_wrong_entry_or_duplicate_definition_is_rejected(self):
        for source, entry in ((ENTRY + ALIASES, 'get'), (ENTRY + ALIASES + ENTRY, 'entry')):
            with self.subTest(entry=entry), self.assertRaisesRegex(ValueError, 'entry or function identity'):
                compact_component_source(source, entry)


if __name__ == '__main__':
    unittest.main()
