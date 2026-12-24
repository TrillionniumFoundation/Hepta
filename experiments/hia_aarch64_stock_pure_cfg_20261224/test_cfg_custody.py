"""Inert owner and optimized-mode controls, original source/observer pins."""
import os,subprocess,sys,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
from cfg_custody import PROFILES,HISTORICAL,CURRENT,enter_source,OBSERVER_PROFILES
from hepta import hia_native_helpers as helpers
from hepta.hia_producer_scope_state import MODULE_CORE_JSON_INTAKE

class StockCFGTests(unittest.TestCase):
    def test_early_owner_before_stock_oracle(self):
        clean={k:v for k,v in os.environ.items() if not k.startswith("HEPTA_HIA_")}
        with patch.dict(os.environ,clean,clear=True),patch("cfg_custody.verify_checkout",return_value={}):
            for val in ("","selected"):
                with patch.dict(os.environ,{"HEPTA_HIA_ASSEMBLY_CORE_MANIFEST":val}):
                    with self.assertRaisesRegex(ValueError,"native manifest selection"):enter_source(ROOT,CURRENT)
            with helpers.native_helpers_scope():
                with self.assertRaisesRegex(ValueError,"native helper selection"):enter_source(ROOT,CURRENT)
            token=MODULE_CORE_JSON_INTAKE.set(object())
            try:
                with self.assertRaisesRegex(ValueError,"private producer state"):enter_source(ROOT,CURRENT)
            finally:MODULE_CORE_JSON_INTAKE.reset(token)
    def test_source_observer_profiles_distinct(self):
        self.assertNotEqual(PROFILES[HISTORICAL],PROFILES[CURRENT])
        self.assertNotEqual(OBSERVER_PROFILES["historical"],OBSERVER_PROFILES["dot-gcc14-named-objects"])
    def test_optimized_entrypoints_refuse_before_options(self):
        for name in ("qualify.py","readback.py"):
            with self.subTest(name=name):
                r=subprocess.run([sys.executable,"-O","-B",str(HERE/name),"--help"],capture_output=True,timeout=10)
                self.assertEqual((r.returncode,r.stdout),(1,b""));self.assertIn(b"qualification requires active assertions",r.stderr)
if __name__=="__main__":unittest.main()
