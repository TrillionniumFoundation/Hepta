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
from hepta.hia_arm64_copy4_leaf import emit_arm64_copy4_leaf_object
from hepta.hia_arm64_copy4_leaf_validation import validate_arm64_copy4_leaf_object, Copy4Rejected
from hepta.hia_core_api import build_arm64_copy4_leaf_object, build_profiles
from hepta.hia_program import execute_program

SOURCE=Path(__file__).parent/"fixtures/hia_arm64_copy4_leaf/copy4.hepta"
TARGETS=("arm64-apple-macos13","aarch64-linux-android")
MAX64=(1<<64)-1
N=65534

def inputs():
    # Real allocated offsets, never guessed addresses. -1 means actual null.
    # Full interval overlap matters even when selected bytes would differ.
    layouts=((16,8208,0,0),(16,8208,1,1),(16,8208,2,3),(16,8208,3,4),
             (16,8208,4,4),(16,8208,5,8),(16,8208,4096,4096),(8208,16,4096,4096),
             (16,16,4096,4096),(16,17,32,32),(17,16,32,32),(16,48,32,32),(48,16,32,32),
             (16,16,0,32),(16,16,32,0),(16,8208,4097,4),(16,8208,4,4097),
             (-1,8208,0,4),(16,-1,4,0),(-1,8208,4,0),(16,-1,0,4),
             (-1,-1,4,4097),(-1,-1,4097,4),(-1,-1,0,0))
    seen=set()
    for so,do,sl,dl in layouts:
        for si,di in ((0,0),(1,1),(max(0,sl-4),max(0,dl-4)),(max(0,sl-3),0),
                      (0,max(0,dl-3)),(sl,0),(0,dl),(MAX64,MAX64),(0,1),(1,0)):
            row=(so,sl,do,dl,si,di)
            if row not in seen:
                seen.add(row);yield row

def expectation(case):
    so,sl,do,dl,si,di=case
    for offset,length in ((so,sl),(do,dl)):
        if length>4096:return 1<<32
        if length and offset<0:return 2<<32
    if sl and dl and so<do+dl and do<so+sl:return 4<<32
    return 0 if sl>=4 and dl>=4 and si<=sl-4 and di<=dl-4 else 256

