"""Exercise both real HIA filters, including the original revision and API."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import verify_program
from hepta.hia_safe_core_elf import _ELF
from tools.build_hia_primitive_import import (
    ROOT, BOOT, IMPORT, PARSE, build, capture, compile_pair,
)
from tools.generate_hia_primitive_import import document, PATH
from tools.qualify_hia_selfhost import build_seed, compile_stage


def scalar(name):
    p = {"name": "x", "type": "u32"}
    return {"name":name, "params":[p], "returns":["u32"], "entry":"entry", "effects":[],
            "blocks":[{"id":"entry", "params":[p], "ops":[],
                       "term":{"op":"ret", "values":["x"]}}]}


def module(rev, *names):
    return {"schema":f"hepta.hia.program.v{rev}", "module":"primitive_example",
            "functions":[scalar(name) for name in names]}


def encode(obj):
    return json.dumps(obj, separators=(",",":")).encode()


class NativePrimitiveImport(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(prefix="hia-primitive-")
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)
        choice = os.environ.get("HEPTA_HIA_PRIMITIVE_IMPORT_TEST_COMPILER")
        if choice:
            compiler = Path(choice)
        else:
            seed,_ = build_seed(cls.root)
            compiler,_ = compile_stage(cls.root, "B1", seed, (BOOT/"selfhost.hepta").read_bytes(),
                                       image_format="seed-shared")
        cls.compiler = compiler
        entries, _ = compile_pair(cls.root, compiler, capture())
        for name, raw in entries.items():
            (cls.root/name).write_bytes(raw)
            (cls.root/name).chmod(0o500)

    def run_filter(self, name, data, ok=True, extra=()):
        p = subprocess.run([self.root/name, *extra], input=data, cwd=self.root,
                           env={"PATH":"", "LANG":"C"}, capture_output=True, timeout=15)
        self.assertFalse(p.stderr)
        if ok:
            self.assertEqual(p.returncode, 0)
            self.assertTrue(p.stdout)
        else:
            self.assertIn(p.returncode, (2,3) if not extra else (64,))
            self.assertEqual(p.stdout, b"")
        return p.stdout

    def checked(self, obj):
        core = verify_program(obj)
        target = copy.deepcopy(obj)
        if int(target["schema"].split(".v")[-1]) < 8:
            target["schema"] = "hepta.hia.program.v8"
        target.setdefault("exports", sorted(core.scalar_entrypoints))
        upgraded = verify_program(target)
        self.assertEqual(core.scalar_entrypoints, upgraded.scalar_entrypoints)
        result = self.run_filter(IMPORT, encode(obj))
        wanted, _ = compile_stage(self.root, "independent", self.compiler,
                                  render_assembly(upgraded).encode())
        self.assertEqual(result, wanted.read_bytes())
        symbols = _ELF(result, 1).symbols(".symtab")
        self.assertEqual({s["name"] for s in symbols if s["info"] == 18 and s["shndx"]}, core.scalar_entrypoints)
        return result

    def test_authoring(self):
        self.assertEqual(render_assembly(document()).encode(), PATH.read_bytes())

    def test_original_revisions_and_mixed_names(self):
        for rev in (1,3,4,5,6,7,8,9):
            with self.subTest(rev=rev):
                self.checked(module(rev,"z","z9","za","A","Z","a"))

    def test_order_and_subsets(self):
        doc = module(1,"hidden","z","a")
        doc["exports"] = ["z","a"]
        self.checked(doc)
        doc["exports"] = ["a"]
        self.checked(doc)
        for exports in ([],["a","a"],["missing"],["a",False]):
            self.run_filter(IMPORT, encode({**doc, "exports":exports}), False)

    def test_absent_api_and_non_scalar_helpers(self):
        reader = json.loads((ROOT/"examples/hia_safe_core/read_byte.core.hepta").read_bytes())
        self.run_filter(IMPORT, encode(reader), False)
        reader["functions"].append(scalar("public"))
        self.checked(reader)
        reader["exports"] = ["read_byte"]
        self.run_filter(IMPORT, encode(reader), False)

    def test_assembly(self):
        for rel in ("benchmarks/hia_upstream_factorial/floor_reference.hepta",
                    "examples/hia_bootstrap/components.hepta",
                    "tests/fixtures/hia_host_region/scalars.hepta"):
            raw = (ROOT/rel).read_bytes()
            parsed = self.run_filter(PARSE,raw)
            expected = assemble_program(raw.decode()).as_dict()
            self.assertEqual(json.loads(parsed), expected)
            self.assertEqual(self.run_filter(IMPORT,parsed), self.checked(expected))
        self.run_filter(PARSE,b"hi",False)
        self.run_filter(PARSE,b"X"*((1<<20)+1),False)

    def test_rejects_invalid_revision_and_shape(self):
        good = module(1,"a")
        for revision in (0,2,10):
            self.run_filter(IMPORT, encode(module(revision,"a")), False)
        for tag in ("hepta.hia.composite.v1","hepta.hia.program.v01","random"):
            self.run_filter(IMPORT,encode({**good, "schema":tag}),False)
        for name in ("selfhost_exec","selfhost_elf"):
            self.run_filter(IMPORT,encode({**good, "module":name}),False)
        wire = encode(good)
        for raw in (b"", wire[:-1], wire+b"{}", b'{"schema":"hepta.hia.program.v8",'+wire[1:],
                    encode({**good,"records":[]}), encode(module(8,"a","a")), b" "*((8<<20)+1)):
            self.run_filter(IMPORT,raw,False)
        self.run_filter(IMPORT,wire,False,["unexpected"])
        bad = module(6,"a")
        bad["functions"][0]["blocks"][0]["term"]["values"] = ["undefined"]
        self.run_filter(IMPORT,encode(bad),False)

    def test_no_implicit_feature_upgrades(self):
        for rel, previous in (("examples/hia_program/offset_copy_v5.hepta",4),
                              ("examples/hia_program/overlap_move_v3.hepta",1),
                              ("examples/hia_recursive_chain/core_v7.hepta",6)):
            doc = json.loads((ROOT/rel).read_bytes())
            self.checked(doc)
            doc["schema"] = f"hepta.hia.program.v{previous}"
            self.run_filter(IMPORT,encode(doc),False)
        loans = module(8,"a")
        loans["functions"][0]["return_loans"] = [None]
        self.checked(loans)
        loans["schema"] = "hepta.hia.program.v7"
        self.run_filter(IMPORT,encode(loans),False)

    def test_bad_cold_report_creates_no_build(self):
        temp = self.root/"not-admitted"
        cold = self.root/"bad-report.json"
        cold.write_text("{}")
        with self.assertRaises(ValueError):
            build(temp,self.compiler,cold)
        self.assertFalse(temp.exists())


if __name__ == "__main__":
    unittest.main()
