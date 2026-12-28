"""Replay the same differential controls after a fresh build of the three readers."""
import argparse
from pathlib import Path
import runpy


HERE=Path(__file__).resolve().parent
REP=runpy.run_path(str(HERE/"repeat.py"))
CHECK=runpy.run_path(str(HERE/"verify.py"))


def verify(native,scan,results):
    bind=REP["load"](native)["bind"]
    runner=dict(CHECK["M"],sources=REP["sources"])
    bind(CHECK["verify"],M=runner)(native=native,scan=scan,results=results)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("native","scan","results"):
        p.add_argument("--"+key,type=Path,required=True)
    verify(**vars(p.parse_args()))
