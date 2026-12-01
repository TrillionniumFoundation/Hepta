"""Actual native state ABI: independent effects, faults and refusal canaries."""
from pathlib import Path
import argparse, ctypes as C, hashlib, json, mmap, struct


def word(buf, offset):
    return struct.unpack_from('<Q', buf, offset)[0]


def request(mode=0, feedback=0, value=0, version=14, query=0, magic=b'HIAVSQ01'):
    return struct.pack('<8s5Q', magic, mode, feedback, value, version, query)


def qualify(image, output):
    raw=image.read_bytes()
    output.mkdir(mode=0o700,exist_ok=False)
    mapping=mmap.mmap(-1,len(raw),prot=mmap.PROT_READ|mmap.PROT_WRITE)
    mapping.write(raw)
    view=(C.c_ubyte*len(raw)).from_buffer(mapping)
    address=C.addressof(view)
    libc=C.CDLL(None,use_errno=True)
    libc.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int]
    libc.mprotect.restype=C.c_int
    if libc.mprotect(address,len(raw),mmap.PROT_READ|mmap.PROT_EXEC):
        raise OSError(C.get_errno(),'mprotect')
    fn=C.CFUNCTYPE(C.c_uint32,C.c_void_p,C.c_uint64,C.c_void_p,C.c_uint64,C.c_void_p,C.c_uint64)(address)
    calls=0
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

    traces=[]
    all_pending=[]
    for version in (12,14):
        for mode in (0,1):
            for fields in (0,1,2):
                for custom in (False,True):
                    work=bytes(48)
                    feedback=value=0
                    first_is=True
                    collected=custom
                    enumerated=visited=0
                    effects=[]
                    pending=[]
                    for _ in range(256):
                        rc,out,work=call(request(mode,feedback,value,version),work)
                        if rc==0:
                            break
                        assert rc==1 and out[:8]==b'HIAVSE01' and word(out,56)==0
                        op=word(out,8)
                        assert op in (3,10,11,12,16,*range(64,81)),op
                        effects.append(op)
                        pending.append(work)
                        feedback=1
                        value=0
                        if op==3:
                            value=int(not custom) if first_is else 1
                            first_is=False
                        elif op==68:
                            collected=True
                        elif op==70:
                            if collected:
                                value=int(visited<fields)
                                visited+=value
                            else:
                                value=int(enumerated<fields)
                                enumerated+=value
                    else:
                        raise AssertionError('finite state scenario did not terminate')
                    assert visited==fields
                    assert effects.count(71 if mode==0 else 72)==fields
                    assert effects[-1]==(11 if mode==0 else 12)
                    assert word(work,32)==2
                    rc,out,after=call(request(mode,1,0,version),work)
                    assert rc==0xffffffff and out==b'\xa5'*64 and after==work
                    traces.append(dict(mode=mode,version=version,fields=fields,custom_fields=custom,effects=effects))
                    if fields==2 and not custom:
                        all_pending.extend((mode,version,p) for p in pending)

    faults=[]
    for mode,version,pending in all_pending:
        for attribute_error in (False,True):
            rc,out,work=call(request(mode,2,0,version),pending)
            effects=[]
            if rc==1:
                assert word(out,8)==76
                error_kind=word(out,16)
                effects.append(76)
                rc,out,work=call(request(mode,1,int(attribute_error),version),work)
                assert rc==1 and word(out,8)==((80 if error_kind else 78) if attribute_error else 77)
                effects.append(word(out,8))
                rc,out,work=call(request(mode,2,0,version),work)
            assert rc==2 and out==b'\xa5'*64 and word(work,32)==3
            rc,out,after=call(request(mode,1,0,version),work)
            assert rc==0xffffffff and after==work and out==b'\xa5'*64
            faults.append(dict(mode=mode,version=version,node=word(pending,8),attribute_error=attribute_error,error_effects=effects))

    invalid=[]
    for at,val in ((0,0),(8,3),(16,3),(24,2),(32,11),(32,13),(32,15),(40,1)):
        b=bytearray(request())
        struct.pack_into('<Q',b,at,val)
        invalid.append((bytes(b),bytes(48),64,None))
    invalid += [(request()[:n],bytes(48),64,None) for n in (0,1,7,8,24,40,47)]
    invalid += [(request()+b'\0',bytes(48),64,None)]
    invalid += [(request(),bytes(48),n,None) for n in (0,1,8,32,63)]
    invalid += [(request(),bytes(48),64,n) for n in (0,1,40,47,49)]
    for at in range(0,48,8):
        w=bytearray(48)
        struct.pack_into('<Q',w,at,1)
        invalid.append((request(),bytes(w),64,None))
    _,_,pending=call(request())
    for at,val in ((0,0),(8,0),(8,1000),(16,1),(24,12),(32,2),(40,1)):
        w=bytearray(pending)
        struct.pack_into('<Q',w,at,val)
        invalid.append((request(feedback=1),bytes(w),64,None))
    # Native record v1 and state v1 workspaces never cross-admit.
    invalid.append((request(feedback=1,magic=b'HIAVPQ01'),pending,64,None))
    _,_,legacy=call(request(magic=b'HIAVPQ01'))
    invalid.append((request(feedback=1),legacy,64,None))
    invalid.append((request(mode=8,magic=b'HIAVPQ01'),bytes(48),64,None))
    invalid.append((request(mode=2,version=0,query=10),bytes(48),64,None))
    for s,w,on,wn in invalid:
        rc,out,after=call(s,w,on,wn)
        assert rc==0xffffffff and out==b'\xa5'*max(64,on) and after==w

    names=('__dataclass_fields__','values','_field_type','_FIELD','name','fields',
           'must be called with a dataclass type or instance','_FIELDS','getattr','generator raised StopIteration')
    for i,text in enumerate(names):
        rc,out,w=call(request(2,version=0,query=i))
        assert rc==3 and out[:8]==b'HIAVSL01' and word(out,8)==len(text)
        assert out[16:16+len(text)]==text.encode() and w==bytes(48)
    report=dict(schema='hepta.verified-record-state-native-abi.v1',passed=True,
                image=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()),
                paths=traces,faults=faults,actual_native_calls=calls,refusal_controls=len(invalid),
                literal_controls=len(names),all_canaries_preserved=True,
                request_immutable=True,refusals_preserve_output_and_state=True,
                cross_protocol_refusal=True,legacy_mode8_still_refused=True,
                contract='disjoint immutable request, output and state buffers; no alias admission')
    (output/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps(dict(passed=True,calls=calls,paths=len(traces),faults=len(faults),refusals=len(invalid))),flush=True)
    del fn,view
    mapping.close()


if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ('image','output'):
        p.add_argument('--'+key,type=Path,required=True)
    args=p.parse_args()
    qualify(args.image,args.output)
