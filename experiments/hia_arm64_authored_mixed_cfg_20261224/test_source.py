"""Mixed source identities and old profile refusal are independent of native proof."""
import importlib.util,unittest
from pathlib import Path
from author import document
from packet_author import document as source_document
from profile import admit,fixtures
from hepta.hia_agent_assembly import assemble_program,render_assembly
HERE=Path(__file__).resolve().parent
class MixedSourceTests(unittest.TestCase):
    def test_source(self):
        for name,gen,digest in [('arm64_mixed_cfg.hepta',document,'6ac9816f8c8abe174407951ed58d1d261ad470998eaef2d4152710574dec0a06'),('arm64_mixed_packet.hepta',source_document,'a9eb42d79e0eb1deaec0b2343430146d983cf1ead50335ee48607ff6f532a51c')]:
            raw=(HERE/name).read_bytes();self.assertEqual(raw,render_assembly(gen()).encode());self.assertEqual(assemble_program(raw).sha256,digest)
    def test_exact_fixtures(self):
        rows=[(admit(f['document'])[0].sha256,len(admit(f['document'])[1]),len(f['cases'])) for f in fixtures()];self.assertEqual(rows,[('fd05a744e32932436ba00f1fbc3af22096ae03c0f2f35b83f1f4441a43669d41',1312,180),('c628dd9035b64f6fb9b9dc05834b9a2d6c0ad9cfdfd24aa2e33a0bff99d4014b',1312,120)])
    def test_old_profile_refusals(self):
        p=HERE.parent/'hia_arm64_authored_pure_cfg_20261224/profile.py';spec=importlib.util.spec_from_file_location('old_cfg1_profile',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        for f in fixtures():
            with self.assertRaises((AssertionError,KeyError,ValueError)):m.admit(f['document'])
if __name__=='__main__':unittest.main(verbosity=2)
