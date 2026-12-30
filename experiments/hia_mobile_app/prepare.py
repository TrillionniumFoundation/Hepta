"""Package an offline kit build of the shared mutable loop for the demo."""
from hashlib import sha256
from pathlib import Path
import argparse
import io
import json
import subprocess
import sys
import tarfile
import tempfile

KIT = "5097662b793ccc8d4b56ade8a129d837e04fff9d71db7444f329f3bde1738bba"
TARGETS = dict(android="aarch64-linux-android", ios="arm64-apple-ios16.0", macos="arm64-apple-macos13",
               linux="aarch64-unknown-linux-gnu", host="x86_64-unknown-linux-gnu")


def need(v, why):
    if not v:
        raise ValueError(why)


def sha(data):
    return sha256(data).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--kit", required=True, type=Path)
    p.add_argument("--source", required=True, type=Path)
    p.add_argument("--packet", required=True, type=Path)
    args = p.parse_args()
    archive = args.kit.read_bytes()
    need(sha(archive)==KIT,"kit identity")
    source = args.source.read_bytes()
    with tempfile.TemporaryDirectory(prefix="hia-app-build-") as tmp:
        work = Path(tmp).resolve()
        with tarfile.open(fileobj=io.BytesIO(archive),mode="r:gz") as tar:
            tar.extractall(work,filter="data")
        kit = work/"hia-portable-kit"
        subprocess.run(["sha256sum","--quiet","--strict","--check","SHA256SUMS"],cwd=kit,check=True)
        out = work/"objects"
        subprocess.run([kit/"hia-portable","build","--profile","mutable","--all-targets","--out",out,"-"],
                       input=source,stdout=subprocess.DEVNULL,timeout=90,check=True)
        info = json.loads((out/"manifest.json").read_bytes())
        need(info["source_sha256"]==sha(source) and info["interface"]==dict(name="mix_bytes",
             params=["readbuf","mutbuf","u32","u32"],result="u32",schema="hepta.hia.program.v9"),
             "expected mix_bytes interface")
        files = {k+".o":(out/v/"mix_bytes.o").read_bytes() for k,v in TARGETS.items()}
        files["mix_bytes.h"] = (out/"include/mix_bytes.h").read_bytes()
        need(files["android.o"]==files["linux.o"], "ARM ELF object mismatch")
        record = dict(source=sha(source),kit=KIT,files={k:v.hex() for k,v in files.items()})
        data = (json.dumps(record,sort_keys=True,separators=(",",":"))+"\n").encode()
        with args.packet.open("xb") as output:
            output.write(data)
        reader = Path(__file__).resolve().parent.parent/"hia_portable_sdk_corpus"
        sys.path.insert(0,str(reader))
        import android_elf
        code = android_elf.parse(files["android.o"],["mix_bytes"])[0]["mix_bytes"]
        print(json.dumps(dict(source=record["source"],packet=sha(data),arm64=sha(code),bytes=len(data))))


if __name__=="__main__":
    main()
