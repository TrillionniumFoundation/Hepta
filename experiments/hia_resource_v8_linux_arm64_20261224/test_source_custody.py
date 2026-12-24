"""Inert owner and original raw evidence controls; no guest execution."""
from pathlib import Path
from hashlib import sha256
import json
import os
import struct
import subprocess
import sys
import unittest
from unittest.mock import patch
from experiments.hia_resource_v8_linux_arm64_20261224 import source_custody as custody
from hepta import hia_native_helpers as helpers
from hepta.hia_producer_scope_state import MODULE_CORE_JSON_INTAKE

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sha=lambda b:sha256(b).hexdigest()

class ResourceSourceCustody(unittest.TestCase):
    def test_selected_states_refuse_before_assembly(self):
        clean={k:v for k,v in os.environ.items() if not k.startswith("HEPTA_HIA_")}
        with patch.dict(os.environ,clean,clear=True),\
             patch.object(custody,"assemble_program",side_effect=AssertionError("assembly entered")) as assembly:
            for value in ("","selected"):
                with self.subTest(manifest=value),patch.dict(os.environ,{"HEPTA_HIA_ASSEMBLY_CORE_MANIFEST":value}):
                    with self.assertRaisesRegex(ValueError,"native manifest selection"):
                        custody.admit_resource_source(b"inert")
            with helpers.native_helpers_scope():
                with self.assertRaisesRegex(ValueError,"native helper scope"):
                    custody.admit_resource_source(b"inert")
                with patch.object(helpers,"_CORE_ARM64_BUILD",object()):
                    with self.assertRaisesRegex(ValueError,"native helper scope"):
                        custody.admit_resource_source(b"inert")
            token=MODULE_CORE_JSON_INTAKE.set(object())
            try:
                with self.assertRaisesRegex(ValueError,"private producer state"):
                    custody.admit_resource_source(b"inert")
            finally:MODULE_CORE_JSON_INTAKE.reset(token)
            with self.assertRaisesRegex(ValueError,"exact immutable resource source"):
                custody.admit_resource_source(b"inert")
            assembly.assert_not_called()

    def test_optimized_qualification_refuses_before_options(self):
        for name in ("build.py","admission.py","run_emulated.py","verify_readback.py"):
            with self.subTest(script=name):
                r=subprocess.run([sys.executable,"-O","-B",str(HERE/name),"--help"],
                    capture_output=True,timeout=10)
                self.assertEqual((r.returncode,r.stdout),(1,b""))
                self.assertIn(b"qualification requires active assertions",r.stderr)

    def test_exact_historical_raw_against_original_descriptor(self):
        descriptor=(ROOT/"docs/HIA_SELECTED_MACHINE_PLAN_SOURCE_PROFILES.json").read_bytes()
        recorded=(HERE/"evidence/actual-raw.bin").read_bytes()
        source=(ROOT/"experiments/hia_selected_plan_native_resource_20261224/selected_plan_native_resource_segmented.hepta").read_bytes()
        self.assertEqual(sha(source),custody.SOURCE)
        self.assertEqual(sha(descriptor),"985e18331e9cbf836fdda4872fc88c7f1dca25077be874b1b85d51509b16e4c8")
        self.assertEqual(sha(recorded),"c355f73df588d8ea6b5ab585942436a5a01e8afbb54f0056044499a7704e7b21")
        self.assertEqual(recorded[:16],b"HRSCV801"+struct.pack("<Q",1077))
        rows=list(struct.iter_unpack("<4Q",recorded[16:]))
        self.assertEqual(rows[:2],[(0,0,8559,1),(1,0,1070,1)])
        self.assertEqual(rows[1072:],[(2,i,0,1) for i in (1070,1071,1<<32,1<<63,(1<<64)-1)])
        parsed=[]
        for i,(kind,index,value,ok) in enumerate(rows[2:1072]):
            self.assertEqual((kind,index,ok),(2,i,1))
            parsed.append(value.to_bytes(8,"little"))
        self.assertEqual(b"".join(parsed),descriptor+b"\0")

if __name__=="__main__":
    unittest.main()
