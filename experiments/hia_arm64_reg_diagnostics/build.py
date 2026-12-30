# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Build hia-explain from HIA with the target host's existing standalone assembler."""
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
LINUX = "d9910c9651e9fa8dd3950f1a81790197b3e5cebf15e3b3aeaa622209482bbc43"
MACOS = "754d7e6355d99f4dd856945fcf291b3a27b32502c1f58709de45f5f1637aff04"

SOURCE = "dcd4a849029f4a3509236616ada82078b09f4e152d8e24d4348062f7c9e0e9fd"
MAKER = "0d9651d25dd708e83332258259d49f26db650a33fa2145ed160863efb86535fb"
TARGET = "a0de27a420b22129e82b3173cb26b638accceccff41e05e11518bb82563cb67e"
UNSIGNED = "a698e0c875524660ac1e06122475074c118ea1d1a3f829a177642d0de3369c96"


def need(ok):
    if not ok:
        raise ValueError("checker build differs")


def read(path,key):
    data = path.read_bytes()
    need(not path.is_symlink() and sha256(data).hexdigest()==key)
    return data


def differential(src, raw):
    e = HERE.parent
    sys.path[:0] = [str(e/p) for p in ("hia_arm64_cold_start","hia_arm64_toolkit","hia_arm64_direct_cli",
                                        "hia_darwin_command_bind","hia_darwin_targets_cold")]
    import verify as cold
    import forge, assemble, model, bootstrap
    _,parts = forge.load(e.parent)
    body = cold.seed.encode(cold.seed.parse(src))
    need(assemble.place(cold,parts[7],body)==raw)
    predicted = model.model(model.layout(e/"hia_darwin_targets_cold"),bootstrap.safe_host_code(body))
    need(sha256(predicted).hexdigest()==UNSIGNED)


def build(assembler,out):
    mac = sys.platform=="darwin"
    src = read(HERE/"diagnose.hepta.inc",SOURCE)
    read(assembler,MAKER if mac else TARGET)
    if mac:
        subprocess.run(["/usr/bin/codesign","--verify","--strict",assembler],check=True)
    cmd = [assembler] if mac else ["/usr/bin/qemu-aarch64",assembler]
    wire = (b"arm64-apple-macos13.cli\n" if mac else b"cli\n")+src
    p = subprocess.run(cmd,input=wire,capture_output=True,check=True,timeout=30)
    need(not p.stderr and sha256(p.stdout).hexdigest()==(UNSIGNED if mac else LINUX))
    if not mac:
        differential(src,p.stdout)
    out.mkdir(mode=0o700)
    path = out/"hia-explain"
    with path.open("xb") as f:
        f.write(p.stdout)
    path.chmod(0o500)
    if mac:
        subprocess.run(["/usr/bin/codesign","--sign","-","--identifier","foundation.hepta.hia-explain",path],check=True)
        subprocess.run(["/usr/bin/codesign","--verify","--strict",path],check=True)
    print(sha256(read(path,MACOS if mac else LINUX)).hexdigest())


if __name__=="__main__":
    build(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]).absolute())
