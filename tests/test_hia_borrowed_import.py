"""Object identity, host integration and refusal checks for the explicit borrowed entry."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import verify_program
from hepta.hia_safe_core_elf import _ELF
from tools.build_hia_borrowed_import import BOOT, ROOT, IMPORT, build, capture, compile_importer
from tools.generate_hia_borrowed_import import PATH, document
from tools.qualify_hia_selfhost import build_seed, compile_stage

CASES = ROOT/"examples/hia_safe_core"
CALLER = ROOT/"tests/fixtures/hia_borrowed_import/consumer.c"


def example(name):
    return (CASES/(name+".core.hepta")).read_bytes()


def obj(types, result="i3"):
    params = [{"name":"i"+str(k),"type":t} for k,t in enumerate(types)]
    block = {"id":"entry", "params":params, "ops":[],
             "term":{"op":"ret", "values":[result]}}
    fn = {"name":"some_value","params":params,"returns":["u32"],"effects":[],
          "entry":"entry","blocks":[block]}
    return {"schema":"hepta.hia.program.v8","module":"mixed","functions":[fn]}


def expected_assembly(source):
    # Independent textual construction for just the two original fixtures.
    body = render_assembly(verify_program(source)).split("\n",1)[1]
    name = verify_program(source).as_dict()["functions"][0]["name"]
    prefix = """hia-asm.v1 hepta.hia.program.v9 selfhost_elf
fn hia_entry(src:readbuf,dst:mutbuf,frame:mutbuf) -> (u32) effects(read,write,trap) entry(check)
block check(src:readbuf,dst:mutbuf,frame:mutbuf)
  n:usize = buffer.len(frame)
"""
    if name == "read_byte":
        middle = """  width:usize = const() {"value":8}
  same:bool = compare.eq(n,width)
  branch same args(src,frame) refuse()
block args(b:readbuf,w:mutbuf)
  a0:usize = const() {"value":0}
  x0:u64 = buffer.load.u64.le(w,a0)
  y0:usize = int.cast(x0) {"mode":"checked"}
  jump go(b,y0)
block go(z:readbuf,p0:usize)
  result:u32 = call(z,p0) {"function":"read_byte"}
"""
    elif name == "update_byte":
        middle = """  width:usize = const() {"value":24}
  same:bool = compare.eq(n,width)
  branch same args(dst,frame) refuse()
block args(b:mutbuf,w:mutbuf)
  a0:usize = const() {"value":0}
  x0:u64 = buffer.load.u64.le(w,a0)
  y0:usize = int.cast(x0) {"mode":"checked"}
  a1:usize = const() {"value":8}
  x1:u64 = buffer.load.u64.le(w,a1)
  y1:u8 = int.cast(x1) {"mode":"checked"}
  a2:usize = const() {"value":16}
  x2:u64 = buffer.load.u64.le(w,a2)
  max2:u64 = const() {"value":1}
  y2:bool = compare.eq(x2,max2)
  ok2:bool = compare.le(x2,max2)
  branch ok2 go(b,y0,y1,y2) refuse()
block go(z:mutbuf,p0:usize,p1:u8,p2:bool)
  result:u32 = call(z,p0,p1,p2) {"function":"update_byte"}