def backing():
    # Source/destination offsets intentionally exercise different byte values;
    # include high-page dependency so disjoint offset 8192 differs.
    return bytes((i*137+(i//256)*53+23)&255 for i in range(N))

class Arm64Copy4LeafTests(unittest.TestCase):
    def setUp(self):
        env=patch.dict(os.environ,{k:v for k,v in os.environ.items() if not k.startswith("HEPTA_HIA_")},clear=True)
        env.start();self.addCleanup(env.stop)
        self.checked=assemble_program(SOURCE.read_bytes());self.raw=self.checked.canonical_bytes

    def test_exact_supplied_object_full_copy_proof(self):
        texts=[]
        for target in TARGETS:
            obj,b=emit_arm64_copy4_leaf_object(self.raw,target=target)
            with patch("hepta.hia_arm64_copy4_leaf.emit_arm64_copy4_leaf_object",side_effect=AssertionError("must not reemit")):
                p=validate_arm64_copy4_leaf_object(self.raw,obj,target=target)
            self.assertTrue(p["ok"],p.get("error"))
            self.assertEqual(p["object_binding"],b["object_binding"])
            self.assertEqual([r["result"] for r in p["obligations"]],["unsat"]*6)
            self.assertEqual(p["symbolic_return_paths"],51)
            for r in p["obligations"]:self.assertEqual(sha256(r["smt2"].encode()).hexdigest(),r["smt2_sha256"])
            self.assertEqual(p["checker_before"],p["checker_after"]);self.assertEqual(p["solver_before"],p["solver_after"])
            for k in ("re_emission_used","whole_abi_proved","pointer_liveness_or_exclusive_ownership_proved","native_execution_observed","loaded_image_checked","execution_authorized"):self.assertFalse(p["scope"][k])
            self.assertTrue(p["claims"]["exact_four_bounds_checked_reads_then_four_stores_or_zero_accesses"])
            self.assertEqual(b["object_binding"]["relocations"],[])
            self.assertEqual(b["object_binding"]["imports"],[])
            texts.append(b["text_sha256"])
        self.assertEqual(texts[0],texts[1])

    def test_valid_machine_mutations_refuted(self):
        for target in TARGETS:
            obj,b=emit_arm64_copy4_leaf_object(self.raw,target=target);at=b["object_binding"]["text_file_offset"]
            for word,new in ((0,0xf100043f),(6,0xf100047f),(13,0xeb09001f),
                 (15,0xeb0a005f),(17,0xd2c00060),(19,0xf1000c3f),(21,0xf1000c7f),
                 (23,0xd1000c29),(24,0xeb0a009f),(26,0xd1000c6a),
                 (29,0x8b050009),(30,0x8b04004a),
                 (31,0x3940052b),(32,0x3940012c),(35,0x3900054b),(38,0x3900094e),
                 (39,0xd2800020),(41,0xd2802020),(43,0xd2c00040)):
                bad=bytearray(obj);struct.pack_into("<I",bad,at+word*4,new)
                p=validate_arm64_copy4_leaf_object(self.raw,bytes(bad),target=target)
                self.assertFalse(p["ok"],(word,new))
                self.assertEqual(p["status"],"refuted",(word,new,p.get("error")))

    def test_unknown_stack_nonvolatile_and_interleaved_access_refused(self):
        obj,b=emit_arm64_copy4_leaf_object(self.raw,target=TARGETS[1]);at=b["object_binding"]["text_file_offset"]
        for word,new in ((29,0x8b040013),(29,0x910003e9),(31,0x3940112b),
                         (33,0x3900014b),(39,0x3940012b),(40,0xd65f03a0),(20,0x54ffffe3)):
            bad=bytearray(obj);struct.pack_into("<I",bad,at+word*4,new)
            self.assertFalse(validate_arm64_copy4_leaf_object(self.raw,bytes(bad),target=TARGETS[1])["ok"])
        # A bytewise interleaved read/write schedule has identical final
        # memory for valid disjoint ranges, but violates this profile's
        # all four source reads before any store contract.
        bad=bytearray(obj);read2=struct.unpack_from("<I",obj,at+32*4)[0]
        write1=struct.unpack_from("<I",obj,at+35*4)[0]
        # Move write1 before read2 and shift the remaining reads, preserving
        # all data/register dependencies and every actual byte access.
        original=[struct.unpack_from("<I",obj,at+i*4)[0] for i in range(31,39)]
        interleaved=[original[0],original[4],original[1],original[2],original[3],*original[5:]]
        for i,w in enumerate(interleaved,31):struct.pack_into("<I",bad,at+i*4,w)
        p=validate_arm64_copy4_leaf_object(self.raw,bytes(bad),target=TARGETS[1])
        self.assertFalse(p["ok"]);self.assertEqual(p["status"],"refuted",p.get("error"))
        self.assertEqual([x["result"] for x in p["obligations"][:3]],["unsat"]*3)
        self.assertEqual(p["error"]["obligation"],"ordered_exactly_four_reads_then_four_stores_or_zero_accesses")

    def test_exact_source_shape_only(self):
        for change in ("len_guard","index_guard","count","sub_mode","combine","operand_order","other_count","success","sentinel","branch"):
            d=json.loads(self.raw);entry,good,miss=d["functions"][0]["blocks"]
            if change=="len_guard":entry["ops"][3]["args"].reverse()
            if change=="index_guard":entry["ops"][7]["args"].reverse()
            if change=="count":entry["ops"][2]["attrs"]["value"]=3
            if change=="sub_mode":entry["ops"][5]["op"]="int.add.wrap"
            if change=="combine":entry["ops"][11]["op"]="bool.or"
            if change=="operand_order":good["ops"][1]["args"][2:4]=reversed(good["ops"][1]["args"][2:4])
            if change=="other_count":good["ops"][0]["attrs"]["value"]=3
            if change=="success":good["ops"][2]["attrs"]["value"]=1
            if change=="sentinel":miss["ops"][0]["attrs"]["value"]=0
            if change=="branch":entry["term"]["then"]["target"]="miss"
            with self.assertRaises(ValueError):emit_arm64_copy4_leaf_object(json.dumps(d).encode(),target=TARGETS[0])
        with self.assertRaises(ValueError):emit_arm64_copy4_leaf_object(self.raw,target="aarch64-unknown-linux-gnu")
        self.assertNotIn("arm64-hosted-guarded-disjoint-four-byte-copy-leaf",build_profiles())

    def test_proof_gated_output(self):
        with tempfile.TemporaryDirectory() as root:
            out=Path(root)/"copy.o";r=build_arm64_copy4_leaf_object(self.raw,out,target=TARGETS[0])
            self.assertTrue(r["ok"]);self.assertEqual(sha256(out.read_bytes()).hexdigest(),r["artifact_sha256"])
            with self.assertRaises(Copy4Rejected):build_arm64_copy4_leaf_object(self.raw,out,target=TARGETS[0])
            reject=Path(root)/"reject.o"
            with patch("hepta.hia_arm64_copy4_leaf.validate_arm64_copy4_leaf_object",return_value={"ok":False}):
                with self.assertRaises(Copy4Rejected):build_arm64_copy4_leaf_object(self.raw,reject,target=TARGETS[0])
            self.assertFalse(reject.exists())

    def test_original_HIA_owned_Core_two_distinct_owners_copy_range_and_drop(self):
        head='\nfn owned_copy4_probe(si:usize,di:usize) -> (u32,u8,u8,u8,u8) effects(alloc,read,write,trap) entry(entry)\nblock entry(si:usize,di:usize)\n'
        ops=['  n:usize = const() {"value":4}']
        for j in range(4):
            ops.extend((f'  i{j}:usize = const() {{"value":{j}}}',f'  a{j}:u8 = const() {{"value":{17+j*17}}}',f'  b{j}:u8 = const() {{"value":{101+j*17}}}'))
        ops+=['  src:buffer = buffer.new(n)','  sm:mutbuf = borrow.mut(src)']
        ops += [f'  _ = buffer.store(sm,i{j},a{j})' for j in range(4)]
        ops+=['  _ = loan.end(sm)','  dst:buffer = buffer.new(n)','  dm:mutbuf = borrow.mut(dst)']
        ops += [f'  _ = buffer.store(dm,i{j},b{j})' for j in range(4)]
        ops+=['  sr:readbuf = borrow.read(src)','  status:u32 = call(sr,dm,si,di) {"function":"copy4"}',
              '  _ = loan.end(sr)','  _ = loan.end(dm)','  dr:readbuf = borrow.read(dst)']
        ops += [f'  d{j}:u8 = buffer.load(dr,i{j})' for j in range(4)]
        ops+=['  _ = loan.end(dr)','  _ = owner.drop(src)','  _ = owner.drop(dst)','  ret(status,d0,d1,d2,d3)','end']
        program=assemble_program(SOURCE.read_text()+head+'\n'.join(ops)+'\n')
        count=0
        for si in (0,1,4,MAX64):
            for di in (0,1,4,MAX64):
                ok=si==0 and di==0
                want=[17,34,51,68] if ok else [101,118,135,152]
                report=execute_program(program,"owned_copy4_probe",[si,di])
                self.assertEqual(report["result"],[0 if ok else 256,*want])
                self.assertEqual(report["resources"]["live_owners"],0)
                self.assertEqual(report["resources"]["live_local_loans"],0)
                count+=1
        self.assertEqual(count,16)

    @unittest.skipUnless(platform.system()=="Linux" and platform.machine()=="x86_64" and shutil.which("cc"),
                         "original actual Linux x64 borrowed-byte ABI")
    def test_original_x64_actual_full_caller_bytes_and_alias_status_precedence(self):
        from hepta.hia_program_native import build_program_machine
        with tempfile.TemporaryDirectory() as root:
            so=Path(root)/"original.so"
            receipt=build_program_machine(self.checked,so,linker="cc",foreign_buffer_exports=(("copy4",4096),))
            self.assertTrue(receipt["claims"]["foreign_buffer_entrypoints_exposed"])
            lib=ctypes.CDLL(str(so));fn=lib.copy4;fn.restype=ctypes.c_uint64
            fn.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint64]
            orig=b"L"+backing()+b"R";counts={}
            for case in inputs():
                so,sl,do,dl,si,di=case
                actual=ctypes.create_string_buffer(orig);expected=bytearray(actual.raw);p=ctypes.addressof(actual)+1
                status=expectation(case)
                if status==0:expected[1+do+di:1+do+di+4]=expected[1+so+si:1+so+si+4]
                self.assertEqual(fn(None if so<0 else p+so,sl,None if do<0 else p+do,dl,si,di),status,case)
                self.assertEqual(actual.raw,bytes(expected),case);counts[status]=counts.get(status,0)+1
            self.assertEqual(sum(counts.values()),192)
            self.assertEqual(counts,{0:26,256:88,1<<32:27,2<<32:21,4<<32:30})
            self.assertEqual(set(counts),{0,256,1<<32,2<<32,4<<32})
