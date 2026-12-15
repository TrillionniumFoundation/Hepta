"""Run only the new data and retained Lean-evidence controls."""
import pathlib
import sys
import unittest
root=pathlib.Path(__file__).resolve().parent / "candidate"
sys.path.insert(0,str(root))
from tests import test_hia_selected_main_model_bridge as controls
suite=unittest.defaultTestLoader.loadTestsFromModule(controls)
assert suite.countTestCases()==8
result=unittest.TextTestRunner(verbosity=2).run(suite)
assert result.testsRun==8 and not result.skipped
raise SystemExit(0 if result.wasSuccessful() else 1)
