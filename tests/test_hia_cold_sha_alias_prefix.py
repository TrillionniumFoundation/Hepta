"""Source/VM/oracle controls. No historical native qualification is inherited."""
from hashlib import sha256
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_cold_sha_alias as retained
from tools import generate_hia_cold_sha_alias_prefix as prefix

ROOT = Path(__file__).resolve().parents[1]
REGS = ("rax","rcx","rdx","rbx","rsp","rbp","rsi","rdi","r8","r9","r10","r11","r12","r13","r14","r15")


def packet(rows, labels=5):
    return struct.pack("<4Q", int.from_bytes(b"HIASAP01","little"),len(rows),labels,0)+b"".join(struct.pack("<3Q",*r)for r in rows)


def assembly(rows):
    text=[".intel_syntax noprefix",".text"]
    for op,a,b in rows:
        if op==0:text.append(".L%d:"%a)
        elif 1<=op<=4:text.append({1:"test",2:"mov",3:"add",4:"cmp"}[op]+" "+REGS[a]+","+REGS[b])
        elif op==5:text.append({2:"jc",4:"jz",6:"jbe"}[a]+" .L%d"%b)
        elif op==6:text.append("jmp .L%d"%a)
        elif op==7:text.extend((".byte 0xe9",".globl hole%d"%a,"hole%d:"%a,".long 0"))
        else:raise ValueError("not an independent oracle instruction")
    return ("\n".join(text)+"\n").encode()


def oracle(raw):
    with tempfile.TemporaryDirectory(prefix="hia-prefix-oracle-") as name:
        root=Path(name);source=root/"oracle.S";obj=root/"oracle.o";flat=root/"oracle.bin"
        source.write_bytes(raw)
        subprocess.run(["/usr/bin/as","--64",str(source),"-o",str(obj)],check=True,capture_output=True,timeout=30)
        subprocess.run(["/usr/bin/objcopy","-O","binary","--only-section=.text",str(obj),str(flat)],check=True,capture_output=True,timeout=30)
        lines=subprocess.check_output(["/usr/bin/nm","-n",str(obj)],text=True,timeout=30).splitlines()
        symbols={p[-1]:int(p[0],16)for line in lines if len(p:=line.split())==3}
        return flat.read_bytes(),symbols


