"""Native ABI guards, error continuation, and declared record effect order."""
from pathlib import Path
import argparse,ctypes as C,hashlib,json,mmap,struct

def word(b,at):return struct.unpack_from('<Q',b,at)[0]
def request(mode=0,feedback=0,value=0,version=14,query=0):return struct.pack('<8s5Q',b'HIAVPQ01',mode,feedback,value,version,query)

def qualify(image,output):
    raw=image.read_bytes();output.mkdir(mode=0o700,exist_ok=False)
    mapping=mmap.mmap(-1,len(raw),prot=mmap.PROT_READ|mmap.PROT_WRITE);mapping.write(raw)
    view=(C.c_ubyte*len(raw)).from_buffer(mapping);address=C.addressof(view)
    libc=C.CDLL(None,use_errno=True);libc.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int];libc.mprotect.restype=C.c_int
    if libc.mprotect(address,len(raw),mmap.PROT_READ|mmap.PROT_EXEC):raise OSError(C.get_errno(),'mprotect')
    fn=C.CFUNCTYPE(C.c_uint32,C.c_void_p,C.c_uint64,C.c_void_p,C.c_uint64,C.c_void_p,C.c_uint64)(address)
    rows=[];calls=0
    def call(s,work=bytes(48),outn=64,wn=None):
        nonlocal calls
        calls+=1
        src=C.create_string_buffer(b'\x91'*16+s+b'\x92'*16)
        out=C.create_string_buffer(b'\xa1'*16+b'\xa5'*max(64,outn)+b'\xa2'*16)
        w=C.create_string_buffer(b'\xb1'*16+work+b'\xb2'*16)
        rc=int(fn(C.addressof(src)+16,len(s),C.addressof(out)+16,outn,C.addressof(w)+16,len(work) if wn is None else wn))
        assert src.raw[:16+len(s)+16]==b'\x91'*16+s+b'\x92'*16
        assert out.raw[:16]==b'\xa1'*16 and out.raw[16+max(64,outn):16+max(64,outn)+16]==b'\xa2'*16
        assert w.raw[:16]==b'\xb1'*16 and w.raw[16+len(work):16+len(work)+16]==b'\xb2'*16
        return rc,out.raw[16:16+max(64,outn)],w.raw[16:16+len(work)]
    expected={
        (0,12):[2,2,12],(0,14):[2,2,12],
        (1,12):[1,1,6,7,10,11],(1,14):[1,1,6,7,10,11],
        (2,12):[1,1,3,10,10,1,1,6,1,1,6,4,10,10,11],
        (2,14):[3,1,1,3,10,10,1,1,4,10,10,5,10,1,1,4,10,10,11],
        (6,12):[1,22,10,11],(6,14):[1,22,10,11]}
    for version in (12,14):
        for mode in range(7):
            for choice in (0,1):
                work=bytes(48);feedback=value=0;effects=[];states=[]
                for n in range(64):
                    rc,out,work=call(request(mode,feedback,value,version),work)
                    if rc==0:break
                    assert rc==1 and out[:8]==b'HIAVPE01' and word(out,56)==0,(mode,version,rc)
                    effects.append(word(out,8));states.append(work)
                    if word(out,8)==18:
                        rc,err,after=call(request(mode,2,0,version),work)
                        assert rc==2 and err==b'\xa5'*64 and word(after,32)==3
                        work=after;break
                    feedback=1
                    # True class identity and field truth; different objects.
                    value=(int(word(out,48)!=1) if mode==2 and version==14 and word(out,8)==3 else 1)
                    if choice==0:value=0
                    if word(out,8) not in (3,5,13,14,19):value=0
                else:raise AssertionError('unbounded native effects')
                if (mode,version) in expected and choice==1:assert effects==expected[(mode,version)],(mode,version,effects)
                assert word(work,32) in (2,3)
                rc,out,unchanged=call(request(mode,1,0,version),work)
                assert rc==0xffffffff and out==b'\xa5'*64 and unchanged==work
                for position,pending in enumerate(states):
                    rc,out,after=call(request(mode,2,0,version),pending)
                    assert rc==2 and out==b'\xa5'*64 and word(after,32)==3
                    assert after[:32]==pending[:32] and after[40:]==pending[40:]
                rows.append(dict(mode=mode,version=version,choice=choice,effects=effects,error_positions=len(states)))
    invalid=[]
    for at,val in ((0,0),(8,8),(16,3),(24,2),(32,11),(32,13),(32,15),(40,1)):
        b=bytearray(request());struct.pack_into('<Q',b,at,val);invalid.append((bytes(b),bytes(48),64,None))
    invalid += [(request()[:n],bytes(48),64,None) for n in (0,1,7,8,24,40,47)]
    invalid += [(request()+b'\0',bytes(48),64,None)]
    invalid += [(request(),bytes(48),n,None) for n in (0,1,8,32,63)]
    invalid += [(request(),bytes(48),64,n) for n in (0,1,40,47,49)]
    for at in range(0,48,8):
        w=bytearray(48);struct.pack_into('<Q',w,at,1);invalid.append((request(),bytes(w),64,None))
    _,_,pending=call(request())
    for at,val in ((0,0),(8,0),(8,1000),(16,1),(24,12),(32,2),(40,1)):
        w=bytearray(pending);struct.pack_into('<Q',w,at,val);invalid.append((request(feedback=1),bytes(w),64,None))
    for s,w,on,wn in invalid:
        rc,out,after=call(s,w,on,wn);assert rc==0xffffffff and out==b'\xa5'*max(64,on) and after==w
    literals=[]
    names=('canonical_bytes','structured_bytes','__class__','__qualname__','__setattr__','__delattr__',
           'cannot assign to field ','cannot delete field ','(canonical_bytes=',', structured_bytes=',')','...','decode','utf-8')
    for i,text in enumerate(names):
        rc,out,w=call(request(7,version=0,query=i))
        assert rc==3 and out[:8]==b'HIAVPL01' and word(out,8)==len(text) and out[16:16+len(text)]==text.encode() and w==bytes(48)
        literals.append(text)
    report=dict(schema='hepta.verified-record-native-abi.v1',passed=True,image=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()),
        paths=rows,actual_native_calls=calls,refusal_controls=len(invalid),literal_controls=len(literals),all_canaries_preserved=True,
        immutable_source_preserved=True,refusals_leave_output_and_state_unchanged=True,
        contract='disjoint immutable request, output and state buffers; no alias admission',mapping='RW construction followed by RX before execution')
    (output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps(dict(passed=True,paths=len(rows),refusals=len(invalid),literals=len(literals))),flush=True)
    del fn,view;mapping.close()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('image','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();qualify(a.image,a.output)
