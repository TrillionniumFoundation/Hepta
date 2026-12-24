"""Source-only custody controls; no package extraction or target execution."""
from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest
from experiments.hia_linux_arm64_ndu_emulated_20261224.official_toolchain import fetch

HERE=Path(__file__).resolve().parent
EVIDENCE=HERE/"evidence"
def sha(raw):return sha256(raw).hexdigest()
def read(name):return json.loads((EVIDENCE/name).read_bytes())

class SourceCustodyTests(unittest.TestCase):
    def test_staged_bytes_require_exact_digest_and_extent_before_create(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);staged=root/"incoming";staged.mkdir()
            artifact=staged/"pkg";raw=b"exact public archive payload";artifact.write_bytes(raw)
            out=root/"out";fetch("pool/pkg",out,sha(raw),len(raw),staged=staged)
            self.assertEqual(out.read_bytes(),raw)
            for i,(digest,size) in enumerate((("0"*64,len(raw)),(sha(raw),len(raw)+1))):
                with self.subTest(i=i),self.assertRaises(AssertionError):
                    fetch("pool/pkg",root/f"refused-{i}",digest,size,staged=staged)
                self.assertFalse((root/f"refused-{i}").exists())
            symlink=staged/"alias";symlink.symlink_to(artifact)
            with self.assertRaises(AssertionError):
                fetch("pool/alias",root/"refused-symlink",sha(raw),len(raw),staged=staged)
            self.assertFalse((root/"refused-symlink").exists())

    def test_assertion_based_qualifiers_refuse_optimized_interpreter(self):
        for name in ("official_toolchain.py","prepare_cases.py","verify_observer_load.py"):
            with self.subTest(name=name):
                child=subprocess.run([sys.executable,"-O","-B",str(HERE/name),"--help"],
                    capture_output=True,timeout=10)
                self.assertEqual(child.returncode,1)
                self.assertIn(b"qualification requires active assertions",child.stderr)
                self.assertEqual(child.stdout,b"")

    def test_published_historical_artifact_bindings_and_all_case_rows(self):
        built=read("reproduced-link-and-observer.json")
        actual=read("actual-guest-observation.json")
        linked=read("actual-linked-object.json")
        reference=read("original-x64-replay.json")
        for name,key in (("observer.c","observer_c_sha256"),("observer.S","observer_s_sha256")):
            self.assertEqual(sha((HERE/name).read_bytes()),built[key])
        self.assertEqual(linked["linked_sha256"],built["linked_sha256"])
        self.assertEqual(linked["linked_sha256"],actual["exact_input_hashes"]["dso"])
        self.assertEqual(linked["linked_sha256"],reference["linux_arm64_linked_sha256"])
        self.assertEqual(linked["object_sha256"],built["object_sha256"])
        self.assertEqual(linked["object_sha256"],reference["linux_arm64_object_sha256"])
        self.assertEqual(reference["cases_sha256"],actual["exact_input_hashes"]["cases"])
        self.assertEqual(len(reference["cases"]),11)
        self.assertEqual(len(actual["actual_rows"]),11)
        for x,y in zip(reference["cases"],actual["actual_rows"]):
            self.assertEqual((x["index"],x["expected_linux_arm64_output_bytes"],x["expected_linux_arm64_output_sha256"]),
                             (y["index"],y["response_bytes"],y["response_sha256"]))
        self.assertTrue(actual["actual_emulated_execution"])
        self.assertFalse(actual["physical_execution"])
        self.assertFalse(actual["production_activated"])
        self.assertEqual((actual["actual_accepted"],actual["actual_refused"]),(6,5))
        # These are historical report consistency checks, not raw guest readback.

if __name__=="__main__":
    unittest.main()
