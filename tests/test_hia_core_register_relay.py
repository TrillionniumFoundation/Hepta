"""Actual HIA controls for the register relay; no cold qualification is inherited."""
from __future__ import annotations
import ctypes
from hashlib import sha256
import json,os,re,struct
from pathlib import Path
import unittest
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools import generate_hia_core_register_relay as author

ROOT=Path(__file__).resolve().parents[1]
S=41943040;L=8388608;W=4096
PHASE=1248;VALUE=1256;CORE_LENGTH=1264;EXPECTED=1280;EXPECTED_HEX=1296
INVALID=0xffffffff;CAPACITY=0xfffffffe;IO=0xfffffffd

class RegisterRelayNativePolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path=Path(os.environ['HIA_REGISTER_RELAY_NATIVE_IMAGE']).resolve(strict=True)
        cls.output=Path(os.environ['HIA_REGISTER_RELAY_NATIVE_EVIDENCE']).absolute()
        cls.output.mkdir(mode=0o700)
        raw=cls.path.read_bytes()
        cls.captured={p:p.read_bytes() for p in (cls.path,ROOT/author.SOURCE,
            ROOT/'tools/generate_hia_core_register_relay.py',ROOT/'tools/hia_core_edit_register_relay.inc',
            ROOT/'tests/fixtures/hia_core_register_relay_before.inc')}
        cls.image=NativeHiaJsonImage(raw,sha256(raw).hexdigest())
        cls.source=ctypes.create_string_buffer(S+L)
        cls.rows=[]

    @classmethod
    def tearDownClass(cls):
        unchanged=all(p.read_bytes()==raw for p,raw in cls.captured.items())
        (cls.output/'observations.json').write_text(json.dumps({
            'schema':'hepta.hia.core-register-relay-native-policy-controls.v1',
            'component_only':True,'whole_cold_qualified':False,'source_and_image_unchanged':unchanged,
            'inputs':{str(p):{'bytes':len(raw),'sha256':sha256(raw).hexdigest()} for p,raw in cls.captured.items()},
            'native_calls':cls.rows},sort_keys=True,indent=2)+'\n')
        if not unchanged:raise AssertionError('native register relay inputs changed')

    def state(self,core=b'{}',plan=b'{}',expected=None):
        ctypes.memmove(self.source,core,len(core))
        ctypes.memmove(ctypes.addressof(self.source)+S,plan,len(plan))
        work=ctypes.create_string_buffer(W)
        struct.pack_into('<Q',work,0,len(plan))
        struct.pack_into('<Q',work,CORE_LENGTH,len(core))
        if expected is not None:
            self.assertEqual(len(expected),64)
            struct.pack_into('<Q',work,EXPECTED,1)
            ctypes.memmove(ctypes.addressof(work)+EXPECTED_HEX,expected,64)
        return work,core,plan

    def call(self,state,output=None,*,source_length=None,work_length=W,output_length=None):
        work,core,plan=state
        phase=struct.unpack_from('<Q',work,PHASE)[0]
        capacity=0 if output is None else len(output)
        if output_length is not None:capacity=output_length
        if source_length is None:source_length=S+len(plan)
        before=bytes(work.raw)
        code=self.image._entry(self.source,source_length,output,capacity,work,work_length)
        self.assertEqual(ctypes.string_at(self.source,len(core)),core)
        self.assertEqual(ctypes.string_at(ctypes.addressof(self.source)+S,len(plan)),plan)
        self.rows.append({'test':self._testMethodName,'phase':phase,'source_bytes':source_length,
            'output_bytes':capacity,'workspace_bytes':work_length,'result':code,
            'before_sha256':sha256(before).hexdigest(),'after_sha256':sha256(work.raw).hexdigest()})
        return code

    def digest(self,work,value):
        self.assertEqual(len(value),32)
        ctypes.memmove(ctypes.addressof(work)+64,value,32)
        struct.pack_into('<Q',work,VALUE,32)

    def packet(self,core,plan,*,expected=None,core_digest=None):
        state=self.state(core,plan,expected)
        work=state[0]
        code=self.call(state)
        if expected is not None:
            self.assertEqual(code,1)
            self.digest(work,sha256(plan).digest())
            self.assertEqual(self.call(state),2)
        else:self.assertEqual(code,2)
        digest=sha256(core).digest() if core_digest is None else core_digest
        self.digest(work,digest)
        self.assertEqual(self.call(state),3)
        size=struct.unpack_from('<Q',work,24)[0]
        self.assertEqual(size,len(core)+len(plan)+70)
        output=ctypes.create_string_buffer(size)
        self.assertEqual(self.call(state,output),4)
        exact=b'['+core+b',"'+digest.hex().encode()+b'",'+plan+b']'
        self.assertEqual(bytes(output.raw),exact)
        return state,output,exact

    def test_full_author_and_original_resource_limits(self):
        self.assertEqual((ROOT/author.SOURCE).read_text(),render_assembly(author.document()))
        old=(ROOT/'tests/fixtures/hia_core_register_relay_before.inc').read_text()
        new=(ROOT/'tools/hia_core_edit_register_relay.inc').read_text()
        self.assertEqual(sha256(old.encode()).hexdigest(),'f74c662fedd9aa30bf44af25b0fd9055e48191656f118423e9888813d746dc3c')
        pattern=r'\.equ (REGISTER_(?:OUTPUT|WORK|ARENA)_N),(\d+)'
        self.assertEqual(dict(re.findall(pattern,old)),dict(re.findall(pattern,new)))
        self.assertNotIn('register_hex_digits:',new)
        self.assertNotIn('write_register_hex:',new)
        self.assertNotIn('stosb',new)
        self.assertNotIn('stosw',new)
        program=author.document()
        self.assertLessEqual(len(program['functions']),128)
        self.assertLessEqual(sum(len(f['blocks']) for f in program['functions']),1536)
        self.assertLessEqual(sum(len(b['ops']) for f in program['functions'] for b in f['blocks']),8192)
        self.assertLessEqual(max(len(f['blocks']) for f in program['functions']),256)
        self.assertLessEqual(len((ROOT/author.SOURCE).read_bytes()),1<<20)

    def test_exact_bytes_for_both_optional_digest_routes_and_all_hex_values(self):
        fixtures=[(b'',b''),(b'{ "x": 3, "z": "\\u00e9" }\n',b'{"order":[3,2,1]}'),
                  ('{"name":"路径"}'.encode(),b'{}'),(bytes(range(256)),bytes(reversed(range(256))))]
        for core,plan in fixtures:
            for selected in (False,True):
                with self.subTest(core=core[:20],selected=selected):
                    self.packet(core,plan,expected=sha256(plan).hexdigest().encode() if selected else None)
        for start in range(0,256,32):
            self.packet(b'{"x":1}',b'{}',core_digest=bytes(range(start,start+32)))

    def test_optional_digest_rejects_wrong_first_last_and_uppercase_before_packet(self):
        plan=b'{"value_registers":{}}';expected=sha256(plan).hexdigest().encode()
        refused=[bytes([expected[0]^1])+expected[1:],expected[:-1]+bytes([expected[-1]^1]),expected.upper()]
        for pin in refused:
            with self.subTest(pin=pin):
                state=self.state(b'{}',plan,pin);self.assertEqual(self.call(state),1)
                self.digest(state[0],sha256(plan).digest())
                self.assertEqual(self.call(state),INVALID)
                self.assertEqual(struct.unpack_from('<Q',state[0],PHASE)[0],1)

    def test_original_hash_failure_and_native_status_mapping(self):
        for phase in (1,2):
            for value in (0,31,33,INVALID,CAPACITY,IO,1<<32,(1<<64)-1):
                state=self.state();struct.pack_into('<Q',state[0],PHASE,phase)
                struct.pack_into('<Q',state[0],VALUE,value)
                self.assertEqual(self.call(state),INVALID)
        for phase,minimum in ((5,80),(7,96)):
            cases={0:INVALID,minimum-1:INVALID,L+1:INVALID,INVALID:INVALID,
                   CAPACITY:CAPACITY,IO:IO,1<<32:IO,(1<<64)-1:IO}
            for value,result in cases.items():
                with self.subTest(phase=phase,value=value):
                    state,output,_=self.packet(b'{}',b'{}')
                    struct.pack_into('<Q',state[0],PHASE,phase)
                    struct.pack_into('<Q',state[0],VALUE,value)
                    struct.pack_into('<Q',state[0],48,80)
                    self.assertEqual(self.call(state,output),result)

    def test_complete_original_action_order_and_output_remains_frozen(self):
        for selected in (False,True):
            state,output,packet=self.packet(b'{"n":12}',b'{"plan":3}',
                expected=sha256(b'{"plan":3}').hexdigest().encode() if selected else None)
            self.assertEqual(self.call(state,output),5)
            struct.pack_into('<Q',state[0],VALUE,80)
            self.assertEqual(self.call(state,output),6)
            self.assertEqual(self.call(state,output),7)
            struct.pack_into('<Q',state[0],VALUE,96)
            self.assertEqual(self.call(state,output),8)
            self.assertEqual(self.call(state,output),9)
            self.assertEqual(self.call(state,output),INVALID)
            self.assertEqual(bytes(output.raw),packet)

    def test_original_layout_sum_boundary_and_minimum_counts(self):
        for schedule,layout,result in ((80,96,8),(L-96,96,8),(80,L-80,8),
                                      (L-95,96,CAPACITY),(80,L-79,CAPACITY),(L,96,CAPACITY)):
            state,output,_=self.packet(b'{}',b'{}')
            self.assertEqual(self.call(state,output),5)
            struct.pack_into('<Q',state[0],VALUE,schedule)
            self.assertEqual(self.call(state,output),6)
            self.assertEqual(self.call(state,output),7)
            struct.pack_into('<Q',state[0],VALUE,layout)
            self.assertEqual(self.call(state,output),result)

    def test_views_and_invalid_state_refuse_before_output_mutation(self):
        state=self.state()
        self.assertEqual(self.call(state,work_length=W-1),IO)
        self.assertEqual(self.call(state,source_length=S+1),INVALID)
        for offset,value in ((PHASE,10),(CORE_LENGTH,S+1),(0,L+1),(EXPECTED,2),(VALUE,1)):
            state=self.state();struct.pack_into('<Q',state[0],offset,value)
            self.assertEqual(self.call(state),INVALID)
        for difference in (-1,1):
            state=self.state();self.assertEqual(self.call(state),2)
            self.digest(state[0],sha256(b'{}').digest());self.assertEqual(self.call(state),3)
            output=ctypes.create_string_buffer(b'Z'*75,75)
            self.assertEqual(self.call(state,output,output_length=74+difference),INVALID)
            self.assertEqual(bytes(output.raw),b'Z'*75)

    def test_original_maximum_caller_input_and_plan_fit_exact_json_extent(self):
        core=b' '*((8<<20)-2)+b'{}'
        plan=b' '*((8<<20)-2)+b'{}'
        state,output,packet=self.packet(core,plan)
        self.assertEqual(len(packet),(16<<20)+70)
        self.assertEqual(struct.unpack_from('<Q',state[0],24)[0],(16<<20)+70)
        self.assertEqual(bytes(output.raw),packet)
