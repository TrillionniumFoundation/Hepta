"""Independent exact guarded mutable-byte proof and original owned/runtime oracle."""
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_arm64_mutbuf_leaf import emit_arm64_mutbuf_leaf_object
from hepta.hia_arm64_mutbuf_leaf_validation import validate_arm64_mutbuf_leaf_object, MutbufRejected
from hepta.hia_arm64_readbuf_leaf import emit_arm64_readbuf_leaf_object
from hepta.hia_core_api import build_arm64_mutbuf_leaf_object, build_profiles
from hepta.hia_program import execute_program

SOURCE=Path(__file__).parent/"fixtures/hia_arm64_mutbuf_leaf/write_byte.hepta"
TARGETS=("arm64-apple-macos13","aarch64-linux-android")


class Arm64MutbufLeafTests(unittest.TestCase):
    def setUp(self):
        env=patch.dict(os.environ,{k:v for k,v in os.environ.items() if not k.startswith("HEPTA_HIA_")},clear=True)
        env.start();self.addCleanup(env.stop)
        self.checked=assemble_program(SOURCE.read_bytes());self.raw=self.checked.canonical_bytes

    def test_actual_complete_target_objects_and_full_memory_proof(self):
        texts=[]
        for target in TARGETS:
            obj,receipt=emit_arm64_mutbuf_leaf_object(self.raw,target=target)
            with patch("hepta.hia_arm64_mutbuf_leaf.emit_arm64_mutbuf_leaf_object",
                       side_effect=AssertionError("independent checker must not re-emit")):
                proof=validate_arm64_mutbuf_leaf_object(self.raw,obj,target=target)
            self.assertTrue(proof["ok"],proof.get("error"))
            self.assertEqual(proof["status"],"smt_validated_not_executed")
            self.assertEqual(proof["object_binding"],receipt["object_binding"])
            self.assertEqual(proof["symbolic_return_paths"],7)
            self.assertEqual([r["result"] for r in proof["obligations"]],["unsat"]*5)
            for r in proof["obligations"]:
                self.assertEqual(sha256(r["smt2"].encode()).hexdigest(),r["smt2_sha256"])
            self.assertEqual(proof["checker_before"],proof["checker_after"])
            self.assertEqual(proof["solver_before"],proof["solver_after"])
            for key in ("pointer_liveness_or_exclusive_ownership_proved","whole_abi_proved","execution_authorized",
                        "native_execution_observed","re_emission_used","loaded_image_checked"):
                self.assertFalse(proof["scope"][key])
            self.assertTrue(proof["claims"]["full_caller_memory_exact_update_or_unchanged"])
            self.assertEqual(receipt["object_binding"]["imports"],[])
            self.assertEqual(receipt["object_binding"]["relocations"],[])
            texts.append(receipt["text_sha256"])
        self.assertEqual(texts[0],texts[1])

    def test_wrong_store_address_value_guard_and_status_refuted(self):
        for target in TARGETS:
            obj,b=emit_arm64_mutbuf_leaf_object(self.raw,target=target);at=b["object_binding"]["text_file_offset"]
            for offset,word in (
                (0,0xf100043f),(16,0xab020009),(24,0xeb02003f),
                (32,0x8b010009),(36,0x39000122),(36,0x39000003), # wrong byte or pointer
                (40,0xd2800020),(48,0xd2802020),(56,0xd2c00040),
            ):
                bad=bytearray(obj);struct.pack_into("<I",bad,at+offset,word)
                proof=validate_arm64_mutbuf_leaf_object(self.raw,bytes(bad),target=target)
                self.assertFalse(proof["ok"])
                self.assertEqual(proof["status"],"refuted",proof.get("error"))
                if offset in (32,36):
                    self.assertEqual(proof["error"]["obligation"],"full_caller_memory_equals_single_Core_byte_update_or_unchanged")

    def test_read_extra_store_stack_indirect_and_nonvolatile_refused(self):
        for target in TARGETS:
            obj,b=emit_arm64_mutbuf_leaf_object(self.raw,target=target);at=b["object_binding"]["text_file_offset"]
            for offset,word in ((36,0x39400123),(40,0x39000123), # duplicate valid store actually refuted
                                (32,0x8b020013),(32,0x910003e9),(28,0x54ffffe2),(44,0xd65f03a0)):
                bad=bytearray(obj);struct.pack_into("<I",bad,at+offset,word)
                self.assertFalse(validate_arm64_mutbuf_leaf_object(self.raw,bytes(bad),target=target)["ok"])

    def test_exact_mutbuf_shape_only_no_other_writes_or_borrow_return(self):
        for kind in ("readbuf","guard","extra_store","extra_load","sentinel","success","swap_edge"):
            doc=json.loads(self.raw);fn=doc["functions"][0];entry,good,miss=fn["blocks"]
            if kind=="readbuf":
                fn["params"][0]["type"]="readbuf";entry["params"][0]["type"]="readbuf"
            if kind=="guard":entry["ops"][1]["args"].reverse()
            if kind=="extra_store":good["ops"].insert(1,good["ops"][0].copy())
            if kind=="extra_load":good["ops"].insert(1,{"op":"buffer.load","args":["view","at"],"attrs":{},"out":[{"name":"other","type":"u8"}]})
            if kind=="sentinel":miss["ops"][0]["attrs"]["value"]=0
            if kind=="success":good["ops"][1]["attrs"]["value"]=1
            if kind=="swap_edge":entry["term"]["then"]["target"]="miss"
            with self.assertRaises(ValueError):emit_arm64_mutbuf_leaf_object(json.dumps(doc).encode(),target=TARGETS[0])
        with self.assertRaises(ValueError):emit_arm64_readbuf_leaf_object(self.raw,target=TARGETS[0])
        with self.assertRaises(ValueError):emit_arm64_mutbuf_leaf_object(self.raw,target="aarch64-unknown-linux-gnu")
        self.assertNotIn("arm64-hosted-guarded-exclusive-mutable-byte-leaf",build_profiles())

    def test_proof_gated_new_publication_and_helper_refusal(self):
        with tempfile.TemporaryDirectory() as root:
            output=Path(root)/"object.o"
            r=build_arm64_mutbuf_leaf_object(self.raw,output,target=TARGETS[0])
            self.assertTrue(r["ok"]);self.assertEqual(sha256(output.read_bytes()).hexdigest(),r["artifact_sha256"])
            with self.assertRaises(MutbufRejected):build_arm64_mutbuf_leaf_object(self.raw,output,target=TARGETS[0])
            refused=Path(root)/"refused.o"
            with patch("hepta.hia_arm64_mutbuf_leaf.validate_arm64_mutbuf_leaf_object",return_value={"ok":False}):
                with self.assertRaises(MutbufRejected):build_arm64_mutbuf_leaf_object(self.raw,refused,target=TARGETS[0])
            self.assertFalse(refused.exists());self.assertEqual(list(Path(root).iterdir()),[output])
        with patch.dict(os.environ,{"HEPTA_HIA_UNKNOWN_MANIFEST":"/not/selected"}):
            with self.assertRaises(ValueError):emit_arm64_mutbuf_leaf_object(self.raw,target=TARGETS[0])
            self.assertFalse(validate_arm64_mutbuf_leaf_object(self.raw,b"bad",target=TARGETS[0])["ok"])

    def test_original_Core_interpreter_owned_buffer_internal_call_and_drop(self):
        wrapper="\nfn owned_probe(ix:usize,b:u8) -> (u32,u8,u8,u8) effects(alloc,read,write,trap) entry(entry)\nblock entry(ix:usize,b:u8)\n  n:usize = const() {\"value\":3}\n  a0:usize = const() {\"value\":0}\n  a1:usize = const() {\"value\":1}\n  a2:usize = const() {\"value\":2}\n  x:u8 = const() {\"value\":17}\n  y:u8 = const() {\"value\":34}\n  z:u8 = const() {\"value\":51}\n  owner:buffer = buffer.new(n)\n  m:mutbuf = borrow.mut(owner)\n  _ = buffer.store(m,a0,x)\n  _ = buffer.store(m,a1,y)\n  _ = buffer.store(m,a2,z)\n  status:u32 = call(m,ix,b) {\"function\":\"write_byte\"}\n  _ = loan.end(m)\n  r:readbuf = borrow.read(owner)\n  d0:u8 = buffer.load(r,a0)\n  d1:u8 = buffer.load(r,a1)\n  d2:u8 = buffer.load(r,a2)\n  _ = loan.end(r)\n  _ = owner.drop(owner)\n  ret(status,d0,d1,d2)\nend"
        program=assemble_program(SOURCE.read_text()+wrapper)
        count=0
        for index in (0,1,2,3,(1<<64)-1):
            for byte in (0,1,127,255):
                expected=[17,34,51]
                if index<3:expected[index]=byte
                report=execute_program(program,"owned_probe",[index,byte])
                self.assertEqual(report["result"],[0 if index<3 else 256,*expected])
                self.assertEqual(report["resources"]["live_owners"],0)
                self.assertEqual(report["resources"]["live_local_loans"],0)
                count+=1
        self.assertEqual(count,20)

    @unittest.skipUnless(platform.system()=="Linux" and platform.machine()=="x86_64" and shutil.which("ld"),
                         "original actual Linux x64 borrowed-byte ABI")
    def test_original_x64_mutable_ABI_actual_allocated_bytes_full_canaries(self):
        from hepta.hia_program_native import build_program_machine
        with tempfile.TemporaryDirectory() as root:
            so=Path(root)/"original.so"
            receipt=build_program_machine(self.checked,so,linker="ld",foreign_buffer_exports=(("write_byte",4096),))
            self.assertTrue(receipt["claims"]["foreign_buffer_entrypoints_exposed"])
            lib=ctypes.CDLL(str(so));fn=lib.write_byte;fn.restype=ctypes.c_uint64
            fn.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint8]
            data=bytes((i*137+23)%256 for i in range(4097))
            count=0
            for length in (0,1,2,255,256,4095,4096,4097):
                for index in (0,1,2,254,255,256,4094,4095,4096,4097,(1<<64)-1):
                    value=(index*137+24)&255
                    actual=ctypes.create_string_buffer(b"L"+data+b"R");expected=bytearray(actual.raw)
                    ptr=ctypes.addressof(actual)+1
                    if length>4096:status=1<<32
                    elif index>=length:status=256
                    else:status=0;expected[index+1]=value
                    self.assertEqual(fn(ptr,length,index,value),status)
                    self.assertEqual(actual.raw,bytes(expected));count+=1
            for length,index in ((0,0),(0,(1<<64)-1),(1,0),(4096,0),(4097,0)):
                expected=(1<<32) if length>4096 else ((2<<32) if length else 256)
                self.assertEqual(fn(None,length,index,173),expected);count+=1
            self.assertEqual(count,93)
