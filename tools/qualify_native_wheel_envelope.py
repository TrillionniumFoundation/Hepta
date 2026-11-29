"""Exercise the original 128/256 MiB package envelope on the real HIA image.

Sparse zero mappings keep the boundary inputs exact without retaining several
large fixture copies. Full original bytes are hashed before and after each call.
Small component cases separately compare every emitted ZIP byte to zipfile.
"""
from __future__ import annotations
import argparse,base64,ctypes,hashlib,json,mmap,struct,time
from pathlib import Path
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.qualify_native_wheel_archive import WORK,META,WHEEL,PREFIX,DIST,INVALID


def qualify(image,output):
    output.mkdir(mode=0o700,exist_ok=False)
    body=image.read_bytes();native=NativeHiaJsonImage(body,hashlib.sha256(body).hexdigest())
    work=ctypes.create_string_buffer(b'W'*16+b'\xa5'*WORK+b'W'*16,WORK+32)
    rows=[]
    name=b'boundary.bin'
    for raw_n in ((128<<20),(128<<20)+1,(256<<20)+1):
        size=raw_n-48-len(name)
        view=mmap.mmap(-1,raw_n+64+32)
        address=ctypes.addressof(ctypes.c_char.from_buffer(view))
        view[:16]=view[-16:]=b'S'*16
        magic=b'HIAREL02' if raw_n>(128<<20) else b'HIAREL01'
        view[16:16+64]=struct.pack('<8sQQ',b'HIANWQ01',0,raw_n)+bytes(40)
        view[80:80+48+len(name)]=struct.pack('<8sQQQQQ',magic,1,0,len(name),0o400,size)+name
        mv=memoryview(view)
        digest=hashlib.sha256(mv[80:-16]).digest()
        view[40:72]=digest
        data_sha=hashlib.sha256(mv[80+48+len(name):-16]).digest()
        package_json=json.dumps({'schema':'hepta.hia.native-wheel-package.v1','package_sha256':digest.hex(),'package_bytes':raw_n,'member_count':1},separators=(',',':')).encode()+b'\n'
        members=[(PREFIX+name.decode(),size,data_sha),(DIST+'METADATA',len(META),hashlib.sha256(META).digest()),(DIST+'WHEEL',len(WHEEL),hashlib.sha256(WHEEL).digest()),(DIST+'native-package.json',len(package_json),hashlib.sha256(package_json).digest())]
        record=b''.join((n+',sha256='+base64.urlsafe_b64encode(d).rstrip(b'=').decode()+','+str(sz)+'\n').encode() for n,sz,d in members)+(DIST+'RECORD,,\n').encode()
        members.append((DIST+'RECORD',len(record),b''))
        total=sum(30+len(n)+sz+46+len(n) for n,sz,_ in members)+22
        for variant in ('matching','wrong-version') if raw_n<=(256<<20) else ('above-original-limit',):
            if variant=='wrong-version':view[80:88]=b'HIAREL01' if magic==b'HIAREL02' else b'HIAREL02'
            before=hashlib.sha256(mv).hexdigest()
            out=ctypes.create_string_buffer(b'O'*16+b'\xa7'*32+b'O'*16,64)
            started=time.monotonic_ns();cpu=time.process_time_ns()
            got=native._entry(address+16,raw_n+64,ctypes.addressof(out)+16,32,ctypes.addressof(work)+16,WORK)
            cpu=time.process_time_ns()-cpu;wall=time.monotonic_ns()-started
            after=hashlib.sha256(mv).hexdigest()
            assert before==after,'input changed'
            assert out.raw[:16]==out.raw[-16:]==b'O'*16
            assert work.raw[:16]==work.raw[-16:]==b'W'*16
            if variant=='matching':
                assert got==32 and struct.unpack('<8sQQQ',out.raw[16:48])==(b'HIANWR01',total,5,len(record)),(raw_n,got)
            else:
                assert got==INVALID and out.raw[16:48]==b'\xa7'*32,(variant,raw_n,got)
            rows.append({'package_bytes':raw_n,'variant':variant,'result':got,'wire_sha256':before,'source_unchanged':True,'cpu_ns':cpu,'wall_ns':wall,'wheel_bytes':total if got==32 else None})
            print(json.dumps(rows[-1]),flush=True)
        mv.release();view.close()
    report={'schema':'hepta.native-wheel-original-envelope.v1','passed':True,'image_sha256':hashlib.sha256(body).hexdigest(),'rows':rows,'guards':True,'original_release_policy_sha256':'a2a3c17dbf9819aacd70b323621bef3de84cf84f1616bb613d8930211a9ecb2e','whole_native_delivery_qualified':False}
    (output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    return report

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--image',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();qualify(a.image,a.output)
