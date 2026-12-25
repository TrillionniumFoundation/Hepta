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
    pair = read("agent-pair")
    require(pair["driver_sha256"] == file_hash("agent_pair.py") and pair["hepta"] == HEPTA
            and pair["semantic_calls"] == 32 and pair["mapped_nodes"] == 14
            and pair["objective"] == "artifact_bytes" and pair["outcome"] == "unchanged"
            and not pair["adopted"] and not pair["net_benefit_proved"] and pair["complete"]
            and pair["workload_cases"] == 256 and pair["installation"]["catalog_sha256"]
            == "61325aadc2fa6740c84037227c9410f5e299267d908cfbbd0be6b05eedfbfbf8",
            "eleven-tool plan run")
    require(set(pair["outputs"]) == {"baseline_native", "candidate_native", "baseline_vm", "candidate_vm"}
            and set(pair["outputs"].values()) == {sha256(bytes((i + 7) % 256 for i in range(256))).hexdigest()}
            and len(pair["checks"]) == 6 and all(x["status"] == "proved" for x in pair["checks"].values())
            and sum(x["claim"] == "encoding_check" for x in pair["checks"].values()) == 4
            and pair["checks"]["verified"]["claim"] == "core_admission"
            and pair["checks"]["plan4check"]["claim"] == "lowering_refinement", "explicit plan checks")
    for obj, lib, size, length in (("emitObj", "defaultShared", 976, 197),
                                   ("plannedObj", "plannedShared", 952, 170)):
        obj_row, lib_row = [pair["products"][tag] for tag in (obj, lib)]
        require(obj_row["artifact_sha256"] == obj_row["object_sha256"] == lib_row["object_sha256"]
                and obj_row["artifact_bytes"] == size and lib_row["artifact_bytes"] == 13720
                and obj_row["machine_text_bytes"] == lib_row["machine_text_bytes"] == length
                and obj_row["machine_text_sha256"] == lib_row["machine_text_sha256"], "linked explicit plan")
    gates = read("timed-proofs")
    require(gates["hepta"] == HEPTA and gates["driver_sha256"] == file_hash("proof_results.py"), "Lean")
    use = gates["gates"]["call_return_composition"]
    require(use["passed"] and not use["claims"]["receipt_authorizes_execution"]
            and not use["claims"]["whole_language_soundness_proved"]
            and len(use["cases"]) == 3, "composition scope")
    root = ROOT.parent.parent
    for case in use["cases"]:
        require(case["kernel_checked"] and not case["process"]["timed_out"] and case["process"]["returncode"] == 0
                and case["source_sha256"] == file_hash(root / case["source"]), "composition")
    serial = read("witness")
    threaded = read("witness-parallel")
    counts = {"linear_callee_memory_events": 234, "branch_callee_memory_events": 234, "nested_memory_events": 233}
    require(threaded["jobs"] == 6 and threaded["elab_async"], "threaded diagnostic")
    for run, script in ((serial, "witness_diagnostic.py"), (threaded, "witness_parallel.py")):
        require(run["hepta"] == HEPTA and run["driver_sha256"] == file_hash(script)
                and run["lean_sha256"] == gates["lean_binary_sha256"] and run["diagnostic_stack_kib"] == 65536
                and run["diagnostic_only"] and not run["release_gate_satisfied"] and set(run["cases"]) == set(counts),
                "diagnostic scope")
        for name, row in run["cases"].items():
            original = gates["gates"][name]
            require(not original["passed"] and original["timed_out"] and row["original_timeout"]
                    and original["first_failed_case"] == 0 and original["failure_kind"] == "case_deadline"
                    and original["failed_process_sha256"] == row["original_process_sha256"]
                    and original["source_sha256"] == row["witness_sha256"]
                    and original["case_deadline_seconds"] == row["original_deadline_seconds"] == 60
                    and row["separate_wall_seconds"] > 60 and row["checked_queries"] == counts[name]
                    and row["returncode"] == 0 and row["axioms"] == ["Classical.choice", "Quot.sound", "propext"]
                    and row["source_sha256"] == file_hash(root / row["source"])
                    and row["output_sha256"] == serial["cases"][name]["output_sha256"], "same witness " + name)
    layout = read("layout-depths")
    require(layout["driver_sha256"] == file_hash("agent_depths.py")
            and layout["pair_sha256"] == file_hash("agent_pair.py") and layout["hepta"] == HEPTA
            and [r["degree"] for r in layout["depths"]] == list(range(8, 65, 8)), "local layout sequence")
    for row in layout["depths"]:
        degree = row["degree"]
        base, proposal = row["default"], row["explicit"]
        values = bytearray()
        for x in range(256):
            acc = 7
            for step in range(1, degree + 1):
                acc = (acc * x + 7 + step) & 255
            values.append(acc)
        require(base["checks"] == proposal["checks"] == 256
                and base["outputs"] == proposal["outputs"] == sha256(values).hexdigest()
                and base["text"] > proposal["text"] and base["object"] > proposal["object"]
                and base["shared"] - proposal["shared"] == (4096 if degree == 48 else 0),
                "layout and native math " + str(degree))
    selected = layout["depths"][5]
    follow = read("agent-poly48")
    require(follow["degree"] == selected["degree"] == 48 and pair["degree"] == 0
            and follow["core_sha256"] == selected["core_sha256"]
            and follow["source_sha256"] == selected["input_sha256"]
            and all(follow[k] == pair[k] for k in ("driver_sha256", "installation", "semantic_calls",
                    "hepta", "checks", "complete", "workload_cases", "objective", "adopted", "net_benefit_proved"))
            and follow["outcome"] == "improved" and set(follow["outputs"]) == set(pair["outputs"])
            and set(follow["outputs"].values()) == {selected["default"]["outputs"]}, "selected degree 48")
    for row, obj, lib in (("default", "emitObj", "defaultShared"), ("explicit", "plannedObj", "plannedShared")):
        small = selected[row]
        o, s = (follow["products"][k] for k in (obj, lib))
        require(o["artifact_sha256"] == small["object_sha256"] == s["object_sha256"]
                and o["machine_text_bytes"] == small["text"] == s["machine_text_bytes"]
                and o["artifact_bytes"] == small["object"] and s["artifact_sha256"] == small["shared_sha256"]
                and s["artifact_bytes"] == small["shared"], "same object and library " + row)
    second = read("controller-replay")
    require(all(second[k] == controller[k] for k in ("driver_sha256", "images", "manifest_sha256",
                "schema_calls", "tools", "accepted", "rejected", "profiles", "hepta"))
            and second["worker_report_sha256"] != controller["worker_report_sha256"]
            and not second["system_installed"] and not second["default_changed"], "new controller replay")
    original = read("original-package")
    package = read("package-readmission")
    require(package["hepta"] == original["hepta"] == HEPTA
            and package["observer_sha256"] == file_hash("package_admission_check.py")
            and package["original_status"] == original["status"] == "CURRENT_MCP_THREE_NATIVE_ELFS_ASSEMBLED_UNEXECUTED"
            and original["admission_source"] == "original_packer" and original["packers_execute_actual_admitted_HIA"]
            and original["all_160_predecessor_calls_admitted"] and original["complete_word64_object_origin_admitted"]
            and all(original[k] == package[k] for k in ("roles", "manifest_sha256", "package_report_sha256",
                    "lineage_sha256", "products", "all_62_complete_sources_admitted", "complete_native_call_count"))
            and package["roles"] == 64 and original["unique_sources"] == len(package["reports"]) == 62
            and package["all_62_complete_sources_admitted"] and package["consumer_calls"] == 620
            and package["bridge_calls"] == 1550 and package["complete_native_call_count"] == 35,
            "package preparation and physical admission")
    for facts in (package, original):
        require(not any(facts[k] for k in ("whole_product_native_complete", "target_services_executed",
                    "ordinary_selection_changed", "full_cold_qualification_passed")), "assembly only")
    for path, rec in package["reports"].items():
        require(rec["source_sha256"] == file_hash(root / path), "actual package source " + path)
    timed = read("admission-cost")
    schedule = read("admission-schedule")
    parallel = read("parallel-modules")
    require(parallel["driver_sha256"] == file_hash("admission_all.py") and parallel["hepta"] == HEPTA
            and parallel["concurrency"] == 4 and parallel["worker_wall_ns"] > 0
            and not parallel["complete_admission"] and not parallel["packer_executed"]
            and not parallel["production_activated"] and set(parallel["modules"]) == set(package["reports"])
            and parallel["package_report_sha256"] == package["package_report_sha256"]
            and parallel["lineage_sha256"] == package["lineage_sha256"]
            and timed["input_sha256"] == schedule["manifest_sha256"] == parallel["manifest_sha256"]
            == package["manifest_sha256"], "parallel path")
    for name, count in (("bridge", 4), ("audit", 27), ("service", 4)):
        row = package["products"][name]
        require(row["complete_native_call_count"] == count
                and parallel["modules"][row["packer_source"]] == row["packer_image_sha256"]
                and parallel["products"][name] == row["sha256"], name)
    require(timed["experiment_only"] and timed["driver_sha256"] == file_hash("admission_cost.py")
            and timed["source_sha256"] == package["reports"][timed["role"]]["source_sha256"]
            and len(timed["events"]["context"]) == 21 and len(timed["events"]["tree"]) == 68
            and 0 < sum(r["wall_ns"] for r in timed["events"]["context"]) < timed["one_role"]["wall_ns"],
            "per-role measurement")
    require(schedule["driver_sha256"] == file_hash("admission_schedule.py") and schedule["experimental"]
            and schedule["roles"] == [0, 20, 40, 61] and [x["jobs"] for x in schedule["runs"]] == [1, 4],
            "schedule selection")
    for run in schedule["runs"]:
        require(run["wall_ns"] > 0 and len(run["records"]) == 4, "timed run")
        for index, row in zip(schedule["roles"], run["records"], strict=True):
            path = sorted(package["reports"])[index]
            source = package["reports"][path]
            require(row["role"] == path and row["source_sha256"] == source["source_sha256"]
                    and row["source_record"] == source["consumer_report_sha256"]
                    and row["bridge_record"] == source["bridge_report_sha256"]
                    and row["counts"] == {"context": 21, "tree": 68}
                    and row["image_sha256"] == parallel["modules"][path], "same timed role")
    baseline = read("discovery-original")
    for service, source, receipt in ((baseline, "original_packer", "original-package"),
                                     (read("discovery"), "independent_readmission", "package-readmission")):
        require(service["hepta"] == HEPTA and service["driver_sha256"] == file_hash("service_discovery.py")
                and service["admission_source"] == source
                and service["package_admission_sha256"] == file_hash("evidence/" + receipt + ".json")
                and service["service_sha256"] == package["products"]["service"]["sha256"]
                and service["catalog_sha256"] == file_hash(catalog_path)
                and service["controller_fixture_sha256"] == baseline["controller_fixture_sha256"]
                and service["jobs_dispatched"] == service["valid_hia_tool_calls"] == 0
                and service["local_tool_calls"] == 6 and service["hia_refusal_calls"] == 12
                and not any(service[k] for k in ("ssh_exercised", "production_activated",
                                                "full_cold_qualification_passed")), "service scope")
        bad, first, restart, invalid = service["cases"]
        require(bad["exit"] == 65 and bad["stdout_sha256"] == sha256(b"").hexdigest()
                and bad["audit_execs"] == bad["local_socket_pairs"] == 0
                and first["stdout_sha256"] == restart["stdout_sha256"]
                and invalid["code"] == -32602 and set(invalid["refusals"]) == tools
                and invalid["local_socket_pairs"] == 1, "pin, restart and required fields")
        for row in (first, restart):
            require(row["matching_hia_schemas"] == 12 and row["version"] == "2025-06-18"
                    and set(row["tools"]) == tools.union({"usage_stats", "request_archive", "request_history"})
                    and row["local_socket_pairs"] == 3, "same visible tools")
        for row, old in zip(service["cases"], baseline["cases"], strict=True):
            require(not row["external_connections"] and row["stderr_bytes"] == 0
                    and row["stdout_sha256"] == old["stdout_sha256"] and row["test"] == old["test"]
                    and (row is bad or (row["audit_execs"] == 1 and row["exit"] == 0)), "same local results")
    rewrite = read("rewrite")
    require(rewrite["hepta"] == HEPTA and rewrite["installation"] == pair["installation"]
            and rewrite["driver_sha256"] == file_hash("polynomial_rewrite.py")
            and rewrite["complete"] and not rewrite["adopted"] and not rewrite["net_benefit_proved"]
            and rewrite["outcome"] == "improved" and rewrite["metric"] == "artifact_bytes"
            and rewrite["inputs"] == 256 and rewrite["core"][0] == follow["core_sha256"]
            and len(rewrite["coefficients"]) == 10, "bounded mathematical rewrite")
    require({r["claim"] for r in rewrite["checks"]} == {"core_admission", "behavior_equivalence", "encoding_check"}
            and all(r["status"] == "proved" and not r["global_safety_proved"]
                    and not r["execution_authority_granted"] for r in rewrite["checks"]), "rewrite scope")
    outputs = bytearray()
    for x in range(256):
        direct = sum(c * pow(x, 48 - i, 256) for i, c in enumerate(range(7, 56))) % 256
        reduced = sum(c * pow(x, 9 - i, 256) for i, c in enumerate(rewrite["coefficients"])) % 256
        require(direct == reduced, "polynomial identity")
        outputs.append(direct)
    require(set(rewrite["outputs"]) == set(pair["outputs"]) and set(rewrite["outputs"].values())
            == {sha256(outputs).hexdigest()} == {rewrite["correctness"]} == set(follow["outputs"].values()),
            "native and VM results")
    count = 250000
    ends = {}

    def ending(seed):
        if seed in ends:
            return ends[seed]
        x = seed
        for step in range(count):
            x = outputs[(x + step) % 256]
        ends[seed] = x
        return x

    eight = {p + "_" + k for p in ("long", "short") for k in ("canonical", "explicit", "cpp", "rust")}
    twelve = eight.union({"leaf_chain", "leaf_split", "split_cpp", "split_rust"})
    stable = []
    for start, arms in ((4701, eight), (4721, twelve)):
        products = None
        for seed in range(start, start + 3):
            run = read("poly-" + str(seed))
            require(run["seed"] == seed and run["hepta"] == HEPTA
                    and run["outputs_sha256"] == rewrite["correctness"] and run["cases_per_arm"] == 256
                    and run["calls_per_sample"] == count and len(run["samples"]) == 24
                    and all(file_hash(path) == h for path, h in run["sources"].items()), "polynomial timing")
            if products is None:
                products = run["products"]
            require(run["products"] == products and set(products) == arms, "same executable set")
            for label, expected_core in zip(("long", "short"), rewrite["core"], strict=True):
                built = products[label + "_canonical"]
                live = rewrite["products"][label]
                require(built["core_sha256"] == expected_core == live["core_sha256"]
                        and products[label + "_explicit"]["core_sha256"] == expected_core
                        and built["object_sha256"] == live["object_sha256"]
                        and built["sha256"] == live["artifact_sha256"]
                        and built["library_bytes"] == live["artifact_bytes"]
                        and built["text_bytes"] == live["machine_text_bytes"], "same online and local products")
            if start == 4721:
                require(run["leaf_loaded_before_after"] and not run["whole_image_proved"]
                        and not run["default_changed"], "leaf boundaries")
                for variant in ("leaf_chain", "leaf_split"):
                    require(products[variant]["coefficient_control_rejected"]
                            and products[variant]["core_sha256"] == rewrite["core"][1], "coefficient controls")
                stable.extend(r["ns"] for r in run["samples"])
            for sample in run["samples"]:
                require(len(sample["order"]) == len(arms) and set(sample["order"]) == set(sample["ns"]) == arms
                        and all(type(t) is int and t > 0 for t in sample["ns"].values())
                        and 0 <= sample["seed"] < 256 and sample["last"] == ending(sample["seed"]), "timed outputs")
            for pos in range(len(arms)):
                require(all(sum(row["order"][pos] == name for row in run["samples"]) == 24 // len(arms)
                            for name in arms), "balanced order")
    polynomial_results = {"median_ns": {k: median(t[k] for t in stable) / count for k in sorted(twelve)},
                          "paired_wins": {k: sum(row["leaf_split"] < row[k] for row in stable)
                                          for k in ("split_cpp", "split_rust")},
                          "pairs": len(stable)}
    layout = read("layout-depths")
    require(layout["driver_sha256"] == file_hash("agent_depths.py")
            and layout["pair_sha256"] == file_hash("agent_pair.py") and layout["hepta"] == HEPTA
            and [r["degree"] for r in layout["depths"]] == list(range(8, 65, 8)), "local layout sequence")
    for row in layout["depths"]:
        degree = row["degree"]
        base, proposal = row["default"], row["explicit"]
        values = bytearray()
        for x in range(256):
            acc = 7
            for step in range(1, degree + 1):
                acc = (acc * x + 7 + step) & 255
            values.append(acc)
        require(base["checks"] == proposal["checks"] == 256
                and base["outputs"] == proposal["outputs"] == sha256(values).hexdigest()
                and base["text"] > proposal["text"] and base["object"] > proposal["object"]
                and base["shared"] - proposal["shared"] == (4096 if degree == 48 else 0),
                "layout and native math " + str(degree))
    selected = layout["depths"][5]
    follow = read("agent-poly48")
    require(follow["degree"] == selected["degree"] == 48 and pair["degree"] == 0
            and follow["core_sha256"] == selected["core_sha256"]
            and follow["source_sha256"] == selected["input_sha256"]
            and all(follow[k] == pair[k] for k in ("driver_sha256", "installation", "semantic_calls",
                    "hepta", "checks", "complete", "workload_cases", "objective", "adopted", "net_benefit_proved"))
            and follow["outcome"] == "improved" and set(follow["outputs"]) == set(pair["outputs"])
            and set(follow["outputs"].values()) == {selected["default"]["outputs"]}, "selected degree 48")
    for row, obj, lib in (("default", "emitObj", "defaultShared"), ("explicit", "plannedObj", "plannedShared")):
        small = selected[row]
        o, s = (follow["products"][k] for k in (obj, lib))
        require(o["artifact_sha256"] == small["object_sha256"] == s["object_sha256"]
                and o["machine_text_bytes"] == small["text"] == s["machine_text_bytes"]
                and o["artifact_bytes"] == small["object"] and s["artifact_sha256"] == small["shared_sha256"]
                and s["artifact_bytes"] == small["shared"], "same object and library " + row)
    second = read("controller-replay")
    require(all(second[k] == controller[k] for k in ("driver_sha256", "images", "manifest_sha256",
                "schema_calls", "tools", "accepted", "rejected", "profiles", "hepta"))
            and second["worker_report_sha256"] != controller["worker_report_sha256"]
            and not second["system_installed"] and not second["default_changed"], "new controller replay")
    original = read("original-package")
    package = read("package-readmission")
    require(package["hepta"] == original["hepta"] == HEPTA
            and package["observer_sha256"] == file_hash("package_admission_check.py")
            and package["original_status"] == original["status"] == "CURRENT_MCP_THREE_NATIVE_ELFS_ASSEMBLED_UNEXECUTED"
            and original["admission_source"] == "original_packer" and original["packers_execute_actual_admitted_HIA"]
            and original["all_160_predecessor_calls_admitted"] and original["complete_word64_object_origin_admitted"]
            and all(original[k] == package[k] for k in ("roles", "manifest_sha256", "package_report_sha256",
                    "lineage_sha256", "products", "all_62_complete_sources_admitted", "complete_native_call_count"))
            and package["roles"] == 64 and original["unique_sources"] == len(package["reports"]) == 62
            and package["all_62_complete_sources_admitted"] and package["consumer_calls"] == 620
            and package["bridge_calls"] == 1550 and package["complete_native_call_count"] == 35,
            "package preparation and physical admission")
    for facts in (package, original):
        require(not any(facts[k] for k in ("whole_product_native_complete", "target_services_executed",
                    "ordinary_selection_changed", "full_cold_qualification_passed")), "assembly only")
    for path, rec in package["reports"].items():
        require(rec["source_sha256"] == file_hash(root / path), "actual package source " + path)
    timed = read("admission-cost")
    schedule = read("admission-schedule")
    parallel = read("parallel-modules")
    require(parallel["driver_sha256"] == file_hash("admission_all.py") and parallel["hepta"] == HEPTA
            and parallel["concurrency"] == 4 and parallel["worker_wall_ns"] > 0
            and not parallel["complete_admission"] and not parallel["packer_executed"]
            and not parallel["production_activated"] and set(parallel["modules"]) == set(package["reports"])
            and parallel["package_report_sha256"] == package["package_report_sha256"]
            and parallel["lineage_sha256"] == package["lineage_sha256"]
            and timed["input_sha256"] == schedule["manifest_sha256"] == parallel["manifest_sha256"]
            == package["manifest_sha256"], "parallel path")
    for name, count in (("bridge", 4), ("audit", 27), ("service", 4)):
        row = package["products"][name]
        require(row["complete_native_call_count"] == count
                and parallel["modules"][row["packer_source"]] == row["packer_image_sha256"]
                and parallel["products"][name] == row["sha256"], name)
    require(timed["experiment_only"] and timed["driver_sha256"] == file_hash("admission_cost.py")
            and timed["source_sha256"] == package["reports"][timed["role"]]["source_sha256"]
            and len(timed["events"]["context"]) == 21 and len(timed["events"]["tree"]) == 68
            and 0 < sum(r["wall_ns"] for r in timed["events"]["context"]) < timed["one_role"]["wall_ns"],
            "per-role measurement")
    require(schedule["driver_sha256"] == file_hash("admission_schedule.py") and schedule["experimental"]
            and schedule["roles"] == [0, 20, 40, 61] and [x["jobs"] for x in schedule["runs"]] == [1, 4],
            "schedule selection")
    for run in schedule["runs"]:
        require(run["wall_ns"] > 0 and len(run["records"]) == 4, "timed run")
        for index, row in zip(schedule["roles"], run["records"], strict=True):
            path = sorted(package["reports"])[index]
            source = package["reports"][path]
            require(row["role"] == path and row["source_sha256"] == source["source_sha256"]
                    and row["source_record"] == source["consumer_report_sha256"]
                    and row["bridge_record"] == source["bridge_report_sha256"]
                    and row["counts"] == {"context": 21, "tree": 68}
                    and row["image_sha256"] == parallel["modules"][path], "same timed role")
    baseline = read("discovery-original")
    for service, source, receipt in ((baseline, "original_packer", "original-package"),
                                     (read("discovery"), "independent_readmission", "package-readmission")):
        require(service["hepta"] == HEPTA and service["driver_sha256"] == file_hash("service_discovery.py")
                and service["admission_source"] == source
                and service["package_admission_sha256"] == file_hash("evidence/" + receipt + ".json")
                and service["service_sha256"] == package["products"]["service"]["sha256"]
                and service["catalog_sha256"] == file_hash(catalog_path)
                and service["controller_fixture_sha256"] == baseline["controller_fixture_sha256"]
                and service["jobs_dispatched"] == service["valid_hia_tool_calls"] == 0
                and service["local_tool_calls"] == 6 and service["hia_refusal_calls"] == 12
                and not any(service[k] for k in ("ssh_exercised", "production_activated",
                                                "full_cold_qualification_passed")), "service scope")
        bad, first, restart, invalid = service["cases"]
        require(bad["exit"] == 65 and bad["stdout_sha256"] == sha256(b"").hexdigest()
                and bad["audit_execs"] == bad["local_socket_pairs"] == 0
                and first["stdout_sha256"] == restart["stdout_sha256"]
                and invalid["code"] == -32602 and set(invalid["refusals"]) == tools
                and invalid["local_socket_pairs"] == 1, "pin, restart and required fields")
        for row in (first, restart):
            require(row["matching_hia_schemas"] == 12 and row["version"] == "2025-06-18"
                    and set(row["tools"]) == tools.union({"usage_stats", "request_archive", "request_history"})
                    and row["local_socket_pairs"] == 3, "same visible tools")
        for row, old in zip(service["cases"], baseline["cases"], strict=True):
            require(not row["external_connections"] and row["stderr_bytes"] == 0
                    and row["stdout_sha256"] == old["stdout_sha256"] and row["test"] == old["test"]
                    and (row is bad or (row["audit_execs"] == 1 and row["exit"] == 0)), "same local results")
    second_gate = read("timed-proofs-second")
    require(all(second_gate[k] == gates[k] for k in ("driver_sha256", "hepta", "lean_binary_sha256"))
            and set(second_gate["gates"]) == set(gates["gates"]), "two pinned hosts")
    for name, size in (("linear_callee_memory_events", 27), ("branch_callee_memory_events", 34),
                       ("nested_memory_events", 24)):
        gate = second_gate["gates"][name]
        require(gate["passed"] and gate["case_deadline_seconds"] == 60 and len(gate["cases"]) == 3
                and gate["negative_controls"] == size == len(set(gate["control_labels"]))
                and gate["profile"] == gates["gates"][name]["profile"]
                and gate["cases"][0]["witness_sha256"] == serial["cases"][name]["witness_sha256"]
                and all(item["queries"] == counts[name] and item["kernel_checked"]
                        and 0 < item["kernel_seconds"] <= 60 for item in gate["cases"]), "second host " + name)
    current = second_gate["gates"]["call_return_composition"]
    require(current["passed"] and current["claims"] == use["claims"], "composition second run")
    for left, right in zip(use["cases"], current["cases"], strict=True):
        require(all(left[k] == right[k] for k in left if k != "process")
                and right["process"]["returncode"] == 0 and not right["process"]["timed_out"], "composition rerun")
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
            "polynomial": polynomial_results, "native_census": census["counts"], "schema_calls": controller["schema_calls"],
            "source_files": len(new), "portable_objects": len(mapping), "runtime": RUNTIME, "hepta": HEPTA}


if __name__ == "__main__":
    print(json.dumps(check(), sort_keys=True, indent=2))
