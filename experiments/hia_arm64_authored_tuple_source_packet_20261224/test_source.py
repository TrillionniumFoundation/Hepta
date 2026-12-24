"""Exact native tuple source author and independent packet signature oracles."""
import hashlib,struct,sys,unittest
from pathlib import Path
from author import document,BASE
from hepta.hia_agent_assembly import assemble_program,render_assembly
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"hia_arm64_authored_tuple_calls_20261224"))
from profile import fixtures,admit
class TupleSourcePacketTests(unittest.TestCase):
    def test_exact_authored_HIA(self):
        src=(HERE/"arm64_tuple_packet.hepta").read_bytes();self.assertEqual(src,render_assembly(document()).encode());self.assertEqual(assemble_program(src).sha256,"156b7a6d45c1215cb41440e2a922b0d4ecc06a694563e5e9dc238d047731344a")
    def test_exact_prior_packet_source(self):
        self.assertEqual(hashlib.sha256(BASE.read_bytes()).hexdigest(),"ea0335f9982f7e5b62acf5df8a8270b4579f73ed415b12254abfec2e705e60db")
    def test_exact_tuple_and_void_signature_packets(self):
        rows=[]
        for f in fixtures():
            p,b=admit(f["document"]);_,nf,nb,_=struct.unpack_from("<4Q",b);returns=[struct.unpack_from("<6Q",b,32+48*i)[4] for i in range(nf)]
            rows.append((f["name"],p.sha256,hashlib.sha256(b).hexdigest(),len(b),returns))
        self.assertEqual(rows,[("tuple_call","ecd2c52952236a1682ed5d1f57a74403dcc7e18ad2daa885aa6b7d295f01174c","711ba26bb0d0f2c609d859c33316c99cdaf472f39796792b47c9836d2bb44cf2",1328,[1,2,0]),("hia_pair_recombine","c4adf623ccba3513892da6abc63417ae7b0055b695f4ce3cf2cabd045d1220c4","9f08355d098db6f6bbfb08491195ebba2b7428b15a0e2274e9df2c00af24bc61",896,[1,2])])
if __name__=="__main__":unittest.main(verbosity=2)
