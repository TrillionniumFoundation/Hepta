"""Check the Android C runner locally with separately generated x86 test entries.

This test only exercises the command and stream protocol. It records no device timing.
"""
from pathlib import Path
import argparse
import json
import subprocess
import sys
import tempfile
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/"hia_read_leaf_length")]
from model import plan,trial,run,require
from common import tree
from kit import files, digest


def exercise(tmp,rustc,objects):
    src=tmp/"android"
    src.mkdir()
    parts=files(objects)
    pins=json.loads((HERE/"results/kit.json").read_bytes())["files"]
    require({k:digest(raw) for k,raw in parts.items()}==pins,"different kit")
    for key,raw in parts.items():
        (src/key).write_bytes(raw)
    sys.path.insert(0,str(src))
    import pack
    from analyze import summarize
    from build import fixtures
    require(len(fixtures())==4,"missing fixtures")
    tree(tmp,core_only=True)
    import overlap
    from hepta import hia_read_leaf_machine as leaf
    p,conf=plan(True)
    for name,obj in (("hia_neon",overlap.emit(p,plan=conf,mode="entry_sum")),
                     ("hia_table",leaf.emit_read_leaf_machine(p,plan=conf,foreign_buffer_exports=(("context_tokens",run.LIMIT),)))):
        (tmp/"raw.o").write_bytes(obj.object_bytes)
        run.command("objcopy","--redefine-sym","context_tokens="+name,"raw.o",name+".o",cwd=tmp)
    for key in ("rust_table","rust_swar"):
        run.command(rustc,"--edition=2021","--crate-type=lib","--emit=obj","-C","opt-level=3","-C","panic=abort",
                    src/(key+".rs"),"-o",key+".o",cwd=tmp)
    run.command("g++","-std=c++17","-O3","-Wall","-Wextra","-Werror","-c",src/"controls.cc","-o","cpp.o",cwd=tmp)
    run.command("g++","-std=c++17","-O3","-Wall","-Wextra","-Werror","-c",src/"cpp_table.cc","-o","table.o",cwd=tmp)
    run.command("gcc","-O3","-std=c11","-Wall","-Wextra","-Werror","-no-pie","-Wl,-z,noexecstack",
                src/"runner.c","hia_neon.o","hia_table.o","rust_table.o","rust_swar.o","cpp.o","table.o","-o","host",cwd=tmp)
    _,stream=pack.materialize(HERE.parents[1],verify=False)
    record=json.loads(run.command("./host","auto","0",cwd=tmp,data=stream))
    report=summarize([record])
    require(report["numerator"]=="hia_table" and not report["complete_rotation_cycles"],"bad cycle status")
    wrong=bytearray(stream)
    wrong[-1]^=1
    for data in (wrong,stream[:-1],stream+b"X"):
        s=subprocess.run(["./host","auto","0"],cwd=tmp,input=data,capture_output=True)
        require(s.returncode==2 and not s.stdout,"accepted wrong stream")
    record["records"][-1][-1]+=1
    try:
        summarize([record])
    except ValueError:
        pass
    else:
        raise ValueError("accepted wrong sum")
    return {"target":"x86_64-unknown-linux-gnu","device_run":False,"cases":record["edge_cases"],
            "guards":record["guards"],"files":record["files"],"bytes":record["bytes"],"tokens":record["tokens"],
            "input_sha256":report["input_sha256"],"negative_streams":3,"bad_observations":1}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--rustc",type=Path,required=True)
    p.add_argument("--objects",type=Path,required=True)
    args=p.parse_args()
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        print(json.dumps(exercise(Path(tmp),args.rustc.resolve(),args.objects.read_bytes()),sort_keys=True,indent=2))
