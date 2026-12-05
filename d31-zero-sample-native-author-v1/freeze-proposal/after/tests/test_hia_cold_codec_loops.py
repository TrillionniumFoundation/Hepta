"""Development-author scope refusals and complete checked-source closure."""
import ast
from hashlib import sha256
from pathlib import Path
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_cold_document import bulk_word_document
from tools import generate_hia_cold_master_archive as archive
from tools import generate_hia_cold_qualification_driver as driver
from tools import generate_hia_seed_bulk_backend as seed
from tools.generate_hia_worker_config_json import document as seed_document
from tools.hia_cold_codec_loops import specialize
from tools import hia_cold_codec_loops as codec_loops
from tools import hia_cold_fixed_write_groups as fixed_writes

ROOT = Path(__file__).resolve().parents[1]


def original(author, function):
    with patch.object(author, 'specialize', lambda source, **kwargs: source):
        if author is driver:
            # This source-only codec view predates the separately checked
            # fixed-write layer. Its complete original bytes remain pinned.
            with patch.object(fixed_writes, 'guarded_literal_write_groups',
                              lambda source: (source, ())):
                with patch.object(codec_loops, 'guarded_word_dictionary',
                                  lambda source: source), patch.object(
                                      codec_loops, 'guarded_zero_sample_raw_miss',
                                      lambda source: source):
                    source = function()
            if sha256(source.encode()).hexdigest() != '3f37c6d525d5f96ae7bdb675aa982438d5e95c0183a2f055948ebbf0a6a67036':
                raise ValueError('complete historical unspecialized codec view differs')
            return source
        return function()


def specialized(author, function):
    source = function()
    # The native-document assertion below consumes the complete current text.
    # Only codec shape assertions use the full, source-pinned inverse here.
    return (fixed_writes.original_source(codec_loops.original_word_dictionary(
                codec_loops.original_zero_sample_raw_miss(source)))
            if author is driver else source)


def functions(source):
    return {node.name: node for node in ast.parse(source).body}


class ColdCodecLoopScopeTests(unittest.TestCase):
    def test_all_four_native_sources_are_reproducible(self):
        for name, source, document in [('cold_master_archive', archive.source(), bulk_word_document),
                                       ('cold_qualification_driver', driver.policy_source(), driver.document)]:
            self.assertEqual(render_assembly(document(source, name)).encode(),
                             (ROOT / 'examples/hia_bootstrap' / (name + '.hepta')).read_bytes())
        for division, name in [(False, 'seed_bulk_backend'), (True, 'seed_div_bulk_backend')]:
            self.assertEqual(render_assembly(seed_document(seed.program(division=division), name)).encode(),
                             (ROOT / 'examples/hia_bootstrap' / (name + '.hepta')).read_bytes())

    def test_changed_workspace_or_decoder_domain_is_not_silently_specialized(self):
        baseline = original(driver, driver.policy_source)
        cases = [
            ('length(w) != 4194304', 'length(w) != 4194303'),
            ('length(o) != 128', 'length(o) != 129'),
            ('encoded > 65536', 'encoded > 65537'),
            ('size > 65504', 'size > 65505'),
            ('distance == 0 or distance > out', 'distance > out'),
            ('payload != encoded - 32', 'payload != encoded - 31'),
            ('distance != 0 and to >= source', 'distance >= 0 and to >= source'),
            ('3276800', '3276808'),
            ('pos + count * 8 + 8 <= size', 'pos + count * 8 <= size'),
            ('700000 + i', '700008 + i'),
        ]
        for before, after in cases:
            with self.subTest(before=before):
                self.assertIn(before, baseline)
                with self.assertRaises(ValueError):
                    specialize(baseline.replace(before, after), packing=True)

    def test_other_actor_logic_and_all_original_decoder_tests_stay_equal(self):
        for author, function, packing in [(archive, archive.source, False),
                                           (driver, driver.policy_source, True)]:
            before = functions(original(author, function))
            after = functions(specialized(author, function))
            self.assertEqual(set(before), set(after))
            changed = {'unpack_chunk', 'copy_forward'}
            if packing:
                changed.update(('pack_chunk_rle', 'pack_lz', 'pack_chunk', 'chunk_equal'))
            for name in before.keys() - changed:
                self.assertEqual(ast.dump(before[name]), ast.dump(after[name]), name)
            for name in ('unpack_chunk', 'copy_forward'):
                old_tests = [ast.dump(node.test) for node in ast.walk(before[name]) if isinstance(node, ast.If)]
                new_tests = [ast.dump(node.test) for node in ast.walk(after[name]) if isinstance(node, ast.If)]
                self.assertEqual(old_tests, new_tests, name)
            self.assertEqual([ast.dump(node) for node in before['copy_forward'].body[1:]],
                             [ast.dump(node) for node in after['copy_forward'].body[1:]])


if __name__ == '__main__':
    unittest.main()
