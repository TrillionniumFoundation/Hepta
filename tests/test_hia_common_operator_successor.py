"""Complete source-only controls for the next COMMON/operator/workspace chain.

No synthetic native report is accepted as evidence by these controls. Actual
native preparation, construction and installed qualification remain separate.
"""
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_common_operator_successor as current
from tools import hia_common_operator_native_prepare as preparation
from tools import hia_background_bridge_prepare as binding
from tests import hia_common_operator_predecessor_controls as controls

ROOT = Path(__file__).resolve().parents[1]


class CommonPhasePublicationTests(unittest.TestCase):
    def test_real_original_generate_keeps_metadata_identity_and_writes_other_products(self):
        from tools import generate_hia_common_source_phase_plans as phase
        raw = (ROOT / current.METADATA).read_bytes()
        with tempfile.TemporaryDirectory(prefix='hia-common-phase-control-') as directory:
            root = Path(directory)
            target = root / current.METADATA
            target.parent.mkdir(parents=True)
            target.write_bytes(raw)
            plan = root / 'plan.hiacases'
            plan.write_bytes(b'previous plan')
            read = current.receipt_function('read_source', sources=(current.METADATA,))
            before = read(root, current.METADATA)
            program = phase.original.Plan()
            program.drop(program.literal(b'phase publication control'))
            outputs = {current.METADATA: raw, 'plan.hiacases': program.pack()}
            with patch.object(phase.original, 'source_outputs', return_value=outputs):
                result = phase.generate(root)
            self.assertEqual(read(root, current.METADATA), before)
            self.assertEqual(plan.read_bytes(), outputs['plan.hiacases'])
            self.assertEqual(result['changed'], ['plan.hiacases'])
            self.assertEqual((result['phase_count'], result['qualification_wall_limit_seconds'],
                              result['cleanup_wall_limit_seconds']), (60, 180, 3))
            self.assertIs(result['whole_cold_qualified'], False)

    def test_changed_metadata_or_redirected_physical_input_is_refused(self):
        from tools import generate_hia_common_source_phase_plans as phase
        raw = (ROOT / current.METADATA).read_bytes()
        with tempfile.TemporaryDirectory(prefix='hia-common-phase-refusal-') as directory:
            root = Path(directory)
            target = root / current.METADATA
            target.parent.mkdir(parents=True)
            target.write_bytes(raw)
            stamp = target.stat()
            for candidate in (raw + b'\n', raw[:-1], bytearray(raw)):
                with self.assertRaises(ValueError):
                    phase.publish_phase(root, current.METADATA, candidate)
                self.assertEqual(target.stat(), stamp)
                self.assertEqual(target.read_bytes(), raw)
            old = target.with_name('original.json')
            target.rename(old)
            target.symlink_to(old.name)
            with self.assertRaises(ValueError):
                phase.publish_phase(root, current.METADATA, raw)
            target.unlink()
            target.hardlink_to(old)
            with self.assertRaises(ValueError):
                phase.publish_phase(root, current.METADATA, raw)

    def test_complete_original_author_and_readonly_check_remain_bound(self):
        from tools import generate_hia_common_source_phase_plans as phase
        raw = Path(phase.original.__file__).read_bytes()
        phase.generation_program(raw)
        for changed in (raw + b'\n', raw.replace(b'"phase_count": 60', b'"phase_count": 61')):
            self.assertNotEqual(changed, raw)
            with self.assertRaises(ValueError):
                phase.generation_program(changed)
        with tempfile.TemporaryDirectory(prefix='hia-common-phase-check-') as directory:
            root = Path(directory)
            plan = root / 'plan.hiacases'
            plan.write_bytes(b'old')
            with patch.object(phase.original, 'source_outputs', return_value={'plan.hiacases': b'new'}):
                with self.assertRaises(ValueError):
                    phase.generate(root, check=True)
            self.assertEqual(plan.read_bytes(), b'old')


