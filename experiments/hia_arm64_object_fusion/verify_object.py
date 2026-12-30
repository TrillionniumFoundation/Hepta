# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Only execute independently reproduced ARM64 tools. Products remain bytes."""
from pathlib import Path
from types import SimpleNamespace
import json
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
M = 1<<20
FIXTURE = "87db7c3f54c18c11a981bfeb73787335def675fdd696568a5bc31ee6e0f5b995"
INPUTS = {
    "scalar.py":"d24d094251cfa6657c29f2c625b05993283d1ba04b575365d91d60d6dbc9d2b7",
}
PREVIOUS = {
    "wrapper.py":"19c501ef5683ab19616e24043c8146e8a0f94db1efb2200b0cab41c660ac9d79",
    "compose.py":"900b314cc3eeb6bf43f0f8a649458be801799453e0df6bca5d17b09df9fcceb0",
    "arena.py":"33f3d0c214dd1c64e95da2e5637d13c829d4ffefcf8d384d09fc83f88539be61",
    "verify_fusion.py":"0c716cab91c11780d85d92252b4062e20db0e6dc0756a563d9bf3e3ec779a3b7",
}
RAW = "4727f54328a80e1cfaafb778f18ebcbd1e7bf3a7be98f17f818f1d0cb6efaaea"
SOURCE = "ef460a5368582500d819719516fbbcf70f4870ceea29b905e99451816637926f"
OBJECT = "fb2dadaeeb9d13f4a9adfd2de0172b210d185fb15ec16a3acf7246bdeef91727"


def prepare(root):
    e = root/"experiments"
    lib = e/"hia_arm64_module_fusion"
    comp = e/"hia_arm64_borrowed_fusion"
    frame = e/"hia_arm64_elf_fusion"
    chain = e/"hia_arm64_elf_calls"
    module = e/"hia_arm64_link_calls"
    sys.path[:0] = list(map(str,(HERE,lib,comp,frame,chain,module,e/"hia_arm64_cold_start")))
    import verify as c
    for folder,table in ((lib,PREVIOUS),(chain,INPUTS)):
        for name,key in table.items():
            c.pin(folder/name,key)
    c.pin(module/"native.py","7554d06be1fa4d0d30c0ad2ed2ad58ddf4915963478af4dc52c4c1e88b4bdead")
    c.pin(frame/"fuse.py","1f1efb17d0843b509298b988c699ec5d2ea9295d42ca4ae90908fb709ec5f81c")
    c.pin(comp/"compact.py","c62b805e94a8074dd16cb813a645ee0f4f890f507b783c2fbf9cb3f505d56834")
    import merge
    helper = SimpleNamespace(c=c,root=root)
    raw = merge.raw(helper)
    src = merge.reduce(helper,raw)
    c.need(c.digest(raw) == RAW and c.digest(src) == SOURCE,"fixed composite")
    return c,raw,src


def examples(t,results):
    import scalar
    from hepta.hia_agent_assembly import render_assembly,assemble_program
    from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
    c = t.c
    for i,((width,k,op),row) in enumerate(zip(scalar.CASES,results["scalars"],strict=True)):
        raw = scalar.formula(width,k,op)
        model = assemble_program(raw)
        want = emit_android_arm64_scalar_object(model).object_bytes
        c.need(c.digest(raw) == row["source"] and c.digest(scalar.q(len(want))+want) == row["stages"]["object"],
               "staged reference")
        yield str(i)+"-v2",raw,M,want
        yield str(i)+"-v1",render_assembly(model.as_dict()).encode(),M,want
        for n in sorted({0,1,(1<<width)-1,k-1}-{k}):
            changed = scalar.formula(width,n,op)
            extra = emit_android_arm64_scalar_object(assemble_program(changed)).object_bytes
            c.need(extra != want,"new constant")
            yield str(i)+"-k-"+str(n),changed,M,extra
        renamed = raw.replace(b"hia_portable_",b"portable_variant_")
        extra = emit_android_arm64_scalar_object(assemble_program(renamed)).object_bytes
        c.need(extra != want,"new symbol")
        yield str(i)+"-rename",renamed,M,extra
    yield "capacity",raw,M-1,None
    yield "length",b" "*65537,M,None
    yield "grammar",b"{}",M,None
    yield "operation",raw.replace(b"int.mul.wrap",b"int.notvalid"),M,None


