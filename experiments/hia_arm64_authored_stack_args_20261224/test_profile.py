"""Explicit ninth stack-argument profile source/admission compatibility."""
import importlib.util,unittest
from pathlib import Path
from profile import fixtures,admit
from author import document
from hepta.hia_agent_assembly import render_assembly,assemble_program
from hepta.hia_program import verify_program
from tests.test_hia_program_native import scalar_document
HERE=Path(__file__).resolve().parent
class StackArgumentProfileTests(unittest.TestCase):
    def test_exact_nine_u64_subjects(self):
        self.assertEqual([(r["name"],len(admit(r["document"])[1])) for r in fixtures()],[("hia_nine_alt",1088),("hia_call_nine_alt",2144)])
    def test_exact_HIA_author_source(self):
        source=(HERE/"arm64_stack_args.hepta").read_bytes();self.assertEqual(render_assembly(document()).encode(),source);self.assertEqual(assemble_program(source).sha256,"fa075b04f0d14173b30be40dccaf2cb5cbf5f78a18a42becc5e53017631902dc")
    def test_old_HCFG6403_refuses_new_pure_nine_input(self):
        s=importlib.util.spec_from_file_location("old_tuple_profile",HERE.parent/"hia_arm64_authored_tuple_calls_20261224/profile.py");m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
        for r in fixtures():
            with self.assertRaises((AssertionError,ValueError,KeyError)):m.admit(r["document"])
    def test_original_mixed_nine_and_multi_return_still_refused(self):
        d=scalar_document();fs={f["name"]:f for f in d["functions"]}
        for name in ("nine_arguments","pair","no_result","edge_swap"):
            raw={"schema":d["schema"],"module":d["module"],"functions":[fs[name]],"exports":[name]}
            self.assertIsNotNone(verify_program(raw))
            with self.assertRaises((AssertionError,ValueError,KeyError)):admit(raw)
if __name__=="__main__":unittest.main(verbosity=2)
