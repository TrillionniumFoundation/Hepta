"""Offline identity and coverage cross-check. Does not execute checked-in outputs."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
TARGET = "9bf9b571da7f3642bbe5860618f53d993faa0487"
PREVIOUS = "b4576f4006c0542f99476f4e4cc6983e18129fed5d7de3bb9041a335c3c251f5"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(folder):
    def require(ok, name):
        if not ok:
            raise ValueError(name)
    old = HERE.parent / "hia_nominal_entries/evidence/inventory.json"
    parent = json.loads(old.read_bytes())
    obs = json.loads((folder / "inventory.json").read_bytes())
    require(obs["commit"] == TARGET and digest(old) == obs["parent_inventory"] == PREVIOUS
            and digest(HERE / "inventory.py") == obs["driver"], "identity")
    for name, value in obs["references"].items():
        require(name == Path(name).name and digest(folder / name) == value, name)
    rows = {r["path"]: r for r in obs["rows"]}
    require(len(rows) == len(obs["rows"]) == 399 and obs["without_host_semantic_lowering"] == 399
            and obs["counts"] == Counter(r["route"] for r in rows.values()), "coverage")
    for r in parent["rows"]:
        row = rows[r["path"]]
        require(all(r[k] == row[k] for k in ("source", "artifact", "bytes")), r["path"])
    bridged = sorted(Path(path).stem for path, r in rows.items() if r["route"] == "host-nominal")
    require(not bridged and not obs["all_products_executed"] and not obs["single_universal_entry"], "scope")
    require(obs["schema"] == "hepta.audit.task-entry-replay.v1" and len(obs["entries"]) == 10, "identities")
    for k, count in (("record", 2), ("enum", 1), ("task", 2)):
        manifest = json.loads((folder / (k + ".json")).read_bytes())
        front = rows["examples/hia_bootstrap/" + k + "_import.hepta"]
        require(manifest["sources"][k + "_import"] == front["source"]
                and manifest["images"][k + "_import"] == front["w4_frontend"]
                and manifest["cold"] == obs["cold"]
                and manifest["executable"]["sha256"] == obs["entries"][k]
                and obs["counts"]["raw-" + k] == count, k)
        require(manifest["backend"] == manifest["images"]["W2"] == manifest["images"]["W3"]
                == manifest["images"]["W4"] and manifest["profile"] == k
                and manifest["base_compiler"] == obs["compiler"]
                and not manifest["runtime_python_required"] and not manifest["production_activated"], "build")
        if k == "task":
            pack = rows["examples/hia_bootstrap/task_cli_packer.hepta"]
            require(manifest["sources"]["task_cli_packer"] == pack["source"] and
                    manifest["images"]["task_cli_packer"] == pack["w4_frontend"], "packer")
    test = json.loads((folder / "widecheck.json").read_bytes())
    require((test["normal"], test["trap"]) == (455, 51)
            and len(test["rows"]) == 6 and all(rows[t["path"]]["artifact"] == t["object"]
                and rows[t["path"]]["source"] == t["source"] for t in test["rows"]), "examples")
    print("399 raw inputs, 10 native roles, 0 host semantic bridges, 506 VM comparisons")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / "evidence")
