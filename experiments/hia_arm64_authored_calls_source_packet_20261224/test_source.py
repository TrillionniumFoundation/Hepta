"""Exact authored native multi-function packet source and independent ranked fixture bytes."""
import hashlib,struct,sys,unittest
from pathlib import Path
from author import document,ROOT,BASE
from hepta.hia_agent_assembly import render_assembly,assemble_program
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"hia_arm64_authored_combined_cfg_call_20261224"))
from fixture import admit,fixtures
class CallsSourcePacketTests(unittest.TestCase):
    def test_exact_native_HIA_author_source(self):
        raw=(HERE/"arm64_calls_packet.hepta").read_bytes()
        self.assertEqual(render_assembly(document()).encode(),raw)
        self.assertEqual(assemble_program(raw).sha256,"e671d0bd1c10f7e8399491ac1f86c163ef5792ee03045cedf85869aa1e1c3e75")
    def test_exact_prior_single_function_source_author_unchanged(self):
        self.assertEqual(hashlib.sha256(BASE.read_bytes()).hexdigest(),"506eb2da8800bc12e1e096ebaa0bdfbd5dc031cb456a706259478d119432f65a")
    def test_independent_exact_ranked_packet_oracles(self):
        rows=[]
        for f in fixtures():
            p,b=admit(f["document"]);_,nf,nb,_=struct.unpack_from("<4Q",b);ranks=[struct.unpack_from("<4Q",b,32+32*i)[3] for i in range(nf)]
            rows.append((f["name"],p.sha256,hashlib.sha256(b).hexdigest(),len(b),nf,nb,ranks))
        self.assertEqual(rows,[("hia_call_loop","fdce627acab48fc7377d3eca4816a8117453c499061ad994251db2d66c5f81fc","0860fdbff518c381101da1651a7a60888d156cdc625036952167cd32a0f3028d",2016,2,5,[1,0]),("hia_branch_nested","e30c0f22f4a2ccb73a1370c30f39d911f76cd503c402cece6681484c8c518515","4cd524fa12843fb42268ff7c5d8690e7b0ac4372cbe2d1fc2b6a62af30d48efc",2848,4,7,[3,2,0,1])])
if __name__=="__main__":unittest.main(verbosity=2)
