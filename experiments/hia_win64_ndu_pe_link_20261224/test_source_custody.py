"""Source and preflight custody tests only; no target execution."""
from pathlib import Path
from hashlib import sha256
import json
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import sys

from experiments.hia_win64_ndu_pe_link_20261224 import cross_observer

HERE=Path(__file__).resolve().parent
def read(name):
    return json.loads((HERE/"evidence"/name).read_bytes())

class SourceCustodyTests(unittest.TestCase):
    def test_optimized_python_refuses_before_argument_processing(self):
        for name in ("build.py","cross_observer.py","official_mingw.py","negative_pe.py"):
            with self.subTest(name=name):
                child=subprocess.run([sys.executable,"-O","-B",str(HERE/name),"--help"],
                    capture_output=True,timeout=10)
                self.assertEqual(child.returncode,1)
                self.assertIn(b"qualification requires active assertions",child.stderr)
                self.assertEqual(child.stdout,b"")

    def test_changed_observer_source_refused_before_tool_lookup_or_output(self):
        for changed in ("observer.c","observer.S"):
            with self.subTest(changed=changed), tempfile.TemporaryDirectory() as d:
                root=Path(d)
                for name in ("observer.c","observer.S"):
                    raw=(HERE/name).read_bytes()
                    (root/name).write_bytes(raw+(b"\n" if name==changed else b""))
                out=root/"output"
                # The check is about source identity, not ambient tool-root
                # presence or the CI mount's disk budget.
                with patch.object(cross_observer,"HERE",root), \
                    patch.object(sys,"argv",["cross_observer.py","--tool-root",str(root/"missing-tool-root"),"--output",str(out)]), \
                    patch.object(cross_observer.shutil,"disk_usage",return_value=type("Disk",(),{"free":8<<30})()), \
                    patch.object(cross_observer.subprocess,"run",side_effect=AssertionError("compiler launched")) as run:
                    with self.assertRaisesRegex(ValueError,"source identity differs"):
                        cross_observer.main()
                    run.assert_not_called()
                self.assertFalse(out.exists())

    def test_original_pinned_source_and_link_evidence_still_bind(self):
        observer=read("actual-cross-observer.json")
        linked=read("actual-linked-pe.json")
        refusal=read("runtime-isolation-refusal.json")
        self.assertEqual(sha256((HERE/"observer.c").read_bytes()).hexdigest(),observer["source_c_sha256"])
        self.assertEqual(sha256((HERE/"observer.S").read_bytes()).hexdigest(),observer["source_assembly_sha256"])
        self.assertEqual((observer["source_c_sha256"],observer["source_assembly_sha256"],observer["observer_sha256"]),
                         (cross_observer.SOURCE_C,cross_observer.SOURCE_ASM,cross_observer.IMAGE))
        self.assertEqual((linked["actual_import_dll"],linked["actual_unwind_rows"],linked["actual_rel32"]),
                         ("msvcrt.dll",203,1207))
        self.assertFalse(observer["actual_windows_execution"])
        self.assertFalse(refusal["wine_execution"])
        self.assertFalse(refusal["alternate_isolation_or_control_bypass_attempted"])

if __name__=="__main__":
    unittest.main()
