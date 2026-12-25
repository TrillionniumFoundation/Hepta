"""Static resource and named route shape checks (native qualification is separate)."""
import ast, hashlib, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PINS = {'hepta/hia_original_author_root_tape.hepta': 'e327678a36e6a8bf92a974714b971d0e5feb974b9f6d352771d735edf4fe11dd', 'hepta/hia_original_author_span_tape.hepta': '2d2f04c3da2a39767a1c2d060e78193cc82284c03618e2b1dd54a7236438f737', 'hepta/hia_original_author_module_tape.hepta': 'd8222d7af2f00620441a0e275db21acd5fc2b5d41a0fbcc2df1807565652f7d1'}
class TestOriginalNativeNeutralTapeSource(unittest.TestCase):
    def test_exact_resource_source(self):
        for path,digest in PINS.items():
            self.assertEqual(hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),digest)
    def test_closed_explicit_pair_signatures(self):
        tree=ast.parse((ROOT/'hepta/hia_original_author_flat_final_native.py').read_text())
        funcs={f.name:f for f in tree.body if isinstance(f,ast.FunctionDef)}
        prefix='document_original_flat_author_final_v2_graph_native'
        old=funcs[prefix]
        common=[x.arg for x in old.args.kwonlyargs]
        for suffix,pairs in (('_root_tape',('root_tape',)),('_span_tape',('span_tape',)),('_span_module_tape',('span_tape','module_tape'))):
            f=funcs[prefix+suffix]
            expected=common+[p+x for p in pairs for x in ('_manifest','_manifest_sha256')]
            self.assertEqual([x.arg for x in f.args.kwonlyargs],expected)
            self.assertTrue(all(x is None for x in f.args.kw_defaults))
            self.assertEqual(len(expected),1+2*(26+len(pairs)))
    def test_registration_exact(self):
        import tomllib
        data=tomllib.loads((ROOT/'pyproject.toml').read_text())['tool']['setuptools']['package-data']['hepta']
        self.assertEqual(len(data),45)
        self.assertEqual(data[-3:],[p.split('/',1)[1] for p in PINS])
        manifest=(ROOT/'MANIFEST.in').read_text().splitlines()
        for path in PINS:
            self.assertEqual(manifest.count('include '+path),1)

if __name__=='__main__':unittest.main()
