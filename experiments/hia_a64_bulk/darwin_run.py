"""A private native Mac replay. Requires the Xcode command-line tools without a project or signing account."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import hashlib
import json
import lzma
import os
from pathlib import Path
import platform
import re
from struct import unpack_from
import subprocess
import sys
import tempfile
HERE = Path(__file__).resolve().parent
PIN = "bf73a3247857c56523b50a14db3d6857746858868ab7eb4707672cf60be5bfdf"


def need(x,msg):
    if not x:
        raise ValueError(msg)


def pin(data):
    return hashlib.sha256(data).hexdigest()


def canonical(doc):
    return (json.dumps(doc,separators=(",",":"),sort_keys=True)+"\n").encode()


def parse(data):
    need(pin(data)==PIN,"complete bundle")
    pos = 0

    def part():
        nonlocal pos
        n = unpack_from("<I",data,pos)[0]
        pos += n+4
        return data[pos-n:pos]

    info = json.loads(part())
    products = {k:part() for k in (8,12,13,14)}
    for k,raw in products.items():
        need(dict(size=len(raw),sha256=pin(raw))==info["roles"][str(k)],"original body")
    unit = part()
    frames = {k:part() for k in info["labels"]}
    need(pos==len(data) and len(unit)==65536,"packet extent")
    return info,products,unit,frames


def build(folder,info,products,doc):
    asm = [".text"]
    header = ['static const char catalog[]="'+info["catalog"]+'";']
    table = ["static const struct {owner *fn;size_t size;} owners[]={"]
    for k,data in products.items():
        fn = "h"+str(k)
        (folder/(fn+".bin")).write_bytes(data)
        asm.extend([".p2align 2",".globl _"+fn,"_"+fn+":",'.incbin "'+fn+'.bin"'])
        header.append("extern owner "+fn+";")
        table.append("    {"+fn+","+str(len(data))+"},")
    (folder/"owners.S").write_text("\n".join(asm)+"\n")
    (folder/"owners.h").write_text("\n".join(header+table+["};"])+"\n")
    (folder/"main.c").write_bytes((HERE/"darwin.c").read_bytes())

    def cmd(*args):
        env = dict(PATH="/usr/bin:/bin",LANG="C",TMPDIR=str(folder),
                   DEVELOPER_DIR="/Library/Developer/CommandLineTools",CLANG_MODULE_CACHE_PATH=str(folder/"cache"))
        return subprocess.run(args,env=env,cwd=folder,check=True,timeout=60,stdout=subprocess.PIPE).stdout

    doc["compiler"] = cmd("clang","--version").splitlines()[0].decode()
    cmd("clang","-arch","arm64","-c","owners.S","-o","owners.o")
    disassembly = cmd("otool","-tv","owners.o")
    need(all(("_h"+str(k)+":").encode() in disassembly for k in products),"object symbols")
    need(not re.search(rb"\b[wx]18\b",disassembly),"reserved platform register")
    cmd("clang","-arch","arm64","-std=c11","-O2","-Wall","-Wextra","-Werror","main.c","owners.o","-o","service")
    exe = folder/"service"
    raw = exe.read_bytes()
    need(unpack_from("<2I",raw)==(0xfeedfacf,0x100000c),"native Mach-O arm64")
    doc.update(service_sha256=pin(raw),object_sha256=pin((folder/"owners.o").read_bytes()),
               service_bytes=len(raw),disassembly_sha256=pin(disassembly))
    return exe


def exercise(folder,blob,doc):
    info,products,unit,frames = parse(blob)
    exe = build(folder,info,products,doc)
    text = b"".join(products.values())
    store = folder/"store"
    store.mkdir(mode=0o700)
    for actor in ("a","b"):
        (store/actor).mkdir(mode=0o700)
    (store/"publication.lock").touch(mode=0o400)
    for key,count in (("scan",64),("tiny",2),("tail",16),("over",1024),("full",1024)):
        path = store/info["files"][key]
        with path.open("xb") as f:
            for i in range(count):
                if key in ("tiny","tail") and i==count-1:
                    f.write(unit[:-1]+(b"\xff" if key=="tiny" else b"z"))
                else:
                    f.write(unit)
            if key=="over":
                f.write(b"Y")
        path.chmod(0o400)

    def launch(label):
        intent = "stop" if label=="stop" else "run"
        src = frames[label]
        p = subprocess.run([exe,intent],input=src,capture_output=True,timeout=600,env={"PATH":"","LANG":"C"},
                           cwd=store/info["actors"][label])
        raw = p.stdout
        need(p.returncode==0 and not p.stderr and raw.startswith(text) and raw.endswith(text),
             "native "+label+" rc="+str(p.returncode)+" "+p.stderr[:128].decode())
        fields = unpack_from("<20Q",raw,len(text))
        payload = raw[len(text)+160:-len(text)]
        need(len(payload)==fields[0] and fields[1]>0,"complete response")
        print(label,fields,flush=True)
        return dict(name=label,input_sha256=pin(src),fields=fields,payload_sha256=pin(payload),stream_sha256=pin(raw))

    def checkpoint(rows):
        need(pin(exe.read_bytes())==doc["service_sha256"],"service changed")
        entries = {}
        for path in sorted(store.iterdir()):
            if path.name in ("a","b"):
                need(not path.is_symlink() and not list(path.iterdir()),"empty actor")
                continue
            st = path.lstat()
            need(st.st_mode==0o100400 and st.st_nlink==1 and st.st_uid==os.getuid(),"physical file")
            entries[path.name] = pin(path.read_bytes())
        rows[-1]["assets_sha256"] = pin("".join(k+v for k,v in entries.items()).encode())

    rows = doc["sessions"] = []
    for label in frames:
        if label=="left":
            with ThreadPoolExecutor(2) as pool:
                rows.extend(pool.map(launch,("left","right")))
        elif label=="right":
            continue
        else:
            rows.append(launch(label))
        checkpoint(rows)
    doc.update(roles=info["roles"],text_bytes=len(text),text_sha256=pin(text))


def run(source,output):
    need(not output.exists() and sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         platform.system()=="Darwin" and platform.machine()=="arm64","native isolated replay")
    os.umask(0o077)
    decoder = lzma.LZMADecompressor(memlimit=1<<27)
    blob = decoder.decompress(source.read_bytes(),max_length=2<<20)
    need(decoder.eof and not decoder.unused_data,"bounded packet")
    chip = subprocess.check_output(["/usr/sbin/sysctl","-n","machdep.cpu.brand_string"]).decode().strip()
    doc = dict(schema="hepta.hia.darwin-bulk.v1",cpu=chip,release=platform.release(),bundle=PIN,
               c_sha256=pin((HERE/"darwin.c").read_bytes()),driver=pin(Path(__file__).read_bytes()))
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        exercise(Path(tmp),blob,doc)
    need(not Path(tmp).exists(),"private directory removed")
    doc["clean"] = True
    raw = canonical(doc)
    with output.open("xb") as f:
        f.write(raw)
    print("Mac",len(raw),pin(raw),flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    run(args.source.resolve(strict=True),args.output.absolute())
