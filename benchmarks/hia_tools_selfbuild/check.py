"""Check the successor evidence against fixed hashes and the preceding 401-source run."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from inventory import ANCESTOR, COMMIT, PREVIOUS, REBUILT, require

HASHES = dict(manifest="263ca672c9e120e94bd79ac8d6abe452dc12110a3b83b0fa8c96f6e059d739f3",
              inventory="0afe3307ccb2f4639e87398f72fc4b1da19f6d814d18434eece51edb58817930",
              rebuild="f56ae33aa3ec6612db1e69b94e96d8dc43858b200f3b19295e352382fc6e13a4",
              widecheck="5405cc8ec6db6a8376c915e2e8fcefe4e8a09c145d11b39b79d14db4c41a0dc2")


def load(path, expected):
    raw = path.read_bytes()
    require(sha256(raw).hexdigest() == expected, path.name)
    return json.loads(raw)


def check(folder, cold=None):
    archived = HERE / "evidence"
    expected = {k: load(archived / (k + ".json"), h) for k, h in HASHES.items()}
    hashes = dict(HASHES)
    if cold is not None:
        # Compare a fresh replay against the archived records, allowing only
        # the run-specific cold receipt and the three dependent links to vary.
        for k in ("manifest", "rebuild", "inventory"):
            hashes[k] = sha256((folder / (k + ".json")).read_bytes()).hexdigest()
        expected["manifest"]["cold"] = sha256(cold.read_bytes()).hexdigest()
        expected["rebuild"]["manifest_sha256"] = hashes["manifest"]
        expected["inventory"]["manifest"] = hashes["manifest"]
        expected["inventory"]["rebuild"] = hashes["rebuild"]
    observed = {k: load(folder / (k + ".json"), h) for k, h in hashes.items()}
    require(expected == observed, "evidence difference")
    prior = load(ANCESTOR, PREVIOUS)
    build, run, stages, vm = observed.values()
    require(run["commit"] == COMMIT and run["parent_inventory"] == PREVIOUS and
            run["manifest"] == stages["manifest_sha256"] == hashes["manifest"] and
            run["rebuild"] == hashes["rebuild"], "lineage")
    require(sha256((HERE / "inventory.py").read_bytes()).hexdigest() == run["driver"], "driver")
    parts = build["components"]
    image = run["image"]
    require(image == build["executable"]["sha256"] == stages["executable"] and
            parts["selfhost"]["sha256"] == build["compiler"] and len(parts) == 17 and
            stages["image_bytes"] == build["executable"]["bytes"] == 4895877, "image")
    ordered = sorted(parts, key=lambda x: parts[x]["offset"])
    end = parts[ordered[0]]["offset"]
    for k in ordered:
        require(parts[k]["offset"] == end and parts[k]["bytes"] > 0, k)
        end += parts[k]["bytes"]
    require(end == stages["image_bytes"], "image end")
    names = [t for t in build["catalog"]["tools"] if t["role"] == "rebuild"]
    require(len(names) == 1 and len(stages["source_order"]) == 15 and
            names[0]["sources"] == [k + ".hepta" for k in stages["source_order"]] and
            stages["input_bytes"] == 3509595, "sources")
    require(stages["native_stages"] == [dict(stage="T" + str(i), image=image) for i in (1, 2, 3)],
            "successors")
    change = stages["mutation"]
    m1, m2, m3, r1, r2 = change["stages"]
    require(m2["image"] == m3["image"] and r2["image"] == image and change["rollback_matches"] and
            len({image, m1["image"], m2["image"], r1["image"]}) == 4 and
            m1["source"] == m2["source"] == m3["source"] != stages["input_sha256"] and
            r1["source"] == r2["source"] == stages["input_sha256"], "edit and rollback")
    require(len(set(change["changed_wrappers"])) == 10 and change["offsets"] ==
            sorted(parts[k]["offset"] for k in change["changed_wrappers"]), "affected components")
    require(len(stages["negative_controls"]) == 8 and all(v["returncode"] in (2, 3) and
            v["stdout_bytes"] == 0 for v in stages["negative_controls"].values()), "controls")
    require(stages["hosted_seed_required"] and run["explicit_profiles"] and not any((
        stages["native_rebuild_requires_host_compiler"], stages["general_language_closure"],
        stages["production_activated"], run["host_semantic_lowering"], run["all_products_executed"],
        run["arbitrary_language_coverage"], build["whole_compiler_correctness_proved"])), "scope")
    old = {x["path"]: x for x in prior["rows"]}
    rows = {x["path"]: x for x in run["rows"]}
    require(len(old) == 401 and len(rows) == len(run["rows"]) == 402 and
            set(rows) == set(old) | set(REBUILT), "coverage")
    require(run["counts"] == Counter(" ".join(x["command"]) for x in rows.values()), "roles")
    for path, item in rows.items():
        if path in REBUILT:
            k = REBUILT[path]
            require(item["source"] == build["sources"][k] and item["command"] == ["flat", "assemble"]
                    and item["artifact"] == parts[k]["sha256"] and item["bytes"] == parts[k]["bytes"], k)
        else:
            require(all(v == old[path][k] for k, v in item.items()), path)
    require((vm["normal"], vm["trap"]) == (455, 51) and len(vm["rows"]) == 6 and
            all(rows[x["path"]]["artifact"] == x["object"] and rows[x["path"]]["source"] == x["source"]
                for x in vm["rows"]), "linked identity")
    print("T1=T2=T3, M2=M3, R2=T0, 8 refusals, 402 sources, 6 objects, 506 VM comparisons")


if __name__ == "__main__":
    require(len(sys.argv) in (1, 2, 3), "usage: check.py [results [cold.json]]")
    check(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / "evidence",
          Path(sys.argv[2]).resolve() if len(sys.argv) == 3 else None)
