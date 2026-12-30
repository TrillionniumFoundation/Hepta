# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Build a small local kit from the verified files, keeping the old trees unchanged."""
from io import BytesIO
from pathlib import Path
from struct import unpack_from
import json
import sys
import tarfile

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import fixed as k

CROSS="route frontend flow buffer mutable win xreg areg wreg xcheck acheck guide rollback wbuf wmut wback"


def unpack(files,key,folder,names):
    raw=files[key]
    pos=8
    for name in names.split():
        size,=unpack_from("<Q",raw,pos)
        files[folder+"/"+name+".hepta"]=raw[pos+8:pos+8+size]
        pos+=8+size
    k.check(pos==len(raw),key)


def pack(out,directory,files):
    k.check(k.digest(files["src/compiler.hepta"])==k.SOURCE,"compiler")
    files["SHA256SUMS"]="".join(k.digest(data)+"  "+name+"\n"
                                for name,data in sorted(files.items())).encode()
    out.mkdir(mode=0o700)
    root=out/directory
    archive=out/(directory+".tar.xz")
    with tarfile.open(archive,"w:xz",format=tarfile.USTAR_FORMAT,preset=6) as writer:
        for name,data in sorted(files.items()):
            f=root/name
            f.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            f.write_bytes(data)
            item=tarfile.TarInfo(directory+"/"+name)
            item.size=len(data)
            item.mode=0o500 if name in ("hia","hia-cross") else 0o400
            f.chmod(item.mode)
            writer.addfile(item,BytesIO(data))
    print(json.dumps(dict(manifest=k.digest(files["SHA256SUMS"]),members=len(files),
                          archive=k.digest(archive.read_bytes()),bytes=archive.stat().st_size),
                     sort_keys=True,indent=2))


def linux(dual,source,built,out):
    sys.path.insert(0,str(dual))
    from check_dual import command
    files={"hia":k.pinned(built/"hia",k.HIA),
           "self.bundle":k.pinned(built/"self.bundle",k.SELF),
           "cross.bundle":k.pinned(source/"cross.bundle",k.TARGETS),
           "frame.sh":k.pinned(dual/"frame.sh","48959488fd5437531638ea273cb26d156b3bab36ff5c2e1c3b4dbbba64a321c1"),
           "USAGE.md":k.pinned(dual/"USAGE.md","ce13082d05407f616dd83c2ac3933c21dcda06f838f51ea0d4dbea3f77618452")}
    files["hia-cross"]=command(built/"hia",files["cross.bundle"])
    k.check(k.digest(files["hia-cross"])==k.CROSS,"cross")
    unpack(files,"self.bundle","src","compiler join plan")
    unpack(files,"cross.bundle","targets",CROSS)
    pack(out,"hia-linux-aarch64",files)


def mac(darwin,seed,built,report,out):
    from mac import native
    parent=native(darwin)
    local=json.loads(report.read_bytes())
    k.check(local["arch"]=="arm64" and local["same_executables"],"linked executables")
    k.check(local["verified_output_sha256"]=={
        "linux.self":k.HIA,"mac.self":k.MAC_OBJ,
        "linux.cross":k.CROSS,"mac.cross":k.MAC_CROSS},"compiler outputs")
    files={"mac.self":k.pinned(built/"mac.self",k.MAC_SELF),
           "mac.cross":k.pinned(seed/"mac.cross",k.MAC_TARGETS),
           "linux.self":k.pinned(built/"linux.self",k.SELF),
           "linux.cross":k.pinned(seed/"linux.cross",k.TARGETS),
           "frame.sh":k.pinned(darwin/"frame.sh","031702756d72f1c2455508da2f2621c579dbca6396cf122da7cb568f0c7abd48"),
           "USAGE.md":k.pinned(darwin/"USAGE.md","9caf9c3272345553698343a3ddb926a594cb0373589e6277a710c67182b108ec")}
    old=parent.PINS["self.o"].encode()
    script=k.pinned(darwin/"rebuild.sh","0c24610035bbd4d1a3474d9af390497f583b046340f5d26e63605e8df54894c9")
    k.check(script.count(old)==1,"expected host check")
    files["rebuild.sh"]=script.replace(old,k.MAC_OBJ.encode())
    for name in ("driver.c","cross.c","io.h"):
        files[name]=(darwin/name).read_bytes()
    for name in ("hia","hia-cross"):
        files[name]=k.pinned(built/"linked/3"/name,local["linked"][-1][name])
    unpack(files,"mac.self","src","compiler join darwin")
    unpack(files,"mac.cross","targets",CROSS)
    pack(out,"hia-macos-arm64",files)


if __name__=="__main__":
    {"linux":linux,"mac":mac}[sys.argv[1]](*(Path(s).resolve() for s in sys.argv[2:]))
