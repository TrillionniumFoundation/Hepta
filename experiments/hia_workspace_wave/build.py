"""Rebuild and verify grouped HIA, Rust and C++ writers and both HIA readers."""
import argparse
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

HERE=Path(__file__).resolve().parent
N=runpy.run_path(str(HERE.parent/"hia_reader_native/measure.py"))
G=runpy.run_path(str(HERE/"generate.py"))
W=runpy.run_path(str(HERE/"frames.py"))
B,M,F,pin,digest,need=(N[k] for k in ("B","M","F","pin","digest","need"))
READERS={
    "regular":("002ff61567c98aa745cd641c691a2742c23a6f4aab1e7240ebd7a44e4c664377",
               "f6e24aacdc54d5e8e493393091feac37da474da550e2115d3cc54a6723e9a022"),
    "direct":("76bc0f004340707fbad60823e081ad9109a0794384dd7be2d45c83589444cb4d",
              "0a0cf1ca15646c14ef1903add4bf3dfb84392fa46e822c2e9ca6dc2f85ab2ab7")
}
HIA="4fd178783f91f62fd6d57986a187048411e5ce6ba689adb6be1ae494d0eb4b85"
SEED="9d02a04ba90963e512cc972f7ac97e366b0e96730c44444ff825497cefdd869f"
OPT="82990d94dcc1b68ea103c6f69b04d1b5661b782a3f1d26b865a7104f27ba817f"
NATIVE={"rs":"2174484bed786e9851e5864f1adafc0dbc8dcba62bb0abe689cc8fde33d782f7",
        "cpp":"afc4cc92da7cd93f55cb9c1d28a630debd0fa3c34b98c4fd99866fbc5b1b919f"}


def sources():
    pin(HERE.parent/"hia_reader_native/measure.py","397552505c6918dafab2e5d844862299420011ea880eea1c4e1e07bc340b0ade")
    pin(HERE.parent/"hia_records_thread/regular.hepta",READERS["regular"][0])
    pin(HERE.parent/"hia_reader_direct/generate.py","42146997f78dac202319b111645a32a1c8d8dfc772c6d300be735a419e4ec790")
    return {k:digest((HERE/k).read_bytes()) for k in ("generate.py","frames.py","build.py")}


def build(root,bootstrap,current,out):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"isolation")
    need(not any(out.is_relative_to(p) for p in (root,bootstrap,current,HERE.parent)),"private output")
    os.umask(0o077)
    out.mkdir(mode=0o700)
    tools=out/"bin"
    tools.mkdir()
    previous=json.loads((current/"build.json").read_bytes())
    _inventory,flow=N["validate"](previous)
    comp,m,_producer=B["modules"](root,flow)
    code=sources()
    for key,v in previous["images"].items():
        (tools/key).write_bytes(pin(current/"bin"/key,v["sha256"]))
        (tools/key).chmod(0o500)
    driver=bootstrap/"tight/build-0/lanes-2"
    seed=bootstrap/"seed/compiler"
    pin(driver,flow["driver"])
    pin(seed,flow["seed"])

    def compile_hia(compiler,key,data,identity):
        run=subprocess.run([compiler],input=data,capture_output=True,cwd=out,env=m["ENV"],timeout=60)
        need(not run.returncode and not run.stderr and digest(run.stdout)==identity,key)
        (tools/key).write_bytes(run.stdout)
        (tools/key).chmod(0o500)

    source=G["hia"](root)
    need(digest(source)==HIA,"grouped HIA source")
    (out/"writer.hepta").write_bytes(source)
    compile_hia(seed,"wave_seed",source,SEED)
    compile_hia(driver,"wave",source,OPT)
    for key,(src,exe) in READERS.items():
        if key=="regular":
            raw=pin(HERE.parent/"hia_records_thread/regular.hepta",src)
        else:
            author=runpy.run_path(str(HERE.parent/"hia_reader_direct/generate.py"))
            raw=author["generate"](root,key)
        need(digest(raw)==src,"reader")
        compile_hia(driver,key,raw,exe)
    print("HIA ready",flush=True)
    for lang,cc,ext in (("rust","rustc","rs"),("cpp","g++","cpp")):
        path=out/("writer."+ext)
        path.write_bytes(G[lang]())
        pin(path,NATIVE[ext])
        version=subprocess.check_output([cc,"--version"],text=True).splitlines()[0]
        need(previous["cross"][lang]["compiler"]==version,"compiler changed")
        for output in (tools/("wave_"+lang),out/("repeat_"+lang)):
            subprocess.run([cc,*flow["flags"][lang],path,"-o",output],cwd=out,timeout=160,check=True)
            output.chmod(0o500)
        need((tools/("wave_"+lang)).read_bytes()==(out/("repeat_"+lang)).read_bytes(),"second build")
        pin(path,NATIVE[ext])
        print(lang,"ready",flush=True)
    images={p.name:m["binary_info"](p) for p in tools.iterdir()}
    need(len({v["sha256"] for v in images.values()})==len(images)==25,"binary set")
    checks=runpy.run_path(str(root/"experiments/hia_workspace_writer/controls.py"))
    cases=W["controls"](checks["frame"],tools)
    print("Controls",cases,flush=True)
    need(code==sources() and all(m["binary_info"](tools/k)==v for k,v in images.items()),"drift")
    result=dict(schema="hia.workspace.grouped-build.v1",previous=previous,images=images,checks=cases,code=code,
                readers=READERS,writer=HIA,native=NATIVE,twice=["rust","cpp"])
    (out/"build.json").write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("root","bootstrap","current","output"):
        p.add_argument(name,type=Path)
    args=p.parse_args()
    build(args.root.resolve(),args.bootstrap.resolve(),args.current.resolve(),args.output.resolve())
