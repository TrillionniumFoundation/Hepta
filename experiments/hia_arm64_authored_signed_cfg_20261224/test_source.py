"""Source identity and signed-only admission distinct from old unsigned profile."""
import importlib.util,unittest
from pathlib import Path
from author import document
from packet_author import document as source_document
from profile import admit,fixtures
from hepta.hia_agent_assembly import assemble_program,render_assembly
HERE=Path(__file__).resolve().parent
class SignedSourceTests(unittest.TestCase):
    def test_source(self):
        for name,gen,digest in [('arm64_signed_cfg.hepta',document,'647a1a8811c43a4d776c3b7b9e1129a45051b1efab0ddee5af782fd356e44253'),('arm64_signed_packet.hepta',source_document,'a788a18adb4c21f37f5b105a2c13c9bb43de280f624407b0104b34f181f0de76')]:
            raw=(HERE/name).read_bytes();self.assertEqual(raw,render_assembly(gen()).encode());self.assertEqual(assemble_program(raw).sha256,digest)
    def test_exact_fixtures(self):
        rows=[(admit(f['document'])[0].sha256,len(admit(f['document'])[1]),len(f['cases'])) for f in fixtures()];self.assertEqual(rows,[('aee9a7c822b37708684983d6b797c60dac92a5c3d2d57639b59f6d4deca1274e',1312,180),('93603f21f3a05a1c159ef1a83ac15bc1f50e2ce44314a5ac0db07849bc55487b',1312,120),('0ebb6c726b7c4e0ed5900abfa04ebcb67a5a4b4cbfce9a8f393126a04ae5bf48',352,48)])
    def test_old_profile_refusals(self):
        p=HERE.parent/'hia_arm64_authored_mixed_cfg_20261224/profile.py';spec=importlib.util.spec_from_file_location('old_mixed_cfg_profile',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        for f in fixtures():
            with self.assertRaises((AssertionError,KeyError,ValueError)):m.admit(f['document'])
if __name__=='__main__':unittest.main(verbosity=2)
