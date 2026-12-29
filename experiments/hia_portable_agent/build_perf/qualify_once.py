"""Create pinned one-shot A/B inputs using admitted HIA compilers. No sample products execute."""
import argparse
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import qualify_tape as eq
from qualify_repeat import need, wire, digest, checked, run
import qualify_repeat as kit

DRIVER = "e5cd55293a2f135ab9dcd956eb4fbc202efa2e4dfbfcfd4bdd628398753d5fb8"
PUBLIC = "39eb685dbfbf352821aa515d7c583b387a4c64317efbe383cc78fd4da62c97d6"
ITEMS = {
    "agent_binary64_format":"911f7613e47197b91ffb7afea9d7adc77602f999aa8d45fc53592f9310b2b421",
    "source_build_bootstrap":"5248baeffa2c739bfc630f56c4099d5b3c9858f7d54554e136af988a17b908fc",
}
ROLES = {"once":"full","control":"shape"}


def evidence():
    checked(HERE/"qualify_tape.py",DRIVER)
    checked(HERE/"emit_tape.py",eq.EMIT)
    checked(HERE/"qualify_repeat.py",eq.emit.QUALIFY)
    checked(HERE/"material.py",kit.MATERIAL)
    checked(HERE/"material_tape.py",eq.emit.GENERATOR)
    checked(HERE/"inspect_tape.py",eq.emit.mt.VERIFIER)
    registry=json.loads(checked(HERE/"tape-built.json",eq.BUILD))
    need(registry["base"]==kit.BACKENDS and registry["driver"]==eq.EMIT,"compiler pair")
    return registry


def items(opts, suite, folder):
    if suite=="once":
        kit.build(opts,"reader",folder)
        for name,stamp in ITEMS.items():
            src=checked(opts.root/"examples/hia_bootstrap"/(name+".hepta"),stamp)
            for version,payload in kit.spellings(folder/"reader",src).items():
                yield name+"/"+version, "ordinary", payload, 0, None
        return
    doc=json.loads(checked(HERE/"tape-bounded-qualified.json",PUBLIC))
    for path,arms in sorted(doc["cases"].items()):
        src=(opts.root/path).read_bytes()
        name=Path(path).stem
        for mode,kind in (("composite","fallback"),("elaborate","publish")):
            payload=mode.encode()+b"\n"+src
            need(digest(payload)==arms[mode]["source"],"public packet")
            yield name+"/"+mode,kind,payload,0,arms[mode]["result"]
    yield "refusal/syntax","reject",b"{",2,None
    yield "refusal/depth","reject",b'{"x":'+b'['*65+b'1'+b']'*65+b'}',3,None


def qualify(opts):
    registry=evidence()
    need(eq.pinned(opts)==registry,"pinned audit compilers")
    suites={}
    with TemporaryDirectory(prefix="fixtures-",dir=opts.work) as tmp:
        for suite,role in ROLES.items():
            labels={}
            outputs={}
            for name,kind,raw,status,pin in items(opts,suite,Path(tmp)):
                standard=run(kit.regular(opts)[role],raw)
                need(standard[0]==status and (pin is None or pin==digest(standard[1])),"reference "+name)
                need(run(opts.work/role,raw)==standard,"candidate differs "+name)
                strict=run(opts.work/(role+".audit"),raw)
                need(strict==((2,b"") if kind=="fallback" else standard),"strict path "+name)
                if kind=="ordinary":
                    key=name.partition("/")[0]
                    need(outputs.setdefault(key,standard)==standard,"three equivalent spellings")
                need(name not in labels,"unique case")
                labels[name]=dict(kind=kind,input=digest(raw),bytes=len(raw),status=status,
                                  output=digest(standard[1]),output_bytes=len(standard[1]),strict=strict[0])
                print(suite,name,len(raw),status,file=sys.stderr,flush=True)
            need(len(labels)==(6 if suite=="once" else 12),"fixture count")
            suites[suite]=labels
    return dict(schema="hepta.hia.agent-node-table.ab.inputs.v1",suites=suites,roles=ROLES,
                build=eq.BUILD,public=PUBLIC,driver=digest(Path(__file__).read_bytes()))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    kit.configure(parser)
    parser.add_argument("--replay",type=Path)
    opts=parser.parse_args()
    result=wire(qualify(opts))+b"\n"
    if opts.replay:
        need(result==opts.replay.read_bytes(),"qualification replay")
    sys.stdout.buffer.write(result)


if __name__=="__main__":
    main()
