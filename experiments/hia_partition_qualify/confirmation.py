"""Verify a repeat on 399323c, including the exact owner sources and original checks."""
import argparse
from pathlib import Path
import json
import runpy
import subprocess


HERE = Path(__file__).resolve().parent
REVIEW = runpy.run_path(str(HERE / "review.py"))
require, pinned, load, digest = (REVIEW[k] for k in ("require", "pinned", "load", "digest"))
COMMIT = "399323c908b81c55857b08ed94bba332d7121a73"
TREE = "97163d03d6655d5e2c5cedf0e2743370c97f1c7f"
PINS = dict(REVIEW["PREIMAGES"])
PINS["docs/HIA_SELFHOST_CORE_SUPPORT.json"] = "6a4e8c0ef0b6d3a85f8cc4c1dc0ca492744bb81cac36153b3aef51402b4fb31e"
CHECKS = {
    "tools/qualify_hia_selfhost.py": "4ecf8bc5029dc2ee6c64bb359deca1a8e3103c5a39e281427c7b04ea4879a80e",
    "tools/qualify_hia_controller_stdio.py": "5490ef878911b4cb23a152f6cc1368ca54fb434b453897a12c908099d0bd2485",
    "tools/replay_hia_selfhost_cold.py": "732e93ce69fc997e9d9cb11aed89d015045f0a2f06c1962ea1134cc9359da38b",
}


def compare(first, second):
    require(second["base"] == COMMIT and second["tree"] == TREE
            and second["sources"] == PINS and second["qualification_sources"] == CHECKS
            and second["owner_source_count"] == 62 and second["full"]["checked_source_files"] == 2101,
            "repeat coverage")
    for field in ("counts", "packed_catalog", "compared", "patch_sha256"):
        require(first[field] == second[field], "repeat " + field)
    for key in ("stock", "full"):
        for field in ("pending_schemas", "products"):
            require(first["stdio"][key][field] == second["stdio"][key][field], "repeat " + key + "/" + field)
    for field in ("generation_sha256", "modified_generation_sha256"):
        require(first["full"][field] == second["full"][field], "repeat " + field)
    require([r["checks"] for r in second["full"]["qualification"]] == [5157, 5157]
            and 0 < second["full"]["cold_elapsed_ns"] <= 180 * 10**9, "repeat fixed Core")


def confirm(work, first, cold_name):
    checkout = work / "isolated"
    git = ["git", "--no-replace-objects", "-C", checkout]
    require(subprocess.check_output([*git, "rev-parse", "HEAD", "HEAD^{tree}"],
                                    text=True).split() == [COMMIT, TREE], "repeat source")
    require(set(subprocess.check_output([*git, "diff", "--name-only", "HEAD"],
                                         text=True).splitlines()) == set(PINS), "change scope")
    for name, expected in CHECKS.items():
        pinned(checkout / name, expected)
    owners, owners_sha = load(first / "tasks-2/owners.json")
    v = REVIEW["review"](first)
    require(v["owners_sha256"] == owners_sha, "first owner receipt")
    roles = json.loads(pinned(checkout / "docs/evidence/hia-native-f94386a/roles.json", owners["roles_sha256"]))
    pinned(checkout / "experiments/hia_native_partition/records.json", owners["records_sha256"])
    inputs = {row["name"]: row["source_sha256"] for row in owners["products"]}
    for row in roles["cases"]:
        expected = inputs.pop(Path(row["path"]).stem)
        require(expected == row["source_sha256"], "owner binding")
        pinned(checkout / row["path"], expected)
    require(not inputs, "missing owners")
    attempts = []
    if cold_name != "full-cold":
        failure, failed_sha = load(work / "full-cold.json")
        require(failure["status"] == "FAIL" and failure["returncode"] == -9
                and failure["wall_elapsed_ns"] > 180 * 10**9 and failure["qualification_wall_limit_seconds"] == 180
                and failure["checks"]["owned_process_tree_cleanup_confirmed"] is True
                and failure["checks"]["origin_hashes_preserved"] is True, "first cold status")
        attempts.append(dict(status="FAIL", sha256=failed_sha, checks=failure["checks"],
                             returncode=failure["returncode"], elapsed_ns=failure["wall_elapsed_ns"]))
    result = dict(schema="hia.partition.backend-repeat.v1", base=COMMIT, tree=TREE, sources=PINS,
                  patch_sha256=REVIEW["PATCH_SHA"], qualification_sources=CHECKS,
                  owner_source_count=len(roles["cases"]), prior_cold_attempts=attempts,
                  full=REVIEW["check_chain"](work, "isolated", PINS, 2101, cold_name),
                  **REVIEW["compare_stdio"](work, owners))
    compare(v, result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--first", type=Path, required=True)
    parser.add_argument("--cold", default="full-cold", choices=("full-cold", "second"))
    args = parser.parse_args()
    print(json.dumps(confirm(args.work, args.first, args.cold), sort_keys=True, indent=2))
