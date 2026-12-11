"""Selection-domain controls for ordinary complete native nominal admission.

Actual compiled HIA program behavior is exercised by the separate positive
qualifier. These tests cover applicability and ownership, not code provenance.
"""
from contextlib import ExitStack
import os
from pathlib import Path
import unittest
from unittest.mock import patch

from hepta import hia_native_helpers as helpers
from hepta import hia_nominal_program_native as native
from hepta import hia_program as program
from tests.hia_nominal_default_cases import returned_field_program
from tests.test_hia_program_composite import stored_loan_program

ROOT = Path(__file__).resolve().parents[1]


def clean_environment():
    return {name: value for name, value in os.environ.items()
            if not name.startswith("HEPTA_HIA_")}


class DefaultNominalSelectionTests(unittest.TestCase):
    def setUp(self):
        self.scope = ExitStack()
        self.addCleanup(self.scope.close)
        self.scope.enter_context(patch.dict(os.environ, clean_environment(), clear=True))
        self.scope.enter_context(patch.object(helpers, "_ACTIVE", None))
        self.scope.enter_context(patch.object(helpers, "_SCOPE_OWNER", None))

    def test_portable_profile_keeps_reference_output(self):
        with patch("hepta.hia_default_native._capture_package", return_value=None):
            result = program.verify_program(stored_loan_program())
        self.assertIsNotNone(result.structured_bytes)
        self.assertEqual(result.sha256,
            "4aeea8c7c520cc51578a9faadd1a600dbc630cc0368b413e5654a3dee9cfaa90")

    def test_optional_portable_profile_does_not_require_a_native_host(self):
        with patch("hepta.hia_default_native._capture_package", return_value=None), \
                patch.object(native, "_require_native_host", side_effect=AssertionError("native host selected")), \
                patch("hepta.hia_program_selfhost._sealed_executable", side_effect=AssertionError("native execution")):
            self.assertIsNone(native.selected_nominal_admission(b"{}"))

    def test_explicit_empty_complete_selection_is_reference(self):
        with patch.dict(os.environ, {native.SELECTOR: "", native.PIN_SELECTOR: ""}), \
                patch.object(native._Selection, "package", side_effect=AssertionError("package supplementation")):
            result = program.verify_program(stored_loan_program())
        self.assertEqual(result.sha256,
            "4aeea8c7c520cc51578a9faadd1a600dbc630cc0368b413e5654a3dee9cfaa90")

    def test_explicit_component_domains_do_not_acquire_a_package(self):
        for selector in native.LEGACY_SELECTORS:
            for value in ("", "/explicit-owner/manifest.json"):
                with self.subTest(selector=selector, present=value != ""), \
                        patch.dict(os.environ, {selector: value}), \
                        patch.object(native._Selection, "package", side_effect=AssertionError("package supplementation")):
                    self.assertIsNone(native.selected_nominal_admission(b"{}"))

    def test_active_worker_keeps_its_owner(self):
        with patch.object(helpers, "_ACTIVE", object()), \
                patch.object(native._Selection, "package", side_effect=AssertionError("package supplementation")):
            self.assertIsNone(native.selected_nominal_admission(b"{}"))

    def test_explicit_request_admission_scope_keeps_original_domain(self):
        with program.native_verified_program_scope(lambda raw: None), \
                patch.object(native, "selected_nominal_admission", side_effect=AssertionError("additional admission owner")):
            checked = program.verify_program(returned_field_program())
        self.assertEqual(checked.as_dict()["schema"], "hepta.hia.program.v8")

    def test_primitive_calls_do_not_select_nominal(self):
        with patch.dict(os.environ, {native.SELECTOR: "", native.PIN_SELECTOR: ""}):
            primitive = program.verify_program(stored_loan_program()).canonical_bytes
        with patch.object(native, "selected_nominal_admission", side_effect=AssertionError("nominal selection for primitive")):
            checked = program.verify_program(primitive)
        self.assertEqual(checked.canonical_bytes, primitive)
        self.assertIsNone(checked.structured_bytes)

    def test_selected_program_error_never_calls_reference_elaboration(self):
        # A selection/custody failure is represented by the same exception
        # object. No malformed executable or adversarial wire is constructed.
        failure = RuntimeError("current selected program is unavailable")
        with patch.object(native, "selected_nominal_admission", side_effect=failure), \
                patch("hepta.hia_program_composite.elaborate_program", side_effect=AssertionError("reference fallback")):
            with self.assertRaises(RuntimeError) as caught:
                program.verify_program(stored_loan_program())
        self.assertIs(caught.exception, failure)


if __name__ == "__main__":
    unittest.main()
