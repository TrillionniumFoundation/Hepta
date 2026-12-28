"""Create the six-way Android kit without modifying the original scripts or fixtures."""
from pathlib import Path
import argparse
from hashlib import sha256
import json
import zipfile

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/"hia_read_arm/android"


def require(ok,detail):
    if not ok:
        raise ValueError(detail)


def digest(raw):
    return sha256(raw).hexdigest()


def replace_once(raw,src,dst):
    require(raw.count(src)==1,"fixture drift: "+src)
    return raw.replace(src,dst)


def files(objects):
    ref=json.loads((HERE/"results/controls.json").read_bytes())
    require(ref["objects_sha256"]==digest(objects),"unexpected new objects")
    out={"objects.json":objects}
    for name in ("controls.cc","pack.py","sources.json","rust_swar.rs"):
        out[name]=(OLD/name).read_bytes()
    for name in ("cpp_table.cc","rust_table.rs","adapters.ll","counter.ld"):
        out[name]=(HERE/name).read_bytes()
    require(ref["cpp_source_sha256"]==digest(out["cpp_table.cc"]),"changed C++ table control")
    for name,key in (("rust_table.rs","source"),("adapters.ll","adapter"),("counter.ld","script")):
        require(ref["profile"][key+"_sha256"]==digest(out[name]),"changed Rust table control")
    for name in ("build.py","analyze.py","images.py","runner.c"):
        raw=(OLD/name).read_text()
        raw=raw.replace("hia_scalar","hia_table").replace("rust_scalar","rust_table").replace("cpp_scalar","cpp_table")
        if name=="runner.c":
            raw=replace_once(raw,"extern counter hia_neon,", "extern counter cpp_scalar;\nextern counter hia_neon,")
            raw=replace_once(raw,"want=impl[SLOTS-1](", "want=cpp_scalar(")
            raw=replace_once(raw,"i<SLOTS-1;","i<SLOTS;")
        elif name=="build.py":
            raw=replace_once(raw,digest((OLD/"objects.json").read_bytes()),digest(objects))
            step=next(s for s in raw.splitlines() if '["clang++"' in s)
            raw=replace_once(raw,step,step+"\n"+step.replace("controls.cc","cpp_table.cc").replace("cpp.o","table.o"))
            raw=replace_once(raw,'"main.o","cpp.o",','"main.o","cpp.o","table.o",')
            raw=replace_once(raw,'("controls.cc","runner.c")','("controls.cc","cpp_table.cc","runner.c")')
            raw=replace_once(raw,'("runner.c","controls.cc","rust_table.rs","rust_swar.rs")',
                     '("runner.c","controls.cc","cpp_table.cc","rust_table.rs","rust_swar.rs","adapters.ll","counter.ld")')
        elif name=="analyze.py":
            require(raw.count('b["hia_neon"]')==2,"changed paired baseline")
            raw=raw.replace('b["hia_neon"]','b["hia_table"]')
            raw=replace_once(raw,'return {"cpu":records','return {"numerator":"hia_table","cpu":records')
        out[name]=raw.encode()
    original=(OLD/"README.md").read_text()
    out["README.md"]=(original[:original.index("The supplied Rust controls")] +
        """The measured entries are hia_neon, hia_table, rust_swar, rust_table,
cpp_neon and cpp_table. An additional untimed cpp_scalar checks suffixes.
The three table controls use the same byte classes, 16-byte overlap and
prefix count. The Rust table control links always-inlined LLVM vector
adapters with Rust 1.95 IR and compiles that module at O3 for AArch64.
The Rust frontend uses x86-64 vector storage types. See the experiment
documentation for details and limitations.

""" + original[original.index("## One authorized temporary run"):].replace("direct HIA NEON","direct HIA table")).encode()
    return out


def kit(objects,dest):
    parts=files(objects)
    with zipfile.ZipFile(dest,"x") as out:
        for key,raw in sorted(parts.items()):
            entry=zipfile.ZipInfo("android/"+key)
            entry.external_attr=0o100644<<16
            out.writestr(entry,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    return {"bytes":dest.stat().st_size,"sha256":digest(dest.read_bytes()),"files":{k:digest(v) for k,v in parts.items()}}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--objects",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    print(json.dumps(kit(args.objects.read_bytes(),args.output),indent=2,sort_keys=True))