"""
    else:
        raise ValueError(name)
    return prefix + middle + "  ret(result)\nblock refuse()\n  trap user\nend\n" + body


class BorrowedImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(prefix="hia-borrow-")
        cls.addClassCleanup(tmp.cleanup)
        cls.work = Path(tmp.name)
        chosen = os.environ.get("HEPTA_HIA_BORROWED_IMPORT_TEST_COMPILER")
        if chosen:
            cls.compiler = Path(chosen)
        else:
            seed,_ = build_seed(cls.work)
            cls.compiler,_ = compile_stage(cls.work,"B1",seed,(BOOT/"selfhost.hepta").read_bytes(),
                                           image_format="seed-shared")
        data,_ = compile_importer(cls.work,cls.compiler,capture())
        cls.entry = cls.work/IMPORT
        cls.entry.write_bytes(data)
        cls.entry.chmod(0o500)

    def emit(self, raw, *, ok=True):
        p = subprocess.run([self.entry], input=raw, capture_output=True, timeout=20,
                           cwd=self.work, env={"LANG":"C","PATH":""})
        self.assertFalse(p.stderr)
        if not ok:
            self.assertIn(p.returncode,(2,3))
            self.assertFalse(p.stdout)
            return
        self.assertEqual(p.returncode,0)
        elf = _ELF(p.stdout,1)
        names = [s["name"] for s in elf.symbols(".symtab") if s["name"]]
        self.assertEqual(names,["f0"])
        self.assertFalse(any(s["type"] in (4,9) and s["size"] for s in elf.sections))
        return p.stdout

    def test_source(self):
        self.assertEqual(render_assembly(document()).encode(),PATH.read_bytes())

    def test_independently_written_callers(self):
        for name in ("read_byte","guarded_update"):
            raw = example(name)
            text = expected_assembly(raw)
            self.assertFalse(assemble_program(text).scalar_entrypoints)
            expected,_ = compile_stage(self.work, name, self.compiler, text.encode())
            self.assertEqual(self.emit(raw),expected.read_bytes())

    def test_native_consumer(self):
        mixed = obj(["readbuf","bool","u64","u32","u8","bool","usize"])
        objects = [example("read_byte"),example("guarded_update"),verify_program(mixed).canonical_bytes]
        libs = []
        for index, raw in enumerate(objects):
            data = self.emit(raw)
            base = self.work/("sample"+str(index))
            path = base.with_suffix(".o")
            path.write_bytes(data)
            lib = base.with_suffix(".so")
            subprocess.run(["ld","-shared","--no-undefined","-z","noexecstack","-z","now","-z","relro",
                            path,"-o",lib],check=True,timeout=20)
            code = _ELF(data,1).section(".text")["data"]
            self.assertEqual(lib.read_bytes().count(code),1)
            libs.append(lib)
        exe = self.work/"consumer"
        subprocess.run(["cc","-std=c11","-O2","-Wall","-Wextra","-Werror",
                        "-Wl,-z,now,-z,relro,-z,noexecstack",CALLER,"-ldl","-o",exe],
                       check=True,timeout=20)
        observed = subprocess.run([exe,*libs],capture_output=True,check=True,timeout=20,
                                  cwd=self.work,env={"LANG":"C","PATH":""})
        self.assertEqual(observed.stdout,b"normal=131333 trapped_unchanged=14\n")

    def test_types_and_declared_revision(self):
        for t in ("readbuf","mutbuf"):
            for size in range(1,7):
                p = obj([t]+["u32"]*size, result="i1")
                self.emit(verify_program(p).canonical_bytes)
        noargs = obj(["readbuf"],result="answer")
        noargs["functions"][0]["blocks"][0]["ops"] = [
            dict(op="const",args=[],out=[dict(name="answer",type="u32")],attrs={"value":17})]
        self.emit(verify_program(noargs).canonical_bytes)
        read = json.loads(example("read_byte"))
        block = read["functions"][0]["blocks"][0]
        block["ops"][0]["op"] = "buffer.load.u64.le"
        block["ops"][0]["out"][0]["type"] = "u64"
        self.emit(json.dumps(read).encode(),ok=False)
        read["schema"] = "hepta.hia.program.v9"
        self.emit(verify_program(read).canonical_bytes)

    def test_refuses_implicit_permissions_and_malformed_inputs(self):
        read = json.loads(example("read_byte"))
        fn = read["functions"][0]
        for patch in ({"functions":[]},{"functions":[fn,fn]},{"module":"selfhost_exec"},
                      {"module":"selfhost_elf"},{"module":"bad name"},{"module":None},
                      {"exports":["read_byte"]},{"exports":[]},{"schema":"hepta.hia.program.v7"},
                      {"functions":[{**fn, "return_loans":[None]}]},
                      {"functions":[{**fn, "name":"hia_entry"}]}):
            self.emit(json.dumps({**read,**patch}).encode(),ok=False)
        for types in (["u32","u32"], ["readbuf","u32","mutbuf"], ["readbuf","u32","i32"],
                      ["readbuf"]+["u32"]*7):
            self.emit(json.dumps(obj(types,result="i1")).encode(),ok=False)
        for raw in (b"", b"{", b"{}", example("read_byte")[:-4],
                    example("guarded_update").replace(b'"mutbuf"',b'"readbuf"')):
            self.emit(raw,ok=False)

    def test_qualification_required(self):
        output = self.work/"invalid"
        cold = self.work/"cold.json"
        cold.write_text("{}")
        with self.assertRaises(ValueError):
            build(output,self.compiler,cold)
        self.assertFalse(output.exists())


if __name__=="__main__":
    unittest.main()
