"""Run unchanged original control suite against each private owner module."""
import argparse,importlib.util,json,sys,unittest
from pathlib import Path
def load(path):
    spec=importlib.util.spec_from_file_location("original_owner_tests",path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def main(a):
    root=a.root.resolve();sys.path.insert(0,str(root))
    from tools import hia_selfhost_process_owner as owner
    tests=load(root/"tests/test_hia_selfhost_process_owner.py")
    suite=unittest.defaultTestLoader.loadTestsFromModule(tests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    doc={"testsRun":result.testsRun,"failures":len(result.failures),"errors":len(result.errors),"skipped":len(result.skipped),
         "successful":result.wasSuccessful(),"observations":tests.ColdProcessOwnerTests.observations}
    a.output.write_text(json.dumps(doc,indent=2,sort_keys=True)+"\n")
    if not result.wasSuccessful():raise SystemExit(1)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--root",type=Path,required=True);p.add_argument("--output",type=Path,required=True);main(p.parse_args())
