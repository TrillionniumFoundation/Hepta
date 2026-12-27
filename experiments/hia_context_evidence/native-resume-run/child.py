"""One fixed experiment request, disjoint guarded pages, no paths or native choices on the wire."""
import base64
from contextlib import ExitStack
import ctypes
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
from struct import pack_into
import sys

PAGE=1<<20
CPU=5
MEMORY=256<<20
TARGET="resume_pages"
CORE="80f0658911db4678800308f4a5fb54e8907e51869ba76423aa17808de0c436e7"
IMAGE="68d6b43ef5cbaf3ca8e00925ee01925e66bf3e5cb1e3646c9ef131316a21ec59"
RUNNER="52a975fe783e211b6602aee175d3a7db51aad5e59cb19a4189f69e22fa78a65f"
PINS={"general":"c6b484e43c795bae23489cc7f7e52ddacbe69a78c28043fa596129debb5ea7c9",
      "control":"aad10058b1c893ae015e79c8b8adcf64bc46beea418b4cd913c27212c8ca2177"}
CHANGE={"source":(0,0),"reply":(8,65536),"workspace":(376,131073),"sequence":(16,77),
        "owner":(24,0),"source_ticket":(32,0),"checkpoint_pin":(96,0)}
SHORT={"short_"+str(i):i for i in range(8)}

def need(ok,why):
    if not ok:
        raise ValueError(why)

def sha(data):
    return sha256(data).hexdigest()

def change(frame,name):
    if name in CHANGE:
        buf=bytearray(frame)
        pack_into("<Q",buf,*CHANGE[name])
        return bytes(buf),-1
    need(name=="normal" or name in SHORT,"case")
    return frame,SHORT.get(name,-1)

def decode(raw):
    job=json.loads(raw)
    need(type(job) is dict and set(job)=={"ordinal","case","image","frame","table"},"wire fields")
    image,frame,table=(base64.b64decode(job[k],validate=True) for k in ("image","frame","table"))
    need(len(image)==536128 and sha(image)==IMAGE,"image identity")
    need(sha(table) in PINS.values(),"ledger identity")
    ledger=json.loads(table)
    pos=job["ordinal"]
    need(ledger["core"]==CORE and type(pos) is int and 1<=pos<=len(ledger["ledger"]),"ordinal")
    row=ledger["ledger"][pos-1]
    need(len(frame)==4*PAGE and sha(frame)==row[6] and row[0]==pos,"frame identity")
    need(job["case"]=="normal" or pos==1,"challenge scope")
    payload,short=change(frame,job["case"])
    return image,payload,short

def check_maps(spans):
    # All live inputs have host page permissions r--p. Private output is rw-p.
    records=[]
    with open("/proc/self/maps","rb") as maps:
        for line in maps:
            bounds,perms,*_=line.split()
            lo,hi=(int(s,16) for s in bounds.split(b"-"))
            records.append((lo,hi,perms))
    for p,n,flags in spans:
        need(any(lo<=p and p+n<=hi and flags==perms for lo,hi,perms in records),"page permission")

def invoke(image,frame,short):
    from hepta.hia_agent_runner import _sealed_native_functions,BUFFER_PROFILE
    need(BUFFER_PROFILE=="hepta.hia.agent.borrowed-byte-snapshots.v1","runner ABI")
    protect=ctypes.CDLL(None,use_errno=True).mprotect
    protect.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int]
    protect.restype=ctypes.c_int
    guard=mmap.PAGESIZE
    need(PAGE%guard==0,"aligned payload")
    args=[]
    spans=[]
    pages=[]
    signature={TARGET:dict(abi=BUFFER_PROFILE,params=["readbuf"]*4+["mutbuf"]*4,returns=["u32"])}
    with ExitStack() as custody:
        for i in range(8):
            area=custody.enter_context(mmap.mmap(-1,PAGE+2*guard,flags=mmap.MAP_PRIVATE|mmap.MAP_ANONYMOUS,
                                                 prot=mmap.PROT_READ|mmap.PROT_WRITE))
            start=ctypes.addressof(ctypes.c_char.from_buffer(area))
            ptr=start+guard
            area[guard:guard+PAGE]=frame[i*PAGE:(i+1)*PAGE] if i<4 else b"\xa5"*PAGE
            need(protect(start,guard,0)==0 and protect(ptr+PAGE,guard,0)==0,"end guards")
            if i<4:
                need(protect(ptr,PAGE,mmap.PROT_READ)==0,"read only")
            spans.extend([(start,guard,b"---p"),(ptr,PAGE,b"r--p" if i<4 else b"rw-p"),(ptr+PAGE,guard,b"---p")])
            args.extend([ptr,PAGE-int(i==short)])
            pages.append(area)
        with _sealed_native_functions(image,signature) as functions:
            check_maps(spans)
            status=functions[TARGET](*args)
            check_maps(spans)
        need(all(pages[i][guard:guard+PAGE]==frame[i*PAGE:(i+1)*PAGE] for i in range(4)),"unchanged inputs")
        written=b"".join(p[guard:guard+PAGE] for p in pages[4:])
    return status,written

def main():
    need(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__ and
         sys.platform=="linux" and os.uname().machine=="x86_64" and len(sys.argv)==2,"isolated Linux")
    sys.path.insert(0,os.getcwd())
    from hepta.hia_agent_runner import _child_setup
    from hepta.hia_native_byte_runner import _runner_identity,MAX_WIRE
    _child_setup(int(sys.argv[1]),MEMORY,CPU)
    need(_runner_identity()==RUNNER,"runner")
    raw=sys.stdin.buffer.read(MAX_WIRE+1)
    need(len(raw)<=MAX_WIRE,"frame wire")
    try:
        image,frame,short=decode(raw)
    except ValueError as exc:
        if str(exc) in ("frame identity","image identity","ledger identity","challenge scope","case"):
            print(str(exc))
            return 3
        raise
    status,written=invoke(image,frame,short)
    need(_runner_identity()==RUNNER,"runner stable")
    print(json.dumps(dict(pid=os.getpid(),status=status,frame=sha(frame),short=short,
                          output=base64.b64encode(written).decode("ascii")),separators=(",",":"),sort_keys=True))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
