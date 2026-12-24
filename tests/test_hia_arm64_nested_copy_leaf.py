"""Exact direct guarded two-loan copy object and independent original ABI oracle."""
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
from hepta.hia_arm64_nested_copy_leaf import emit_arm64_nested_copy_leaf_object
from hepta.hia_arm64_nested_copy_leaf_validation import validate_arm64_nested_copy_leaf_object, NestedCopyRejected
from hepta.hia_core_api import build_arm64_nested_copy_leaf_object, build_profiles
from hepta.hia_program import execute_program

SOURCE=Path(__file__).parent/"fixtures/hia_arm64_nested_copy_leaf/copy_nested.hepta"
TARGETS=("arm64-apple-macos13","aarch64-linux-android")
MAX64=(1<<64)-1
N=65534

def inputs():
    # Real allocated offsets, never guessed addresses. -1 means actual null.
    # Full interval overlap matters even when selected bytes would differ.
    layouts=((16,8208,0,0),(16,8208,1,1),(16,8208,2,3),(16,8208,4096,4096),
             (8208,16,4096,4096),(16,16,4096,4096),(16,17,32,32),
             (17,16,32,32),(16,48,32,32),(48,16,32,32),
             (16,16,0,32),(16,16,32,0),(16,8208,4097,1),(16,8208,1,4097),
             (-1,8208,0,1),(16,-1,1,0),(-1,8208,1,0),(16,-1,0,1),
             (-1,-1,1,4097),(-1,-1,4097,1),(-1,-1,0,0))
    seen=set()
    for so,do,sl,dl in layouts:
        for si,di in ((0,0),(1,1),(sl-1 if sl else 0,dl-1 if dl else 0),
                      (sl,0),(0,dl),(MAX64,MAX64),(0,1),(1,0)):
            row=(so,sl,do,dl,si,di)
            if row not in seen:
                seen.add(row);yield row

def expectation(case):
    so,sl,do,dl,si,di=case
    for offset,length in ((so,sl),(do,dl)):
        if length>4096:return 1<<32
        if length and offset<0:return 2<<32
    if sl and dl and so<do+dl and do<so+sl:return 4<<32
    return 0 if si<sl and di<dl else 256

