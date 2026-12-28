"""Apply the bare compiler to checked division and remainder at every admitted unsigned width."""
from hashlib import sha256
from struct import pack
from cli_cases import Schedule as Base
from cli_seed import pin,need,TEXT,IMAGE
from plan import r
import cli
import evaluate

TYPES = {"u8":8,"u32":32,"u64":64,"usize":64}


def source(ty,reverse):
    # The first operation is varied so that both zero guards are observable.
    first,second = ("rem","div") if reverse else ("div","rem")
    return f"""hia-asm.v1 hepta.hia.program.v9 checked_{ty}_{first}
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:usize = const() {{"value":0}}
  jump b1(v0,v1,v3,v4)
block b1(v5:readbuf,v6:mutbuf,v7:usize,v8:usize)
  v9:bool = compare.lt(v8,v7)
  branch v9 b2(v5,v6,v7,v8) b3(v8)
block b2(v10:readbuf,v11:mutbuf,v12:usize,v13:usize)
  v14:usize = const() {{"value":8}}
  v15:usize = int.add.wrap(v13,v14)
  v16:usize = int.add.wrap(v15,v14)
  v17:u64 = buffer.load.u64.le(v10,v13)
  v18:u64 = buffer.load.u64.le(v10,v15)
  v19:{ty} = int.cast(v17) {{"mode":"wrap"}}
  v20:{ty} = int.cast(v18) {{"mode":"wrap"}}
  v21:{ty} = int.{first}.checked(v19,v20)
  v22:{ty} = int.{second}.checked(v19,v20)
  v23:u64 = int.cast(v21) {{"mode":"wrap"}}
  v24:u64 = int.cast(v22) {{"mode":"wrap"}}
  _ = buffer.store.u64.le(v11,v13,v23)
  _ = buffer.store.u64.le(v11,v15,v24)
  jump b1(v10,v11,v12,v16)
block b3(v25:usize)
  v26:u32 = int.cast(v25) {{"mode":"wrap"}}
  ret(v26)
end
""".encode()


def pairs(ty):
    if ty=="u8":
        for x in range(256):
            for y in range(1,256):
                yield x,y
        return
    width = TYPES[ty]
    top = 1<<width
    points = sorted({0,1,2,3,7,8,9,10,255,256,257,top-1,top-2,(top>>1)-1,top>>1,(top>>1)+1})
    for x in points:
        for y in points[1:]:
            yield x,y
    for i in range(8192):
        raw = sha256(ty.encode()+pack("<Q",i)).digest()
        yield int.from_bytes(raw[:8],"little")%top,int.from_bytes(raw[8:16],"little")%(top-1)+1


def batch(ty,reverse):
    payload = bytearray()
    result = bytearray()
    for x,y in pairs(ty):
        q,d = divmod(x,y)
        need(0<=d<y and q*y+d==x,"unsigned pair")
        payload.extend(pack("<2Q",x,y))
        result.extend(pack("<2Q",d,q) if reverse else pack("<2Q",q,d))
    return bytes(payload),bytes(result)


def prepare(s,ty,reverse):
    label = ty+("-rem" if reverse else "-div")
    src = source(ty,reverse)
    checked = r.wide.admit(src)
    s.build(label,src)
    good,expected = batch(ty,reverse)
    result,data,ops = evaluate.evaluate(checked,good)
    need(result==len(expected) and data==expected,"Core quotient and remainder "+label)
    s.add(label+"-all",label,good,expected,plain=True)
    bad = good[:32]+pack("<2Q",(1<<64)-1,(1<<TYPES[ty]) & ((1<<64)-1))
    need(evaluate.evaluate(checked,bad)[0] is None,"zero denominator "+label)
    s.add(label+"-zero",label,bad,status=86)
    need(evaluate.evaluate(checked,good[:31])[0] is None,"partial last word")
    s.add(label+"-tail",label,good[:31],status=86)
    return [len(good)//16,ops]


class Schedule(Base):
    def __init__(self):
        self.rows = []
        self.images = {}
        self.subjects = {}
        self.raw = {}
        self.expected = {}
        self.saved = set()
        self.docs = {}
        self.trials = {}
        self.pairs = {}
        self.images["stage3"] = cli.product(cli.source())
        need(tuple(map(pin,self.images["stage3"]))==(IMAGE,TEXT),"same verified compiler")
        for ty in TYPES:
            self.pairs[ty] = [prepare(self,ty,reverse) for reverse in (False,True)]
