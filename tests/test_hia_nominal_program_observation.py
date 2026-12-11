"""Ordinary scope lifetime controls; actual programs run in the native qualifier."""
from contextlib import ExitStack
import os
import unittest
from unittest.mock import patch

from hepta.hia_nominal_program_observation import NominalProgramCapture, _OBSERVERS
from hepta.hia_scalar_proof_contract import (
    _PROGRAM_CAPTURE, bind_nominal_program_execution,
)


class NominalProgramScopeTests(unittest.TestCase):
    def test_empty_capture_does_not_select_a_native_owner(self):
        with patch("hepta.hia_nominal_program_native._Selection.package",
                   side_effect=AssertionError("observation selected an optional owner")):
            capture = NominalProgramCapture()
            self.assertEqual(capture.check(), [])

    def test_successful_entry_restores_both_observer_contexts(self):
        before, previous = _OBSERVERS.get(), _PROGRAM_CAPTURE.get()

        @bind_nominal_program_execution
        def ordinary_entry():
            self.assertIsInstance(_PROGRAM_CAPTURE.get(), NominalProgramCapture)
            self.assertEqual(len(_OBSERVERS.get()), len(before) + 1)
            return 17

        self.assertEqual(ordinary_entry(), 17)
        self.assertEqual(_OBSERVERS.get(), before)
        self.assertIs(_PROGRAM_CAPTURE.get(), previous)

    def test_exceptional_entry_restores_both_observer_contexts(self):
        before, previous = _OBSERVERS.get(), _PROGRAM_CAPTURE.get()
        failure = RuntimeError("ordinary operation could not complete")

        @bind_nominal_program_execution
        def incomplete_entry():
            raise failure

        with self.assertRaises(RuntimeError) as caught:
            incomplete_entry()
        self.assertIs(caught.exception, failure)
        self.assertEqual(_OBSERVERS.get(), before)
        self.assertIs(_PROGRAM_CAPTURE.get(), previous)

    def test_nested_entries_restore_the_outer_scope(self):
        before, previous = _OBSERVERS.get(), _PROGRAM_CAPTURE.get()

        @bind_nominal_program_execution
        def inner():
            return _PROGRAM_CAPTURE.get()

        @bind_nominal_program_execution
        def outer():
            capture = _PROGRAM_CAPTURE.get()
            self.assertIsNot(inner(), capture)
            self.assertIs(_PROGRAM_CAPTURE.get(), capture)
            self.assertEqual(len(_OBSERVERS.get()), len(before) + 1)

        outer()
        self.assertEqual(_OBSERVERS.get(), before)
        self.assertIs(_PROGRAM_CAPTURE.get(), previous)

    def test_reference_proof_keeps_the_mmap_and_program_free_scope_shape(self):
        from hepta.hia_nominal_program_native import SELECTOR, PIN_SELECTOR
        from hepta.hia_translation_validation import validate_translation
        from tests.hia_nominal_default_cases import returned_field_program

        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith("HEPTA_HIA_")}
        environment.update({SELECTOR: "", PIN_SELECTOR: ""})
        with ExitStack() as scope:
            scope.enter_context(patch.dict(os.environ, environment, clear=True))
            result = validate_translation(returned_field_program(), returned_field_program(),
                                          function="observe")
        self.assertEqual(result["status"], "unknown")
        self.assertEqual(result["reason"], "core_schema_outside_qualified_v1_v7_profile")
        self.assertNotIn("native_programs", result["checker"])
        self.assertNotIn("native_program_identity_error", result["checker"])
        self.assertNotIn("input_execution", result["checker"])
        self.assertFalse(result["execution_authority"])


if __name__ == "__main__":
    unittest.main()
