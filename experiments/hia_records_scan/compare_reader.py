"""Replay the six-way producer benchmark, changing only the reader variants."""
import argparse
from hashlib import sha256
from pathlib import Path
import runpy


HERE=Path(__file__).resolve().parent
PREVIOUS=HERE.parent/"hia_records_reader"
HASHES = {
    "compare_reader.py":"eb8abde0d5995dd63b5ac70b25e121f4e6ceabf1f8d50dac069cba07f5b8f879",
    "check_reader.py":"f58b6bd708dcd6bdc79db3031805a2cfc665cdd8ab838e01fe3b654eb101aabd",
    "analyze_reader.py":"28166fc3339da981e699b278600e337cfcb6f1da1afd9469787f554c268ec689",
}


def previous(name):
    path=PREVIOUS/name
    if sha256(path.read_bytes()).hexdigest()!=HASHES[name]:
        raise ValueError("unbound previous driver")
    return runpy.run_path(str(path))


D=previous("compare_reader.py")
bind, FLOW, BUILD = (D[k] for k in ("bind","FLOW","BUILD"))
PINS={
    "both":D["PINS"]["both"],
    "octets":("c27cb8cc944ee9f59284417eac53f4f155dc4781cc33d4caf6f1955900dd0f16",
              "b40fbe3ee3cb9883b27779c92a4d91c529f235dbb2758b9b612091be0fe905ae"),
    "tokens":("02bad299b9384cb194a6a065a649d30f29d396b96578046af61c3d2340cf429b",
              "9a1279cb821d5cef8a1bb22df43326a41325d4f6e786a18d93702aa3165776c5"),
    "full":("3ad78cb817bcdc3acf7cafc18ac8db5bb44ac7d7ebebfc6c59e179a9c84dcf3f",
            "8bf39ef25056601c89e2c250be6a74b7a37744fe5b1478e82fbe131ff561e5d4"),
}
ROUTES={name:("plan_fused",name,"lanes_short","writer_opt") for name in PINS}
ROUTES.update(rust=("plan_rust","full","rust","writer_opt"),cpp=("plan_cpp","full","cpp","writer_opt"))
loaded=bind(D["loaded"],ROUTES=ROUTES)
run=bind(D["run"],HERE=HERE,__file__=__file__,PINS=PINS,ROUTES=ROUTES,loaded=loaded)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("root","compare","flow","originals","driver","output"):
        p.add_argument("--"+key,type=Path,required=True)
    p.add_argument("--cpus",type=int,nargs=2,required=True)
    run(**vars(p.parse_args()))
