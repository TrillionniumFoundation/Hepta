"""Explicit source/frame-format controls; these do not qualify any native product."""
import copy,struct,unittest
from pathlib import Path
import wrapper_profile as p

def frame(preflight=0,syntax=100,core=0,status=0,argv=(b"child",b"--agent-compact"),exit_code=0):
    samples={0:9,1:preflight}
    if preflight==0:
        samples.update({2:9,3:syntax})
        if 0<syntax<=16_777_216:
            samples.update({4:9,5:core})
            if core==0:samples.update({6:9,7:100})
        samples.update({8:9,9:status})
    if (status==1 if preflight==0 else True) and argv==(b"child",):
        samples.update({10:9,11:198})
    mask=sum(1<<i for i in samples)
    result=bytearray(832)
    struct.pack_into("<8Q",result,0,int.from_bytes(p.FRAME_MAGIC,"little"),1,832,mask,exit_code,0,12,0)
    for i,rax in samples.items():
        struct.pack_into("<8Q",result,64+i*64,10,i*10000,0,i*10,0,i*2,rax,i)
    return bytes(result)

class WrapperSourceAndFrameControls(unittest.TestCase):
    def decode(self,raw,exit_code=0,argv=(b"child",b"--agent-compact"),prefix=b""):
        return p.decode_frame(prefix+raw,prefix,exit_code,argv)
    def test_01_complete_source_and_inverse(self):
        original=(Path(__file__).parent/"original-wrapper.S").read_bytes()
        candidate=p.source(original)
        self.assertEqual(p.pin(candidate),p.CANDIDATE)
        current=candidate.decode()
        for edit in reversed(p.EDITS):
            self.assertEqual(current.count(edit["after"]),1)
            current=current.replace(edit["after"],edit["before"])
        self.assertEqual(current.encode(),original)
    def test_02_source_same_length_change_refused(self):
        original=(Path(__file__).parent/"original-wrapper.S").read_bytes()
        with self.assertRaises(ValueError):p.source(bytes([original[0]^1])+original[1:])
        with self.assertRaises(ValueError):p.source(original+b"\n")
    def test_03_complete_compact_positive(self):
        result=self.decode(frame())
        self.assertEqual(len(result["stages"]),5)
        self.assertFalse(result["native_qualification"])
        self.assertTrue(result["original_stderr_prefix_equal"])
    def test_04_complete_ordinary_positive(self):
        result=self.decode(frame(argv=(b"child",)),argv=(b"child",))
        self.assertEqual(len(result["stages"]),5)
    def test_05_preflight_refusal_formatter(self):
        result=self.decode(frame(preflight=1,exit_code=2,argv=(b"child",)),2,(b"child",))
        self.assertEqual([r["name"] for r in result["stages"]],["source_preflight","diagnostic_formatter"])
    def test_06_preflight_refusal_compact(self):
        result=self.decode(frame(preflight=1,exit_code=2),2)
        self.assertEqual([r["name"] for r in result["stages"]],["source_preflight"])
    def test_07_syntax_refusal_path(self):
        result=self.decode(frame(syntax=0,status=1,exit_code=2,argv=(b"child",)),2,(b"child",))
        self.assertEqual([r["name"] for r in result["stages"]],
                         ["source_preflight","syntax","presentation_and_hashing","diagnostic_formatter"])
    def test_08_core_refusal_skips_canonical(self):
        result=self.decode(frame(core=7,status=1,exit_code=2,argv=(b"child",)),2,(b"child",))
        self.assertNotIn("canonicalization",[r["name"] for r in result["stages"]])
    def test_09_header_error_or_wrong_exit_refused(self):
        for offset,value in ((0,0),(8,2),(16,831),(32,2),(40,1),(48,11),(56,1)):
            with self.subTest(offset=offset):
                raw=bytearray(frame());struct.pack_into("<Q",raw,offset,value)
                with self.assertRaises(ValueError):self.decode(bytes(raw))
    def test_10_original_stderr_full_prefix(self):
        self.assertTrue(self.decode(frame(),prefix=b"original stderr\n")["original_stderr_prefix_equal"])
        with self.assertRaises(ValueError):p.decode_frame(b"wrong\n"+frame(),b"original\n",0,(b"child",))
        for raw in (frame()[:-1],frame()+b"\0",frame()+frame()):
            with self.assertRaises(ValueError):self.decode(raw)
    def test_11_missing_pair_and_extra_stage_refused(self):
        for mask in ((1<<10)-2,(1<<12)-1):
            raw=bytearray(frame());struct.pack_into("<Q",raw,24,mask)
            with self.assertRaises(ValueError):self.decode(bytes(raw))
    def test_12_unvisited_bytes_and_bad_ordinal_refused(self):
        for offset,value in ((64+10*64,1),(64+3*64+56,4)):
            raw=bytearray(frame());struct.pack_into("<Q",raw,offset,value)
            with self.assertRaises(ValueError):self.decode(bytes(raw))
    def test_13_clock_and_usage_bounds_refused(self):
        for offset,value in ((64+8,1_000_000_000),(64+24,1_000_000),(64+40,1_000_000)):
            raw=bytearray(frame());struct.pack_into("<Q",raw,offset,value)
            with self.assertRaises(ValueError):self.decode(bytes(raw))
    def test_14_clock_and_cpu_backwards_refused(self):
        for offset,value in ((64+3*64+8,0),(64+3*64+24,0),(64+3*64+40,0)):
            raw=bytearray(frame());struct.pack_into("<Q",raw,offset,value)
            with self.assertRaises(ValueError):self.decode(bytes(raw))
    def test_15_wrong_selected_argv_refused(self):
        for argv in ((),(b"other",),(b"child",b"--publish"),(b"child",b"--agent-compact",b"extra")):
            with self.assertRaises(ValueError):self.decode(frame(),argv=argv)
    def test_16_u64_return_values_are_exact_strings(self):
        raw=bytearray(frame())
        struct.pack_into("<Q",raw,64+2*64+48,(1<<64)-1)
        result=self.decode(bytes(raw))
        self.assertEqual(result["raw_records"][2]["original_rax"],str((1<<64)-1))

if __name__=="__main__":
    unittest.main(verbosity=2)
