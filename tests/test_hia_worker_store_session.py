"""Private Store-session policy and custody boundaries.

These synthetic observation tests do not replace the actual Store, syscall
adapter or installed bootstrap controls. Existing entry modes remain present.
"""
from __future__ import annotations
import copy
import struct
import unittest
from unittest.mock import patch
from pathlib import Path
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_worker_input_flow as discovery
from tools import generate_hia_worker_bootstrap_flow as bootstrap
from tools import generate_hia_worker_flow_packer as packer

ROOT = Path(__file__).resolve().parents[1]
BAD = 0xfffffffd

def put(data, at, value):
    struct.pack_into('<Q', data, at, value)
def word(data, at):
    return struct.unpack_from('<Q', data, at)[0]
def policy(source):
    def store(raw, at, value):
        raw[at] = value
    scope = {'length': len, 'byte': lambda raw, at: raw[at], 'store': store,
             'choose': lambda condition, yes, no: yes if condition else no}
    exec(compile('from __future__ import annotations\n' + source, '<session-policy>', 'exec'), scope)
    return scope

def authored_policy(module, **kwargs):
    constants={}
    original=module.flow_source
    def capture(source,controls,values):
        constants.update(values)
        return original(source,controls,values)
    with patch.object(module,'flow_source',side_effect=capture):
        code=module.program(**kwargs)
    scope=policy(code)
    scope.update(constants)  # Fixture coordinates; program constants are inlined.
    return scope
def identity():
    raw = bytearray(192)
    values = {
        0: 1, 8: 2, 16: 1000, 24: 0o40700,
        32: 1, 40: 2, 48: 1000, 56: 0o40700,
        64: 15, 72: 100, 80: 1000, 88: 0o10600, 96: 0, 104: 0, 112: 0,
        120: 15, 128: 101, 136: 1000, 144: 0o10600, 152: 1, 160: 0, 168: 4,
        176: 1000, 184: 4,
    }
    for at, value in values.items(): put(raw, at, value)
    return raw
def entry(scope, *, shared=True, phase=1):
    raw = bytearray(368)
    for at, value in ((0,scope['ENTRY']),(8,16),(16,40),(24,97),(32,phase),(40,0)):
        put(raw,at,value)
    for n in range(6):
        for off,v in ((0,30+n),(8,15),(16,0o100000),(24,1000),(32,0x464c457f)):
            put(raw,64+n*40+off,v)
    if shared:
        for at,value in ((48,40),(56,256),(304,41),(312,42),(320,43),(328,scope['SESSION_ENTRY_MAGIC'])):
            put(raw,at,value)
    elif phase==8:
        put(raw,48,40);put(raw,56,121)
    return raw
def observation(work, payload=b'', *, fd=0, extent=None, offset=0, status=0):
    raw = bytearray(64+len(payload))
    if extent is None: extent=len(payload)
    for at,value in ((0,int.from_bytes(b'HIADFO01','little')),(8,word(work,8)),(16,word(work,16)),
                     (24,status),(32,fd),(40,extent),(48,offset),(56,len(payload))):
        put(raw,at,value)
    raw[64:] = payload
    return raw
def control(scope, *, request=0, generation=7, mode=2):
    raw=bytearray(256)
    for at,value in ((0,scope['SESSION_MAGIC']),(8,1),(16,request),(24,generation),(32,mode),(40,41),(48,42),(56,43)):
        put(raw,at,value)
    raw[64:]=identity()
    return raw

class DiscoverySessionPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scope=authored_policy(discovery,discovery=True)
    def call(self, raw, work):
        out=bytearray(b'\xa5'*2048);before=bytes(raw)
        rc=self.scope['input_flow'](raw,out,work)
        self.assertEqual(bytes(raw),before)
        return rc,out
    def ready_control(self, raw=None):
        work=bytearray(4096)
        rc,out=self.call(entry(self.scope),work)
        self.assertEqual(word(out,16),2)
        self.assertEqual((word(out,64),word(out,72),word(out,80)),(40,0,256))
        rc,out=self.call(observation(work,control(self.scope) if raw is None else raw,fd=40),work)
        return work,rc,out
    def test_ordinary_input_bytes_and_legacy_discovery_modes_remain(self):
        self.assertEqual(render_assembly(discovery.document(discovery.program(),discovery.SOURCE.stem)).encode(),
                         (ROOT/discovery.SOURCE).read_bytes())
        for phase in (1,2,8):
            work=bytearray(4096)
            rc,out=self.call(entry(self.scope,shared=False,phase=phase),work)
            self.assertEqual((word(out,16),word(out,24)),(6,0))
    def test_shared_entry_captures_record_before_starting_only_effect(self):
        work,rc,out=self.ready_control()
        self.assertEqual(word(out,16),29)
        self.assertEqual((word(out,144),word(out,160),word(out,168)),(41,42,43))
        rc,out=self.call(observation(work,identity(),fd=43),work)
        self.assertEqual((word(out,16),word(out,24),word(out,176)),(6,5,1))
        self.assertEqual((word(work,32),word(work,40),word(work,48),word(work,56),word(work,64)),(41,42,7,0,2))
    def test_shared_entry_rejects_alias_invalid_fds_and_other_phase(self):
        cases=[(48,0),(56,255),(304,40),(312,41),(320,30),(320,1<<31)]
        for at,value in cases:
            with self.subTest(at=at,value=value):
                raw=entry(self.scope);put(raw,at,value)
                self.assertEqual(self.call(raw,bytearray(4096))[0],BAD)
        for phase in (0,3,8):
            self.assertEqual(self.call(entry(self.scope,phase=phase),bytearray(4096))[0],BAD)
    def test_record_sequence_generation_mode_and_capabilities_are_exact(self):
        cases=[(0,0),(8,2),(16,1),(32,0),(32,3),(40,42),(48,41),(56,44),
               (64+32,2),(64+80,1001),(64+96,1),(64+104,1),(64+112,1),
               (64+128,100),(64+152,0),(64+160,1),(64+168,12),(64+184,0),
               (16,18446744073709551580)]
        for at,value in cases:
            with self.subTest(at=at,value=value):
                raw=control(self.scope);put(raw,at,value)
                self.assertEqual(self.ready_control(raw)[1],BAD)
        raw=control(self.scope,request=12,mode=1)
        work,rc,out=self.ready_control(raw)
        self.assertEqual(word(out,16),29)
        self.assertEqual(word(work,56),12)
    def test_before_and_after_identity_refuse_cross_root_pipe_replacement_and_eof(self):
        for closing in (False,True):
            for at,value in ((0,2),(8,3),(24,0o40722),(40,3),(72,102),(104,1),(112,16),
                             (128,102),(136,1001),(160,1),(168,12)):
                with self.subTest(closing=closing,at=at):
                    work,_,_=self.ready_control()
                    if closing: put(work,0,self.scope['SESSION_CLOSED'])
                    raw=identity();put(raw,at,value)
                    self.assertEqual(self.call(observation(work,raw,fd=43),work)[0],BAD)
    def test_completed_session_publishes_original_receipt_inside_exact_envelope(self):
        work,_,_=self.ready_control()
        put(work,0,self.scope['SESSION_CLOSED'])
        put(work,56,6);put(work,48,8);put(work,128,55)
        rc,out=self.call(observation(work,identity(),fd=43),work)
        self.assertEqual((rc,word(out,16),word(out,40),word(out,48)),(568,3,1,56))
        self.assertEqual(tuple(word(out,512+i*8) for i in range(7)),
                         (self.scope['SESSION_RESULT'],6,8,200,self.scope['RESULT'],176,0))
        self.assertEqual(tuple(word(out,n) for n in (64,72,80)),(55,48,176))

class BootstrapSessionPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.scope=authored_policy(bootstrap)
    def work(self,state,op):
        w=bytearray(4096)
        for at,value in ((0,self.scope[state]),(8,1),(16,op),
                         (self.scope['ROOT_FD'],43),(self.scope['ROOT_DEVICE'],1),
                         (self.scope['ROOT_INODE'],2),(self.scope['PACK_FD'],44),
                         (self.scope['SESSION_REPLY'],41),(self.scope['SESSION_COMMAND'],42),
                         (self.scope['SESSION_GENERATION'],7),(self.scope['SESSION_MODE'],2)):
            put(w,at,value)
        for n in range(11): put(w,self.scope['ROLE_BASE']+n*8,60+n)
        return w
    def call(self,raw,w):
        o=bytearray(b'\xa5'*2048);before=bytes(raw)
        rc=self.scope['bootstrap'](raw,o,w)
        self.assertEqual(bytes(raw),before)
        return rc,o
    def test_bootstrap_starts_one_original_store_and_uses_original_ready_role(self):
        w=self.work('SESSION_STARTED',6)
        rc,o=self.call(observation(w,struct.pack('<2Q',41,42)),w)
        self.assertEqual((word(o,16),word(o,144),word(o,176)),(7,80,0))
        self.assertEqual(word(o,152),10_000_000_000)
        rc,o=self.call(observation(w,b'\0'*80),w)
        self.assertEqual((word(o,16),word(o,24),word(o,48)),(1,6,80))
    def test_parent_seals_complete_identity_and_carries_only_bound_capabilities(self):
        w=self.work('SESSION_OBSERVED',29)
        rc,o=self.call(observation(w,identity(),fd=43),w)
        self.assertEqual((rc,word(o,16),word(o,48)),(768,11,256))
        self.assertEqual(o[512:768],control(self.scope))
        rc,o=self.call(observation(w,b'\0'*64,fd=50,extent=256),w)
        self.assertEqual((word(o,16),word(o,24),word(o,32)),(1,3,14))
        self.assertEqual([word(o,192+n*16+8) for n in range(10,14)],[50,41,42,43])
        self.assertEqual([word(o,192+n*16) for n in range(10,14)],[4,4,4,4])
    def test_parent_rejects_cross_root_and_changed_saved_identity(self):
        for saved in (False,True):
            for at,value in ((0,2),(8,3),(40,3),(104,1),(112,16),(128,100),(160,1),(168,12)):
                with self.subTest(saved=saved,at=at):
                    w=self.work('SESSION_OBSERVED',29)
                    if saved:
                        put(w,self.scope['SESSION_BOUND'],1)
                        w[self.scope['SESSION_IDENTITY']:self.scope['SESSION_IDENTITY']+192]=identity()
                    raw=identity();put(raw,at,value)
                    self.assertEqual(self.call(observation(w,raw,fd=43),w)[0],BAD)
    def test_parent_preserves_original_receipt_bytes_and_requires_bounded_progress(self):
        # Exact successful original effect paths: k=0,1,2 INSERT attempts.
        # Each attempt adds INSERT + mandatory LOOKUP, hence six wire commands.
        cases = (
            (False,2,7,True),(False,8,8,True),(False,14,8,True),
            (False,0,7,False),(False,1,7,False),(False,3,7,False),
            (False,5,7,False),(False,11,8,False),(False,17,8,False),
            (False,20,8,False),(False,2,8,False),(False,8,9,False),
            (True,5,7,True),(True,5,8,True),(True,11,9,True),(True,17,9,True),
            (True,2,7,False),(True,8,8,False),(True,14,8,False),
            (True,23,9,False),(True,5,9,False),(True,11,10,False))
        for mode in (2,1):
          for profile,request,generation,accepted in cases:
            if mode == 1: request += 1
            with self.subTest(mode=mode,profile=profile,request=request,generation=generation):
                w=self.work('RETAINED',1)
                put(w,self.scope['SESSION_MODE'],mode)
                put(w,self.scope['DOC_TABLE']+24,1 if profile else 0)
                raw=bytearray(64)
                for at,value in ((0,self.scope['SESSION_RESULT']),(8,request),(16,generation),
                                 (24,200),(32,self.scope['DOCUMENT_RECEIPT']),(40,176),(48,0)):
                    put(raw,at,value)
                rc,o=self.call(observation(w,raw,fd=50,extent=232),w)
                if not accepted: self.assertEqual(rc,BAD);continue
                self.assertEqual(word(o,16),11)
                self.assertEqual(tuple(word(o,n) for n in (88,96,104)),(50,32,200))
                self.assertEqual(word(w,self.scope['RECEIPT_EXPECTED']),272)
    def test_store_is_finished_before_metadata_and_errors_cannot_publish(self):
        w=self.work('ACCUMULATED',11)
        put(w,self.scope['ORDINAL'],self.scope['MANIFEST_SLOT'])
        put(w,self.scope['RECEIPT_EXPECTED'],272)
        rc,o=self.call(observation(w,b'\0'*64,fd=50,extent=272),w)
        self.assertEqual((word(o,16),word(o,176)),(8,0))
        self.assertEqual(word(o,152),10_000_000_000)
        failed=copy.deepcopy(w)
        self.assertEqual(self.call(observation(failed,status=9),failed)[0],BAD)
        rc,o=self.call(observation(w),w)
        self.assertEqual((word(o,16),word(o,24)),(1,2))

if __name__=='__main__': unittest.main()
