"""Join two clean source censuses. Re-verify each composite at both boundaries."""
from hashlib import sha256
from pathlib import Path
import argparse
import json
import subprocess
import sys

RETAINED = Path(__file__).resolve().parent / "evidence"


def read(path):
    return json.loads(path.read_bytes())


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def merge(primary, borrowed):
    census, extra = read(primary), read(borrowed)
    require(extra["source"] == census["source"]
            and extra["input_sha256"] == sha256(primary.read_bytes()).hexdigest(), "mismatched observations")
    by_path = {r["path"]: r for r in census["rows"]}
    require(census["tracked"] == len(by_path) == census["admitted"] == 391, "unexpected admission")
    for supplement in extra["rows"]:
        row = by_path[supplement["path"]]
        for key in ("x64", "a64"):
            if isinstance(supplement.get(key), str):
                require(isinstance(row[key], list) and "entrypoint" in row[key][1], "invalid substitution")
                row[key] = supplement[key]
    return census["source"], by_path


def run(root, evidence):
    start, old = merge(evidence / "sources-main.json", evidence / "borrowed.json")
    end, new = merge(evidence / "sources-word.json", evidence / "borrowed2.json")
    require(set(old) == set(new) and all(old[p]["blob"] == new[p]["blob"]
            and old[p]["core"] == new[p]["core"] for p in old), "source or Core changed")
    require(subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"]).decode().strip() == end
            and not subprocess.check_output(["git", "-C", root, "status", "--porcelain"]), "wrong checkout")
    sys.path.insert(0, str(root))
    from hepta.hia_program import verify_program
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
    supplementary = []
    for name, row in new.items():
        if isinstance(row["a64"], str):
            continue
        require(row["format"].startswith("hepta.hia.composite."), "unexpected residual input")
        program = verify_program((root / name).read_bytes())
        require(program.structured_bytes is not None and program.sha256 == row["core"], "missing source")
        primitive = verify_program(program.canonical_bytes)
        require(primitive.structured_bytes is None and primitive.sha256 == program.sha256, "wrong primitive")
        image = emit_program_aarch64_direct(primitive)
        require(sha256(image.object_bytes).hexdigest() == image.sha256
                and image.core_sha256 == program.sha256, "object mismatch")
        supplementary.append({"path": name, "structured_input": program.input_sha256,
                              "elaborated_primitive": program.sha256, "a64": image.sha256,
                              "primitive_exports": list(image.exports)})
    target_counts = {}
    for k in ("x64", "a64", "mac", "android"):
        a, b = [{name: r[k] for name, r in data.items() if isinstance(r[k], str)} for data in (old, new)]
        require(all(b.get(name) == digest for name, digest in a.items()), "old object drift")
        target_counts[k] = {"existing_byte_identical": len(a), "current": len(b), "new": len(b) - len(a)}
    require(len(supplementary) == 5 and target_counts["a64"]["current"] == 386, "unexpected coverage")
    return {"before": start, "after": end, "tracked_inputs": len(old),
            "targets_with_explicit_borrowed_abi": target_counts,
            "separately_elaborated": supplementary, "execution_observed": False,
            "composite_abi_directly_supported_on_a64": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--evidence", type=Path, default=RETAINED)
    args = parser.parse_args()
    print(json.dumps(run(args.source.resolve(), args.evidence), indent=2, sort_keys=True))
