"""Recreate all observed device bytes and rerun the original encoder entries without ADB."""
import os
from pathlib import Path
import platform
import sys
import tempfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from check_darwin import read,validate
from darwin_linux import compare,reconstruct,make,canonical,need,pin,old,transfer,blocks,NAME


def run(root,compiler):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         platform.system()=="Linux" and platform.machine()=="x86_64","isolated x86-64 Linux")
    os.umask(0o077)
    data=read()
    validate(data)
    sys.path.insert(0,str(root))
    from plan import r
    before=r.inputs(root)
    s,meta=make(root)
    need(canonical(meta)==canonical(data["phone/schedule.json"]),"identical program and case matrix")
    streams,products=reconstruct(s,data["phone/results.json"])
    linux=data["linux/linux.json"]
    need(streams==linux["streams"],"same streams")
    with tempfile.TemporaryDirectory() as tmp:
        work=Path(tmp)
        result,text=compare(root,s,compiler,work,products)
        old.render(old.calls(s,text),linux["pairs"])
        old.render(blocks(s,text[NAME]),linux["darwin"])
        packet=transfer(root,canonical(data["phone/results.json"]),meta,products)
        need([len(packet),pin(packet)]==linux["transfer"],"same verified Mac packet")
        need(all(v==linux[k] for k,v in result.items() if k not in ("pairs","darwin","compiler","images","shell")) and
             all(result["images"][k]==linux["images"][k] for k in result["images"] if not k.startswith("native-"))
             and result["pairs"]["bytes"]==linux["pairs"]["bytes"] and
             [row[0] for row in result["pairs"]["samples"]]==[row[0] for row in linux["pairs"]["samples"]],
             "same queue decisions, calls and images")
    need(not work.exists() and r.inputs(root)==before,"cleanup and unchanged inputs")
    print("reconstructed",streams,"and compared",len(products),"products, 11 Mach-O files and 868 results")


if __name__=="__main__":
    run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
