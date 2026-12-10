"""Actual native old/new frame controls for the explicit tenth register slot."""
from __future__ import annotations
import ctypes,hashlib,json,os,struct,time,unittest
from pathlib import Path
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools import generate_hia_core_edit_packer as author

ROOT=Path(__file__).resolve().parents[1]
OLD='tests/fixtures/hia_core_edit_packer_before.hepta'
NEW='examples/hia_bootstrap/core_edit/packer.hepta'
OLD_SHA='c905b16390f67871628f9958812cc92ac57ce88a373d2d80852555862a1f49d9'
LIMIT=4198400

def digest(raw):return hashlib.sha256(raw).hexdigest()
def identity(p):
    s=p.stat()
    return [getattr(s,k) for k in ('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')]
def frame(tag,parts,calls=3,*,slots=None):
    slots=slots if slots is not None else {b'HIACED02':4,b'HIACED03':6,b'HIACED04':9,b'HIACED05':10}[tag]
    stub=b''.join(b'\xe8'+bytes(4) for _ in range(calls))+b'\xc3'
    rows=b''.join(struct.pack('<QQ',1+5*i,i%len(parts)) for i in range(calls))
    return (struct.pack('<8s3Q',tag,len(stub),calls,len(parts))
            +struct.pack('<'+'Q'*slots,*[len(p) for p in parts],*[0]*(slots-len(parts)))
            +rows+stub+b''.join(parts))

def expected(parts,calls=3):
    stub=b''.join(b'\xe8'+bytes(4) for _ in range(calls))+b'\xc3'
    body=bytearray(stub);starts=[]
    for part in parts:
        body.extend(bytes((-(176+len(body)))%8));starts.append(176+len(body));body.extend(part)
    size=176+len(body)
    for i in range(calls):
        hole=1+5*i
        struct.pack_into('<I',body,hole,(starts[i%len(parts)]-(176+hole+4))&0xffffffff)
    ident=b'\x7fELF\x02\x01\x01'+bytes(9)
    elf=struct.pack('<16sHHIQQQIHHHHHH',ident,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)
    elf+=struct.pack('<II6Q',1,5,0,0x400000,0x400000,size,size,4096)
    elf+=struct.pack('<II6Q',0x6474e551,6,0,0,0,0,0,16)
    return elf+body

class RegisterFrameNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out=Path(os.environ['HIA_REGISTER_FRAME_EVIDENCE']);cls.out.mkdir(mode=0o700)
        b3=Path(os.environ['HIA_REGISTER_FRAME_COMPILER'])
        paths=[ROOT/OLD,ROOT/NEW,ROOT/'tools/generate_hia_core_edit_packer.py',Path(__file__),b3]
        cls.before={str(p):(p.read_bytes(),identity(p)) for p in paths}
        old=(ROOT/OLD).read_bytes();new=(ROOT/NEW).read_bytes()
        if digest(old)!=OLD_SHA:raise AssertionError('complete old packer fixture changed')
        if new!=author.render().encode():raise AssertionError('new packer differs from complete original author successor')
        raw=b3.read_bytes();compiler=NativeHiaJsonImage(raw,digest(raw))
        cls.images={};cls.rows=[];cls.compiles=[]
        for name,src in [('old',old),('new',new)]:
            s=ctypes.create_string_buffer(src);o=ctypes.create_string_buffer(1<<20);w=ctypes.create_string_buffer(1<<20)
            n=int(compiler._entry(ctypes.addressof(s),len(src),ctypes.addressof(o),1<<20,ctypes.addressof(w),1<<20))
            if not (176<=n<=1<<20):raise AssertionError((name,'native compilation refused',n))
            image=o.raw[:n];cls.images[name]=NativeHiaJsonImage(image,digest(image))
            (cls.out/(name+'.flat')).write_bytes(image)
            cls.compiles.append({'name':name,'source_bytes':len(src),'source_sha256':digest(src),'image_bytes':n,'image_sha256':digest(image)})
    @classmethod
    def tearDownClass(cls):
        unchanged=all(p.read_bytes()==raw and identity(p)==st for key,(raw,st) in cls.before.items() for p in [Path(key)])
        record={'schema':'hepta.hia.register-frame-native-controls.v1','source_and_images_unchanged':unchanged,
                'native_compilations':cls.compiles,'native_calls':cls.rows,'whole_cold_qualified':False,'installed_qualified':False}
        (cls.out/'observations.json').write_text(json.dumps(record,sort_keys=True,indent=2)+'\n')
        if not unchanged:raise AssertionError('native frame source or compiler changed')
    def run_image(self,name,raw,capacity=LIMIT):
        s=ctypes.create_string_buffer(raw);o=ctypes.create_string_buffer(capacity+32);w=ctypes.create_string_buffer(1<<20)
        ctypes.memset(ctypes.addressof(o),0xa5,capacity+32)
        at=time.monotonic();n=int(self.images[name]._entry(ctypes.addressof(s),len(raw),ctypes.addressof(o),capacity,ctypes.addressof(w),1<<20))
        self.assertEqual(o.raw[capacity:],b'\xa5'*32)
        if n in (3,16):self.assertEqual(o.raw,b'\xa5'*(capacity+32))
        elif n<=capacity:self.assertEqual(o.raw[n:],b'\xa5'*(capacity+32-n))
        self.rows.append({'image':name,'input_bytes':len(raw),'input_sha256':digest(raw),'capacity':capacity,
                          'returned':n,'output_sha256':digest(o.raw[:n]) if 176<=n<=capacity else None,
                          'seconds':time.monotonic()-at})
        return n,o.raw[:n] if 176<=n<=capacity else b''
    def pair(self,raw,want):
        for name in ('old','new'):
            with self.subTest(image=name):
                n,got=self.run_image(name,raw)
                if isinstance(want,int):self.assertEqual(n,want)
                else:self.assertEqual((n,got),(len(want),want))
    def test_all_old_frame_roles_are_byte_identical(self):
        for tag,counts in [(b'HIACED02',range(1,5)),(b'HIACED03',range(5,7)),(b'HIACED04',range(7,10))]:
            for count in counts:
                parts=[bytes([37+i])* (7+3*i) for i in range(count)]
                with self.subTest(tag=tag,count=count):self.pair(frame(tag,parts),expected(parts))
    def test_new_frame_requires_exact_ten_parts_and_twelve_calls(self):
        parts=[bytes([i+1])*(9+i) for i in range(10)];raw=frame(b'HIACED05',parts,12)
        n,out=self.run_image('new',raw);self.assertEqual((n,out),(len(expected(parts,12)),expected(parts,12)))
        self.assertEqual(self.run_image('old',raw)[0],16)
        for count,calls in [(9,12),(10,11),(10,13),(1,12)]:
            self.assertEqual(self.run_image('new',frame(b'HIACED05',parts[:count],calls))[0],16)
    def test_old_tags_cannot_claim_the_new_slot(self):
        parts=[bytes([i+1])*8 for i in range(10)]
        for tag in (b'HIACED02',b'HIACED03',b'HIACED04'):
            self.pair(frame(tag,parts,12,slots=10),16)
    def test_explicit_complete_output_capacity_is_enforced(self):
        parts=[bytes([i+1])*(9+i) for i in range(10)];raw=frame(b'HIACED05',parts,12);want=expected(parts,12)
        self.assertEqual(self.run_image('new',raw,len(want)-1)[0],3)
        self.assertEqual(self.run_image('new',raw,len(want)),(len(want),want))
        oldparts=parts[:4];oldraw=frame(b'HIACED02',oldparts);oldwant=expected(oldparts)
        for name in ('old','new'):
            self.assertEqual(self.run_image(name,oldraw,len(oldwant)-1)[0],3)
            self.assertEqual(self.run_image(name,oldraw,len(oldwant)),(len(oldwant),oldwant))
    def test_original_total_and_per_part_limits_are_preserved(self):
        parts=[b'x'*(2<<20),b'y'*(2<<20)]
        self.pair(frame(b'HIACED02',parts),expected(parts))
        self.pair(frame(b'HIACED02',parts+[b'z'*4096]),3)
        self.pair(frame(b'HIACED02',[b'x'*((2<<20)+1)]),16)
        parts=[b'x'*((2<<20)+1),*[b'y']*9]
        self.assertEqual(self.run_image('new',frame(b'HIACED05',parts,12))[0],16)
    def test_archived_old_launcher_exception_remains_exact(self):
        rawsize=8<<20;chunks=[]
        for i in range(16):
            stored=140000
            chunks.append(struct.pack('<QQ',stored,524288)+bytes([i])*stored)
        archive=struct.pack('<QQ',3544421156595517768,rawsize)+b''.join(chunks)
        parts=[b'\xc3',archive,b'\xc3'];raw=frame(b'HIACED02',parts,2)
        self.pair(raw,expected(parts,2))
        self.pair(frame(b'HIACED02',[archive,b'\xc3',b'\xc3'],2),16)
        self.pair(frame(b'HIACED02',parts,3),16)
        malformed=bytearray(archive);struct.pack_into('<Q',malformed,24,524287)
        self.pair(frame(b'HIACED02',[b'\xc3',bytes(malformed),b'\xc3'],2),16)
    def test_original_call_and_stub_limits_and_holes_remain_closed(self):
        parts=[b'abc']*4
        for n in (0,33):
            self.pair(frame(b'HIACED02',parts,n),16)
        for tag,count,calls in ((b'HIACED02',4,3),(b'HIACED05',10,12)):
            raw=frame(tag,[b'abc']*count,calls);prefix=32+8*(10 if tag==b'HIACED05' else 4)
            mutations=[]
            for offset,value in [(8,4),(8,8017),(prefix,0),(prefix,5*calls-1),(prefix+8,count),(prefix+16,1)]:
                m=bytearray(raw);struct.pack_into('<Q',m,offset,value);mutations.append(bytes(m))
            m=bytearray(raw);m[prefix+16*calls+1]=1;mutations.append(bytes(m))
            m=bytearray(raw);m[prefix+16*calls]=0x90;mutations.append(bytes(m))
            for m in mutations:
                if tag==b'HIACED02':self.pair(m,16)
                else:self.assertEqual(self.run_image('new',m)[0],16)
    def test_rip_relative_lea_relocation_remains_supported(self):
        parts=[b'abc',b'defghi'];tag=b'HIACED02';stub=b'\x48\x8d\x05'+bytes(4)+b'\xc3'
        raw=struct.pack('<8s3Q4Q2Q',tag,len(stub),1,2,3,6,0,0,3,1)+stub+b''.join(parts)
        old=self.run_image('old',raw);new=self.run_image('new',raw)
        self.assertGreater(old[0],176);self.assertEqual(old,new)
        target=176+len(stub);target=(target+7)&~7;target+=3;target=(target+7)&~7
        self.assertEqual(struct.unpack_from('<i',old[1],179)[0],target-183)
    def test_header_extent_truncation_trailing_bytes_and_unknown_magic(self):
        for tag,count,calls in ((b'HIACED02',4,3),(b'HIACED05',10,12)):
            raw=frame(tag,[b'abc']*count,calls)
            cases=[b'',raw[:63],raw[:-1],raw+b'x',b'HIACED06'+raw[8:]]
            m=bytearray(raw);struct.pack_into('<Q',m,32,0);cases.append(bytes(m))
            m=bytearray(raw);struct.pack_into('<Q',m,32,0xffffffffffffffff);cases.append(bytes(m))
            for m in cases:
                if tag==b'HIACED02':self.pair(m,16)
                else:self.assertEqual(self.run_image('new',m)[0],16)
