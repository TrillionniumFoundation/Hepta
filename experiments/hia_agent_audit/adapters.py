"""Execute the three fixed adapter objects added to the 586d7e1 replay."""
import ctypes
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PIN = "458fcfbf7a89a34c5459af7788a0e6a6fbfa7038831d945642d9c6507556574c"
FRAMES = "358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db"
X = "f53305e5a323337b8cd9c845fde25efbc2f52c1b7e30e831cd88f32004323a7a"
FAIL = (1<<32)-1


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def checked(path, pin):
    data = path.read_bytes()
    need(digest(data)==pin,"unexpected "+path.name)
    return data


def produce(x,frames,where):
    records = json.loads(checked(HERE/"additional-586d7e1.json",PIN))
    out = {}
    for name,identity,_,previous,mode,entries in records:
        if mode!="adapter":
            continue
        raw = checked(Path(name),identity)
        for compiler,pin in ((x,X),(frames,FRAMES)):
            checked(compiler,pin)
            def emit(data,rc):
                r = subprocess.run([compiler],input=data,capture_output=True,timeout=120,
                                   cwd=where,env={"PATH":""})
                need(r.returncode==rc and not r.stderr and bool(r.stdout)==(rc==0),"compiler status")
                return r.stdout
            emit(raw,previous)
            for prefix,expected,suffix in entries:
                entry = prefix.removeprefix("bufpair(").removesuffix(")\n")
                need(entry in {"encode_frame","decode_frame","divide_words"},"fixed entries")
                data = emit(prefix.encode()+raw+suffix.encode(),0)
                need(digest(data)==expected and out.setdefault(entry,data)==data,"rebuild agreement")
            checked(compiler,pin)
    need(len(out)==3,"coverage")
    return out


def linked(work, blobs):
    calls = {}
    for key,data in blobs.items():
        obj,lib = work/(key+".o"),work/(key+".so")
        obj.write_bytes(data)
        subprocess.run(["/usr/bin/ld","-shared","-z","now","-z","noexecstack","-o",lib,obj],
                       cwd=work,env={"PATH":"/usr/bin:/bin"},timeout=15,check=True)
        fn = ctypes.CDLL(str(lib)).f0
        fn.argtypes = [ctypes.c_void_p,ctypes.c_size_t]*3
        fn.restype = ctypes.c_uint32
        calls[key] = fn
    return calls


def test(x,frames):
    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        blobs = produce(x,frames,w)
        functions = linked(w,blobs)
        stats = {name:dict(accepted=0,refused=0) for name in functions}
        h = sha256()

        def run(name,raw,cap,expected):
            src = ctypes.create_string_buffer(raw)
            dst = ctypes.create_string_buffer(cap+1)
            scratch = ctypes.create_string_buffer(16)
            status = functions[name](src,len(raw),dst,cap,scratch,16)
            need(src.raw==raw+b"\0" and dst.raw[cap:]==b"\0" and
                 scratch.raw==bytes(16),"outer buffers")
            h.update(name.encode()+pack("<III",len(raw),cap,status)+raw)
            if expected is None:
                need(status==FAIL,"refusal "+name)
                stats[name]["refused"]+=1
            else:
                need(status==len(expected) and dst.raw[:status]==expected,"return "+name)
                h.update(expected)
                stats[name]["accepted"]+=1

        def encode(data):
            return f"{len(data):016x}".encode()+data.hex().encode()+b"\n"

        for n in [0,*range(1,260),1023,4095,8191,8192,8193,65536]:
            payload = bytes((i*31+n)%256 for i in range(n))
            run("decode_frame",payload.hex().encode(),n,payload)
            if n:
                run("decode_frame",payload.hex().encode(),n-1,None)
            wire = encode(payload)
            run("encode_frame",payload,len(wire),wire if 1<=n<=8192 else None)
            run("encode_frame",payload,len(wire)-1,None)
        for data in [b"A0",b"gg",b"abc",b"00G0",b"00"*65537]:
            run("decode_frame",data,len(data)//2,None)
        numbers = [0,1,2,3,7,9,255,256,257,(1<<63)-1,1<<63,(1<<64)-1]
        for a in numbers:
            for b in numbers:
                data = pack("<QQ",a,b)
                run("divide_words",data,8,pack("<Q",a//b) if b else None)
                run("divide_words",data,7,None)
        for k in [0,1,8,15,17,32]:
            run("divide_words",bytes(k),8,None)
        return dict(schema="hepta.audit.adapters-586d7e1.v1",index=PIN,compiler=FRAMES,comparison=X,
                    objects={name:digest(data) for name,data in blobs.items()},results=stats,
                    trace=h.hexdigest(),driver=digest(Path(__file__).read_bytes()),deployed=False)


if __name__=="__main__":
    print(json.dumps(test(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),sort_keys=True,indent=2))
