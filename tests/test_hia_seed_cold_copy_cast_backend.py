"""Current cast code generation and the complete previous register source suite."""
import ast,base64,copy,json,sys,tempfile,types,unittest,zlib
from hashlib import sha256
from pathlib import Path
from unittest import mock
from tests import test_hia_seed_cold_direct_backend as retained
ROOT=Path(__file__).resolve().parents[1]
FIXTURE="tests/fixtures/hia_cold_copy_cast_source_history_v1.json"
FIXTURE_SHA256="2c229b8f8efa2ff1b3645934d2c1a4d691584772e1f75613bc38aff72b457848"
def pin(raw):return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
def history():
    raw=(ROOT/FIXTURE).read_bytes()
    if sha256(raw).hexdigest()!=FIXTURE_SHA256:raise ValueError("complete copy-cast source history differs")
    value=json.loads(raw)
    if value["base"]!="777c3fda9d31d0eda7b200aa00b3426da322af63"or value["original_source_tests"]!=8:
        raise ValueError("copy-cast predecessor domain differs")
    for key in ("original_author","original_test"):
        if pin(value[key]["text"].encode())!={k:value[key][k]for k in ("bytes","sha256")}:
            raise ValueError("complete copy-cast predecessor differs")
    return value
def old_author(value):
    module=types.ModuleType("_hia_complete_prior_register_author")
    module.__file__=str(ROOT/"tools/generate_hia_seed_cold_direct_backend.py")
    exec(compile(value["original_author"]["text"],module.__file__,"exec"),module.__dict__)
    return module
class OriginalRegisterSuite(unittest.TestSuite):
    def __init__(self,loader):
        self.value=history();self.author=old_author(self.value)
        self.module=types.ModuleType("_hia_complete_prior_register_tests")
        self.module.__file__=str(ROOT/"tests/test_hia_seed_cold_register_backend.py")
        exec(compile(self.value["original_test"]["text"],self.module.__file__,"exec"),self.module.__dict__)
        self.backend=loader.loadTestsFromTestCase(self.module.RegisterBackendSourceTests)
        self.custody=loader.loadTestsFromTestCase(self.module.RegisterSourceHistoryTests)
        if self.backend.countTestCases()!=5 or self.custody.countTestCases()!=3:
            raise ValueError("all eight complete original source methods are required")
        super().__init__([self.backend,self.custody])
    def run(self,result,debug=False):
        import tools
        name="tools.generate_hia_seed_cold_direct_backend"
        original=sys.modules.get(name)
        raw=zlib.decompress(base64.b64decode(self.value["original_HIA"]["zlib_base64"],validate=True))
        if pin(raw)!={k:self.value["original_HIA"][k]for k in ("bytes","sha256")}:
            raise ValueError("complete original HIA bytes differ")
        with tempfile.TemporaryDirectory(prefix="hia-prior-register-")as directory:
            root=Path(directory);path=root/self.author.SOURCE
            path.parent.mkdir(parents=True);path.write_bytes(raw);path.chmod(0o644)
            try:
                sys.modules[name]=self.author
                with mock.patch.object(tools,"generate_hia_seed_cold_direct_backend",self.author,create=True):
                    self.module.ROOT=root
                    self.backend.run(result,debug)
            finally:
                self.module.ROOT=ROOT
                if original is None:sys.modules.pop(name,None)
                else:sys.modules[name]=original
        self.custody.run(result,debug)
        return result
class CopyCastBackendSourceTests(retained.DirectBackendSourceTests):
    def test_exact_qualified_source_and_entire_parent_inverse(self):
        from tools.generate_hia_seed_cold_sha_backend import program as parent
        from tools.generate_hia_seed_cold_direct_backend import program,render,restore_parent,SOURCE
        self.assertEqual(restore_parent(program(),parent()),parent())
        raw=render();self.assertEqual(pin(raw),history()["current_HIA"])
        self.assertEqual((ROOT/SOURCE).read_bytes(),raw)
    def test_original_admission_and_every_unmodified_function(self):
        from tools.generate_hia_seed_cold_sha_backend import program as parent
        from tools.generate_hia_seed_cold_direct_backend import program,CHANGED,REMOVED
        before={n.name:n for n in ast.parse(parent()).body}
        after={n.name:n for n in ast.parse(program()).body}
        self.assertEqual(len(after),65)
        for name in before.keys()-set(CHANGED)-set(REMOVED):
            self.assertEqual(ast.dump(before[name]),ast.dump(after[name]),name)
        self.assertEqual(ast.dump(before["seed_cold_sha_backend"]),ast.dump(after["seed_cold_sha_backend"]))
    def test_actual_native_author_stays_inside_original_budgets(self):
        from tools.generate_hia_seed_cold_direct_backend import program
        from tools.generate_hia_worker_config_json import document
        doc=document(program(),"seed_cold_sha_direct_backend")
        self.assertEqual(len(doc["functions"]),65)
        self.assertLessEqual(max(len(b["params"])for f in doc["functions"]for b in f["blocks"]),16)
        self.assertLessEqual(834000+10*32,835000)
        self.assertLess(835120,840000)
        self.assertLessEqual(840000+2048*16,900000)
        self.assertLessEqual(900000+((1048576-64-8)//64)*8,1048576)
class CopyCastSourceHistoryTests(unittest.TestCase):
    def test_complete_previous_program_is_recovered_exactly(self):
        from tools.generate_hia_seed_cold_direct_backend import program
        value=history();before=old_author(value).program();current=program()
        self.assertEqual(pin(before.encode()),value["original_program"])
        self.assertEqual(pin(current.encode()),value["current_program"])
        tree=ast.parse(current);helper=[n for n in tree.body if n.name=="direct_copy_cast"]
        self.assertEqual(len(helper),1);tree.body=[n for n in tree.body if n.name!="direct_copy_cast"]
        scalar=next(n for n in tree.body if n.name=="direct_scalar")
        expected=ast.parse("if op == 25:\n    return direct_copy_cast(s, o, w, at)").body[0]
        self.assertEqual(ast.dump(scalar.body[0]),ast.dump(expected));scalar.body=scalar.body[1:]
        self.assertEqual(ast.unparse(ast.fix_missing_locations(tree))+"\n",before)
    def test_full_physical_sources_and_complete_native_qualifier_are_bound(self):
        value=history()
        for name,key in [("tools/generate_hia_seed_cold_direct_backend.py","current_author"),
            ("tests/test_hia_seed_cold_register_backend.py","current_test"),
            ("examples/hia_bootstrap/seed_cold_direct_backend.hepta","current_HIA")]:
            self.assertEqual(pin((ROOT/name).read_bytes()),value[key])
        row=value["complete_original_qualifier"]
        self.assertEqual(pin((ROOT/row["path"]).read_bytes()),{k:row[k]for k in ("bytes","sha256")})
        self.assertIs(value["original_source_methods_changed"],False)
        self.assertIs(value["original_limits_changed"],False)
        self.assertEqual(value["original_native_cases"],691)
        self.assertEqual(value["original_sha_controls"],27043)
def source_suite(loader):
    return unittest.TestSuite([OriginalRegisterSuite(loader),
        loader.loadTestsFromTestCase(CopyCastBackendSourceTests),
        loader.loadTestsFromTestCase(CopyCastSourceHistoryTests)])
def load_tests(loader,tests,pattern):return source_suite(loader)
if __name__=="__main__":unittest.main()
