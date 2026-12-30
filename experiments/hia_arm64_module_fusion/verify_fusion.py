# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""A fixed compiler fixture only. Never run the returned x86-64 products."""
from pathlib import Path
import json
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import arena
import compose

LIMITED = "3b0795038efbf9c49476f4cdf8ae72b0ff90d2067120d57606464cf20af6663b"
MID = "9fcbbb80e6f3e0b6dec4983e72718473de9ccb7b438cec6517cbd4bfd23d5c81"
FINAL = "20cbb2427de3b2559f1cadc66f0288b51264f0be9a2ec21bc4db71cac1412b67"
SOURCE = "4677b9fd48358f1ed33aba19ddfc110d4f6fc211c7d8ecd0897bae22123c8da1"
OBJECT = "6e2093f820e28106db839cc1b2525f81e77dddb4d4459ddaf524d421f4cb73c1"
BIND = "ddab2a490cabb479be0c456f808e18cc0e70b6248e23b97f93bd0b05c26ac1da"
CALLS = "a3e48d7711456ef2633bb733ea3ad0b9da54181cf70c4a3331d09c035a2e79be"
M = 1<<20


def oracle(c,e,doc):
    path = e/"hia_arm64_typed_text/a64.py"
    c.pin(path,"5476f84a37897c28b2cfb468bfb0fbae0a88caab5184058563c30652ba4e9bee")
    delta = c.pin(e/"hia_arm64_large_frames/abi.patch","a4a3a739a14d4645fc0d762af4f7bfeaffb6a38926104fa3fa3bf0c47fee92b9")
    text = subprocess.check_output(["patch","-s","-F0","-o","-",path],input=delta,timeout=15)
    mod = e/"hia_arm64_runtime_owned/model_owned.py"
    c.pin(mod,"f53997f0f5ad07bc986f168668e44caa66999f76cabfe1c42741cd65301f05f6")
    source = runpy.run_path(str(mod))["upgraded"](text.decode())
    c.need(c.digest(source.encode()) == "e3c4575e889a968edefd80ab34a9710f242815235108ca64555cbe64a9e8db25","oracle")
    api = {}
    exec(source,api)
    code,labels,symbols = api["statements"](doc)
    c.need(len(code)*4 < M and len(labels)*16 < arena.IMAGE-arena.FIX,"reference bounds")
    result = api["expected"](api["clang_text"](code,labels),symbols)
    c.need(c.digest(result) == OBJECT,"fixed object")
    return result,len(code)


def tool(c,root,tmp,src):
    def checked(name,blob,key):
        c.need(c.digest(blob) == key,"fixed compiler")
        path = tmp/name
        path.write_bytes(blob)
        path.chmod(0o700)
        return path
    stream = c.assemble(root)
    c.need(c.digest(stream) == c.STREAM,"boot source")
    old = c.seed.build(stream)
    prior = checked("original",old,c.IMAGE)
    c.guest(prior,src,75)
    expanded,changes = arena.extend(c,stream)
    c.need(c.digest(expanded) == LIMITED and len(changes) == 56,"size adjustments")
    expected = c.seed.build(expanded)
    c.need(c.digest(expected) == FINAL,"cold reference")
    first = c.guest(prior,expanded)
    # The previous writer supplies the old startup sizes once. The embedded
    # new writer supplies the two new startup words from generation two on.
    c.need(first == expected[:8496]+old[8496:8500]+expected[8500:8512]+old[8512:8516]+expected[8516:],
           "first writer")
    one = checked("first",first,MID)
    two = checked("second",c.guest(one,expanded),FINAL)
    three = checked("third",c.guest(two,expanded),FINAL)
    c.need(c.guest(three,expanded) == expected,"fixed point")
    return three


def requests(spec):
    provider,consumer = [spec.fixtures(6,p)[0] for p in (True,False)]

    def pair(x,y):
        return spec.q(len(x),len(y))+x+y

    yield "37",pair(provider,consumer),4096
    yield "73",pair(provider.replace(b'"value":37',b'"value":73'),consumer),4096
    for value in (42,1301):
        aux = provider.replace(b'"value":37',b'"value":'+str(value).encode())
        aux = aux.replace(b'"lib"',b'"aux"').replace(b'"f1"',b'"f2"')
        side = consumer.replace(b'"lib"',b'"aux"').replace(b'"f1"',b'"f2"').replace(b'"dep"',b'"ext"')
        yield str(value),pair(aux,side),4096
    yield "short-input",pair(provider,consumer)[:-1],0xffffffff
    yield "left-schema",pair(b"{}",consumer),0xfffffff0
    yield "right-schema",pair(provider,b"{}"),0xfffffff1
    yield "unknown-symbol",pair(provider,consumer.replace(b'"symbol":"f1"',b'"symbol":"f2"')),0xffffffff


