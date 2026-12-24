"""Exact native nine-argument packet source and independently expected payload identity."""
import hashlib,struct,sys,unittest
from pathlib import Path
from author import document,BASE
from hepta.hia_agent_assembly import assemble_program,render_assembly
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"hia_arm64_authored_stack_args_20261224"))
from profile import fixtures,admit
class StackSourcePacketTests(unittest.TestCase):
    def test_exact_native_authored_source(self):
        raw=(HERE/"arm64_stack_packet.hepta").read_bytes();self.assertEqual(render_assembly(document()).encode(),raw);self.assertEqual(assemble_program(raw).sha256,"57e5508e5943716caf6845ec478d202188299fa917f0af0cf961e66382bdb0a2")
    def test_exact_prior_call_source_author(self):
        self.assertEqual(hashlib.sha256(BASE.read_bytes()).hexdigest(),"ea0335f9982f7e5b62acf5df8a8270b4579f73ed415b12254abfec2e705e60db")
    def test_independent_exact_nine_arg_packet_oracles(self):
        rows=[]
        for f in fixtures():
            p,b=admit(f["document"]);nf=struct.unpack_from("<Q",b,8)[0];counts=[struct.unpack_from("<4Q",b,32+i*1056)[0] for i in range(nf)]
            rows.append((f["name"],p.sha256,hashlib.sha256(b).hexdigest(),len(b),counts))
        self.assertEqual(rows,[("hia_nine_alt","5290a228bd1502f5b15434cec70863bb12e2b4f8eb0285def3fc6c771c5343cd","4c624eedbdcb494212739a1934cfcd5f759a607f03c49d35fc4900175fdc0d0b",1088,[9]),("hia_call_nine_alt","faa876a74cadcd9b96cbafe111cb4f7a19cbbae57162829846f2ab897b6ac73a","bdfc789d7797d35eced1335df8385e1ac28f679bd573bc8dc4854d0945218972",2144,[9,9])])
if __name__=="__main__":unittest.main(verbosity=2)
