"""Whole predecessor and emitted-source controls for Worker publication domains."""
import ast
from hashlib import sha256
from pathlib import Path
import types
import unittest
from tools import generate_hia_worker_install_owner as current
from tools.qualify_hia_worker_install_publication_domain import original_author, ORIGINAL_AUTHOR_SHA256
from tools.generate_hia_artifact_publication import document
from hepta.hia_agent_assembly import render_assembly

ROOT=Path(__file__).resolve().parents[1]

class WorkerPublicationDomainSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=(ROOT/"tools/generate_hia_worker_install_owner.py").read_bytes()
        cls.original_raw=original_author(cls.raw)
        cls.old=types.ModuleType("_complete_original_worker_author")
        cls.old.__file__=str(ROOT/"tools/generate_hia_worker_install_owner.py")
        exec(compile(cls.original_raw,cls.old.__file__,"exec"),cls.old.__dict__)

    def test_complete_original_author_inverse(self):
        self.assertEqual(sha256(self.original_raw).hexdigest(),ORIGINAL_AUTHOR_SHA256)
        for mutation in (self.raw+b"\n",b"X"+self.raw[1:]):
            with self.assertRaises((ValueError,SyntaxError)):
                original_author(mutation)

    def test_complete_historical_profiles_and_current_generated_sources(self):
        from tools.hia_worker_protocols import protocol,canonical_module
        for version in ("01","02","03"):
            selected=protocol(version)
            for kind,stage in (("owner",False),("dag",True)):
                source=current.policy_source(stage=stage,protocol=version)
                name=selected.install_stem+"_"+kind
                actual=render_assembly(document(source,canonical_module(version,name))).encode()
                self.assertEqual((ROOT/"examples/hia_bootstrap"/(name+".hepta")).read_bytes(),actual)
                if version!="03":
                    self.assertEqual(source,self.old.policy_source(stage=stage,protocol=version))
                doc=document(source,canonical_module(version,name))
                self.assertLessEqual(max(len(b["params"])for f in doc["functions"]for b in f["blocks"]),16)

    def test_only_four_complete_policy_functions_change(self):
        before=current.raw_policies()
        after=current.worker_publication_domain(*before)
        changed=set()
        for first,second in zip(before,after):
            a={n.name:n for n in ast.parse(first).body}
            b={n.name:n for n in ast.parse(second).body}
            self.assertEqual(set(a),set(b))
            changed.update(name for name in a if ast.dump(a[name])!=ast.dump(b[name]))
        self.assertEqual(changed,{"worker_business","worker_register","worker_product","worker_path"})
        self.assertEqual(before,self.old.raw_policies())

if __name__=="__main__":unittest.main()