class CommonOperatorSuccessorTests(unittest.TestCase):
    def test_packaged_preparation_imports_and_captures_without_checkout_observers(self):
        forbidden = ('tools.hia_common_operator_source_derivation',
                     'tools.export_hia_common_operator_bootstrap',
                     'tools.derive_hia_common_operator_publication')
        program = '''import importlib.abc, json, sys
sys.path.insert(0, ROOT)
class CheckoutBoundary(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname in FORBIDDEN:
            raise RuntimeError('packaged preparation imported checkout observer: ' + fullname)
sys.meta_path.insert(0, CheckoutBoundary())
from tests import test_hia_common_operator_successor
from tools import hia_common_operator_native_prepare as preparation
record = preparation.capture_selection(preparation.ROOT)
assert all(name.replace('.', '/') + '.py' not in record['selection_sources'] for name in FORBIDDEN)
assert all(name not in sys.modules for name in FORBIDDEN)
print(json.dumps({'sources': len(record['selection_sources']), 'checkout_imports': []}))
'''
        program = 'ROOT = ' + repr(str(ROOT)) + '\nFORBIDDEN = ' + repr(forbidden) + '\n' + program
        result = subprocess.run([sys.executable, '-I', '-B', '-c', program],
                                capture_output=True, text=True, timeout=30, check=True)
        self.assertEqual(json.loads(result.stdout),
                         {'sources': len(preparation.SOURCES), 'checkout_imports': []})

    def test_complete_metadata_inverse_retains_all_catalog_and_budget_bytes(self):
        raw = (ROOT / current.METADATA).read_bytes()
        operator = current.metadata_operator(raw)
        u64 = current.operator.metadata_retained(operator)
        original = current.metadata_predecessor(raw)
        self.assertEqual(current.pin(raw), current.CURRENT_METADATA)
        self.assertEqual(current.pin(operator), current.operator.OPERATOR_METADATA)
        self.assertEqual(current.pin(u64), current.operator.retained.CURRENT_METADATA)
        self.assertEqual(current.pin(original), current.operator.retained.PREVIOUS_METADATA)
        before, after = json.loads(operator), json.loads(raw)
        common = after.pop('native_static_elf_linker')
        self.assertEqual(after, before)
        from tools.hia_selfhost_contract import support_contract
        self.assertEqual(common, support_contract(ROOT)['native_static_elf_linker'])
        cold = before['native_cold_qualification']
        self.assertEqual(len(cold['phase_plan_catalog']), 60)
        self.assertEqual((cold['qualification_wall_limit_seconds'], cold['cleanup_wall_limit_seconds']), (180, 3))
        self.assertEqual(current.encoded(after), operator)

    def test_metadata_inverse_refuses_unknown_complete_buffers_and_field_changes(self):
        raw = (ROOT / current.METADATA).read_bytes()
        variants = [raw[:-1], raw + b'\n', current.metadata_operator(raw), bytearray(raw)]
        for path, value in ((('native_cold_qualification', 'qualification_wall_limit_seconds'), 181),
                            (('native_cold_qualification', 'cleanup_wall_limit_seconds'), 4),
                            (('native_static_elf_linker', 'general_linker_complete'), True),
                            (('native_static_elf_linker', 'input_bytes'), 8388609)):
            node = json.loads(raw)
            node[path[0]][path[1]] = value
            variants.append(current.encoded(node))
        for variant in variants:
            with self.subTest(kind=type(variant).__name__, size=len(variant)):
                with self.assertRaises(ValueError):
                    current.metadata_operator(variant)
        with self.assertRaises(ValueError):
            current.operator.metadata_predecessor(raw)
        with self.assertRaises(ValueError):
            current.operator.retained.metadata_predecessor(raw)

    def test_original_seventeen_file_receipt_and_separate_operator_custody_are_exact(self):
        raw = (ROOT / current.RECEIPT_PATH).read_bytes()
        self.assertIs(current.checked_receipt(raw), raw)
        self.assertEqual(current.pin(raw), current.RETAINED_RECEIPT)
        self.assertEqual(len(current.receipt.SOURCES), 17)
        operator = 'tools/hia_borrowed_u64_operator_profile.py'
        self.assertNotIn(operator, current.receipt.SOURCES)
        self.assertIn(operator, preparation.SOURCES)
        record = preparation.capture_selection(ROOT)
        self.assertEqual((record['selection_sources'][operator]['bytes'],
                          record['selection_sources'][operator]['sha256']), current.OPERATOR_SOURCE)
        variants = [raw + b'\n', raw[:-1], bytearray(raw),
                    raw.replace(b'1048577', b'1048578'),
                    raw.replace(b'SOURCES = (', b'SOURCES = (\n    "' + operator.encode() + b'",')]
        for variant in variants:
            with self.assertRaises(ValueError):
                current.checked_receipt(variant)

    def test_original_physical_reader_preserves_owned_file_and_link_refusals(self):
        read = current.receipt_function('read_source', sources=('selected.py',))
        with tempfile.TemporaryDirectory(prefix='hia-common-receipt-control-') as directory:
            root = Path(directory)
            source = root / 'selected.py'
            source.write_bytes(b'original actual bytes\n')
            raw, record = read(root, source.name)
            self.assertEqual(raw, source.read_bytes())
            self.assertEqual(record['bytes'], len(raw))
            self.assertEqual(record['sha256'], sha256(raw).hexdigest())
            old = root / 'old.py'
            source.rename(old)
            source.symlink_to(old.name)
            with self.assertRaises(ValueError):
                read(root, source.name)
            source.unlink()
            source.hardlink_to(old)
            with self.assertRaises(ValueError):
                read(root, source.name)
        with self.assertRaises(ValueError):
            current.receipt_function('read_source', sources=('one', 'one'))

    def test_typed_generation_and_bridge_keep_actual_separate_captures(self):
        callbacks = (
            (preparation.capture_typed, preparation.unchanged_typed, 3),
            (preparation.capture_generation, preparation.unchanged_generation, 10),
            (preparation.capture_bridge, preparation.unchanged_bridge, 20),
            (preparation.capture_selection, preparation.unchanged, len(preparation.SOURCES)),
        )
        for capture, unchanged, count in callbacks:
            with self.subTest(callback=capture.__name__):
                record = capture(ROOT)
                self.assertEqual(len(record['selection_sources']), count)
                unchanged(ROOT, record)
                self.assertIs(record['whole_cold_qualified'], False)
                self.assertIs(record['whole_native_delivery_qualified'], False)
                for name, row in record['selection_sources'].items():
                    raw = (ROOT / name).read_bytes()
                    self.assertEqual((row['bytes'], row['sha256']), current.pin(raw))
                altered = deepcopy(record)
                altered['selection_sources'].pop(next(iter(altered['selection_sources'])))
                with self.assertRaises(ValueError):
                    unchanged(ROOT, altered)

    def test_complete_native_preparer_inverse_keeps_original_body_and_limits(self):
        path = Path(preparation.previous.previous.borrowed.retained.__file__)
        raw = path.read_bytes()
        selected = preparation.select_main(raw)
        compile(ast.fix_missing_locations(selected), '<common-native-preparer-control>', 'exec')
        rendered = ast.unparse(selected)
        self.assertIn('tools.hia_common_operator_successor', rendered)
        self.assertIn('tools.hia_background_bridge_prepare', rendered)
        self.assertNotIn('tools.hia_common_operator_binding_prepare', rendered)
        self.assertIn('tests.hia_common_operator_predecessor_controls', rendered)
        self.assertIn('common_operator_source_successor', rendered)
        self.assertEqual(rendered.count('_capture_common_selection(source)'), 1)
        self.assertEqual(rendered.count('_unchanged_common_selection(source,'), 2)
        for variant in (raw + b'\n', raw.replace(b'== 60', b'== 61')):
            self.assertNotEqual(variant, raw)
            with self.assertRaises(ValueError):
                preparation.select_main(variant)

    def test_original_fourteen_bindings_pass_without_any_host_reader_adapter(self):
        result = binding.prepare(ROOT, write=False)
        self.assertIs(result['physical_capture_rewritten'], False)
        self.assertIs(result['native_execution_claimed'], False)
        retained = result['retained_preparation']
        self.assertEqual(retained['retained_graphs_replayed'], 14)
        self.assertEqual(retained['retained_builder_graphs'], 12)
        self.assertEqual((retained['current_nodes'], retained['rank_nodes']), (3153, 954))
        self.assertIs(retained['original_assertions_preserved'], True)
        self.assertIs(retained['native_limits_changed'], False)

    def test_eight_original_assertions_receive_only_complete_historical_metadata(self):
        rows = controls.fixture_inputs(lambda name: (ROOT / name).read_bytes())
        self.assertEqual(set(rows), {current.METADATA})
        self.assertEqual(current.pin(rows[current.METADATA]), current.operator.retained.CURRENT_METADATA)
        for name in (current.METADATA, current.RECEIPT_PATH):
            def changed(path):
                raw = (ROOT / path).read_bytes()
                return raw + b'\n' if path == name else raw
            with self.assertRaises(ValueError):
                controls.fixture_inputs(changed)

    def test_all_seven_original_construction_graphs_and_authority_are_unchanged(self):
        authority = (ROOT / current.typed.AUTHORITY).read_bytes()
        current.typed.inverse_authority(authority)
        build = current.graph(ROOT)
        plan = json.loads((ROOT / 'examples/hia_bootstrap/cold_build_plans/build-plan.json').read_bytes())
        self.assertEqual(len(build.stages), 7)
        for stage, row in zip(build.stages, plan['stages'], strict=True):
            self.assertEqual(stage.name, row['name'])
            self.assertEqual(stage.p.pack(), (ROOT / row['plan']).read_bytes())
            self.assertEqual(stage.bindings, row['bindings'])
            self.assertLessEqual(len(stage.bindings), 64)
        self.assertEqual((ROOT / current.typed.AUTHORITY).read_bytes(), authority)


if __name__ == '__main__':
    unittest.main()
