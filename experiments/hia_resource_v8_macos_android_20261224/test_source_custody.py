"""Inert owner, optimized refusal and exact source evidence controls."""
import json,os,subprocess,sys,unittest
from pathlib import Path
from unittest.mock import patch
from hashlib import sha256
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
import emit
from experiments.hia_resource_v8_linux_arm64_20261224 import source_custody as custody
from hepta import hia_native_helpers as helpers
from hepta.hia_producer_scope_state import MODULE_CORE_JSON_INTAKE
SOURCE=(ROOT/"experiments/hia_selected_plan_native_resource_20261224/selected_plan_native_resource_segmented.hepta").read_bytes()
DESC=(ROOT/"docs/HIA_SELECTED_MACHINE_PLAN_SOURCE_PROFILES.json").read_bytes()

class SourceCustody(unittest.TestCase):
    def test_every_owner_refused_before_assembly(self):
        clean={k:v for k,v in os.environ.items() if not k.startswith("HEPTA_HIA_")}
        def action():return emit.emit(SOURCE,DESC,target="arm64-apple-macos13",min_version=13)
        with patch.dict(os.environ,clean,clear=True),patch.object(custody,"assemble_program",side_effect=AssertionError("assembly entered")) as assemble:
            for v in ("","selected"):
                with patch.dict(os.environ,{"HEPTA_HIA_ASSEMBLY_CORE_MANIFEST":v}):
                    with self.assertRaisesRegex(ValueError,"native manifest selection"):action()
            with helpers.native_helpers_scope():
                with self.assertRaisesRegex(ValueError,"native helper scope"):action()
            token=MODULE_CORE_JSON_INTAKE.set(object())
            try:
                with self.assertRaisesRegex(ValueError,"private producer state"):action()
            finally:MODULE_CORE_JSON_INTAKE.reset(token)
            assemble.assert_not_called()
    def test_optimized_wrappers_fail_before_any_action(self):
        for name in ("emit.py","audit_instructions.py","build_on_mac.py","negative_link.py","run_adb.py","run_mac.py","verify_readback.py"):
            with self.subTest(name=name):
                r=subprocess.run([sys.executable,"-O","-B",str(HERE/name),"--help"],capture_output=True,timeout=10)
                self.assertEqual((r.returncode,r.stdout),(1,b""))
                self.assertIn(b"qualification requires active assertions",r.stderr)
    def test_historical_physical_evidence_aliases_exact_public_raw(self):
        raw=(HERE.parent/"hia_resource_v8_linux_arm64_20261224/evidence/actual-raw.bin").read_bytes()
        historical=json.loads((HERE/"evidence/independent-physical-readback.json").read_bytes())
        digest=sha256(raw).hexdigest()
        self.assertEqual((len(raw),digest),(historical["actual_raw_bytes_each"],historical["actual_raw_sha256_each"]))
        for tag in ("mac","android"):
            self.assertEqual((historical[tag]["actual_raw_sha256"],historical[tag]["actual_calls"]),(digest,1077))
        self.assertEqual(sha256(DESC).hexdigest(),historical["source_resource_reconstructed_sha256"])
if __name__=="__main__":unittest.main()
