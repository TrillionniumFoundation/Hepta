"""Compare actual products, errors and the retained JSON table on independent HIA builds."""
from __future__ import annotations
from pathlib import Path
import argparse
import json
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import emit_tape as emit
from qualify_repeat import checked, digest, need, wire, run
import qualify_repeat as kit

EMIT = "2edbbd4e29c63af88cd6ea778fe188c4875aff853621f5889ca2e91ac844f325"
BUILD = "7293120d49bd2721d05fa2323f1935559e0bcd5fe5974b7686156a0b6aea9c20"
REPEAT = "475806a98e247694db7374d0b80996c00007af7b7715a114d3ee1238364ca254"
WIDTH = "dd33e27939c9f01cdc9dc4378dbd9db9e2b61b1f81217eafc6cec20641f3b25b"
LARGE = "d29d7d42112b1594d307ea3a4453a59b859f146af4968bd7ae4ba2670ac6a000"
PUBLIC = "c45e1f1850144b8a52c8feae176ec72bdc2a69682c3a9ce452beb81df75b3e2c"
WIRES = "b1b67bdeec4b2ea5685c5c1c61932d16cdbcd120af71b22c5097c5f69d438173"


def pinned(opts):
    checked(HERE/"emit_tape.py",EMIT)
    registry=json.loads(checked(HERE/"tape-built.json",BUILD))
    need(registry["driver"]==EMIT and registry["base"]==kit.BACKENDS,"generation inputs")
    for role, path in kit.regular(opts).items():
        checked(path,kit.BACKENDS[role])
    for key in emit.LABELS:
        ref=registry["images"][key]
        raw=checked(opts.work/key,ref["image"])
        need(len(raw)==ref["image_size"] and digest(emit.source(opts,key))==ref["source"],"candidate")
    return registry


def run_three(opts, role, payload, expected, status, outputs=None):
    reference=kit.regular(opts)[role]
    baseline=run(reference, payload)
    need(baseline[0]==status, "assumed reference outcome "+role)
    if status==0:
        need(len(baseline[1])==expected["bytes"] and digest(baseline[1])==expected["sha256"], "pinned output")
    else:
        need(expected is None and not baseline[1],"refusal")
    for path in (opts.work/role, opts.work/(role+".audit")):
        need(run(path,payload)==baseline,"rendered machine image or status differs "+str(path))
    if outputs is not None:
        outputs.append(baseline[1])
    return dict(status=status,bytes=len(baseline[1]),sha256=digest(baseline[1]))


def public_queries(opts):
    """The smaller public node cap must prevent use of the development-only shortcut."""
    doc=json.loads(checked(opts.root/"examples/hia_selfhost_capacity/composite_cli/evidence.json",PUBLIC))
    manifest=checked(opts.root/"examples/hia_selfhost_capacity/multi/plans.list",WIRES)
    pins={path:(src,core,elf) for path,src,_,_,core,_,elf in
          (line.split() for line in manifest.decode("ascii").splitlines())}
    need(set(pins)==set(doc["samples"]["rows"]),"same public fixtures")
    cases={}
    for name,row in sorted(doc["samples"]["rows"].items()):
        sample=row["original"]
        source=checked(opts.root/name,sample["source_sha256"])
        src,core,elf=pins[name]
        need((src,elf)==(sample["source_sha256"],sample["product_sha256"]),"paired manifests")
        outputs={}
        for mode in ("elaborate","composite"):
            payload=mode.encode()+b"\n"+source
            baseline=run(kit.regular(opts)["shape"],payload)
            need(baseline[0]==0,"public reference "+name+" "+mode)
            need(digest(baseline[1])==(core if mode=="elaborate" else elf),"public bytes "+name+" "+mode)
            if mode=="elaborate":
                need(digest(wire(json.loads(baseline[1])))==sample["core_sha256"],"sorted Core")
            else:
                need(len(baseline[1])==sample["product_bytes"],"public length")
            need(run(opts.work/"shape",payload)==baseline,"public result changed")
            strict=run(opts.work/"shape.audit",payload)
            # Elaborate exits from pipeline.publish without entering r0.
            # Composite enters r0 under the 262144 cap and must use its fallback.
            need(strict==(baseline if mode=="elaborate" else (2,b"")),"unexpected strict branch")
            outputs[mode]=dict(source=digest(payload),result=digest(baseline[1]),
                               bytes=len(baseline[1]),audit_status=strict[0])
        cases[name]=outputs
    need(len(cases)==5,"all bounded cases")
    return dict(schema="hepta.hia.agent-node-table.bounded.v1",driver=digest(Path(__file__).read_bytes()),
                build=BUILD,suite=opts.suite,trace=emit.mt.TRACE,examples=PUBLIC,wires=WIRES,cases=cases,
                scope="Only the shape compiler implements these commands. The original and optimized "
                      "compilers must match. A separate audit image refuses the required fallback, "
                      "but must still publish identical Core for all five elaboration requests.")