def backing():
    # Source/destination offsets intentionally exercise different byte values;
    # include high-page dependency so disjoint offset 8192 differs.
    return bytes((i*137+(i//256)*53+23)&255 for i in range(N))

class Arm64NestedCopyLeafTests(unittest.TestCase):
    def setUp(self):
        env=patch.dict(os.environ,{k:v for k,v in os.environ.items() if not k.startswith("HEPTA_HIA_")},clear=True)
        env.start();self.addCleanup(env.stop)
        self.checked=assemble_program(SOURCE.read_bytes());self.raw=self.checked.canonical_bytes

    def test_exact_supplied_object_full_copy_proof(self):
        texts=[]
        for target in TARGETS:
            obj,b=emit_arm64_nested_copy_leaf_object(self.raw,target=target)
            with patch("hepta.hia_arm64_nested_copy_leaf.emit_arm64_nested_copy_leaf_object",side_effect=AssertionError("must not reemit")):
                p=validate_arm64_nested_copy_leaf_object(self.raw,obj,target=target)
            self.assertTrue(p["ok"],p.get("error"))
            self.assertEqual(p["object_binding"],b["object_binding"])
            self.assertEqual([r["result"] for r in p["obligations"]],["unsat"]*6)
            self.assertEqual(p["symbolic_return_paths"],35)
            self.assertEqual(p["private_helper"],{"core_name":"copy_inner","target_offset":16,"call_site":4,"continuation_offset":8,"public_wrapper_bytes":16,"stack_accesses":0})
            self.assertEqual(set(b["object_binding"]["exports"]),{"copy_nested"})
            self.assertTrue(p["claims"]["direct_private_BL_exact_target_continuation_and_saved_LR_proved"])
            for r in p["obligations"]:self.assertEqual(sha256(r["smt2"].encode()).hexdigest(),r["smt2_sha256"])
            self.assertEqual(p["checker_before"],p["checker_after"]);self.assertEqual(p["solver_before"],p["solver_after"])
            for k in ("re_emission_used","whole_abi_proved","pointer_liveness_or_exclusive_ownership_proved","native_execution_observed","loaded_image_checked","execution_authorized"):self.assertFalse(p["scope"][k])
            self.assertTrue(p["claims"]["exact_one_bounds_checked_read_then_store_or_zero_accesses"])
            self.assertEqual(b["object_binding"]["relocations"],[])
            self.assertEqual(b["object_binding"]["imports"],[])
            texts.append(b["text_sha256"])
        self.assertEqual(texts[0],texts[1])

    def test_valid_machine_mutations_refuted(self):
        for target in TARGETS:
            obj,b=emit_arm64_nested_copy_leaf_object(self.raw,target=target);at=b["object_binding"]["text_file_offset"]
            # All these are structurally valid ISA words, with distinct
            # descriptor, alias, index, data, or status semantics.
            for word,new in ((0,0xf100043f),(4,0xab030009),(6,0xf100047f),
                 (10,0xab01004a),(13,0xeb09001f),(15,0xeb0a005f),
                 (17,0xd2c00060),(19,0xeb03009f),(21,0xeb0100bf),
                 (23,0x8b050009),(24,0x3940014b),(25,0x8b04004a),(26,0x39000149),
                 (27,0xd2800020),(29,0xd2802020),(31,0xd2c00040)):
                bad=bytearray(obj);struct.pack_into("<I",bad,at+(word+4)*4,new)
                p=validate_arm64_nested_copy_leaf_object(self.raw,bytes(bad),target=target)
                self.assertFalse(p["ok"],(word,new))
                self.assertEqual(p["status"],"refuted",(word,new,p.get("error")))

    def test_nonvolatile_stack_unknown_and_extra_access_refused(self):
        obj,b=emit_arm64_nested_copy_leaf_object(self.raw,target=TARGETS[1]);at=b["object_binding"]["text_file_offset"]
        for word,new in ((23,0x8b040013),(23,0x910003e9),(24,0x39400133),(25,0x3900014b),(27,0x3940012b),(28,0xd65f03a0),(20,0x54ffffe2)):
            bad=bytearray(obj);struct.pack_into("<I",bad,at+(word+4)*4,new)
            self.assertFalse(validate_arm64_nested_copy_leaf_object(self.raw,bytes(bad),target=TARGETS[1])["ok"])

    def test_exact_source_shape_only(self):
        for change in ("helper_guard","helper_store","helper_sentinel","wrapper_arg_order","wrapper_result","wrapper_call_self","wrapper_extra"):
            d=json.loads(self.raw);fns={f["name"]:f for f in d["functions"]}
            entry,good,miss=fns["copy_inner"]["blocks"];outer=fns["copy_nested"]["blocks"][0]
            if change=="helper_guard":entry["ops"][2]["args"].reverse()
            if change=="helper_store":good["ops"][1]["args"][1]="si"
            if change=="helper_sentinel":miss["ops"][0]["attrs"]["value"]=0
            if change=="wrapper_arg_order":outer["ops"][0]["args"][2:]=reversed(outer["ops"][0]["args"][2:])
            if change=="wrapper_result":outer["term"]["values"]=["from"]
            if change=="wrapper_call_self":outer["ops"][0]["attrs"]["function"]="copy_nested"
            if change=="wrapper_extra":outer["ops"].insert(0,{"op":"const","args":[],"attrs":{"value":0},"out":[{"name":"unused","type":"u32"}]})
            with self.assertRaises(ValueError):emit_arm64_nested_copy_leaf_object(json.dumps(d).encode(),target=TARGETS[0])
        with self.assertRaises(ValueError):emit_arm64_nested_copy_leaf_object(self.raw,target="aarch64-unknown-linux-gnu")
        self.assertNotIn("arm64-hosted-guarded-nested-disjoint-byte-copy-leaf",build_profiles())

    def test_direct_BL_wrong_target_or_public_restore_refused(self):
        for target in TARGETS:
            obj,b=emit_arm64_nested_copy_leaf_object(self.raw,target=target);at=b["object_binding"]["text_file_offset"]
            for off,val in ((0,0xaa1e03eb),(4,0x94000004),(4,0x97ffffff),(4,0xd63f0000),
                            (8,0xaa0b03fe),(12,0xd65f03a0)):
                bad=bytearray(obj);struct.pack_into("<I",bad,at+off,val)
                p=validate_arm64_nested_copy_leaf_object(self.raw,bytes(bad),target=target)
                self.assertFalse(p["ok"]);self.assertEqual(p["status"],"unsupported")

    def test_helper_semantically_correct_copy_but_saved_public_LR_clobber_refuted(self):
        for target in TARGETS:
            obj,b=emit_arm64_nested_copy_leaf_object(self.raw,target=target);at=b["object_binding"]["text_file_offset"]+16
            # Rename the helper's temporary X9 register to X12 consistently.
            # Its guarded copied bytes and statuses are unchanged. But it
            # destroys the public wrapper's saved LR, which must be detected.
            bad=bytearray(obj)
            for word,new in ((4,0xab01000c),(13,0xeb0c005f),(23,0x8b04000c),(24,0x3940018b)):
                struct.pack_into("<I",bad,at+word*4,new)
            p=validate_arm64_nested_copy_leaf_object(self.raw,bytes(bad),target=target)
            self.assertFalse(p["ok"])
            self.assertEqual(p["status"],"refuted",p.get("error"))
            self.assertEqual([x["result"] for x in p["obligations"][:4]],["unsat"]*4)
            self.assertEqual(p["error"]["obligation"],"integer_callee_state_and_public_LR_preserved_no_SP_access")

    def test_proof_gated_output(self):
        with tempfile.TemporaryDirectory() as root:
            out=Path(root)/"copy.o";r=build_arm64_nested_copy_leaf_object(self.raw,out,target=TARGETS[0])
            self.assertTrue(r["ok"]);self.assertEqual(sha256(out.read_bytes()).hexdigest(),r["artifact_sha256"])
            with self.assertRaises(NestedCopyRejected):build_arm64_nested_copy_leaf_object(self.raw,out,target=TARGETS[0])
            reject=Path(root)/"reject.o"
            with patch("hepta.hia_arm64_nested_copy_leaf.validate_arm64_nested_copy_leaf_object",return_value={"ok":False}):
                with self.assertRaises(NestedCopyRejected):build_arm64_nested_copy_leaf_object(self.raw,reject,target=TARGETS[0])
            self.assertFalse(reject.exists())

    def test_original_HIA_owned_Core_two_distinct_owners_call_and_drop(self):
        wrapper="""
fn owned_copy_probe(si:usize,di:usize) -> (u32,u8,u8,u8,u8) effects(alloc,read,write,trap) entry(entry)
block entry(si:usize,di:usize)
  n:usize = const() {"value":2}
  i0:usize = const() {"value":0}
  i1:usize = const() {"value":1}
  a:u8 = const() {"value":17}
  b:u8 = const() {"value":34}
  c:u8 = const() {"value":51}
  e:u8 = const() {"value":68}
  src:buffer = buffer.new(n)
  sm:mutbuf = borrow.mut(src)
  _ = buffer.store(sm,i0,a)
  _ = buffer.store(sm,i1,b)
  _ = loan.end(sm)
  dst:buffer = buffer.new(n)
  dm:mutbuf = borrow.mut(dst)
  _ = buffer.store(dm,i0,c)
  _ = buffer.store(dm,i1,e)
  sr:readbuf = borrow.read(src)
  status:u32 = call(sr,dm,si,di) {"function":"copy_nested"}
  _ = loan.end(dm)
  s0:u8 = buffer.load(sr,i0)
  s1:u8 = buffer.load(sr,i1)
  _ = loan.end(sr)
  dr:readbuf = borrow.read(dst)
  d0:u8 = buffer.load(dr,i0)
  d1:u8 = buffer.load(dr,i1)
  _ = loan.end(dr)
  _ = owner.drop(src)
  _ = owner.drop(dst)
  ret(status,s0,s1,d0,d1)
end
"""
        program=assemble_program(SOURCE.read_text()+wrapper)
        count=0
        for si in (0,1,2,MAX64):
            for di in (0,1,2,MAX64):
                original=[17,34,51,68]
                ok=si<2 and di<2
                if ok:original[2+di]=original[si]
                report=execute_program(program,"owned_copy_probe",[si,di])
                self.assertEqual(report["result"],[0 if ok else 256,*original])
                self.assertEqual(report["resources"]["live_owners"],0)
                self.assertEqual(report["resources"]["live_local_loans"],0)
                count+=1
        self.assertEqual(count,16)

    @unittest.skipUnless(platform.system()=="Linux" and platform.machine()=="x86_64" and shutil.which("ld"),
                         "original actual Linux x64 borrowed-byte ABI")
    def test_original_x64_actual_full_caller_bytes_and_alias_status_precedence(self):
        from hepta.hia_program_native import build_program_machine
        with tempfile.TemporaryDirectory() as root:
            so=Path(root)/"original.so"
            receipt=build_program_machine(self.checked,so,linker="ld",foreign_buffer_exports=(("copy_nested",4096),))
            self.assertTrue(receipt["claims"]["foreign_buffer_entrypoints_exposed"])
            lib=ctypes.CDLL(str(so));fn=lib.copy_nested;fn.restype=ctypes.c_uint64
            fn.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint64]
            orig=b"L"+backing()+b"R";counts={}
            for case in inputs():
                so,sl,do,dl,si,di=case
                actual=ctypes.create_string_buffer(orig);expected=bytearray(actual.raw);p=ctypes.addressof(actual)+1
                status=expectation(case)
                if status==0:expected[1+do+di]=expected[1+so+si]
                self.assertEqual(fn(None if so<0 else p+so,sl,None if do<0 else p+do,dl,si,di),status,case)
                self.assertEqual(actual.raw,bytes(expected),case);counts[status]=counts.get(status,0)+1
            self.assertEqual(sum(counts.values()),141)
            self.assertEqual(counts,{0:26,256:53,1<<32:21,2<<32:17,4<<32:24})
            self.assertEqual(set(counts),{0,256,1<<32,2<<32,4<<32})
