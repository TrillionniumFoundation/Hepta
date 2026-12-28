"""Compile one verified read-only scalar HIA leaf to AArch64 without a compiler."""
from hepta.hia_program import verify_program
from hepta.hia_machine_aarch64_elf import write_elf_object
from isa import Code,require

CORE="5186de13e14d4b2739cfd76e5e43c46281edfb2062926bd0c8488f865c26a79a"
LIMIT=1<<20
REGS=range(2,14)
WIDTH={"u8":8,"u32":32,"usize":64,"u64":64,"bool":1}
MODES=("scalar","neon","table")


def locations(block):
    """Linear scan over a verified basic block. The loan never leaves x0/x1."""
    literals={}
    homes={}
    last={}
    for i,op in enumerate(block["ops"]):
        for name in op["args"]:
            last[name]=i
    term=block["term"]
    if term["op"]=="ret":
        outgoing=term["values"]
    else:
        require(term["op"]=="branch","unsupported edge")
        outgoing=term["then"]["args"]+term["else"]["args"]+[term["cond"]]
    for arg in outgoing:
        last[arg]=len(block["ops"])
    for p in block["params"]:
        if p["type"]!="readbuf":
            homes[p["name"]]=2+len(homes)
            require(homes[p["name"]] in REGS,"too many parameters")
    slots=0
    for i,op in enumerate(block["ops"]):
        out,=op["out"]
        name=out["name"]
        require(out["type"] in WIDTH,"unsupported result")
        if op["op"]=="const":
            literals[name]=int(op["attrs"]["value"])
        elif op["op"]=="buffer.len":
            homes[name]=1
        else:
            occupied={reg for val,reg in homes.items() if last.get(val,-1)>=i}
            chosen=next((r for r in REGS if r not in occupied),None)
            if chosen is None:
                chosen=-1-slots
                slots+=1
            homes[name]=chosen
    return homes,literals,slots


def compile_leaf(program,mode):
    p=verify_program(program)
    require(type(mode) is str and mode in MODES,"unknown profile")
    # No external machine plan, spill layout, constants or templates accepted.
    require(p.sha256==CORE,"different verified Core")
    fn,=p.as_dict()["functions"]
    require(fn["params"]==[{"name":"source","type":"readbuf"}] and fn["returns"]==["u32"],"wrong ABI")
    text,mapping=Leaf(fn,mode).emit()
    name="hia_"+mode
    obj=write_elf_object(text,[{"name":name,"offset":0,"size":len(text),"global":True}],[],text_alignment=64)
    return text,obj,mapping


