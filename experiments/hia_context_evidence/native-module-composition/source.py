"""Load only the hash-frozen prior assembly experiment and pinned checkout."""
import sys
from pathlib import Path
from hashlib import sha256

HERE=Path(__file__).resolve().parent
UNIFIED="1f1ab045bc7667bd21c44edddc0f5dd3c61e9abbbc4efb1c3188d96eb3fbca69"


def setup(args):
    if not sys.flags.isolated or not sys.dont_write_bytecode or not __debug__:
        raise ValueError("expected isolated Python, no bytecode, no -O")
    base=args.unified_dir.resolve(strict=True)
    raw=(base/"SHA256SUMS").read_bytes()
    if sha256(raw).hexdigest()!=UNIFIED:
        raise ValueError("unified inventory")
    for entry in raw.decode().splitlines():
        expected,name=entry.split("  ")
        file=base/name
        if file.resolve()!=file or sha256(file.read_bytes()).hexdigest()!=expected:
            raise ValueError("source dependency")
    sys.path.insert(0,str(base))
    import common
    return common.setup(args)


def cli():
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--checkout",type=Path,required=True)
    parser.add_argument("--verbose",action="store_true")
    for key,name in (("source","native-module-source"),("frame","native-module-frame"),("pair","native-link-pair"),
        ("admit","native-module-admit"),("hand","native-module-handoff"),("unified","native-module-unified")):
        parser.add_argument("--"+key+"-dir",type=Path,default=HERE.parent/name)
    return parser
