"""Source identities, exact representation and unchanged prior profile refusals."""
import hashlib,importlib.util,struct,unittest
from pathlib import Path
from author import document
from packet_author import document as packet_document
from profile import admit,fixtures
from hepta.hia_agent_assembly import assemble_program,render_assembly
HERE=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
class UnifiedSourceTests(unittest.TestCase):
    def test_two_native_sources(self):
        for name,gen,identity in [("arm64_unified_pure.hepta",document,"9bb037b88ccfba45771e02d06c7db5673276eeb12113d525d3b4e0b897a334e0"),("arm64_unified_packet.hepta",packet_document,"f9b1955940abbf6c6d49104cf4e26e835d11cfce77f21c4770532489d1187403")]:
            raw=(HERE/name).read_bytes();self.assertEqual(render_assembly(gen()).encode(),raw);self.assertEqual(assemble_program(raw).sha256,identity)
    def test_native_packet_oracles(self):
        rows=[]
        for f in fixtures():
            p,b=admit(f['document']);m,n,k,r=struct.unpack_from('<4Q',b);self.assertEqual(m,int.from_bytes(b'HCFG6405','little'));self.assertEqual((k,r),(5,0));counts=[struct.unpack_from('<6Q',b,32+i*48) for i in range(n)];self.assertEqual([row[2] for row in counts],[9]*n);rows.append((f['name'],p.sha256,sha(b),len(b)))
        self.assertEqual(rows,[("hia_unified_branch","fa0a6c0c96a25cb480db63c65c01085ba7c7b6bbf4d1fad267e3220f61367747","ad4fb10b52ea106048f3bd5fd223e085d102037434daffe56178158255c3f29e",3776),("hia_unified_loop","00c353c4ca807a574d62e2019dba37b623dcb90d9476d25dd44c3128853ac10d","fd271fd649e92bce2bee958e1b83db8f38aa9c2f5227f82e239cf46b66ce91ce",3728)])
    def test_prior_profiles_refuse_mixed_core(self):
        for i,old in enumerate(('hia_arm64_authored_tuple_calls_20261224','hia_arm64_authored_stack_args_20261224')):
            spec=importlib.util.spec_from_file_location('prior'+str(i),HERE.parent/old/'profile.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
            for f in fixtures():
                with self.assertRaises((AssertionError,KeyError,ValueError)):m.admit(f['document'])
if __name__=='__main__':unittest.main(verbosity=2)
