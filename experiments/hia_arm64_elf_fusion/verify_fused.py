# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Only execute independently reproduced ARM64 tools. Products remain bytes."""
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
M = 1<<20
FIXTURE = "87db7c3f54c18c11a981bfeb73787335def675fdd696568a5bc31ee6e0f5b995"
INPUTS = {
    "arithmetic.py":"b590148a299b108475e627bb07efc48d5c8e7e01fdde7c6522430bf012731995",
    "scalar.py":"d24d094251cfa6657c29f2c625b05993283d1ba04b575365d91d60d6dbc9d2b7",
    "oracle.py":"132ea6fa46723a7eb60326de3a4dc500bc0f6f26b3ff1aaddb0ba7973f71756c",
}
PREVIOUS = {
    "wrapper.py":"19c501ef5683ab19616e24043c8146e8a0f94db1efb2200b0cab41c660ac9d79",
    "compose.py":"900b314cc3eeb6bf43f0f8a649458be801799453e0df6bca5d17b09df9fcceb0",
    "arena.py":"33f3d0c214dd1c64e95da2e5637d13c829d4ffefcf8d384d09fc83f88539be61",
    "verify_fusion.py":"0c716cab91c11780d85d92252b4062e20db0e6dc0756a563d9bf3e3ec779a3b7",
}
PINS = {
    0:("06fd03825708cd79576453094be40257405f62cfde5db16a741db08ace5c7cc1",
       "685c8d8bbaa3a367157fabf22852b209c8b41ab06ab775decdc472e894ee63af"),
    1:("6024daec320a37772f8b4278f52ee153c1d0b7c117431af47d5ee07f24d4fe32",
       "8c72923d7c19fd63748b98c2683f363302bd0ed2aa471ad5531a93fd938192ab"),
    2:("b04973b8715bb21e981b80f8226f2e0927d8981d5c34ef2ad5e53eb79d631731",
       "fa6f219c151847ce321e4344684f298f6a600012fcc1246af706b6f0b5e868af"),
    3:("8fe50c4597cd3b7bc9bb0b25531cda9787401dce797b8c926da5d4e0ec3f53f9",
       "a925020e41ee80587c483be8febb9e14ba8c76b2c4aaec67f821469af2083d98"),
    4:("aff68346089d601a06eb156701ee74f9a99473040cca2f27ca320f519c21220a",
       "05cf247e5175daf38c0e61e43f4ec5edd2d5ea584b9bcc5ff8fa281fd0fd07f5"),
    82:("f67565828caeff827b90a8605fda651c08776dd3d95cd8f5cc209cef553456dc",
       "14c4493835cae9c03cdecca0ff8b86cc50b94ffc506eeaa00dead93922aa7936"),
}


def cases(t,tag,previous):
    import arithmetic
    import scalar
    if tag:
        for j,(r,(k,inc)) in enumerate(zip(previous["cases"],arithmetic.INPUTS,strict=True)):
            raw = arithmetic.source(k,inc)
            t.c.need(t.c.digest(raw) == r["source"],"fixed numerical source")
            yield str(j),raw,M,r["links"][str(tag)]
        wrong = arithmetic.source(37,3).replace(b"int.mul.wrap",b"int.notvalid")
    else:
        for r,spec in zip(previous["scalars"],scalar.CASES,strict=True):
            raw = scalar.formula(*spec)
            t.c.need(t.c.digest(raw) == r["source"],"fixed scalar")
            yield r["name"],raw,M,r["elf"]
        wrong = scalar.formula(8,97,"add").replace(b"hia_portable_",b"only_local_")
    yield "operation" if tag else "unsupported-symbol",wrong,M,None
    yield "capacity",raw,M-1,None


