"""Guarded readonly borrowed-byte object proof and safe actual Linux reference."""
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
from hepta.hia_arm64_readbuf_leaf import emit_arm64_readbuf_leaf_object
from hepta.hia_arm64_readbuf_leaf_validation import validate_arm64_readbuf_leaf_object, ReadbufRejected
from hepta.hia_core_api import build_arm64_readbuf_leaf_object, build_profiles
from hepta.hia_arm64_scalar import emit_macos_arm64_scalar_object, MacOSArm64ScalarRejected

SOURCE=Path(__file__).parent/"fixtures/hia_arm64_readbuf_leaf/read_byte.hepta"
TARGETS=("arm64-apple-macos13","aarch64-linux-android")


class Arm64ReadbufLeafTests(unittest.TestCase):
    def setUp(self):
        env=patch.dict(os.environ,{k:v for k,v in os.environ.items() if not k.startswith("HEPTA_HIA_")},clear=True)
        env.start();self.addCleanup(env.stop)
        self.checked=assemble_program(SOURCE.read_bytes());self.raw=self.checked.canonical_bytes

    def test_both_targets_actual_complete_object_all_numeric_paths(self):
        texts=[]
        for target in TARGETS:
            obj,receipt=emit_arm64_readbuf_leaf_object(self.raw,target=target)
            with patch("hepta.hia_arm64_readbuf_leaf.emit_arm64_readbuf_leaf_object",
                       side_effect=AssertionError("validation cannot re-emit")):
                proof=validate_arm64_readbuf_leaf_object(self.raw,obj,target=target)
            self.assertTrue(proof["ok"],proof.get("error"))
            self.assertEqual(proof["status"],"smt_validated_not_executed")
            self.assertEqual(proof["object_binding"],receipt["object_binding"])
            self.assertEqual(proof["symbolic_return_paths"],7)
            self.assertEqual([r["result"] for r in proof["obligations"]],["unsat"]*4)
            for r in proof["obligations"]:
                self.assertEqual(sha256(r["smt2"].encode()).hexdigest(),r["smt2_sha256"])
            self.assertEqual(proof["checker_before"],proof["checker_after"])
            self.assertEqual(proof["solver_before"],proof["solver_after"])
            for k in ("pointer_provenance_or_liveness_proved","whole_abi_proved","execution_authorized",
                      "native_execution_observed","re_emission_used","final_image_checked"):
                self.assertFalse(proof["scope"][k])
            self.assertEqual(receipt["object_binding"]["imports"],[])
            self.assertEqual(receipt["object_binding"]["relocations"],[])
            texts.append(receipt["text_sha256"])
        self.assertEqual(texts[0],texts[1])

    def test_valid_but_wrong_guard_address_and_result_are_refuted(self):
        for target in TARGETS:
            obj,b=emit_arm64_readbuf_leaf_object(self.raw,target=target)
            at=b["object_binding"]["text_file_offset"]
            for offset,word in (
                (0,0xf100043f), # cap=1 instead of 4096
                (4,0x540001e8), # HI conditional wrong target
                (16,0xab020009), # carry computed on wrong value
                (24,0xeb02003f), # compares length against index reversed
                (32,0x8b010009), # wrong load address = pointer+length
                (36,0x39400000), # byte at pointer instead of selected offset
                (44,0xd2802020), # different source miss sentinel
                (52,0xd2c00040), # wrong packed extent status
            ):
                bad=bytearray(obj);struct.pack_into("<I",bad,at+offset,word)
                proof=validate_arm64_readbuf_leaf_object(self.raw,bytes(bad),target=target)
                self.assertFalse(proof["ok"],(offset,proof))
                self.assertEqual(proof["status"],"unsupported" if offset==4 else "refuted")

    def test_memory_store_nonvolatile_stack_backward_branch_or_wrong_ret_refused(self):
        for target in TARGETS:
            obj,b=emit_arm64_readbuf_leaf_object(self.raw,target=target)
            at=b["object_binding"]["text_file_offset"]
            for offset,word in ((36,0x39000120),(32,0x8b020013),(32,0x910003e9),
                                (28,0x54ffffe2),(40,0xd65f03a0),(8,0xb4ffffe1)):
                bad=bytearray(obj);struct.pack_into("<I",bad,at+offset,word)
                self.assertFalse(validate_arm64_readbuf_leaf_object(self.raw,bytes(bad),target=target)["ok"])

    def test_only_exact_guarded_readonly_shape_admitted(self):
        variants=[]
        for kind in ("inverted","write","sentinel","extra","bad_edge","wrong_cast"):
            doc=json.loads(self.raw);fn=doc["functions"][0];entry,good,miss=fn["blocks"]
            if kind=="inverted":entry["ops"][1]["args"].reverse()
            if kind=="write":fn["params"][0]["type"]="mutbuf";entry["params"][0]["type"]="mutbuf"
            if kind=="sentinel":miss["ops"][0]["attrs"]["value"]=255
            if kind=="extra":good["ops"].append({"op":"buffer.load","args":["view","at"],"attrs":{},"out":[{"name":"other","type":"u8"}]})
            if kind=="bad_edge":entry["term"]["then"]["target"]="miss"
            if kind=="wrong_cast":good["ops"][1]["attrs"]["mode"]="checked"
            variants.append(json.dumps(doc).encode())
        for raw in variants:
            with self.assertRaises(ValueError):emit_arm64_readbuf_leaf_object(raw,target=TARGETS[0])
        with self.assertRaises(ValueError):emit_arm64_readbuf_leaf_object(self.raw,target="aarch64-unknown-linux-gnu")
        with self.assertRaises(ValueError):emit_arm64_readbuf_leaf_object(bytearray(self.raw),target=TARGETS[0])
        with self.assertRaises(MacOSArm64ScalarRejected):emit_macos_arm64_scalar_object(self.checked)
        self.assertNotIn("arm64-hosted-guarded-readonly-byte-leaf",build_profiles())

    def test_explicit_proof_gated_atomic_publication_and_selection(self):
        with tempfile.TemporaryDirectory() as root:
            output=Path(root)/"object.o"
            receipt=build_arm64_readbuf_leaf_object(self.raw,output,target=TARGETS[0])
            self.assertTrue(receipt["ok"])
            self.assertEqual(sha256(output.read_bytes()).hexdigest(),receipt["artifact_sha256"])
            with self.assertRaises(ReadbufRejected):build_arm64_readbuf_leaf_object(self.raw,output,target=TARGETS[0])
            refused=Path(root)/"refused.o"
            with patch("hepta.hia_arm64_readbuf_leaf.validate_arm64_readbuf_leaf_object",return_value={"ok":False}):
                with self.assertRaises(ReadbufRejected):build_arm64_readbuf_leaf_object(self.raw,refused,target=TARGETS[0])
            self.assertFalse(refused.exists());self.assertEqual(list(Path(root).iterdir()),[output])
        with patch.dict(os.environ,{"HEPTA_HIA_UNKNOWN_MANIFEST":"/not/selected"}):
            with self.assertRaises(ValueError):emit_arm64_readbuf_leaf_object(self.raw,target=TARGETS[0])
            self.assertFalse(validate_arm64_readbuf_leaf_object(self.raw,b"bad",target=TARGETS[0])["ok"])

    @unittest.skipUnless(platform.system()=="Linux" and platform.machine()=="x86_64"
                       and shutil.which("ld"),"actual original Linux x64 readonly ABI reference")
    def test_actual_original_linux_abi_real_allocated_buffers_sentinel_canary_and_refusal(self):
        # This runs only the existing Linux direct backend, not the new ARM object.
        from hepta.hia_program_native import build_program_machine
        with tempfile.TemporaryDirectory() as root:
            so=Path(root)/"original.so"
            receipt=build_program_machine(self.checked,so,linker="ld",foreign_buffer_exports=(("read_byte",4096),))
            self.assertTrue(receipt["claims"]["foreign_buffer_entrypoints_exposed"])
            lib=ctypes.CDLL(str(so));fn=lib.read_byte
            fn.restype=ctypes.c_uint64;fn.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64]
            data=bytes((i*137+23)%256 for i in range(4097))
            actual=ctypes.create_string_buffer(b"L"+data+b"R");baseline=actual.raw;ptr=ctypes.addressof(actual)+1
            count=0
            for length in (0,1,2,255,256,4095,4096,4097):
                for index in (0,1,2,254,255,256,4094,4095,4096,4097,(1<<64)-1):
                    expected=(1<<32) if length>4096 else (data[index] if index<length else 256)
                    self.assertEqual(fn(ptr,length,index),expected)
                    self.assertEqual(actual.raw,baseline);count+=1
            # Explicit null refusal and empty range only; no fabricated pointer overflow tests.
            for length,index in ((0,0),(0,(1<<64)-1),(1,0),(4096,0),(4097,0)):
                expected=(1<<32) if length>4096 else ((2<<32) if length else 256)
                self.assertEqual(fn(None,length,index),expected);count+=1
            self.assertEqual(count,93)
