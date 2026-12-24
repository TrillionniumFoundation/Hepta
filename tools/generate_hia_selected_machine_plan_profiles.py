"""Generate/check only the source API profile descriptors; no compiler execution."""
from pathlib import Path
import argparse
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))
from hepta.hia_core_api import selected_machine_plan_source_profiles

DEST = ROOT / "docs/HIA_SELECTED_MACHINE_PLAN_SOURCE_PROFILES.json"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    value = selected_machine_plan_source_profiles()
    raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    if args.check:
        if DEST.read_bytes() != raw:
            raise SystemExit("selected source plan profile descriptor drift")
    else:
        DEST.write_bytes(raw)
    print(json.dumps({"mode": "checked" if args.check else "written",
                      "profiles":len(value["catalog"]["profiles"]),
                      "catalog_sha256":value["catalog_sha256"]},sort_keys=True))

if __name__ == "__main__":
    main()
