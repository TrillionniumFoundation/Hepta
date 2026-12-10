"""Complete Store predecessors and real native admission/transport controls."""
from __future__ import annotations
import ctypes,fcntl,json,os,re,struct,subprocess,unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from hepta.hia_agent_assembly import _parse_assembly_document
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools import generate_hia_service_store_admission as author

ROOT=Path(__file__).resolve().parents[1]
def pin(raw):return sha256(raw).hexdigest()
def frame(operation=1,value=2,first=b'3',second=b''):
    data=bytearray(64);data[:8]=author.MAGIC
    struct.pack_into('<QQ',data,8,operation,value)
    data[24:24+min(len(first),11)]=first[:11]
    data[35:35+min(len(second),11)]=second[:11]
    return bytes(data)

def reference(raw,outlen=32,worklen=0):
    if len(raw)!=64 or outlen!=32 or worklen or raw[:8]!=b'HIASUA01':return None
    op,value=struct.unpack_from('<QQ',raw,8)
    if op==2:
        if value!=24 and not 104<=value<=1000000080:return None
        return bytes(32) if raw[24:]==bytes(40) else None
    if op!=1 or value not in (2,3) or raw[46:]!=bytes(18):return None
    def descriptor(part):
        zero=part.find(b'\0')
        if not 1<=zero<=10:return None
        token=part[:zero]
        if re.fullmatch(b'[0-9]+',token) is None:return None
        n=int(token)
        return n if 3<=n<=2147483647 else None
    first=descriptor(raw[24:35])
    if first is None:return None
    second=4294967295
    if value==2:
        if raw[35:46]!=bytes(11):return None
    else:
        second=descriptor(raw[35:46])
        if second is None or second==first:return None
    return struct.pack('<4Q',first,second,0,0)

class StoreAdmissionSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=author.fixture(ROOT)
        cls.current={p:(ROOT/p).read_bytes() for p in (author.SOURCE,author.PACKER,author.ADAPTER)}
        cls.before=author.source_predecessor(cls.current[author.SOURCE])

    def test_full_source_inverse_and_all_fifty_three_original_functions(self):
        self.assertEqual(author.generated(ROOT),self.current)
        old=self.before.decode('ascii');new=self.current[author.SOURCE].decode('ascii')
        self.assertEqual(re.findall(r'^fn (\w+)\(',old,re.M),['f'+str(i) for i in range(53)])
        for i in range(53):
            name='f'+str(i);other='f0_before_store_admission' if i==0 else name
            actual=author.function(new,other).group()
            if i==0:actual=actual.replace('fn f0_before_store_admission(','fn f0(',1)
            self.assertEqual(actual,author.function(old,name).group())
        self.assertEqual(author.source_predecessor(self.current[author.SOURCE]),self.before)

    def test_complete_source_inverse_refuses_partial_or_unrelated_content(self):
        current=self.current[author.SOURCE]
        for raw in (current+b'\n',current[:-1],bytes([current[0]^1])+current[1:],
                    current.replace(b'1000000080',b'1000000081',1)):
            with self.assertRaises((ValueError,UnicodeDecodeError)):
                author.source_predecessor(raw)
        for name,raw in self.original.items():
            with self.assertRaises(ValueError):author.checked(raw+b'\n',name)

    def test_complete_carrier_retention_and_single_original_patch_hole(self):
        before=author.original_text(self.original[author.ADAPTER])
        after,obj=author.assembled_text(self.current[author.ADAPTER])
        self.assertEqual((len(before),pin(before)),(1405,author.BASE_TEXT_SHA))
        self.assertEqual(len(after),1541)
        self.assertEqual(after[0xa3:0xe8],before[0xa3:0xe8])
        self.assertEqual(after[0x105:1405],before[0x105:])
        self.assertEqual(after[author.HOLE:author.HOLE+4],bytes(4))
        self.assertEqual(author.original_prefix(self.original[author.PACKER],before)[176:],before)
        self.assertEqual(obj[:7],b'\x7fELF\x02\x01\x01')

    def test_all_original_packer_helpers_and_native_bounds(self):
        old=self.original[author.PACKER].decode('ascii');new=self.current[author.PACKER].decode('ascii')
        for i in range(1,6):
            self.assertEqual(author.function(old,'f'+str(i)).group(),author.function(new,'f'+str(i)).group())
        for name in (author.SOURCE,author.PACKER):
            raw=self.current[name];doc=_parse_assembly_document(raw)
            counts=(len(doc['functions']),sum(len(f['blocks']) for f in doc['functions']),
                    sum(len(b['ops']) for f in doc['functions'] for b in f['blocks']),
                    max(len(f['blocks']) for f in doc['functions']))
            self.assertLessEqual(len(raw),1<<20)
            for value,bound in zip(counts,(128,1536,8192,256),strict=True):self.assertLessEqual(value,bound)

class StoreAdmissionNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.build=Path(os.environ['HIA_STORE_ADMISSION_BUILD'])
        cls.output=Path(os.environ['HIA_STORE_ADMISSION_OBSERVATIONS'])
        cls.output.mkdir(parents=True,exist_ok=False)
        report=json.loads((cls.build/'RESULT.json').read_bytes())
        if not report['passed'] or len(report['compile_calls'])!=8:raise ValueError('actual native double build required')
        cls.captured={p:p.read_bytes() for p in [ROOT/author.SOURCE,ROOT/author.PACKER,ROOT/author.ADAPTER,
            ROOT/'tools/generate_hia_service_store_admission.py',ROOT/author.FIXTURE,
            cls.build/'RESULT.json',cls.build/'old_transport.flat',cls.build/'new_transport.flat',
            cls.build/'old-store-unique',cls.build/'new-store-unique']}
        cls.old=NativeHiaJsonImage(cls.captured[cls.build/'old_transport.flat'],report['products']['old']['transport']['sha256'])
        cls.new=NativeHiaJsonImage(cls.captured[cls.build/'new_transport.flat'],report['products']['new']['transport']['sha256'])
        for label in ('old','new'):
            if pin(cls.captured[cls.build/(label+'-store-unique')])!=report['products'][label]['executable']['sha256']:
                raise ValueError('complete actual Store executable changed')
        cls.rows=[];cls.pairs=0

    @classmethod
    def tearDownClass(cls):
        unchanged=all(p.read_bytes()==raw for p,raw in cls.captured.items())
        (cls.output/'observations.json').write_text(json.dumps({'component_only':True,
            'whole_cold_qualified':False,'source_and_image_bytes_unchanged':unchanged,
            'observations':cls.rows},sort_keys=True,indent=2)+'\n')
        if not unchanged:raise AssertionError('source or native image changed during controls')

    def call_policy(self,raw,outlen=32,worklen=0):
        source=ctypes.create_string_buffer(raw)
        output=ctypes.create_string_buffer(b'Z'*96,96)
        work=ctypes.create_string_buffer(b'W'*64,64)
        code=self.new._entry(source,len(raw),output,outlen,work,worklen)
        expected=reference(raw,outlen,worklen)
        self.rows.append({'test':self._testMethodName,'kind':'native_policy','input_bytes':len(raw),
            'input_sha256':pin(raw),'output_capacity':outlen,'workspace_capacity':worklen,
            'result':code,'output_sha256':pin(output.raw)})
        self.assertEqual(source.raw[:len(raw)],raw)
        self.assertEqual(work.raw,b'W'*64)
        self.assertEqual(output.raw[32:],b'Z'*64)
        self.assertEqual(code,0 if expected is None else 32)
        self.assertEqual(output.raw[:32],b'Z'*32 if expected is None else expected)

    def test_descriptor_boundaries_and_duplicate_semantics(self):
        tokens=[b'',b'0',b'1',b'2',b'3',b'4',b'2147483646',b'2147483647',b'2147483648',
                b'4294967295',b'9999999999',b'0000000003',b'00000000003',b'+3',b'-3',b' 3',b'3 ',b'3\n']
        for token in tokens:
            self.call_policy(frame(first=token))
            self.call_policy(frame(value=3,first=token,second=b'4'))
            self.call_policy(frame(value=3,first=b'3',second=token))
        for a,b in ((b'3',b'3'),(b'3',b'00003'),(b'2147483647',b'2147483647'),
                    (b'3',b'2147483647'),(b'2147483647',b'3')):
            self.call_policy(frame(value=3,first=a,second=b))

    def test_complete_byte_alphabet_and_all_descriptor_positions(self):
        for value in range(256):
            self.call_policy(frame(first=b'3'+bytes([value])))
            self.call_policy(frame(value=3,first=b'4',second=b'3'+bytes([value])))
        for at in range(11):
            for value in (0,ord('3'),ord('x'),255):
                raw=bytearray(frame(first=b'0000000003'));raw[24+at]=value
                self.call_policy(bytes(raw))
                raw=bytearray(frame(value=3,first=b'4',second=b'0000000003'));raw[35+at]=value
                self.call_policy(bytes(raw))

    def test_all_argument_count_bits_and_operation_bits(self):
        for value in (0,1,2,3,4,5,(1<<64)-1,*[1<<bit for bit in range(64)]):
            self.call_policy(frame(value=value))
        for op in (0,1,2,3,4,(1<<64)-1,*[1<<bit for bit in range(64)]):
            self.call_policy(frame(operation=op))

    def test_extent_boundaries_include_current_one_billion_limit(self):
        values=(0,1,23,24,25,103,104,105,8390655,8390656,8390657,1000000079,1000000080,
                1000000081,(1<<31)-1,1<<32,(1<<63)-1,1<<63,(1<<64)-1)
        for value in (*values,*[1<<bit for bit in range(64)]):
            self.call_policy(frame(operation=2,value=value,first=b''))

    def test_reserved_bytes_and_private_abi_refuse_without_write(self):
        for op,start in ((1,46),(2,24)):
            base=frame(operation=op,value=2 if op==1 else 24,first=b'3' if op==1 else b'')
            for at in range(start,64):
                raw=bytearray(base);raw[at]=1;self.call_policy(bytes(raw))
        for at in range(35,46):
            raw=bytearray(frame());raw[at]=1;self.call_policy(bytes(raw))
        for at in range(8):
            raw=bytearray(frame());raw[at]^=1;self.call_policy(bytes(raw))
        for size in (0,1,7,8,23,24,63,65,80):
            raw=(frame()+bytes(80))[:size];self.call_policy(raw)
        for size in (0,1,31,33,48,64):self.call_policy(frame(),outlen=size)
        for size in (1,8,32):self.call_policy(frame(),worklen=size)

    def test_retained_owner_actual_entry_and_state_bytes(self):
        cases=[b'',bytes(8),bytes(24),bytes(64)]
        for magic in (3553996876611144008,3553433926657722696,3555415421072263496):
            for nonce in (0,1,(1<<64)-1):
                for operation in (0,1,2,3,6,9,10):cases.append(struct.pack('<3Q',magic,nonce,operation))
        for raw in cases:
            results=[]
            for label,image in (('old',self.old),('new',self.new)):
                source=ctypes.create_string_buffer(raw)
                output=ctypes.create_string_buffer(b'Z'*(8160+32),8160+32)
                workspace=ctypes.create_string_buffer(2304+32)
                code=image._entry(source,len(raw),output,8160,workspace,2304)
                self.assertEqual(source.raw[:len(raw)],raw)
                self.assertEqual(output.raw[8160:],b'Z'*32)
                self.assertEqual(workspace.raw[2304:],bytes(32))
                result=(code,output.raw,workspace.raw);results.append(result)
                self.rows.append({'test':self._testMethodName,'kind':'retained_owner','implementation':label,
                    'input_bytes':len(raw),'input_sha256':pin(raw),'result':code,
                    'output_sha256':pin(output.raw),'state_sha256':pin(workspace.raw)})
            self.assertEqual(results[0],results[1])

    def process_pair(self,argument_factory,*,raw=None,extent=None,seal_input=True,
                     output_bytes=b'',seal_output=False,expected=2):
        if raw is None:raw=struct.pack('<3Q',3553996876611144008,1,1)
        number=type(self).pairs;type(self).pairs+=1;results=[]
        for label in ('old','new'):
            infd=os.memfd_create('hia-store-control-input',os.MFD_ALLOW_SEALING)
            outfd=os.memfd_create('hia-store-control-output',os.MFD_ALLOW_SEALING)
            readfd,writefd=os.pipe();spare_read,spare_write=os.pipe()
            os.close(writefd);os.close(spare_write)
            try:
                os.write(infd,raw)
                if extent is not None:os.ftruncate(infd,extent)
                os.lseek(infd,0,0)
                if seal_input:fcntl.fcntl(infd,getattr(fcntl,'F_ADD_SEALS',1033),15)
                os.write(outfd,output_bytes);os.lseek(outfd,0,0)
                if seal_output:fcntl.fcntl(outfd,getattr(fcntl,'F_ADD_SEALS',1033),15)
                args=argument_factory(readfd,spare_read)
                actual=subprocess.run(['hia-store-unique',*args],executable=self.build/(label+'-store-unique'),
                    stdin=infd,stdout=outfd,stderr=subprocess.PIPE,pass_fds=(readfd,spare_read),
                    env={'PATH':''},timeout=20,check=False)
                size=os.fstat(outfd).st_size;output=os.pread(outfd,size,0)
                seals=fcntl.fcntl(outfd,getattr(fcntl,'F_GET_SEALS',1034))
                result=(actual.returncode,actual.stderr,output,seals);results.append(result)
                self.rows.append({'test':self._testMethodName,'kind':'native_process','pair':number,
                    'implementation':label,'argv':args,'input_bytes':os.fstat(infd).st_size,
                    'input_prefix_sha256':pin(raw),'input_sealed':seal_input,'result':actual.returncode,
                    'stderr_bytes':len(actual.stderr),'stderr_sha256':pin(actual.stderr),
                    'output_bytes':size,'output_sha256':pin(output),'output_seals':seals})
                self.assertEqual(actual.returncode,expected,(label,args,actual.stderr))
            finally:
                for fd in (infd,outfd,readfd,spare_read):os.close(fd)
        self.assertEqual(results[0],results[1])

    def test_real_carrier_valid_descriptor_reaches_original_eof(self):
        self.process_pair(lambda a,b:[str(a)],expected=4)
        self.process_pair(lambda a,b:[str(a),str(b)],expected=4)
        self.process_pair(lambda a,b:[str(a).zfill(10)],expected=4)
        self.process_pair(lambda a,b:[str(a).zfill(10),str(b).zfill(10)],expected=4)

    def test_real_carrier_argument_rejections_match_original(self):
        for bad in ('','0','1','2','-3','+3',' 3','3 ','3x','2147483648','4294967295',
                    '9999999999','00000000003'):
            self.process_pair(lambda a,b,bad=bad:[bad])
            self.process_pair(lambda a,b,bad=bad:[str(a),bad])
        self.process_pair(lambda a,b:[])
        self.process_pair(lambda a,b:[str(a),str(b),'3'])
        self.process_pair(lambda a,b:[str(a),str(a)])
        self.process_pair(lambda a,b:[str(a),str(a).zfill(10)])

    def test_real_carrier_seals_output_and_sparse_extent_controls(self):
        self.process_pair(lambda a,b:[str(a)],seal_input=False)
        self.process_pair(lambda a,b:[str(a)],output_bytes=b'x')
        self.process_pair(lambda a,b:[str(a)],seal_output=True)
        for size in (0,23,25,103,104,105,8390655,8390656,8390657,1000000079,1000000080,1000000081):
            self.process_pair(lambda a,b:[str(a)],raw=bytes(24),extent=size)

if __name__=='__main__':unittest.main()