def check(t,program,tag,previous,linked):
    c = t.c
    records = []
    for name,src,space,digest in cases(t,tag,previous):
        initial = [src,bytes(M),bytes(space)]
        n,o,w,_,steps,peak = t.exec.reference(program,"f0",initial)
        if digest:
            c.need(n == 65536 and c.digest(o[:n]) == digest and not any(o[n:]),(tag,name,"prior result"))
        else:
            c.need(n == 0xffffffff,(tag,name,n))
        request = t.a.packet(*initial)
        expected = t.a.packet(src,o,w,n)
        path = t.tmp/"sample"
        c.pin(path,linked["linked"])
        response = c.guest(path,request)
        c.need(response == expected,"complete packet")
        records.append(dict(case=name,status=n,request=c.digest(request),response=c.digest(response),size=len(request),
                            steps=steps,peak=peak,product=digest))
    return records


def replay(root,kit,tmp):
    e = root/"experiments"
    lib = e/"hia_arm64_module_fusion"
    chain = e/"hia_arm64_elf_calls"
    module = e/"hia_arm64_link_calls"
    sys.path[:0] = list(map(str,(HERE,lib,chain,module,e/"hia_arm64_cold_start")))
    import verify as c
    for folder,table in ((lib,PREVIOUS),(chain,INPUTS)):
        for name,key in table.items():
            c.pin(folder/name,key)
    c.pin(module/"native.py","7554d06be1fa4d0d30c0ad2ed2ad58ddf4915963478af4dc52c4c1e88b4bdead")
    previous = json.loads(c.pin(chain/"results.json",FIXTURE))
    expanded = e/"hia_arm64_borrowed_fusion"
    c.pin(expanded/"verify_borrowed.py","c53f1aa5a909e4665c30c0fdcc2864141e66eb0104df96bac85b06e06d8cdd6b")
    sys.path.insert(0,str(expanded))
    import native
    import arena
    import verify_borrowed as vb
    import fuse
    import verify_fusion as vf
    t = native.Native(root,kit,tmp,())
    from hepta.hia_agent_assembly import assemble_program
    profiles = {}
    for tag in (1,2,3,4,82,0):
        source,key = PINS[tag]
        src = fuse.source(t,tag)
        c.need(c.digest(src) == source and t.b.profile(src) == "owned","approved source")
        program = assemble_program(src)
        t.exec.inspect(program)
        vf.OBJECT = key
        reference,insns = vf.oracle(c,e,program.as_dict())
        request = b"aarch64-unknown-linux-gnu\n"+src
        tool = native.DIRECT
        fixups = vb.count_fixups(program.as_dict())
        if tag:
            obj = c.guest(t.cli,request)
        else:
            c.guest(t.cli,request,75)
            compiler,control,counter = vb.assembler(c,root,tmp,arena)
            arena.room(c,program)
            c.need(fixups <= 4096 and c.guest(counter,src) == t.spec.q(fixups),"measured fixups")
            obj = c.guest(compiler,src)
            c.need(obj == c.guest(control,src),"standard fixup table")
            tool = vb.FINAL
        c.need(reference == obj and c.digest(obj) == key,"independent ELF reconstruction")
        linked = native.link(c,t.b,t.a,tmp,t.binder,src,obj,(source,key))
        results = check(t,program,tag,previous,linked)
        profiles[tag] = dict(tool=tool,fixups=fixups,source=source,source_bytes=len(src),object=key,object_bytes=len(obj),
                             core=c.digest(program.canonical_bytes),core_bytes=len(program.canonical_bytes),
                             functions=len(program.as_dict()["functions"]),instructions=insns,
                             linked=linked,runs=results)
    runs = [r for profile in profiles.values() for r in profile["runs"]]
    summary = dict(profiles=len(profiles),calls=len(runs),matched=sum(bool(row["product"]) for row in runs),
                   steps=sum(row["steps"] for row in runs),bytes=sum(row["size"] for row in runs))
    return dict(assembler=native.DIRECT,summary=summary,profiles=profiles)


if __name__ == "__main__":
    root,kit = (Path(p).resolve(strict=True) for p in sys.argv[1:])
    with TemporaryDirectory() as wd:
        result = replay(root,kit,Path(wd))
    print(json.dumps(result,sort_keys=True,indent=2))
