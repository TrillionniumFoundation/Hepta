"""Create a small reproducible off-device build kit without source corpus payloads."""
import argparse
import hashlib
from pathlib import Path
import zipfile

HERE=Path(__file__).resolve().parent
FILES=("README.md","analyze.py","build.py","controls.cc","images.py","objects.json","pack.py",
       "runner.c","rust_scalar.rs","rust_swar.rs","sources.json")


def bundle(path):
    with zipfile.ZipFile(path,"x") as out:
        for name in FILES:
            info=zipfile.ZipInfo("android/"+name)
            info.external_attr=0o100644<<16
            out.writestr(info,(HERE/"android"/name).read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    print(hashlib.sha256(path.read_bytes()).hexdigest(),path.stat().st_size)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,required=True)
    bundle(p.parse_args().output)
