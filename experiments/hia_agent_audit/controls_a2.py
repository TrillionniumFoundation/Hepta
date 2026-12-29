"""Preserve the earlier 74 language refusals for the A2 replay and startup profiles."""
from pathlib import Path
import json, hashlib, runpy, sys

def run(path):
    image = path.resolve(strict=True)
    identity=hashlib.sha256(image.read_bytes()).hexdigest()
    if identity not in ("986982eda17cef23296746c3d85f0b8a240de74cea97a1e77a9e7c014795270f",
                        "358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db",
                        "6395ba79d3da5bebf3975076a7ffd8f3529c21f406866534e5de2fc0c230d14b"):
        raise ValueError("image")
    cap=Path.cwd()/"examples/hia_selfhost_capacity"
    ctl=runpy.run_path(str(cap/"inputs/corpus.py"))
    legacy=runpy.run_path(str(cap/"legacy/corpus.py"))
    history=json.loads((cap/"residual/audit.json").read_bytes())
    count=ctl["controls"](legacy,cap,history,image)
    if count!=74 or hashlib.sha256(image.read_bytes()).hexdigest()!=identity:
        raise ValueError("language controls")
    print(identity,count)


if __name__=="__main__":
    run(Path(sys.argv[1]))
