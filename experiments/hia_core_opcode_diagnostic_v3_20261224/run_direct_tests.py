"""Explicit experimental package import for tests only, no public routing."""
import importlib.util
import sys
import unittest
from pathlib import Path
base=Path(__file__).resolve().parent
for name,path in [('hepta.hia_core_opcode_diagnostic_v3',base/'hepta/hia_core_opcode_diagnostic_v3.py'),('developer_opcode_v3_tests',base/'tests/test_hia_core_opcode_diagnostic_v3.py')]:
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    spec.loader.exec_module(module)
r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(module))
if r.testsRun!=6 or r.skipped or not r.wasSuccessful():raise SystemExit(1)
