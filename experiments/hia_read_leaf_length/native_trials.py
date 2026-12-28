"""Build, bind and verify the test images and their C runners."""
from copy import deepcopy
from pathlib import Path
import importlib.util
import json
import re
import time

from model import HERE,HOLD,old,match,measure,require,run,trial,T,plan,masked
import training
import agent

PRIMARY=("agent","tuned","carry_rs","carry_cpp","suffix_rs","suffix_cpp","port_rs","port_cpp")
EXTRA=("tuned","short","wrapped","agent","carry_rs","carry_cpp")
COMPILERS=("tuned","short","wrapped","compiler","ordinary","agent")
ALL=PRIMARY+("short","wrapped","ordinary","compiler")
SEED=(0,1,7,2,6,3,5,4)
CC=["gcc","-O3","-march=x86-64","-mtune=generic","-no-pie","-Wl,-z,noexecstack"]
ORDERED=tuple(tuple((j+i)%8 for j in SEED) for i in range(8))
spec=importlib.util.spec_from_file_location("length_host",HOLD/"independent.py")
side=importlib.util.module_from_spec(spec)
spec.loader.exec_module(side)
side.NAMES=EXTRA
cost=importlib.util.module_from_spec(spec)
spec.loader.exec_module(cost)
cost.NAMES=COMPILERS


def check_plan(tmp,route):
    from hepta import hia_read_leaf_machine as leaf
    from hepta.hia_program_native import emit_program_machine
    import overlap
    p,conf=plan(True)
    exports=(("context_tokens",run.LIMIT),)
    build={}
    start=time.perf_counter_ns()
    ordinary=emit_program_machine(p,machine_plan=conf["base"],foreign_buffer_exports=exports)
    ordinary_time=time.perf_counter_ns()-start
    compiler=leaf.emit_read_leaf_machine(p,plan=conf,foreign_buffer_exports=exports)
    wrapped=overlap.emit(p,plan=conf,mode=route["profile"].removeprefix("entry_"))
    start=time.perf_counter_ns()
    selected=overlap.emit(p,plan=conf,mode=route["profile"])
    short_time=time.perf_counter_ns()-start
    chosen=json.loads((HERE/"selection.json").read_bytes())["objects"][route["profile"]]
    require(route["short_image"]==selected.sha256==chosen["raw"] and selected.core_sha256==route["short_core"]
            and selected.machine_plan_sha256==route["short_plan"] and selected.implementation_sha256==chosen["implementation"],
            "candidate drift")
    for name,image in (("short",selected),("wrapped",wrapped),("compiler",compiler)):
        require(image.core_sha256==p.sha256 and image.canonical_object_sha256==ordinary.sha256,"mismatched Core")
        build[name]=training.image(tmp,name,image)
    require(ordinary.core_sha256==p.sha256,"changed ordinary emitter")
    build["ordinary"]=training.image(tmp,"ordinary",ordinary)
    dispatch_code,dispatch_text=agent.dispatch(route)
    (tmp/"agent.o").write_bytes(dispatch_code)
    build["agent"]={"object_sha256":run.digest(dispatch_code),"text":dispatch_text.hex(),"bytes":len(dispatch_text)}
    bad_conf=deepcopy(conf)
    bad_conf["transient_registers"]["last_pidx"]="r8"
    for action in (lambda:overlap.emit(p,plan=bad_conf,mode=route["profile"]),
                   lambda:overlap.emit(plan(False)[0],plan=conf,mode=route["profile"]),
                   lambda:agent.dispatch(dict(route,min_bytes=0)),
                   lambda:agent.dispatch(dict(route,short_image="0"*64)),
                   lambda:agent.dispatch(dict(route,max_bytes=run.LIMIT))):
        try:
            action()
        except ValueError:
            continue
        raise ValueError("accepted changed plan or code")
    require(masked(True).encode()==(HERE/"masked.hepta").read_bytes(),"HIA source drift")
    return build,{"ordinary_ns":ordinary_time,"selected_ns":short_time}


def link(tmp,name,src,symbols,objs):
    (tmp/(name+".c")).write_text(src)
    argv=[*CC,name+".c",*(k+".o" for k in objs),"-o",name]
    run.command(*argv,cwd=tmp)
    entries={}
    for row in run.command("nm","-S",name,cwd=tmp).decode().splitlines():
        a=row.split()
        if len(a)==4 and a[3] in symbols:
            entries[a[3]]={"address":int(a[0],16),"size":int(a[1],16)}
    require(set(entries)==set(symbols) and len({x["address"] for x in entries.values()})==len(symbols),
            "overlapping binding in "+name)
    return {"command":argv,"source_sha256":run.digest(src.encode()),"binary":run.digest((tmp/name).read_bytes()),
            "entries":entries}


