"""Check the successor evidence against fixed hashes and the preceding 402-source run."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from inventory import ANCESTOR, COMMIT, PREVIOUS, REBUILT, require

HASHES = dict(manifest="22a5b384cfa71ec49ab3f5d6dc79a7aefd68688505f4b010bdd071646ae7e166",
              inventory="16eee32035b0d829ebe077ac7a6dd4045d0ef921d4eacfbb5dd5200e232d1202",
              rebuild="756274975e238d18b4a367d6848d09303cfb96ad2c2154e9ae3cd488b7e86f76",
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
            parts["selfhost"]["sha256"] == build["compiler"] and len(parts) == 18 and
            stages["image_bytes"] == build["executable"]["bytes"] == 5177649, "image")
    ordered = sorted(parts, key=lambda x: parts[x]["offset"])
    end = parts[ordered[0]]["offset"]
    for k in ordered:
        require(parts[k]["offset"] == end and parts[k]["bytes"] > 0, k)
        end += parts[k]["bytes"]
    require(end == stages["image_bytes"], "image end")
    names = [t for t in build["catalog"]["tools"] if t["role"] == "rebuild"]
    require(len(names) == 1 and len(stages["source_order"]) == 16 and
            names[0]["sources"] == [k + ".hepta" for k in stages["source_order"]] and
            stages["input_bytes"] == 3770069, "sources")
    require(stages["native_stages"] == [dict(stage="T" + str(i), image=image) for i in (1, 2, 3)],
            "successors")
    change = stages["mutation"]
    m1, m2, m3, r1, r2 = change["stages"]
    require(m2["image"] == m3["image"] and r2["image"] == image and change["rollback_matches"] and
            len({image, m1["image"], m2["image"], r1["image"]}) == 4 and
            m1["source"] == m2["source"] == m3["source"] != stages["input_sha256"] and
            r1["source"] == r2["source"] == stages["input_sha256"], "edit and rollback")
    require(len(set(change["changed_wrappers"])) == 11 and change["offsets"] ==
            sorted(parts[k]["offset"] for k in change["changed_wrappers"]), "affected components")
    require(len(stages["negative_controls"]) == 8 and all(v["returncode"] in (2, 3) and
            v["stdout_bytes"] == 0 for v in stages["negative_controls"].values()), "controls")
    require(stages["hosted_seed_required"] and run["explicit_profiles"] and not any((
        stages["native_rebuild_requires_host_compiler"], stages["general_language_closure"],
        stages["production_activated"], run["host_semantic_lowering"], run["all_products_executed"],
        run["arbitrary_language_coverage"], build["whole_compiler_correctness_proved"])), "scope")
    old = {x["path"]: x for x in prior["rows"]}
    rows = {x["path"]: x for x in run["rows"]}
    require(len(old) == 402 and len(rows) == len(run["rows"]) == 403 and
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
    print("T1=T2=T3, M2=M3, R2=T0, 8 refusals, 403 inputs, 338 MCP calls, 506 VM checks")


def check_mcp(folder, rows, image):
    pins = {"assembly.py":"da952830c070ddba26ae917b773239cbd37608b3ea156b11308a45e7760e6ef0",
            "pair.py":"4187ba1ddded7f2880350ba5a61251dd4eac606092764085fc11c9b0b2534d41",
            "multiply.hepta":"54eb78f0e6acfc0c4d21e76f68499034f851f4fd33844a7d26e292740cd5b8e7"}
    for key, value in pins.items():
        require(sha256((HERE / key).read_bytes()).hexdigest() == value, key)
    assembly = load(folder / "assembly.json",
                    "e20cd6f4132e27ea11392e327f0f1f31d8d22e184dc81f857844cd866a21f8aa")
    paths = sorted(k for k, v in rows.items() if v["command"][-1] == "assemble")
    require(assembly["executable"] == image and assembly["sessions"] == 1 and
            not assembly["generated_code_executed"] and not assembly["host_lowering"] and
            assembly["discovery"] == ["hia_guide", "hia_check_assembly", "hia_assemble"], "mcp")
    records = assembly["records"]
    require(len(paths) == len(records) == 338 and
            sum(v["bytes"] for v in records) == 60313150, "response count")
    for i, (key, obs) in enumerate(zip(paths, records), 2):
        item = rows[key]
        require(key == obs["path"] and obs["id"] == i and obs["target"] == item["command"][0]
                and all(item[k] == obs[k] for k in ("source", "artifact", "bytes")), key)
    native = load(HERE / "evidence/native.json",
                  "ef912fa98e52f163134afc21ee21ed1770369be105e02a5bc1cfcfab4f54e618")
    reference = load(HERE / "evidence/reference.json",
                     "95ae2bf0e162945462fb9f2486d3b862155db449fbf5ec3d62bc1d1c746d3b73")
    for k, trial in [("native", native), ("reference", reference)]:
        is_native = k == "native"
        if folder != HERE / "evidence":
            # A local GNU ld version may change layout. Validate a fresh pair
            # by its semantic records without substituting archived ELF hashes.
            other = json.loads((folder / (k + ".json")).read_bytes())
            for label in ("workload", "objective", "sources", "slot_test", "native_mcp", "producer"):
                require(trial[label] == other[label], "trial metadata")
            trial = other
        require(trial["native_mcp"] is is_native and not trial["production"] and
                trial["sources"]["multiply"] == pins["multiply.hepta"], "mode")
        profile = "lowering_refinement" if is_native else "encoding_check"
        require(trial["objective"]["required_claims"] == ["core_admission", "behavior_equivalence", profile]
                and trial["objective"]["metric"] == "artifact_bytes" and trial["objective"]["allow_unchanged"],
                "objective")
        values = trial["candidates"]
        neg = values["negative"]
        witness = neg["equivalence"]
        require(neg["checks"] == ["proved", "refuted"] and not neg["emitted"] and
                witness["counterexample"]["arguments"] == [0] and witness["before"]["values"] == [1] and
                witness["after"]["values"] == [2], "counterexample")
        for key, size in (("baseline",848), ("candidate",856), ("multiply",832)):
            v = values[key]
            require(v["emitted"] and v["proof"] == profile and v["linked_bytes"] > 0, "proof")
            if key != "multiply":
                src = rows["docs/evidence/hia-audit-20261206/mcp-cold-onboarding/"+key+".hepta"]
                require(trial["sources"][key] == src["source"], "historical input")
                if is_native:
                    require(v["object"] == src["artifact"], "mcp binding")
            if is_native:
                require(v["mcp_byte_match"] and v["object_bytes"] == size, "object")
            if key == "baseline":
                continue
            require(v["equivalence"]["complete"] and v["equivalence"]["checked"] == 256 and
                    v["evaluation"] == "unchanged" and v["workload_complete"] and not v["net_benefit_proved"]
                    and v["linked_bytes"] == values["baseline"]["linked_bytes"], "metric")
            if is_native:
                for part, run in v["runs"].items():
                    require(run["completed"] == 256 and run["high_bit_probes"] == 1024 and
                            run["proof"] == ["sat"] + ["unsat"] * 4 and run["loaded_stable"] and
                            run["output_sha256"] == sha256(bytes((3*i+1)%256 for i in range(256))).hexdigest()
                            and run["loaded_bytes"] == (192 if part == "baseline" else
                                                       (199 if key == "candidate" else 173)), "execution")
        slot = trial["slot_test"]
        require(slot["activated"] == dict(epoch="1",generation="1") and
                slot["restored"] == dict(epoch="2",generation="0") and slot["stale_request"] == "rejected"
                and slot["calls"] == [["1",255,254],["0",0,1],["1",128,129]] and
                slot["reopened_state"] == dict(argument=254,returned=251,generation="0"), "slot state")
    print("Two affine replays, one incorrect proposal refuted, both slots restored and reopened")


if __name__ == "__main__":
    require(len(sys.argv) in (1, 2, 3), "usage: check.py [results [cold.json]]")
    check(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / "evidence",
          Path(sys.argv[2]).resolve() if len(sys.argv) == 3 else None)
