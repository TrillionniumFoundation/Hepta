"""Opt-in scalar register and inlining plan for a checked subset of verified Core v8."""
from collections import Counter
from dataclasses import dataclass
import struct
from paths import require,body,LIMIT
from hepta.hia_machine_aarch64_elf import write_elf_object
from hepta.hia_native_aarch64_byte_abi import emit_wrapper,normalize_exports
from hepta.hia_program import verify_program
from isa import Code,PRED,BIN

WIDTH={"bool":1,"u8":8,"u16":16,"u32":32,"u64":64,"usize":64}
BUFFERS={"readbuf","mutbuf"}
POOL=tuple(range(14))+tuple(range(20,29))
SAVED=((19,20),(21,22),(23,24),(25,26),(27,28))


@dataclass(frozen=True)
class Literal:
    value:int


def words(typ):
    require(typ in WIDTH or typ in BUFFERS,"unsupported value")
    return 2 if typ in BUFFERS else 1


def flatten(items):
    return tuple(x for group in items for x in group)


def shuffle(assignments):
    # An edge is a simultaneous assignment, including duplicates,
    # fan-out and self-loops. x17 breaks cycles and holds no live value.
    pending={d:s for d,s in assignments.items() if d!=s}
    require(set(pending)<=set(POOL) and all(isinstance(s,Literal) or s in POOL for s in pending.values()),
            "non-allocatable edge register")
    while pending:
        for dst in pending:
            if dst not in pending.values():
                yield dst,pending.pop(dst)
                break
        else:
            require(17 not in pending.values(),"unresolved cycle")
            entry=next(iter(pending))
            yield 17,entry
            pending={d:17 if s==entry else s for d,s in pending.items()}