class Leaf:
    def __init__(self,fn,mode):
        self.fn=fn
        self.neon=mode!="scalar"
        self.table=mode=="table"
        self.c=Code()
        self.blocks={b["id"]:b for b in fn["blocks"]}
        self.layout={k:locations(b) for k,b in self.blocks.items()}
        self.frame=((max(v[2] for k,v in self.layout.items() if not self.neon or k not in ("bulk","nonempty_tail"))+1)//2)*16
        require(self.frame<=4096,"frame budget")

    def emit(self):
        c=self.c
        c.cmp_k(1,LIMIT)
        c.branch("gt","too_long")
        c.zero(1,"empty")
        c.zero(0,"null")
        c._word(0xab01001f) # cmn x0,x1
        c.branch("ge","overflow") # carry set from unsigned addition
        if self.frame:
            c.alu_imm("sub","sp",self.frame)
            c.spill(17,0,True)
        if self.neon:
            if self.table:
                from tables import prepare
            else:
                from neon import prepare
            prepare(c)
        require(next(iter(self.blocks))==self.fn["entry"],"changed entry")
        for key,b in self.blocks.items():
            c.label(key)
            self.homes,self.constants,_=self.layout[key]
            if self.neon and key in ("bulk","nonempty_tail"):
                from neon import vector_block
                vector_block(self,key=="nonempty_tail")
                continue
            for op in b["ops"]:
                self.op(op)
                if self.neon and key=="first_bad" and op["out"][0]["name"]=="first_index":
                    require(self.homes["first_index"]==6,"changed destination")
                    c.label("known_index")
            term=b["term"]
            if term["op"]=="ret":
                name,=term["values"]
                c.truncate(0,self.read(name,14),32)
                if self.frame:
                    c.alu_imm("add","sp",self.frame)
                c.ret()
            else:
                other=key+"_false"
                c.zero(self.read(term["cond"],14),other)
                self.edge(term["then"])
                c.label(other)
                self.edge(term["else"])
        for i,target in enumerate(("empty","too_long","null","overflow")):
            c.label(target)
            c.literal(0,i<<32)
            c.ret()
        c.label("trap")
        c.ud2()
        if self.table:
            from tables import literals
            literals(c)
        return c.finish(),{"frame_bytes":self.frame,"labels":c.labels}

    def into(self,name,dst):
        if name in self.constants:
            self.c.literal(dst,self.constants[name])
        elif self.homes[name]<0:
            self.c.spill(dst,-1-self.homes[name],True)
        else:
            self.c.move(dst,self.homes[name])

    def read(self,name,scratch):
        if name in self.homes and self.homes[name]>=0:
            return self.homes[name]
        self.into(name,scratch)
        return scratch

    def edge(self,edge):
        target=edge["target"]
        moves={}
        for param,arg in zip(self.blocks[target]["params"],edge["args"],strict=True):
            if param["type"]=="readbuf":
                continue
            dst=self.layout[target][0][param["name"]]
            require(dst in REGS,"edge target")
            src=self.homes.get(arg,-1)
            if src!=dst:
                moves[dst]=(src,arg)
        while moves:
            sources={r for r,_ in moves.values()}
            dst=next((r for r in moves if r not in sources),None)
            if dst is None:
                require(17 not in sources,"unresolved parallel cycle")
                top=next(iter(moves))
                self.c.move(17,top)
                moves={d:((17 if s==top else s),a) for d,(s,a) in moves.items()}
                continue
            src,arg=moves.pop(dst)
            if src>=0:
                self.c.move(dst,src)
            else:
                self.into(arg,dst)
        self.c.jmp(target)

    def op(self,ins):
        name=ins["op"]
        if name in ("const","buffer.len"):
            return
        args=ins["args"]
        out,=ins["out"]
        bits=WIDTH[out["type"]]
        dst=self.homes[out["name"]]
        d=17 if dst<0 else dst
        c=self.c
        if name in ("buffer.load","buffer.load.u64.le"):
            n=1 if name=="buffer.load" else 8
            idx=self.read(args[1],14)
            c.cmp_k(1,n)
            c.branch("lt","trap")
            c.immediate("sub",15,1,n)
            c.cmp_reg(idx,15)
            c.branch("gt","trap")
            c.read(d,idx,n)
        elif name=="select":
            a,b,k=[self.read(arg,14+i) for i,arg in enumerate(args)]
            c.select(d,a,b,k)
        else:
            a=self.read(args[0],14)
            op=name.split(".")[1]
            lit=self.constants.get(args[1]) if len(args)>1 else None
            small=lit is not None and 0<=lit<4096
            if name=="int.cast":
                require(ins["attrs"]=={"mode":"wrap"},"nonwrapping cast")
                c.truncate(d,a,bits)
            elif name.startswith("compare."):
                if small:
                    c.cmp_k(a,lit)
                else:
                    c.cmp_reg(a,self.read(args[1],15))
                c.cset(d,op)
            elif name=="bit.not":
                c._word(0xaa2003e0+(a<<16)+d)
            elif name in ("int.shl.checked","int.shr.checked"):
                require(bits==64,"shift width")
                if lit is not None:
                    c.shift(op,d,a,lit)
                else:
                    amount=self.read(args[1],15)
                    c.cmp_k(amount,64)
                    c.branch("ge","trap")
                    c.binary(op,d,a,amount)
            else:
                require(name in ("int.add.wrap","int.sub.wrap","int.mul.wrap","bit.and","bit.or",
                                 "bit.xor","bool.and","bool.or"),"unsupported "+name)
                if op in ("add","sub") and small:
                    c.immediate(op,d,a,lit)
                else:
                    c.binary(op,d,a,self.read(args[1],15))
                if bits not in (64,1):
                    c.truncate(d,d,bits)
        if dst<0:
            c.spill(d,-dst-1,False)
