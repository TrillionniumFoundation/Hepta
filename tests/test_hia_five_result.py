"""Self-hosted opt-in profile. Keep the public entry and ordinary limits pinned."""
from __future__ import annotations

import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest

from hepta.hia_agent_assembly import render_assembly, assemble_program
from hepta.hia_program import verify_program
from tools.build_hia_five_result import BOOT, ROOT, IMPORT, bootstrap, build, capture
from tools.generate_hia_five_result import document, PATH
from tools.hia_selfhost_bulk import Body
from tools.hia_selfhost_cases import HEADER
from tools.hia_selfhost_multi_results import _call, _scalar_program, _function, refusals
from tools.qualify_hia_selfhost import build_seed, compile_stage, invoke


def loan_program(mode):
    typ = mode+"buf"
    arg = "v0" if mode=="read" else "v1"
    b = Body()
    view = _call(b, ["u32"]*4+[typ], ["v0","v1"])
    i = b.const("usize",0)
    if mode=="mut":
        x = b.value("u8","buffer.load",["v0",i])
        b.effect("buffer.store",[view[-1],i,x])
    x = b.value("u8","buffer.load",[view[-1],i])
    b.effect("loan.end",[view[-1]])
    b.effect("buffer.store",["v1",i,x])
    total = view[0]
    for item in view[1:4]:
        total = b.value("u32","int.add.wrap",[total,item])
    helper = Body(2)
    values = [helper.const("u32",j) for j in (3,19,33,47)]
    values.append(helper.value(typ,"borrow."+mode,[arg]))
    return (HEADER + b.text() + "  ret(" + total + ")\nend\n" +
        "fn f1(v0:readbuf,v1:mutbuf) -> (u32,u32,u32,u32,"+typ+") effects(read,write,trap) "
        'entry(b0) return_loans([null,null,null,null,"'+arg+'"])\n'
        'block b0(v0:readbuf,v1:mutbuf)\n'+helper.text()+'  ret('+','.join(values)+')\nend\n')


def scalars(n):
    types = ["u64"]*n
    result = ",".join("v"+str(i) for i in reversed(range(n)))
    helper = _function("f1",types,types,"  ret("+result+")\n")
    return _scalar_program(types,types,helper)


class FiveResultTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(prefix="hia-five-")
        cls.addClassCleanup(tmp.cleanup)
        cls.work = Path(tmp.name)
        chosen = os.environ.get("HEPTA_HIA_FIVE_RESULT_TEST_COMPILER")
        if chosen:
            cls.ordinary = Path(chosen)
        else:
            seed,_ = build_seed(cls.work)
            cls.ordinary,_ = compile_stage(cls.work,"B1",seed,(BOOT/"selfhost.hepta").read_bytes(),
                                           image_format="seed-shared")
        data,final,cls.images = bootstrap(cls.work,cls.ordinary,capture())
        cls.image = cls.work/"W4.image.bin"
        assert cls.image.read_bytes()==final
        cls.exe = cls.work/IMPORT
        cls.exe.write_bytes(data)
        cls.exe.chmod(0o500)

    def run_program(self, source, payload, capacity, value, output, fill=0):
        assemble_program(source)
        code,_ = compile_stage(self.work,"program",self.image,source.encode(),workspace_fill=fill)
        r,raw = invoke(self.work, "run", code, payload, capacity=capacity, workspace_size=32)
        self.assertEqual(r["status"],"returned")
        self.assertEqual(r["abi_status"],0)
        self.assertEqual(r["core_u32"],value)
        self.assertIs(r["source_unchanged"],True)
        self.assertEqual(raw,output)

    def reject(self, source, compiler=None):
        result,_ = invoke(self.work, "refusal",compiler or self.image,source.encode())
        self.assertEqual(result["status"],"returned")
        self.assertEqual(result["abi_status"],0)
        self.assertEqual(result["core_u32"],2**32-1)

    def test_authorship_and_bootstrap(self):
        self.assertEqual(render_assembly(document()).encode(),PATH.read_bytes())
        self.assertEqual(len(set(self.images["W"+str(i)] for i in (2,3,4))),1)
        self.assertNotEqual(self.images["W1"],self.images["W2"])

    def test_private_width(self):
        for n in (4,5):
            src = scalars(n)
            self.reject(src,self.ordinary)
            v = [0,2**64-1,2**63,42,0xAB1234CD5678][:n]
            fmt = "<"+str(n)+"Q"
            self.run_program(src,struct.pack(fmt,*v),8*n,0,struct.pack(fmt,*v[::-1]),fill=165)
        self.reject(scalars(6))

    def test_final_slot_borrow(self):
        for mode in ("read","mut"):
            src = loan_program(mode)
            for value in (0,73,255):
                self.run_program(src,bytes([value]),1,102,bytes([value]),fill=value)
            arg = "v0" if mode=="read" else "v1"
            for bad in (("v1" if mode=="read" else "v0"),"v2",None):
                self.reject(src.replace(',"'+arg+'"]',','+('"'+bad+'"' if bad else 'null')+']'))
            self.reject(src.replace("v7:"+mode+"buf = call","v7:u32 = call"))

    def test_previous_refusals(self):
        for row in refusals():
            with self.subTest(case=row["id"]):
                if row["id"]=="four-scalar-results":
                    self.reject(row["source"],self.ordinary)
                    self.run_program(row["source"],b"A",1,5,b"\xa5")
                else:
                    self.reject(row["source"])

    def test_import_primitive(self):
        base = ROOT/"examples/hia_program"
        for name in ("partial_record","cooperative_task","stored_loan_record","generic_owned_enum"):
            raw = (base/(name+".hepta")).read_bytes()
            p = verify_program(raw)
            for src in (raw,p.canonical_bytes):
                run = subprocess.run([self.exe],input=src,cwd=self.work,capture_output=True,
                                     env={"PATH":"","LANG":"C"},timeout=20)
                self.assertFalse(run.stderr)
                if src==raw:
                    self.assertIn(run.returncode,(2,3))
                    self.assertFalse(run.stdout)
                else:
                    self.assertEqual(run.returncode,0)
                    doc = p.as_dict()
                    doc["schema"] = "hepta.hia.program.v8"
                    text = render_assembly(verify_program(doc)).encode()
                    expected,_ = compile_stage(self.work,"flat",self.image,text)
                    self.assertTrue(run.stdout.startswith(b"\x7fELF"))
                    self.assertEqual(expected.read_bytes(),run.stdout)

    def test_reject_empty_cold_report(self):
        bad = self.work/"bad.json"
        bad.write_bytes(b"{}")
        out = self.work/"missing"
        with self.assertRaises(ValueError):
            build(out,self.ordinary,bad)
        self.assertFalse(out.exists())