class ColdShaAliasPrefixSourceTests(unittest.TestCase):
    def invoke(self,rows=prefix.RECORDS,labels=5,capacity=536,payload=None):
        return prefix.invoke(packet(rows,labels) if payload is None else payload,capacity)

    def check_code(self,rows,labels):
        result,output=self.invoke(rows,labels)
        self.assertLess(result,prefix.NO_SPACE)
        size,old,fast=struct.unpack_from("<3Q",output)
        self.assertEqual(result,24+size)
        self.assertEqual(output[result:],b"\xa5"*(len(output)-result))
        expected,symbols=oracle(assembly(rows))
        self.assertEqual(output[24:result],expected)
        self.assertEqual((old,fast),(symbols["hole0"],symbols["hole1"]))
        return output[24:result]

    def test_actual_hia_original_prefix_and_old_packer_are_exact(self):
        doc=prefix.document()
        self.assertEqual((ROOT/prefix.SOURCE).read_bytes(),render_assembly(doc).encode())
        self.assertLessEqual(len(doc["functions"]),128)
        self.assertLessEqual(sum(len(f["blocks"])for f in doc["functions"]),1536)
        self.assertLessEqual(sum(len(b["ops"])for f in doc["functions"]for b in f["blocks"]),8192)
        source=(ROOT/"examples/hia_bootstrap/hia_cold_sha_alias.S").read_bytes()
        self.assertEqual(sha256(source).hexdigest(),"887a76283a9785065f486c26c0ef99a9faf578639f3ed4a1805dd8d47fbcfd65")
        expected,symbols=oracle(source);code,old,fast=prefix.template()
        self.assertEqual(code,expected)
        self.assertEqual((len(code),old,fast),(89,80,85))
        self.assertEqual((old,fast),(symbols["hia_cold_sha_alias_old_hole"],symbols["hia_cold_sha_alias_fast_hole"]))
        self.assertEqual(sha256(code).hexdigest(),"f8854771debc2f88f8d51d1cdf3b55b2766fc5094531547169b2dd267b969f0b")
        raw=render_assembly(retained.document(retained.packer_source(),"cold_sha256_alias_packer")).encode()
        self.assertEqual(raw,(ROOT/"examples/hia_bootstrap/cold_sha256_alias_packer.hepta").read_bytes())
        self.assertEqual(sha256(raw).hexdigest(),"71e4d062e30c03d436ed1b7651652331b3dc5030929d02c69caeb485623274f7")

    def test_all_1024_instruction_register_encodings(self):
        cases=[(op,a,b)for op in (1,2,3,4)for a in range(16)for b in range(16)]
        seen=0
        for start in range(0,len(cases),56):
            rows=cases[start:start+56]
            with self.subTest(first=start):self.check_code([(0,0,0),*rows,(7,0,0),(7,1,0)],1)
            seen+=len(rows)
        self.assertEqual(seen,1024)

    def test_short_branch_extremes_and_changed_labels(self):
        for condition in (2,4,6):
            rows=[(0,0,0),(5,condition,1)]+[(1,6,6)]*41+[(6,1,0),(6,1,0),(0,1,0),(7,0,0),(7,1,0)]
            self.assertEqual(self.check_code(rows,2)[:2],bytes((112+condition,127)))
            rows=[(0,0,0)]+[(1,6,6)]*42+[(5,condition,0),(7,0,0),(7,1,0)]
            self.assertEqual(self.check_code(rows,1)[126:128],bytes((112+condition,128)))
        rows=list(prefix.RECORDS);rows[2]=(5,4,prefix.FAST)
        self.assertNotEqual(self.check_code(rows,5),prefix.template()[0])
        rows=[(0,0,0),(6,1,0)]+[(1,6,6)]*41+[(6,1,0),(6,1,0),(0,1,0),(7,0,0),(7,1,0)]
        self.assertEqual(self.check_code(rows,2)[:2],b"\xeb\x7f")

    def test_branch_overflow_is_rejected_before_output(self):
        forward=[(0,0,0),(5,4,1)]+[(1,6,6)]*42+[(6,1,0),(0,1,0),(7,0,0),(7,1,0)]
        backward=[(0,0,0)]+[(1,6,6)]*41+[(6,1,0),(6,1,0),(5,4,0),(0,1,0),(7,0,0),(7,1,0)]
        for rows in (forward,backward):
            status,output=self.invoke(rows,2)
            self.assertEqual(status,prefix.INVALID)
            self.assertEqual(output,b"\xa5"*len(output))

    def test_bad_frames_operands_labels_roles_and_short_outputs_are_atomic(self):
        whole=packet(prefix.RECORDS)
        values=[whole[:n]for n in range(32)]+[whole[:-1],whole+b"x"]
        for at,value in ((0,0),(8,0),(8,65),(16,0),(16,9),(24,1)):
            raw=bytearray(whole);struct.pack_into("<Q",raw,at,value);values.append(bytes(raw))
        for index,row in ((1,(8,0,0)),(1,(1,16,0)),(1,(1,0,(1<<64)-1)),(2,(5,1,1)),
                          (2,(5,4,5)),(17,(6,1,1)),(35,(7,2,0)),(35,(7,0,1)),
                          (37,(7,0,0)),(36,(0,prefix.OLD,0)),(0,(0,0,1))):
            rows=list(prefix.RECORDS);rows[index]=row;values.append(packet(rows))
        values.extend((packet(prefix.RECORDS[1:]),packet(prefix.RECORDS[:-1])))
        for index,raw in enumerate(values):
            with self.subTest(malformed=index):
                status,output=self.invoke(payload=raw)
                self.assertEqual(status,prefix.INVALID)
                self.assertEqual(output,b"\xa5"*len(output))
        for capacity in (0,1,23,24,112):
            with self.subTest(capacity=capacity):
                status,output=self.invoke(capacity=capacity)
                self.assertEqual(status,prefix.NO_SPACE)
                self.assertEqual(output,b"\xa5"*capacity)

    def test_production_author_has_no_gnu_dependency_and_rejects_hia_drift(self):
        with patch.object(subprocess,"run",side_effect=AssertionError("GNU invoked")),patch.object(subprocess,"check_output",side_effect=AssertionError("GNU invoked")):
            self.assertEqual(retained.template(),prefix.template())
        with tempfile.TemporaryDirectory(prefix="hia-prefix-drift-") as name:
            root=Path(name);target=root/prefix.SOURCE;target.parent.mkdir(parents=True)
            target.write_bytes((ROOT/prefix.SOURCE).read_bytes()+b"\n")
            with patch.object(prefix,"_Machine",side_effect=AssertionError("unadmitted HIA executed")):
                with self.assertRaisesRegex(ValueError,"complete author"):
                    prefix.invoke(packet(prefix.RECORDS),root=root)


