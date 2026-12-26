"""Verify saved results without executing the compiled objects or trusting their filenames."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inventory import PIN, PREVIOUS, PARENT, ADDED, command


HERE = Path(__file__).resolve().parent


def require(ok, label):
    if not ok:
        raise ValueError(label)


def load(path):
    data = path.read_bytes()
    return json.loads(data), sha256(data).hexdigest()


def check(folder):
    prior, h = load(PREVIOUS)
    build, hb = load(folder / "manifest.json")
    check, hw = load(folder / "widecheck.json")
    run, _ = load(folder / "inventory.json")
    require(h == PARENT == run["parent_inventory"] and run["commit"] == PIN and run["manifest"] == hb,
            "chain")
    require(run["driver"] == sha256((HERE / "inventory.py").read_bytes()).hexdigest(), "driver")
    require(run["command_image"] == build["executable"]["sha256"] and build["compiler"] == prior["compiler"]
            and run["catalog"] == build["catalog_sha256"] and len(build["components"]) == 14
            and len(build["catalog"]["tools"]) == 11, "image")
    require(run["one_executable"] and run["explicit_profile"] and not run["host_semantic_lowering"]
            and not run["full_language_coverage"] and not build["production_activated"], "scope")
    bodies = sorted(build["components"].values(), key=lambda x: x["offset"])
    for before, after in zip(bodies, bodies[1:]):
        require(before["offset"] + before["bytes"] == after["offset"], "component order")
    require(bodies[-1]["offset"] + bodies[-1]["bytes"] == build["executable"]["bytes"], "end")
    for tier in ("W", "G"):
        require(len({build["images"][tier + str(i)] for i in (2, 3, 4)}) == 1, tier)
    old = {x["path"]: x for x in prior["rows"]}
    rows = {x["path"]: x for x in run["rows"]}
    require(set(rows) == set(old) | set(ADDED) and len(rows) == len(run["rows"]) == 401, "coverage")
    require(run["counts"] == Counter(" ".join(x["command"]) for x in rows.values()), "roles")
    for path, row in old.items():
        item = rows[path]
        require(command(row) == item["command"] and all(item[k] == row[k] for k in
                ("source", "bytes", "artifact")), path)
        if row["route"] == "primitive-assembly":
            require(item["syntax"] == row["parsed"], "syntax")
    for path, name in ADDED.items():
        item = rows[path]
        require(item["command"] == ["flat", "assemble"] and item["artifact"] == build["images"][name]
                and item["source"] == build["sources"][name], name)
    require(len(run["refusals"]) == 12 and all(x["returncode"] in (2, 3, 64) for x in run["refusals"]),
            "refusals")
    require(hw == prior["references"]["widecheck.json"] and
            (check["normal"], check["trap"]) == (455, 51) and len(check["rows"]) == 6, "oracle")
    for x in check["rows"]:
        require(x["object"] == rows[x["path"]]["artifact"] and x["source"] == rows[x["path"]]["source"],
                "linked identity")
    print("401 sources, 1 executable, 12 refusals, 6 objects, 506 VM comparisons")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / "evidence")
