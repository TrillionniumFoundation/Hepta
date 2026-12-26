"""Check the successor evidence against fixed hashes and the preceding 403-source run."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from inventory import ANCESTOR, COMMIT, PREVIOUS, REBUILT, require

HASHES = dict(manifest="64ff2894a72d8c089d12f30f0093d1171133a1f9883c76982eadadf33c15d427",
              inventory="b2fb66280bbcfb8dc22d6ec6d63325fcd72c7f9d56449197ecbf2052e5dc95fa",
              rebuild="d820da47f0c7cdd891b579e8fec6104a607c249e29aa15422623bfd3dd2ad79a",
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
            parts["selfhost"]["sha256"] == build["compiler"] and len(parts) == 19 and
            stages["image_bytes"] == build["executable"]["bytes"] == 5456022, "image")
    ordered = sorted(parts, key=lambda x: parts[x]["offset"])
    end = parts[ordered[0]]["offset"]
    for k in ordered:
        require(parts[k]["offset"] == end and parts[k]["bytes"] > 0, k)
        end += parts[k]["bytes"]
    require(end == stages["image_bytes"], "image end")
    names = [t for t in build["catalog"]["tools"] if t["role"] == "rebuild"]
    require(len(names) == 1 and len(stages["source_order"]) == 17 and
            names[0]["sources"] == [k + ".hepta" for k in stages["source_order"]] and
            stages["input_bytes"] == 3993878, "sources")
    require(stages["native_stages"] == [dict(stage="T" + str(i), image=image) for i in (1, 2, 3)],
            "successors")
    change = stages["mutation"]
    m1, m2, m3, r1, r2 = change["stages"]
    require(m2["image"] == m3["image"] and r2["image"] == image and change["rollback_matches"] and
            len({image, m1["image"], m2["image"], r1["image"]}) == 4 and
            m1["source"] == m2["source"] == m3["source"] != stages["input_sha256"] and
            r1["source"] == r2["source"] == stages["input_sha256"], "edit and rollback")
    require(len(set(change["changed_wrappers"])) == 12 and change["offsets"] ==
            sorted(parts[k]["offset"] for k in change["changed_wrappers"]), "affected components")
    require(len(stages["negative_controls"]) == 8 and all(v["returncode"] in (2, 3) and
            v["stdout_bytes"] == 0 for v in stages["negative_controls"].values()), "controls")
    require(stages["hosted_seed_required"] and run["explicit_profiles"] and not any((
        stages["native_rebuild_requires_host_compiler"], stages["general_language_closure"],
        stages["production_activated"], run["host_semantic_lowering"], run["all_products_executed"],
        run["arbitrary_language_coverage"], build["whole_compiler_correctness_proved"])), "scope")
    old = {x["path"]: x for x in prior["rows"]}
    rows = {x["path"]: x for x in run["rows"]}
    require(len(old) == 403 and len(rows) == len(run["rows"]) == 404 and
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
    check_mcp(folder, rows, image)
    print("T1=T2=T3, M2=M3, R2=T0, 8 refusals, 404 inputs, 339 MCP calls, 506 VM checks")


def check_mcp(folder, rows, image):
    pins = {"assembly.py":"45cfb4dc2a5d8eaa8c5e0c3458a019f780e9fdc6e9410455484d93bf360d7346",
            "witness.py":"da3f4f1be76da5edd690d8d017b55ed5d09cba2739a5d7ec1a3486d961cc466a"}
    for key, value in pins.items():
        require(sha256((HERE / key).read_bytes()).hexdigest() == value, key)
    assembly = load(folder / "assembly.json",
                    "faf614933bcaa2099e7224475ed99959e7647c2af2193ffc6e742ac3c9466946")
    paths = sorted(k for k, v in rows.items() if v["command"][-1] == "assemble")
    require(assembly["executable"] == image and assembly["sessions"] == 1 and
            not assembly["generated_code_executed"] and not assembly["host_lowering"] and
            assembly["discovery"] == ["hia_guide", "hia_check_assembly", "hia_assemble", "hia_compare_u8"], "mcp")
    records = assembly["records"]
    require(len(paths) == len(records) == 339 and
            sum(v["bytes"] for v in records) == 60591299, "response count")
    for i, (key, obs) in enumerate(zip(paths, records), 2):
        item = rows[key]
        require(key == obs["path"] and obs["id"] == i and obs["target"] == item["command"][0]
                and all(item[k] == obs[k] for k in ("source", "artifact", "bytes")), key)
    witness = load(folder / "witness.json",
                   "35af9e79a042b68e3b87cae1cbbfbc78b800179ce353a839d2470f9fc03f490f")
    require(witness["tool"] == image and witness["client"] == pins["witness.py"] and
            witness["session_count"] == 1 and witness["source_only"] and
            not witness["machine_proof"] and not witness["executed_generated_code"], "scope")
    checks = witness["cases"]
    require(len(checks) == 512 and witness["statuses"] == {"equivalent":256, "refuted":256} and
            witness["observations"] == sum(x["checked"] for x in checks) == 98432, "domain")
    for index, row in enumerate(checks):
        k, equal = divmod(index, 2)
        require((row["id"], row["k"], row["status"], row["checked"]) ==
                (2+index, k, "equivalent" if equal else "refuted", 256 if equal else k+1),
                "first difference")
    print("512 source relations, 98432 observations, all 256 first differences")


if __name__ == "__main__":
    require(len(sys.argv) in (1, 2, 3), "usage: check.py [results [cold.json]]")
    check(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / "evidence",
          Path(sys.argv[2]).resolve() if len(sys.argv) == 3 else None)
