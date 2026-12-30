# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Emit bounded HIA f0 entry and rename private functions bijectively."""
import json
import re
from wrapper import M,Wrapper


class Fused(Wrapper):
    def start(self):
        for key in "sow":
            self.emit("buffer.len",[key],(key+"len","usize"))
        self.limit("slen",1,65536)
        for key in ("olen","wlen"):
            self.binary("match","compare.eq",key,self.val("bound",M),"bool")
            self.binary("ok","bool.and","ok","match","bool")
        self.check("ok",[],0xffffffff)
        self.clear("w",M)

    def envelope(self,item,n,tag):
        self.binary("total","int.add.wrap",n,self.val("one",1))
        self.allocate("link","total",[n])
        dst = self.borrow("link",True)
        self.emit("buffer.store",[dst,self.val("zero",0),self.val("tag",tag,"u8")])
        self.copy(dst,self.borrow(item,False),self.val("one",1),"zero",n)
        self.close(item,"link")
        self.drop(item)

    def finish(self):
        self.clear("w",M)
        self.emit("call",[self.borrow("link",False),"o","w"],("rc","u32"),function=self.functions[-1])
        self.close("link")
        self.drop("link")
        self.body += [f"  ret({self.before(['rc'])})","end"]
        return ("\n".join(self.body)+"\n").encode()

    def stage(self,i,src,dst,work):
        before = "s" if src == "s" else self.borrow(src,False)
        self.emit("call",[before,self.borrow(dst,True),self.borrow(work,True)],("status","u32"),
                  function=self.functions[i])
        self.close(*([src] if src != "s" else []),dst,work)
        self.emit("int.cast",["status"],("n","usize"),mode="wrap")

    def shrink(self,src,dst):
        self.check(self.limit("n",1,65536),["n"],0xffffffff)
        self.allocate(dst,"n",["n"])
        self.copy(self.borrow(dst,True),self.borrow(src,False),self.val("z",0),"z","n")
        self.close(dst,src)
        self.drop(src)

    def word(self,item,offset,dest):
        self.emit("buffer.load.u64.le",[self.borrow(item,False),self.val("at",offset)],("loaded","u64"))
        self.close(item)
        self.emit("int.cast",["loaded"],(dest,"usize"),mode="wrap")

    def scalar(self,top):
        self.start()
        self.allocate("wide",self.val("size",65536),[])
        self.allocate("aux",self.val("size",131072),[])
        self.stage(0,"s","wide","aux")
        self.shrink("wide","core")
        self.allocate("wide",self.val("size",65536),[])
        self.clear(self.borrow("aux",True),131072)
        self.close("aux")
        self.stage(1,"core","wide","aux")
        self.drop("aux")
        self.shrink("wide","packet")
        self.allocate("machine",self.val("size",2480),[])
        self.allocate("cursor",self.val("size",8),[])
        self.stage(2,"packet","machine","cursor")
        self.drop("packet")
        self.check(self.limit("n",0,0),[],0xffffffff)
        self.word("machine",0,"text")
        self.check(self.limit("text",4,2464),["text"],0xffffffff)
        self.emit("call",[self.borrow("core",False)],("start","usize"),function="f"+str(top))
        self.emit("call",["core_","start"],("name","usize"),function="f"+str(top+1))
        self.close("core")
        self.check(self.limit("name",14,64),["text","start","name"],0xffffffff)
        self.binary("offset","int.add.wrap","name",self.val("prefix",64))
        self.binary("size","int.add.wrap","offset","text")
        self.allocate("req","size",["text","start","name","offset"])
        dst = self.borrow("req",True)
        self.store(dst,0,int.from_bytes(b"HIAA64O1","little"))
        self.store(dst,8,1)
        for at,key in ((16,"name"),(24,"text")):
            self.emit("int.cast",[key],("value","u64"),mode="wrap")
            self.emit("buffer.store.u64.le",[dst,self.val("pos",at),"value"])
        self.copy(dst,self.borrow("core",False),self.val("at",64),"start","name")
        self.copy(dst,self.borrow("machine",False),"offset",self.val("at",16),"text")
        self.close("req","core","machine")
        self.drop("core")
        self.drop("machine")
        self.allocate("obj",self.val("size",4104),[])
        self.clear(self.borrow("cursor",True),8)
        self.close("cursor")
        self.stage(3,"req","obj","cursor")
        self.drop("req")
        self.check(self.limit("n",0,0),[],0xffffffff)
        self.word("cursor",0,"n")
        self.drop("cursor")
        self.check(self.limit("n",9,4104),["n"],0xffffffff)
        self.envelope("obj","n",0)
        return self.finish()

    def cli(self,tag):
        self.start()
        self.allocate("image",self.val("size",M),[])
        self.call(0,"s",self.borrow("image",True))
        self.close("image")
        self.check(self.limit("n",65536,M-1),["n"],0xffffffff)
        self.envelope("image","n",tag)
        return self.finish()


