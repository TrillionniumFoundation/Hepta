"""Solver dependency failure controls outside the frozen original caller module.

The original machine-validation caller remains byte-identical to its admitted
source. This additional control reuses its helpers, without collecting its tests
again or widening the original caller source admission.
"""
from __future__ import annotations

import unittest
from unittest.mock import patch

from tests import test_hia_agent_native_machine_validation as original


@unittest.skipUnless(original.AVAILABLE, "Linux x86-64, GNU ld and pinned Z3 are required")
class AgentNativeSolverInitializationTests(original.AgentToolCase):
    prepare = original.AgentNativeMachineValidationTests.prepare
    native_arguments = original.AgentNativeMachineValidationTests.native_arguments
    native_verify = original.AgentNativeMachineValidationTests.native_verify
    read_proof = original.AgentNativeMachineValidationTests.read_proof
    reject_consumption = original.AgentNativeMachineValidationTests.reject_consumption

    def test_solver_initialization_failures_are_unknown_and_cannot_authorize_execution(self):
        import hepta.hia_safe_core as checker
        from hepta.hia_cnf_native import NativeCnf, UNKNOWN
        # Exercise the general provider while keeping the selected decoder.
        # Native no-decision results already permit the existing Z3 route.
        for name, result in (("solve_circuit", None), ("solve_artifact_wire", None),
                             ("solve_sparse", (UNKNOWN, 0, 0))):
            no_decision = patch.object(NativeCnf, name, return_value=result)
            no_decision.start()
            self.addCleanup(no_decision.stop)
        candidate, admitted, built = self.prepare()
        original_import = checker.importlib.import_module
        for error in (ImportError("missing solver binding"),
                      OSError("shared solver library cannot be loaded"),
                      AttributeError("undefined symbol: Z3_solver_register_on_clause"),
                      RuntimeError("solver dependency initialization failed")):
            def unavailable(name, *args, **kwargs):
                if name == "z3":
                    raise error
                return original_import(name, *args, **kwargs)
            with (self.subTest(error=type(error).__name__),
                  patch.object(checker.importlib, "import_module", side_effect=unavailable)):
                result = self.native_verify(candidate, built)
                self.assertEqual(result["checks"][0]["status"], "unknown")
                _record, evidence, _assumptions = self.read_proof(result)
                self.assertIsNone(evidence["validation"])
                self.assertIsNone(evidence["solver"])
                self.assertEqual(evidence["queries"], [])
                self.assertIn(type(error).__name__, evidence["reason"])
                self.assertIn("no proof result", evidence["reason"])
                self.reject_consumption(built, admitted, result["verification_receipt"])
        # A separate request can use the same service after the dependency recovers.
        result = self.native_verify(candidate, built)
        self.assertEqual(result["checks"][0]["status"], "proved")

