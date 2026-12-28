"""Recompute paired statistics and correlate a supplied PIE as data only."""
from argparse import ArgumentParser
from base64 import b64decode
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from shared import HERE,OLD,env,digest,require,body
from word_package import parts,SOURCES,KEYS
from replay import ratios
from inspect_link import inspect
from decode import decode
import pack


def decode_link(image,build):
    _,_,symbols=inspect(image,build)
    old=json.loads((OLD/"results/decimal-411-1/build.json").read_bytes())["linked"]
    report={}
    for name,(addr,code) in symbols.items():
        rows=list(decode(code))
        branches=[]
        for i,row in enumerate(rows):
            if row.startswith(("b.","b ","bl ","cbz ","cbnz ","tbz ","tbnz ")):
                target=4*i+int(row.rsplit("#",1)[1])
                require(0<=target<len(code) and not target%4,"branch escapes code")
                if row.startswith("bl "):
                    branches.append(target)
            require(not row.startswith(("blr ","br ","adrp ","adr ")),"external addressing")
        if name in old:
            require(old[name]["sha256"]==digest(code),"retained symbol changed")
        else:
            meta=json.loads((HERE/"results/verified.json").read_bytes())["plans"][name]["plan"]
            require(branches==[meta["root"]] and rows[meta["trap"]//4]=="brk #0","different body")
            guards=[i for i,row in enumerate(rows) if row.startswith("ccmp ")]
            require(len(guards)==meta["guarded_sites"],"missing fused guard")
            for i in guards:
                require(rows[i-1].startswith("subs x17, ") and rows[i].endswith(", x17, #2, hs") and
                        rows[i+1].startswith("b.hi ") and rows[i+2].startswith(("ldr ","str ")),"changed guard")
                dest=(i+1)*4+int(rows[i+1].split("#")[1])
                require(meta["trap"]<dest<len(code),"fallback missing")
        report[name]={"bytes":len(code),"sha256":digest(code),"bl":branches,"same_as_parent":name in old}
    return report


def audit(tmp,root,raw,parent,repo,image):
    files=parts(raw,parent,repo)
    pins=json.loads((HERE/"results/kit.json").read_bytes())["files"]
    require({k:digest(v) for k,v in files.items()}==pins,"unexpected kit")
    for key,content in files.items():
        (tmp/key).write_bytes(content)
    def load(name):
        return json.loads((root/(name+".json")).read_bytes())
    build,inputs,summary=map(load,("build","inputs","summary"))
    require(build["abi"]=="arm64-v8a" and build["api"]==26 and build["negative_mutations"]==5 and
            build["minimum_load_alignment"]>=16384 and build["source_sha256"]==env.SOURCE and
            build["core_sha256"]==env.CORE and build["bundle_sha256"]==digest(raw),"wrong build")
    require(build["sources"]=={k:digest(files[k]) for k in SOURCES},"wrong source")
    require(inputs["revision"]==pack.REV and inputs["stream_sha256"]==pack.STREAM and inputs["bytes"]==pack.BYTE_COUNT
            and inputs["tokens"]==pack.TOKENS and inputs["files"]==411,"input changed")
    require(set(build["linked"])==set(KEYS) and len({x["offset"] for x in build["linked"].values()})==6,"link")
    for name,item in json.loads(raw)["objects"].items():
        text=body(b64decode(item["elf"],validate=True),name)
        row=build["linked"][name]
        require((digest(text),len(text))==(row["sha256"],row["bytes"]),"altered body")
    order=summary["rotations"]
    require(sorted(order)==list(range(6)),"partial rotation")
    runs=[load(f"run-{i}") for i in order]
    require([r["rotation"] for r in runs]==order,"wrong file order")
    script="""import sys,json
sys.path.insert(0,sys.argv[1])
from analyze import check,summarize,NAMES
from build import fixtures
from copy import deepcopy
fixtures()
rows=json.load(sys.stdin)
for key in ("pid","wrong_branch","crc","coverage","time","sum"):
    bad=deepcopy(rows)
    if key=="pid": bad[0]["pid"]=bad[1]["pid"]
    if key=="wrong_branch": bad[1]["records"][1][2]=bad[1]["records"][0][2]
    if key=="crc": bad[0]["rows_crc32"]="0"*8
    if key=="coverage": bad[2]["output_bytes"]-=1
    if key=="time": bad[3]["records"][2][3]=-1
    if key=="sum": bad[3]["records"][2][5]-=1
    try: summarize(bad)
    except ValueError: continue
    raise ValueError("mutation accepted: "+key)
print(json.dumps([NAMES,summarize(rows),[check(r) for r in rows]]))
"""
    commands=[sys.executable,"-I","-B","-c",script,str(tmp)]
    names,result,blocks=json.loads(subprocess.check_output(commands,input=json.dumps(runs).encode()))
    require(tuple(names)==KEYS,"different branch set")
    result["elf"]={k:build[k] for k in ("sha256","bytes","linked","minimum_load_alignment")}
    result["stdout_sha256"]=[digest((root/f"run-{i}.json").read_bytes()) for i in order]
    require(result==summary,"different reconstructed summary")
    paired={}
    for a in ("hia_word","hia_fast","hia_stream"):
        for b in names:
            if a!=b:
                paired[a+"_over_"+b]={key:ratios(blocks,a,b,j) for j,key in enumerate(("wall","thread"))}
    times={k:{name:v["ms"] for name,v in row.items()} for k,row in result["measurements"].items()}
    return dict(negative=6,paired=paired,ms=times,order=order,summary_sha256=digest((root/"summary.json").read_bytes()),
                image_sha256=build["sha256"],symbols=decode_link(image,build) if image else None)


if __name__=="__main__":
    p=ArgumentParser()
    p.add_argument("--objects",required=True,type=Path)
    p.add_argument("--parent",required=True,type=Path)
    p.add_argument("--hepta",type=Path,default=HERE.parents[1])
    p.add_argument("--root",required=True,type=Path)
    p.add_argument("--image",type=Path)
    args=p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(audit(Path(tmp),args.root,args.objects.read_bytes(),args.parent.read_bytes(),
                               args.hepta,args.image),indent=2,sort_keys=True))
