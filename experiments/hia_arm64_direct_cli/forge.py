# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Bootstrap hia-target and have it build hia-bind directly, using reviewed HIA input."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
IMAGE = "a0de27a420b22129e82b3173cb26b638accceccff41e05e11518bb82563cb67e"
STREAM = "987161b8e151ac506abd54743d302546ffec75b8b40a9089968033e1fa9c9d78"
WRITER = "5e39222f285f0603b6b873301c24c629c5a3ec6af10f21a3153b9f60aceff6ea"
DELTA = "090e6dc9700589f45824ddcf521d1ff688b059a30d63e5d7c84d506901a53a9b"
MID = "5c79a4a45b7833126c150b1a2fc8d37bcd197af37a8b943ed0dc751efb20e19e"
TOOL = "a0b0a1e5963e65c1946572588e9b9da3653bb52b8e1aafffc9fd7f781045a445"
BIND = "2e964a060c968b82d50db7a10ed7a8060ecbe60cfa427cd5548994a70f3214f5"


def load(root):
    exp = root/"experiments"
    sys.path.insert(0,str(exp/"hia_arm64_platform_boot"))
    import start
    parts = start.pieces(root)
    import source
    parts[8] = source.apply(parts[8],start.pin(HERE/"writer.patch",DELTA))
    start.need(start.digest(parts[8]) == WRITER and start.digest(b"".join(parts)) == STREAM,"stream")
    return start,parts


def save(start,dest,data,stamp,mode=0o500):
    start.need(start.digest(data) == stamp,dest)
    with dest.open("xb") as out:
        out.write(data)
    start.pin(dest,stamp)
    dest.chmod(mode)
    return dest


def build(root,dest):
    start,parts = load(root)
    import verify as cold
    raw = b"".join(parts)
    bind = start.pin(root/"experiments/hia_arm64_entry_binding/bind.hepta.inc",BIND)
    with TemporaryDirectory(dir=dest.parent) as path:
        tmp = Path(path)
        # Only the first ELF needs the small independent bootstrap model.
        image,_ = start.build(parts)
        exe = save(start,tmp/"g0",image,IMAGE)
        for i in range(1,4):
            actual = cold.guest(exe,raw)
            start.need(actual == image,("self build",i))
            exe = save(start,tmp/f"g{i}",actual,IMAGE)
        tool = cold.guest(exe,b"cli\n"+bind)
        binder = save(start,tmp/"hia-bind",tool,TOOL)
        cold.guest(binder,b"",75)
        files = {"hia-target":(image,IMAGE),"hia-bind":(tool,TOOL)}
        lines = "".join(f"{k}  {n}\n" for n,(_,k) in sorted(files.items())).encode()
        dest.mkdir(mode=0o700)
        for name,(data,stamp) in files.items():
            save(start,dest/name,data,stamp)
        save(start,dest/"SHA256SUMS",lines,start.digest(lines),0o400)
        return dict(images={k:dict(sha256=s,bytes=len(b)) for k,(b,s) in files.items()},
                    manifest=start.digest(lines),source=STREAM,source_bytes=len(raw),
                    generations=[IMAGE]*4,prior_executable=False,host_binder_layout=False)


if __name__ == "__main__":
    os.umask(0o077)
    if len(sys.argv) != 3:
        raise SystemExit("forge.py HEPTA OUTPUT_DIRECTORY|--source")
    root = Path(sys.argv[1]).resolve(strict=True)
    if sys.argv[2] == "--source":
        sys.stdout.buffer.write(b"".join(load(root)[1]))
    else:
        print(json.dumps(build(root,Path(sys.argv[2]).absolute()),sort_keys=True,indent=2))
