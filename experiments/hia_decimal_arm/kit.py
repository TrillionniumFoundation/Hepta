"""Reconstitute a portable NDK package with pinned HIA and Rust objects."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys
import zipfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import manifest as env
from manifest import require,digest
from images import CORE,SOURCE

OLD=env.BASE/"android"
SOURCES=("runner.c","controls.cc","rust_decimal.rs","rust_checked.rs","rust_common.rs","decimal_batch.hia")


def replace(raw,before,after):
    require(raw.count(before)==1,"fixture drift in "+before)
    return raw.replace(before,after)


def parts(raw,repo):
    verified=json.loads((HERE/"results/verified.json").read_bytes())
    require(digest(raw)==verified["objects_sha256"],"unexpected object bundle")
    out={"objects.json":raw,"decimal_batch.hia":env.source_text(repo)}
    for name in ("pack.py","sources.json"):
        out[name]=(OLD/name).read_bytes()
    for name in (*SOURCES[:-1],"analyze.py"):
        out[name]=(HERE/name).read_bytes()
    require(digest(out["controls.cc"])==verified["cpp_source"],"different C++ source")
    images=(OLD/"images.py").read_text()
    images=images.replace(CORE,env.CORE).replace(SOURCE,env.SOURCE)
    images=replace(images,'("hia_scalar","hia_neon","rust_scalar","rust_swar")',
                         '("hia_decimal","hia_stock","rust_decimal","rust_checked")')
    images=replace(images,'    binaries={}',
                   '    require(digest((HERE/"decimal_batch.hia").read_bytes())==SOURCE,"unexpected source")\n    binaries={}')
    images=replace(images,'        if key.startswith("rust"):','''        if key.startswith("rust"):
            require(digest((HERE/"rust_common.rs").read_bytes())==record["rust"]["common_sha256"],"wrong common code")''')
    out["images.py"]=images.encode()
    build=(OLD/"build.py").read_text()
    build=replace(build,digest((OLD/"objects.json").read_bytes()),digest(raw))
    names=next(s for s in build.splitlines() if s.startswith("NAMES="))
    build=replace(build,names,'NAMES={"hia_decimal","cpp_decimal","rust_decimal","hia_stock","cpp_checked","rust_checked"}')
    build=replace(build,'("runner.c","controls.cc","rust_scalar.rs","rust_swar.rs")',repr(SOURCES))
    build=replace(build,"    return load()",f'''    require(digest((HERE/"controls.cc").read_bytes())=="{digest(out["controls.cc"])}","C++ source")
    require(digest((HERE/"runner.c").read_bytes())=="{digest(out["runner.c"])}","harness source")
    return load()''')
    out["build.py"]=build.encode()
    prior=(OLD/"README.md").read_text()
    out["README.md"]=(prior[:prior.index("The supplied Rust controls")].replace(
        "token counter acceptance package","decimal acceptance package")+
        """The supplied Rust controls use portable scalar source optimized by
Rust 1.95.0 for a generic little-endian x86-64 front end and lowered
by that toolchain's LLVM 22.1 AArch64 code generator. Both are
freestanding Android Arm objects. This comparison does not include a
native Rust Android front end. The original HIA helpers come from
93bea8ccc50e7114404e6299920811e754cd39bd, surrounded by a new batch
entry. hia_stock uses the original direct emitter and hia_decimal
uses a closed, opt-in, length-specialized emitter for that exact Core.

"""+prior[prior.index("## One authorized temporary run"):prior.index("Each process verifies")].replace(
        "six counters","six conversion routines")+
        """Each process independently extracts 389,270 unsigned digit spans.
Timing includes 411 complete conversion calls, three loan checks per
call and 4,671,240 output bytes. Loading and extraction are reported
separately. Each row has u32 success and u64 value, little-endian.
Each entry is compared byte for byte with a 128-bit reference before
warm timing. The program tests 20 ABI and admission cases, 16,904
conversion edges and all 404 nonempty batches with short destinations.
Run six rotations. hia_time_over is the median of within-process median
ratios to the named comparison. Values below 1 favor hia_decimal.
""").encode()
    return out


def main():
    p=ArgumentParser()
    p.add_argument("--objects",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--hepta",type=Path,default=HERE.parents[1])
    args=p.parse_args()
    files=parts(args.objects.read_bytes(),args.hepta)
    with zipfile.ZipFile(args.output,"x") as out:
        for key,raw in sorted(files.items()):
            info=zipfile.ZipInfo("android/"+key)
            info.external_attr=0o100644<<16
            out.writestr(info,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    print(json.dumps({"bytes":args.output.stat().st_size,"sha256":digest(args.output.read_bytes()),
                      "files":{k:digest(v) for k,v in files.items()}},indent=2,sort_keys=True))


if __name__=="__main__":
    main()
