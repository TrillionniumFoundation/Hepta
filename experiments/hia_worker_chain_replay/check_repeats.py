"""Read three trusted cold-replay directories without executing any artifacts."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_chain import HEAD, TREE, cold, digest, require


def compare(reports):
    require(len(reports) == len({Path(p).absolute() for p, _ in reports}) == len({h for _, h in reports}) == 3,
            "three distinct pinned reports required")
    rows, manifests, nested = [], set(), set()
    for path, expected in reports:
        sources, captures, _, _, _ = cold._capture(path, expected)
        outer, inner = (cold._decode(row.raw) for row in captures[:2])
        manifests.add(cold._json_sha(sources))
        nested.add(digest(captures[1].raw))
        require(0 < outer["wall_elapsed_ns"] <= 180_000_000_000 and len(sources) == 2098
                and len(outer["checks"]) == 11 and len(inner["checks"]) == 5157
                and all(cold._read(x.path, len(x.raw)) == x for x in captures),
                "cold replay differs or changed during inspection")
        rows.append({"outer_sha256": expected, "nested_sha256": outer["nested_report_sha256"],
                     "elapsed_ns": outer["wall_elapsed_ns"], "outer_checks": len(outer["checks"]),
                     "checks": len(inner["checks"]), "phases": len(inner["qualification_scheduling"]["phases"])})
        del captures
    require(len(manifests) == 1 and len(nested) == 3, "changed source set or repeated nested report")
    return {"source_reference": HEAD, "source_tree": TREE, "source_manifest_sha256": manifests.pop(),
            "support_entries": 2098, "check_names_sha256": cold.CHECK_NAMES_SHA, "runs": rows,
            "qualification_seconds": 180, "cleanup_seconds": 3, "generated_sha256": [cold.COMPILER_SHA] * 3,
            "modified_sha256": [cold.M1_SHA, cold.M2_SHA, cold.M2_SHA]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cold", nargs=2, action="append", required=True, metavar=("PATH", "SHA256"))
    print(json.dumps(compare(parser.parse_args().cold), sort_keys=True, indent=2))
