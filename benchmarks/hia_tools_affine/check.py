"""Check the successor evidence against fixed hashes and the preceding 404-source run."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from inventory import ANCESTOR, COMMIT, PREVIOUS, REBUILT, require

HASHES = dict(manifest="bdb36721f3c8dc1417863dc892b40af9ad328c374b0ac81a5db51a5085ba5a16",
              inventory="e2de8a85a3e1c10b7554b7edc1d287c8e5b11841a1ccde75fba18fc1148a693c",
              rebuild="f5e00423c0488e1cfeace989be185e707e9282139daa96566ff6de22e10b343c",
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
            parts["selfhost"]["sha256"] == build["compiler"] and len(parts) == 21 and
            stages["image_bytes"] == build["executable"]["bytes"] == 5707426, "image")
    ordered = sorted(parts, key=lambda x: parts[x]["offset"])
    end = parts[ordered[0]]["offset"]
    for k in ordered:
        require(parts[k]["offset"] == end and parts[k]["bytes"] > 0, k)
        end += parts[k]["bytes"]
    require(end == stages["image_bytes"], "image end")
    names = [t for t in build["catalog"]["tools"] if t["role"] == "rebuild"]
    require(len(names) == 1 and len(stages["source_order"]) == 19 and
            names[0]["sources"] == [k + ".hepta" for k in stages["source_order"]] and
            stages["input_bytes"] == 4214005, "sources")
    require(stages["native_stages"] == [dict(stage="T" + str(i), image=image) for i in (1, 2, 3)],
            "successors")
    change = stages["mutation"]
    m1, m2, m3, r1, r2 = change["stages"]
    require(m2["image"] == m3["image"] and r2["image"] == image and change["rollback_matches"] and
            len({image, m1["image"], m2["image"], r1["image"]}) == 4 and
            m1["source"] == m2["source"] == m3["source"] != stages["input_sha256"] and
            r1["source"] == r2["source"] == stages["input_sha256"], "edit and rollback")
    require(len(set(change["changed_wrappers"])) == 14 and change["offsets"] ==
            sorted(parts[k]["offset"] for k in change["changed_wrappers"]), "affected components")
    require(len(stages["negative_controls"]) == 8 and all(v["returncode"] in (2, 3) and
            v["stdout_bytes"] == 0 for v in stages["negative_controls"].values()), "controls")
    require(stages["hosted_seed_required"] and run["explicit_profiles"] and not any((
        stages["native_rebuild_requires_host_compiler"], stages["general_language_closure"],
        stages["production_activated"], run["host_semantic_lowering"], run["all_products_executed"],
        run["arbitrary_language_coverage"], build["whole_compiler_correctness_proved"])), "scope")
    old = {x["path"]: x for x in prior["rows"]}
    rows = {x["path"]: x for x in run["rows"]}
    require(len(old) == 404 and len(rows) == len(run["rows"]) == 405 and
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
    sweep = load(folder / "sweep.json", "41671c661db60359210b593769515008b3356c549863973617786b54a3444f52")
    require(sweep["source"] == sha256((HERE/"sweep.py").read_bytes()).hexdigest() and
            sweep["tool"] == image and not sweep["executed"] and sweep["session_count"] == 1 and
            sweep["accepted"] == sweep["refused"] == 1024 and sweep["product_bytes"] == 679936 and
            sweep["by_factor"] == {k:256 for k in ("2","3","5","9")}, "sweep")
    measurements(folder / "affine.json", image)
    repeat = HERE / "evidence/repeat.json"
    load(repeat, "afb815177ec842f6e37264aa506d65a7284293c0f7f69d0a9ae1cb72aedf5bea")
    print("archived independent cold rebuild")
    measurements(repeat, image)
    print("T1=T2=T3, M2=M3, R2=T0, 8 refusals, 405 inputs, 340 MCP calls, 506 VM checks")


def check_mcp(folder, rows, image):
    pins = {"assembly.py":"ad7dcc067aa4b594b3b662debe8accd541ca66b823a4d0d82119a853d74c4dc4",
            "witness.py":"debf51d7f1f7257d85e8fb580989057460c0dc780b6764270d9354b7f0d5a277"}
    for key, value in pins.items():
        require(sha256((HERE / key).read_bytes()).hexdigest() == value, key)
    assembly = load(folder / "assembly.json",
                    "9700986b5dacc1b8a690ea6a2609db25d3b8fc33881d0ecdd701a6f4ee7cfc9d")
    paths = sorted(k for k, v in rows.items() if v["command"][-1] == "assemble")
    require(assembly["executable"] == image and assembly["sessions"] == 1 and
            not assembly["generated_code_executed"] and not assembly["host_lowering"] and
            assembly["discovery"] == ["hia_guide", "hia_check_assembly", "hia_assemble", "hia_compare_u8", "hia_plan_u8", "hia_affine_u8"], "mcp")
    records = assembly["records"]
    require(len(paths) == len(records) == 340 and
            sum(v["bytes"] for v in records) == 60752853, "response count")
    for i, (key, obs) in enumerate(zip(paths, records), 2):
        item = rows[key]
        require(key == obs["path"] and obs["id"] == i and obs["target"] == item["command"][0]
                and all(item[k] == obs[k] for k in ("source", "artifact", "bytes")), key)
    witness = load(folder / "witness.json",
                   "cb11127a74d9e88700deedba33527eeae84d8ae3897ef08a7be8784e0eeae951")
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


def measurements(report, image):
    from statistics import median
    from math import comb
    for name, sha in {
        "timer.c":"1689d00829074ec1a6d081e8107454085ce8d54e433ec1f85ced881135191888",
        "affine.cpp":"3f030934f0a5d908e27c403a64196fc1675120a12b79731ca5ede79e72dc2490",
        "affine.rs":"dafcbb9db56faee4f26966195b2b8c76c399dcd7a73861da9a2ba8fba9bcb86f",
        "affine.py":"e305ad109962ed052c879ddbeeeaae0dfbc4b7e1ac3dfeeaa68c8a308515cdb0",
    }.items():
        require(sha256((HERE/name).read_bytes()).hexdigest()==sha, name)
    archived = load(HERE / "evidence/affine.json",
                    "3bfdc3e53b4db3771d4adff6c964d4111c5288c29b612c3d931ca842867af101")
    actual = json.loads(report.read_bytes())
    require(actual["schema"]=="hepta.audit.affine-native.v2" and actual["commit"]==COMMIT and
            actual["exe"]==image and actual["wire"]==archived["wire"],"affine session")
    require(actual["wire"]["counterexample"]=={"input":0,"baseline":1,"candidate":2},"negative source")
    names = {"standard":192,"lea":8,"multiply":173,"add_register":42,"add_imm8":33,"mul_imm8":38}
    comparators = {"gcc", "clang", "rust"}
    symbols=actual["symbols"]
    require(set(symbols)==set(names)|comparators, "symbols")
    abi = dict(calls=1280,observed=sha256(bytes((3*x+1)&255 for x in range(256))*5).hexdigest())
    for name,row in symbols.items():
        ref=archived["symbols"][name]
        require(row["abi"]==abi and row["source"]==ref["source"], name)
        if name in comparators:
            require(row["flags"]==ref["flags"] and row["text_bytes"]>0, name)
            continue
        require(all(row[k]==ref[k] for k in ("text_sha","object_bytes","object_sha","plan")) and
                row["text_bytes"]==names[name] and row["emitter_match"]==bool(row["plan"]) and
                row["rechecked_after_calls"] and len(row["rx"])==64,name)
        p=row["proof"]
        require(p["results"]==["sat"]+4*["unsat"] and p["negative"]=="sat" and
                not p["producer_reemission"] and len(p["queries"])==5 and
                all(p[k]==ref["proof"][k] for k in ("core","profile","stack","layout")),name)
    timing=actual["timing"]
    require(timing["blocks"]==31 and timing["loops"]==262147 and
            timing["calls"]==8*timing["loops"] and len(timing["rows"])==62, "schedule")
    require([(r["mode"],r["order"],r["block"]) for r in timing["rows"]]==
            [(r["mode"],r["order"],r["block"]) for r in archived["timing"]["rows"]], "paired order")
    for mode in (0,1):
        rows=[r for r in timing["rows"] if r["mode"]==mode]
        require([r["block"] for r in rows]==list(range(31)), "blocks")
        for row in rows:
            require(sorted(row["order"])==sorted(symbols)==sorted(row["ns"]) and
                    all(type(x) is int and x>0 for x in row["ns"].values()),"times")
        print("eight chains" if mode else "one chain")
        for name in sorted(symbols):
            ns=median(r["ns"][name] for r in rows)/timing["calls"]
            ratios=sorted(r["ns"][name]/r["ns"]["rust"] for r in rows)
            # Under independent continuous blocks the 10th to 22nd order
            # statistics give 2-sided median coverage 1 - 2*P(Bin(31,.5)<=9).
            require(1-2*sum(comb(31,i) for i in range(10))/2**31 >= .95,"order")
            print(name, "median ns %.4f, paired time/Rust %.4f [%.4f, %.4f]" %
                  (ns, ratios[15], ratios[9], ratios[21]))


if __name__ == "__main__":
    require(len(sys.argv) in (1, 2, 3), "usage: check.py [results [cold.json]]")
    check(Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / "evidence",
          Path(sys.argv[2]).resolve() if len(sys.argv) == 3 else None)
