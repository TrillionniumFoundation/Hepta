"""Offline identity and coverage cross-check. Does not execute checked-in outputs."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent
TARGET = "d8a85d26b0231fa1acf13e3e53798c2fcdf53d1f"
PREVIOUS = "95b7ca803665a1208080020f2ac631686a0c568c7d468ef5767fb0dcbf46b625"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(folder):
    def require(ok, name):
        if not ok:
            raise ValueError(name)
    old = HERE.parent / "hia_large_buffer/evidence/inventory.json"
    parent = json.loads(old.read_bytes())
    obs = json.loads((folder / "inventory.json").read_bytes())
    require(obs["commit"] == TARGET and digest(old) == obs["parent_inventory"] == PREVIOUS
            and digest(HERE / "inventory.py") == obs["driver"], "identity")
    for name, value in obs["references"].items():
        require(name == Path(name).name and digest(folder / name) == value, name)
    rows = {r["path"]: r for r in obs["rows"]}
    require(len(rows) == len(obs["rows"]) == 397 and obs["without_host_semantic_lowering"] == 395
            and obs["counts"] == Counter(r["route"] for r in rows.values()), "coverage")
    for r in parent["rows"]:
        row = rows[r["path"]]
        require(all(r[k] == row[k] for k in ("source", "artifact", "bytes")), r["path"])
    bridged = sorted(Path(path).stem for path, r in rows.items() if r["route"] == "host-nominal")
    require(bridged == ["composite_v2", "cooperative_task"], "remaining host bridge")
    for k, count in (("record", 2), ("enum", 1)):
        manifest = json.loads((folder / (k + ".json")).read_bytes())
        front = rows["examples/hia_bootstrap/" + k + "_import.hepta"]
        require(manifest["sources"][k + "_import"] == front["source"]
                and manifest["images"][k + "_import"] == front["w4_frontend"]
                and manifest["cold"] == obs["cold"]
                and manifest["executable"]["sha256"] == obs["entries"][k]
                and obs["counts"]["raw-" + k] == count, k)
    test = json.loads((folder / "widecheck.json").read_bytes())
    require((test["normal"], test["trap"]) == (455, 51)
            and len(test["rows"]) == 6 and all(rows[t["path"]]["artifact"] == t["object"]
                and rows[t["path"]]["source"] == t["source"] for t in test["rows"]), "examples")
    print("397 raw inputs, 395 without host semantic lowering, 2 explicit bridges, 506 VM comparisons")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / "evidence")
