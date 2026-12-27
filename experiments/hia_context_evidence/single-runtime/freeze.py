"""Recreate byte-identical isolated drivers without executing them."""
import argparse, json, hashlib, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
def read_driver(name):
    info = json.loads((ROOT / "drivers.json").read_bytes())[name]
    raw = (ROOT/"limited.py").read_bytes()
    if info["base"]:
        raw = read_driver(info["base"])
    lines = raw.splitlines(keepends=True)
    for begin, end, text in reversed(info["edits"]):
        lines[begin:end] = [text.encode("ascii")]
    raw = b"".join(lines)
    if hashlib.sha256(raw).hexdigest()!=info["sha256"]:
        raise ValueError("driver bytes changed")
    return raw

if __name__=="__main__":
    parser=argparse.ArgumentParser(allow_abbrev=False,description=__doc__)
    parser.add_argument("name",choices=("original","limited","attempt","resume","cancel-old","cancel","abrupt","wide"))
    sys.stdout.buffer.write(read_driver(parser.parse_args().name))
