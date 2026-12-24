"""New explicit author/source callable profile regression controls."""
import copy,hashlib,importlib.util,unittest
from pathlib import Path
from profile import fixtures,admit
from author import document,BASE
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import render_assembly,assemble_program
from tests.test_hia_program_native import scalar_document
HERE=Path(__file__).resolve().parent
class CallsCFGProfileTests(unittest.TestCase):
    def test_original_two_entry_closures(self):
        rows=fixtures();self.assertEqual([(r["name"],len(admit(r["document"])[1])) for r in rows],[("alpha",1280),("zeta",1696)])
    def test_exact_author_source_reproduction(self):
        source=(HERE/"arm64_calls_cfg.hepta").read_bytes();self.assertEqual(source,render_assembly(document()).encode());self.assertEqual(assemble_program(source).sha256,"2aa1ccd63823b51d8ed51db6805a1011867e8669ae8cde9d89cf37bad76955dc")
    def test_original_unsupported_multiple_return_and_nine_args(self):
        d=scalar_document();fs={f["name"]:f for f in d["functions"]}
        for names in (("tuple_call","pair","no_result"),("nine_arguments",),("call_nine","nine_arguments")):
            with self.subTest(names=names):
                raw={"schema":d["schema"],"module":d["module"],"functions":[fs[n] for n in names],"exports":[names[0]]}
                self.assertIsNotNone(verify_program(raw))
                with self.assertRaises((AssertionError,ValueError,KeyError)):admit(raw)
    def test_recursion_rejected(self):
        d=copy.deepcopy(fixtures()[0]["document"]);d["functions"][0]["blocks"][0]["ops"][0]["attrs"]["function"]="alpha"
        with self.assertRaises((AssertionError,ValueError,KeyError)):admit(d)
    def test_old_profile_still_refuses_call_module(self):
        path=BASE.parent/"profile.py";s=importlib.util.spec_from_file_location("old_cfg_profile",path);p=importlib.util.module_from_spec(s);s.loader.exec_module(p)
        for r in fixtures():
            with self.assertRaises((AssertionError,ValueError,KeyError)):p.admit(r["document"])
if __name__=="__main__":unittest.main(verbosity=2)
