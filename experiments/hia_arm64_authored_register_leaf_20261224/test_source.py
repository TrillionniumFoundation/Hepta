"""Source and exact old fixture identities preserved, explicit bounded new plan."""
import hashlib,json,unittest
from pathlib import Path
from author import document
from profile import admit,fixtures
from hepta.hia_agent_assembly import assemble_program,render_assembly
from tools.qualify_hia_android_arm64_scalar import elf_function
HERE=Path(__file__).resolve().parent;sha=lambda b:hashlib.sha256(b).hexdigest()
class RegisterSourceTests(unittest.TestCase):
    def test_source(self):
        raw=(HERE/'arm64_register_leaf.hepta').read_bytes();self.assertEqual(raw,render_assembly(document()).encode());self.assertEqual(assemble_program(raw).sha256,'4cef23c34a870f873a1e867b51be860db23709432d3c75fb78bac076d039c627')
    def test_exact_original_canonical_and_native_stack_objects(self):
        prior=HERE.parent/'hia_arm64_host_scalar_codegen_20261224/evidence';m=json.loads((prior/'actual-44-calls.json').read_bytes());refs={r['name']:r for r in m['actual_rows']};self.assertEqual(len(refs),11)
        rows=fixtures();self.assertEqual(sum(len(f['cases']) for f in rows),868)
        for f in rows:
            name=f['name'];p,b=admit(f['document']);r=refs[name];self.assertEqual(sha(b),r['actual_packet_sha256']);obj=(prior/'actual-generated'/(name+'-android.o')).read_bytes();self.assertEqual(sha(obj),r['actual_objects'][0]['actual_object_sha256']);self.assertEqual(sha(elf_function(obj,name,r['actual_lowering_text_bytes'])),r['actual_lowering_text_sha256'])
if __name__=='__main__':unittest.main(verbosity=2)