def qualify(opts):
    built=pinned(opts)
    if opts.suite=="bounded":
        return public_queries(opts)
    previous=json.loads(checked(HERE/"repeat-qualified.json",REPEAT))
    small=json.loads(checked(HERE/"repeat-small-inputs.json",WIDTH))
    large=json.loads(checked(HERE/"repeat-self-inputs.json",LARGE))
    cases={}
    def one(name,raw,expected=None,status=0):
        need(name not in cases,"unique labels")
        outputs=[]
        evidence={k:run_three(opts,k,raw,None if expected is None else expected[k],status,outputs)
                  for k in ("full","shape")}
        changes=[[i,x,y] for i,(x,y) in enumerate(zip(*outputs,strict=True)) if x!=y]
        wide=bool(expected and expected["full"]!=expected["shape"])
        need([index for index,_,_ in changes]==(kit.ABI_DIFF if wide else []),"startup difference")
        cases[name] = dict(source=digest(raw),bytes=len(raw),results=evidence,
                           offset_full_shape=changes)
        print(name,len(raw),status,file=sys.stderr,flush=True)
    if opts.suite=="examples":
        with TemporaryDirectory(prefix="reader-",dir=opts.work) as tmp:
            reader=Path(tmp)/"reader"
            kit.build(opts,"reader",Path(tmp))
            for name,versions in kit.example_sets(opts,reader):
                prior=previous["examples"][name]
                for version,text in versions.items():
                    need(digest(text)==prior["inputs"][version]["sha256"],"frozen fixture")
                    one(name+"/"+version,text,prior["results"])
                if name=="agent_snapshot":
                    for key,invalid,code in kit.rejects(versions["v1"]):
                        one("invalid/"+key,invalid,status=code)
                    payload=versions["core"]
                    one("invalid/escaped_duplicate",payload[:-1]+b',"\\u0073chema":0}',status=2)
                    one("invalid/unicode",payload[:-1]+b',"x":"\\ud800"}',status=2)
                    one("invalid/extra",payload+b"{}",status=2)
                    one("escaped_schema",payload.replace(b'"schema":',b'"\\u0073chema":',1),prior["results"])
                    one("whitespace",b' \r\n'+payload+b'\t ',prior["results"])
            for name,entry in small.items():
                original=checked(opts.root/"examples/hia_bootstrap"/(name+".hepta"),entry["inputs"]["v1"]["sha256"])
                for version,raw in kit.spellings(reader,original).items():
                    need(digest(raw)==entry["inputs"][version]["sha256"],"second fixture")
                    one(name+"/"+version,raw,entry["outputs"])
    else:
        target=large["full"]
        source=checked(opts.profile/"full.hepta",target["inputs"]["v1"]["sha256"])
        one("original_full",source,target["outputs"])
        variant=emit.source(opts,"full")
        info=built["images"]["full"]
        expected=dict(bytes=info["image_size"],sha256=info["image"])
        result=run_three(opts,"full",variant,expected,0)
        cases["reuse_self"]=dict(source=digest(variant),bytes=len(variant),results={"full":result})
    counts=[v["status"] for row in cases.values() for v in row["results"].values()]
    return dict(schema="hepta.hia.agent-node-table.test.v1",driver=digest(Path(__file__).read_bytes()),
                build=BUILD,suite=opts.suite,trace=emit.mt.TRACE,cases=cases,
                success=counts.count(0),invalid=counts.count(2),limit=counts.count(3),
                scope="Unmodified, reuse and strict audit outputs must agree. Accepted cases in audit "
                      "mode require the resume path and a bytewise match to the second parser through "
                      "the reported end of the JSON node table. No generated fixture is executed.")


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    kit.configure(cli)
    cli.add_argument("--suite",required=True,choices=("examples","self","bounded"))
    cli.add_argument("--replay",type=Path)
    opts=cli.parse_args()
    raw=wire(qualify(opts))+b"\n"
    if opts.replay:
        need(raw==opts.replay.read_bytes(),"replayed evidence")
    sys.stdout.buffer.write(raw)


if __name__=="__main__":
    main()