def batch(tmp,name,names):
    symbols=[x+"_tokens" for x in names]
    proto=(measure.HERE/"runner.c").read_text()
    decl=", ".join(symbols)
    body="extern Counter "+decl+";\nstatic Counter *const counters[] = {"+decl+"};\n"
    body+="static const char *const names[] = {"+",".join(json.dumps(x) for x in names)+"};\n"
    body+="static const unsigned orders[][8] = {"+",".join("{"+",".join(map(str,r))+"}" for r in ORDERED)+"};\n"
    proto=proto[:proto.index("extern Counter")]+body+proto[proto.index("enum { EXTENT"):]
    proto=proto.replace("< 6;",f"< {len(names)};").replace("% 6]","% 8]").replace("<= '5'","<= '7'")
    if len(names)!=8:
        proto=re.sub(r'require\(checking \|\| .*?, "bad rotation"\);','require(checking, "only verification");',proto)
        proto=proto[:proto.index("    } else {\n        const unsigned rotation")]+"    }\n"+proto[proto.index("    for (uint32_t i = 0; i < n; ++i) free"):]
    return link(tmp,name,proto,symbols,tuple(dict.fromkeys((*names,"short"))))


def build(snap,tmp,args,route):
    identity=old.build(snap,tmp,args)
    original=json.loads((HOLD/"results/measurements.json").read_bytes())["identity"]
    for k,v in identity.items():
        require(v==original[k],"changed matched fixture "+k)
    require(run.digest((tmp/"raw.o").read_bytes())==route["long_image"],"protected image drift")
    new,compile_ns=check_plan(tmp,route)
    peers=training.compile_peers(tmp,args.rustc)
    training_record=json.loads((HERE/"selection.json").read_bytes())
    require(all(row==training_record["objects"][name] for name,row in peers.items()),"changed native control")
    main=batch(tmp,"bench",PRIMARY)
    checker=batch(tmp,"check_all",ALL)
    decl=", ".join(x+"_tokens" for x in EXTRA)
    host=(HOLD/"host.c").read_text()
    host=re.sub(r"extern counter .*?;",f"extern counter {decl};",host)
    host=re.sub(r"functions\[\] = .*?;",f"functions[] = {{{decl}}};",host,flags=re.S)
    host=host.replace("check(size && count<=size","check(count<=size")
    independent=link(tmp,"host",host,[x+"_tokens" for x in EXTRA],
                     EXTRA)
    (tmp/"cost").mkdir()
    cost_declarations=", ".join(x+"_tokens" for x in COMPILERS)
    cost_src=host.replace(decl,cost_declarations)
    cost_host=link(tmp,"cost/host",cost_src,[x+"_tokens" for x in COMPILERS],COMPILERS)
    guards={}
    for name in ("agent","short","wrapped","suffix_rs","suffix_cpp","carry_rs","carry_cpp"):
        proto=(trial.prev.HERE/"canary.c").read_text().replace("register_tokens",name+"_tokens")
        objs=list(dict.fromkeys([name,"advanced","tuned","short"]))
        target="guard_"+name
        guards[name]=link(tmp,target,proto,[name+"_tokens","context_tokens"],objs)
        count=int(run.command("./"+target,cwd=tmp))
        require(count==1545,"failed guard-page check")
        guards[name]["canary_calls"]=count
    dis=run.command("objdump","-d","--no-show-raw-insn","-M","intel","--disassemble=agent_tokens","bench",cwd=tmp).decode()
    require(re.findall(r"call\s+\w+ <(\w+)>",dis)==["short_tokens","tuned_tokens"],"wrong dispatch binding")
    return {"frozen":identity,"new":new,"peers":peers,"bench":main,"checker":checker,"independent":independent,
            "guards":guards,"dispatch":dis,"cost":cost_host},compile_ns


def verify(tmp,cpu,cases):
    expected=[n for _,n in cases]+measure.GUARDS
    data=run.pack(cases)
    output=run.command("./check_all",str(cpu),"check",cwd=tmp,data=data)
    for i,(line,value) in enumerate(zip(output.splitlines(),expected,strict=True)):
        require(list(map(int,line.split()))==[i]+[value]*len(ALL),"mismatched checked row")
    return {"count":len(cases),"bytes":sum(len(s) for s,n in cases),"invalid":sum(n==run.INVALID for s,n in cases),
            "input_hash":run.digest(data),"output_hash":run.digest(output),"guards":measure.GUARDS}


def tail_controls():
    for before in (b"Q",b" ",b"0"):
        first=(b"a"+before*31)
        for width in range(1,16):
            for offset in range(width):
                for byte in range(256):
                    yield first+before*offset+bytes([byte])+b"x"*(width-offset-1)
    for n in (0,1,15,16,17,63,64,65,1022,1023,1024,1025,4095,4096,4097,65537,run.LIMIT):
        for unit in (b" ",b"a",b">:",b"\n.\xff",b"i3->(u8)"):
            yield (unit*(n//len(unit)+1))[:n]
