"""Observe original, typed service entries in host memory and project all touched 64-byte lines."""
from mmap import mmap
from struct import pack,unpack_from,pack_into
from cli_seed import need,pin,canonical
from service_cases import ref
from role_link import M,MAX_OUT,MAX_WORK


def record(region,at,n):
    return pack("<3Q",region,at,n)


def word(n):
    return pack("<Q",n)


class Region:
    def __init__(self,size):
        self.mem = mmap(-1,size)
        self.windows = set()
        self.writes = set()

    def __len__(self):
        return len(self.mem)

    def touch(self,i,size,write=False):
        need(0<=i<=len(self)-size,"complete memory access")
        units = range(i//64,(i+size+63)//64)
        self.windows.update(units)
        if write:
            self.writes.update(units)

    def __getitem__(self,i):
        self.touch(i,1)
        return self.mem[i]

    def __setitem__(self,i,v):
        self.touch(i,1,True)
        self.mem[i] = v

    def pieces(self,key):
        # Also compare first and last lines of the declared region.
        runs = []
        for x in sorted(self.windows|{0,(len(self)-1)//64}):
            if runs and runs[-1][1]==x:
                runs[-1][1] += 1
            else:
                runs.append([x,x+1])
        for lo,hi in runs:
            yield (key,lo*64,min(hi*64,len(self))-lo*64)


def load(buf,i):
    if isinstance(buf,Region):
        buf.touch(i,8)
        buf = buf.mem
    return unpack_from("<Q",buf,i)[0]


def store(buf,i,v):
    buf.touch(i,8,True)
    pack_into("<Q",buf.mem,i,v)


def fill(buf,i,n,v):
    buf.touch(i,n,True)
    buf.mem[i:i+n] = bytes([v])*n


def unit(src):
    owner = ref.unit(src)
    owner.update(word=load,write=store,fill=fill)
    return owner


class Sample:
    def __init__(self,owner,src,cap,room,patches,prior=None):
        need(0<cap<=MAX_OUT and 0<room<=MAX_WORK,"bounded application")
        o,w = Region(cap),Region(room)
        self.src = src
        self.bytes = {}
        self.state = []
        parts = []
        try:
            if prior:
                need(prior.cap==cap and prior.room==room,"continuation ABI")
                for region,i,n,at,body in prior.state:
                    parts.extend((record(region,i,n),(prior.label,at,n)))
                    (o,w)[region].mem[i:i+n] = body
                    (o,w)[region].touch(i,n)
            for region,i,body in patches:
                need(type(body) is bytes and len(body)>0,"typed patch")
                buf = (o,w)[region]
                buf.touch(i,len(body))
                buf.mem[i:i+len(body)] = body
                parts.extend((record(region,i,len(body)),body))
            self.cap,self.room = cap,room
            pre = [dict((i,b.mem[64*i:64*i+64]) for i in b.windows) for b in (o,w)]
            owner["budget"] = 300000000
            rc = self.rc = owner["fn0"](src,o,w)
            self.steps = 300000000-owner["budget"]
            need(0<=rc<=0xffffffff,"unsigned action")
            reads = [*o.pieces(0),*w.pieces(1)]
            result = bytearray(word(rc))
            changed = []
            for region,i,n in reads:
                buf = (o,w)[region]
                data = buf.mem[i:i+n]
                self.bytes[region,i] = data
                for delta in range(0,n,64):
                    first = i+delta
                    block = data[delta:delta+64]
                    if pre[region].get(first//64,bytes(len(block)))!=block:
                        changed.append([region,first])
                if any(data):
                    self.state.append((region,i,n,len(result),data))
                result.extend(data)
            self.result = bytes(result)
            self.observation = dict(rc=rc,steps=self.steps,capacity=[cap,room],input=[len(src),pin(src)],
                    patches=len(parts)//2,prior=prior.label if prior else None,
                    projection=reads,changed_lines=len(changed),changed_sha256=pin(canonical(changed)),
                    written_lines=[len(b.writes) for b in (o,w)],result=[len(result),pin(result)])
            head = pack("<5Q",len(src),cap,room,len(parts)//2,len(reads))+src
            self.parts = [head,*parts,b"".join(record(*row) for row in reads)]
            self.payload = b"".join(part if type(part) is bytes else prior.result[part[1]:part[1]+part[2]]
                                    for part in self.parts)
            need(len(parts)<=8192 and len(reads)<=4096 and len(result)<=M and len(self.payload)<=M,
                 "bounded observation "+str((len(result),len(parts),len(reads),len(self.payload))))
        finally:
            o.mem.close()
            w.mem.close()

    def read(self,region,i,n):
        for (k,at),data in self.bytes.items():
            if k==region and at<=i and i+n<=at+len(data):
                return data[i-at:i-at+n]
        raise ValueError("unobserved field")

    def u64(self,region,i=0):
        return int.from_bytes(self.read(region,i,8),"little")
