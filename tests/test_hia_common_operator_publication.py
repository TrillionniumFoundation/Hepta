"""Checkout-only controls for the complete COMMON/operator publication observers.

These modules require complete Git history and are deliberately independent
of the native preparation and packaged source-selection inventory.
"""
import ast
import dis
from pathlib import Path
import unittest

from tools import hia_common_operator_successor as current
from tools import hia_common_operator_native_prepare as preparation
from tools import hia_common_operator_source_derivation as derivation
from tools import export_hia_common_operator_bootstrap as export
from tools import derive_hia_common_operator_publication as publication

ROOT = Path(__file__).resolve().parents[1]


class CommonOperatorPublicationTests(unittest.TestCase):
    def test_complete_current_typed_authoring_selection_recovers_original_observer(self):
        raw = Path(publication.previous.__file__).read_bytes()
        retained = publication.typed_predecessor(raw)
        self.assertEqual(current.pin(retained), publication.TYPED_PREDECESSOR_PIN)
        self.assertEqual(len(raw) - len(retained), len(publication.AUTHORING_SELECTION))
        rendered = ast.unparse(publication.derivation_program())
        self.assertIn('tools/author_hia_typed_native_distribution_frontend.py', rendered)
        for changed in (raw + b'\n', raw[:-1], retained, bytearray(raw),
                        raw.replace(publication.AUTHORING_SELECTION,
                                    publication.AUTHORING_SELECTION * 2)):
            with self.assertRaises(ValueError):
                publication.typed_predecessor(changed)

    def test_original_export_catalog_and_executing_source_custody_are_retained(self):
        raw = (ROOT / current.METADATA).read_bytes()
        self.assertEqual(export.reviewed_metadata(raw), 479890)
        with self.assertRaises(ValueError):
            export.previous.reviewed_metadata(raw)
        for variant in (raw[:-1], raw + b'\n'):
            with self.assertRaises(ValueError):
                export.reviewed_metadata(variant)
        rows = {}
        class Source:
            root = ROOT
            def read(self, name, expected=None):
                return rows.get(name, (ROOT / name).read_bytes())
        export.check_executed_sources(Source())
        self.assertIn('tools/hia_borrowed_u64_operator_profile.py', export.previous.EXECUTED_SOURCES)
        for name in (export.SELF, current.SELF, preparation.SELF):
            rows[name] = (ROOT / name).read_bytes() + b'\n'
            with self.assertRaises(ValueError):
                export.check_executed_sources(Source())
            rows.clear()

    def test_old_custody_callbacks_are_original_objects_and_product_scope_adds_c(self):
        self.assertIs(preparation.capture_typed, preparation.previous.capture_selection)
        self.assertIs(preparation.unchanged_typed, preparation.previous.unchanged)
        self.assertIs(preparation.capture_generation, preparation.bridge.capture_retained_generation)
        self.assertIs(preparation.unchanged_generation, preparation.bridge.unchanged_retained_generation)
        self.assertIs(preparation.capture_bridge, preparation.bridge.capture_selection)
        self.assertIs(preparation.unchanged_bridge, preparation.bridge.unchanged)
        scope = derivation.product_scope()
        self.assertIs(scope['_typed_preparation_selection'], derivation.validate_preparation_selection)

    def test_complete_four_and_nine_stage_entries_select_real_current_programs(self):
        observation, committed = publication.observation_classes()
        for name in ('check_source_input', 'check_native_preparation', 'check_preseed'):
            # Compiling a class fragment can place the call NULL marker on
            # LOAD_ATTR rather than LOAD_GLOBAL. Compare resolved operations
            # and operands; the complete original source pin remains required.
            instructions = lambda function: [(row.opname, row.argval)
                                              for row in dis.get_instructions(function)]
            self.assertEqual(instructions(getattr(observation, name)),
                             instructions(getattr(publication.previous.Observation, name)))
        self.assertIs(observation.check_native_preparation.__globals__['selected'], derivation)
        self.assertIs(observation.check_native_preparation.__globals__['export'], export)
        def stages(tree):
            return [node.args[0].value for node in ast.walk(tree) if isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name) and node.func.id == 'run'
                    and node.args and isinstance(node.args[0], ast.Constant)]
        prepare = publication.preparation_program()
        derive = publication.derivation_program()
        self.assertEqual(stages(prepare), list(publication.previous.PREPARE_STAGES))
        self.assertEqual(stages(derive), list(publication.previous.DERIVE_STAGES))
        self.assertIn(export.SELF, ast.unparse(derive))
        self.assertIn(preparation.SELF, ast.unparse(derive))
        for tree in (prepare, derive):
            self.assertIn(current.PROFILE, ast.unparse(tree))
            compile(ast.fix_missing_locations(tree), '<common-publication-control>', 'exec')
        self.assertTrue(issubclass(committed, observation))



if __name__ == '__main__':
    unittest.main()
