"""Source and transition controls; this file executes no native exporter."""
from __future__ import annotations
import ast
import json
from pathlib import Path
import struct
import unittest
from tools import generate_hia_cold_source_export as original
from tools import generate_hia_cold_source_export_batched_sync as generated
from tools import hia_cold_source_export_batched_sync as profile

def model(source):
    def store(view, offset, value):
        if not 0 <= offset < len(view):raise IndexError(offset)
        view[offset] = value & 255
    def word(view, offset):
        if not 0 <= offset <= len(view)-8:raise IndexError(offset)
        return struct.unpack_from("<Q", view, offset)[0]
    def fill(view, offset, count, value):
        if not 0 <= offset <= len(view) or not 0 <= count <= len(view)-offset:raise IndexError(offset)
        view[offset:offset+count] = bytes([value & 255]) * count
    namespace={"readbuf":bytes,"mutbuf":bytearray,"u64":int,"u32":int,
        "length":len,"byte":lambda view,offset:view[offset],"store":store,
        "word_load":word,"fill_range":fill,"choose":lambda condition,a,b:a if condition else b}
    exec(compile(source,"<source-transition-model>","exec",dont_inherit=True),namespace)
    return namespace

def state(mode=0, count=3):
    s=bytearray(128);o=bytearray(128);w=bytearray(4194304)
    def setword(at,value):struct.pack_into("<Q",w,at,value)
    struct.pack_into("<Q",s,8,mode);struct.pack_into("<Q",s,24,4)
    struct.pack_into("<Q",s,48,count)
    setword(1600024,1000);setword(1600456,7);setword(600000,9)
    setword(1600032,1);setword(1600416,1)
    struct.pack_into("<I",w,1224,0o100400);struct.pack_into("<I",w,1228,1000)
    return s,o,w

def call(ns, name, state, phase, r=0):
    s,o,w=state
    code=ns[name](s,o,w,phase,r)
    return code,struct.unpack_from("<8Q",o),struct.unpack_from("<Q",w,0)[0]

class BatchedSyncControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old_source=original.source();cls.new_source=profile.transform(cls.old_source)
        cls.old=model(cls.old_source);cls.new=model(cls.new_source)

    def test_complete_original_source_inverse(self):
        self.assertEqual(profile.restore(self.new_source),self.old_source)
        self.assertEqual(profile.pin(self.old_source.encode()),profile.PARENT_SOURCE)

    def test_complete_core_and_retained_hia(self):
        raw,proof=generated.rendered()
        self.assertEqual(raw,(generated.ROOT/generated.OUTPUT).read_bytes())
        self.assertEqual(profile.pin((generated.ROOT/"examples/hia_bootstrap/cold_source_export.hepta").read_bytes()),profile.PARENT_HIA)
        self.assertEqual(proof["changed_functions"],["files","walk"])
        self.assertTrue(proof["whole_original_core_reconstructed"])
        self.assertEqual(proof["functions"],30)

    def test_all_unrelated_functions_are_exact(self):
        a,b=profile.functions(self.old_source),profile.functions(self.new_source)
        self.assertEqual(list(a),list(b))
        self.assertEqual([name for name in a if a[name]!=b[name]],["files","walk"])
        for name in a:
            if name not in profile.CHANGED_FUNCTIONS:self.assertEqual(a[name],b[name])

    def test_unrelated_source_mutation_refused(self):
        changed=self.new_source.replace("depth > 255","depth > 254",1)
        with self.assertRaises(ValueError):profile.restore(changed)

    def test_missing_sync_and_late_close_mutations_refused(self):
        for needle,replacement in (("1009, 74","1009, 3"),("phase == 1009","phase == 1010"),
                                   ("get(w, 1600456), 0, 0, 0, 0, 0, 0)","get(w, 1600152), 0, 0, 0, 0, 0, 0)")):
            with self.subTest(needle=needle),self.assertRaises(ValueError):
                profile.restore(self.new_source.replace(needle,replacement,1))

    def test_copy_sync_is_only_deferred_to_the_guarded_traversal(self):
        old=call(self.old,"files",state(),47);new=call(self.new,"files",state(),47)
        self.assertEqual((old[0],old[1][0],old[2]),(1,74,48))
        self.assertEqual((new[0],new[2]),(4,48))

    def test_failed_chmod_is_still_refused_before_hash(self):
        for ns in (self.old,self.new):
            code,words,phase=call(ns,"files",state(),47,(1<<64)-5)
            self.assertEqual((code,words[0],words[1],phase),(1,60,74,99999))

    def test_mode_one_regular_file_transition_unchanged(self):
        a,b=state(1),state(1)
        self.assertEqual(call(self.old,"walk",a,1003),call(self.new,"walk",b,1003))
        self.assertEqual(a,b)

    def test_each_file_sync_has_the_actual_guarded_descriptor(self):
        q=state()
        code,words,phase=call(self.new,"walk",q,1003)
        self.assertEqual((code,words[0],words[1],phase),(1,74,7,1009))
        code,words,phase=call(self.new,"walk",q,1009)
        self.assertEqual((code,words[0],words[1],phase),(1,3,7,1004))

    def test_wrong_mode_and_wrong_uid_are_refused_before_sync(self):
        for offset,value in ((1224,0o100600),(1228,1001)):
            q=state();struct.pack_into("<I",q[2],offset,value)
            code,words,phase=call(self.new,"walk",q,1003)
            self.assertEqual((code,words[0],words[1],phase),(1,60,65,99999))

    def test_file_count_guard_still_precedes_sync(self):
        q=state(count=0)
        code,words,phase=call(self.new,"walk",q,1003)
        self.assertEqual((code,words[0],words[1],phase),(1,60,65,99999))

    def test_sync_failure_never_reaches_a_success_write(self):
        q=state()
        self.assertEqual(call(self.new,"walk",q,1003)[2],1009)
        code,words,phase=call(self.new,"walk",q,1009,(1<<64)-5)
        self.assertEqual((code,words[0],words[1],phase),(1,60,74,99999))

    def test_all_file_and_directory_syncs_precede_first_receipt_byte(self):
        q=state();events=[]
        for i in range(3):
            struct.pack_into("<Q",q[2],1600456,7+i)
            for phase in (1003,1009,1004):
                code,words,next_phase=call(self.new,"walk",q,phase)
                if code==1:events.append((words[0],words[1]))
        for phase in (1001,1005,1007):
            code,words,next_phase=call(self.new,"walk",q,phase)
            self.assertEqual(code,1);events.append((words[0],words[1]))
        self.assertEqual(events,[(74,7),(3,7),(74,8),(3,8),(74,9),(3,9),(74,9),(74,4),(1,1)])
        self.assertEqual(bytes(q[2][18000:18008]),b"HIASXR01")
        self.assertEqual(struct.unpack_from("<Q",q[2],18016)[0],3)
        code,words,phase=call(self.new,"walk",q,1008,17)
        self.assertEqual((code,words[0],words[2],words[3]),(1,1,18017,111))
        code,words,phase=call(self.new,"walk",q,1008,111)
        self.assertEqual((code,words[0],words[1]),(1,60,0))

    def test_directory_sync_failures_are_still_terminal(self):
        for phase in (1005,1007):
            for ns in (self.old,self.new):
                code,words,next_phase=call(ns,"walk",state(),phase,(1<<64)-5)
                self.assertEqual((code,words[0],words[1],next_phase),(1,60,74,99999))

    def test_partial_copy_has_no_resume_or_success_checkpoint(self):
        for ns in (self.old,self.new):
            code,words,phase=call(ns,"admit",state(),8,(1<<64)-17)
            self.assertEqual((code,words[0],words[1],phase),(1,60,74,99999))
        q=state()
        for phase in (1003,1009,1004):
            code,words,next_phase=call(self.new,"walk",q,phase)
            self.assertFalse(code==1 and words[0]==1)
        code,words,phase=call(self.new,"walk",q,1005)
        self.assertEqual((code,words[0],words[1]),(1,60,65))

if __name__=="__main__":
    unittest.main()
