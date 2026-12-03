"""Actual extraction and outer owner controls, all required and no skips."""
import pathlib,sys,unittest
assert sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
sys.path.insert(0,str(pathlib.Path(__file__).absolute().parent))
suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(name) for name in ("test_opcode_original_cases","test_opcode_outer"))
assert suite.countTestCases()==14
result=unittest.TextTestRunner(verbosity=2).run(suite)
if result.testsRun!=14 or not result.wasSuccessful() or result.skipped or result.expectedFailures or result.unexpectedSuccesses:raise SystemExit(1)
