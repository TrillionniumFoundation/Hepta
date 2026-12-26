"""Check the successor evidence against fixed hashes and the preceding 405-source run."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from inventory import ANCESTOR, COMMIT, PREVIOUS, REBUILT, require

HASHES = dict(manifest="36434dfa0accdb27d415de85d16536cead9c070fded3204277c8f066faced0df",
              inventory="d6db4c84f70a838c7a45aa30f958e292748f477670f66e8f4eb2dc31bd60fe05",
              rebuild="2346e0e5f666066ad8e8b45497b02cd6be33808302b61b761ee219f4ff08133b",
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
            parts["selfhost"]["sha256"] == build["compiler"] and len(parts) == 25 and
            stages["image_bytes"] == build["executable"]["bytes"] == 6538421, "image")
    ordered = sorted(parts, key=lambda x: parts[x]["offset"])
    end = parts[ordered[0]]["offset"]
    for k in ordered:
        require(parts[k]["offset"] == end and parts[k]["bytes"] > 0, k)
        end += parts[k]["bytes"]
    require(end == stages["image_bytes"], "image end")
    names = [t for t in build["catalog"]["tools"] if t["role"] == "rebuild"]
    require(len(names) == 1 and len(stages["source_order"]) == 23 and
            names[0]["sources"] == [k + ".hepta" for k in stages["source_order"]] and
            stages["input_bytes"] == 4866285, "sources")
    require(stages["native_stages"] == [dict(stage="T" + str(i), image=image) for i in (1, 2, 3)],
            "successors")
    change = stages["mutation"]
    m1, m2, m3, r1, r2 = change["stages"]
    require(m2["image"] == m3["image"] and r2["image"] == image and change["rollback_matches"] and
            len({image, m1["image"], m2["image"], r1["image"]}) == 4 and
            m1["source"] == m2["source"] == m3["source"] != stages["input_sha256"] and
            r1["source"] == r2["source"] == stages["input_sha256"], "edit and rollback")
    require(len(set(change["changed_wrappers"])) == 18 and change["offsets"] ==
            sorted(parts[k]["offset"] for k in change["changed_wrappers"]), "affected components")
    require(len(stages["negative_controls"]) == 8 and all(v["returncode"] in (2, 3) and
            v["stdout_bytes"] == 0 for v in stages["negative_controls"].values()), "controls")
    require(stages["hosted_seed_required"] and run["explicit_profiles"] and not any((
        stages["native_rebuild_requires_host_compiler"], stages["general_language_closure"],
        stages["production_activated"], run["host_semantic_lowering"], run["all_products_executed"],
        run["arbitrary_language_coverage"], build["whole_compiler_correctness_proved"])), "scope")
    old = {x["path"]: x for x in prior["rows"]}
    rows = {x["path"]: x for x in run["rows"]}
    require(len(old) == 405 and len(rows) == len(run["rows"]) == 406 and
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
    sweep = load(folder / "sweep.json", "9552e2b4fe7492093c8e02666cdccce29fddbac8e3e81deaae7d51b0a4537ef5")
    require(sweep["source"] == sha256((HERE/"sweep.py").read_bytes()).hexdigest() and
            sweep["tool"] == image and not sweep["executed"] and sweep["session_count"] == 1 and
            sweep["accepted"] == sweep["refused"] == 1024 and sweep["product_bytes"] == 679936 and
            sweep["by_factor"] == {k:256 for k in ("2","3","5","9")}, "sweep")
    arm_check(folder, image)
    print("T1=T2=T3, M2=M3, R2=T0, 8 refusals, 406 inputs, 341 MCP calls, 506 VM checks")


def check_mcp(folder, rows, image):
    pins = {"assembly.py":"949f9225c2aed879d2c6e7cad1db9b47e8cf9d068cfbe8f1d4635b3c9ec136eb",
            "witness.py":"debf51d7f1f7257d85e8fb580989057460c0dc780b6764270d9354b7f0d5a277"}
    for key, value in pins.items():
        require(sha256((HERE / key).read_bytes()).hexdigest() == value, key)
    assembly = load(folder / "assembly.json",
                    "f479d0bc18e97c171302d1284885ff2253d9b12214429df2f816e6888d021455")
    paths = sorted(k for k, v in rows.items() if v["command"][-1] == "assemble")
    require(assembly["executable"] == image and assembly["sessions"] == 1 and
            not assembly["generated_code_executed"] and not assembly["host_lowering"] and
            assembly["discovery"] == ["hia_guide", "hia_check_assembly", "hia_assemble", "hia_compare_u8", "hia_plan_u8", "hia_affine_u8"], "mcp")
    records = assembly["records"]
    require(len(paths) == len(records) == 341 and
            sum(v["bytes"] for v in records) == 61002784, "response count")
    for i, (key, obs) in enumerate(zip(paths, records), 2):
        item = rows[key]
        require(key == obs["path"] and obs["id"] == i and obs["target"] == item["command"][0]
                and all(item[k] == obs[k] for k in ("source", "artifact", "bytes")), key)
    witness = load(folder / "witness.json",
                   "6ca4a61978a67acf56d9553e2611522b8a700a004da233929f073102ffdabd17")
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


def arm_check(folder, image):
    ref = load(HERE / "evidence/arm.json","11598d4db0d4c2098ab01a9eec5199ca64afb8e75cc5c00d84d7979bfb8f3226")
    raw = json.loads((folder / "arm.json").read_bytes())
    require(raw["driver"] == sha256((HERE / "arm.py").read_bytes()).hexdigest() and
            raw["commit"] == COMMIT and raw["mcp"]["native"] == image, "client")
    # A new observer may receive different addresses. Check all results and
    # all validated mapping/byte observations, but allow the raw log digest to vary.
    observed = raw["emulation"]
    require(len(bytes.fromhex(observed["observer_log"])) == 32, "observer digest")
    ref["emulation"]["observer_log"] = observed["observer_log"]
    require(raw == ref, "emulated results, objects or proof changed")
    mcp, proof = raw["mcp"], raw["proof"]
    records = mcp["records"]
    keys = {(x["name"],x["target"]) for x in records}
    require(mcp["calls"] == 66 and len(records)==len(keys)==22 and
            sum(x["size"] for x in records)==16463 and
            sum(x["text_bytes"] for x in records)==4720, "supplied objects")
    by_key = {}
    for src, cert in zip(records,proof["certificates"],strict=True):
        key = (src["name"],src["target"])
        require(all(src[k]==cert[k] for k in ("name","target","object","text")) and
                cert["instructions"]*4 == src["text_bytes"] and
                cert["stack"] in (32,80,160) and
                [x["result"] for x in cert["queries"]] == ["sat"]+4*["unsat"],key)
        by_key[key] = cert
    for name in {k[0] for k in keys}:
        a,b = (by_key[name,t] for t in ("aarch64-linux-android","arm64-apple-macos13"))
        require(a["object"] != b["object"] and all(a[k] == b[k] for k in
                ("checker","z3","core","text","instructions","stack","queries")), name)
    require(len(proof["negative"])==6 and proof["other_format_refused"]==22, "controls")
    for x in proof["negative"]:
        good = by_key[x["name"],x["target"]]
        w = x["witness"]
        width = int(x["name"].split("_")[-2][1:])
        mask = (1<<width)-1
        require(x["result"]=="sat" and good["object"]==x["object"] and x["core"]!=good["core"]
                and w["expected_x0"] == w["x0"] & mask and w["actual_x0"] == (w["x0"]-1) & mask,
                "wrong specification")
    require(observed["programs"] == observed["mapping_records_per_phase"] == 11 and
            observed["mapping_controls"]==24 and observed["cases"]==868 and
            all(observed[k] for k in ("all_expected_results","emulated_integer_abi",
                "actual_loaded_bytes_equal_before_after","final_instructions_match",
                "loaded_mapping_permissions_observed")) and not any(observed[k] for k in (
                "physical_android","physical_apple","apple_execution","whole_abi_formally_proved",
                "fp_simd_registers_observed")), "scope")
    print("22 AArch64 objects, 110 SMT obligations, 6 changed specifications, 868 emulated ELF calls")


if __name__ == "__main__":
    require(len(sys.argv) in (1, 2, 3), "usage: check.py [results [cold.json]]")
    check(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / "evidence",
          Path(sys.argv[2]).resolve() if len(sys.argv) == 3 else None)
