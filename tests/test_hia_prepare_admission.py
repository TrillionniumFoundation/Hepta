"""Exact native equivalence controls for prepare's first admission interval.

The plumbing probes stop at the original accepted continuation. They exercise
the complete original ABI and new HIA policy, not the later syscall state
machine or the separately retained compiler admission.
"""
from __future__ import annotations
import ctypes,json,mmap,os,re,struct,unittest
from hashlib import sha256
from pathlib import Path
from hepta.hia_agent_assembly import _parse_assembly_document
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools import generate_hia_prepare_admission as author
from tools.generate_hia_core_register_bindings import function

ROOT=Path(__file__).resolve().parents[1]
BAD=0xfffffffd
MAX=(1<<64)-1

def pin(raw):
    return sha256(raw).hexdigest()

def ident(path):
    st=path.lstat()
    return (st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_nlink,
            st.st_size,st.st_mtime_ns,st.st_ctime_ns)

def changed(raw,offset,value):
    out=bytearray(raw);struct.pack_into('<Q',out,offset,value);return bytes(out)

def request(mode,operation=0,core=1,abi=336,path=1):
    n=128 if mode==2 else 256
    if mode==1 and operation==0:n+=core+abi+path
    raw=bytearray(n);raw[:8]=(b'HIAMVGB2',b'HIAMVGF2',b'HIAMVGE1')[mode]
    if mode==0:
        words={8:1,16:8,24:256,32:1,**{p:1 for p in (48,56,64,72,88,96,104,112,120,128)}}
    else:
        words={8:operation}
        if mode==1 and operation==0:
            words.update({24:1,32:0,40:core,48:abi,56:path,64:1})
    for offset,value in words.items():struct.pack_into('<Q',raw,offset,value)
    return bytes(raw)

def minimum_output(mode,operation=0):
    return 1050624 if mode==1 and operation==0 else (2048 if mode==1 else 128)

def probe(blob,flat):
    result=bytearray(blob)
    if result[author.END:author.END+7]!=bytes.fromhex('b8270000000f05'):
        raise ValueError('original accepted syscall continuation changed')
    # Explicit observation boundary: return acceptance before getpid/state/IO.
    result[author.END:author.END+7]=b'\x31\xc0\xe9'+struct.pack('<i',author.RETURN-(author.END+7))
    start=(len(result)+15)&~15
    struct.pack_into('<i',result,author.POLICY_DISPLACEMENT,start-author.POLICY_RETURN)
    result+=b'\0'*(start-len(result))+flat
    return bytes(result)

class PrepareAdmissionSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw={p:(ROOT/p).read_bytes() for p in (author.SOURCE,author.PLUMBING)}
        cls.before={author.SOURCE:author.source_predecessor(cls.raw[author.SOURCE]),
                    author.PLUMBING:author.plumbing_predecessor(cls.raw[author.PLUMBING])}

    def test_complete_original_sources_roundtrip(self):
        self.assertEqual({p:pin(b) for p,b in self.before.items()},author.BASE_SHA)
        self.assertEqual(author.generated(ROOT),self.raw)
        self.assertEqual(author.source_transform(self.before[author.SOURCE]),self.raw[author.SOURCE])
        self.assertEqual(author.plumbing_transform(self.before[author.PLUMBING]),self.raw[author.PLUMBING])

    def test_all_48_old_functions_are_retained_byte_for_byte(self):
        before=self.before[author.SOURCE].decode();after=self.raw[author.SOURCE].decode()
        names=re.findall(r'^fn (\w+)\(',before,re.M)
        self.assertEqual(names,['f'+str(i) for i in range(48)])
        for name in names:
            expected=function(before,name).group()
            target=name if name!='f0' else 'f0_before_admission'
            if name=='f0':expected=expected.replace('fn f0(','fn '+target+'(',1)
            self.assertEqual(function(after,target).group(),expected,name)
        self.assertEqual(after.splitlines()[0],before.splitlines()[0])

    def test_new_policy_does_not_write_a_caller_buffer(self):
        d=_parse_assembly_document(self.raw[author.SOURCE])
        names={'f0','prepare_admission','prepare_reserved_zero'}
        fs=[f for f in d['functions'] if f['name'] in names]
        self.assertEqual(len(fs),3)
        for f in fs:
            for b in f['blocks']:
                for op in b['ops']:
                    self.assertNotIn(op['op'],('buffer.store','buffer.copy','buffer.fill'),(f['name'],op))
        self.assertEqual({f['name'] for f in d['functions']} - names,
                         {'f0_before_admission',*['f'+str(i) for i in range(1,48)]})

    def test_all_original_compiler_bounds_remain_in_force(self):
        d=_parse_assembly_document(self.raw[author.SOURCE]);fs=d['functions']
        self.assertEqual(d['schema'],'hepta.hia.program.v8')
        self.assertLessEqual(len(fs),128)
        self.assertLessEqual(sum(len(f['blocks']) for f in fs),1536)
        self.assertLessEqual(sum(len(b['ops']) for f in fs for b in f['blocks']),8192)
        self.assertLessEqual(max(len(f['blocks']) for f in fs),256)
        self.assertLessEqual(len(self.raw[author.SOURCE]),1<<20)

    def test_plumbing_preserves_every_other_byte_and_patch_slot(self):
        old=author.plumbing_bytes(self.before[author.PLUMBING])
        new=author.plumbing_bytes(self.raw[author.PLUMBING])
        self.assertEqual(len(old),8830);self.assertEqual(len(new),8830)
        self.assertEqual(old[:author.BEGIN],new[:author.BEGIN])
        self.assertEqual(old[author.END:],new[author.END:])
        self.assertEqual(old[author.BEGIN:author.END],author.ORIGINAL_GUARD)
        self.assertEqual(new[author.BEGIN:author.END],author.transport())
        self.assertEqual(new[author.POLICY_CALL:author.POLICY_RETURN],b'\xe8\0\0\0\0')
        for magic in (b'HIAMVGF2',b'HIAMVGB2',b'HIAMVGE1'):
            self.assertIn(magic,old[author.BEGIN:author.END])
            self.assertNotIn(magic,new[author.BEGIN:author.END])
        # The separately retained second compiler request guard remains exact.
        self.assertEqual(new[0x7f0:0xa4e],old[0x7f0:0xa4e])

    def test_complete_inverse_refuses_changed_old_or_new_function(self):
        for raw in (self.raw[author.SOURCE]+b'\n',self.before[author.SOURCE]+b'\n',
                    self.raw[author.SOURCE].replace(b'fn prepare_reserved_zero(',b'fn prepare_reserved_zerx(',1),
                    self.raw[author.SOURCE].replace(b'fn f47(',b'fn f47x(',1)):
            with self.subTest(pin=pin(raw)),self.assertRaises(ValueError):
                author.source_predecessor(raw)

    def test_complete_inverse_refuses_changes_inside_or_outside_transport(self):
        raw=self.raw[author.PLUMBING];blob=author.plumbing_bytes(raw)
        for at in (0,author.BEGIN,author.END-1,author.END,author.POLICY_DISPLACEMENT,len(blob)-1):
            bad=bytearray(blob);bad[at]^=1
            with self.subTest(at=at),self.assertRaises(ValueError):
                author.plumbing_predecessor(author.render_plumbing(bytes(bad)))
        with self.assertRaises(ValueError):author.plumbing_bytes(raw+b'\n')

class PrepareAdmissionNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image_path=Path(os.environ['HIA_PREPARE_ADMISSION_NATIVE_IMAGE']).resolve(strict=True)
        cls.old_image_path=Path(os.environ['HIA_PREPARE_ADMISSION_PREVIOUS_IMAGE']).resolve(strict=True)
        cls.output=Path(os.environ['HIA_PREPARE_ADMISSION_NATIVE_EVIDENCE']).absolute()
        cls.output.mkdir(mode=0o700)
        selected=[cls.image_path,cls.old_image_path,ROOT/author.SOURCE,ROOT/author.PLUMBING,
                  ROOT/'tools/generate_hia_prepare_admission.py',Path(__file__).resolve()]
        cls.captured={p:(p.read_bytes(),ident(p)) for p in selected}
        flat=cls.captured[cls.image_path][0];old_flat=cls.captured[cls.old_image_path][0]
        cls.direct=NativeHiaJsonImage(flat,pin(flat))
        cls.old_direct=NativeHiaJsonImage(old_flat,pin(old_flat))
        old=author.plumbing_bytes(author.plumbing_predecessor((ROOT/author.PLUMBING).read_bytes()))
        new=author.plumbing_bytes((ROOT/author.PLUMBING).read_bytes())
        cls.images={};cls.entries={};cls.rows=[]
        for label,blob in [('before',old),('after',new)]:
            raw=probe(blob,flat);(cls.output/(label+'.admission-probe')).write_bytes(raw)
            image=NativeHiaJsonImage(raw,pin(raw));cls.images[label]=image
            base=ctypes.cast(image._entry,ctypes.c_void_p).value
            cls.entries[label]={m:type(image._entry)(base+offset) for m,offset in ((0,8),(1,0),(2,13))}
        cls.workspace=mmap.mmap(-1,1<<29,prot=mmap.PROT_READ|mmap.PROT_WRITE)
        cls.waddr=ctypes.addressof(ctypes.c_char.from_buffer(cls.workspace))
        cls.sentinel=b'\xa5'*1050640
        cls.out=ctypes.create_string_buffer(cls.sentinel,len(cls.sentinel))

    @classmethod
    def tearDownClass(cls):
        unchanged=all(p.read_bytes()==raw and ident(p)==witness for p,(raw,witness) in cls.captured.items())
        report={'schema':'hepta.hia.prepare-admission-native-observations.v1',
            'scope':'first-admission-only; complete original ABI; no later syscalls',
            'whole_release_qualified':False,'source_and_images_unchanged':unchanged,
            'observations':cls.rows,'inputs':{str(p):{'bytes':len(raw),'sha256':pin(raw),'identity':witness}
                                            for p,(raw,witness) in cls.captured.items()}}
        (cls.output/'observations.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
        if not unchanged:raise AssertionError('a complete qualified input changed')

    def paired(self,raw,mode,expected,*,outlen=None):
        if outlen is None:outlen=minimum_output(mode,struct.unpack_from('<Q',raw,8)[0] if len(raw)>=16 else 0)
        source=ctypes.create_string_buffer(raw+b'\x7e'*16,len(raw)+16)
        source_before=source.raw
        frame_raw=author.MAGIC+struct.pack('<Q',mode)
        frame=ctypes.create_string_buffer(frame_raw,16)
        result=[]
        for label in ('before','after','HIA'):
            if label=='HIA':
                code=self.direct._entry(source,len(raw),self.out,outlen,frame,16)
            else:
                code=self.entries[label][mode](source,len(raw),self.out,outlen,
                                                ctypes.c_void_p(self.waddr),1<<29)
            self.assertEqual(code,expected,(label,mode,len(raw),outlen))
            self.assertEqual(source.raw,source_before)
            self.assertEqual(self.out.raw,self.sentinel)
            self.assertEqual(frame.raw,frame_raw)
            result.append(code)
        self.rows.append({'test':self._testMethodName,'kind':'old-new-HIA','mode':mode,
                          'input_bytes':len(raw),'input_sha256':pin(raw),'output_bytes':outlen,
                          'results':result})
        return result

    def test_all_six_admitted_modes_keep_the_original_minimal_boundaries(self):
        for mode,op in ((0,0),(1,0),(1,1),(1,2),(2,0),(2,1)):
            self.paired(request(mode,op),mode,0)

    def test_every_magic_byte_and_truncated_or_extended_header_is_rejected(self):
        for mode,op in ((0,0),(1,1),(2,0)):
            raw=request(mode,op);outlen=minimum_output(mode,op)
            for at in range(8):
                bad=bytearray(raw);bad[at]^=0x80;self.paired(bytes(bad),mode,BAD,outlen=outlen)
            for n in sorted({0,1,7,8,15,16,31,63,127,len(raw)-1,len(raw)+1}):
                if n==len(raw):continue
                self.paired((raw+b'\0')[:n],mode,BAD,outlen=outlen)

    def test_every_reserved_byte_is_checked_in_all_request_variants(self):
        for mode,op,start,end in ((0,0,136,256),(1,0,96,256),(1,1,16,256),
                                   (1,2,16,256),(2,0,16,128),(2,1,16,128)):
            raw=request(mode,op);outlen=minimum_output(mode,op)
            for at in range(start,end):
                bad=bytearray(raw);bad[at]=0x81
                self.paired(bytes(bad),mode,BAD,outlen=outlen)

    def test_bind_nonzero_words_keep_all_64_bits(self):
        raw=request(0)
        for at in (8,32,48,56,64,72,88,96,104,112,120,128):
            self.paired(changed(raw,at,0),0,BAD)
            for value in (1,1<<32,1<<63,MAX):self.paired(changed(raw,at,value),0,0)
        for value,expected in ((0,BAD),(1,BAD),(7,BAD),(8,0),(16,0),(MAX-7,0),(MAX,BAD)):
            self.paired(changed(raw,16,value),0,expected)
        for value in (0,255,257,MAX):self.paired(changed(raw,24,value),0,BAD)

    def test_bind_integer_ceiling_is_the_original_signed_31_bit_boundary(self):
        raw=request(0)
        for at in (40,80):
            for value in (0,1,2147483647):self.paired(changed(raw,at,value),0,0)
            for value in (2147483648,1<<32,1<<63,MAX):self.paired(changed(raw,at,value),0,BAD)

    def test_prepare_pointer_alignment_zero_and_unrestricted_words_are_preserved(self):
        raw=request(1,0)
        for at in (16,88):
            for value in (1,1<<63,MAX):self.paired(changed(raw,at,value),1,BAD)
        for at in (24,64):
            self.paired(changed(raw,at,0),1,BAD)
            for value in (1,1<<63,MAX):self.paired(changed(raw,at,value),1,0)
        for value,expected in ((0,0),(8,0),(MAX-7,0),(1,BAD),(7,BAD),(MAX,BAD)):
            self.paired(changed(raw,32,value),1,expected)
        for at in (72,80):
            for value in (0,1,1<<63,MAX):self.paired(changed(raw,at,value),1,0)

    def test_prepare_payload_extents_keep_exact_sum_and_each_original_limit(self):
        for core,abi,path in ((1,336,1),(8388608,336,1),(1,5136,1),
                              (1,336,4095),(8388608,5136,4095)):
            raw=request(1,0,core,abi,path)
            self.paired(raw,1,0)
            self.paired(raw[:-1],1,BAD)
            self.paired(raw+b'\0',1,BAD)
        raw=request(1,0)
        for at,values in ((40,(0,8388609,MAX)),(48,(0,335,5137,MAX)),(56,(0,4096,MAX))):
            for value in values:self.paired(changed(raw,at,value),1,BAD)
        # Payload bytes have no extra lexical policy in this admission.
        self.paired(raw[:256]+b'\xff'*(len(raw)-256),1,0)

    def test_operation_discriminants_are_full_unsigned_words(self):
        for mode,op in ((1,1),(2,0)):
            raw=request(mode,op);outlen=minimum_output(mode,op)
            values=(3,255,1<<32,1<<63,MAX) if mode==1 else (2,255,1<<32,1<<63,MAX)
            for value in values:self.paired(changed(raw,8,value),mode,BAD,outlen=outlen)

    def test_output_capacity_uses_original_128_2048_and_1050624_limits(self):
        for mode,op in ((0,0),(1,0),(1,1),(1,2),(2,0),(2,1)):
            raw=request(mode,op);minimum=minimum_output(mode,op)
            for n in sorted({0,1,127,minimum-1}):self.paired(raw,mode,BAD,outlen=n)
            for n in (minimum,minimum+1):self.paired(raw,mode,0,outlen=n)

    def test_private_admission_frame_is_exact_and_rejects_unknown_mode(self):
        raw=request(0);source=ctypes.create_string_buffer(raw)
        for at in range(8):
            frame=bytearray(author.MAGIC+struct.pack('<Q',0));frame[at]^=1
            obj=ctypes.create_string_buffer(bytes(frame),16)
            code=self.direct._entry(source,len(raw),self.out,128,obj,16)
            self.assertEqual(code,BAD);self.assertEqual(self.out.raw,self.sentinel)
            self.rows.append({'test':self._testMethodName,'kind':'private-magic','offset':at,'result':code})
        for mode in (3,255,1<<32,1<<63,MAX):
            frame=ctypes.create_string_buffer(author.MAGIC+struct.pack('<Q',mode),16)
            code=self.direct._entry(source,len(raw),self.out,128,frame,16)
            self.assertEqual(code,BAD);self.assertEqual(self.out.raw,self.sentinel)
            self.rows.append({'test':self._testMethodName,'kind':'private-mode','mode':mode,'result':code})

    def test_original_physical_null_alignment_overlap_and_overflow_guards_remain(self):
        raw=request(0);source=ctypes.create_string_buffer(raw)
        saddr=ctypes.addressof(source);oaddr=ctypes.addressof(self.out);waddr=self.waddr
        base=(saddr,len(raw),oaddr,128,waddr,1<<29)
        cases=[]
        for at in (0,2,4):
            row=list(base);row[at]=0;cases.append(tuple(row))
        for wlen in (0,(1<<29)-1,(1<<29)+1,MAX):
            row=list(base);row[5]=wlen;cases.append(tuple(row))
        cases.extend(((saddr,256,oaddr,128,waddr+1,1<<29),
                      (MAX-127,256,oaddr,128,waddr,1<<29),
                      (saddr,256,MAX-63,128,waddr,1<<29),
                      (saddr,256,oaddr,128,MAX-7,1<<29),
                      (saddr,256,saddr,128,waddr,1<<29),
                      (waddr,256,oaddr,128,waddr,1<<29),
                      (saddr,256,waddr,128,waddr,1<<29)))
        for args in cases:
            results=[]
            for label in ('before','after'):
                code=self.entries[label][0](*args);results.append(code)
                self.assertEqual(code,BAD,(label,args))
            self.assertEqual(source.raw[:256],raw);self.assertEqual(self.out.raw,self.sentinel)
            self.rows.append({'test':self._testMethodName,'kind':'physical-ABI','arguments':args,'results':results})

    def test_original_two_workspace_alias_windows_remain_admitted(self):
        raw=request(1,1);source=ctypes.create_string_buffer(raw)
        saddr=ctypes.addressof(source);oaddr=ctypes.addressof(self.out)
        alias_source=self.waddr+0x1e000000;alias_output=self.waddr+0x18000000
        ctypes.memmove(alias_source,raw,len(raw));ctypes.memmove(alias_output,b'\xa5'*2048,2048)
        for source_pointer,output_pointer in ((alias_source,oaddr),(saddr,alias_output),(alias_source,alias_output)):
            for label in ('before','after'):
                code=self.entries[label][1](source_pointer,256,output_pointer,2048,self.waddr,1<<29)
                self.assertEqual(code,0)
                self.assertEqual(ctypes.string_at(alias_source,256),raw)
                self.assertEqual(ctypes.string_at(alias_output,2048),b'\xa5'*2048)
                self.assertEqual(self.out.raw,self.sentinel)
                self.rows.append({'test':self._testMethodName,'kind':'admitted-alias','entry':label,'result':code,
                                  'source_alias':source_pointer==alias_source,'output_alias':output_pointer==alias_output})

    def test_original_owner_dispatch_is_still_called_for_full_workspace(self):
        raw=request(0);source=ctypes.create_string_buffer(raw)
        for phase in (30,39,50,69,80,MAX):
            struct.pack_into('<2Q',self.workspace,0x19000000,phase,0)
            before=self.workspace[0x19000000:0x19000140]
            result=[]
            for image in (self.old_direct,self.direct):
                code=image._entry(source,len(raw),self.out,128,self.waddr,1<<29)
                result.append(code);self.assertEqual(code,BAD)
                self.assertEqual(self.workspace[0x19000000:0x19000140],before)
                self.assertEqual(self.out.raw,self.sentinel)
            self.rows.append({'test':self._testMethodName,'kind':'retained-owner','phase':phase,'results':result})

if __name__=='__main__':unittest.main()
