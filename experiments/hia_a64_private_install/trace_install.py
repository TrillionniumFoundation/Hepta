"""Reuse the original CLI trace gate with the private installation run_cli.py."""
import argparse
from pathlib import Path
import sys
from types import FunctionType

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"hia_a64_cli"))
import trace_cli


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("root","manifest","output"):
        p.add_argument("--"+k,type=Path,required=True)
    f=trace_cli.main
    observe=FunctionType(f.__code__,dict(f.__globals__,HERE=HERE,__file__=__file__))
    observe(p.parse_args())
