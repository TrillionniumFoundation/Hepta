"""Exact new source, strict host typed contracts and unchanged old target gate."""
import copy,hashlib,unittest
from pathlib import Path
from author import document
from profile import admit,fixtures
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_module_interface import module_interface_profile
HERE=Path(__file__).resolve().parent
class ModularSourceTests(unittest.TestCase):
    def test_source(self):
        for role,identity in [('lowerer','1c9e677ac110d1307227044e2f5ed769b9107282932bd7fe4cf7b23179cc6fa8'),('container','cc47f7957d5d316e8315fbf0e2725e56499453a9174276be49c69ed7e08b64e2')]:
            raw=(HERE/('arm64_modular_'+role+'.hepta')).read_bytes();self.assertEqual(raw,render_assembly(document(role)).encode());self.assertEqual(assemble_program(raw).sha256,identity)
    def test_profiles(self):
        self.assertEqual(module_interface_profile()['targets'],['x86_64-unknown-linux-gnu'])
        rows=[(admit(f['workspace'])[0].sha256,len(admit(f['workspace'])[1])) for f in fixtures()]
        self.assertEqual(rows,[('ba68d6705611832cf2c0c4dddbd1c41ec6601983aad2bfc6fa4c94d3b8dc5145',864),('a9ac50968b2a7edc459deb9b66469992bd3777de597918b22f5889bbf2e47e10',864)])
    def test_typed_import_refusals(self):
        for kind in ('target','missing-import','wrong-module','wrong-type','wrong-return','extra-effect','duplicate-module','duplicate-symbol','undeclared-reverse-import','wrong-call-target'):
            w=copy.deepcopy(fixtures()[0]['workspace']);a,b=w['modules'];i=a['imports'][0]
            if kind=='target':w['target']='x86_64-unknown-linux-gnu'
            elif kind=='missing-import':a['imports']=[]
            elif kind=='wrong-module':i['module']='missing'
            elif kind=='wrong-type':i['params']=['u32','u64']
            elif kind=='wrong-return':i['results']=[]
            elif kind=='extra-effect':i['effects']=['read']
            elif kind=='duplicate-module':b['name']=a['name']
            elif kind=='duplicate-symbol':b['function']['name']=a['function']['name']
            elif kind=='undeclared-reverse-import':b['imports']=copy.deepcopy(a['imports'])
            else:a['function']['blocks'][0]['ops'][1]['attrs']['function']='wrong'
            with self.subTest(kind=kind),self.assertRaises(AssertionError):admit(w)
if __name__=='__main__':unittest.main(verbosity=2)
