"""Independent Core admission and author-source reproducibility controls."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import copy,sys,unittest
from pathlib import Path
from pure_custody import owner_guard
owner_guard()
from profile import fixtures,admit
from author import document
from hepta.hia_agent_assembly import render_assembly,assemble_program
from hepta.hia_program import verify_program
from tests.test_hia_program_native import scalar_document
HERE=Path(__file__).resolve().parent
class PureCFGProfileTests(unittest.TestCase):
    def test_two_admitted_exact_core_documents(self):
        rows=fixtures();self.assertEqual([(f["name"],len(admit(f["document"])[1])) for f in rows],[("edge_swap",1056),("hia_cfg_diamond",1056)])
    def test_source_exact_reproducibility(self):
        source=(HERE/"arm64_pure_cfg.hepta").read_bytes()
        self.assertEqual(render_assembly(document()).encode(),source)
        self.assertEqual(assemble_program(source).sha256,"ded1c12303367bf935953d7c365f73e027571771387a866f0740648c03adb541")
    def test_semantically_valid_outside_profile(self):
        d=scalar_document();f={x["name"]:x for x in d["functions"]}
        for names in (("nine_arguments",),("bool_gate",),("scalar_mix",),("int_div_checked_u64",),("tuple_call","pair","no_result")):
            with self.subTest(names=names):
                doc={"schema":d["schema"],"module":d["module"],"functions":[f[n] for n in names],"exports":[names[0]]}
                self.assertIsNotNone(verify_program(doc))
                with self.assertRaises((ValueError,KeyError,AssertionError)):admit(doc)
    def test_forged_semantic_source_refused(self):
        d=copy.deepcopy(fixtures()[0]["document"]);d["functions"][0]["blocks"][2]["term"]["args"][0]="not_defined"
        with self.assertRaises((ValueError,KeyError,AssertionError)):admit(d)
if __name__=="__main__":unittest.main(verbosity=2)
