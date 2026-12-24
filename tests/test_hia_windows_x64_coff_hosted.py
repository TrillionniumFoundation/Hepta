"""Static controls for hosted Windows gate; synthetic rows never constitute native evidence."""
from pathlib import Path
import json
import platform
import struct
import tempfile
import unittest

from hepta.hia_windows_x64_scalar_validation import bind_windows_x64_scalar_object
from hepta.hia_windows_x64_scalar import emit_windows_x64_scalar_object
from tests.test_hia_windows_x64_scalar import fixture_cores
from tools.qualify_hia_windows_x64_coff_leaf import (
    EXPORTS, OBJECTS, bind_pe, expected_value, prepare, qualify, validate_output, verify_inputs,
)


def synthetic_pe(texts):
    # Independent closed synthetic PE export directory for parser controls only.
    data=bytearray(0x600)
    data[:2]=b"MZ"
    struct.pack_into("<I",data,0x3c,0x80)
    data[0x80:0x84]=b"PE\0\0"
    struct.pack_into("<HHIIIHH",data,0x84,0x8664,2,0,0,0,240,2)
    opt=0x98
    struct.pack_into("<H",data,opt,0x20b)
    struct.pack_into("<I",data,opt+108,16)
    struct.pack_into("<II",data,opt+112,0x2000,0x200)
    sec=opt+240
    struct.pack_into("<8sIIIIIIHHI",data,sec,b".text",0x200,0x1000,0x200,0x200,0,0,0,0,0x60000020)
    struct.pack_into("<8sIIIIIIHHI",data,sec+40,b".edata",0x200,0x2000,0x200,0x400,0,0,0,0,0x40000040)
    struct.pack_into("<IIHHIIIIIII",data,0x400,0,0,0,0,0,1,7,7,0x2040,0x2060,0x2080)
    cursor=0x490
    for i,(name,text) in enumerate(zip(EXPORTS,texts,strict=True)):
        offset=0x200+i*32
        data[offset:offset+len(text)]=text
        struct.pack_into("<I",data,0x440+4*i,0x1000+i*32)
        struct.pack_into("<I",data,0x460+4*i,0x2000+cursor-0x400)
        struct.pack_into("<H",data,0x480+2*i,i)
        raw=name.encode()+b"\0"
        data[cursor:cursor+len(raw)]=raw
        cursor+=len(raw)
    return bytes(data)


