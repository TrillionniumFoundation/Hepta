"""Independent Python ZIP/CSV/hash oracle for the actual HIA archive image."""
from __future__ import annotations
import argparse,base64,csv,ctypes,hashlib,io,json,random,stat,struct,time,zipfile
from pathlib import Path
from hepta.hia_json_preflight_native import NativeHiaJsonImage

WORK = 256 << 10
PREFIX='hia_core-0.3.0.data/scripts/'
DIST='hia_core-0.3.0.dist-info/'
INVALID,SHORT,DIGEST=0xffffffff,0xfffffffe,0xfffffffd
META=b'Metadata-Version: 2.1\nName: hia-core\nVersion: 0.3.0\nSummary: HIA Core\nRequires-Python: >=3.11\n\n'
WHEEL=b'Wheel-Version: 1.0\nGenerator: hepta.hia.native-wheel.v1\nRoot-Is-Purelib: false\nTag: py3-none-linux_x86_64\n'

def package(rows):
    body=b''.join(struct.pack('<QQQ',len(n),m,len(b))+n+b for n,m,b in rows)
    extended=len(rows)>256 or 24+len(body)>(128<<20)
    return struct.pack('<8sQQ',b'HIAREL02' if extended else b'HIAREL01',len(rows),0)+body

def request(raw,op=0):
    return struct.pack('<8sQQ',b'HIANWQ01',op,len(raw))+hashlib.sha256(raw).digest()+bytes(8)+raw

class Utf8ZipInfo(zipfile.ZipInfo):
    def _encodeFilenameFlags(self):
        return self.filename.encode('utf8'),self.flag_bits|0x800

def reference(rows):
    raw=package(rows)
    members=[(PREFIX+n.decode('ascii'),m,b) for n,m,b in sorted(rows)]
    provenance=json.dumps({'schema':'hepta.hia.native-wheel-package.v1','package_sha256':hashlib.sha256(raw).hexdigest(),'package_bytes':len(raw),'member_count':len(rows)},separators=(',',':')).encode()+b'\n'
    members.extend([(DIST+'METADATA',0o400,META),(DIST+'WHEEL',0o400,WHEEL),(DIST+'native-package.json',0o400,provenance)])
    record=io.StringIO(newline='');writer=csv.writer(record,lineterminator='\n')
    for name,mode,body in members:
        writer.writerow([name,'sha256='+base64.urlsafe_b64encode(hashlib.sha256(body).digest()).rstrip(b'=').decode(),str(len(body))])
    writer.writerow([DIST+'RECORD','',''])
    members.append((DIST+'RECORD',0o400,record.getvalue().encode()))
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w',compression=zipfile.ZIP_STORED,allowZip64=False) as z:
        for name,mode,body in members:
            info=Utf8ZipInfo(name,(1980,1,1,0,0,0));info.create_system=3;info.create_version=20;info.extract_version=20;info.external_attr=(stat.S_IFREG|mode)<<16
            z.writestr(info,body)
    return stream.getvalue(),members

class Calls:
    def __init__(self,path):
        image=path.read_bytes();self.digest=hashlib.sha256(image).hexdigest();self.native=NativeHiaJsonImage(image,self.digest)
        self.work=ctypes.create_string_buffer(b'G'*16+b'\xa5'*WORK+b'G'*16,WORK+32);self.count=0
    def run(self,wire,capacity,work_n=WORK):
        src=ctypes.create_string_buffer(b'S'*16+wire+b'S'*16,len(wire)+32)
        out=ctypes.create_string_buffer(b'O'*16+b'\xa7'*capacity+b'O'*16,capacity+32)
        result=self.native._entry(ctypes.addressof(src)+16,len(wire),ctypes.addressof(out)+16,capacity,ctypes.addressof(self.work)+16,work_n)
        self.count+=1
        assert src.raw==b'S'*16+wire+b'S'*16,'input or source canary changed'
        assert out.raw[:16]==out.raw[-16:]==b'O'*16,'output canary changed'
        assert self.work.raw[:16]==self.work.raw[-16:]==b'G'*16,'workspace canary changed'
        body=out.raw[16:-16]
        if result in (INVALID,SHORT,DIGEST):assert body==b'\xa7'*capacity,'error published partial output'
        else:assert result<=capacity and body[result:]==b'\xa7'*(capacity-result),'output beyond returned extent changed'
        return result,body[:result] if result<=capacity else body

