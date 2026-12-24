"""Inert checkout/hosted owner/optimized wrapper and source profile controls."""
import os,subprocess,sys,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
from codegen_custody import PROFILES,HISTORICAL,CURRENT,enter_source
from hepta import hia_native_helpers as helpers
from hepta.hia_producer_scope_state import MODULE_CORE_JSON_INTAKE

class CodegenCustodyTests(unittest.TestCase):
    def test_owner_after_exact_checkout_and_before_helper_import(self):
        clean={k:v for k,v in os.environ.items() if not k.startswith("HEPTA_HIA_")}
        with patch.dict(os.environ,clean,clear=True),patch("codegen_custody.verify_checkout",return_value={}):
            for value in ("","selected"):
                with patch.dict(os.environ,{"HEPTA_HIA_ASSEMBLY_CORE_MANIFEST":value}):
                    with self.assertRaisesRegex(ValueError,"native manifest selection"):enter_source(ROOT,CURRENT)
            with helpers.native_helpers_scope():
                with self.assertRaisesRegex(ValueError,"native helper selection"):enter_source(ROOT,CURRENT)
            token=MODULE_CORE_JSON_INTAKE.set(object())
            try:
                with self.assertRaisesRegex(ValueError,"private producer state"):enter_source(ROOT,CURRENT)
            finally:MODULE_CORE_JSON_INTAKE.reset(token)
    def test_distinct_historical_and_current_exact_source(self):
        self.assertEqual(PROFILES[HISTORICAL][0],"50fa70272c8f5528172b644b21d3d5630890e451")
        self.assertEqual(PROFILES[CURRENT][0],"f00783298c8670f0db0db1a15880c57b33cc3ba8")
        self.assertNotEqual(PROFILES[HISTORICAL][1:4],PROFILES[CURRENT][1:4])
    def test_optimized_wrappers_refuse_before_options(self):
        for name in ("build.py","prepare_cases.py","prepare_refusals.py","run_chain.py","verify_readback.py"):
            with self.subTest(name=name):
                r=subprocess.run([sys.executable,"-O","-B",str(HERE/name),"--help"],capture_output=True,timeout=10)
                self.assertEqual((r.returncode,r.stdout),(1,b""));self.assertIn(b"qualification requires active assertions",r.stderr)

if __name__=="__main__":unittest.main()