def source(t,tag):
    import native
    rows = list(map(json.loads,t.c.pin(t.root/"experiments/hia_arm64_runtime_targets/hepta.jsonl",
                                      native.TREE).splitlines()))
    tools = {0:(201,198,197,196,481),82:(479,483),**{i:(479,481) for i in range(1,5)}}
    blocks,entries = [],[]
    top = 1
    for idx in tools[tag]:
        r = rows[idx]
        text = t.c.pin(t.root/r["path"],r["source"])
        header,code = text.split(b"\n",1)
        t.c.need(header.startswith((b"hia-asm.v1 hepta.hia.program.v8 ",b"hia-asm.v1 hepta.hia.program.v9 ")),
                 "HIA assembly")
        functions = re.findall(rb"(?m)^fn (\w+)\(",code)
        renamed = {name:b"f"+str(i+top).encode() for i,name in enumerate(functions)}
        t.c.need(len(renamed) == len(functions) and functions[0] == b"f0","private functions")
        entries.append(renamed[b"f0"].decode())
        blocks.append(re.sub(rb'(?m)(^fn |"function":")(\w+)',lambda m:m[1]+renamed[m[2]],code))
        top += len(functions)
    wrapper = Fused(entries)
    body = wrapper.cli(tag) if tag else wrapper.scalar(top)
    return b"hia-asm.v1 hepta.hia.program.v9 selfhost_elf\n"+body+b"".join(blocks)+(b"" if tag else scan(top))

def scan(top):
    # On h201 canonical Core the first name is the unique scalar function's.
    # The readers never scan beyond the actual length-checked input.
    key = int.from_bytes(b'"name":"',"little")
    return f"""fn f{top}(v0:readbuf) -> (usize) effects(read,trap) entry(b0)
block b0(v0:readbuf)
  v1:usize = buffer.len(v0)
  v2:usize = const() {{"value":8}}
  v3:bool = compare.lt(v1,v2)
  branch v3 b4() b1(v0,v1,v2)
block b1(v4:readbuf,v5:usize,v6:usize)
  v7:usize = int.sub.wrap(v5,v6)
  v8:usize = const() {{"value":0}}
  jump b2(v4,v7,v8)
block b2(v9:readbuf,v10:usize,v11:usize)
  v12:bool = compare.gt(v11,v10)
  branch v12 b4() b3(v9,v10,v11)
block b3(v13:readbuf,v14:usize,v15:usize)
  v16:u64 = buffer.load.u64.le(v13,v15)
  v17:u64 = const() {{"value":{key}}}
  v18:bool = compare.eq(v16,v17)
  v19:usize = const() {{"value":1}}
  v20:usize = int.add.wrap(v15,v19)
  branch v18 b5(v15) b2(v13,v14,v20)
block b4()
  v21:usize = const() {{"value":0}}
  ret(v21)
block b5(v22:usize)
  v23:usize = const() {{"value":8}}
  v24:usize = int.add.wrap(v22,v23)
  ret(v24)
end
fn f{top+1}(v0:readbuf,v1:usize) -> (usize) effects(read,trap) entry(b0)
block b0(v0:readbuf,v1:usize)
  v2:usize = const() {{"value":0}}
  v3:bool = compare.eq(v1,v2)
  branch v3 b3() b1(v0,v1,v1)
block b1(v4:readbuf,v5:usize,v6:usize)
  v7:usize = buffer.len(v4)
  v8:bool = compare.ge(v6,v7)
  branch v8 b3() b2(v4,v5,v6)
block b2(v9:readbuf,v10:usize,v11:usize)
  v12:u8 = buffer.load(v9,v11)
  v13:u8 = const() {{"value":34}}
  v14:bool = compare.eq(v12,v13)
  v15:usize = const() {{"value":1}}
  v16:usize = int.add.wrap(v11,v15)
  branch v14 b4(v10,v11) b1(v9,v10,v16)
block b3()
  v17:usize = const() {{"value":0}}
  ret(v17)
block b4(v18:usize,v19:usize)
  v20:usize = int.sub.wrap(v19,v18)
  ret(v20)
end
""".encode()
