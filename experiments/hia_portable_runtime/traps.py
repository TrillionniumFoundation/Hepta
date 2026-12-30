"""Recompute only the VM traps from the same SDK fixture inputs."""
from base64 import b64decode
from collections import Counter
from pathlib import Path
import argparse
import json
import sys
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"hia_portable_sdk_corpus"))
import prepare
from prepare import need, digest, encode

PACKET = "9eb55690b3d46f62a704b3061460cfec748b53df1b649c7c1c8ebe0768cd35a1"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--packet", type=Path, required=True)
    p.add_argument("--hepta", type=Path, required=True)
    p.add_argument("--mutable", type=Path)
    args = p.parse_args()
    sys.path.insert(0, str(args.hepta.resolve()))
    from hepta.hia_agent_assembly import assemble_program
    packet = zlib.decompress(b64decode(args.packet.read_bytes()))
    need(digest(packet)==PACKET, "expected the full SDK corpus")
    rows = []
    entries = json.loads(packet)["programs"]
    for entry, (profile, src, vectors) in zip(entries, prepare.corpus(args), strict=True):
        need(entry["profile"] == profile and digest(src)==entry["sources"][0], "fixture identity")
        if profile not in ("mutable","buffer"):
            continue
        prog, api = assemble_program(src), entry["api"]
        returns = 0
        for args_in, (label, after) in vectors:
            if not isinstance(label, str):
                returns += 1
                continue
            scalars, roots, value, post = prepare.observe(prog, api, args_in)
            need((value,post) == (label,after), "VM and direct trap model disagree")
            rows.append(dict(name=api["name"], args=scalars, roots=roots,
                             post=post.hex() if post is not None else None, trap=label))
        need(len(entry["calls"]) == returns, "missing returning vector")
    need(Counter(r["trap"] for r in rows) == {"bounds":62,"overflow":4}, "trap inventory")
    print(encode(rows).decode())


if __name__ == "__main__":
    main()
