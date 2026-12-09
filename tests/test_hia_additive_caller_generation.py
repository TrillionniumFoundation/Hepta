"""Current caller bytes and the full retained source view have separate custody."""
from contextlib import contextmanager
import json
from pathlib import Path
import tempfile
import unittest

from tools import hia_additive_caller_gate_history as gates
from tools import hia_current_source_generation as generation
from tools import hia_native_cold_caller_history as cold

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def retained_control_class(namespace):
    """Keep these fixed-domain method bodies on authenticated D comparison data.

    The executing methods and readers remain current.  The separate outer
    scope captures actual repository files and verifies them after cleanup;
    execution of these retained assertions does not qualify current callers.
    """
    original = namespace['ROOT']
    merged = generation.merged_source_reader(original)
    if merged is None:
        raise ValueError('retained additive controls require a reviewed current source')
    names = tuple(dict.fromkeys((gates.SELF, gates.FIXTURE, *gates.SOURCES,
        *generation.QUALIFIER_DOMAIN_INPUTS, *generation.RETAINED_STORE_CURRENT,
        *generation.UNIFIED393_CURRENT, generation.COMPONENT_ENTRY,
        generation.SCOPED_READER)))
    with merged.retained_source_root(original, names=names) as (stage, review, held):
        if (held.root != original or stage == original
                or review['current_product_execution_qualified'] is not False):
            raise ValueError('retained caller controls lost their separate actual source custody')
        namespace['ROOT'] = stage
        try:
            yield review
        finally:
            selected = namespace.get('ROOT')
            namespace['ROOT'] = original
            if selected != stage:
                raise ValueError('retained caller control data root changed')


class AdditiveCallerGenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.retained_source_review = cls.enterClassContext(retained_control_class(globals()))

    def test_original_qualifier_domain_retains_actual_capture_and_unchanged_cold_comparison(self):
        physical = generation.PhysicalHistory(ROOT, Path.read_bytes)
        restored, held = generation._qualifier_caller_sources(
            physical, generation.QUALIFIER_DOMAIN_INPUTS)
        fixed = json.loads((ROOT / generation.QUALIFIER_DOMAIN_FIXTURE).read_text())
        domain = held['review']['original_source_domain']
        self.assertEqual(domain['source_count'], 43)
        self.assertEqual({name: generation.pin(raw) for name, raw in restored.items()},
                         {name: row['original'] for name, row in fixed['files'].items()})
        self.assertEqual(domain['complete_relation_current_sources'],
                         {name: row['current'] for name, row in fixed['files'].items()})
        for name in generation.QUALIFIER_CALLER_SOURCES:
            self.assertEqual(physical.captures[name], (ROOT / name).read_bytes())
            self.assertEqual(domain['complete_physical_sources'][name],
                             generation.pin(physical.captures[name]))
            self.assertEqual(generation.pin(held['captures'][name]),
                             fixed['files'][name]['current'])
            if name in generation.ADDITIVE_GATE_PRIOR:
                self.assertEqual(generation.pin(held['captures'][name]),
                                 generation.ADDITIVE_GATE_PRIOR[name])
                self.assertNotEqual(domain['complete_physical_sources'][name],
                                    domain['complete_relation_current_sources'][name])
        self.assertEqual(len(set(generation.QUALIFIER_CALLER_SOURCES)
                             .intersection(generation.ADDITIVE_GATE_PRIOR)), 3)
        additive = domain['additive_gate_source_history']
        self.assertEqual(set(additive['complete_physical_sources']), set(gates.SOURCES))
        self.assertEqual(additive['complete_predecessor_sources'], generation.ADDITIVE_GATE_PRIOR)
        self.assertTrue(additive['complete_inverse_and_forward_replay_verified'])
        self.assertFalse(additive['physical_capture_rewritten'])
        cold.verify_unchanged(held)
        generation._terminal_physical(physical)

    def test_scoped_pair_and_reader_keep_current_physical_and_both_old_endpoints(self):
        physical = generation.PhysicalHistory(ROOT, Path.read_bytes)
        names = (*generation.SCOPED_SOURCE_CURRENT, generation.SCOPED_READER)
        scoped, review = generation._scoped_source_predecessors(
            physical, names, {'physical_profile': 'current'})
        reader, reader_review = generation._scoped_reader_predecessor(
            physical, names, scoped, review)
        self.assertEqual({name: generation.pin(raw) for name, raw in scoped.items()},
                         generation.SCOPED_SOURCE_PRIOR)
        self.assertEqual(review['complete_relation_current'], generation.SCOPED_SOURCE_CURRENT)
        actual = {name: generation.pin((ROOT / name).read_bytes()) for name in names}
        self.assertEqual(reader_review['complete_physical_current'], actual)
        self.assertEqual(review['complete_physical_current'],
                         {name: actual[name] for name in generation.SCOPED_SOURCE_CURRENT})
        self.assertNotEqual(review['complete_physical_current'], generation.SCOPED_SOURCE_CURRENT)
        row = generation.SCOPED_READER_SOURCE_RELATION
        self.assertEqual(generation.pin(reader[generation.SCOPED_READER]),
                         {'bytes': row['old_bytes'], 'sha256': row['old_sha256']})
        self.assertEqual(reader_review['additive_gate_source_history'],
                         review['additive_gate_source_history'])
        for name in names:
            self.assertEqual(physical.captures[name], (ROOT / name).read_bytes())
        generation._terminal_physical(physical)

    def test_materialization_writes_complete_declared_predecessors_and_freezes_review(self):
        names = tuple(dict.fromkeys((*gates.SOURCES,
            *generation.QUALIFIER_DOMAIN_INPUTS, *generation.RETAINED_STORE_CURRENT,
            *generation.UNIFIED393_CURRENT, generation.COMPONENT_ENTRY,
            generation.SCOPED_READER)))
        expected = json.loads((ROOT / generation.QUALIFIER_DOMAIN_FIXTURE).read_text())['files']
        for mutate in (False, True):
            reached = False
            with self.subTest(mutate=mutate), tempfile.TemporaryDirectory() as temporary:
                def consume():
                    nonlocal reached
                    with generation.original_source_view(
                            ROOT, Path(temporary) / 'view', names,
                            project_store_sources=True,
                            project_qualifier_caller=True) as (view, review, physical):
                        for name in gates.SOURCES:
                            selected = (expected[name]['original'] if name in expected
                                        else generation.SCOPED_SOURCE_PRIOR.get(
                                            name, generation.ADDITIVE_GATE_PRIOR[name]))
                            self.assertEqual(generation.pin((view / name).read_bytes()), selected)
                            self.assertEqual(physical.captures[name], (ROOT / name).read_bytes())
                        additive = review['additive_caller_gate_source_history']
                        self.assertEqual(set(additive['complete_physical_sources']), set(gates.SOURCES))
                        self.assertFalse(additive['current_product_execution_qualified'])
                        reached = True
                        if mutate:
                            additive['physical_capture_rewritten'] = True
                    self.assertTrue(review['terminal_reread_identical'])
                if mutate:
                    with self.assertRaisesRegex(ValueError, 'caller gate historical data or source review changed'):
                        consume()
                else:
                    consume()
                self.assertTrue(reached)

    def test_subset_unknown_group_and_late_callback_cannot_evade_actual_outer_reread(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in (gates.SELF, gates.FIXTURE, *gates.SOURCES):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes((ROOT / name).read_bytes())
            selected = gates.SOURCES[:1]
            target, trigger = root / gates.SOURCES[0], root / gates.SOURCES[-1]
            saved = trigger.read_bytes()
            trigger.write_bytes(saved + b'\n')
            try:
                with self.assertRaisesRegex(ValueError, 'mixed or unreviewed'):
                    generation.additive_caller_gate_predecessors(
                        generation.PhysicalHistory(root, Path.read_bytes), selected)
            finally:
                trigger.write_bytes(saved)
            armed = False
            before = target.read_bytes()
            def take(path):
                raw = path.read_bytes()
                if armed and path == trigger:
                    target.write_bytes(before + b'\n')
                return raw
            physical = generation.PhysicalHistory(root, take)
            restored, state = generation.additive_caller_gate_predecessors(physical, selected)
            self.assertEqual(set(restored), set(selected))
            self.assertEqual(set(state['review']['complete_physical_sources']), set(gates.SOURCES))
            armed = True
            try:
                with self.assertRaisesRegex(ValueError, 'changed after final take'):
                    generation.verify_additive_caller_gate_sources(physical, state)
            finally:
                armed = False
                target.write_bytes(before)
            generation.verify_additive_caller_gate_sources(physical, state)
        from tools.hia_selfhost_contract import SOURCE_FILES
        self.assertEqual(SOURCE_FILES.count('tests/test_hia_additive_caller_generation.py'), 1)


if __name__ == '__main__':
    unittest.main()