def verify(root,kit,tmp):
    c,raw,src = prepare(root)
    import native
    import arena
    import verify_fusion as vf
    t = native.Native(root,kit,tmp,())
    e = root/"experiments"
    prior = json.loads(c.pin(e/"hia_arm64_elf_calls/results.json",FIXTURE))
    c.pin(root/"hepta/hia_android_arm64_scalar.py",
          "d6509a26e58a873d8397f67613af8fa1d6361ba7634cd46d80033c348bf9cf1b")
    c.pin(root/"hepta/hia_machine_aarch64_elf.py",
          "5de61dd4d97d902708392a7916686b7ae02548c9b688ee20f07fa79f77fae30c")
    from hepta.hia_agent_assembly import assemble_program
    before,after = assemble_program(raw),assemble_program(src)
    for program in (before,after):
        t.exec.inspect(program)
    c.need(t.b.profile(src) == "owned","fixed ABI")
    threshold = 112000
    old_nodes,new_nodes = (arena.nodes(x.as_dict()) for x in (before,after))
    c.need(new_nodes <= threshold < old_nodes and
           len(after.canonical_bytes) <= M < len(before.canonical_bytes),"capacity")
    prefix = b"aarch64-unknown-linux-gnu\n"
    import merge
    controls = []
    for index,name in enumerate(("original","shorten","reuse","fold","thread")):
        source = raw if index == 0 else merge.reduce(t,raw,index)
        model = assemble_program(source)
        t.exec.inspect(model)
        n = arena.nodes(model.as_dict())
        if source != src:
            c.need(n > threshold,"prior nodes")
            c.guest(t.cli,prefix+source,75)
        controls.append(dict(stage=name,source=c.digest(source),length=len(source),nodes=n,
                             core_bytes=len(model.canonical_bytes),status=0 if source == src else 75))
    c.need([row["status"] for row in controls] == [75,75,75,75,0],"size controls")
    vf.OBJECT = OBJECT
    reference,insns = vf.oracle(c,e,after.as_dict())
    obj = c.guest(t.cli,prefix+src)
    c.need(obj == reference and c.digest(obj) == OBJECT,"whole tool object")
    linked = native.link(c,t.b,t.a,tmp,t.binder,src,obj,(SOURCE,OBJECT))
    runs = []
    for label,s,space,want in examples(t,prior):
        inputs = [s,bytes(M),bytes(space)]
        previous = t.exec.reference(before,"f0",inputs)
        result = t.exec.reference(after,"f0",inputs)
        n,o,w,_,steps,peak = result
        c.need(previous[:3] == result[:3] and previous[5] == peak,"transformed state")
        if want is None:
            c.need(n == 0xffffffff,(label,"expected refusal",n))
        else:
            c.need(n == len(want) and o == want.ljust(M,b"\0"),(label,"expected object",n,len(want)))
        packet = t.a.packet(*inputs)
        path = tmp/"sample"
        c.pin(path,linked["linked"])
        got = c.guest(path,packet)
        c.need(got == t.a.packet(s,o,w,n),"all bytes")
        runs.append(dict(label=label,source=c.digest(s),request=c.digest(packet),status=n,
                         object=c.digest(o[:n]) if want else None,response=c.digest(got),
                         bytes=len(got),steps=steps,prior_steps=previous[4],peak=peak))
    return dict(source=SOURCE,source_bytes=len(src),prior_source=RAW,prior_bytes=len(raw),
                core_bytes=len(after.canonical_bytes),prior_core_bytes=len(before.canonical_bytes),
                prior_nodes=old_nodes,nodes=new_nodes,instructions=insns,object=OBJECT,object_bytes=len(obj),
                linked=linked,assembler=native.DIRECT,runs=runs,controls=controls,
                summary=dict(calls=len(runs),objects=sum(r["object"] is not None for r in runs),
                             steps=sum(r["steps"] for r in runs),prior_steps=sum(r["prior_steps"] for r in runs),
                             bytes=sum(r["bytes"] for r in runs)))


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--emit":
        sys.stdout.buffer.write(prepare(Path(sys.argv[2]).resolve(strict=True))[2])
    else:
        root,kit = (Path(p).resolve(strict=True) for p in sys.argv[1:])
        with TemporaryDirectory() as wd:
            report = verify(root,kit,Path(wd))
        print(json.dumps(report,sort_keys=True,indent=2))
