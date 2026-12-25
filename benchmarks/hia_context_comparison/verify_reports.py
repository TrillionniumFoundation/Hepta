"""Reconcile published summaries and recompute the table. Does not rerun tests."""
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import zipfile

ROOT = Path(__file__).resolve().parent
HEPTA = "cb9167f7ccb31016b0b93e3b73fe09821dc56a27"
RUNTIME = "a49934aa59a7fc5a34ca39473e5a326a0d05ec67"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def file_hash(path):
    return sha256((ROOT / path).read_bytes()).hexdigest()


def read(name):
    return json.loads((ROOT / "evidence" / (name + ".json")).read_bytes())


def performance():
    controls = read("returns")
    require(controls["benchmark_sha256"] == file_hash("evidence/baseline.json")
            and controls["checker_sha256"] == file_hash("prove.py"), "baseline")
    runs = [read("leaf-" + str(i)) for i in (2, 3, 4)]
    arms = {"canonical", "v5", "specialized", "leaf", "cpp", "rust"}
    for run in [read("baseline"), read("leaf-1"), *runs]:
        for filename, digest in run["sources"].items():
            require(Path(filename).name == filename and file_hash(filename) == digest, filename)
    table = {}
    for name in ("add7", "quadratic", "iterate"):
        rows = [r["workloads"][name] for r in runs]
        count = rows[0]["calls_per_sample"]
        require(all(r["calls_per_sample"] == count and len(r["samples"]) == 24
                    and r["leaf_body_equal_before_after"] for r in rows), name)
        samples = [s for r in rows for s in r["samples"]]
        for s in samples:
            require(set(s["ns"]) == set(s["outputs"]) == set(s["order"]) == arms
                    and len(s["order"]) == len(arms) and len(set(s["outputs"].values())) == 1, name)
        table[name] = {
            "samples": len(samples),
            "median_ns": {arm: round(median(s["ns"][arm] for s in samples) / count, 3) for arm in arms},
            "leaf_faster": {arm: sum(s["ns"]["leaf"] < s["ns"][arm] for s in samples)
                            for arm in ("cpp", "rust")}}
    return table


