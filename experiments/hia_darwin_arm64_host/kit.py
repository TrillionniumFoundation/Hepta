# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Local, deterministic reconstruction kit. No distribution or signing step."""
from pathlib import Path
from io import BytesIO
import json
from struct import unpack_from
import sys
import tarfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from mac_replay import pinned,check,PINS,digest

HOST="compiler join darwin".split()
CROSS="route frontend flow buffer mutable win xreg areg wreg xcheck acheck guide rollback wbuf wmut wback".split()


def create(seed,linked,report,out):
    local=json.loads(report.read_bytes())
    check(local["arch"]=="arm64" and local["same_executables"],"unverified executable identities")
    out.mkdir(mode=0o700)
    directory=out/"hia-macos-arm64"
    directory.mkdir(mode=0o700)
    files={name:pinned(seed/name,PINS[name]) for name in ("mac.self","mac.cross","linux.self","linux.cross")}
    for name in ("hia","hia-cross"):
        files[name]=pinned(linked/"3"/name,local["linked"][-1][name])
    for name in ("cross.c","driver.c","io.h","USAGE.md","frame.sh","rebuild.sh"):
        files[name]=(HERE/name).read_bytes()
    for source,folder,modules in (("mac.self","src",HOST),("mac.cross","targets",CROSS)):
        raw=files[source]
        at=8
        (directory/folder).mkdir(mode=0o700)
        for name in modules:
            n,=unpack_from("<Q",raw,at)
            files[folder+"/"+name+".hepta"]=raw[at+8:at+8+n]
            at+=8+n
        check(at==len(raw),source)
    files["SHA256SUMS"]="".join(digest(data)+"  "+name+"\n" for name,data in sorted(files.items())).encode()
    archive=out/"hia-macos-arm64.tar.xz"
    with tarfile.open(archive,"w:xz",format=tarfile.USTAR_FORMAT,preset=6) as writer:
        for name,data in sorted(files.items()):
            dest=directory/name
            dest.write_bytes(data)
            item=tarfile.TarInfo(directory.name+"/"+name)
            item.size=len(data)
            item.mode=0o500 if name in ("hia","hia-cross") else 0o400
            dest.chmod(item.mode)
            writer.addfile(item,BytesIO(data))
    print(json.dumps(dict(manifest=digest(files["SHA256SUMS"]),members=len(files),
                          archive=digest(archive.read_bytes()),bytes=archive.stat().st_size),
                     sort_keys=True,indent=2))


if __name__=="__main__":
    create(*(Path(s).resolve() for s in sys.argv[1:]))
