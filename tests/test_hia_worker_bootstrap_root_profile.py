"""Explicit Worker-root and receipt source histories with complete original domains."""
from pathlib import Path
from hashlib import sha256
import io,json,sys,tempfile,types,unittest
ROOT=Path(__file__).resolve().parents[1]
HISTORY="tests/fixtures/hia_worker_bootstrap_root_profile_v1.json"
def pin(raw):
    return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
class WorkerBootstrapRootProfileSourceTests(unittest.TestCase):
    def history(self):
        return json.loads((ROOT/HISTORY).read_text())
    def test_all_changed_sources_have_complete_exact_preimages(self):
        history=self.history()
        self.assertEqual(history["predecessor_commit"],"777c3fda9d31d0eda7b200aa00b3426da322af63")
        for name,row in history["source_relations"].items():
            with self.subTest(source=name):
                original=row["before"]["text"].encode()
                self.assertEqual(pin(original),{key:row["before"][key]for key in ("bytes","sha256")})
                self.assertEqual(pin((ROOT/name).read_bytes()),row["after"])
    def test_original_complete_204_role_class_runs_all_three_methods(self):
        history=self.history()
        original=history["source_relations"]["tests/test_hia_release_owner.py"]["before"]["text"]
        module=types.ModuleType("_hia_retained_release_owner_204")
        module.__file__=str(ROOT/"tests/test_hia_release_owner.py")
        exec(compile(original,module.__file__,"exec"),module.__dict__)
        from tools import generate_hia_release_owner as owner
        self.assertEqual(pin(Path(owner.__file__).read_bytes()),history["unchanged_release_owner_author"])
        with tempfile.TemporaryDirectory(prefix="hia-original-204-")as folder:
            boot=Path(folder)
            for name,row in history["original_role_class_resources"].items():
                raw=bytes.fromhex(row["hex"])
                self.assertEqual(pin(raw),{key:row[key]for key in ("bytes","sha256")})
                (boot/name).write_bytes(raw)
            module.BOOT=boot
            suite=unittest.defaultTestLoader.loadTestsFromTestCase(module.NativeReleaseOwnerRoleSourceTests)
            stream=io.StringIO()
            result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
            self.assertEqual(result.testsRun,3,stream.getvalue())
            self.assertEqual(result.skipped,[],stream.getvalue())
            self.assertTrue(result.wasSuccessful(),stream.getvalue())
    def test_member_declaration_preserves_all_204_original_rows(self):
        from tools import generate_hia_worker_bootstrap_root_v1 as owner
        history=self.history()
        before=history["source_relations"][owner.MEMBER_TABLE]["before"]["text"].encode()
        after=(ROOT/owner.MEMBER_TABLE).read_bytes()
        self.assertEqual(owner.member_table(before),after)
        self.assertEqual(owner.member_table(after),after)
        self.assertEqual(after.splitlines()[0],b"members\t205")
        self.assertEqual(after.splitlines()[1:-1],before.splitlines()[1:])
        self.assertEqual(len(after.splitlines()),206)
        self.assertEqual(after.splitlines()[-1].split(b"\t",1)[0],owner.PRODUCT.encode())
    def test_all_generated_root_outputs_are_exact(self):
        from tools import generate_hia_worker_bootstrap_root_v1 as owner
        for name,expected in owner.outputs().items():
            with self.subTest(source=name):
                self.assertEqual((ROOT/name).read_bytes(),expected)
    def test_all_six_capsules_and_service_lease_select_only_current_protocol(self):
        from tools.generate_hia_worker_install_recipes import WorkerRecipe,capsule,roles
        from tools.generate_hia_worker_capsule_check import KINDS
        from tools.generate_hia_worker_install_service_slot_lease import service_slot_lease,ROLES
        from tools.generate_hia_worker_bootstrap_root_v1 import PRODUCT
        original="hia-agent-discovery-bootstrap-carrier"
        class Capture(WorkerRecipe):
            def __init__(self,protocol):
                super().__init__(protocol);self.actual_imports=[]
            def import_product(self,name):
                self.actual_imports.append(name)
                return super().import_product(name)
        for protocol in ("01","02","03"):
            for kind in KINDS:
                with self.subTest(protocol=protocol,kind=kind):
                    recipe=Capture(protocol);capsule(recipe,kind)
                    if original in roles(kind):
                        selected=PRODUCT if protocol=="03"else original
                        refused=original if protocol=="03"else PRODUCT
                        self.assertIn(selected,recipe.actual_imports)
                        self.assertNotIn(refused,recipe.actual_imports)
                    else:
                        self.assertNotIn(PRODUCT,recipe.actual_imports)
            with self.subTest(protocol=protocol,kind="service-slot-lease"):
                recipe=Capture(protocol);service_slot_lease(recipe)
                self.assertIn(original,ROLES)
                self.assertIn(PRODUCT if protocol=="03"else original,recipe.actual_imports)
                self.assertNotIn(original if protocol=="03"else PRODUCT,recipe.actual_imports)
    def test_service_config_successor_keeps_the_legacy_graph(self):
        from tools.generate_hia_native_controller_release import specifications
        from tools.generate_hia_job_control_v1_release import selected_specifications
        old=next(r for r in specifications()if r["name"]=="hia-mcp-service")
        new=next(r for r in selected_specifications()if r["original_name"]=="hia-mcp-service")
        self.assertEqual(old["parts"]["config"],"examples/hia_bootstrap/mcp_service_config.hepta")
        self.assertEqual(new["parts"]["config"],"examples/hia_bootstrap/mcp_service_operator_cwd_v1.hepta")
class WorkerInstallReceiptProfileSourceTests(unittest.TestCase):
    def test_complete_original_author_and_all_three_rendered_protocols(self):
        history=json.loads((ROOT/"tests/fixtures/hia_worker_install_receipt_profile_v1.json").read_text())
        modules={}
        for name in ("original","current"):
            raw=history["original_author"]["text"].encode()if name=="original"else (ROOT/"tools/generate_hia_worker_install_bind.py").read_bytes()
            self.assertEqual(pin(raw),{key:history[name+"_author"][key]for key in ("bytes","sha256")})
            module=types.ModuleType("_hia_receipt_"+name)
            module.__file__=str(ROOT/"tools/generate_hia_worker_install_bind.py")
            exec(compile(raw,module.__file__,"exec"),module.__dict__)
            modules[name]=module
        for protocol in ("01","02"):
            self.assertEqual(modules["original"].render(protocol),modules["current"].render(protocol))
        for name in modules:
            assembly=modules[name].render("03")[0].encode()
            self.assertEqual(pin(assembly),history[name+"_HIA"])
        self.assertEqual(pin((ROOT/"examples/hia_bootstrap/source_worker_install_bind.hepta").read_bytes()),history["current_HIA"])
def load_tests(loader, tests, pattern):
    from tools.hia_current_source_generation import worker_capsule_predecessor_suite
    from tests import test_hia_worker_capsule_roles as current
    return unittest.TestSuite([
        worker_capsule_predecessor_suite(loader, ROOT),
        loader.loadTestsFromModule(current),
    ])


if __name__=="__main__":
    unittest.main()
