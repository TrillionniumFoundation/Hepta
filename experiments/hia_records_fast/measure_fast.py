"""Replay the independent four-stage producer study with isolated HIA reader substitutions."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys


HERE=Path(__file__).resolve().parent
NATIVE="94055463dcc23ce5e78048ed491f1a2b76b60e13afa6f59a223ca9c7682415ce"
RUNNER="f249ba36f54cf62ab1a542ec63ced237c6f7e07b3dc69f88597d362f72e423de"
PINS={
    "lists":("136aecd899a9bdff5539b6aca39cac1b8dcdbab51778c4adffd3a30a43775961",
             "4535d2c9980287d137c48316b87630328c9e607c4e8c2a4b81353367cc98c948"),
    "attrs":("51de64d0bb5e67f1b5aaeb8e34d22131f8de445d2c64e8f56c2755809dab805b",
             "c461daf6109f105ac4701dd2f5a92b87be5c7bef3303c4dcd377f50044c65faa"),
    "joint":("a2423e53b04ccd301adf43848ae35768af5b0b13feef236fd922819e2833950b",
             "01bad22ecd987ccf7db6ea2d72c67f9d1b55c8b322dfb3e5b0269424c80dbeb8"),
    "early":("b1ab774cd59034fa4ed32e5b6f5c3e504c926c7864759a81a61df13402eb2a6a",
             "2d266c7913cca85c4f4bdd5484dfbaf4b4bbe9dfb71153a8e3ccff3b6219ac80"),
    "fused":("1731a76e5aa0126d73058cea2f3e123495340b86fcdd786489d959d699a84c81",
             "d28a8113f16887ad84cbb5c0592b2b0123bbdd79a6dea2c3d7ba29d3363d5334"),
}
ROUTES={k:("plan_fused",k,"lanes_short","writer_opt") for k in ("full","lists","attrs","fused")}
ROUTES.update(rust=("plan_rust","reader_rust","rust","writer_rust"),
              cpp=("plan_cpp","reader_cpp","cpp","writer_cpp"))


def sources():
    return {p:sha256((HERE/p).read_bytes()).hexdigest() for p in ("measure_fast.py","generate.py","fuse.py")}


def load(native):
    if sha256((native/"measure.py").read_bytes()).hexdigest()!=RUNNER:
        raise ValueError("different producer runner")
    runner=runpy.run_path(str(native/"measure.py"))
    runner["instance"]=runner["bind"](runner["instance"],ROUTES=ROUTES)
    return runner


def run(native,baseline,**options):
    n=load(native)
    need,pin,digest=(n[k] for k in ("need","pin","digest"))
    recorded=json.loads(pin(baseline/"native.json",NATIVE))
    need(n["sources"]()==recorded["code"],"native producer code")
    output=options["output"]
    need(not any(output.is_relative_to(p) for p in (native,baseline,HERE)),"private output")

    def build(root,previous,scan,originals,driver,output,meta,m):
        tools=output/"bin"
        tools.mkdir(mode=0o700)
        need(recorded["head"]==meta["head"] and recorded["driver"]==meta["driver"],"baseline")
        for label,row in recorded["images"].items():
            pin(baseline/"bin"/label,row["sha256"])
            shutil.copyfile(baseline/"bin"/label,tools/label)
            (tools/label).chmod(0o500)
        pin(driver,meta["driver"])
        generated={}
        for name,(source,exe) in PINS.items():
            p=subprocess.run([sys.executable,"-I","-B",HERE/"generate.py","--root",root,
                              "--previous",previous,"--scan",scan,name],capture_output=True,
                             cwd=output,timeout=60,check=True)
            need(not p.stderr and digest(p.stdout)==source,"generation "+name)
            generated[name+".hepta"]=source
            (output/(name+".hepta")).write_bytes(p.stdout)
            r=subprocess.run([driver],input=p.stdout,cwd=output,env=m["ENV"],capture_output=True,timeout=60,check=True)
            need(not r.stderr and digest(r.stdout)==exe,"build "+name)
            (tools/name).write_bytes(r.stdout)
            (tools/name).chmod(0o500)
            print("built",name,exe,flush=True)
        images={p.name:m["binary_info"](p) for p in tools.iterdir()}
        need(all(images[k]==v for k,v in recorded["images"].items()),"changed executable")
        need(len(set(row["sha256"] for row in images.values()))==len(images),"duplicate")
        return tools,images,generated

    measure=n["bind"](n["run"],ROUTES=ROUTES,build=build,instance=n["instance"],sources=sources)
    measure(**options)
    result=json.loads((output/"native.json").read_bytes())
    need(result["inventory"]==recorded["inventory"] and result["controls"]==recorded["controls"],"native baseline")
    result.update(schema="hia.workspace.fast.v1",baseline=NATIVE,runner=RUNNER)
    with (output/"fast.json").open("x") as fp:
        fp.write(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n")
    pin(baseline/"native.json",NATIVE)
    print(digest((output/"fast.json").read_bytes()),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("root","compare","flow","originals","previous","scan","driver","output","native","baseline"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--cpus",type=int,nargs=2,required=True)
    run(**vars(p.parse_args()))
