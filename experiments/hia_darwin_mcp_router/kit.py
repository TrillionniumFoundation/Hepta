# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Make a text-only offline directory or cold-build a private three-file command directory."""
from hashlib import sha256
import os
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
NATIVE = "f4f1009b4b2d4ac52a25144e3806ece5635647a2ea74bb8eb5d8d9b41ed7a9fe"
FILES = {
    "wire.stream": "d91c7374084019183a9ed4186dcbf84ac331a77bc2482b96534aebee4d14f34d",
    "bootstrap.py": "0b91166b52c70cac26f056f0f9724941af2da68e7200dedb531d974ac32cc790",
    "build.py": "c643c0629e38aa050a478d748b9e417ddbe10d0792a339ece6c9323005b5fb98",
    "seed.py": "1803f8c4f58de534baa7380369a55f3c7ed494dd5f0e8a560e8c85d9dd100ebf",
    "agent.py": "7ed6f724a5bec17ed8772b2b50201d4aaf50712f460479e6c108d88b166176c6",
    "mobile_check.py": "addc6977cc9f0679c1ec6b5851922b50c19381ddce781b2d7ccf4276e86cd23a",
}


def need(ok,what):
    if not ok:
        raise ValueError(what)


def trusted(data,name):
    need(sha256(data).hexdigest() == FILES[name],name)
    data.decode("utf-8")
    return data


def pack(kit,syntax,helper,out):
    sys.path.insert(0,str(HERE))
    import adapter
    texts = {"agent.py":adapter.source(syntax),"mobile_check.py":helper.read_bytes()}
    out.mkdir(mode=0o700)
    for name in FILES:
        raw = texts[name] if name in texts else (kit/name).read_bytes()
        (out/name).write_bytes(trusted(raw,name))
    (out/"kit.py").write_bytes((HERE/"kit.py").read_bytes())
    for path in sorted(out.iterdir()):
        print(sha256(path.read_bytes()).hexdigest()+"  "+path.name)


def install(out):
    need(platform.system() == "Darwin" and platform.machine() == "arm64","Apple Silicon")
    need({f.name for f in HERE.iterdir()} == set(FILES) | {"kit.py"},"seven files")
    for folder in (HERE,out.parent):
        need(folder.stat().st_uid == os.getuid() and (folder.stat().st_mode & 0o022) == 0,
             "private workspace")
    for name in FILES:
        f = HERE/name
        need(not f.is_symlink() and f.is_file() and f.stat().st_uid == os.getuid() and
             (f.stat().st_mode & 0o022) == 0,"file type and owner")
        trusted(f.read_bytes(),name)
    out.mkdir(mode=0o700)
    host = out/"hia-wire"
    build = subprocess.check_output([sys.executable,"-ISB",HERE/"build.py",host],timeout=720)
    need(sha256(host.read_bytes()).hexdigest() == NATIVE,"native compiler")
    subprocess.run(["/usr/bin/codesign","--verify","--strict",host],check=True,timeout=30)
    for name in ("agent.py","mobile_check.py"):
        (out/name).write_bytes(trusted((HERE/name).read_bytes(),name))
    sys.stdout.buffer.write(build)


if __name__ == "__main__":
    os.umask(0o077)
    if len(sys.argv) == 6 and sys.argv[1] == "pack":
        pack(*(Path(v).resolve() for v in sys.argv[2:]))
    elif len(sys.argv) == 3 and sys.argv[1] == "install":
        install(Path(sys.argv[2]).absolute())
    else:
        raise SystemExit("pack KIT SYNTAX MOBILE_HELPER OUTPUT | install OUTPUT")
