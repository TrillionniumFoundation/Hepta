"""Generate a new stand-alone comparison using the prior Android runner."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from shared import HERE,OLD,PLAN,digest,require
from verify_words import stream_text
from prepare import changed_source
from kit import parts as parent_parts,replace,SOURCES as PARENT_SOURCES

SOURCES=tuple(k for k in PARENT_SOURCES if k!="rust_checked.rs")+("revised.hia","stream.hia")
KEYS=("hia_stream","cpp_decimal","rust_decimal","hia_word","hia_decimal","hia_fast")


def parts(raw,parent,repo):
    verified=json.loads((HERE/"results/verified.json").read_bytes())
    require(verified["objects_sha256"]==digest(raw) and json.loads((OLD/"results/verified.json").read_bytes())["objects_sha256"]==digest(parent),"unexpected fixtures")
    out=parent_parts(parent,repo)
    pins=json.loads((OLD/"results/kit.json").read_bytes())
    require({k:digest(v) for k,v in out.items()}==pins["files"],"different parent kit")
    for key,record in json.loads(parent)["objects"].items():
        if key in ("hia_decimal","rust_decimal"):
            require(json.loads(raw)["objects"][key]==record,"different object")
    out["objects.json"]=raw
    del out["rust_checked.rs"]
    out["revised.hia"]=changed_source(repo)
    out["stream.hia"]=stream_text(repo)
    for key in ("stream","revised"):
        require(digest(out[key+".hia"])==json.loads(raw)[key+"_source_sha256"],"changed HIA source")
    for name in ("runner.c","analyze.py"):
        text=out[name].decode()
        text=text.replace("hia_decimal","hia_stream").replace("cpp_checked","hia_decimal").replace("rust_checked","hia_fast").replace("hia_stock","hia_word")
        out[name]=text.encode()
    images=out["images.py"].decode()
    images=replace(images,'("hia_decimal","hia_stock","rust_decimal","rust_checked")',
                         '("hia_decimal","hia_word","rust_decimal","hia_stream","hia_fast")')
    images=replace(images,'    binaries={}',f'''    require(digest((HERE/"revised.hia").read_bytes())==data["revised_source_sha256"],"changed revision")
    require(data["objects"]["hia_word"]["plan"]["core_sha256"]==CORE,"source drift")
    require(data["objects"]["hia_fast"]["plan"]["core_sha256"]=="{verified["plans"]["hia_fast"]["plan"]["core_sha256"]}","new core drift")
    require(digest((HERE/"stream.hia").read_bytes())==data["stream_source_sha256"],"wrong stream code")
    require(data["objects"]["hia_stream"]["plan"]["core_sha256"]=="{verified["plans"]["hia_stream"]["plan"]["core_sha256"]}","wrong stream Core")
    binaries={{}}''')
    out["images.py"]=images.encode()
    build=out["build.py"].decode()
    build=replace(build,digest(parent),digest(raw))
    build=replace(build,pins["files"]["runner.c"],digest(out["runner.c"]))
    build=replace(build,"negative_mutations=4","negative_mutations=5")
    build=replace(build,repr(PARENT_SOURCES),repr(SOURCES))
    old=next(line for line in build.splitlines() if line.startswith("NAMES="))
    build=replace(build,old,"NAMES=set("+repr(KEYS)+")")
    out["build.py"]=build.encode()
    doc=out["README.md"].decode()
    doc=doc.replace("four altered","five altered").replace("both C++ controls","the matched C++ control")
    doc=doc.replace("The supplied Rust controls use","The supplied Rust control uses")
    doc=doc.replace("Both are\nfreestanding Android Arm objects.","It is a\nfreestanding Android Arm object.")
    doc=doc.replace("hia_stock uses the original direct emitter and hia_decimal","hia_decimal")
    doc=doc.replace("Values below 1 favor hia_decimal.","""Values below 1 favor hia_stream.
hia_word preserves the original verified Core. hia_fast uses a revised
unsigned_decimal helper. hia_stream uses explicit HIA for a cursor
loop with eight-byte span pairs. All three use the same generic
register and inline plan with guarded word operations. hia_decimal
retains the earlier dedicated encoder. Matching C++ and Rust use the
same length strategy as before. All conversions have the same ABI.""")
    out["README.md"]=doc.encode()
    return out


def main():
    p=ArgumentParser()
    p.add_argument("--parent",type=Path,required=True)
    p.add_argument("--objects",type=Path,required=True)
    p.add_argument("--hepta",type=Path,default=HERE.parents[1])
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    files=parts(args.objects.read_bytes(),args.parent.read_bytes(),args.hepta)
    with zipfile.ZipFile(args.output,"x") as out:
        for key,raw in sorted(files.items()):
            info=zipfile.ZipInfo("android/"+key)
            info.external_attr=0o100644<<16
            out.writestr(info,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    print(json.dumps({"bytes":args.output.stat().st_size,"sha256":digest(args.output.read_bytes()),
                      "files":{k:digest(v) for k,v in files.items()}},indent=2,sort_keys=True))


if __name__=="__main__":
    main()
