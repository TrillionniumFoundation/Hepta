# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Only synthetic arithmetic functions. ELF products stay byte strings."""
import oracle

M = 1<<20
SOURCE = b'''hia-asm.v1 hepta.hia.program.v9 selfhost_exec
fn f0(v0:readbuf,v1:mutbuf,v2:mutbuf) -> (u32) effects(read,write,trap) entry(b0)
block b0(v0:readbuf,v1:mutbuf,v2:mutbuf)
  v3:usize = buffer.len(v0)
  v4:u64 = int.cast(v3) {"mode":"wrap"}
  v5:u64 = const() {"value":K}
  v6:u64 = int.mul.wrap(v4,v5)
  v7:u64 = const() {"value":C}
  v8:u64 = int.add.wrap(v6,v7)
  v9:u32 = int.cast(v8) {"mode":"wrap"}
  ret(v9)
end
'''
INPUTS = ((0,0),(37,3),(73,3),(65537,3),(65537,65538),(0xffffffffffffffff,0xabcdef0112345678))


def source(k,c):
    return SOURCE.replace(b":K}",b":"+str(k).encode()+b"}").replace(b":C}",b":"+str(c).encode()+b"}")


def compile_cases(t,standalone):
    from hepta.hia_agent_assembly import assemble_program
    c = t.c
    products = []
    for j,(k,inc) in enumerate(INPUTS):
        s = source(k,inc)
        model = assemble_program(s)
        t.exec.inspect(model)
        checks = {}
        for n in (0,1,17,4096,65537):
            result,o,w,_,_,_ = t.exec.reference(model,"fixture",[bytes(n),bytes(8),bytes(8)])
            c.need(result == (n*k+inc)%(1<<32) and o == w == bytes(8),"input formula")
            checks[n] = result
        count,out,_ = t.call(479,"compile-"+str(j),s,M,M)
        text = oracle.body(t.tmp,k,inc)
        image = out[:count]
        c.need(count == 65536 and image == standalone(text),(j,"compiler ELF"))
        info = dict(k=str(k),increment=str(inc),source=c.digest(s),core=c.digest(model.canonical_bytes),
                    formula=checks,cli=c.digest(image),text=c.digest(text),length=len(text),links={})
        products.append((image,text,info))
    c.need(len(set(t.c.digest(x[0]) for x in products)) == len(INPUTS),"different products")
    raw = source(37,3)
    for label,data,size,want in (("operation",raw.replace(b"int.mul.wrap",b"int.notvalid"),M,0xffffffff),
                                ("capacity",raw,M-1,0xfffffffe)):
        n,_,_ = t.call(479,label,data,size,M,negative=True)
        c.need(n == want,"compiler refusal")
    return products


def relink(t,image,text,info,idx,tags,reference):
    for tag in tags:
        request = bytes([tag])+image
        n,o,_ = t.call(idx,"link-"+info["cli"][:10]+"-"+str(tag),request,M,M)
        expected = reference(text) if tag == 82 else reference(tag,text)
        t.c.need(n == 65536 and o[:n] == expected and o[8192:8192+len(text)] == text,(idx,"entire ELF"))
        info["links"][tag] = t.c.digest(o[:n])


def run(t):
    import scalar
    standalone,link,role = oracle.references(t)
    scalar_cases = scalar.modules(t)
    cases = compile_cases(t,standalone)
    scalars = scalar.link(t,scalar_cases,link)
    for image,text,info in cases:
        relink(t,image,text,info,481,(1,2,3,4),link)
    n,_,_ = t.call(481,"other-profile",b"R"+cases[0][0],M,M,negative=True)
    t.c.need(n == 0xffffffff,"link request tag")
    # The historical scalar format has more requirements than ET_REL alone.
    raw = t.c.pin(t.root/"experiments/hia_portable_flow/loop.hepta",
                  "d0bb7398f79bbbb61d5d15b505089e4e2354ee93af1cefb3273f6f680b821927")
    obj = t.c.guest(t.cli,b"aarch64-unknown-linux-gnu\n"+raw)
    t.c.need(t.c.digest(obj) == "d2cf2d47441d13fe83582611018daad2ade1b00b45d99cce9db810cb9ed25000",
             "separate flow object")
    n,_,_ = t.call(481,"other-object",bytes(1)+scalar.q(len(obj))+obj,M,M,negative=True)
    t.c.need(n == 0xffffffff,"other object refusal")
    for image,text,info in cases:
        relink(t,image,text,info,483,(82,),role)
    n,_,_ = t.call(483,"other-profile",b"\x01"+cases[0][0],M,M,negative=True)
    t.c.need(n == 0xffffffff,"role request tag")
    return [x[2] for x in cases],scalars
