"""Exact new source identities and unchanged old narrower signed admission."""
import importlib.util,unittest
from pathlib import Path
from author import document
from packet_author import document as source_document
from profile import admit,fixtures
from hepta.hia_agent_assembly import assemble_program,render_assembly
HERE=Path(__file__).resolve().parent
class BitsSourceTests(unittest.TestCase):
    def test_source(self):
        for name,gen,digest in [('arm64_bits_cfg.hepta',document,'1395eda77a749e7b51794905c42d93fa7bea82da567125b5598c63cffdf13e09'),('arm64_bits_packet.hepta',source_document,'f14c6a5b5155d95094fe938edb90a0dd94a7e5104f844548d524ff8d94c6dc4f')]:
            raw=(HERE/name).read_bytes();self.assertEqual(raw,render_assembly(gen()).encode());self.assertEqual(assemble_program(raw).sha256,digest)
    def test_exact_fixtures(self):
        rows=[(admit(f['document'])[0].sha256,len(admit(f['document'])[1]),len(f['cases'])) for f in fixtures()];self.assertEqual(rows,[('dab0bc022ad096c607b6d5c35cd9fe00f53449430930b0165fdbe154fbe763f8',992,108),('b8c4c39ee7d0961fdcad7681963a9e41ab532edc11117e674d844d677f38a177',672,63),('91b3fb69f4038494be0866ecd868a42d85eddcb6ad0d1f147454ced3348b168e',352,108),('126bdddcc6b758f42c11ab051ba88f6f34394b5d57597177f868216fb011e2f4',352,108),('49c24e4d48a953dc0e3f9843e08590078ba48703d319fb6476c754c5326a021e',672,63)])
    def test_old_profile_refusals(self):
        p=HERE.parent/'hia_arm64_authored_signed_cfg_20261224/profile.py';spec=importlib.util.spec_from_file_location('old_signed_cfg_profile',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
        for f in fixtures():
            with self.assertRaises((AssertionError,KeyError,ValueError)):m.admit(f['document'])
if __name__=='__main__':unittest.main(verbosity=2)
