"""Finite source-relation controls; no Rust/HIA/native product is executed."""
from pathlib import Path
import copy, hashlib, json, os, shutil, tempfile, unittest
from unittest import mock
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/"catalog-component-v2/source"
PRIOR=ROOT/"prior"

def module(path):
    raw=path.read_bytes()
    ns={"__name__":"tested_source_relation","__file__":str(path)}
    exec(compile(raw,str(path),"exec",dont_inherit=True),ns)
    return ns

class TypedCatalogSourceRelationControls(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix="hia-catalog-v3-control-")
        self.root=Path(self.tmp.name)/"source"
        shutil.copytree(SOURCE,self.root)
        self.m=module(self.root/"scripts/hia_native_typed_catalog_v3.py")
        self.registry=module(self.root/"scripts/hia_native_route_registry.py")
    def tearDown(self):self.tmp.cleanup()
    def check(self):return self.m["verify_current_validator"](self.root)
    def reject(self):
        with self.assertRaises((ValueError,OSError,KeyError)):self.check()
    def write(self,name,raw):
        path=self.root/name
        path.write_bytes(raw)
        path.chmod(0o644)

    def test_complete_inverse_equals_independently_fetched_prior_bodies(self):
        previous,observation=self.m["prior_sources"](self.root)
        self.assertEqual(set(previous),set(self.m["SOURCE_FILES"]))
        for name,raw in previous.items():self.assertEqual(raw,(PRIOR/name).read_bytes())
        self.assertFalse(observation["native_or_rust_executed"])

    def test_exact_current_tuple_selects_v3_without_qualification(self):
        actual=self.registry["verify_current_validator"](self.root)
        self.assertEqual(actual["source"],self.m["VALIDATOR"])
        self.assertTrue(actual["whole_prior_program_inverse_exact"])
        self.assertTrue(actual["whole_four_source_inverses_exact"])
        self.assertFalse(actual["tool_schemas_unchanged"])
        for name in self.m["FALSE_FLAGS"]:self.assertFalse(actual[name])

    def test_exact_nine_changed_lines_are_f57_constants(self):
        current,proof=self.m["derive_current_validator"](self.root)
        prior=(PRIOR/self.m["PRIOR_VALIDATOR"]).read_bytes()
        self.assertEqual(len(proof["catalog_constant_changes"]),9)
        inverse=current.decode()
        for row in reversed(proof["catalog_constant_changes"]):
            self.assertEqual(row["function"],"f57")
            self.assertEqual(inverse.count(row["new_line"]),1)
            inverse=inverse.replace(row["new_line"],row["old_line"],1)
        self.assertEqual(inverse.encode(),prior)
        self.assertEqual(sum(a!=b for a,b in zip(prior.splitlines(),current.splitlines())),9)

    def test_deployed_titled_contract_and_file_digests_have_distinct_domains(self):
        _,proof=self.m["derive_current_validator"](self.root)
        self.assertEqual(proof["titled_sorted_tool_contract_sha256"],{
            "prior":"7272bd1d18578f5b9dcdf1c0b9c3794e4c062af5ec4dac059181dbfdfaebef7a",
            "current":"8c4c4181708329cc28c43acdaa36807ae7992710dcfd3350bd3c5ac0f1cb6f00"})
        self.assertNotEqual(proof["catalog"]["sha256"],proof["titled_sorted_tool_contract_sha256"]["current"])

    def test_every_four_file_member_is_independently_required(self):
        for name in self.m["SOURCE_FILES"]:
            with self.subTest(name=name):
                path=self.root/name;original=path.read_bytes()
                self.write(name,original+b" ")
                self.reject()
                self.write(name,original)

    def test_mixed_prior_catalog_is_not_a_current_tuple(self):
        self.write(self.m["CATALOG"],(PRIOR/self.m["CATALOG"]).read_bytes())
        self.reject()

    def test_undeclared_workspace_format_is_a_refusal(self):
        path=self.root/self.m["CATALOG"];raw=path.read_bytes()
        self.assertEqual(raw.count(b'"typed-workspace-json.v3"'),1)
        self.write(self.m["CATALOG"],raw.replace(b'"typed-workspace-json.v3"',b'"typed-workspace-json.v5"'))
        self.reject()

    def test_stale_builder_is_a_refusal(self):
        self.write(self.m["BUILDER"],(PRIOR/self.m["BUILDER"]).read_bytes())
        self.reject()

    def test_old_native_cannot_be_relabelled_as_v3(self):
        self.write(self.m["VALIDATOR"],(PRIOR/self.m["PRIOR_VALIDATOR"]).read_bytes())
        self.reject()

    def test_composition_cannot_promote_native_or_production_qualification(self):
        name=self.m["COMPOSITION"];original=(self.root/name).read_bytes()
        for flag in ("native_executed","production_activated","new_workspace_semantics_qualified"):
            with self.subTest(flag=flag):
                proof=json.loads(original);proof[flag]=True
                self.write(name,self.m["encoded"](proof));self.reject()
        self.write(name,original)

    def test_complete_v2_source_and_proof_are_mandatory(self):
        for name in (self.m["PRIOR_VALIDATOR"],self.m["PRIOR_COMPOSITION"]):
            with self.subTest(name=name):
                original=(self.root/name).read_bytes()
                self.write(name,original+b"\n");self.reject();self.write(name,original)

    def test_relation_rebinding_is_a_refusal(self):
        name=self.m["RELATION"]
        value=json.loads((self.root/name).read_bytes())
        value["prior_source_commit"]="0"*40
        self.write(name,self.m["encoded"](value))
        self.reject()

    def test_duplicate_json_property_is_a_refusal(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):
            self.m["_parse"](b'{"source":1,"source":2}')

    def test_source_modes_are_checked(self):
        name=self.m["CATALOG"];path=self.root/name
        for mode in (0o600,0o755):
            with self.subTest(mode=mode):
                path.chmod(mode);self.reject()
        path.chmod(0o644)
        self.check()

    def test_symlink_and_hardlink_are_refusals(self):
        name=self.m["CATALOG"];path=self.root/name;raw=path.read_bytes()
        alternate=self.root.parent/"alternate.json";alternate.write_bytes(raw)
        path.unlink();path.symlink_to(alternate)
        self.reject()
        path.unlink();os.link(alternate,path)
        self.reject()
        path.unlink();path.write_bytes(raw);path.chmod(0o644)
        self.check()

    def test_same_bytes_inode_replacement_during_read_is_a_refusal(self):
        take=self.m["_take"];done=False
        def replace_after_read(root,name):
            nonlocal done
            result=take(root,name)
            if name==self.m["CATALOG"] and not done:
                done=True
                path=root/name;tmp=path.with_name("replacement.json")
                tmp.write_bytes(result[0]);tmp.chmod(0o644);os.replace(tmp,path)
            return result
        self.m["_take"]=replace_after_read
        self.reject()

    def test_previous_digest_only_derivation_remains_exact(self):
        raw,proof=self.registry["_derive_current_validator_v2"](PRIOR)
        self.assertEqual(raw,(PRIOR/self.m["PRIOR_VALIDATOR"]).read_bytes())
        self.assertEqual(self.registry["encoded"](proof),(PRIOR/self.m["PRIOR_COMPOSITION"]).read_bytes())
        self.assertTrue(proof["tool_schemas_unchanged"])

    def test_previous_digest_only_derivation_rejects_new_schema(self):
        read=self.registry["read"]
        def current_catalog(root,name):
            return (self.root/name).read_bytes() if name==self.m["CATALOG"] else read(root,name)
        self.registry["read"]=current_catalog
        with self.assertRaisesRegex(ValueError,"schema changed"):
            self.registry["_derive_current_validator_v2"](PRIOR)

    def test_registry_loads_exact_helper_without_import_cache(self):
        path=self.root/"scripts/hia_native_typed_catalog_v3.py"
        self.write("scripts/hia_native_typed_catalog_v3.py",path.read_bytes()+b"\n")
        with self.assertRaisesRegex(ValueError,"helper source differs"):
            self.registry["verify_current_validator"](self.root)

if __name__=="__main__":
    unittest.main(verbosity=2)
