"""Full sidecar predecessors and actual HIA callback frame/result controls."""
from __future__ import annotations
import ctypes,json,os,re,struct,unittest
from hashlib import sha256
from pathlib import Path
from hepta.hia_agent_assembly import _parse_assembly_document
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools import generate_hia_sidecar_callback_policy as author
ROOT=Path(__file__).resolve().parents[1]
MASK=(1<<64)-1
def pin(raw):return sha256(raw).hexdigest()
def frame(operation=1,first=0,second=0,workspace=0,status=0,response=bytes(80)):
    if len(response)!=80:raise ValueError('full response prefix required')
    return b'HIASCB01'+struct.pack('<5Q',operation,first,second,workspace,status)+response
def reference(raw,outlen=256,worklen=0):
    if len(raw)!=128 or raw[:8]!=b'HIASCB01' or outlen!=256 or worklen:
        return None
    operation,first,second,workspace,status=struct.unpack_from('<5Q',raw,8)
    if operation not in range(1,7) or operation>3 and workspace>1:return None
    result=bytearray(256)
    def put(at,value):struct.pack_into('<Q',result,at,value)
    if operation in (1,2):
        struct.pack_into('<3Q',result,0,192,32768,workspace)
        result[64:72]=b'HIAPFC01';put(72,operation)
        put(80,second if operation==1 else first)
        if operation==1:put(88,first)
        return bytes(result)
    if operation==3:
        struct.pack_into('<3Q',result,0,64,8192,second&~1)
        magic=int.from_bytes(b'HIABFN02','little')|((second&1)<<58)
        put(64,magic);put(72,first)
        return bytes(result)
    put(32,0 if operation==5 else 2)
    if status&0xffffffff:return bytes(result)
    if workspace==0:
        put(24,2);return bytes(result)
    if operation==4:put(32,struct.unpack_from('<Q',raw,72)[0]&0xffffffff)
    elif operation==5:
        if struct.unpack_from('<Q',raw,112)[0]==first:put(24,1)
    elif struct.unpack_from('<Q',raw,56)[0]==0:put(32,struct.unpack_from('<Q',raw,80)[0])
    return bytes(result)

class SidecarCallbackSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture=author.fixture(ROOT)
        cls.current={p:(ROOT/p).read_bytes() for p in author.BASE}
        cls.original_owner=author.source_predecessor(cls.current[author.SOURCE])
    def test_complete_three_source_forward_and_inverse(self):
        self.assertEqual(author.generated(ROOT),self.current)
        for path,raw in self.current.items():
            old=self.original_owner if path==author.SOURCE else self.fixture[path]
            self.assertEqual(author.predecessor(path,raw,ROOT),old)
    def test_all_forty_original_owner_functions_are_complete(self):
        old=self.original_owner.decode('ascii');new=self.current[author.SOURCE].decode('ascii')
        self.assertEqual(re.findall(r'^fn (\w+)\(',old,re.M),['f'+str(i) for i in range(40)])
        for index in range(40):
            name='f'+str(index);other='f0_before_sidecar_callbacks' if index==0 else name
            actual=author.function(new,other).group()
            if index==0:actual=actual.replace('fn f0_before_sidecar_callbacks(','fn f0(',1)
            self.assertEqual(actual,author.function(old,name).group())
    def test_complete_carrier_groups_and_original_displacement_slots(self):
        old,new,oldobj,newobj=author.checked_carrier(self.fixture[author.ADAPTER],self.current[author.ADAPTER])
        self.assertEqual((len(old),pin(old)),author.BASE_CARRIER)
        self.assertEqual(len(new),6445)
        for begin,end in author.INTERVALS:
            self.assertEqual(new[begin],0xe9)
            destination=begin+5+struct.unpack_from('<i',new,begin+1)[0]
            self.assertGreaterEqual(destination,len(old));self.assertLess(destination,len(new))
        self.assertEqual(new[0x106:0x10a],bytes(4))
        self.assertEqual(new[0x9a1:0x9a5],bytes(4))
        for at,value in enumerate(old):
            if not any(begin<=at<end for begin,end in author.INTERVALS):self.assertEqual(new[at],value)
        self.assertEqual(oldobj[:7],newobj[:7])
    def test_complete_packer_algorithm_helpers_and_original_limits(self):
        old=self.fixture[author.PACKER].decode('ascii');new=self.current[author.PACKER].decode('ascii')
        for index in (0,2,18,19,20,21,22,23,24):
            self.assertEqual(author.function(old,'f'+str(index)).group(),author.function(new,'f'+str(index)).group())
        for name in (author.SOURCE,author.PACKER):
            raw=self.current[name];doc=_parse_assembly_document(raw)
            counts=(len(doc['functions']),sum(len(f['blocks']) for f in doc['functions']),
                sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),
                max(len(f['blocks']) for f in doc['functions']))
            self.assertLessEqual(len(raw),1<<20)
            for value,bound in zip(counts,(128,1536,8192,256),strict=True):self.assertLessEqual(value,bound)
    def test_complete_inverse_refuses_unregistered_changes(self):
        raw=self.current[author.SOURCE]
        for changed in (raw+b'\n',raw[:-1],bytes([raw[0]^1])+raw[1:],
            raw.replace(b'4294967295',b'4294967294',1)):
            with self.assertRaises((ValueError,UnicodeDecodeError)):author.source_predecessor(changed)
        for name,raw in self.fixture.items():
            with self.assertRaises(ValueError):author.checked(raw+b'\n',name)

class SidecarCallbackNativePolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build=Path(os.environ['HIA_SIDECAR_CALLBACK_BUILD'])
        cls.output=Path(os.environ['HIA_SIDECAR_CALLBACK_OBSERVATIONS'])
        cls.output.mkdir(parents=True,exist_ok=False)
        report=json.loads((cls.build/'RESULT.json').read_bytes())
        if not report['passed'] or len(report['calls'])!=8:raise ValueError('actual sidecar double compilation required')
        cls.captured={p:p.read_bytes() for p in [ROOT/author.SOURCE,ROOT/author.PACKER,ROOT/author.ADAPTER,
            ROOT/'tools/generate_hia_sidecar_callback_policy.py',ROOT/author.FIXTURE,
            cls.build/'RESULT.json',cls.build/'old_owner.flat',cls.build/'new_owner.flat',
            cls.build/'old_packer.flat',cls.build/'new_packer.flat']}
        cls.old=NativeHiaJsonImage(cls.captured[cls.build/'old_owner.flat'],report['images']['old_owner']['sha256'])
        cls.new=NativeHiaJsonImage(cls.captured[cls.build/'new_owner.flat'],report['images']['new_owner']['sha256'])
        cls.rows=[]
    @classmethod
    def tearDownClass(cls):
        unchanged=all(p.read_bytes()==raw for p,raw in cls.captured.items())
        (cls.output/'observations.json').write_text(json.dumps({'component_only':True,'whole_cold_qualified':False,
            'source_and_image_bytes_unchanged':unchanged,'observations':cls.rows},sort_keys=True,indent=2)+'\n')
        if not unchanged:raise AssertionError('complete sidecar source or native image changed')
    def call_policy(self,raw,*,outlen=256,worklen=0):
        source=ctypes.create_string_buffer(raw)
        output=ctypes.create_string_buffer(b'Z'*384,384)
        work=ctypes.create_string_buffer(b'W'*64,64)
        status=self.new._entry(source,len(raw),output,outlen,work,worklen)
        expected=reference(raw,outlen,worklen)
        self.rows.append({'test':self._testMethodName,'kind':'native_callback_policy',
            'input_bytes':len(raw),'input_sha256':pin(raw),'output_capacity':outlen,
            'workspace_capacity':worklen,'status':status,'output_sha256':pin(output.raw)})
        self.assertEqual(source.raw[:len(raw)],raw);self.assertEqual(work.raw,b'W'*64)
        self.assertEqual(status,0 if expected is None else 256)
        self.assertEqual(output.raw[:256],b'Z'*256 if expected is None else expected)
        self.assertEqual(output.raw[256:],b'Z'*128)
    def test_both_public_frames_and_full_word_inputs(self):
        values=(0,1,2,0xffffffff,1<<32,(1<<63)-1,1<<63,MASK)
        for op in (1,2):
            for first in values:
                for second in values:
                    self.call_policy(frame(op,first,second,MASK-first))
    def test_bridge_low_bit_flag_and_pointer_mask(self):
        values=(0,1,2,3,0xffffffff,1<<32,(1<<63)-1,1<<63,MASK,*[1<<bit for bit in range(64)])
        for second in values:
            self.call_policy(frame(3,0x0123456789abcdef,second))
            self.call_policy(frame(3,MASK,second|1))
    def test_native_result_uses_exact_original_low_thirty_two_bits(self):
        values=(0,1,2,0xffffffff,1<<32,(1<<32)+1,(1<<63),MASK,*[1<<bit for bit in range(64)])
        for op in (4,5,6):
            for status in values:
                self.call_policy(frame(op,first=0x123456789abcdef0,workspace=0,status=status,response=b'\xa5'*80))
                self.call_policy(frame(op,first=0x123456789abcdef0,workspace=1,status=status,response=b'\xa5'*80))
    def test_notify_result_truncation_at_every_bit(self):
        for value in (0,1,2,0xffffffff,1<<32,MASK,*[1<<bit for bit in range(64)]):
            response=bytearray(80);struct.pack_into('<Q',response,24,value)
            self.call_policy(frame(4,workspace=1,response=bytes(response)))
    def test_cleanup_identity_and_capture_action_are_exact(self):
        for first in (0,1,2,0xffffffff,1<<32,1<<63,MASK):
            for observed in (first,first^1,first^(1<<32),first^(1<<63)):
                response=bytearray(80);struct.pack_into('<Q',response,64,observed)
                self.call_policy(frame(5,first=first,workspace=1,response=bytes(response)))
                self.call_policy(frame(5,first=first,workspace=0,response=bytes(response)))
    def test_bridge_result_reason_and_scalar_words(self):
        values=(0,1,2,0xffffffff,1<<32,1<<63,MASK)
        for reason in values:
            for result in values:
                response=bytearray(80);struct.pack_into('<Q',response,8,reason);struct.pack_into('<Q',response,32,result)
                self.call_policy(frame(6,workspace=1,response=bytes(response)))
    def test_private_operation_and_exact_output_workspace_bounds(self):
        for op in (0,7,8,255,MASK,*[1<<bit for bit in range(3,64)]):
            self.call_policy(frame(op))
        for op in (4,5,6):
            for present in (2,3,0xffffffff,1<<32,1<<63,MASK):self.call_policy(frame(op,workspace=present))
        for size in (0,1,32,128,255,257,320):self.call_policy(frame(),outlen=size)
        for size in (1,8,32,64):self.call_policy(frame(),worklen=size)
    def test_original_owner_entry_and_state_are_unchanged(self):
        cases=[b'',bytes(1),bytes(8),bytes(64),bytes(128),bytes(191),bytes(192),bytes(193)]
        for op in (0,1,2,3,4,5,11,MASK):
            cases.append(b'HIAPFC01'+struct.pack('<Q',op)+bytes(176))
            cases.append(b'HIABFN02'+struct.pack('<Q',op)+bytes(48))
        for raw in cases:
            observed=[]
            for label,image in (('old',self.old),('new',self.new)):
                source=ctypes.create_string_buffer(raw)
                output=ctypes.create_string_buffer(bytes(32768)+b'Z'*32,32800)
                work=ctypes.create_string_buffer(bytes(256)+b'W'*32,288)
                status=image._entry(source,len(raw),output,32768,work,256)
                self.assertEqual(source.raw[:len(raw)],raw)
                self.assertEqual(output.raw[32768:],b'Z'*32);self.assertEqual(work.raw[256:],b'W'*32)
                observed.append((status,output.raw,work.raw))
                self.rows.append({'test':self._testMethodName,'kind':'retained_native_owner',
                    'implementation':label,'input_bytes':len(raw),'input_sha256':pin(raw),'status':status,
                    'output_sha256':pin(output.raw),'workspace_sha256':pin(work.raw)})
            self.assertEqual(observed[0],observed[1])

if __name__=='__main__':unittest.main()
