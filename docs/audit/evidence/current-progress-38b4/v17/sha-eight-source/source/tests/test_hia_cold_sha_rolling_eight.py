"""Independent bounded source-DAG and normal author-capacity candidate checks.

The existing interpreter treats all 148 original state words as symbolic u64.
No native compiler, generated code, SHA carrier or complete cold chain is run.
"""
import ast
from hashlib import sha256
import unittest

from hepta.hia_agent_assembly import render_assembly
from tests.test_hia_cold_sha_rolling_schedule import DAG, observe
from tools.generate_hia_cold_sha_alias import document, rolling_nonalias_source
from tools.hia_cold_sha_rolling_eight import PARENT_SHA256, source_program


class ColdShaRollingEightCandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.previous = rolling_nonalias_source()
        cls.candidate = source_program(cls.previous)
        cls.old = ast.parse(cls.previous)
        cls.new = ast.parse(cls.candidate)

    def test_complete_u64_state_and_all_memory_observations_are_identical(self):
        dag = DAG()
        old, expected = observe(self.old, dag)
        new, actual = observe(self.new, dag)
        self.assertEqual(actual, expected)
        self.assertEqual((len(actual['final_state']), len(actual['schedule_writes'])), (148, 64))
        self.assertEqual(new.loads, old.loads)
        self.assertEqual(new.writes, old.writes)
        self.assertEqual((len(new.loads), len(new.writes)), (170, 72))
        self.assertEqual(new.calls, ['compress'])
        self.assertEqual(old.loops[-1]['counter_values'], list(range(16, 64, 4)))
        self.assertEqual(new.loops[-1]['counter_values'], list(range(16, 64, 8)))

    def test_only_one_compression_loop_changes_and_stream_api_is_retained(self):
        old = {node.name: node for node in self.old.body}
        new = {node.name: node for node in self.new.body}
        self.assertEqual(old.keys(), new.keys())
        for name in old:
            if name != 'compress':
                self.assertEqual(ast.dump(old[name]), ast.dump(new[name]), name)
        before, after = old['compress'].body, new['compress'].body
        self.assertEqual(len(before), len(after))
        changed = [i for i, pair in enumerate(zip(before, after, strict=True))
                   if ast.dump(pair[0]) != ast.dump(pair[1])]
        self.assertEqual(len(changed), 1)
        self.assertIsInstance(before[changed[0]], ast.While)
        self.assertIsInstance(after[changed[0]], ast.While)

    def test_wrong_extended_recurrences_rotation_and_full_width_are_detected(self):
        controls = {
            'middle-four': ('cold_prior + sx + word_load(w, schedule_at - 24) + sy',
                            'cold_prior + sx + word_load(w, schedule_at - 32) + sy'),
            'middle-seven': ('cold_prior + sx + cold_schedule_0 + sy',
                             'cold_prior + sx + cold_schedule_1 + sy'),
            'next-rotation': ('cold_carry_2 = cold_schedule_3',
                              'cold_carry_2 = cold_schedule_2'),
            'initial-u64': ('a = word_load(w, 1024)',
                            'a = word_load(w, 1024) & 4294967295'),
            'schedule-store': ('word_store(w, schedule_at + 56, cold_schedule_7)', '0'),
        }
        for name, (before, after) in controls.items():
            with self.subTest(name=name):
                self.assertEqual(self.candidate.count(before), 1)
                changed = ast.parse(self.candidate.replace(before, after, 1))
                dag = DAG()
                _, expected = observe(self.old, dag)
                try:
                    _, actual = observe(changed, dag)
                except AssertionError:
                    continue
                self.assertNotEqual(actual, expected)

    def test_actual_author_documents_keep_original_source_compiler_capacity(self):
        for source in (self.previous, self.candidate):
            # Keep the existing module name so the unchanged literal author is
            # selected explicitly. Candidate files are retained separately.
            doc = document(source, 'cold_sha256_nonalias_rolling', literal_operands=True)
            self.assertLessEqual(len(doc['functions']), 128)
            self.assertLessEqual(sum(len(f['blocks']) for f in doc['functions']), 1536)
            self.assertLessEqual(sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']), 8192)
            for function in doc['functions']:
                self.assertLessEqual(len(function['params']), 16)
                for block in function['blocks']:
                    self.assertLessEqual(len(block['params']), 16)
                    self.assertLessEqual(len(block['params']) + sum(len(op['out']) for op in block['ops']), 2048)
                    term = block['term']
                    edges = ([term] if term['op'] == 'jump' else
                             [term['then'], term['else']] if term['op'] == 'branch' else [])
                    for edge in edges:
                        self.assertLessEqual(len(edge['args']), 16)
                    for operation in block['ops']:
                        if operation['op'] == 'call':
                            self.assertLessEqual(len(operation['args']), 16)
            if source == self.previous:
                self.assertEqual(sha256(render_assembly(doc).encode()).hexdigest(),
                                 '4f357a9d36c14aad381b9b35440fae48f7f656251954d576ad4487660f0fa6a0')

    def test_changed_parent_and_repeated_transformation_are_refused(self):
        self.assertEqual(sha256(self.previous.encode()).hexdigest(), PARENT_SHA256)
        for wrong in (self.previous + '\n', self.candidate, self.previous[:-1]):
            with self.assertRaisesRegex(ValueError, 'fixed four-round SHA parent'):
                source_program(wrong)


if __name__ == '__main__':
    unittest.main()
