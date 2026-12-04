"""Author separately named frontend sources with authenticated inlined reads."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from tools.hia_front_inline_reads import PARENTS, pin, rendered, selected_role


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rows = []
    for role, spec in PARENTS.items():
        selected = selected_role(role)
        raw = rendered(role)
        path = ROOT / "examples/hia_bootstrap" / (selected + ".hepta")
        if args.check or not spec["calls"]:
            assert path.read_bytes() == raw, selected
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        rows.append({"original": role, "selected": selected,
                     "parent": {key: spec[key] for key in ("bytes", "sha256")},
                     "candidate": pin(raw), "inlined_calls": spec["calls"],
                     "retained_helpers": spec["targets"]})
        print("FRONTEND_INLINE_SOURCE", role, spec["calls"], json.dumps(pin(raw)), flush=True)
    path = ROOT / "examples/hia_bootstrap/seed_front_inline_reads/source_map.json"
    raw = (json.dumps({"schema": "hepta.hia.frontend-inline-reads.sources.v1",
                      "whole_cold_qualified": False, "modules": rows},
                     sort_keys=True, indent=2) + "\n").encode()
    if args.check:
        assert path.read_bytes() == raw
    else:
        path.write_bytes(raw)


if __name__ == "__main__":
    main()
