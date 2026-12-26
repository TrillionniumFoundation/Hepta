"""Fixed points, call-frame metering and rejection boundaries for large raw HIA."""
from __future__ import annotations

import os
from pathlib import Path
import re
import signal
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import render_assembly
from tools.build_hia_large import MODULE, ROOT, bootstrap, build, run_image
from tools.generate_hia_large import document
from tools.hia_selfhost_cases import HEADER
from tools.hia_selfhost_names import profile_source
from tools.qualify_hia_selfhost import build_seed, compile_stage, invoke


SIMPLE = HEADER + """  v3:u32 = const() {"value":7}
  ret(v3)
end
"""


def recursive(mutual=False):
    def helper(name,target):
        return """fn NAME(v0:u32) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:u32)
  v1:u32 = const() {"value":0}
  v2:bool = compare.eq(v0,v1)
  branch v2 b1(v0) b2(v0)
block b1(v3:u32)
  ret(v3)
block b2(v4:u32)
  v5:u32 = const() {"value":1}
  v6:u32 = int.sub.wrap(v4,v5)
  v7:u32 = call(v6) {"function":"TARGET"}
  v8:u32 = int.add.wrap(v4,v7)
  ret(v8)
end
""".replace("NAME",name).replace("TARGET",target)
    main = HEADER + """  v3:usize = buffer.len(v0)
  v4:u32 = int.cast(v3) {"mode":"wrap"}
  v5:u32 = call(v4) {"function":"f1"}
  ret(v5)
end
"""
    return main + (helper("f1","f2")+helper("f2","f1") if mutual else helper("f1","f1"))


def functions(total):
    def helper(i):
        return ("fn f%d(v0:u32) -> (u32) effects(read,write,trap) entry(b0)\n"
                "block b0(v0:u32)\n  ret(v0)\nend\n")%i
    return SIMPLE+"".join(helper(i) for i in range(1,total))


def chain(total):
    out = [SIMPLE]
    left = total-1
    i = 0
    while left:
        count = min(left,256)
        left -= count
        i += 1
        out.append("fn f%d(v0:u32) -> (u32) effects(read,write,trap) entry(b0)\n"%i)
        for j in range(count):
            out.append("block b%d(v%d:u32)\n"%(j,j))
            if j==count-1:
                out.append("  ret(v%d)\n"%j)
            else:
                out.append("  jump b%d(v%d)\n"%(j+1,j))
        out.append("end\n")
    return "".join(out)


def operations(total):
    out = [SIMPLE]
    left = total-1
    i = 0
    while left:
        n = min(left,1024)
        left -= n
        i += 1
        out.append("fn f%d(v0:u32) -> (u32) effects(read,write,trap) entry(b0)\nblock b0(v0:u32)\n"%i)
        for j in range(1,n+1):
            out.append("  v%d:u32 = int.add.wrap(v%d,v0)\n"%(j,j-1))
        out.append("  ret(v%d)\nend\n"%n)
    return "".join(out)


class LargeAssemblyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory(prefix="hia-large-")
        cls.addClassCleanup(tmp.cleanup)
        cls.work = Path(tmp.name)
        chosen = os.environ.get("HEPTA_HIA_LARGE_TEST_COMPILER")
        if chosen:
            cls.ordinary = Path(chosen)
        else:
            seed,_ = build_seed(cls.work)
            cls.ordinary,_ = compile_stage(cls.work,"B1",seed,
                (ROOT/"examples/hia_bootstrap/selfhost.hepta").read_bytes(),image_format="seed-shared")
        cls.source = (ROOT/MODULE).read_bytes()
        cls.exe,cls.flat,cls.steps = bootstrap(cls.work,cls.ordinary,cls.source)
        cls.compiler = cls.work/"G4.image.bin"

    def refuse(self, raw, image=None):
        result,_ = invoke(self.work,"reject",image or self.compiler,raw,workspace_fill=199)
        self.assertEqual((result["status"],result["core_u32"],result["output_unchanged"]),
                         ("returned",2**32-1,True))

    def test_authored_source_and_fixed_points(self):
        self.assertEqual(self.source,render_assembly(document()).encode())
        self.assertEqual(len(set(self.steps[k] for k in ("G2","G3","G4"))),1)
        self.assertEqual(self.compiler.read_bytes(),self.flat)
        self.assertEqual((self.work/"standalone.image.bin").read_bytes(),self.exe)

    def test_header_words_keep_low_values_and_output(self):
        from tools.generate_hia_large import HEADER_FIELDS
        # Exercise token restoration during label discovery, a wide payload
        # adjacent to two private words, and an early diagnostic.
        program = (HEADER + '  v3:u64 = const() {"value":18446744073709551615}\n'
                   '  v4:u32 = int.cast(v3) {"mode":"wrap"}\n  ret(v4)\nend\n').encode()
        for index, source in enumerate((program, recursive(True).encode(),
                                        program.replace(b"ret(v4)", b"ret(missing)"))):
            observed = []
            for fill in (0, 0xa5, 0xff):
                result, out = invoke(self.work, "state", self.compiler, source, workspace_fill=fill)
                self.assertEqual(result["status"], "returned")
                self.assertTrue(result["source_unchanged"])
                header = result["workspace_header"]
                slots = {k:header[str(k)] for k in HEADER_FIELDS if str(k) in header}
                self.assertEqual(set(slots), set(HEADER_FIELDS)-{120})
                self.assertTrue(all(v < 1 << 32 for v in slots.values()))
                if index == 2:
                    self.assertEqual(result["core_u32"], 2**32-1)
                    self.assertTrue(result["output_unchanged"])
                else:
                    self.assertLess(result["core_u32"], 1 << 20)
                observed.append((slots, result["core_u32"], out))
            self.assertEqual(observed[1:], observed[:1]*2)

    def test_header_specialization_is_local(self):
        from tools.generate_hia_large import direct_header, HEADER_FIELDS
        # A new header use cannot silently enter the existing optimization.
        with patch.dict(HEADER_FIELDS, {16:(1,1)}, clear=True):
            with self.assertRaisesRegex(ValueError, "header field"):
                direct_header("if n < 1048576:\n        fill_range(w, 0, 256, 0)")
        with self.assertRaisesRegex(ValueError, "initialization"):
            direct_header("")

    def test_stack_budget_self_and_mutual(self):
        # The cost immediate is immediately after push rbp, mov rbp,rsp, sub edx.
        # Compute the last allowed input length using the actual two frame sizes.
        for mutual in (False,True):
            with self.subTest(mutual=mutual):
                raw = recursive(mutual).encode()
                self.refuse(raw,self.ordinary)
                code,_ = compile_stage(self.work,"recursive",self.compiler,raw,workspace_fill=0x5a)
                text = code.read_bytes()
                starts = list(re.finditer(rb"\x55\x48\x89\xe5\x81\xea(.{4})\x73\x02\x0f\x0b",text,re.S))
                costs = [int.from_bytes(m.group(1),"little") for m in starts]
                self.assertEqual(len(costs),3 if mutual else 2)
                self.assertEqual(len(set(costs[1:])),1)
                self.assertTrue(all(640<=x<=33500 and x%16==0 for x in costs))
                max_n = (4194304-costs[0])//costs[1]-1
                self.assertGreater(max_n,1000)
                for n in (0,1,3,42,127,max_n):
                    result,_ = invoke(self.work,"rec",code,b"a"*n,capacity=1,workspace_size=16)
                    self.assertEqual((result["status"],result["core_u32"],result["source_unchanged"]),
                                     ("returned",n*(n+1)//2,True))
                failed,_ = invoke(self.work,"stop",code,b"a"*(max_n+1),capacity=1,workspace_size=16)
                self.assertEqual((failed["status"],failed.get("returncode")),("child_failed",-signal.SIGILL))

    def test_resource_and_signature_rejections(self):
        raw = recursive().encode()
        for source in (
            profile_source(raw,"selfhost_elf"),
            raw.replace(b'"function":"f1"',b'"function":"absent"'),
            raw.replace(b"call(v6)",b"call(v2)"),
            raw.replace(b"ret(v8)",b"ret(v9)"),
            raw.replace(b"effects(read,write,trap)",b"effects(write,trap)",1),
            raw.replace(b"call(v4)",b"call(v4,v4)"),
            SIMPLE.replace("v3:u32", "v2:u32").encode(),
            (HEADER+'  v3:u32 = call(v1,v1) {"function":"f1"}\n  ret(v3)\nend\n'
             'fn f1(v0:mutbuf,v1:mutbuf) -> (u32) effects(read,write,trap) entry(b0)\n'
             'block b0(v0:mutbuf,v1:mutbuf)\n  v2:u32 = const() {"value":1}\n  ret(v2)\nend\n').encode(),
        ):
            with self.subTest(length=len(source)):
                self.refuse(source)

    def test_capacity_with_dirty_workspace(self):
        for gen,limit in ((functions,192),(chain,2432),(operations,10240)):
            with self.subTest(generator=gen.__name__):
                raw = gen(limit).encode()
                clean,_ = compile_stage(self.work,"clean",self.compiler,raw)
                dirty,_ = compile_stage(self.work,"dirty",self.compiler,raw,workspace_fill=255)
                self.assertEqual(clean.read_bytes(),dirty.read_bytes())
                self.refuse(gen(limit+1).encode())

    def test_failure_preserves_owner_status_and_counts(self):
        receipt = dict(status="QUALIFICATION_FAILED", cleanup={"complete": False},
                       returncode=3, stderr_hex="64696167", runtime_path="")
        with patch("tools.build_hia_large.execute", return_value=(receipt, b"out")):
            with self.assertRaises(ValueError) as raised:
                run_image(self.work, "example", None, b"source")
        reason = str(raised.exception)
        for item in ('"status": "QUALIFICATION_FAILED"', '"cleanup": false',
                     '"returncode": 3', '"output_bytes": 3', '"stderr_bytes": 4'):
            self.assertIn(item, reason)
        self.assertNotIn(receipt["stderr_hex"], reason)

    def test_all_six_direct(self):
        for name in ("agent_response_schema","agent_schema","agent_verify_response_schema",
                     "mcp_input_diagnostic","mcp_sdk_request","mcp_service_setup"):
            with self.subTest(name=name):
                raw = (ROOT/"examples/hia_bootstrap"/(name+".hepta")).read_bytes()
                code,_ = compile_stage(self.work,"direct",self.compiler,raw,workspace_fill=173)
                observed = run_image(self.work,name,self.work/"standalone.image.bin",raw)
                self.assertEqual(observed,code.read_bytes())
                self.assertGreater(len(observed),300000)

    def test_cold_source_required(self):
        report = self.work/"empty.json"
        report.write_text("{}")
        with self.assertRaises((ValueError,KeyError)):
            build(self.work/"invalid",self.ordinary,report)


if __name__=="__main__":
    unittest.main()
