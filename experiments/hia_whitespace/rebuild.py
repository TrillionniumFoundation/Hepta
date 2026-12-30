# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Verify native whitespace behavior and restore both previous self-build images."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from render import generate, require

BUILD = "51b3746e8c3ba0072a588dbd6006fba4cec9c1dea5c537434305187be877903e"
AUTHOR = "553f627448198906c6d8a797aff57bed926f6566de240ff94ca41ce4bed42af9"
SOURCE = "2a8d8d53f01d90d3e6f567f0260ba78e2192f94c69c5eb2d85560fd44968431d"
RAW = "1fe3824c354bf74fa4681893635da7d0f9cffb74beddbd4e5579002f35ff3e9d"
NORMAL = "fefca9a62194ccbc831700a4ebc210a7647a3df95c2a2a7ab48b93a9c9d55169"
IMAGE = "e4ff3f3972a052a4e970d83ae7d7e51a434264fa495b41531f80c828bcc5b1c9"


def prior(path):
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "use python -IB")
    for name, pin in (("build", BUILD), ("author", AUTHOR)):
        p = path / (name+".py")
        require(not p.is_symlink() and sha256(p.read_bytes()).hexdigest() == pin, "unexpected " + name)
    sys.path.insert(0, str(path))
    import build
    return build


if __name__ == "__main__":
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--lines", required=True, type=Path)
    bootstrap, _ = parser.parse_known_args()
    v = prior(bootstrap.lines.resolve(strict=True))
    args = v.options(advanced=True)
    require(args.lines not in args.work.parents and args.previous not in args.work.parents, "separate scratch")
    v.build(args, HERE/"normalize.flat.hepta", generate, (SOURCE, RAW, NORMAL, IMAGE), "hia-self-whitespace",
            b"\n\thia-asm.v1\tm\r\n \t\nx\ty\nend", b" hia-asm.v1 m\nx y\nend\n")
