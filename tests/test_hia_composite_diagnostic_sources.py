"""Diagnostic generators preserve complete checked-in module source."""
from pathlib import Path
import unittest

from tools import generate_hia_composite_constructor as constructor
from tools import generate_hia_composite_functions as functions


ROOT = Path(__file__).resolve().parents[1]


class CompositeDiagnosticSourceTests(unittest.TestCase):
    def test_constructor_diagnostics_reproduce_complete_module(self):
        expected = ROOT / 'hepta/hia_composite_constructor_errors.py'
        self.assertEqual(constructor.diagnostic_module_source().encode('utf-8'),
                         expected.read_bytes())

    def test_function_diagnostics_reproduce_complete_module(self):
        expected = ROOT / 'hepta/hia_composite_functions_errors.py'
        self.assertEqual(functions.diagnostic_module_source().encode('utf-8'),
                         expected.read_bytes())


if __name__ == '__main__':
    unittest.main()
