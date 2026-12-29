"""Native pair linker source/old scope and independent supplied-object negatives."""
import struct,unittest
from pathlib import Path
from author import document
from run_actual import EXPECTED,sha,frame
from validate import bind
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_module_interface import module_interface_profile
HERE=Path(__file__).resolve().parent
class LinkerSourceTests(unittest.TestCase):
    def test_source_identity(self):
        raw=(HERE/'arm64_modular_linker.hepta').read_bytes();self.assertEqual(raw,render_assembly(document()).encode());self.assertEqual(assemble_program(raw).sha256,'3f165b18659cb0d7393d2e5c9619e9ba33f381cfc399c5eb0f3ccda8ee77e1a9');self.assertEqual(module_interface_profile()['targets'],['x86_64-unknown-linux-gnu'])
    def test_original_objects(self):
        s=HERE.parent/'hia_arm64_authored_modular_pure_20261224/evidence/actual-generated';objects={n:(s/(n+'.o')).read_bytes() for n in EXPECTED};self.assertEqual({n:sha(v) for n,v in objects.items()},EXPECTED)
        for letter in 'ab':
            a,b=objects['hia_mod_'+letter+'_entry'],objects['hia_mod_'+letter+'_helper'];f=frame(a,b);self.assertEqual(struct.unpack_from('<4Q',f),(int.from_bytes(b'HIAL64R1','little'),len(a),len(b),0));self.assertEqual(f[32:32+len(a)],a);self.assertEqual(f[32+len(a):],b)
if __name__=='__main__':unittest.main(verbosity=2)
