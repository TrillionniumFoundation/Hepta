"""Inert owner, source archive, bounded handshake and optimized refusal controls."""
import os,subprocess,sys,tempfile,time,unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(HERE))
from source_custody import owner_guard,exact_archive_tree,admit_source,CURRENT
from run_capped import read_ready,selected_inputs
from hepta import hia_native_helpers as helpers
from hepta.hia_producer_scope_state import MODULE_CORE_JSON_INTAKE

class CustodyTests(unittest.TestCase):
    def test_reject_owner_before_assembly(self):
        clean={k:v for k,v in os.environ.items() if not k.startswith("HEPTA_HIA_")}
        with patch.dict(os.environ,clean,clear=True),patch("source_custody.verify_checkout",return_value={}),patch("hepta.hia_agent_assembly.assemble_program",side_effect=AssertionError("assembly entered")) as assembly:
            for v in ("","selected"):
                with patch.dict(os.environ,{"HEPTA_HIA_ASSEMBLY_CORE_MANIFEST":v}):
                    with self.assertRaisesRegex(ValueError,"native manifest selection"):admit_source(ROOT,CURRENT)
            with helpers.native_helpers_scope():
                with self.assertRaisesRegex(ValueError,"native helper selection"):admit_source(ROOT,CURRENT)
            token=MODULE_CORE_JSON_INTAKE.set(object())
            try:
                with self.assertRaisesRegex(ValueError,"private producer state"):admit_source(ROOT,CURRENT)
            finally:MODULE_CORE_JSON_INTAKE.reset(token)
            assembly.assert_not_called()
    def test_exact_archive_tree_detects_bytes_modes_and_extra_paths(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);f=p/"a";f.write_bytes(b"original")
            base=exact_archive_tree(p)
            f.write_bytes(b"changed");self.assertNotEqual(exact_archive_tree(p),base)
            f.write_bytes(b"original");self.assertEqual(exact_archive_tree(p),base)
            f.chmod(0o755);self.assertNotEqual(exact_archive_tree(p),base)
            f.chmod(0o644);self.assertEqual(exact_archive_tree(p),base)
            (p/"extra").write_bytes(b"");self.assertNotEqual(exact_archive_tree(p),base)
    def test_optimized_wrappers_refuse_before_options(self):
        for name in ("build.py","admission.py","audit_source_calls.py","prepare_cases.py","resource_probe.py","resource_all_probe.py","run_capped.py","verify_readback.py"):
            with self.subTest(name=name):
                r=subprocess.run([sys.executable,"-O","-B",str(HERE/name),"--help"],capture_output=True,timeout=10)
                self.assertEqual((r.returncode,r.stdout),(1,b""));self.assertIn(b"qualification requires active assertions",r.stderr)
    def test_readiness_deadline_and_prefix_exact(self):
        from types import SimpleNamespace
        for data in (b"ORIGINAL_RESOURCE_GATES_READY\n",b"ORIGINAL_",b"wrong"):
            r,w=os.pipe()
            try:
                with os.fdopen(r,"rb") as f:
                    os.write(w,data);before=time.monotonic()
                    actual=read_ready(SimpleNamespace(stdout=f),before+0.05)
                    self.assertLess(time.monotonic()-before,1)
                    self.assertEqual(actual,data if data.startswith(b"ORIGINAL_") else b"w")
            finally:os.close(w)
    def test_named_observer_does_not_replace_historical(self):
        h=selected_inputs("historical");n=selected_inputs("dot-gcc14-named-objects")
        self.assertNotEqual(h["observer"],n["observer"])
        self.assertEqual({k:v for k,v in h.items() if k!="observer"},{k:v for k,v in n.items() if k!="observer"})

if __name__=="__main__":unittest.main()
