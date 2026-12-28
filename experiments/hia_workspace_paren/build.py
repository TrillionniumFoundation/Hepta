"""Check the wave binaries, compile the list variants and run differential controls."""
import argparse
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

HERE=Path(__file__).resolve().parent
WAVE=HERE.parent/"hia_workspace_wave"
PRIOR=HERE.parent/"hia_records_pairs"
A=runpy.run_path(str(WAVE/"analyze.py"))
M=A["M"]
B,F,need,pin,digest=(M[k] for k in ("B","F","need","pin","digest"))
PINS={
    "paren":("23b0122718554f9f3b49fc635cd398cd6fa5e540572acef82ab6c937d9b366a0",
             "631d50bc2d014f7daa232b1d8eb7ec56bb43f59a82b45b04b2d90d293e80838f"),
    "paired":("11fe2739202652d88903888b4436198d1044cb9ed9600e855eb3931e0dce1e7b",
              "6abb1f665b460efd08fc1f74b40645378fa98289b435fe5c178189d176df2d8d"),
    "digits":("97f9b1ac36bb7c61c363e7c9d0239b03e0bd9bfe8029bd30183c025ff4df360e",
              "75e0f8a89b860c59cde29818999a703e2fb4f736a64bcb97dbff516e44173ece"),
    "types":("77b4a0ec8222a3eeeb65c93b7abc77489fb244d7023c196f08052c39e00935e8",
             "26aa2680f45f3b586108138c62d50a665befb2a185935f1b840c052c1934eb32"),
    "listed":("fb88cad5e0ac831a87d53604b91fe913852ba0090aa5dbbcbfc340df27dff208",
              "da200e6bef25b32363ccf81e20ad90502db04bbfc8c104e5521a157743a6ba48"),
}
SEED="986086de488ee5eb15ee6c4d5b1ddb3c87eac28afcb7a71bde1a336f2cd34ae7"


def sources():
    pin(WAVE/"measure.py","6aa8752882654d1e85b4e4075a4e86200ad02002059fe02dab27cef575dca723")
    pin(WAVE/"analyze.py","1337f3a7186ac102baea435652c25fb21f1491ba55c9339881fb1c8e016b29b8")
    pin(PRIOR/"generate.py","14b15cf840a534b58e1a25a5f3dec773836ba92e1b51d648d3cdc77e1112ca86")
    pin(PRIOR/"edges.py","cddfbbc870687ab7806b0372a97c0fecca3e54c8cb04ad36d940e1242ddf8d7c")
    pin(PRIOR/"edges.json","7f4f2dabc4d65114ff9a827ae2537658f0c4cd45f70089907d320bc3419472b7")
    for name in ("paren","paired"):
        pin(PRIOR/(name+".hepta"),PINS[name][0])
    return {k:digest((HERE/k).read_bytes()) for k in ("build.py","generate.py","check.py")}


def prepare(root,bootstrap,wave,proposed,out):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"isolation")
    need(not any(out.is_relative_to(p) for p in (root,bootstrap,wave,proposed,HERE.parent)),"private output")
    os.umask(0o077)
    out.mkdir(mode=0o700)
    tools=out/"bin"
    tools.mkdir()
    code=sources()
    raw=(wave/"build.json").read_bytes()
    base=json.loads(raw)
    inventory,flow=M["validate"](base)
    comp,m,producer=B["modules"](root,flow)
    driver=bootstrap/"tight/build-0/lanes-2"
    seed=bootstrap/"seed/compiler"
    pin(driver,flow["driver"])
    pin(seed,flow["seed"])
    for k,v in base["images"].items():
        (tools/k).write_bytes(pin(wave/"bin"/k,v["sha256"]))
        (tools/k).chmod(0o500)

    def compile_program(image,key,source,expected):
        p=subprocess.run([image],cwd=out,input=source,capture_output=True,env=m["ENV"],timeout=45,check=True)
        need(not p.stderr and digest(p.stdout)==expected,"compile "+key)
        (tools/key).write_bytes(p.stdout)
        (tools/key).chmod(0o500)

    for name,(source,binary) in PINS.items():
        src=pin((PRIOR if name=="paired" else proposed)/(name+".hepta"),source)
        (out/(name+".hepta")).write_bytes(src)
        compile_program(driver,name,src,binary)
        if name=="listed":
            compile_program(seed,"listed_seed",src,SEED)
    images={p.name:m["binary_info"](p) for p in tools.iterdir()}
    need(len({v["sha256"] for v in images.values()})==len(images)==31,"unique executable identities")
    samples,actual=F["reference"](root,tools,producer,m,comp,images)
    need(actual==inventory,"real workload")
    slices=[(msg,reply) for item in samples for stage,msg,reply in item[3] if stage==1]
    need(len(slices)==71,"slice count")
    keys=["regular","direct",*PINS,"listed_seed","reader_rust","reader_cpp"]
    for key in keys:
        for msg,reply in slices:
            need(producer["command"](tools/key,images[key]["sha256"],msg)==reply,key+" slice bytes")
    print("PASS",len(keys),"readers on all real slices",flush=True)
    checks=runpy.run_path(str(HERE/"check.py"))["checks"](root,tools,need)
    pin(driver,flow["driver"])
    pin(seed,flow["seed"])
    pin(wave/"build.json",digest(raw))
    comp["validate"](root)
    need(code==sources() and all(m["binary_info"](tools/k)==v for k,v in images.items()),"drift")
    result=dict(schema="hia.workspace.listed-build.v1",code=code,base=base,images=images,
                sources=PINS,checks=checks,readers=keys)
    (out/"build.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","bootstrap","wave","proposed","out"):
        p.add_argument(name,type=Path)
    prepare(*(v.resolve() for v in vars(p.parse_args()).values()))
