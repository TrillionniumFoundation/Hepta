# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Fixed Core and plain JSON graphs, stepped by the existing typed observer."""
import ctypes
from collections import Counter
import json
from types import SimpleNamespace

WIRE = "3838d2a5efddefd07f6f526f9e84637fbae7b210dc0a4046b30dbd66fd41180d"


def encode(t,label,doc,budget,*,ascii=False,sort=True,status=2):
    from session import mirror
    c = t.c
    c.pin(t.root/"hepta/hia_json_wire_native.py",WIRE)
    from hepta.hia_json_wire_native import WireSession,ForeignGraphObserver,HIAEditRejected
    row = t.records[350]
    checks = []
    c.pin(t.tmp/"sample",row["linked"])

    def entry(source,size,output,nout,scratch,nwork):
        c.need(len(checks) < 1200 and 0 <= size <= 65536 and
               0 < nout <= 2048 and 0 < nwork <= 131072,"bounded wire buffers")
        src = ctypes.string_at(source,size)
        initial = ctypes.string_at(output,nout)
        state = ctypes.string_at(scratch,nwork)
        n,out,work,steps = mirror(t,src,initial,state,3_000_000)
        frame = t.a.packet(src,initial,state)
        reply = c.guest(t.tmp/"sample",frame)
        c.need(reply == t.a.packet(src,out,work,n),"whole wire state")
        at = 64+len(src)
        ctypes.memmove(output,reply[at:at+nout],nout)
        ctypes.memmove(scratch,reply[at+nout+16:-16],nwork)
        checks.append((n,len(src),len(frame),steps,c.digest(frame),c.digest(reply)))
        return n

    observer = ForeignGraphObserver()
    instance = WireSession(SimpleNamespace(_entry=entry),observer,observer.register(doc),budget,
                           ensure_ascii=ascii,sort_keys=sort)
    try:
        output = instance.run()
    except HIAEditRejected:
        c.need(status >= 100,"unexpected rejection")
        output = None
    else:
        expected = json.dumps(doc,sort_keys=sort,ensure_ascii=ascii,separators=(",",":")).encode()
        c.need(status == 2 and output == expected,"independent JSON bytes")
    c.need(checks and checks[-1][0] == status,"terminal state")
    row["runs"].append(dict(test=label,calls=len(checks),terminal=status,denied=status >= 100,
                            empty=sum(not r[1] for r in checks),steps=sum(r[3] for r in checks),
                            bytes=sum(r[2] for r in checks),result=c.digest(output) if output else None,
                            statuses=dict(Counter(r[0] for r in checks)),
                            transcript=c.digest(json.dumps(checks,separators=(",",":")).encode())))
    return output


def verify(tools):
    import native
    import workspace
    import instruction
    from frames import M,call
    from hepta.hia_agent_assembly import render_assembly
    from hepta.hia_program import verify_program
    t = tools[350]
    c = t.c
    loop = []
    loop.append(loop)
    obj = {"z":-12345678901234567890,"a":"算术\n🔧","x":[True,False,None]}
    encode(t,"utf8",obj,256,sort=False)
    encode(t,"ascii-sort",obj,256,ascii=True)
    encode(t,"duplicate",{"1":42,1:43},128,sort=False,status=107)
    encode(t,"recursive",loop,128,sort=False,status=104)
    encode(t,"size","x"*9,10,sort=False,status=108)
    encode(t,"envelope",["abc","def"],12,sort=False,status=116)
    targets = []
    for value in (37,73):
        spec = dict(schema=workspace.SCHEMA,module="demo",exports=["f0"],
                    functions=[workspace.function(0,value)])
        model = verify_program(spec)
        source = render_assembly(model).encode()
        core = call(tools[201],str(value),source,M,M)
        doc = json.loads(core)
        c.need(doc == spec,"source frontend")
        data = encode(t,"Core-"+str(value),doc,512)
        products = []
        for i,target in enumerate(native.TARGETS):
            encoded = [c.guest(t.cli,target.encode()+b"\n"+item) for item in (source,core,data)]
            c.need(encoded[0] == encoded[1] == encoded[2],"equivalent source forms")
            raw = encoded[0]
            if i < 2:
                off,n,syms = instruction.elf(c,raw)
            elif i < 4:
                off,n,syms = instruction.mach(c,raw,i-1)
            else:
                off,n,syms = instruction.coff(c,raw)
            variant = (0,1,1,1,2)[i]
            expected = instruction.assemble(t,value,variant)[:44+4*variant]
            c.need(raw[off:off+n] == expected and syms == {b"f0":(0,True)},"AArch64 leaf")
            products.append(c.digest(raw))
        targets.append(products)
    c.need(all(a != b for a,b in zip(*targets,strict=True)),"literal change")
    return targets
