"""Exact native source packet author reproducibility and independent original input identities."""
import hashlib,sys,unittest
from pathlib import Path
from author import document,ROOT
from hepta.hia_agent_assembly import render_assembly,assemble_program
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"hia_arm64_authored_pure_cfg_20261224"))
from profile import fixtures,admit
class SourcePacketAuthorTests(unittest.TestCase):
    def test_exact_native_HIA_author_source(self):
        source=(HERE/"arm64_cfg_packet.hepta").read_bytes();self.assertEqual(source,render_assembly(document()).encode());self.assertEqual(assemble_program(source).sha256,"d4f7a20ead946e414eb443f7a2a49c71818cb29ef4960652a95594fd01dc838c")
    def test_original_exact_JSON_and_packet_oracles(self):
        rows=[]
        for f in fixtures():
            core,p=admit(f["document"]);rows.append((f["name"],core.sha256,hashlib.sha256(p).hexdigest(),len(p)))
        self.assertEqual(rows,[("edge_swap","3574ec7fe1a83401126d73e726aeb0c8c10cfb9e43fb9987dd0d5c5b05510942","cd4980f6903198b83c44e07a818094a76446cf0ccddcea9bb77daf27af702ca0",1056),("hia_cfg_diamond","44e4e1aa68c68e61134f05466ea32f4875d5203ec349b633738d951a32b5a45f","593f096240da6a20954751369f7fea00975ab9ca63501d1562e5bb83b71f81bc",1056)])
    def test_original_decoder_and_scalar_packet_author_exact(self):
        self.assertEqual(hashlib.sha256((ROOT/"tools/generate_hia_arm64_scalar_packet.py").read_bytes()).hexdigest(),"dabffdaf36fccdc674d8bb5cffb414b6e05df45384c400da314307928262a677")
        self.assertEqual(hashlib.sha256((ROOT/"tools/generate_hia_json_decode.py").read_bytes()).hexdigest(),"81ef6bd943b81dcb8e8637fb344a1906e205d81f019b805de58b011b1ea90fe2")
if __name__=="__main__":unittest.main(verbosity=2)
