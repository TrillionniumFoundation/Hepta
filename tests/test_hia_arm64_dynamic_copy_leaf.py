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
from hepta.hia_arm64_dynamic_copy_leaf import emit_arm64_dynamic_copy_leaf_object
from hepta.hia_arm64_dynamic_copy_leaf_validation import validate_arm64_dynamic_copy_leaf_object, DynamicCopyRejected
from hepta.hia_core_api import build_arm64_dynamic_copy_leaf_object, build_profiles
from hepta.hia_program import execute_program

SOURCE=Path(__file__).parent/"fixtures/hia_arm64_dynamic_copy_leaf/copy_dynamic.hepta"
TARGETS=("arm64-apple-macos13","aarch64-linux-android")
MAX64=(1<<64)-1
N=65534

def inputs():
    rows=[]
    for n in range(65):
        rows.extend(((16,128,8208,129,3,5,n),(16,64,8208,65,64-n,65-n,n),
                     (8208,64,16,64,64-n,64-n,n),(16,64,8208,65,65-n,65-n,n),
                     (16,64,8208,65,64-n,66-n,n),(16,64,17,64,0,0,n)))
    rows.extend(((16,64,80,64,0,0,64),(80,64,16,64,0,0,64),(16,64,79,64,0,0,0),
                 (16,64,79,64,64,64,0),(16,64,80,64,64,64,0),
                 (16,128,8208,128,0,0,65),(16,128,8208,128,0,0,MAX64),
                 (16,128,8208,128,MAX64,0,0),(16,128,8208,128,0,MAX64,0),
                 (-1,0,-1,0,0,0,0),(-1,0,16,64,0,64,0),(16,64,-1,0,64,0,0),
                 (-1,0,16,64,0,0,1),(16,64,-1,0,0,0,1),(-1,1,16,64,0,0,0),
                 (16,64,-1,1,0,0,0),(-1,1,-1,4097,0,0,0),(-1,4097,-1,1,0,0,0),
                 (16,4097,8208,64,0,0,64),(16,64,8208,4097,0,0,64),(16,64,16,64,0,0,65),
                 (16,64,16,0,64,0,0),(16,0,16,64,0,64,0)))
    return tuple(dict.fromkeys(rows))

def expectation(case):
    so,sl,do,dl,si,di,n=case
    for offset,length in ((so,sl),(do,dl)):
        if length>4096:return 1<<32
        if length and offset<0:return 2<<32
    if sl and dl and so<do+dl and do<so+sl:return 4<<32
    return 0 if n<=64 and si<=sl and di<=dl and n<=sl-si and n<=dl-di else 256