def run(root,kit,tmp):
    e = root/"experiments"
    lib = e/"hia_arm64_link_calls"
    sys.path[:0] = [str(e/"hia_arm64_cold_start"),str(lib)]
    import verify as c
    c.pin(lib/"native.py","7554d06be1fa4d0d30c0ad2ed2ad58ddf4915963478af4dc52c4c1e88b4bdead")
    import native
    t = native.Native(root,kit,tmp,())
    ref = json.loads(c.pin(lib/"results.json",CALLS))["chains"]["6"]
    known = {str(r["constant"]):r["digest"] for r in ref["images"]}
    from hepta.hia_agent_assembly import assemble_program
    src = compose.compose(root,c)
    c.need(c.digest(src) == SOURCE and t.b.profile(src) == "owned","fixed composite")
    program = assemble_program(src)
    t.exec.inspect(program)
    original = assemble_program(compose.compose(root,c,recursive=True))
    t.exec.inspect(original)
    c.need((HERE/"join.hepta.inc").read_bytes() == src.split(b"\n",1)[1].split(b"\nfn f1(",1)[0]+b"\n",
           "published wrapper")
    count = arena.room(c,program)
    obj,insns = oracle(c,e,program.as_dict())
    c.guest(t.cli,b"aarch64-unknown-linux-gnu\n"+src,75)
    assembler = tool(c,root,tmp,src)
    actual = c.guest(assembler,src)
    c.need(actual == obj,"independent ELF reference")
    linked = native.link(c,t.b,t.a,tmp,t.binder,src,actual,(SOURCE,OBJECT))
    c.need(linked["bound"] == BIND and linked["stack"] == 4268032 and linked["linked"] ==
           "af5d18f19d43a4bf356a60140ddcee5d5cede1559f78d6df650549b141ffc9da","verified private f0")
    results = []
    baseline = None
    for name,raw,status in requests(t.spec):
        initial = [raw,bytes(8*M),bytes(16*M)]
        n,o,w,_,steps,peak = t.exec.reference(program,"f0",initial)
        c.need(n == status,(name,n))
        old = t.exec.reference(original,"f0",initial)
        c.need(old[:3] == (n,o,w),"loop vs tail call")
        if name in known:
            c.need(c.digest(o[:n]) == known[name] and not any(o[n:]),"full staged image")
        if name == "37":
            baseline = o[:n]
            c.need(baseline[278:280] == b"\x48\xb8" and baseline[280:288] == t.spec.q(37),"movabs")
        if status == 4096:
            c.need(o[:n] == baseline[:280]+t.spec.q(int(name))+baseline[288:] and
                   not any(o[n:]),"complete literal change")
        expected = t.a.packet(raw,o,w,n)
        request = t.a.packet(*initial)
        c.need(len(request) < native.WIDE,"fixed packet")
        binary = tmp/"sample"
        c.pin(binary,linked["linked"])
        got = c.guest(binary,request)
        c.need(got == expected,(name,"complete output and memory"))
        results.append(dict(name=name,bytes=len(got),in_bytes=len(raw),request=c.digest(request),steps=steps,
                            original_steps=old[4],peak=peak,frame=c.digest(got),status=n,product=c.digest(o[:n]) if n == 4096 else None))
    return dict(base=c.IMAGE,stream=LIMITED,bootstrap=[MID,FINAL,FINAL],source=SOURCE,source_bytes=len(src),
                core=c.digest(program.canonical_bytes),core_bytes=len(program.canonical_bytes),nodes=count,
                functions=len(program.as_dict()["functions"]),object=OBJECT,object_bytes=len(actual),
                instructions=insns,link=linked,checks=results)


if __name__ == "__main__":
    root,kit = (Path(p).resolve(strict=True) for p in sys.argv[1:])
    with TemporaryDirectory() as d:
        report = run(root,kit,Path(d))
    print(json.dumps(report,sort_keys=True,indent=2))
