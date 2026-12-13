"""Generate the complete six-buffer historical comparison for c6 preparation."""
from __future__ import annotations

import argparse
from difflib import SequenceMatcher
import gzip
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import hia_current_prepare_c6_source_generation as current

ORIGINS = {
    "docs/HIA_SELFHOST_CORE_SUPPORT.json": "d7f819fc5346cf10731dcc29acad085e85259ad3",
    "hepta/hia_core_admission_sources.py": "d7f819fc5346cf10731dcc29acad085e85259ad3",
    "hepta/hia_nominal_program_native.py": "d7f819fc5346cf10731dcc29acad085e85259ad3",
    "hepta/hia_nominal_program_observation.py": "0a6cb551529abd8db9efaefd7b7e0130f6168723",
    "hepta/hia_verified_input_identity.py": "d7f819fc5346cf10731dcc29acad085e85259ad3",
    "tools/hia_selfhost_contract.py": "f0170385195000d3b29eac6442db42b1bd3df8c1",
}


def relation(before, after):
    left, right = before.splitlines(keepends=True), after.splitlines(keepends=True)
    a, b = [0], [0]
    for value in left:
        a.append(a[-1] + len(value))
    for value in right:
        b.append(b[-1] + len(value))
    edits = []
    for op, i, j, x, y in SequenceMatcher(None, left, right, autojunk=False).get_opcodes():
        if op != "equal":
            edits.append({"before_at": a[i], "after_at": b[x],
                          "before_hex": before[a[i]:a[j]].hex(),
                          "after_hex": after[b[x]:b[y]].hex()})
    return {"before": current.pin(before), "after": current.pin(after), "splices": edits}


def generate(root, predecessors):
    root, predecessors = Path(root).resolve(strict=True), Path(predecessors).resolve(strict=True)
    current.require(root == current.ROOT and not predecessors.is_relative_to(root),
                    "explicit separate predecessor input directory required")
    rows = {}
    captures = {}
    for name in current.PATHS:
        before, after = (predecessors / name).read_bytes(), (root / name).read_bytes()
        current.require(current.pin(before) == current.FROZEN[name] and before != after,
                        "complete independently pinned predecessor differs: " + name)
        row = relation(before, after)
        current.require(current.project(name, after, row, inverse=True) == before
                        and current.project(name, before, row, inverse=False) == after,
                        "complete generated source relation does not round trip")
        rows[name], captures[name] = row, (before, after)
    value = {"schema": current.HISTORY_SCHEMA,
             "scope": "COMPLETE_FROZEN_SOURCE_DATA_COMPARISON_ONLY",
             "origins": {name: {"commit": ORIGINS[name], "path": name} for name in current.PATHS},
             "relations": rows, "physical_capture_rewritten": False, "execution_qualified": False}
    raw = current.canonical(value)
    packed = gzip.compress(raw, compresslevel=9, mtime=0)
    for name, (before, after) in captures.items():
        current.require((predecessors / name).read_bytes() == before
                        and (root / name).read_bytes() == after, "source history input changed")
    return packed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--predecessors", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    packed = generate(args.root, args.predecessors)
    path = args.root / current.HISTORY
    if args.check:
        current.require(path.read_bytes() == packed, "complete c6 source history is stale")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(packed)
        path.chmod(0o644)
    print(current.products.json.dumps({"path": current.HISTORY, **current.pin(packed),
        "source_relations": len(current.PATHS), "native_execution_claimed": False}, sort_keys=True))


if __name__ == "__main__":
    main()
