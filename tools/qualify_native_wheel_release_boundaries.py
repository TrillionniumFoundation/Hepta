"""Exercise actual original package boundaries with deterministic sparse inputs.

All successful outputs are compared in full with an independent envelope
construction. The retained recipe and full hashes reconstruct every input and
expected byte; no randomized or unrecorded source is used.
"""
from pathlib import Path
import argparse,ctypes,hashlib,json,mmap,struct,time
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.qualify_native_wheel_release import elf

def qualify(image,output):
    output.mkdir(mode=0o700,exist_ok=False)
    raw=image.read_bytes();native=NativeHiaJsonImage(raw,hashlib.sha256(raw).hexdigest())
    report={'schema':'hepta.native-wheel-release-boundaries.v1','passed':False,
            'image_sha256':hashlib.sha256(raw).hexdigest(), 'cases':[]}
    for name,total,old_size,new_size,valid in (
        ('v1-to-v2',(128<<20),176,177,True),
        ('v2-to-v1',(128<<20)+1,177,176,True),
        ('simultaneous-max-package-and-dispatch',(256<<20),(4<<20),(4<<20),True),
        ('new-package-above-original-max',(256<<20),176,177,False)):
        old=elf(old_size,7);new=elf(new_size,29)
        count=2;data_size=total-24-27-len(old)-28
        package_prefix=struct.pack('<8sQQQQQ',b'HIAREL02' if total>128<<20 else b'HIAREL01',count,0,3,0o500,len(old))+b'hia'+old+struct.pack('<QQQ',4,0o400,data_size)+b'data'
        n=128+total+len(new)
        source=mmap.mmap(-1,n+32);saddr=ctypes.addressof(ctypes.c_char.from_buffer(source))
        source[:16]=source[-16:]=b'S'*16
        source[16:48]=struct.pack('<8sQQQ',b'HIANDP01',1,total,len(new))
        source[144:144+len(package_prefix)]=package_prefix
        source[144+total:-16]=new
        sm=memoryview(source)
        source[48:80]=hashlib.sha256(sm[144:144+total]).digest()
        source[80:112]=hashlib.sha256(old).digest();source[112:144]=hashlib.sha256(new).digest()
        expected_total=total-len(old)+len(new)
        out_n=expected_total if valid else 64
        actual=mmap.mmap(-1,out_n+32);addr=ctypes.addressof(ctypes.c_char.from_buffer(actual))
        actual[:16]=actual[-16:]=b'O'*16
        for at in range(16,16+out_n,1<<20):actual[at:min(at+(1<<20),16+out_n)]=b'\xa7'*min(1<<20,16+out_n-at)
        work=ctypes.create_string_buffer(b'W'*16+bytes(262144)+b'W'*16,262176)
        before=hashlib.sha256(sm).hexdigest();started=time.monotonic_ns();cpu=time.process_time_ns()
        result=native._entry(saddr+16,n,addr+16,out_n,ctypes.addressof(work)+16,262144)
        elapsed=time.monotonic_ns()-started;cpu=time.process_time_ns()-cpu
        assert hashlib.sha256(sm).hexdigest()==before
        assert actual[:16]==actual[-16:]==b'O'*16 and work.raw[:16]==work.raw[-16:]==b'W'*16
        am=memoryview(actual)
        if valid:
            assert result==expected_total,(name,result)
            expected=mmap.mmap(-1,expected_total)
            ep=struct.pack('<8sQQQQQ',b'HIAREL02' if expected_total>128<<20 else b'HIAREL01',count,0,3,0o500,len(new))+b'hia'+new+struct.pack('<QQQ',4,0o400,data_size)+b'data'
            expected[:len(ep)]=ep
            em=memoryview(expected)
            for at in range(0,expected_total,1<<20):
                assert am[16+at:16+min(at+(1<<20),expected_total)]==em[at:min(at+(1<<20),expected_total)],(name,at)
            out_sha=hashlib.sha256(em).hexdigest();em.release();expected.close()
        else:
            assert result==0xffffffff and am[16:-16]==b'\xa7'*64,(name,result)
            out_sha=hashlib.sha256(am[16:-16]).hexdigest()
        row={'name':name,'passed':True,'original_package_bytes':total,'output_package_bytes':expected_total,
             'old_elf_size':old_size,'old_elf_seed':7,'new_elf_size':new_size,'new_elf_seed':29,
             'zero_data_bytes':data_size,'input_with_guards_sha256':before,'result':result,
             'output_sha256':out_sha,'full_expected_bytes_equal':valid,'rejection_writes_nothing':not valid,
             'all_canaries_unchanged':True,'input_unchanged':True,'wall_ns':elapsed,'cpu_ns':cpu}
        report['cases'].append(row);print(json.dumps(row),flush=True)
        (output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
        sm.release();source.close();am.release();actual.close()
    report['passed']=True
    (output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--image',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();qualify(a.image,a.output)
