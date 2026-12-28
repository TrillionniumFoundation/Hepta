"""Compare two shared parser definitions compiled independently for HIA, Rust and C++."""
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
TYPES="5734ee3b0aeccb95af991d0496917bb7f61a4a10fa627996658e8370fe3f96c5"
RESULTS={
    "functions": 81,
    "generated": {
        "matched.cpp": "eb3d5eb0c6721288c455e878075e6e3fdb93313605fbcf11a4d202ee6d8c37b2",
        "matched.rs": "bc2281d76e63d0d05ca5c1bbb603f1e00febe745ecedca1858af3973f867a411",
        "types.hepta": "76011b1b5fab7a014737f68f567c5d137f40f056af154b78e5308cb6d205561d"
    },
    "scalar_source": "475dcfacbc48f472d925294212192a7b6df257ba6922b6d9e69ea4667dad4ec1"
}
NEW={"types":TYPES,"matched_rust":"2c1b218377f36e74ff5d0ed7a5c0ea15a9e7699163c43a34a9d67c608da2907d","matched_cpp":"7937ea36a72a8f46ef60faff5e2f0562040c9c9d15ab53304658336e29f3eda1"}
ROUTES={
    "hia_scan":("plan_fused","full","lanes_short","writer_opt"),
    "rust_scan":("plan_rust","reader_rust","rust","writer_rust"),
    "cpp_scan":("plan_cpp","reader_cpp","cpp","writer_cpp"),
    "hia":("plan_fused","types","lanes_short","writer_opt"),
    "rust":("plan_rust","matched_rust","rust","writer_rust"),
    "cpp":("plan_cpp","matched_cpp","cpp","writer_cpp"),
}


def sources():
    return {name:sha256((HERE/name).read_bytes()).hexdigest() for name in ("generate.py","measure.py")}


def load(native):
    if sha256((native/"measure.py").read_bytes()).hexdigest()!=RUNNER:
        raise ValueError("producer")
    n=runpy.run_path(str(native/"measure.py"))
    n["instance"]=n["bind"](n["instance"],ROUTES=ROUTES)
    return n


def run(native,baseline,**options):
    n=load(native)
    need,pin,digest=(n[k] for k in ("need","pin","digest"))
    recorded=json.loads(pin(baseline/"native.json",NATIVE))
    need(n["sources"]()==recorded["code"],"previous source")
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
        p=subprocess.run([sys.executable,"-I","-B",HERE/"generate.py","--root",root,"--native",native,
                          "--previous",previous,"--scan",scan,"--output",output],
                         cwd=output,timeout=60,check=True,capture_output=True)
        need(not p.stderr and json.loads(p.stdout)==RESULTS,"scalar program")
        generated=RESULTS["generated"]
        for path,value in generated.items():
            pin(output/path,value)
        program=(output/"types.hepta").read_bytes()
        r=subprocess.run([driver],input=program,cwd=output,env=m["ENV"],capture_output=True,timeout=60,check=True)
        need(not r.stderr and digest(r.stdout)==TYPES,"HIA image")
        (tools/"types").write_bytes(r.stdout)
        (tools/"types").chmod(0o500)
        for language,cc,ext in (("cpp","g++","cpp"),("rust","rustc","rs")):
            version=subprocess.check_output([cc,"--version"],text=True).splitlines()[0]
            need(version==meta["versions"][language] and m["FLAGS"]==meta["flags"],"native tools")
            target=tools/("matched_"+language)
            subprocess.run([cc,*m["FLAGS"][language],"matched."+ext,"-o",target],cwd=output,timeout=120,check=True)
            target.chmod(0o500)
        images={p.name:m["binary_info"](p) for p in tools.iterdir()}
        need(all(images[k]==v for k,v in recorded["images"].items()),"changed executable")
        need(all(images[k]["sha256"]==v and images[k]["static_exec"] for k,v in NEW.items()),"reader images")
        need(len(set(row["sha256"] for row in images.values()))==len(images),"duplicate")
        return tools,images,generated

    measure=n["bind"](n["run"],ROUTES=ROUTES,build=build,instance=n["instance"],sources=sources)
    measure(**options)
    result=json.loads((output/"native.json").read_bytes())
    need(result["inventory"]==recorded["inventory"] and result["controls"]==recorded["controls"],"native baseline")
    result.update(schema="hia.workspace.matched.v1",baseline=NATIVE,runner=RUNNER,
                  scalar_source=RESULTS["scalar_source"],functions=RESULTS["functions"])
    with (output/"matched.json").open("x") as fp:
        fp.write(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n")
    pin(baseline/"native.json",NATIVE)
    print(digest((output/"matched.json").read_bytes()),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("root","compare","flow","originals","previous","scan","driver","output","native","baseline"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--cpus",type=int,nargs=2,required=True)
    run(**vars(p.parse_args()))