class Machine(Code):
    def __init__(self):
        super().__init__()
        self.site=None

    def call(self,key):
        # The stock ABI wrapper calls our local body at one known address.
        require(key=="root" and self.site is None,"unexpected runtime helper")
        self.site=self.offset()
        self._word(0x94000000)
        self.mov_rr("x9","x0")
        self.flags=None

    def finish(self):
        data=bytearray(super().finish())
        delta=self.labels["root"]-self.site
        require(0<delta<1<<20 and not delta%4,"unexpected internal call range")
        struct.pack_into("<I",data,self.site,0x94000000+delta//4)
        return bytes(data)

    def copy(self,dst,src):
        if isinstance(src,Literal):
            self._constant(dst,src.value)
        elif src!=dst:
            self._word(0xaa0003e0+(src<<16)+dst)

    def operand(self,src,temp):
        if isinstance(src,Literal):
            self.copy(temp,src)
            return temp
        return src

    def parallel(self,dst,src):
        require(len(dst)==len(src)==len(set(dst)),"edge arity or collision")
        for d,s in shuffle(dict(zip(dst,src,strict=True))):
            self.copy(d,s)

    def compare(self,left,right):
        a=self.operand(left,14)
        if isinstance(right,Literal) and right.value<4096:
            self._word(0xf100001f+(right.value<<10)+(a<<5))
        else:
            b=self.operand(right,15)
            self._word(0xeb00001f+(b<<16)+(a<<5))

    def narrow(self,d,a,width):
        if width==64:
            self.copy(d,a)
        else:
            self._word(0xd3400000+((width-1)<<10)+(a<<5)+d)

    def branch_zero(self,src,target):
        a=self.operand(src,14)
        self.near.append((self.offset(),target))
        self._word(0xb4000000+a)

    def op(self,ins,args,dst,width):
        name=ins["op"]
        if name=="buffer.len":
            self.copy(dst,args[0][1])
            return
        if name in ("buffer.load","buffer.store"):
            base,count=args[0]
            pos=self.operand(args[1][0],16)
            self.compare(pos,count)
            self.branch("ge","trap")
            if name=="buffer.load":
                self._word(0x38606800+(pos<<16)+(base<<5)+dst)
            else:
                byte=self.operand(args[2][0],14)
                self._word(0x38206800+(pos<<16)+(base<<5)+byte)
            return
        values=flatten(args)
        require(len(values)==len(args),"invalid scalar operation")
        if name=="int.cast":
            require(ins["attrs"]=={"mode":"wrap"},"checked cast outside plan")
            self.narrow(dst,self.operand(values[0],14),width)
        elif name.startswith("compare."):
            cond=PRED[name.split(".")[1]]
            self.compare(*values)
            self._word(0x9a9f07e0+((cond^1)<<12)+dst)
        elif name in ("bool.and","bool.or","int.add.wrap","int.sub.wrap","int.mul.wrap"):
            op=name.split(".")[1]
            a,b=values
            a=self.operand(a,14)
            if isinstance(b,Literal) and op in ("add","sub") and b.value<4096:
                self._word((0x91000000 if op=="add" else 0xd1000000)+(b.value<<10)+(a<<5)+dst)
            elif isinstance(b,Literal) and op=="mul" and b.value>1 and b.value.bit_count()==1:
                n=b.value.bit_length()-1
                self._word(0xd3400000+((64-n)<<16)+((63-n)<<10)+(a<<5)+dst)
            else:
                self._word(BIN[op]+(self.operand(b,15)<<16)+(a<<5)+dst)
            if name.startswith("int."):
                self.narrow(dst,dst,width)
        elif name=="int.shr.checked":
            a,b=values
            require(isinstance(b,Literal) and b.value<width,"dynamic or invalid shift")
            self._word(0xd340fc00+(b.value<<16)+(self.operand(a,14)<<5)+dst)
        elif name=="select":
            self.compare(values[0],Literal(0))
            t=self.operand(values[1],14)
            f=self.operand(values[2],15)
            self._word(0x9a801000+(f<<16)+(t<<5)+dst)
        else:
            raise ValueError("unsupported Core operation "+name)


class Plan:
    def __init__(self,program,entry):
        p=verify_program(program)
        self.doc=p.as_dict()
        manifest=((entry,LIMIT),)
        require(self.doc["schema"]=="hepta.hia.program.v8" and normalize_exports(manifest,p)==manifest,"wrong ABI")
        self.functions={f["name"]:f for f in self.doc["functions"]}
        self.main=self.functions[entry]
        require(self.main["returns"]==["u32"] and 1<=len(self.main["params"])<=4
                and all(v["type"] in BUFFERS for v in self.main["params"]),"unsupported signature")
        self.c=Machine()
        self.symbols=[]
        self.exports=[]
        self.serial=0
        self.copies=Counter()
        self.live=0
        self.blocks=0
        self.core=p.sha256

    def function_symbol(self,key):
        require(key==self.main["name"],"unknown ABI entry")
        return "root"

    def label(self,name):
        self.serial+=1
        return f"{self.serial}_{name}"

    def inline(self,fn,chain,pool,sources,outputs,continuation):
        require(fn["name"] not in chain and len(chain)<32,"recursive or deep graph")
        require(sum(self.copies.values())<1024,"inline graph too large")
        self.copies[fn["name"]]+=1
        frames=(*chain,fn["name"])
        c=self.c
        order=sorted(fn["blocks"],key=lambda b:b["id"]!=fn["entry"])
        blocks={}
        for block in order:
            width=sum(words(p["type"]) for p in block["params"])
            require(width<=len(pool),"parameters exceed the available registers")
            blocks[block["id"]]=(self.label("block"),pool[:width])
        c.parallel(blocks[fn["entry"]][1],sources)
        for b in order:
            self.blocks+=1
            require(self.blocks<=8192 and c.offset()<1<<20,"program too large")
            label,params=blocks[b["id"]]
            c.label(label)
            term=b["term"]
            used=Counter(a for op in b["ops"] for a in op["args"])
            if term["op"]=="branch":
                used.update([term["cond"],*term["then"]["args"],*term["else"]["args"]])
            elif term["op"]=="jump":
                used.update(term["args"])
            elif term["op"]=="ret":
                used.update(term["values"])
            else:
                require(term["op"]=="trap","unexpected terminator")
            values={}
            index=0
            for p in b["params"]:
                count=words(p["type"])
                if used[p["name"]]:
                    values[p["name"]]=params[index:index+count]
                index+=count
            self.live=max(self.live,len(POOL)-len(pool)+index)
            for ins in b["ops"]:
                args=[values[k] for k in ins["args"]]
                for k in ins["args"]:
                    used[k]-=1
                    if not used[k]:
                        del values[k]
                occupied=set(flatten(values.values()))
                free=tuple(reg for reg in pool if reg not in occupied)
                out=ins["out"]
                require(all(v["type"] in WIDTH for v in out),"unsupported result")
                if ins["op"]=="const":
                    p,=out
                    require(type(ins["attrs"]["value"]) in (bool,int),"unsupported literal")
                    if used[p["name"]]:
                        values[p["name"]]=(Literal(int(ins["attrs"]["value"])),)
                    continue
                require(len(free)>=len(out),"insufficient live registers")
                dst=free[:len(out)]
                self.live=max(self.live,len(POOL)-len(free)+len(out))
                if ins["op"]=="call":
                    next_label=self.label("continue")
                    self.inline(self.functions[ins["attrs"]["function"]],frames,free,flatten(args),dst,next_label)
                    c.label(next_label)
                else:
                    require(len(out)<=1,"multi-result operation")
                    c.op(ins,args,dst[0] if dst else None,WIDTH[out[0]["type"]] if dst else None)
                for p,d in zip(out,dst,strict=True):
                    if used[p["name"]]:
                        values[p["name"]]=(d,)
            def edge(t):
                target,homes=blocks[t["target"]]
                c.parallel(homes,flatten(values[k] for k in t["args"]))
                c.jmp(target)
            if term["op"]=="jump":
                edge(term)
            elif term["op"]=="branch":
                other=self.label("else")
                c.branch_zero(values[term["cond"]][0],other)
                edge(term["then"])
                c.label(other)
                edge(term["else"])
            elif term["op"]=="ret":
                c.parallel(outputs,flatten(values[k] for k in term["values"]))
                c.jmp(continuation)
            else:
                c.jmp("trap")

    def build(self,key):
        c=self.c
        emit_wrapper(self,self.main,LIMIT)
        c.align(16)
        c.label("root")
        # Preserve x19..x28 without touching x18. x19 keeps the private
        # output vector pointer and x16 stages the wrapper input vector.
        for a,b in SAVED:
            c._word(0xa9bf03e0+(b<<10)+a)
        c.copy(19,1)
        c.copy(16,0)
        args=POOL[:2*len(self.main["params"])]
        for i,r in enumerate(args):
            c._word(0xf9400200+(i<<10)+r)
        self.inline(self.main,(),POOL,args,(0,),"exit")
        c.label("exit")
        c._word(0xf9000260)  # str x0,[x19]
        for a,b in reversed(SAVED):
            c._word(0xa8c103e0+(b<<10)+a)
        c.ret()
        c.label("trap")
        c._word(0xd4200000)
        text=c.finish()
        obj=write_elf_object(text,[{"name":key,"offset":0,"size":len(text),"global":True}],[],text_alignment=64)
        require(body(obj,key)==text,"text changed")
        return obj,{"core_sha256":self.core,"entry":self.main["name"],"copies":dict(self.copies),"blocks":self.blocks,
                    "registers":self.live,"root":c.labels["root"],"exit":c.labels["exit"],"trap":c.labels["trap"]}
