"""Inert exact-source/owner and fail-closed HCFG6401 wrapper tests."""
import os,subprocess,sys,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(HERE))
from pure_custody import PROFILES,HISTORICAL,CURRENT,enter_source,AUTHOR,SOURCE,sha
from hepta import hia_native_helpers as helpers
from hepta.hia_producer_scope_state import MODULE_CORE_JSON_INTAKE
class CustodyTests(unittest.TestCase):
    def test_early_owner_before_author_or_core(self):
        clean={k:v for k,v in os.environ.items() if not k.startswith("HEPTA_HIA_")}
        with patch.dict(os.environ,clean,clear=True),patch("pure_custody.verify_checkout",return_value={}):
            for value in ("","selected"):
                with patch.dict(os.environ,{"HEPTA_HIA_ASSEMBLY_CORE_MANIFEST":value}):
                    with self.assertRaisesRegex(ValueError,"native manifest selection"):enter_source(ROOT,CURRENT)
            with helpers.native_helpers_scope():
                with self.assertRaisesRegex(ValueError,"native helper selection"):enter_source(ROOT,CURRENT)
            token=MODULE_CORE_JSON_INTAKE.set(object())
            try:
                with self.assertRaisesRegex(ValueError,"private producer state"):enter_source(ROOT,CURRENT)
            finally:MODULE_CORE_JSON_INTAKE.reset(token)
    def test_immutable_original_author_and_native_hia(self):
        self.assertNotEqual(PROFILES[HISTORICAL],PROFILES[CURRENT])
        self.assertEqual(sha((HERE/"author.py").read_bytes()),AUTHOR)
        self.assertEqual(sha((HERE/"arm64_pure_cfg.hepta").read_bytes()),SOURCE)
    def test_optimized_operational_wrappers_fail_before_options(self):
        for name in ("guarded_author.py","build.py","generate_actual.py","prove.py","execute.py","readback.py","profile.py","reference.py","test_profile.py"):
            with self.subTest(name=name):
                r=subprocess.run([sys.executable,"-O","-B",str(HERE/name),"--help"],capture_output=True,timeout=10)
                self.assertEqual((r.returncode,r.stdout),(1,b""));self.assertIn(b"qualification requires active assertions",r.stderr)
if __name__=="__main__":unittest.main()
