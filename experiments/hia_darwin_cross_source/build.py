# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Cold-build this fixed compiler, then its six-target companion and agent commands."""
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from layout import digest,frame,need,split
from session import checked,install,EXPECTED

SELF = "e6406e83629a6302402968ba1edead77ff4345d7636876112c85bb6ac723e30b"
CROSS = "8811ab5bf0c85d50a481885db7f6229defdf44612040db0bb3386b06049f75d8"
MAKER = "a62b38fa56f4e3515c58b39cabae8d0dd14fdb1733117549135dfba25aa1fd73"
SIX = "0b38dc1964a26861a437e8f0cc9992bf8285ce41d9722ef0c356217abb05c177"
SIGNED = "0d9651d25dd708e83332258259d49f26db650a33fa2145ed160863efb86535fb"
SINGLE = b"arm64-apple-macos13.cli\n"
COMMANDS = {
    "frontend": ("hia-frontend", "c7ec21721e1c24c3c23a6402ef164a0c5282a80d50fafc023894db34f4a007fe"),
    "mobile-reg": ("mobile-reg", "876f4bcb410b601d93878fc4e21d14a43b09a39dbc2793a6f40d1b4f25daaaef"),
    "wcheck": ("hia-check", "e80e6b5fcd467c70eb6d17cec8fc2427e5264ba225f274a316f6243eeadf5d10"),
}


def sign(path, ident, raw, unsigned, signed):
    need(digest(raw) == unsigned, ("unsigned",ident))
    with path.open("xb") as fd:
        fd.write(raw)
    path.chmod(0o700)
    subprocess.run(["/usr/bin/codesign","--sign","-","--identifier","foundation.hepta."+ident,path],
                   check=True,timeout=30)
    subprocess.run(["/usr/bin/codesign","--verify","--strict",path],check=True,timeout=30)
    actual = checked(path,signed)
    need(actual[16384:len(raw)] == raw[16384:],"intact executable payload")
    return actual


def invoke(exe, data, status=0):
    result = subprocess.run([exe],input=data,capture_output=True,timeout=90)
    need(result.returncode == status and not result.stderr and bool(result.stdout) == (status == 0),
         (exe.name,digest(data),result.returncode))
    return result.stdout


def cold(root, data):
    checked(root/"bootstrap.py","0b91166b52c70cac26f056f0f9724941af2da68e7200dedb531d974ac32cc790")
    sys.path.insert(0,str(root))
    import bootstrap
    # The new first module follows the 313-word bootstrap wrapper.
    bootstrap.FIRST = 0x4000 + 4*313
    image,_ = bootstrap.assemble(bootstrap.load(root),data)
    need(digest(image) == MAKER,"initial compiler")
    return image


def pack_sources(src):
    raw = (src/"cross.stream").read_bytes()
    packet = frame(re.split(rb"(?<=\n)(?=hia-asm\.v1 )",raw))
    need(digest(packet) == CROSS,"six-target sources")
    return packet


def build(src, out):
    need(platform.system() == "Darwin" and platform.machine() == "arm64","Apple Silicon")
    stream = checked(src/"maker.stream",SELF)
    compiler = cold(src,stream)
    bundle = pack_sources(src)
    out.mkdir(mode=0o700)
    # Materialize each generation in a new file and run it in its own process.
    exe = out/"hia-maker"
    with TemporaryDirectory(dir=out) as tmp:
        cross = None
        signed0 = None
        for i in range(4):
            old = Path(tmp)/("g"+str(i)) if i < 3 else exe
            made = sign(old,"hia-maker",compiler,MAKER,SIGNED)
            if i == 0:
                signed0 = made
                cross = invoke(old,bundle)
            else:
                need(made == signed0,"signature and payload")
                need(invoke(old,bundle) == cross,"six-target executable")
            need(invoke(old,stream) == compiler,"full compiler")
    sign(out/"hia-cross","hia-cross",cross,SIX,EXPECTED["hia-cross"])
    parts = {"frontend":split(stream)[6],
             "mobile-reg":checked(src/"mobile.inc","a484941d2c099c50a2859aa8654babefdb288e623c0bdb3bcd891dd7a4647b7b"),
             "wcheck":checked(src/"check.inc","2a301ba35abacf3e4c1405357e55a882c53197ef16cbf6e2af6d1b8b82f37ae3")}
    for name,(ident,key) in COMMANDS.items():
        sign(out/name,ident,invoke(exe,SINGLE+parts[name]),key,EXPECTED[name])
    install(out,src,src)
    listing = invoke(out/"hia-cross",b"targets")
    need(json.loads(listing)["host"] == "arm64-apple-macos13","host")
    return dict(files={p.name:dict(bytes=p.stat().st_size,sha256=digest(p.read_bytes()))
                       for p in sorted(out.iterdir())}, self_bytes=len(stream), cross_bytes=len(bundle),
                unsigned={"hia-maker":MAKER,"hia-cross":SIX},
                self_rebuilds=4, cross_builds=4, self_stream=SELF, cross_stream=CROSS,
                inventory=digest(listing))


if __name__ == "__main__":
    os.umask(0o077)
    print(json.dumps(build(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]).absolute()),
                     sort_keys=True,indent=2))
