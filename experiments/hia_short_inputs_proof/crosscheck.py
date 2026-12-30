"""Optional comparison with the earlier HIA block evaluator from a trusted checkout."""
from argparse import ArgumentParser
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from verify import ROOT, SOURCE, digest, need, read
from claims import reference


def compare(root):
    evaluator = root/"experiments/hia_leaf_pairs_verify"
    for name, expected in (
        ("model.py","a975656dbdfb9e69d0268032f3a651f49a3d38fa7c102014a4d774929e33ba8d"),
        ("image.py","b87ff99153ff4b5cf73b295710f95ea8f96d8927b75da8c03b51ff9a21690f69"),
    ):
        need(digest(read(evaluator/name)) == expected, "prior evaluator identity")
    source = read(root/"experiments/hia_state_workloads/tasks.hepta")
    need(digest(source) == SOURCE, "source identity")
    sys.path.insert(0,str(evaluator))
    from model import block
    fn = source.decode("ascii").split("fn json_marks(",1)[1]
    inside, outside = block(fn,"string"),block(fn,"outside")
    for state in range(3):
        for byte in range(256):
            actual = inside({"st":state,"b":byte}) if state else outside({"value":byte})
            need(actual == reference(byte,state), "prior HIA evaluator disagrees")
    print("768 of 768 valid scalar transitions match the independent HIA arm evaluator")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=ROOT)
    compare(parser.parse_args().root.resolve())
