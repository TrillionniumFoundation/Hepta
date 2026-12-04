"""Author only the explicit combined bundle and complete source authority."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import hia_front_word_c2_profile as current


def products(root=ROOT):
    root = Path(root)
    current.authors()
    current.front.source_profiles(root)
    current.reference.source_profiles(root)
    return {current.CURRENT_BUNDLE: current.compose_recipe((root / current.front.CURRENT_BUNDLE).read_bytes()),
            "docs/HIA_NATIVE_SOURCE_AUTHORITY.json": current.compose_authority(
                (root / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for name, raw in products().items():
        path = ROOT / name
        if args.check:
            current.require(path.read_bytes() == raw, "combined source product differs: " + name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            current.require(path.read_bytes() == raw, "combined source product readback differs: " + name)
        print(name, len(raw), sha256(raw).hexdigest(), flush=True)


if __name__ == "__main__":
    main()
