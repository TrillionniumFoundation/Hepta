"""Author separate guarded-word reference VM source profiles."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))
from tools.hia_reference_word_access import PROFILES, rendered


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for profile, spec in PROFILES.items():
        raw = rendered(profile)
        target = ROOT / spec["output"]
        if args.check:
            if target.read_bytes() != raw:
                raise SystemExit("reference word source differs: " + spec["output"])
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(raw)
        print(profile, len(raw), sha256(raw).hexdigest(), flush=True)


if __name__ == "__main__":
    main()
