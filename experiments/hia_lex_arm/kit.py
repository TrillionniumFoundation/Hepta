"""Build the self-contained lexer kit from the frozen workstation scripts."""
import argparse
from pathlib import Path
import json
import sys
import zipfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import setup_lex as env
from setup_lex import BASE,MATCH,require,digest
from images import CORE,SOURCE

OLD=BASE/"android"


def replace(raw,before,after):
    require(raw.count(before)==1,"fixture drift in "+before)
    return raw.replace(before,after)


def parts(raw):
    verified=json.loads((HERE/"results/verified.json").read_bytes())
    ref=json.loads((MATCH/"results/kit.json").read_bytes())["files"]
    require(digest(raw)==verified["objects_sha256"],"unexpected object bundle")
    out={"objects.json":raw}
    for name in ("pack.py","sources.json"):
        out[name]=(OLD/name).read_bytes()
    for name in ("cpp_table.cc","rust_table.rs","adapters.ll","counter.ld"):
        out[name]=(MATCH/name).read_bytes()
        require(digest(out[name])==ref[name],"different table source")
    for name in ("cpp_lex.cc","rust_lex.rs","runner.c","analyze.py","lex.ld"):
        out[name]=(HERE/name).read_bytes()
    require(digest(out["cpp_lex.cc"])==verified["cpp_source"] and
            digest(out["rust_lex.rs"])==verified["rust"]["source_sha256"],"different writer code")
    images=(OLD/"images.py").read_text()
    images=images.replace(CORE,env.CORE).replace(SOURCE,env.SOURCE)
    images=replace(images,'("hia_scalar","hia_neon","rust_scalar","rust_swar")',
                         '("hia_lex","hia_table","rust_lex","rust_table")')
    out["images.py"]=images.encode()
    build=(OLD/"build.py").read_text()
    build=replace(build,digest((OLD/"objects.json").read_bytes()),digest(raw))
    names=next(s for s in build.splitlines() if s.startswith("NAMES="))
    build=replace(build,names,'NAMES={"hia_lex","cpp_lex","rust_lex","hia_table","cpp_table","rust_table"}')
    cmd=next(s for s in build.splitlines() if '["clang++"' in s)
    build=replace(build,cmd,cmd.replace("controls.cc","cpp_table.cc")+"\n"+
                  cmd.replace("controls.cc","cpp_lex.cc").replace("cpp.o","writer.o"))
    build=replace(build,'"main.o","cpp.o",','"main.o","cpp.o","writer.o",')
    build=replace(build,'("controls.cc","runner.c")','("cpp_table.cc","cpp_lex.cc","runner.c")')
    build=replace(build,'("runner.c","controls.cc","rust_scalar.rs","rust_swar.rs")',
                  '("runner.c","cpp_lex.cc","rust_lex.rs","cpp_table.cc","rust_table.rs","adapters.ll","counter.ld","lex.ld")')
    out["build.py"]=build.encode()
    prior=(OLD/"README.md").read_text()
    out["README.md"]=(prior[:prior.index("The supplied Rust controls")].replace(
        "token counter acceptance package","full lexer acceptance package")+
        """This series compares complete HIA, C++ and Rust lexer calls and their
three count-only counterparts. Each range is limited to 1 MiB. Large
valid sources with a short target are retried at safe token boundaries.
Matched Rust uses optimized Rust IR and LLVM Arm vector adapters and
does not require Rust on the device. The nominal source for the writer
is the Hepta bootstrap through lex_assembly at revision
93bea8ccc50e7114404e6299920811e754cd39bd.

"""+prior[prior.index("## One authorized temporary run"):prior.index("Each process verifies")]+
        """Each process validates 199,976,460 output bytes against a separate
scanner. The runner checks malformed and short results, the borrowed
buffer ABI, 40,960 input variations, a one-MiB unbroken sequence of
punctuation and the exact original source inventory. Timing includes
retry detection, partitioning, offset correction and output writes.
Use all six rotations. The analyzer compares the three full lexers
using hia_lex as the numerator and the separate counters using hia_table
as the numerator. Ratios below one favor the corresponding HIA entry.
""").encode()
    return out


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--objects",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    files=parts(args.objects.read_bytes())
    with zipfile.ZipFile(args.output,"x") as out:
        for key,raw in sorted(files.items()):
            info=zipfile.ZipInfo("android/"+key)
            info.external_attr=0o100644<<16
            out.writestr(info,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    print(json.dumps({"bytes":args.output.stat().st_size,"sha256":digest(args.output.read_bytes()),
                      "files":{k:digest(v) for k,v in files.items()}},indent=2,sort_keys=True))


if __name__=="__main__":
    main()
