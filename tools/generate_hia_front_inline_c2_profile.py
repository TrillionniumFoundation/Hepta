"""Author the explicit front-only bundle and exact nine-source authority extension."""
from hashlib import sha256
import argparse
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools import hia_front_inline_c2_profile as current


def generate(root, *, check=False):
    root = Path(root).resolve()
    current.authors()
    profiles = current.source_profiles(root)
    original_bundle = (root / current.original.BUNDLE_RECIPE).read_bytes()
    authority_path = root / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
    original_authority = current.inverse_authority(authority_path.read_bytes())
    products = {
        current.CURRENT_BUNDLE: current.compose_recipe(original_bundle),
        "docs/HIA_NATIVE_SOURCE_AUTHORITY.json": current.compose_authority(original_authority),
    }
    rows = []
    for name, raw in products.items():
        path = root / name
        if check:
            current.require(path.read_bytes() == raw, "frontend profile output differs: " + name)
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        rows.append({"path": name, "bytes": len(raw), "sha256": sha256(raw).hexdigest()})
    return {
        "schema": "hepta.hia.front-inline-c2-source-authoring.v1",
        "profile": current.PROFILE,
        "check_only": check,
        "parent_bundle": dict(zip(("bytes", "sha256"), current.pin(original_bundle))),
        "parent_authority": dict(zip(("bytes", "sha256"), current.pin(original_authority))),
        "selected_frontends": profiles,
        "products": rows,
        "prior_roots_retained": 55,
        "total_roots": 57,
        "phase_count": 60,
        "source_count": 1907,
        "whole_cold_qualified": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=current.original.ROOT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    print(json.dumps(generate(args.source, check=args.check), sort_keys=True))


if __name__ == "__main__":
    main()
