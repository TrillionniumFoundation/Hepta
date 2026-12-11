"""Ordinary lifetime and no-selection controls for legacy proof observation."""
import unittest
from unittest.mock import patch

from hepta.hia_nominal_program_observation import (
    _OBSERVERS, _PROOF_CAPTURE, bind_nominal_proof_inputs, record_nominal_proof_inputs,
)


class LegacyNominalScopeTests(unittest.TestCase):
    def test_empty_capture_keeps_original_report_and_does_not_select(self):
        report = {"status": "unknown", "reason": "outside the selected profile"}

        @bind_nominal_proof_inputs
        def entry():
            record_nominal_proof_inputs(report,
                checker=lambda: self.fail("empty observation called a selection-dependent checker"))
            return report

        with patch("hepta.hia_nominal_program_native._Selection.package",
                   side_effect=AssertionError("observation selected a package")):
            self.assertIs(entry(), report)
        self.assertEqual(report, {"status": "unknown", "reason": "outside the selected profile"})

    def test_nested_success_restores_the_callers_scope(self):
        before, previous = _OBSERVERS.get(), _PROOF_CAPTURE.get()

        @bind_nominal_proof_inputs
        def inner():
            return _PROOF_CAPTURE.get()

        @bind_nominal_proof_inputs
        def outer():
            selected = _PROOF_CAPTURE.get()
            self.assertIsNot(inner(), selected)
            self.assertIs(_PROOF_CAPTURE.get(), selected)

        outer()
        self.assertEqual(_OBSERVERS.get(), before)
        self.assertIs(_PROOF_CAPTURE.get(), previous)

    def test_incomplete_entry_restores_the_callers_scope(self):
        before, previous = _OBSERVERS.get(), _PROOF_CAPTURE.get()
        failure = RuntimeError("ordinary proof input unavailable")

        @bind_nominal_proof_inputs
        def entry():
            raise failure

        with self.assertRaises(RuntimeError) as caught:
            entry()
        self.assertIs(caught.exception, failure)
        self.assertEqual(_OBSERVERS.get(), before)
        self.assertIs(_PROOF_CAPTURE.get(), previous)


if __name__ == "__main__":
    unittest.main()