def native_controls(image_path, expected_sha256):
    """Run the new controls against one explicitly selected compiled image.

    The caller retains the actual receipt and applies the original native
    CPU/address-space/wall limits. No cold root is built or qualified here.
    """
    import ctypes
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    path = Path(image_path)
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("selected actual prefix compiler output differs")
    image = NativeHiaJsonImage(raw, expected_sha256)
    calls, groups = [], []
    guard = b"\xd3\x17\xa9\x4c" * 4

    def call(rows=prefix.RECORDS, labels=5, capacity=536, payload=None):
        payload = packet(rows, labels) if payload is None else payload
        source = ctypes.create_string_buffer(guard + payload + guard, len(payload) + 32)
        output = ctypes.create_string_buffer(guard + b"\xa5" * capacity + guard, capacity + 32)
        workspace = ctypes.create_string_buffer(guard + b"\x5a" * 32 + guard, 64)
        result = image._entry(ctypes.byref(source, 16), len(payload),
                              ctypes.byref(output, 16), capacity, ctypes.byref(workspace, 16), 32)
        if source.raw != guard + payload + guard or workspace.raw != guard + b"\x5a" * 32 + guard:
            raise AssertionError("actual native prefix modified source or unused workspace")
        if output.raw[:16] != guard or output.raw[-16:] != guard:
            raise AssertionError("actual native prefix crossed its output bounds")
        value = output.raw[16:-16]
        calls.append({"input_sha256": sha256(payload).hexdigest(), "input_bytes": len(payload),
                      "capacity": capacity, "status": result, "output_sha256": sha256(value).hexdigest()})
        return result, value

    case = ColdShaAliasPrefixSourceTests()
    case.invoke = call
    try:
        code = case.check_code(prefix.RECORDS, 5)
        original = (ROOT / "examples/hia_bootstrap/hia_cold_sha_alias.S").read_bytes()
        if sha256(original).hexdigest() != "887a76283a9785065f486c26c0ef99a9faf578639f3ed4a1805dd8d47fbcfd65":
            raise AssertionError("independent original assembly changed")
        if code != oracle(original)[0]:
            raise AssertionError("actual native prefix differs from complete original assembler oracle")
        groups.append("complete_original_prefix")
        for name in ("test_all_1024_instruction_register_encodings",
                     "test_short_branch_extremes_and_changed_labels",
                     "test_branch_overflow_is_rejected_before_output",
                     "test_bad_frames_operands_labels_roles_and_short_outputs_are_atomic"):
            getattr(case, name)()
            groups.append(name)
        if path.read_bytes() != raw:
            raise ValueError("selected native prefix image changed during execution")
    finally:
        image._mapping.close()
    return {"schema": "hepta.hia.cold-sha-prefix-component-controls.v1", "passed": True,
            "image_sha256": expected_sha256, "groups": groups, "calls": calls,
            "native_calls": len(calls), "instruction_register_cases": 1024,
            "original_SHA_alias_domains_reexecuted": False,
            "current_native_cold_qualification_granted": False,
            "whole_native_delivery_qualified": False}


if __name__=="__main__":
    unittest.main(verbosity=2)
