"""Unchanged current original selected unit-test suites in an isolated private package."""
import argparse,json,sys,unittest
from pathlib import Path
MODULES=("tests.test_hia_program","tests.test_hia_program_composite","tests.test_hia_bounded_profile","tests.test_hia_word_memory","tests.test_hia_bounded_input_utf8","tests.test_hia_bounded_mutable_snapshot")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--root",required=True,type=Path);p.add_argument("--package",required=True,type=Path);p.add_argument("--output",required=True,type=Path);a=p.parse_args()
    root=a.root.resolve();pkg=a.package.resolve();sys.path.insert(0,str(root));sys.path.insert(0,str(pkg))
    from hepta import hia_program,hia_program_runtime
    assert Path(hia_program.__file__).resolve()==pkg/"hepta/hia_program.py" and Path(hia_program_runtime.__file__).resolve()==pkg/"hepta/hia_program_runtime.py"
    tests=unittest.defaultTestLoader.loadTestsFromNames(MODULES);r=unittest.TextTestRunner(verbosity=2).run(tests)
    a.output.write_text(json.dumps({"modules":MODULES,"tests":r.testsRun,"failures":len(r.failures),"errors":len(r.errors),"skipped":len(r.skipped),
       "successful":r.wasSuccessful()},indent=2,sort_keys=True)+"\n")
    if not r.wasSuccessful() or r.skipped:raise SystemExit(1)
