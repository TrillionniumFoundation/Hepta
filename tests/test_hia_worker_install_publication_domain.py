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


class WorkerOrdinaryCompilerBudgetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.qualify_hia_worker_install_publication_domain import preceding_author
        cls.raw=(ROOT/"tools/generate_hia_worker_install_owner.py").read_bytes()
        cls.preceding_raw=preceding_author(cls.raw)
        cls.preceding=types.ModuleType("_complete_worker_publication_predecessor")
        cls.preceding.__file__=str(ROOT/"tools/generate_hia_worker_install_owner.py")
        exec(compile(cls.preceding_raw,cls.preceding.__file__,"exec"),cls.preceding.__dict__)

    def test_complete_predecessor_author_and_emissions(self):
        self.assertEqual(sha256(self.preceding_raw).hexdigest(),
                         "2f581d02a0e58fcc9f487b6fae9dc981e8abdb320299360c16375e072768b907")
        expected={False:"9a585c1b8412848421f27ad2d4c06e567ac422e1de0a0318c41571dc87e081e3",
                  True:"7e83874dc0216884bf1f8c988ee5e12b12e08c314a831272283b41fa45084f60"}
        for stage in (False,True):
            name="worker_install_dag" if stage else "worker_install_owner"
            before=self.preceding.policy_source(stage=stage)
            raw=render_assembly(document(before,name)).encode()
            self.assertEqual(sha256(raw).hexdigest(),expected[stage])
            if not stage:
                self.assertEqual(current.policy_source(stage=stage),before)

    def test_full_original_controls_are_preserved(self):
        raw=(ROOT/"tools/qualify_hia_worker_install_publication_domain.py").read_bytes()
        text=raw.decode();nodes=ast.parse(text).body
        node=next(n for n in nodes if isinstance(n,ast.FunctionDef)and n.name=="preceding_author")
        segment=ast.get_source_segment(text,node)+"\n\n\n"
        self.assertEqual(text.count(segment),1)
        call="    raw=preceding_author(raw)\n"
        self.assertEqual(text.count(call),1)
        inverse=text.replace(segment,"").replace(call,"").encode()
        self.assertEqual(sha256(inverse).hexdigest(),
                         "2f8da47b68adffd9a476915778c9cd7c3220e0d5360649aa5393ea13e4419063")
        test_text=(ROOT/"tests/test_hia_worker_install_publication_domain.py").read_text()
        added=next(n for n in ast.parse(test_text).body if isinstance(n,ast.ClassDef)
                   and n.name=="WorkerOrdinaryCompilerBudgetTests")
        addition="\n"+ast.get_source_segment(test_text,added)+"\n\n"
        self.assertEqual(test_text.count(addition),1)
        original_tests=test_text.replace(addition,"").encode()
        self.assertEqual(sha256(original_tests).hexdigest(),
                         "2843bfcfe4fc41a6d065ab8027faa0ac93d38f17e3af75d83464d3a849793dc1")

    def test_shared_scan_preserves_every_other_function(self):
        before=self.preceding.policy_source(stage=True)
        after=current.policy_source(stage=True)
        first={n.name:n for n in ast.parse(before).body}
        second={n.name:n for n in ast.parse(after).body}
        self.assertEqual(set(second)-set(first),{"worker_publication_row"})
        self.assertEqual(set(first)-set(second),set())
        changed={name for name in first if ast.dump(first[name])!=ast.dump(second[name])}
        self.assertEqual(changed,{"worker_path","worker_register","worker_product"})
        inverse=ast.parse(after)
        inverse.body=[first[n.name] if n.name in changed else n for n in inverse.body
                      if n.name!="worker_publication_row"]
        self.assertEqual(ast.dump(inverse),ast.dump(ast.parse(before)))

    def test_complete_modules_fit_unchanged_ordinary_b3_limits(self):
        from tools.hia_selfhost_limits import MAX_BLOCKS,MAX_FUNCTIONS,MAX_INSTRUCTIONS
        self.assertEqual((MAX_BLOCKS,MAX_FUNCTIONS,MAX_INSTRUCTIONS),(1536,128,8192))
        for stage in (False,True):
            source=current.policy_source(stage=stage)
            doc=document(source,"worker_install_dag" if stage else "worker_install_owner")
            self.assertLessEqual(len(doc["functions"]),MAX_FUNCTIONS)
            self.assertLessEqual(sum(len(f["blocks"])for f in doc["functions"]),MAX_BLOCKS)
            self.assertLessEqual(sum(len(b["ops"])for f in doc["functions"]for b in f["blocks"]),MAX_INSTRUCTIONS)

if __name__=="__main__":unittest.main()
