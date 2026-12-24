"""Explicit HCFG6403 signature, prior refusal and reproducible authored source."""
import importlib.util,unittest
from pathlib import Path
from profile import fixtures,admit
from author import document,BASE
from hepta.hia_agent_assembly import render_assembly,assemble_program
from hepta.hia_program import verify_program
from tests.test_hia_program_native import scalar_document
HERE=Path(__file__).resolve().parent
class TupleProfileTests(unittest.TestCase):
    def test_two_subjects(self):
        self.assertEqual([(r["name"],len(admit(r["document"])[1])) for r in fixtures()],[("tuple_call",1328),("hia_pair_recombine",896)])
    def test_exact_authored_HIA(self):
        source=(HERE/"arm64_tuple_calls.hepta").read_bytes();self.assertEqual(render_assembly(document()).encode(),source);self.assertEqual(assemble_program(source).sha256,"2057f5964325100f777986488608a9c0afcf50d12b3c5544fb91949b6f7d7c81")
    def test_old_HCFG6402_refuses_same_valid_Core(self):
        s=importlib.util.spec_from_file_location("old_cfg_profile",BASE.parent/"profile.py");old=importlib.util.module_from_spec(s);s.loader.exec_module(old)
        for r in fixtures():
            self.assertIsNotNone(verify_program(r["document"]))
            with self.assertRaises((AssertionError,ValueError,KeyError)):old.admit(r["document"])
    def test_public_pair_and_nine_args_remain_refused(self):
        d=scalar_document();fs={f["name"]:f for f in d["functions"]}
        for name in ("pair","nine_arguments","no_result"):
            raw={"schema":d["schema"],"module":d["module"],"functions":[fs[name]],"exports":[name]}
            self.assertIsNotNone(verify_program(raw))
            with self.assertRaises((AssertionError,ValueError,KeyError)):admit(raw)
if __name__=="__main__":unittest.main(verbosity=2)