def check():
    for name, key, script in (
            ("affine", "driver_sha256", "affine_check"), ("short-view", "driver", "short_view"),
            ("stdio", "driver_sha256", "stdio_chain"), ("portable-jni", "driver_sha256", "portable_jni"),
            ("aar-execution", "harness_sha256", "aar_execution"), ("arm-emulated", "driver_sha256", "arm_execution"),
            ("add7-objects", "driver_sha256", "portable_objects"), ("linked-word", "driver_sha256", "linked_word_check")):
        require(read(name)[key] == file_hash(script + ".py"), name)
    old, new = [[(r["path"], r["blob"], r["core"]) for r in read(name)["rows"]]
                for name in ("sources-main", "sources-word")]
    require(sorted(old) == sorted(new) and len(new) == 391, "original source inventory")
    cores = {path: core for path, _, core in new}
    short = read("short-view")
    require(len(short["rows"]) == 338 and short["hepta"] == HEPTA and all(
        cores[k] == v["core"] and v["short_v2"] < v["canonical_v1"] for k, v in short["rows"].items()),
        "syntax census")
    require(all(sum(v[k] for v in short["rows"].values()) == x
                for k, x in short["totals"].items()), "syntax totals")
    native, scalar, affine, bootstrap = map(read, ("mcp-word", "mcp-scalar-word", "affine", "stdio"))
    require(all(r["hepta"] == HEPTA and r["runtime"] == RUNTIME for r in (native, scalar, affine))
            and native["runtime_binary_sha256"] == scalar["runtime_binary_sha256"] == affine["binary_sha256"]
            and bootstrap["hepta"] == HEPTA and bootstrap["cold_sha256"] == native["cold_report_sha256"],
            "unmatched Runtime or cold reports")
    require(sum(scalar["calls_by_tool"].values()) == scalar["calls"] == 443
            and len(scalar["checks"]) == 12 and len(native["checks"]) == 18
            and all(v is True for r in (scalar, native) for v in r["checks"].values()), "MCP")
    census = read("native-census")
    require(census["hepta"] == HEPTA and census["compiler"] == bootstrap["compiler_sha256"]
            and census["driver_sha256"] == file_hash("native_census.py")
            and all(info["cold"] == bootstrap["cold_sha256"] for info in census["entries"].values())
            and census["entries"]["exec"]["sha256"] == bootstrap["executable"]["sha256"],
            "native census identities")
    require(sorted(row["path"] for row in census["rows"]) == sorted(cores), "native source paths")
    from collections import Counter
    require(dict(Counter(r["status"] for r in census["rows"])) == census["counts"], "native counts")
    groups = Counter((r["action"], r["schema"], r["profile"], r["status"]) for r in census["rows"])
    require(census["groups"] == [[*k, n] for k, n in sorted(groups.items())], "native profile matrix")
    for row in census["rows"]:
        require(file_hash(ROOT.parents[1] / row["path"]) == row["input_sha256"], row["path"])
    compiler, = [r for r in census["rows"] if r["path"] == "examples/hia_bootstrap/selfhost.hepta"]
    require(compiler["sha256"] == census["compiler"], "native compiler fixed point")

    mod = read("module-replay")
    require(mod["hepta"] == HEPTA and mod["summary_only"] and mod["original_budget_unchanged"],
            "module identity")
    records = mod["reports"]
    base, gen = [records[p + "/chain"] for p in ("module1", "bool1")]
    require(base["cold_report_sha256"] == bootstrap["cold_sha256"]
            and base["compiler_sha256"] == bootstrap["compiler_sha256"]
            and gen["baseline_chain_report_sha256"] == base["raw_sha256"], "chain predecessors")
    for chain, calls in ((base, 124), (gen, 160)):
        require(chain["completed_native_calls"] == calls and chain["all_successor_products_equal"]
                and chain["generations_length"] == 3
                and chain["all_four_complete_sources_in_explicit_modules"], "modular generations")
    for label, entries, returns in (("mbehavior1", 92, 86), ("bool-baseline", 92, 86),
                                    ("bool-behavior", 241, 235)):
        report = records[label + "/behavior"]
        require(report["native_entries"] == entries and report["native_returns"] == returns
                and report["status"].endswith("_PASS"), label)
    obj, rerun, fixed = [records[p + "/report"] for p in ("w64ob", "w64self", "w64fixed")]
    require(obj["source_sha256"] == rerun["source_sha256"] == fixed["source_sha256"]
            and obj["linked_image_sha256"] == rerun["linked_image_sha256"]
            and obj["linked_payload_sha256"] == rerun["linked_payload_sha256"]
            and fixed["status"] == "CURRENT_G3_WORD64_COMPLETE_SELFHOST_FIXED_POINT_PASS"
            and fixed["original_native_calls_admitted"] == 20 and fixed["new_native_calls"] == 0,
            "word64 construction")
    rejected = {row["path"]: row["input_sha256"] for row in census["rows"] if row["status"] == "rejected"}
    split = {r["source_path"]: r for name, r in records.items() if name.startswith("g3-")}
    require(len(split) == 6 and all(rejected[path] == r["source_sha256"] for path, r in split.items()),
            "original rejections and complete modular inputs")
    for r in (obj, rerun, records["packslot1/report"], *split.values()):
        require(r["completed_native_calls"] == 10 and not r["target_image_executed"]
                and r["all_160_predecessor_calls_admitted"]
                and r["baseline_chain_report_sha256"] == base["raw_sha256"]
                and r["generations_report_sha256"] == gen["raw_sha256"]
                and r["linked_image_sha256"] == r["entry"]["image_sha256"]
                and ("object_report_sha256" not in r or r["object_report_sha256"] == obj["raw_sha256"]),
                "consumer inputs")
    m3 = read("module-composition")
    generation = records["modv9gen2/report"]
    require(m3["hepta"] == HEPTA and m3["summary_only"] and generation["status"] == "PASS"
            and generation["completed_native_calls"] == 175 and generation["completed_transitions"] == 3,
            "v9 generations")
    module = m3["profiles"]["module"]
    require(module["build"]["raw_sha256"] == records["install-m31/installation-result"]["raw_sha256"]
            and module["worker"]["raw_sha256"] == records["worker-m31/report"]["raw_sha256"]
            and module["stop"]["raw_sha256"] == records["install-stop1/installation-result"]["raw_sha256"],
            "private installation identity")
    controller = read("controller")
    catalog_path = ROOT.parents[1] / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"
    tools = {row["name"] for row in json.loads(catalog_path.read_bytes())["tools"]}
    require(controller["images"][catalog_path.name] == file_hash(catalog_path)
            and len(controller["images"]) == 19 and set(controller["tools"]) == tools
            and controller["hepta"] == HEPTA and controller["driver_sha256"] == file_hash("controller_check.py")
            and controller["inspection"]["driver_sha256"] == file_hash("inspect_m3.py")
            and controller["inspection"]["manifest_sha256"] == module["build"]["manifest_sha256"]
            and controller["worker_report_sha256"] == module["worker"]["raw_sha256"], "controller and inspection")
    for profile, counts in (("module", (16, 49, 47)), ("core", (18, 51, 49)), ("json_core", (19, 73, 71))):
        r = m3["profiles"][profile]
        w = r["worker"]
        case = w["complete_compiler"]
        require(r["build"]["manifest_published"] and r["stop"]["status"] == "HOLD"
                and r["stop"]["controlled_interrupt_requested"] and not r["stop"]["manifest_published"]
                and r["build"]["manifest_sha256"] == w["manifest_sha256"]
                and (w["checks"], w["worker_calls"], w["tool_calls"]) == counts
                and set(w["tools"]) == tools - {"hia_inspect"} and w["status"].endswith("_PASS")
                and w["scope"]["object_only"] and not w["scope"]["default_selected"]
                and not w["scope"]["generated_object_invocations"] and case["all_original_function_bodies_retained"]
                and case["fresh_worker_request_replay_equal"] and case["complete_compiler_object_emitted"]
                and case["object_bytes"] == 629272 and case["native_target_executions"] == 0, profile)
        if profile != "module":
            test = r["test"]
            require(test["manifest_sha256"] == w["manifest_sha256"] and test["package_positives"] == 2
                    and test["package_rejections"] == 12 and test["native_cases"] == (3 if profile == "core" else 5),
                    "native controls " + profile)
    require(controller["accepted"] == controller["rejected"] == 2 * (1 + module["worker"]["tool_calls"])
            and controller["schema_calls"] == sum(controller["profiles"].values()) == 192
            and controller["tests"]["stdio"]["calls"] == 681 and not controller["whole_controller_qualified"]
            and not controller["system_installed"], "controller counts and scope")
    expected_manifest = {"schema": "hepta.hia.mcp.controller.v26", "files": controller["images"]}
    content = json.dumps(expected_manifest, sort_keys=True, separators=(",", ":")).encode() + b"\n"
    require(sha256(content).hexdigest() == controller["manifest_sha256"], "v26 manifest")
    for trace in controller["traces"].values():
        row, = [r for r in split.values() if r["source_sha256"] == trace["source_sha256"]]
        require(row["linked_image_sha256"] == trace["linked_image_sha256"] and trace["native_bridge_calls"] == 25
                and controller["images"][trace["file"]] == trace["sha256"], "G3 schema packing")
    loans = read("core-loan")
    require(loans["compiler_sha256"] == bootstrap["compiler_sha256"]
            and loans["cold_report_sha256"] == bootstrap["cold_sha256"]
            and loans["status"] == "CORE_LOAN_MODULES_POST_COLD_PASS"
            and len(loans["checks"]) == 9 and all(loans["checks"].values())
            and loans["tests"]["tests"] == loans["tests"]["discovered"] == 31
            and loans["tests"]["skips"] == loans["tests"]["failures"] == loans["tests"]["errors"] == 0
            and loans["qualification_wall_limit_seconds"] == 180 and loans["cleanup_wall_limit_seconds"] == 3
            and not loans["compiler_limits_changed"] and not loans["prototype_environment_used"], "core loans")
    variants = read("native-syntax")
    require(variants["hepta"] == HEPTA and variants["compiler"] == bootstrap["compiler_sha256"]
            and variants["entries"] == {k: census["entries"][k] for k in ("flat", "elf")}
            and variants["calls"] == 676 and variants["inputs"] == 338 and not variants["outputs_executed"]
            and variants["counts"] == {"identical_bytes": 326, "same_refusal": 12}
            and variants["changes"] == [], "native syntax comparison")
    for k, h in variants["scripts"].items():
        require(Path(k).name == k and file_hash(k) == h, "native syntax script")
    by_path = {row["path"]: row for row in census["rows"] if row["action"] == "assemble"}
    pairs, sources = [], []
    for name in sorted(short["rows"]):
        s, r = short["rows"][name], by_path[name]
        require(s["source_sha256"] == r["input_sha256"], name)
        value = r["sha256"] if r["status"] == "emitted" else r["exit"]
        pairs.append([name, s["source_sha256"], s["v2_sha256"], r["profile"], value, value])
        sources.append([name, s["source_sha256"], s["v2_sha256"], s["core"]])
    require(sha256(json.dumps(pairs, separators=(",", ":")).encode()).hexdigest()
            == variants["comparison_sha256"], "v2 machine results")
    counts = read("token-counts")
    require(counts["driver_sha256"] == file_hash("token_counts.py") and counts["hepta"] == HEPTA
            and counts["files"] == len(counts["counts"]) == len(sources)
            and counts["encodings"] == ["o200k_base", "cl100k_base"]
            and sha256(json.dumps(sources, separators=(",", ":")).encode()).hexdigest()
            == counts["population_sha256"], "token population")
    for i, encoding in enumerate(counts["encodings"]):
        samples = [r[i] for r in counts["counts"]]
        old_sum, new_sum = map(sum, zip(*samples, strict=True))
        require(all(a > b > 0 for a, b in samples) and counts["totals"][encoding] == {
            "v1": old_sum, "v2": new_sum, "reduction": (old_sum - new_sum) / old_sum,
            "fewer": len(samples), "more": 0, "equal": 0,
            "median_file_reduction": median((a - b) / a for a, b in samples)}, encoding)
    apple = read("ios")
    require(apple["hepta"] == HEPTA and apple["xcframework_sha256"] == file_hash("HIAScalars.xcframework.zip")
            and not apple["physical_device"] and not apple["simulator_booted"] and not apple["os_loader_exercised"]
            and len(apple["subjects"]) == 11, "XCFramework")
    for filename, h in apple["drivers"].items():
        require(Path(filename).name == filename and file_hash(filename) == h, "Apple script")
    for case, portable in zip(apple["subjects"], read("portable-objects")["fixtures"], strict=True):
        macos, = [v for v in portable["objects"] if v["target"] == "arm64-apple-macos13"]
        require(case["core"] == portable["core_sha256"] and case["v2"] == portable["source_sha256"]
                and case["name"] == portable["name"] and case["text_sha256"] == macos["text_sha256"],
                "Apple scalar identity")
    for ident, target in (("device", 2), ("simulator", 7)):
        image = apple["slices"][ident]
        require(image["platform"] == target and image["minimum"] == 16 << 16
                and image["gzip_sha256"] == file_hash("evidence/ios/" + ident + ".bin.gz")
                and image["returns_checked"] == sum(image["entries"].values()) == 868
                and image["entries"] == {x["name"]: x["cases"] for x in apple["subjects"]}, ident)
    windows = read("windows")
    require(windows["hepta"] == HEPTA and windows["driver_sha256"] == file_hash("windows_leaves.py")
            and windows["archive_sha256"] == file_hash("HIAScalars-win64.zip")
            and not windows["complete_abi_proved"] and not windows["windows_loader_exercised"]
            and not windows["host_execution"] and len(windows["images"]) == 11, "Windows leaves")
    with zipfile.ZipFile(ROOT / "HIAScalars-win64.zip") as bundle:
        require(len(bundle.infolist()) == len(windows["members"]) == 14 and all(
            sha256(bundle.read(k)).hexdigest() == h for k, h in windows["members"].items()), "DLL package")
    for w, case in zip(windows["images"], apple["subjects"], strict=True):
        require(w["core"] == case["core"] and w["v2_sha256"] == case["v2"]
                and w["symbol"] == case["name"] and w["cases"] == case["cases"]
                and w["coff_sha256"] == windows["members"][w["symbol"] + ".obj"]
                and w["proof"] == {"counterexample": "unsat", "flipped_bit": "sat"}, "selected PE rows")
    a, b = [r["images"] for r in bootstrap["generations"]]
    require(a[0] == a[1] == a[2] and b[0] != b[1] == b[2] and a[2] != b[2], "ET_EXEC generations")
    require(affine["negative"]["behavior_equivalence"] == "refuted" and
            affine["candidate"]["behavior_equivalence"] == "proved" and
            affine["outcome"] == "unchanged" and not affine["adoption_requested"], "affine control")
    objects = read("portable-objects")["fixtures"]
    mapping = {(p["name"], row["target"]): row["sha256"] for p in objects for row in p["objects"]}
    require(len(objects) == 11 and len(mapping) == 44 and all(
        p["hepta"] == HEPTA and p["driver_sha256"] == file_hash("portable_objects.py")
        for p in objects), "portable object bindings")
    proofs = [o["supplied_object_validation"] for p in objects for o in p["objects"]
              if o["supplied_object_validation"] is not None]
    require(len(proofs) == 22 and all(len(p["queries"]) == 5 and all(
        q["result"] == q["expected"] for q in p["queries"]) for p in proofs), "ARM scalar obligations")
    emulated, jni, aar = map(read, ("arm-emulated", "portable-jni", "aar-execution"))
    require(len(emulated["rows"]) == 22 and all(
        mapping[r["fixture"], r["target"]] == r["object_sha256"] for r in emulated["rows"]),
        "emulation objects")
    require(jni["fixture_map_sha256"] == emulated["fixture_map_sha256"]
            and jni["hepta"] == aar["hepta"] == HEPTA
            and jni["aar_sha256"] == aar["aar_sha256"] == file_hash("hia-scalars-arm64.aar"), "AAR")
    with zipfile.ZipFile(ROOT / "hia-scalars-arm64.aar") as archive:
        shared = archive.read("jni/arm64-v8a/libhia_scalars.so")
    require(sha256(shared).hexdigest() == jni["android_arm64"]["sha256"] == aar["so_sha256"], "JNI")
    for p, j, e in zip(objects, jni["entries"], aar["entries"], strict=True):
        android, = [o for o in p["objects"] if o["target"] == "aarch64-linux-android"]
        require(p["core_sha256"] == j["core"] and p["name"] == j["symbol"] == e["symbol"]
                and android["text_sha256"] == j["arm_text"] and j["method"] == e["method"], "JNI binding")
    word = read("linked-word")
    observed = json.loads((ROOT.parent / "hia_aarch64_word/observations.json").read_bytes())
    require(len(word["records"]) == 8 and word["linker"] == observed["linker"], "A64 input")
    for a, b in zip(word["records"], observed["observations"], strict=True):
        require(all(a[k] == b[k] for k in ("core", "object", "linked_text", "kind", "read", "write"))
                and a["opposite_endian_control"] == "sat" and len(a["counterexample_queries"]) == 4
                and set(a["counterexample_queries"].values()) == {"unsat"}, "linked A64 results")
    return {"consistency_only": True, "performance": performance(), "syntax_bytes": short["totals"],
            "native_census": census["counts"], "schema_calls": controller["schema_calls"],
            "source_files": len(new), "portable_objects": len(mapping), "runtime": RUNTIME, "hepta": HEPTA}


if __name__ == "__main__":
    print(json.dumps(check(), sort_keys=True, indent=2))
