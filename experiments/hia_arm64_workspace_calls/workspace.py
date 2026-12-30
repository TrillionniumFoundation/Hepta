# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""A four-function numerical chain with a unique public f0 and one mutable literal."""
import json

from frames import M,call,q,record

SCHEMA = "hepta.hia.program.v8"
GRAPH = "ba8b39565bede5f2bc9848f9d31ee41ed588a516afbcf499778d6d0b5b130f80"
INVALID = 0xffffffff
MISSING = 0xfffffff9


def encode(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":")).encode()


def function(i,value,callee=None):
    op = dict(op="const",args=[],attrs={"value":value}) if callee is None else dict(
        op="call",args=[],attrs={"function":"f"+str(callee)})
    op["out"] = [dict(name="v1",type="u64")]
    block = dict(id="b0",params=[],ops=[op],term=dict(op="ret",values=["v1"]))
    return dict(name=f"f{i}",params=[],returns=["u64"],effects=[],entry="b0",blocks=[block])


def materialized(value):
    # The entry name is preserved. Providers get consecutive fresh identifiers.
    functions = [function(1,value),function(2,value,1),function(3,value,2),function(0,value,3)]
    return dict(schema=SCHEMA,module="core_workspace",exports=["f0"],functions=functions)


def expected(funcs):
    modules = []
    for part,f in enumerate(reversed(funcs)):
        label = f"selfhost_part_{part}"
        core = dict(schema=SCHEMA,module=label,functions=[f])
        imports = []
        if part:
            name = f"f{4-part}"
            imports.append(dict(alias=name,module=f"selfhost_part_{part-1}",symbol=name))
        modules.append(dict(core=core,exports=[f["name"]],imports=imports))
    return encode(dict(schema="hepta.hia.core-workspace.v1",entry="selfhost_part_3",modules=modules))


def produce(tools,value):
    from hepta.hia_agent_assembly import render_assembly
    from hepta.hia_program import verify_program
    c = tools[565].c
    funcs = [function(i,value,i+1 if i < 3 else None) for i in range(4)]
    doc = dict(schema=SCHEMA,module="selfhost",functions=funcs)
    src = render_assembly(verify_program(doc)).encode()
    key = str(value)
    header = src.splitlines(keepends=True)[0]
    p = call(tools[565],"plan-"+key,b"P"+src,M,0)
    c.need(p == b"\4"+src,"partition frame")
    # All functions have one instruction and a different SCC in reverse order.
    offsets = [src.index(f"fn f{i}(".encode()) for i in range(4)]+[len(src)]
    rows = b"".join(q(1,offsets[i],offsets[i+1],3-i,3-i) for i in range(4))
    matrix = bytes(int(j == i+1) for i in range(4) for j in range(4))
    for planner in (542,546,547):
        plan = call(tools[planner],"partition-"+key,p,M,M)
        c.need(plan == q(4,4,4)+rows+matrix,"ranges, owners and calls")
    batch = call(tools[565],"source-"+key,b"S000"+plan+src,M,0)
    c.need(batch == q(0)+src,"source cursor")
    core = call(tools[201],"functions-"+key,batch[8:],M,M)
    c.need(json.loads(core) == doc,"source model")
    records = call(tools[564],"canonical-"+key,core,M,M)
    c.need(records == b"".join(record(encode(f)) for f in funcs),"function records")
    joined = b""
    for part in range(4):
        request = f"F000{part}".encode()+header+plan+records
        transfer = call(tools[565],f"frame-{part}-{key}",request,M,0)
        c.need(transfer == q(0,len(records))+plan+q(part,0,4,8)+b"\x08selfhost"+records,"writer frame")
        fragment = call(tools[566],f"part-{part}-{key}",transfer[16:],M,2048)
        c.need(fragment[0] == 1,"valid piece")
        joined += fragment[1:]
    c.need(joined == expected(funcs),"independent workspace")
    if value == 37:
        call(tools[565],"unknown-part",b"F0004"+request[5:],M,0,error=INVALID)
        invalid = transfer[16:16+len(plan)]+q(4)+transfer[24+len(plan):]
        call(tools[566],"unknown-part",invalid,M,2048,error=INVALID)
    return joined,dict(source=c.digest(src),graph=c.digest(plan),workspace=c.digest(joined),
                       input_bytes=len(src),workspace_bytes=len(joined))


def resolve(tools,packed,value):
    from hepta.hia_agent_assembly import render_assembly
    from hepta.hia_program import verify_program
    from hepta.hia_program_runtime import _Machine
    from hepta.hia_core_module_graph_native import encode_workspace
    c = tools[306].c
    key = str(value) if value else "missing"
    failure = 0 if value else MISSING
    facts = call(tools[306],"facts-"+key,packed,64*M+4096,16*M+8192)
    c.need(facts == encode_workspace(packed)[0],"independent graph encoding")
    graph = call(tools[299],"link-"+key,facts,256,4096,error=failure)
    wire = call(tools[308],"resolve-"+key,packed,M,M,error=failure)
    asm = call(tools[310],"materialize-"+key,packed,88*M,16*M+8192,error=failure)
    if failure:
        return dict(facts=c.digest(facts),status=failure)
    none = (1<<64)-1
    c.need(graph == b"HIAMOR01"+q(4,4,3,3,4,3,0,0,1,2,3,0,1,2,0,1,2,none,none,none,3),"graph order")
    expected = materialized(value)
    model = verify_program(expected)
    c.need(json.loads(wire) == expected and asm == render_assembly(model).encode(),"canonical links")
    reread = call(tools[201],"reread-"+key,asm,M,M)
    c.need(json.loads(reread) == expected,"materialized program")
    machine = _Machine(model,128,0,None,8)
    result, = machine.invoke(machine.functions["f0"],[])
    c.need(result == value,"numerical model")
    return dict(facts=c.digest(facts),graph_result=c.digest(graph),resolved=c.digest(wire),text=c.digest(asm),
                roundtrip=c.digest(reread),model=c.digest(model.canonical_bytes),numeric=result,
                outputs=objects(tools[201],asm,wire,reread,value))


def verify(tools):
    t = tools[201]
    c = t.c
    c.pin(t.root/"hepta/hia_core_module_graph_native.py",GRAPH)
    checks = []
    for value in (37,73):
        packed,info = produce(tools,value)
        info.update(resolve(tools,packed,value))
        checks.append(info)
        if value == 37:
            altered = packed.replace(b'"symbol":"f1"',b'"symbol":"no"')
            c.need(altered != packed,"changed import")
            missing = resolve(tools,altered,None)
    a,b = checks
    c.need(a["graph"] == b["graph"] and a["facts"] == b["facts"] and a["model"] != b["model"] and
           all(l != r for l,r in zip(a["outputs"],b["outputs"],strict=True)),"value and graph")
    return dict(variants=checks,unresolved=missing)


def objects(t,asm,wire,reread,value):
    import native
    import instruction
    plans = [instruction.assemble(t,value,j) for j in range(3)]
    records = []
    for i,target in enumerate(native.TARGETS):
        received = [t.c.guest(t.cli,target.encode()+b"\n"+src) for src in (asm,wire,reread)]
        t.c.need(received[0] == received[1] == received[2],(target,"Core and text object"))
        records.append(instruction.inspect(t.c,i,received[0],plans[(0,1,1,1,2)[i]]))
    return records
