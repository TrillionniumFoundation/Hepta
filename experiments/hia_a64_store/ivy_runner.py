"""Run only the pinned HIA service and fixture bytes on another Linux x86-64 CPU."""
import argparse
from base64 import b64encode
from hashlib import sha256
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
import zlib

BODY = "6df38c5fe2a4807b46c929ff4acef8f36bc1faf4d3eb3004ec2d53bc6a9522f3"
SERVICE = "72cb2f1dbe1b50cfb672eec05fb421a28e03e26c899e8198df383132f6d9084a"
TEXT = "1efeb76c8b3995339b9c1acfdb5b0bcfefcf4128972569b4c8029e3e7c21deef"
SIZE = 5585308


def pin(raw):
    return sha256(raw).hexdigest()


def need(ok):
    if not ok:
        raise ValueError("unexpected second CPU observation")


def checked(path):
    need(not path.is_symlink() and path.is_file() and path.stat().st_nlink==1)
    return path.read_bytes()


def snapshot(base):
    rows = []
    for sub in ("request-archive-v11","request-audit"):
        folder = base/sub
        need(not folder.is_symlink() and folder.is_dir())
        for child in sorted(folder.iterdir()):
            need(re.fullmatch("[0-9a-f]{64}[.]json",child.name))
            rows.append(child.stem+pin(checked(child)))
    files = pin("".join(rows).encode())
    parts = []
    for child in sorted(base.iterdir()):
        if child.name.startswith(("stage-","page-","blob-")):
            need(child.stat().st_mode==0o100400)
            parts.append(child.name+pin(checked(child)))
    return files,pin("".join(parts).encode())


def exercise(blob,folder):
    pos = 0
    def part():
        nonlocal pos
        size = unpack_from("<I",blob,pos)[0]
        pos += 4+size
        return blob[pos-size:pos]
    exe = folder/"service"
    raw = part()
    need(pin(raw)==SERVICE)
    with exe.open("xb") as f:
        f.write(raw)
    exe.chmod(0o500)
    store = folder/"store"
    store.mkdir(mode=0o700)
    for _ in range(6):
        name = part().decode()
        need(re.fullmatch("blob-[0-9a-f]{128}",name))
        path = store/name
        with path.open("xb") as f:
            f.write(part())
        path.chmod(0o400)
    rows = []
    for _ in range(21):
        label,src = part().decode(),part()
        need(pin(checked(exe))==SERVICE)
        p = subprocess.run([exe],cwd=store,input=src,env={"PATH":"","LANG":"C"},capture_output=True,timeout=120)
        raw = p.stdout
        need(p.returncode==0 and not p.stderr and len(raw)>2*SIZE+24 and
             pin(raw[:SIZE])==pin(raw[-SIZE:])==TEXT)
        ns,syncs,sync_ns = unpack_from("<3Q",raw,SIZE)
        body = raw[SIZE+24:-SIZE]
        receipts,assets = snapshot(store)
        row = dict(name=label,input_sha256=pin(src),elapsed_ns=ns,syncs=syncs,sync_ns=sync_ns,bytes=len(body),
                   loaded_sha256=TEXT,stream_sha256=pin(raw),result_sha256=pin(body),payload_sha256=pin(body[32768:]),
                   header=b64encode(zlib.compress(body[:32768],9)).decode(),files_sha256=receipts,assets_sha256=assets)
        rows.append(row)
        print(label,ns,syncs,flush=True)
    need(pos==len(blob) and pin(checked(exe))==SERVICE)
    return rows


def run(source,target):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         os.uname().sysname=="Linux" and os.uname().machine=="x86_64")
    os.umask(0o077)
    cpu = next(x.split(":",1)[1].strip() for x in Path("/proc/cpuinfo").read_text().splitlines()
               if x.startswith("model name"))
    packed = checked(source)
    decoder = lzma.LZMADecompressor(memlimit=1<<27)
    blob = decoder.decompress(packed,max_length=1<<24)
    need(decoder.eof and not decoder.unused_data and pin(blob)==BODY)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        sessions = exercise(blob,Path(tmp))
    need(not Path(tmp).exists())
    doc = dict(schema="hepta.hia.paged-store-second-cpu.v1",cpu=cpu,release=platform.release(),
               service_sha256=SERVICE,body=BODY,driver=pin(Path(__file__).read_bytes()),text_sha256=TEXT,
               sessions=sessions,clean=True)
    raw = (json.dumps(doc,separators=(",",":"),sort_keys=True)+"\n").encode()
    with target.open("xb") as f:
        f.write(raw)
    print(len(raw),pin(raw))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args = parser.parse_args()
    run(args.source.resolve(strict=True),args.output.absolute())
