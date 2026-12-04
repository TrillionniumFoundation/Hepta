"""Private complete VM word helpers preserve their full original semantics."""
import ast
from hashlib import sha256
from pathlib import Path
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_scalar_reference as scalar
from tools import generate_hia_owned_reference as owned
from tools import generate_hia_cold_export_reference_vm as export
from tools.hia_reference_word_memory import guarded_support


ROOT = Path(__file__).resolve().parents[1]
PROFILES = (
    (scalar, 'scalar_reference', 38019,
     '149304625230b1604a2f1f37135342a98d5247a5819321bbc4902f48c201dedb',
     192296, '44d8be8654fb415d3426f0d82f4812d8b1d5ceaf1cfaf627a016cab42fd7c999'),
    (owned, 'owned_reference', 57135,
     '9a95aa48da156783b6034dbb7f17ab87c23926b9e2620ac9c4a0e4b3828b92a0',
     285394, '5106673b05282dab7db39a5af431699de2e978ee6197c9291089fa616e872dbe'),
    (export, 'cold_export_reference_vm', 57135,
     'b3a33dd7ece571e9cab46f792f571e141e2be9b32cc897bc310193059f816268',
     285403, '8f4b483eb94d8c67962317be8fe564dfe9d1b786f4d37c40cdf91075ccfda160'),
)


class ReferenceWordMemoryTests(unittest.TestCase):
    def test_complete_original_authors_and_generated_hia_are_recoverable(self):
        for module, role, size, digest, hia_size, hia_digest in PROFILES:
            with self.subTest(role=role):
                source = module.source_program(word_memory=False).encode()
                self.assertEqual((len(source), sha256(source).hexdigest()), (size, digest))
                hia = render_assembly(module.document(word_memory=False)).encode()
                self.assertEqual((len(hia), sha256(hia).hexdigest()), (hia_size, hia_digest))

    def test_public_scalar_default_is_unchanged_and_private_products_match(self):
        self.assertEqual(scalar.source_program(), scalar.source_program(word_memory=False))
        for module, role, *_ in PROFILES:
            with self.subTest(role=role):
                self.assertEqual(render_assembly(module.document()).encode(),
                                 (ROOT / 'examples/hia_bootstrap' / (role + '.hepta')).read_bytes())
        for module in (owned, export):
            self.assertEqual(module.source_program(), module.source_program(word_memory=True))

    def test_only_three_helpers_change_and_original_fallback_is_complete(self):
        for module in (owned, export):
            original = {node.name: node for node in ast.parse(module.source_program(word_memory=False)).body}
            current = {node.name: node for node in ast.parse(module.source_program()).body}
            self.assertEqual(original.keys(), current.keys())
            changed = {name for name in original if ast.dump(original[name]) != ast.dump(current[name])}
            self.assertEqual(changed, {'uint', 'get', 'write'})
            for name in changed:
                self.assertEqual([ast.dump(node) for node in current[name].body[1:]],
                                 [ast.dump(node) for node in original[name].body])
                self.assertIsInstance(current[name].body[0], ast.If)
                self.assertEqual(current[name].body[0].orelse, [])
            expected = {
                'uint': 'size == 8 and within(length(s), at, 8) == 1',
                'get': 'within(length(w), at, 8) == 1',
                'write': 'size == 8 and within(length(o), at, 8) == 1',
            }
            for name, expression in expected.items():
                self.assertEqual(ast.dump(current[name].body[0].test),
                                 ast.dump(ast.parse(expression, mode='eval').body))
            # This comparison includes every tick, resource, bounds, lifetime,
            # overlap and packet operation in the complete original VM.
            for name in original.keys() - changed:
                self.assertEqual(ast.dump(original[name]), ast.dump(current[name]))

    def test_successor_requires_complete_original_support_bytes(self):
        support = '\ndef within(' + scalar.STATIC_SOURCE.split('\ndef within(', 1)[1]
        guarded_support(support)
        for invalid in (None, b'', support + '\n', support.replace('return 1', 'return 0', 1),
                        support + support, support.replace('i = i + 1', 'i = i + 2', 1)):
            with self.subTest(invalid=repr(invalid)[:80]):
                with self.assertRaises(ValueError):
                    guarded_support(invalid)
        with patch.object(scalar, 'STATIC_SOURCE', scalar.STATIC_SOURCE.replace(
                'def within(size:u64', 'def within(size:u32', 1)):
            for module in (owned, export):
                with self.assertRaises(ValueError):
                    module.source_program()

    def test_profile_requires_an_exact_boolean(self):
        for module, *_ in PROFILES:
            for invalid in (None, 0, 1, '', 'true', [], {}):
                with self.subTest(module=module.__name__, invalid=invalid):
                    with self.assertRaises(ValueError):
                        module.source_program(word_memory=invalid)
                    with self.assertRaises(ValueError):
                        module.document(word_memory=invalid)


if __name__ == '__main__':
    unittest.main()
