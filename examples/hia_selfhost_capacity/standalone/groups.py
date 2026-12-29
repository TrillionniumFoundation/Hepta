# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Reassemble only checked bodies from public-size partitions. No partition is executed."""
import argparse
import struct
from tempfile import TemporaryDirectory
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

HEADER = b"hia-asm.v1 hepta.hia.program.v9 selfhost_exec\n"
LIMIT = 4194304
TRAP = b"  trap user\nend\n"
CALL = re.compile(rb' = call\([^()\n]*\) \{"function":"([A-Za-z_][A-Za-z0-9_]*)"\}\n')
NAME = re.compile(rb"fn ([A-Za-z_][A-Za-z0-9_]*)\(")


def need(condition, what):
    if not condition:
        raise ValueError(what)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def wire(doc):
    return json.dumps(doc,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()


def parts(data):
    need(len(data)<=LIMIT and data.isascii() and data.startswith(HEADER+b"fn ") and data.endswith(b"\nend\n"), "envelope")
    chunks = data[len(HEADER):].split(b"\nfn ")
    need(0<len(chunks)<=1024, "functions")
    bodies = {}
    for index,chunk in enumerate(chunks):
        src = (b"fn " if index else b"")+chunk+(b"\n" if index+1<len(chunks) else b"")
        match = NAME.match(src)
        need(match and src.endswith(b"\nend\n") and src.count(b"\nend\n")==1, "boundary")
        name = match[1]
        need(name not in bodies, "duplicate function")
        bodies[name]=src
    need(HEADER+b"".join(bodies.values())==data,"coverage")
    return bodies


def reference(data):
    bodies = parts(data)
    names = list(bodies)
    ranges = []
    start = 0
    while start < len(names):
        lines = 0
        end = start
        while end<len(names) and end-start<135:
            count = bodies[names[end]].count(b"\n")
            if lines+count>9400:
                break
            lines += count
            end += 1
        need(end>start, "oversize function")
        local=names[start:end]
        wanted=set(local)
        pending=local.copy()
        while pending:
            name=pending.pop()
            for callee in CALL.findall(bodies[name]):
                need(callee in bodies,"undefined function")
                if callee not in wanted:
                    wanted.add(callee)
                    if b"trap" not in bodies[callee].split(b"\n",1)[0].split(b" effects(")[1].split(b")")[0].split(b","):
                        pending.append(callee)
        imports=[n for n in names if n in wanted and n not in local]
        synthetic = []
        for name in imports:
            a,b,_=bodies[name].split(b"\n",2)
            need(b.startswith(b"block "),"entry")
            if b"trap" in a.split(b" effects(")[1].split(b")")[0].split(b","):
                synthetic.append(a+b"\n"+b+b"\n"+TRAP)
            else:
                synthetic.append(bodies[name])
        product=HEADER+b"".join(bodies[n] for n in local)+b"".join(synthetic)
        ranges.append((start,end,product))
        start=end
    return ranges


def signature(fn):
    return {k:v for k,v in fn.items() if k!="blocks"}


def verify(data, groups, assemble, expected):
    bodies = parts(data)
    names = [n.decode() for n in bodies]
    start = 0
    complete = {}
    imports = []
    metadata = []
    calls = Counter()
    for lo,hi,src in groups:
        need(lo==start and lo<hi<=len(names),"incomplete or overlapping groups")
        raw=parts(src)
        local = names[lo:hi]
        need(list(raw)[:len(local)]==[n.encode() for n in local],"group order")
        need(all(raw[n.encode()]==bodies[n.encode()] for n in local),"real body changed")
        checked = assemble(src)
        doc = checked.as_dict()
        need(set(doc)=={"module","schema","functions"} and doc["module"]=="selfhost_exec" and
             doc["schema"]=="hepta.hia.program.v9","module")
        rows = doc["functions"]
        need([f["name"] for f in rows]==[n.decode() for n in raw],"function order")
        real, imported = rows[:len(local)],rows[len(local):]
        declared = set(local)
        for fn in real:
            complete[fn["name"]]=fn
            for block in fn["blocks"]:
                for op in block["ops"]:
                    if op["op"]=="call":
                        target=op["attrs"]["function"]
                        calls["inside" if target in declared else "cross"]+=1
        imports.extend(imported)
        metadata.append(dict(first=lo,end=hi,import_count=len(imported),group_bytes=len(src),group_sha256=digest(src),
                  core_bytes=len(checked.canonical_bytes),core_sha256=digest(checked.canonical_bytes)))
        start = hi
    need(list(complete)==names,"uncovered function")
    for fn in imports:
        n=fn["name"]
        need(n in complete and signature(fn)==signature(complete[n]),"import mismatch")
    rebuilt = wire(dict(schema="hepta.hia.program.v9",module="selfhost_exec",functions=list(complete.values())))
    need(rebuilt==expected,"canonical mismatch")
    return dict(source_bytes=len(data),source_sha256=digest(data),core_bytes=len(rebuilt),core_sha256=digest(rebuilt),
                functions=len(complete),imports=len(imports),calls=dict(calls),groups=metadata),rebuilt


def controls(assemble):
    caller=b"""fn first(p:u32) -> (u32) effects(trap) entry(entry)
block entry(p:u32)
  answer:u32 = call(p) {"function":"second"}
  ret(answer)
end
"""
    declaration=b"""fn second(x:u32) -> (u32) effects(trap) entry(start)
block start(x:u32)
"""
    callee=declaration+b"  ret(x)\nend\n"
    stub=declaration+TRAP
    full=HEADER+caller+callee
    expected=assemble(full).canonical_bytes
    a=(0,1,HEADER+caller+stub)
    b=(1,2,HEADER+callee)
    def run(frames,goal=expected):
        return verify(full,frames,assemble,goal)
    need(run([a,b])[1]==expected,"positive control")
    checks={}
    def reject(name,action,reason):
        try:
            action()
        except ValueError as exc:
            need(str(exc)==reason,(name,str(exc)))
            checks[name]=reason
        else:
            raise ValueError("accepted "+name)
    reject("gap",lambda:run([b]),"incomplete or overlapping groups")
    reject("duplicate",lambda:run([a,a,b]),"incomplete or overlapping groups")
    reject("tail",lambda:run([a]),"uncovered function")
    different=(0,1,HEADER+caller+stub.replace(b"x:u32",b"y:u32"))
    assemble(different[2])
    reject("formal_name",lambda:run([different,b]),"import mismatch")
    changed=(1,2,HEADER+stub)
    reject("declaration_only",lambda:run([a,changed]),"real body changed")
    reject("wrong_result",lambda:run([a,b],assemble(HEADER+callee).canonical_bytes),"canonical mismatch")
    reject("truncated_header",lambda:unpack(b"x"),"frame header")
    reject("truncated_body",lambda:unpack(struct.pack("<QQQ",0,1,8)+b"123"),"frame length")
    reject("repeated_name",lambda:parts(full+callee),"duplicate function")
    reject("missing_definition",lambda:reference(HEADER+caller),"undefined function")
    return checks



PINS = {
    "compiler":"6395ba79d3da5bebf3975076a7ffd8f3529c21f406866534e5de2fc0c230d14b",
    "wide":"b625f2e0a12b7907b1051745951a836f3099fb78624b1aa4a10e45456b9894e9",
    "full":"98404c4af865c1d4bff01f780be6023087496db651c4fb5a38dc1f3f701b1905",
    "reader":"47b14e00555023dce5f58fd2c9869172e6d07dc545b1c1e227cf507abfe0c425",
    "canonical":"9e50af221a61f2ba0187e0bdae50b806eaaaf0bf978d6f60e04664e6cd5495ec",
    "seed":"daa38b02d656505708dda2635e9f74fd20e448b81044fa35ea16dd4ebc47912d",
}
SOURCES = {
    "compiler":("cd4157658e06ba0677c3b375f84d7558a3d265b7f38f37c6e51145e8b71613e6",
                "6b3a455c97170406a22f5dd725dae2bad0fb07543a0aa9eb0363b30ccda2f143"),
    "wide":("79220cbdbeaef0bbbbbce91c23ca6b0403d3a4688e93cd4415047a9e1d2eb064",
            "2bc0619f3318028a3a99db6b3851c0f609d82a9835e6a00df271cc7c25b17e54"),
    "full":("d905493762243253d28c1d6222875a9a3a92cf60bddfbb151b7078f89941e7c2",
            "47f8b81839c0a681eb5ba5d21cbe83289b1d999ee08827fd7cf6262fb96893f2"),
    "bootstrap":("9d5a31d5eb35850e6c88e8b4e304a57b0fa7a43d6ebc5b642cd29016b4e609e6",
                 "110be44129a532146ee7fca05bbfd7aabc86b978a45e3c60445848729bb3233a")
}
GROUP_IMAGE="b208d663cfb29aa3509e13621b95b76f57663c9445b1f6f3c4345196148ed25f"
GROUP_TEXT="20609e354921718ee1077b4cd8d62700a014c704a7fc752a93c9ddd837db79ae"


def native(path,source):
    r=subprocess.run([path],input=source,capture_output=True,timeout=360,env={"PATH":""})
    need(r.returncode==0 and not r.stderr and r.stdout, (path.name,r.returncode,r.stderr[:128]))
    return r.stdout


def unpack(raw):
    groups=[]
    while raw:
        need(len(raw)>=24,"frame header")
        lo,hi,n=struct.unpack_from("<QQQ",raw)
        need(0<n<=1048576 and 24+n<=len(raw),"frame length")
        groups.append((lo,hi,raw[24:24+n]))
        raw=raw[24+n:]
    need(groups,"empty stream")
    return groups


def budget(assembly,core):
    return [assembly.MAX_SOURCE_BYTES,assembly.MAX_LINES,assembly.MAX_FUNCTIONS,
            assembly.MAX_BLOCKS,assembly.MAX_OPERATIONS,core.MAX_NODES]


def one(name,profile,generator,assembly,core):
    src=(profile/(name+".hepta")).read_bytes()
    need(digest(src)==SOURCES[name][0],"program source")
    captured=native(generator,src)
    frames=unpack(captured)
    need(frames==reference(src),"partition mismatch")
    ordered=native(profile/"reader",src)
    expected=native(profile/"canonical",ordered)
    need(digest(expected)==SOURCES[name][1],"canonical reference")
    def public(data):
        checked=assembly.assemble_program(data)
        need(core.verify_program(checked.canonical_bytes).canonical_bytes==checked.canonical_bytes,
             "public Core round trip")
        return checked
    record,rebuilt=verify(src,frames,public,expected)
    try:
        direct=assembly.assemble_program(src)
    except assembly.HIAAssemblyRejected as exc:
        need(name!="bootstrap" and exc.code=="E_HIA_ASSEMBLY_LIMIT","whole assembly refusal")
        record["whole_request"]=exc.code
    else:
        need(name=="bootstrap" and direct.canonical_bytes==rebuilt,"whole and grouped")
        record["whole_request"]="accepted"
    target="seed" if name=="bootstrap" else name
    product=native(profile/"full",rebuilt)
    need(product==(profile/target).read_bytes(),"complete image")
    record.update(frame_bytes=len(captured),frame_sha256=digest(captured),ordered_sha256=digest(ordered),
                  image_sha256=digest(product),image_bytes=len(product))
    return record


def main(root,profile):
    sys.path.insert(0,str(root))
    from hepta import hia_agent_assembly as assembly, hia_program as core
    default=[1048576,16384,256,4096,16384,262144]
    need(budget(assembly,core)==default,"public budget")
    for tool,tag in PINS.items():
        need(digest((profile/tool).read_bytes())==tag,tool)
    src=Path(__file__).with_name("groups.hia.inc").read_bytes()
    need(digest(src)==GROUP_TEXT,"grouper")
    checked=assembly.assemble_program(src)
    image=native(profile/"full",src)
    need(digest(image)==GROUP_IMAGE and native(profile/"full",checked.canonical_bytes)==image,
         "grouper image")
    checks=controls(assembly.assemble_program)
    with TemporaryDirectory() as tmp:
        generator=Path(tmp)/"partition"
        generator.write_bytes(image)
        generator.chmod(0o500)
        records={}
        for name in SOURCES:
            records[name]=one(name,profile,generator,assembly,core)
            print(name,records[name]["functions"],records[name]["calls"],flush=True,file=sys.stderr)
    need(budget(assembly,core)==default,"public budget after")
    return dict(schema="hepta.hia.group-check.v1",public_limits=default,tools=PINS,
                programs=records,partition_core=checked.sha256,partition_image=GROUP_IMAGE,
                partition_text=GROUP_TEXT,partition_execution=False,negative_controls=checks,
                whole_public_admission_for_large_inputs=False,driver=digest(Path(__file__).read_bytes()))


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("root",type=Path)
    cli.add_argument("profile",type=Path)
    args=cli.parse_args()
    print(json.dumps(main(args.root.resolve(),args.profile.resolve()),sort_keys=True,indent=2))
