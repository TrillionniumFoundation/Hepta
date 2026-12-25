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


def scalar_block(width=32, *, high=False):
    # Every slot contributes. Consume all old values before reusing the
    # destination names in a permuted, concurrently assigned backedge.
    b = Body()
    if high:
        for i in range(264):
            b.const("u32",i)
    vals = [b.const("u32",i+1) for i in range(width)]
    labels = ["v"+str(b.next+i) for i in range(width)]
    formals = ",".join(v+":u32" for v in labels)
    a = Body(b.next+width)
    one = a.const("u32",1)
    again = a.value("bool","compare.eq",[labels[0],one])
    swap = list(reversed(labels))
    out = ["v"+str(a.next+i) for i in range(width)]
    dest = ",".join(v+":u32" for v in out)
    c = Body(a.next+width)
    total = out[0]
    for item in out[1:]:
        total = c.value("u32","int.add.wrap",[total,item])
    result = c.value("u32","int.add.wrap",[total,out[0]])
    return (HEADER+b.text()+"  jump b1("+",".join(vals)+")\nblock b1("+formals+")\n"+a.text()
            +"  branch "+again+" b1("+",".join(swap)+") b2("+",".join(labels)+")\n"
            +"block b2("+dest+")\n"+c.text()+"  ret("+result+")\nend\n")


def resource_block(width=32, *, conflict=False):
    # Carry one shared loan and a parent/child mutable loan through the
    # first branch. Both root and parent indices are above 15.
    num = width-3
    a = Body()
    scalars = [a.const("u32",n+1) for n in range(num)]
    offset = a.const("usize",0)
    incoming = a.value("u8","buffer.load",["v0",offset])
    test = a.value("bool","compare.eq",[incoming,a.const("u8",0)])
    view = a.value("mutbuf","borrow.mut",["v1"])
    yes = scalars+["v0","v1",view]
    no = scalars+["v0","v1",view]
    if conflict:
        no[-2:] = [view,"v1"]
    next_names = ["v"+str(a.next+i) for i in range(width)]
    params = ",".join(v+":"+t for v,t in zip(next_names,["u32"]*num+["readbuf","mutbuf","mutbuf"]))
    b = Body(a.next+width)
    src,parent,child = next_names[-3:]
    at = b.const("usize",0)
    byte = b.value("u8","buffer.load",[src,at])
    b.effect("buffer.store",[child,at,byte])
    b.effect("loan.end",[child])
    observed = b.value("u8","buffer.load",[parent,at])
    word = b.value("u32","int.cast",[observed],{"mode":"wrap"})
    return (HEADER+a.text()+"  branch "+test+" b1("+",".join(yes)+") b1("+",".join(no)+")\n"
            +"block b1("+params+")\n"+b.text()+"  ret("+word+")\nend\n")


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

    def test_block_width_and_parallel_assignment(self):
        for n in (16,17,25,31,32):
            for high in ((False,True) if n==32 else (False,)):
                src = scalar_block(n,high=high)
                if n>16:
                    self.reject(src,self.ordinary)
                self.run_program(src,b"X",1,n*(n+1)//2+n,b"\xa5",fill=207)
        self.reject(scalar_block(33))
        self.reject(scalar_block().replace("jump b1(", "jump b1(v3,",1))
        self.reject(scalar_block().replace("v66:u32", "v66:u8"))
        types = ["u32"]*17
        self.reject(_scalar_program(types,["u32"],_function("f1",types,["u32"],"  ret(v0)\n")))

    def test_last_loan_positions_and_conflicting_edges(self):
        for n in (17,19,25,32):
            src = resource_block(n)
            self.reject(resource_block(n,conflict=True))
            for byte in (0,73,255):
                self.run_program(src,bytes([byte]),1,byte,bytes([byte]),fill=byte)
        self.reject(resource_block(33))

    def test_wide_fixture_accepts_both_source_and_checked_candidate(self):
        from tools.hia_agent_block_projection import propose, verify_projection
        original = (ROOT/"tests/fixtures/hia_payload_bound/legacy_core.core.hepta").read_bytes()
        candidate = propose(original).canonical_bytes
        self.assertEqual(verify_projection(original,candidate)["max_before"],25)
        images = []
        for raw in (original,candidate):
            run = subprocess.run([self.exe],input=raw,cwd=self.work,capture_output=True,
                                 env={"PATH":"","LANG":"C"},timeout=20)
            self.assertEqual((run.returncode,run.stderr),(0,b""))
            self.assertTrue(run.stdout.startswith(b"\x7fELF"))
            doc = verify_program(raw).as_dict()
            doc["schema"] = "hepta.hia.program.v8"
            source = render_assembly(verify_program(doc)).encode()
            if raw is original:
                self.reject(source.decode("utf-8"),self.ordinary)
            expected,_ = compile_stage(self.work,"fixture",self.image,source)
            self.assertEqual(run.stdout,expected.read_bytes())
            images.append(run.stdout)
        self.assertLess(len(images[1]),len(images[0]))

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
