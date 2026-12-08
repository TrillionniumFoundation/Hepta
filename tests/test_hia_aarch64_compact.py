from __future__ import annotations

import ast
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost_aarch64 as original
from tools.generate_hia_selfhost_aarch64_compact import (
    document, memory_selector_domain, inline_eight_byte_wrapper, compact_literal_calls,
)
from tools.build_hia_aarch64_compact_selfbootstrap import changed_source, SOURCE_FILES
from tools import qualify_hia_aarch64_android_compact as target
from tools.hia_aarch64_compact_profile import profile_value, execution_profile, IMAGE_BYTES, PACK_BYTES
from tools.qualify_hia_aarch64_compact_selectors import decode_constant, memory_effect, moves_cost
from tools.qualify_hia_aarch64_compact_codegen import mutated_codegen
from tools.qualify_hia_aarch64_compact_finite import (
    capture_host_environment, verify_results, read_committed_entry, ENTRY_SOURCE,
)

ROOT = Path(__file__).resolve().parents[1]


class CompactAuthorControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program, cls.proof = document()
        cls.raw = render_assembly(cls.program).encode()

    def test_complete_source_and_original_marker_fit_original_limits(self):
        self.assertEqual(self.raw, (ROOT / 'examples/hia_bootstrap/selfhost_aarch64_compact.hepta').read_bytes())
        self.assertEqual(self.proof['counts'], {'functions': 127, 'blocks': 1535, 'operations': 8128})
        changed = changed_source(self.raw)
        self.assertEqual(changed.count(b'\nfn '), 128)
        self.assertEqual(changed.count(b'\nblock '), 1536)
        self.assertLessEqual(len(changed), IMAGE_BYTES)
        self.assertEqual(self.proof['function_names']['wrapper'], 'f13')
        self.assertFalse(self.proof['full_cold_qualified'])

    def test_complete_memory_call_domain_is_literal_and_closed(self):
        proof = self.proof['memory_selector_precondition']
        self.assertEqual(len(proof['calls']), 29)
        self.assertEqual({row['opcode'] for row in proof['calls']}, {137, 139, 141})
        self.assertFalse(proof['outside_domain_effect_equivalence_claimed'])
        for text in ('mem(o,w,140,0,5,0)', 'mem(o,w,x,0,5,0)',
                     'mem(o,w,True,0,5,0)', 'alias = mem'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                memory_selector_domain(ast.parse('def f(o,w,x):\n    ' + text).body)

    def test_only_exact_eight_byte_wrapper_is_removed(self):
        text = '''def emit8(o:mutbuf, w:mutbuf, x:u64) -> u64:
    return emit_bytes(o, w, x, 8)
def caller(o:mutbuf, w:mutbuf, x:u64) -> u64:
    return emit8(first(o), second(w), third(x))
'''
        nodes, proof = inline_eight_byte_wrapper(ast.parse(text).body)
        self.assertEqual([n.name for n in nodes], ['caller'])
        self.assertEqual(ast.unparse(nodes[0].body[0].value), 'emit_bytes(first(o), second(w), third(x), 8)')
        self.assertEqual(proof['expanded_calls'], 1)
        for altered in (text.replace('x, 8)', 'x, 4)'), text.replace('third(x))', 'third(x), 8)')):
            with self.assertRaises(ValueError):
                inline_eight_byte_wrapper(ast.parse(altered).body)

    def test_literal_pair_preserves_two_original_emit_calls(self):
        nodes = ast.parse('''def f(o,w,x):
    emit4(o,w,1)
    emit4(o,w,2)
    emit4(o,w,x)
    emit4(o,w,3)
''').body
        proof = compact_literal_calls(nodes)
        self.assertEqual(proof['paired_calls'], 1)
        self.assertTrue(proof['exact_original_emit4_calls_restored_by_expansion'])
        self.assertEqual(ast.unparse(nodes[0].body[1]), 'emit4(o, w, x)')
        self.assertEqual(self.proof['literal_pair_abbreviation']['paired_calls'], 94)

    def test_codegen_mutation_requires_unique_retained_wrapper_owner(self):
        mutated = mutated_codegen(self.raw)
        self.assertEqual(mutated.replace(b'{"value":3506521087}', b'{"value":3506504703}'), self.raw)
        for altered in (self.raw.replace(b'fn f13(', b'fn f999(', 1),
                        self.raw + b'{"value":3506504703}',
                        self.raw.replace(b'{"value":3506504703}', b'{"value":3506504704}')):
            with self.assertRaises(ValueError):
                mutated_codegen(altered)

    def test_retained_adapter_algorithm_is_exact(self):
        old = ast.parse((ROOT / 'tools/generate_hia_flat_cli_aarch64_host4.py').read_text())
        new = ast.parse((ROOT / 'tools/generate_hia_flat_cli_aarch64_compact.py').read_text())
        functions = lambda module: {n.name: ast.dump(n, include_attributes=False)
                                     for n in module.body if isinstance(n, ast.FunctionDef)}
        left, right = functions(old), functions(new)
        for name in ('template', 'frame', 'inspect_executable', 'source_program'):
            self.assertEqual(left[name], right[name], name)
        self.assertEqual(IMAGE_BYTES, 1048576)
        self.assertEqual(PACK_BYTES, IMAGE_BYTES + 32)


class CompactAdmissionControls(unittest.TestCase):
    def test_finite_entry_rejects_altered_shim_with_its_own_valid_hash(self):
        committed = (ROOT / ENTRY_SOURCE).read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            entry = Path(directory) / 'entry.S'
            entry.write_bytes(committed)
            self.assertEqual(read_committed_entry(ROOT, entry, sha256(committed).hexdigest(), target), committed)
            altered = committed.replace(b'mov x0, #4', b'mov x0, #3', 1)
            self.assertNotEqual(altered, committed)
            entry.write_bytes(altered)
            with self.assertRaisesRegex(ValueError, 'exact committed resource shim'):
                read_committed_entry(ROOT, entry, sha256(altered).hexdigest(), target)

    def manifest(self):
        return {'schema': 'hepta.hia.aarch64-compact-selfbootstrap-seeds.v1', 'payload': {},
            'source_manifest': {name: {'bytes': 1, 'sha256': '0' * 64} for name in SOURCE_FILES},
            'profile': profile_value(), 'execution_profile': execution_profile()}

    def test_manifest_rejects_dropped_source_and_profile_aliases(self):
        value = self.manifest()
        target.assert_manifest_domain(value)
        cases = []
        bad = deepcopy(value); bad['source_manifest'].pop(next(iter(bad['source_manifest']))); cases.append(bad)
        bad = deepcopy(value); bad['profile']['image_bytes'] = 4 << 20; cases.append(bad)
        bad = deepcopy(value); bad['profile']['original_one_mib_profile_qualified'] = 0; cases.append(bad)
        bad = deepcopy(value); bad['execution_profile']['core_dumpable'] = 0; cases.append(bad)
        bad = deepcopy(value); bad['profile']['undeclared'] = False; cases.append(bad)
        for bad in cases:
            with self.assertRaises(ValueError):
                target.assert_manifest_domain(bad)

    def test_payload_rejects_oversize_boolean_pin_and_open_domain(self):
        template = {name: {'bytes': 1, 'sha256': '0' * 64} for name in target.PAYLOAD_NAMES}
        for name, pin in [('C0.flat', {'bytes': IMAGE_BYTES + 4, 'sha256': '0' * 64}),
                          ('C0.flat', {'bytes': True, 'sha256': '0' * 64})]:
            bad = {name: pin, **{k: v for k, v in template.items() if k != name}}
            with self.assertRaises(ValueError):
                target.assert_bounded_payload(Path('/nonexistent-compact-test'), bad)
        with self.assertRaises(ValueError):
            target.assert_bounded_payload(Path('/nonexistent-compact-test'), {})

    def test_input_reader_rejects_symlink_hardlink_and_fifo(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); item = root / 'item'; item.write_bytes(b'abc')
            alias = root / 'alias'; alias.symlink_to(item)
            with self.assertRaises(ValueError):
                target.read_bounded(alias, 10)
            alias.unlink(); os.link(item, alias)
            with self.assertRaises(ValueError):
                target.read_bounded(item, 10)
            fifo = root / 'fifo'; os.mkfifo(fifo)
            with self.assertRaises(ValueError):
                target.read_bounded(fifo, 10)

    def test_system_library_exception_does_not_admit_writable_hardlinks(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); item = root / 'item'; item.write_bytes(b'abc'); item.chmod(0o644)
            raw, before = capture_host_environment(item)
            self.assertEqual(raw, b'abc')
            self.assertEqual(capture_host_environment(item)[1], before)
            alias = root / 'alias'; os.link(item, alias)
            item.chmod(0o666)
            with self.assertRaises(ValueError):
                capture_host_environment(item)
            with self.assertRaises(ValueError):
                target.read_bounded(item, 10)


class CompactIndependentDecoderControls(unittest.TestCase):
    def test_wide_move_zero_ones_width_and_three_instruction_case(self):
        decode_constant([0xD2800009], 9, 0)
        decode_constant([0x92800009], 9, (1 << 64) - 1)
        value = 1 | (2 << 16) | (3 << 32)
        decode_constant([0xD2800029, 0xF2A00049, 0xF2C00069], 9, value)
        self.assertEqual(moves_cost(value), (3, 'MOVZ'))
        for words in ([], [0x52800009], [0xD2800008], [0xD2800029], [0xF2800009]):
            with self.assertRaises(ValueError):
                decode_constant(words, 9, 0)

    def test_register31_roles_and_addressing_boundaries(self):
        memory_effect([0xF94003E9], 139, 0, 4, 0)
        memory_effect([0xF90003FF], 137, 4, 4, 0)
        memory_effect([0x910023FF], 141, 4, 4, 8)
        memory_effect([0xF85003E9], 139, 0, 4, (-256) & ((1 << 64) - 1))
        memory_effect([0xF97FFFE9], 139, 0, 4, 32760)
        with self.assertRaises(ValueError):
            memory_effect([0xF94003E9], 139, 0, 4, 8)

    def test_original_negative_callers_need_exact_observed_reason(self):
        wrong = {'expected_returncode': 11, 'rows': [{'expected': 112}], 'leak_control': False,
                 'name': 'wrong-sum-rejected'}
        verify_results(wrong, b'HIA_DIRECT_AARCH64 case 0 113\n', b'', 11)
        for raw, status in ((b'', 11), (b'HIA_DIRECT_AARCH64 case 0 113\n', 0)):
            with self.assertRaises(ValueError):
                verify_results(wrong, raw, b'', status)
        trap = {'expected_returncode': 134, 'rows': [{'trap': True}], 'leak_control': False, 'name': 'trap'}
        verify_results(trap, b'', b'', 133)
        with self.assertRaises(ValueError):
            verify_results(trap, b'', b'', -5)


if __name__ == '__main__':
    unittest.main()
