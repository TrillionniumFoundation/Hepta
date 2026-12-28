"""Repeat cold and controller qualification on the clean records comparison snapshot."""
import argparse
from collections import Counter
import json
from pathlib import Path
import runpy
import subprocess


HERE = Path(__file__).resolve().parent
Q = runpy.run_path(str(HERE / "qualification.py"))
R, require, digest, load = (Q[k] for k in ("R", "require", "digest", "load"))
BASE = "d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9"
TREE = "0d12ea4ccf46c7c3034001ca0c506814333580db"
CHANGES = Q["CHANGES"].copy()
CHANGES["docs/HIA_SELFHOST_CORE_SUPPORT.json"] = "2b046377ed8cd4289d91d043e3fbd4d66eeb65562558b7987c75b94c7f1db599"


def cold(root):
    checkout = root / "isolated"
    git = ["git", "--no-replace-objects", "-C", checkout]
    require(subprocess.check_output([*git, "rev-parse", "HEAD", "HEAD^{tree}"],
                                    text=True).split() == [BASE, TREE], "snapshot")
    require(set(subprocess.check_output([*git, "diff", "--name-only", "HEAD"],
                                         text=True).splitlines()) == set(CHANGES), "change scope")
    c, cold_sha = load(root / "cold.json")
    q, nested_sha = load(root / "cold.cold/qualification.json")
    require(c["status"] == "COLD_SELFHOST_REPLAY_PASS" and c["returncode"] == 0
            and c["qualification_wall_limit_seconds"] == 180 and 0 < c["wall_elapsed_ns"] <= 180 * 10**9
            and len(c["checks"]) == 11 and all(v is True for v in c["checks"].values()), "cold replay")
    manifest = c["source_manifest"]
    require(len(manifest) == 2110 and q["source_manifest"] == manifest
            and all(manifest[k] == v for k, v in CHANGES.items()), "manifest")
    for path, pin in manifest.items():
        require(digest((checkout / path).read_bytes()) == pin, "source drift")
    require(nested_sha == c["nested_report_sha256"] and q["checkout"]["kind"] == "source_export"
            and q["status"] == "SELF_HOSTED_FIXED_CORE_PASS" and len(q["checks"]) == 5157
            and all(v is True for v in q["checks"].values()), "fixed Core")
    labels = [x + "-" + k for x in ("original", "modified") for k in Q["CONTROLS"]]
    require(all(q["checks"][k] is True for k in labels), "focused controls")
    for k, field in (("generations", "generation_sha256"), ("modified_generations", "modified_generation_sha256")):
        require(c[field] == [r["produced_sha256"] for r in q[k]] and all(r["source_unchanged"] is True
                and not r["forbidden_compiler_modules_loaded"] for r in q[k]), "compiler chain")
    return dict(cold_sha256=cold_sha, nested_sha256=nested_sha, elapsed_ns=c["wall_elapsed_ns"],
                cold_checks=len(c["checks"]), checks=len(q["checks"]), selected=labels, sources=len(manifest),
                generations=c["generation_sha256"], modified_generations=c["modified_generation_sha256"],
                flat_bytes=q["generations"][-1]["produced_bytes"])


def check(first, repeat):
    require(repeat["base"] == BASE and repeat["tree"] == TREE and repeat["changes"] == CHANGES
            and repeat["patch"] == R["PATCH"] and repeat["verifier"] == digest(Path(__file__).read_bytes()),
            "new source")
    a = first["cold"]
    b = repeat["cold"]
    require(b["sources"] == 2110 and b["checks"] == 5157 and b["cold_checks"] == 11
            and 0 < b["elapsed_ns"] <= 180 * 10**9 and b["generations"] == [R["FLAT"]] * 3, "repeat coverage")
    for field in ("selected", "generations", "modified_generations", "flat_bytes"):
        require(a[field] == b[field], "changed qualification " + field)
    for field in ("counts", "compared"):
        require(first[field] == repeat[field], "different cases")
    for role in ("stock", "candidate"):
        for field in ("products", "tests", "pending"):
            require(first[role][field] == repeat[role][field], "different controller product")


def audit(root, first):
    require(digest((HERE / "borrow.patch").read_bytes()) == R["PATCH"], "patch")
    primary, _ = load(first)
    result = dict(schema="hia.records.borrow-repeat.v1", base=BASE, tree=TREE, patch=R["PATCH"],
                  changes=CHANGES, cold=cold(root), verifier=digest(Path(__file__).read_bytes()))
    left = root / "stdio-stock"
    right = root / "stdio"
    a, result["stock"] = Q["controller"](left, Q["STOCK"])
    b, result["candidate"] = Q["controller"](right, R["FLAT"])
    require(a == b and len({r["case"] for r in a}) == 681, "controller records")
    result["counts"] = Counter(row["role"] for row in a)
    result["compared"] = {}
    for kind in ("input", "output"):
        inventory = [sorted(str(p.relative_to(d / "cases")) for p in (d / "cases").rglob("*." + kind + ".bin"))
                     for d in (left, right)]
        require(inventory[0] == inventory[1] and len(inventory[0]) == 1206, "controller inventory")
        rows = []
        for path in inventory[0]:
            data = (left / "cases" / path).read_bytes()
            require(data == (right / "cases" / path).read_bytes(), "controller bytes")
            rows.append((path, digest(data)))
        result["compared"][kind] = dict(pairs=len(rows), inventory_sha256=digest(json.dumps(rows).encode()))
    check(primary, result)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--first", type=Path, required=True)
    print(json.dumps(audit(**vars(p.parse_args())), sort_keys=True, indent=2))