def synthetic_rows(binding):
    result=["HOST native_windows_amd64"]
    for i,name in enumerate(EXPORTS):
        row=binding["exports"][name]
        result.append(f"MAP {i} before {row['rva']:x} {row['size']} MEM_IMAGE PAGE_EXECUTE_READ exact")
        for j in range(400):
            a,b,c,d=(expected_value(k) for k in (j%20,j//20,j+21,431-j))
            value=[(1<<64)-1,a,a+b,a-b,a*b,(a+b)*(c-d),17293822569102704640*a+b][i]&((1<<64)-1)
            fields=[a,b,c,d,value]+[0x9e3779b900000000+k for k in range(1,9)]+[0]+[0x12345670+k for k in range(4)]
            result.append(f"ROW {i} {j} "+" ".join(f"{v:016x}" for v in fields))
        result.append(f"MAP {i} after {row['rva']:x} {row['size']} MEM_IMAGE PAGE_EXECUTE_READ exact")
        result.append(f"LEAF {i} {row['size']} 400")
    result.append("PASS 2800 native Windows AMD64 linked-and-loaded integer leaf calls")
    return ("\n".join(result)+"\n").encode()


class HostedWindowsGateTests(unittest.TestCase):
    def setUp(self):
        self.texts=[bind_windows_x64_scalar_object(
            emit_windows_x64_scalar_object(core).object_bytes,export=name)[0]
            for name,core in zip(EXPORTS,fixture_cores(),strict=True)]
        self.pe=synthetic_pe(self.texts)
        self.binding=bind_pe(self.pe,self.texts)

    def test_pe_exact_text_and_inventory(self):
        self.assertEqual(list(self.binding["exports"]),EXPORTS)
        self.assertEqual(self.binding["machine"],"AMD64")
        for i,name in enumerate(EXPORTS):
            row=self.binding["exports"][name]
            self.assertEqual(self.pe[row["file_offset"]:row["file_offset"]+row["size"]],self.texts[i])

    def test_pe_malformed_wrong_bytes_forwarders_aliases_and_writable_rejected(self):
        for off in (0,0x80,0x84,0x98,0x108,0x200,0x414,0x440,0x460,0x480):
            with self.subTest(offset=off):
                mutated=bytearray(self.pe); mutated[off]^=1
                with self.assertRaises((ValueError,UnicodeError)): bind_pe(bytes(mutated),self.texts)
        # Exact writable text, alias, forwarder: distinct targeted controls.
        for off,value in ((0x98+240+36,0xe0000020),(0x444,0x1000),(0x440,0x2000)):
            mutated=bytearray(self.pe); struct.pack_into("<I",mutated,off,value)
            with self.assertRaises(ValueError): bind_pe(bytes(mutated),self.texts)
        with self.assertRaises(ValueError): bind_pe(self.pe[:512],self.texts)

    def test_complete_rows_and_rva_join_synthetic_only(self):
        raw=synthetic_rows(self.binding)
        observed=validate_output(raw,self.binding)
        self.assertEqual(observed["native_calls"],2800)
        self.assertEqual(len(observed["mapping_rows"]),14)
        mutations=[
            raw.replace(b"HOST native_windows_amd64",b"HOST linux",1),
            raw.replace(b"PAGE_EXECUTE_READ exact",b"PAGE_EXECUTE_READWRITE exact",1),
            raw.replace(b"MAP 0 before 1000",b"MAP 0 before 1001",1),
            raw.replace(b"ROW 0 0 ",b"ROW 0 1 ",1),
            raw.replace(b"9e3779b900000001",b"9e3779b900000002",1),
            raw.replace(b"0000000012345670",b"0000000012345671",1),
            raw.replace(b"ffffffffffffffff",b"0000000000000000",1),
            raw.rsplit(b"PASS",1)[0], raw+b"extra\n",
        ]
        for bad in mutations:
            with self.assertRaises(ValueError): validate_output(bad,self.binding)

    @unittest.skipUnless(platform.system()=="Linux" and platform.machine()=="x86_64","Linux producer fixture")
    def test_exact_seven_objects_and_receipts_reproved_before_link(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            source={"commit":"a"*40,"tree":"b"*40}  # synthetic test identity, not hosted evidence
            manifest=prepare(root,source)
            _,texts,proofs,_=verify_inputs(root,source,reprove=True)
            self.assertEqual(texts,self.texts)
            self.assertEqual([r["object_sha256"] for r in manifest["fixtures"]],OBJECTS)
            self.assertEqual(len(proofs),7)
            path=root/"leaf1.obj"; good=path.read_bytes()
            path.write_bytes(good+b"\0")
            with self.assertRaises(ValueError): verify_inputs(root,source,reprove=False)
            path.write_bytes(good)
            bad=json.loads((root/"manifest.json").read_text())
            bad["fixtures"][0]["build_receipt_sha256"]="0"*64
            (root/"manifest.json").write_text(json.dumps(bad))
            with self.assertRaises(ValueError): verify_inputs(root,source,reprove=False)

    @unittest.skipUnless(platform.system()!="Windows","non-Windows refusal")
    def test_linux_never_native_windows_qualification(self):
        with self.assertRaisesRegex(ValueError,"actual Windows AMD64 host required"):
            qualify(Path("."),Path("."),{})

    def test_explicit_workflow_and_native_harness_static_shape(self):
        root=Path(__file__).resolve().parents[1]
        workflow=(root/".github/workflows/hia-windows-x64-coff-leaf.yml").read_text()
        self.assertIn("permissions:\n  contents: read",workflow)
        self.assertNotIn("write-all",workflow)
        self.assertIn("runs-on: windows-2025",workflow)
        self.assertIn("needs: prepare-coff",workflow)
        self.assertIn("persist-credentials: false",workflow)
        self.assertIn("z3-solver==4.15.4.0",workflow)
        asm=(root/"tests/fixtures/hia_windows_x64_coff/observe_windows.asm").read_text()
        self.assertEqual(asm.count(".pushreg "),8)
        self.assertEqual(asm.count("call r11"),1)
        self.assertIn("mov r9,[rsp+160]",asm)
        self.assertIn("mov rax,[rsp+168]",asm)
        c=(root/"tests/fixtures/hia_windows_x64_coff/driver_windows.c").read_text()
        for literal in ("IsWow64Process2","IMAGE_FILE_MACHINE_AMD64","VirtualQuery","MEM_IMAGE",
                        "PAGE_EXECUTE_READ","GetProcAddress","approved(i,object+offset,count)"):
            self.assertIn(literal,c)
