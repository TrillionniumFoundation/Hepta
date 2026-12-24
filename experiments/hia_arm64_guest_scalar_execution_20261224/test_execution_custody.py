"""Inert exact-current ownership, source profile and optimized-mode controls."""
import os,subprocess,sys,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
from execution_custody import PROFILES,HISTORICAL,CURRENT,enter_source,admitted_objects
from hepta import hia_native_helpers as helpers
from hepta.hia_producer_scope_state import MODULE_CORE_JSON_INTAKE

class ExecutionCustodyTests(unittest.TestCase):
    def test_early_owner_before_stock_oracle(self):
        clean={k:v for k,v in os.environ.items() if not k.startswith("HEPTA_HIA_")}
        with patch.dict(os.environ,clean,clear=True),patch("execution_custody.verify_checkout",return_value={}):
            for value in ("","selected"):
                with patch.dict(os.environ,{"HEPTA_HIA_ASSEMBLY_CORE_MANIFEST":value}):
                    with self.assertRaisesRegex(ValueError,"native manifest selection"):enter_source(ROOT,CURRENT)
            with helpers.native_helpers_scope():
                with self.assertRaisesRegex(ValueError,"native helper selection"):enter_source(ROOT,CURRENT)
            token=MODULE_CORE_JSON_INTAKE.set(object())
            try:
                with self.assertRaisesRegex(ValueError,"private producer state"):enter_source(ROOT,CURRENT)
            finally:MODULE_CORE_JSON_INTAKE.reset(token)
    def test_distinct_source_and_fresh_object_requirement(self):
        self.assertEqual(PROFILES[HISTORICAL][0],"3cf54a79c8befd4ca574367153e5d934e3603d94")
        self.assertEqual(PROFILES[CURRENT][0],"d1f299041235f7f8f5f473ae5f3c6d9c3b3daaf7")
        with self.assertRaisesRegex(ValueError,"fresh current generated raw custody required"):admitted_objects(ROOT,CURRENT,None)
        with self.assertRaisesRegex(ValueError,"historical profile uses only committed"):admitted_objects(ROOT,HISTORICAL,ROOT)
    def test_optimized_entrypoints_refuse(self):
        for name in ("qualify.py","readback.py","compare_repeats.py"):
            with self.subTest(name=name):
                r=subprocess.run([sys.executable,"-O","-B",str(HERE/name),"--help"],capture_output=True,timeout=10)
                self.assertEqual((r.returncode,r.stdout),(1,b""));self.assertIn(b"qualification requires active assertions",r.stderr)

if __name__=="__main__":unittest.main()
