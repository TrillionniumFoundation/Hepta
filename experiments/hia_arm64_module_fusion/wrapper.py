# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Author a HIA wrapper. Only wrapper source is emitted by this file."""
import json

M = 1<<20


class Wrapper:
    def __init__(self,functions):
        self.functions = functions
        self.body,self.data = [],{}
        self.next,self.block = 0,0
        args = ",".join(self.var(k,v) for k,v in (("s","readbuf"),("o","mutbuf"),("w","mutbuf")))
        self.body.append(f"fn f0({args}) -> (u32) effects(alloc,read,write,trap) entry(b0)")
        self.body.append(f"block b0({args})")

    def var(self,key,kind):
        name = "v"+str(self.next)
        self.next += 1
        self.data[key] = (name,kind)
        return name+":"+kind

    def before(self,keys):
        return ",".join(self.data[k][0] for k in keys)

    def emit(self,op,inputs,*outputs,**attrs):
        args = self.before(inputs)
        prefix = ",".join(self.var(k,t) for k,t in outputs) or "_"
        attr = " "+json.dumps(attrs,separators=(",",":")) if attrs else ""
        self.body.append(f"  {prefix} = {op}({args}){attr}")

    def val(self,target,value,kind="usize"):
        self.emit("const",[],(target,kind),value=value)
        return target

    def binary(self,target,op,x,y,t="usize"):
        self.emit(op,[x,y],(target,t))
        return target

    def check(self,condition,live,status):
        # A failed block receives every live owner, including a failed allocation.
        old = self.data
        owned = [k for k,v in old.items() if v[1] == "buffer"]
        keys = list(dict.fromkeys(["s","o","w",*live,*owned]))
        fail,ok = self.block+1,self.block+2
        self.block += 2
        self.body.append(f"  branch {self.before([condition])} b{ok}({self.before(keys)}) b{fail}({self.before(owned)})")
        for b,params in ((fail,owned),(ok,keys)):
            self.data = {}
            args = ",".join(self.var(k,old[k][1]) for k in params)
            self.body.append(f"block b{b}({args})")
            if b == fail:
                for k in owned:
                    self.drop(k)
                self.val("err",status,"u32")
                self.body.append(f"  ret({self.before(['err'])})")

    def drop(self,item):
        self.emit("owner.drop",[item])
        del self.data[item]

    def allocate(self,item,size,live):
        self.emit("buffer.try_new",[size],(item,"buffer"),("ok","bool"))
        self.check("ok",live,0xfffffffe)

    def borrow(self,item,write):
        self.emit("borrow.mut" if write else "borrow.read",[item],(item+"_", "mutbuf" if write else "readbuf"))
        return item+"_"

    def close(self,*items):
        for item in items:
            self.emit("loan.end",[item+"_"])
            del self.data[item+"_"]

    def clear(self,k,n):
        self.emit("buffer.fill_range",[k,self.val("z",0),self.val("len",n),self.val("byte",0,"u8")])

    def store(self,k,offset,value):
        self.emit("buffer.store.u64.le",[k,self.val("at",offset),self.val("elem",value,"u64")])

    def copy(self,dest,src,at,offset,size):
        self.emit("buffer.copy_range",[dest,src,at,offset,size])

    def call(self,which,source,target):
        self.emit("call",[source,target,"w"],("n","u32"),function=self.functions[which])
        self.emit("int.cast",["n"],("n","usize"),mode="wrap")

    def limit(self,key,lo,hi):
        self.binary("small","compare.le",key,self.val("high",hi),"bool")
        self.binary("large","compare.ge",key,self.val("low",lo),"bool")
        return self.binary("ok","bool.and","small","large","bool")

    def consume(self,item,index):
        # Copy exactly one JSON record into a distinct input view.
        live = ["a","b"] if not index else ["left","a","b"]
        count = "a" if not index else "b"
        self.allocate("json",count,live)
        offset = self.val("off",16)
        if index:
            offset = self.binary("off","int.add.wrap","off","a")
        self.copy(self.borrow("json",True),"s",self.val("zero",0),offset,count)
        self.close("json")
        self.clear("w",M)
        for off,v in ((40,index),(48,2048),(56,48)):
            self.store("w",off,v)
        self.call(0,self.borrow("json",False),self.borrow("temp",True))
        self.close("temp","json")
        self.drop("json")
        live = ["a","b"] if not index else ["left"]
        self.check(self.limit("n",65,131072),[*live,"n"],0xfffffff0+index)
        self.allocate("frame","n",[*live,"n"])
        self.val("zero",0)
        self.copy(self.borrow("frame",True),self.borrow("temp",False),"zero","zero","n")
        self.close("temp","frame")
        self.clear("w",M)
        target = self.borrow("temp",True)
        self.clear(target,M)
        self.call(1,self.borrow("frame",False),target)
        self.close("temp","frame")
        self.drop("frame")
        self.check(self.limit("n",64,262144),[*live,"n"],0xfffffff2+index)
        self.data[item] = self.data["n"]
        self.allocate(item+"_object",item,[*live,item])
        self.val("zero",0)
        self.copy(self.borrow(item+"_object",True),self.borrow("temp",False),"zero","zero",item)
        self.close(item+"_object","temp")

    def make(self):
        for k in "sow":
            self.emit("buffer.len",[k],(k+"len","usize"))
        self.limit("slen",18,65552)
        for k,size in (("olen",8*M),("wlen",16*M)):
            self.binary("match","compare.eq",k,self.val("bound",size),"bool")
            self.binary("ok","bool.and","ok","match","bool")
        self.check("ok",[],0xffffffff)
        for key,off in (("a",0),("b",8)):
            self.emit("buffer.load.u64.le",["s",self.val("pos",off)],("size","u64"))
            self.emit("int.cast",["size"],(key,"usize"),mode="wrap")
            self.check(self.limit(key,1,32768),["a"] if key=="a" else ["a","b"],0xffffffff)
        self.binary("n","int.add.wrap","a","b")
        self.binary("n","int.add.wrap","n",self.val("head",16))
        self.emit("buffer.len",["s"],("slen","usize"))
        self.check(self.binary("ok","compare.eq","n","slen","bool"),["a","b"],0xffffffff)
        self.allocate("temp",self.val("t",M),["a","b"])
        self.consume("left",0)
        self.consume("right",1)
        self.drop("temp")
        self.binary("n","int.add.wrap","left","right")
        self.binary("n","int.add.wrap","n",self.val("header",50))
        self.allocate("link","n",["left","right"])
        dst = self.borrow("link",True)
        for offset,value in ((0,int.from_bytes(b"HIALNK01","little")),(8,2),(16,2),(24,0),(32,0x3066)):
            self.store(dst,offset,value)
        self.val("zero",0)
        self.val("at",34)
        for role in ("left","right"):
            self.emit("int.cast",[role],("length","u64"),mode="wrap")
            self.emit("buffer.store.u64.le",[dst,"at","length"])
            self.binary("at","int.add.wrap","at",self.val("stride",8))
            key = role+"_object"
            self.copy(dst,self.borrow(key,False),"at","zero",role)
            self.close(key)
            self.drop(key)
            self.binary("at","int.add.wrap","at",role)
        self.close("link")
        self.clear("w",16*M)
        self.emit("call",[self.borrow("link",False),"o","w"],("rc","u32"),function=self.functions[2])
        self.close("link")
        self.drop("link")
        self.body.append(f"  ret({self.before(['rc'])})")
        self.body.append("end")
        return ("\n".join(self.body)+"\n").encode()