def backing():
    # Source/destination offsets intentionally exercise different byte values;
    # include high-page dependency so disjoint offset 8192 differs.
    return bytes((i*137+(i//256)*53+23)&255 for i in range(N))

class Arm64DynamicCopyLeafTests(unittest.TestCase):
    def setUp(self):
        env=patch.dict(os.environ,{k:v for k,v in os.environ.items() if not k.startswith("HEPTA_HIA_")},clear=True)
        env.start();self.addCleanup(env.stop)
        self.checked=assemble_program(SOURCE.read_bytes());self.raw=self.checked.canonical_bytes

    def test_exact_supplied_object_full_copy_proof(self):
        texts=[]
        for target in TARGETS:
            obj,b=emit_arm64_dynamic_copy_leaf_object(self.raw,target=target)
            with patch("hepta.hia_arm64_dynamic_copy_leaf.emit_arm64_dynamic_copy_leaf_object",side_effect=AssertionError("must not reemit")):
                p=validate_arm64_dynamic_copy_leaf_object(self.raw,obj,target=target)
            self.assertTrue(p["ok"],p.get("error"))
            self.assertEqual(p["object_binding"],b["object_binding"])
            self.assertEqual([r["result"] for r in p["obligations"]],["unsat"]*12)
            self.assertEqual(p["symbolic_prefix_return_or_loop_paths"],67)
            self.assertEqual(p["loop_layout"],{"start":128,"read_loop":148,"write_loop":180,"restore":208,"success":212,"tail":220,"scratch_bytes":64})
            self.assertEqual(p["decoded_words"],63)
            self.assertEqual(p["count_cap"],64)
            for r in p["obligations"]:self.assertEqual(sha256(r["smt2"].encode()).hexdigest(),r["smt2_sha256"])
            self.assertEqual(p["checker_before"],p["checker_after"]);self.assertEqual(p["solver_before"],p["solver_after"])
            for k in ("re_emission_used","whole_abi_proved","pointer_liveness_or_exclusive_ownership_proved","native_execution_observed","loaded_image_checked","execution_authorized"):self.assertFalse(p["scope"][k])
            self.assertTrue(p["claims"]["bounded_two_loops_each_at_most_64_iterations"])
            self.assertEqual(b["object_binding"]["relocations"],[])
            self.assertEqual(b["object_binding"]["imports"],[])
            texts.append(b["text_sha256"])
        self.assertEqual(texts[0],texts[1])

    def test_valid_prefix_mutations_refuted(self):
        for target in TARGETS:
            obj,b=emit_arm64_dynamic_copy_leaf_object(self.raw,target=target);at=b["object_binding"]["text_file_offset"]
            # Change numeric extent/null/alias, count cap and complete
            # variable-count offset/remaining/zero guards, not loops.
            for word,new in ((0,0xf100043f),(6,0xf100047f),(13,0xeb09001f),
                 (15,0xeb0a005f),(17,0xd2c00060),(19,0xf10104df),(21,0xeb03009f),
                 (23,0xeb0100bf),(25,0xcb050029),(26,0xcb04006a),
                 (27,0xeb0a00df),(29,0xeb0900df),(31,0xb40002c5),
                 (55,0xd2802020),(57,0xd2c00040)):
                bad=bytearray(obj);struct.pack_into("<I",bad,at+word*4,new)
                p=validate_arm64_dynamic_copy_leaf_object(self.raw,bytes(bad),target=target)
                self.assertFalse(p["ok"],(word,new))
                self.assertEqual(p["status"],"refuted",(word,new,p.get("error")))

    def test_wrong_scratch_loop_control_and_transfer_refused(self):
        for target in TARGETS:
            obj,b=emit_arm64_dynamic_copy_leaf_object(self.raw,target=target);at=b["object_binding"]["text_file_offset"]
            # Actual byte decoder must reject loop-body or memory/stack
            # structural changes, not silently assume prior producer graph.
            for word,new in ((32,0x8b050009),(34,0xd100c3ff),(35,0x910003ed),
                 (36,0xd280002b),(37,0x8b0b014c),(38,0x3940058d),(39,0x8b0b014c),
                 (40,0x3900018c),(41,0x9100096b),(42,0xeb05017f),
                 (43,0x54ffff63),(44,0xd280002b),(45,0x8b0b012c),(47,0x8b0b01cc),
                 (48,0x3900018c),(49,0x9100096b),(50,0xeb05017f),
                 (51,0x54ffff68),(52,0x9100c3ff),(53,0xd2800020),(54,0xd65f03a0)):
                bad=bytearray(obj);struct.pack_into("<I",bad,at+word*4,new)
                p=validate_arm64_dynamic_copy_leaf_object(self.raw,bytes(bad),target=target)
                self.assertFalse(p["ok"],(word,new))
                self.assertEqual(p["status"],"unsupported",(word,new,p.get("error")))

    def test_exact_source_shape_only(self):
        for change in ("cap","cap_guard","src_offset","dst_offset","remaining","count_guard","combine","operation_count","operand_order","success","sentinel","branch"):
            d=json.loads(self.raw);entry,good,miss=d["functions"][0]["blocks"]
            if change=="cap":entry["ops"][2]["attrs"]["value"]=65
            if change=="cap_guard":entry["ops"][3]["args"].reverse()
            if change=="src_offset":entry["ops"][4]["args"].reverse()
            if change=="dst_offset":entry["ops"][5]["args"].reverse()
            if change=="remaining":entry["ops"][6]["args"].reverse()
            if change=="count_guard":entry["ops"][8]["args"].reverse()
            if change=="combine":entry["ops"][13]["op"]="bool.or"
            if change=="operation_count":good["ops"][0]["args"][4]="si"
            if change=="operand_order":good["ops"][0]["args"][2:4]=reversed(good["ops"][0]["args"][2:4])
            if change=="success":good["ops"][1]["attrs"]["value"]=1
            if change=="sentinel":miss["ops"][0]["attrs"]["value"]=0
            if change=="branch":entry["term"]["then"]["target"]="miss"
            with self.assertRaises(ValueError):emit_arm64_dynamic_copy_leaf_object(json.dumps(d).encode(),target=TARGETS[0])
        with self.assertRaises(ValueError):emit_arm64_dynamic_copy_leaf_object(self.raw,target="aarch64-unknown-linux-gnu")
        self.assertNotIn("arm64-hosted-guarded-bounded-dynamic-disjoint-copy-leaf",build_profiles())

    def test_proof_gated_output(self):
        with tempfile.TemporaryDirectory() as root:
            out=Path(root)/"copy.o";r=build_arm64_dynamic_copy_leaf_object(self.raw,out,target=TARGETS[0])
            self.assertTrue(r["ok"]);self.assertEqual(sha256(out.read_bytes()).hexdigest(),r["artifact_sha256"])
            with self.assertRaises(DynamicCopyRejected):build_arm64_dynamic_copy_leaf_object(self.raw,out,target=TARGETS[0])
            reject=Path(root)/"reject.o"
            with patch("hepta.hia_arm64_dynamic_copy_leaf.validate_arm64_dynamic_copy_leaf_object",return_value={"ok":False}):
                with self.assertRaises(DynamicCopyRejected):build_arm64_dynamic_copy_leaf_object(self.raw,reject,target=TARGETS[0])
            self.assertFalse(reject.exists())

    def test_original_HIA_owned_Core_two_distinct_owners_copy_range_and_drop(self):
        head='\nfn owned_copy_dynamic_probe(si:usize,di:usize,count:usize) -> (u32,u8,u8,u8,u8) effects(alloc,read,write,trap) entry(entry)\nblock entry(si:usize,di:usize,count:usize)\n'
        ops=['  n:usize = const() {"value":4}']
        for j in range(4):
            ops.extend((f'  i{j}:usize = const() {{"value":{j}}}',f'  a{j}:u8 = const() {{"value":{17+j*17}}}',f'  b{j}:u8 = const() {{"value":{101+j*17}}}'))
        ops+=['  src:buffer = buffer.new(n)','  sm:mutbuf = borrow.mut(src)']
        ops += [f'  _ = buffer.store(sm,i{j},a{j})' for j in range(4)]
        ops+=['  _ = loan.end(sm)','  dst:buffer = buffer.new(n)','  dm:mutbuf = borrow.mut(dst)']
        ops += [f'  _ = buffer.store(dm,i{j},b{j})' for j in range(4)]
        ops+=['  sr:readbuf = borrow.read(src)','  status:u32 = call(sr,dm,si,di,count) {"function":"copy_dynamic"}',
              '  _ = loan.end(sr)','  _ = loan.end(dm)','  dr:readbuf = borrow.read(dst)']
        ops += [f'  d{j}:u8 = buffer.load(dr,i{j})' for j in range(4)]
        ops+=['  _ = loan.end(dr)','  _ = owner.drop(src)','  _ = owner.drop(dst)','  ret(status,d0,d1,d2,d3)','end']
        program=assemble_program(SOURCE.read_text()+head+'\n'.join(ops)+'\n')
        tested=0
        for si in (0,1,4,MAX64):
            for di in (0,1,4,MAX64):
                for count in (0,1,2,3,4,5,64,MAX64):
                    ok=count<=64 and si<=4 and di<=4 and count<=4-si and count<=4-di
                    want=[101,118,135,152]
                    if ok:want[di:di+count]=[17,34,51,68][si:si+count]
                    report=execute_program(program,"owned_copy_dynamic_probe",[si,di,count])
                    self.assertEqual(report["result"],[0 if ok else 256,*want])
                    self.assertEqual(report["resources"]["live_owners"],0)
                    self.assertEqual(report["resources"]["live_local_loans"],0)
                    tested+=1
        self.assertEqual(tested,128)

    @unittest.skipUnless(platform.system()=="Linux" and platform.machine()=="x86_64" and shutil.which("cc"),
                         "original actual Linux x64 borrowed-byte ABI")
    def test_original_x64_actual_full_caller_bytes_and_alias_status_precedence(self):
        from hepta.hia_program_native import build_program_machine
        with tempfile.TemporaryDirectory() as root:
            so=Path(root)/"original.so"
            receipt=build_program_machine(self.checked,so,linker="cc",foreign_buffer_exports=(("copy_dynamic",4096),))
            self.assertTrue(receipt["claims"]["foreign_buffer_entrypoints_exposed"])
            lib=ctypes.CDLL(str(so));fn=lib.copy_dynamic;fn.restype=ctypes.c_uint64
            fn.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint64]
            orig=b"L"+backing()+b"R";counts={}
            for case in inputs():
                so,sl,do,dl,si,di,n=case
                actual=ctypes.create_string_buffer(orig);expected=bytearray(actual.raw);p=ctypes.addressof(actual)+1
                status=expectation(case)
                if status==0 and n:expected[1+do+di:1+do+di+n]=expected[1+so+si:1+so+si+n]
                self.assertEqual(fn(None if so<0 else p+so,sl,None if do<0 else p+do,dl,si,di,n),status,case)
                self.assertEqual(actual.raw,bytes(expected),case);counts[status]=counts.get(status,0)+1
            self.assertEqual(sum(counts.values()),413)
            self.assertEqual(counts,{0:203,256:136,1<<32:3,2<<32:3,4<<32:68})
            self.assertEqual(sum(expectation(c)==0 and c[-1]==0 for c in inputs()),9)
            self.assertEqual(sum(c[-1] for c in inputs() if expectation(c)==0),6368)
            self.assertEqual(set(counts),{0,256,1<<32,2<<32,4<<32})