def qualify(root,image):
    root.mkdir(mode=0o700,exist_ok=False);begin=time.monotonic_ns();call=Calls(image);rows_log=[]
    rng=random.Random(0x9cd63dc)
    valid=[[(b'plain.dat',0o400,b'x')],[(b'z.bin',0o400,b'z'),(b'A.data',0o400,b'a'),(b'aa.data',0o400,b'b')],[(b'empty.dat',0o400,b'')]]
    for size in (1,7,8,31,32,55,56,63,64,65,127,128,129,255,256,257,4095,4096,4097,65535,65536,65537):
        valid.append([(b'payload.bin',0o400,rng.randbytes(size))])
    for count in (2,3,4,7,8,31,64,128,256,257,319,384):
        rows=[(f'row-{i:04}.bin'.encode(),0o400,rng.randbytes(1+rng.randrange(140))) for i in range(count)];rng.shuffle(rows);valid.append(rows)
    for index,rows in enumerate(valid):
        raw=package(rows);want,members=reference(rows)
        status,measure=call.run(request(raw),32+17)
        assert status==32,(index,status)
        magic,n,count,record_n=struct.unpack('<8sQQQ',measure)
        assert magic==b'HIANWR01' and n==len(want) and count==len(members) and record_n==len(members[-1][2]),(index,measure.hex(),len(want))
        status,got=call.run(request(raw,1),n+23)
        if got!=want:
            (root/f'case-{index}.actual.whl').write_bytes(got);(root/f'case-{index}.expected.whl').write_bytes(want)
        assert status==n and got==want,(index,status,n,next((i for i,(a,b) in enumerate(zip(got,want)) if a!=b),None))
        with zipfile.ZipFile(io.BytesIO(got)) as z:
            assert z.testzip() is None
            assert [(v.filename,z.read(v),(v.external_attr>>16)&0o777) for v in z.infolist()]==[(n,b,m) for n,m,b in members]
        status,_=call.run(request(raw,1),n-1);assert status==SHORT
        rows_log.append({'case':index,'package_bytes':len(raw),'members':len(rows),'wheel_bytes':n,'package_sha256':hashlib.sha256(raw).hexdigest(),'wheel_sha256':hashlib.sha256(got).hexdigest()})
    raw=package([(b'x',0o400,b'x')]);wire=request(raw)
    malformed=[]
    for stop in range(len(wire)):malformed.append((f'truncated-{stop}',wire[:stop],INVALID))
    for at,value in [(0,1),(8,2),(16,0),(56,1),(64,0),(72,0),(72,385),(72,65532),(80,1),(88,0),(88,128),(96,0o600),(104,0),(104,1<<63)]:
        b=bytearray(wire);struct.pack_into('<Q',b,at,value);malformed.append((f'word-{at}-{value}',bytes(b),INVALID))
    for name in (b'.',b'..',b'a/b',b'a\\b',b'a\0b',b'a,b',b'a.py',b'a.pyc',b'a.pyo',b'a.pth',b'\xff'):
        malformed.append((repr(name),request(package([(name,0o400,b'x')])),INVALID))
    malformed.append(('duplicate',request(package([(b'a',0o400,b'a'),(b'a',0o400,b'b')])),INVALID))
    malformed.append(('non-ELF-executable',request(package([(b'hia',0o500,b'#!/bin/sh\ntrue\n')])),INVALID))
    malformed.append(('empty-executable',request(package([(b'hia',0o500,b'')])),INVALID))
    malformed.append(('unexpected-extended-small',request(b'HIAREL02'+raw[8:]),INVALID))
    many=package([(f'x{i}'.encode(),0o400,b'') for i in range(257)])
    malformed.append(('unexpected-v1-count',request(b'HIAREL01'+many[8:]),INVALID))
    malformed.append(('package-trailing',request(raw+b'x'),INVALID))
    bad=bytearray(wire);bad[24]^=1;malformed.append(('wrong-digest',bytes(bad),DIGEST))
    for name,wire,status in malformed:
        got,_=call.run(wire,1024);assert got==status,(name,got,status)
    for capacity in (0,1,7,8,31):
        got,_=call.run(request(raw),capacity);assert got==SHORT
    got,_=call.run(request(raw),32,WORK-1);assert got==SHORT
    report={'schema':'hepta.native-wheel-archive-component.v1','passed':True,'scope':'actual current9cd B3 compiled new HIA component, independent ZIP/CSV/SHA256/CRC oracle; not installed release or public API retirement','image_sha256':call.digest,'calls':call.count,'valid_cases':len(valid),'rejection_cases':len(malformed),'guards':True,'rows':rows_log,'wall_ns':time.monotonic_ns()-begin,'whole_native_delivery_qualified':False}
    (root/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps({k:report[k] for k in ('passed','calls','valid_cases','rejection_cases','wall_ns')}),flush=True)
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--image',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();qualify(a.output,a.image)
