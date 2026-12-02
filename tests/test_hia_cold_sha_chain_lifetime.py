"""Preserve the original Core parameter limit while scheduling cold SHA."""
import ast
from pathlib import Path
import unittest
from unittest import mock

from tools import generate_hia_cold_sha_alias as author


class ColdShaChainLifetimeTests(unittest.TestCase):
    def before_static_schedule(self):
        with mock.patch.object(author, 'static_schedule_blocks', side_effect=lambda module: module):
            return ast.parse(author.nonalias_source())

    def test_generated_source_fits_original_core_parameters(self):
        document = author.document(author.nonalias_source(), 'cold_sha256_nonalias')
        self.assertTrue(all(len(function['params']) <= 16 for function in document['functions']))
        for function in document['functions']:
            for block in function['blocks']:
                with self.subTest(function=function['name'], block=block['id']):
                    self.assertLessEqual(len(block['params']), 16)
        expected = Path(author.ROOT) / 'examples/hia_bootstrap/cold_sha256_nonalias.hepta'
        self.assertEqual(author.render_assembly(document).encode(), expected.read_bytes())

    def test_additional_prefix_chain_write_is_refused(self):
        for offset in (1024, 1080):
            with self.subTest(offset=offset):
                module = self.before_static_schedule()
                compression = next(node for node in module.body if node.name == 'compress')
                schedule = next(node for node in compression.body if isinstance(node, ast.While))
                compression.body.insert(compression.body.index(schedule) + 1,
                                        ast.parse(f'word_store(w, {offset}, 0)').body[0])
                with self.assertRaises(AssertionError):
                    author.static_schedule_blocks(module)

    def test_schedule_redirected_to_chain_slots_is_refused(self):
        module = self.before_static_schedule()
        compression = next(node for node in module.body if node.name == 'compress')
        schedule = next(node for node in compression.body if isinstance(node, ast.While))
        assignment = next(node for node in schedule.body if isinstance(node, ast.Assign)
                          and node.targets[0].id == 'schedule_at')
        assignment.value = ast.parse('1024 + i * 8', mode='eval').body
        with self.assertRaises(AssertionError):
            author.static_schedule_blocks(module)


if __name__ == '__main__':
    unittest.main()
