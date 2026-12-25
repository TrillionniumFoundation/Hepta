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


def check_m3_worker(m3, scalar, tools, catalog_path):
    r = read("mcp-m3")
    local = m3["profiles"]["json_core"]["worker"]
    require(r["hepta"] == HEPTA and r["runtime"] == RUNTIME and r["status"] == "PASS"
            and r["runtime_binary_sha256"] == scalar["runtime_binary_sha256"]
            and r["manifest_sha256"] == local["manifest_sha256"]
            and r["catalog_sha256"] == file_hash(catalog_path)
            and r["reducer_sha256"] == file_hash("mcp_m3_summary.py")
            and r["environment_profile"] == "private-local-ssh-v1"
            and r["raw_report_sha256"] == "79dab90714221ec4d81b412ebe3a4525ee95e02099a7354b5e97266665fa7d61"
            and r["raw_journal_sha256"] == "70823bc69174d16ea2033ea9503e75c9204e75fc292a5ca999266121c56e4052",
            "M3 runtime or local Worker binding")
    require(len(r["checks"]) == 30 and all(x is True for x in r["checks"].values())
            and r["calls"] == sum(r["by_tool"].values()) == 155
            and (r["by_tool"]["hia_read"], r["by_tool"]["hia_emit"]) == (104, 11)
            and set(r["by_tool"]) == tools - {"hia_inspect"}
            and r["owner_responses"] == {"process_list": 43, "process_read": 35, "process_status": 157}
            and r["session_exit_codes"] == [0, 0, 0] and r["cleanup_errors"] == 0
            and r["final_tracked_successes"] == 32, "M3 calls, accounting and cleanup")
    s = r["scope"]
    require(s["object_only"] and s["generation"] == 3 and s["development_only"]
            and s["generational_native_json_core_composition_selected"] and s["generated_object_invocations"] == 0
            and all(s[k] is False for k in ("production_deployed", "default_profile_changed",
                "independent_refinement_proved", "full_cold_qualification_passed", "fresh_replay_is_new_codegen",
                "copied_state_grants_execution_authority")), "M3 visibility and object-only scope")
    rows = r["subjects"]
    require(set(rows) == {"complete", "word", "word-fresh-refusals"}, "M3 subject list")
    for name, row in rows.items():
        complete = name == "complete"
        expected = ("f84ed62f275337a0aad8d69a4216116efb6791147b468d9f04f69d2f11f344f6" if complete
                    else "6af2c2c76e9db504a7545068e84e25592cd984ecfae55b0e587cd79c00503b99")
        require(row["backend"] == "hia-selfhost" and row["generated_object_invocations"] == 0
                and row["object_sha256"] == expected and row["actual_file_matches_receipt"] is True
                and row["object_bytes"] == (local["complete_compiler"]["object_bytes"] if complete else 7496),
                "M3 object or scope")
        if name in ("word", "complete"):
            for phase in ("controller_restart", "fresh_worker"):
                require(row[phase] == {"same_owner": phase == "controller_restart",
                    "exact_response_equal": True, "exact_worker_receipt_equal": True,
                    "new_codegen_claimed": False}, "M3 replay identities")
    word = rows["word"]
    fresh = rows["word-fresh-refusals"]
    require(all(fresh[k] == word[k] for k in fresh)
            and rows["complete"]["canonical_core_bytes"] == local["complete_compiler"]["canonical_core_bytes"],
            "M3 full Core and independent refusal subject")
    require(set(r["refusal_phases"]) == {"initial_context", "fresh_worker"}, "M3 phases")
    for x in r["refusal_phases"].values():
        codes = {k: "E_HIA_MODULE_V9_PROFILE" for k in (
            "object_execution", "hia_slot_status", "hia_rollback", "hia_adopt")}
        codes.update(shared="E_HIA_SELFHOST_PROFILE", stale_backend="E_HIA_PROFILE_STALE",
                     unissued_backend="E_HIA_PROFILE")
        require(x["codes"] == codes and not x["old_context_renewed"]
                and 0 < int(x["context_elapsed_ns"]) < 600_000_000_000
                and all(x[k] == word[k] for k in ("canonical_core_sha256", "object_sha256",
                    "generated_object_invocations")), "M3 timely refusal boundary")
    return {"calls": r["calls"], "checks": len(r["checks"]), "invocations": s["generated_object_invocations"]}


def check_test_apk(jni, shared):
    a, b = map(read, ("android-apk", "android-apk-rebuild"))
    require(set(a) == set(b) and {k for k in a if a[k] != b[k]} == {"apk_sha256"}
            and a["test_only"] is True and a["permission_count"] == 0 and a["abi"] == "arm64-v8a"
            and a["checked_signatures"] == ["v2", "v3"] and a["installer_tested"] is False
            and a["android_execution_observed"] is False and a["min_api"] == 24 and a["target_api"] == 35
            and a["aligned_unsigned_sha256"] == "b6c58326473452b4a09cdb8a81570f7d996e400f580045f77308976fef7d3a31",
            "test APK repeated build or scope")
    raw = (ROOT / "HIA-ScalarCheck-arm64-test.apk").read_bytes()
    require(len(raw) == a["apk_bytes"] and sha256(raw).hexdigest() == a["apk_sha256"]
            and a["driver_sha256"] == file_hash("android_check_apk.py")
            and a["activity_sha256"] == file_hash("ScalarCheck.java")
            and a["aar_sha256"] == jni["aar_sha256"], "test APK binding")
    image = "lib/arm64-v8a/libhia_scalars.so"
    with zipfile.ZipFile(ROOT / "HIA-ScalarCheck-arm64-test.apk") as z:
        item = z.getinfo(image)
        start = item.header_offset
        offset = start + 30 + sum(int.from_bytes(raw[start + i:start + i + 2], "little") for i in (26, 28))
        require(sorted(z.namelist()) == ["AndroidManifest.xml", "classes.dex", image]
                and item.compress_type == zipfile.ZIP_STORED and offset == a["image_offset"] and offset % 16384 == 0
                and shared == z.read(image) == raw[offset:offset + len(shared)]
                and sha256(shared).hexdigest() == a["image_sha256"]
                and sha256(z.read("classes.dex")).hexdigest() == a["dex_sha256"]
                and sha256(z.read("AndroidManifest.xml")).hexdigest() == a["binary_manifest_sha256"],
                "test APK container and library")
    return {"bytes": len(raw), "image_offset": offset, "device_execution": False}


def check_shared_call(census):
    from collections import Counter
    pin = "31ee3bf8893e77efc850dc32b4e14b85afbb7fac"
    runtime = "09a1ec15001c5caf8fa30eefa3f2f305df301736"
    compiler = "cc1db1d9129abef63c5e5690f4f8edd1e2e2cc3fd74df5c0b037ad9df59c2638"
    src = "examples/hia_bootstrap/selfhost.hepta"
    compat, trial, cold = (read(k) for k in ("native-compat", "shared-generation", "shared-cold"))
    raw, cases, run = (read(k) for k in ("shared-raw", "shared-census", "shared-execution"))
    guard, pair = read("shared-guards"), read("shared-pair")
    require(compat["driver_sha256"] == file_hash("native_compat.py")
            and compat["hepta"] == trial["hepta"] == cases["hepta"] == run["hepta"] == HEPTA
            and compat["census_sha256"] == file_hash("evidence/native-census.json") == cases["raw_manifest"]
            and compat["hosted_import"] is True and compat["generated_code_executed"] is False
            and cases["adapter_manifest"] == file_hash("evidence/native-compat.json")
            and run["census"] == file_hash("evidence/shared-census.json")
            and run["observer"] == file_hash(ROOT.parents[1] / "tools/hia_selfhost_exports_child.py")
            and cases["generated_objects_executed"] is False and run["general_safety_proved"] is False,
            "original inputs and hosted import")
    for summary, driver in ((trial, "trial"), (cases, "cases"), (run, "execution"), (guard, "guards")):
        require(summary["driver"] == file_hash("shared_call_" + driver + ".py"), "shared call " + driver)
    old = {r["path"]: r for r in census["rows"]}
    failed = {r["path"]: r for r in compat["rows"]}
    require(set(failed) == {k for k, r in old.items() if r["status"] == "rejected"}
            and len(failed) == len(compat["rows"]) == compat["raw_failures_retained"] == 49
            and Counter(r["status"] for r in failed.values()) == compat["counts"] ==
            {"native-reproduced": 27, "native-refused": 14, "no-public-scalar": 2, "separate-modules": 6},
            "all 49 original refusals")
    for k, r in failed.items():
        require(r["raw"] == old[k]["input_sha256"] and r["original_exit"] == old[k]["exit"] == 2, k)
    require(trial["regenerated_b3"] is True and trial["installed"] is trial["qualified_as_default"] is False
            and trial["baseline_source"] == old[src]["input_sha256"]
            and trial["b3"] == old[src]["sha256"] == census["compiler"]
            and trial["sizes"] == {"blocks": 1522, "functions": 126, "ops": 8109}
            and trial["chain"] == [{"compiled_by": previous, "sha256": compiler,
                "input_sha256": trial["candidate_source"], "size": 630975}
                for previous in (trial["b3"], compiler, compiler)], "new fixed point")
    require(cold["hepta"] == raw["hepta"] == guard["hepta"] == pair["hepta_source_sha"] == pin
            and cold["status"] == "COLD_SELFHOST_REPLAY_PASS" and cold["cleanup_complete"] is True
            and cold["nested_status"] == "SELF_HOSTED_FIXED_CORE_PASS" and cold["nested_true"] == 5173
            and len(cold["checks"]) == 11 and all(v is True for v in cold["checks"].values())
            and len(set(cold["new_checks"])) == 16 and cold["manifest_entries_matched"] == 2066
            and cold["source_sha256"] == trial["candidate_source"] == cold["changed_files"][src]
            and cold["raw_report_sha256"] == "5c63d34d5951e279ff1d8a480c0e49c5c724f5264e7342ccedd6c641549e885b"
            and cold["nested_report_sha256"] == "d93a57fa00aeab9d69d8ffdcabe86f2b9ce4c122db54015b5fcc7361d0402ead"
            and cold["qualification_wall_limit_seconds"] == 180 and cold["cleanup_wall_limit_seconds"] == 3
            and 0 < cold["wall_elapsed_ns"] < 180 * 10**9
            and cold["generation_sha256"] == [compiler] * 3, "fresh cold chain")
    m1, m2, m3 = cold["modified_generation_sha256"]
    require(m1 != m2 == m3 != compiler and m1 != compiler and cold["claims"]["modified_own_source_rebuilt"]
            and not any(cold["claims"][k] for k in ("whole_HIA_language_self_hosted",
                "compiler_correctness_formally_proved", "python_parser_or_codegen_in_successor_compilation",
                "precompiled_successor_blob_used", "external_assembler_in_successor_compilation",
                "external_linker_in_flat_bootstrap_chain")), "modified chain and scope")
    require(guard["source"] == cold["changed_files"]["tools/generate_hia_selfhost.py"]
            and guard["compiler_correctness_proved"] is False
            and len(guard["counterexample_queries"]) == 8
            and set(guard["counterexample_queries"].values()) == {"unsat"}
            and guard["relaxed_guard_controls"] == {"current_param": "sat", "prior_param": "sat"},
            "shared guard scope")
    for name, totals in (("loans", (29, 39, 71, 71)), ("multi", (124, 47, 335, 417))):
        reg = read("shared-" + name)
        require(reg["compiler"] == compiler and reg["driver_sha256"] == file_hash("shared_call_regression.py")
                and reg["suite"] == name and reg["failures"] == []
                and (reg["case_count"], reg["refusal_count"], len(reg["checks"]), reg["observations"]) == totals
                and all(v is True for v in reg["checks"].values()), "regression " + name)
    patched = (ROOT / "native_census.py").read_bytes().replace(HEPTA.encode(), pin.encode()).replace(
        census["compiler"].encode(), compiler.encode())
    current = {r["path"]: r for r in raw["rows"]}
    groups = Counter((r["action"], r["schema"], r["profile"], r["status"]) for r in raw["rows"])
    require(raw["compiler"] == cases["compiler"] == run["compiler"] == compiler
            and raw["driver_sha256"] == sha256(patched).hexdigest() and raw["outputs_executed"] is False
            and set(raw["entries"]) == {"flat", "elf", "exec"}
            and all(e["cold"] == cold["raw_report_sha256"] for e in raw["entries"].values())
            and current.keys() == old.keys() == cases["rows"].keys() and len(current) == len(raw["rows"]) == 391
            and raw["counts"] == Counter(r["status"] for r in current.values()) == {"emitted": 353, "rejected": 38}
            and raw["groups"] == [[*k, n] for k, n in sorted(groups.items())], "new raw CLI results")
    require(Counter(r["group"] for r in cases["rows"].values()) == cases["counts"] ==
            {"preserved-original": 342, "preserved-import": 27, "new-shared-call": 11, "still-refused": 11}
            and set(run["rows"]) == {k for k, v in cases["rows"].items() if v["group"] == "new-shared-call"},
            "matched inputs")
    for name, a in old.items():
        b, c = current[name], cases["rows"][name]
        require(all(a[k] == b[k] for k in ("profile", "action", "schema"))
                and b["input_sha256"] == (cold["source_sha256"] if name == src else a["input_sha256"]), name)
        if name not in failed:
            require(c["group"] == "preserved-original" and c["sha256"] == a["sha256"]
                    and c["bytes"] == a["size"] and (b == a if name != src else
                    b["sha256"] == compiler and b["size"] == 630975), "preserved " + name)
            continue
        f = failed[name]
        if name in run["rows"]:
            e = run["rows"][name]
            require(f["status"] == "native-refused" and f["canonical_diagnostic"]["first_error"] == 16
                    and f["source_core"] == f["target_core"] == e["core"]
                    and b["status"] == "emitted" and b["sha256"] == c["sha256"] == e["object"]
                    and b["size"] == c["bytes"] and sorted(f["api"]) == sorted(e["exports"])
                    and e["returned"] > 0 and e["bounds_sigill"] >= 0, "raw and executed " + name)
        elif c["group"] == "preserved-import":
            require(a == b and f["status"] == "native-reproduced" and f["json_exit"] == f["assembly_exit"] == 0
                    and f["native_assembly_roundtrip"] is True and f["source_core"] != f["target_core"]
                    and f["assembly_sha256"] == c["source_sha256"] and f["emitted"] == c["sha256"]
                    and f["size"] == c["bytes"], "separate import " + name)
        else:
            diag = f.get("canonical_diagnostic", f.get("raw_diagnostic"))
            require(a == b and c["group"] == "still-refused" and diag is not None
                    and c["unchanged_output"] is True and diag["first_error"] == c["code"]
                    and c["code"] in {2, 3, 5, 18, 54, 56, 59}, "remaining " + name)
    outputs = list(run["rows"].values())
    require(sum(len(e["exports"]) for e in outputs) == 29 and sum(e["returned"] for e in outputs) == 3237
            and sum(e["bounds_sigill"] for e in outputs) == 90, "linked call outcomes")
    imported, loop = read("import-execution"), read("import-loop")
    require(imported["hepta"] == loop["hepta"] == pin and imported["compiler"] == compiler
            and imported["entry"] == raw["entries"]["elf"]["sha256"]
            and imported["observer"] == run["observer"] and imported["compat"] == cases["adapter_manifest"]
            and imported["hosted_import"] is True and imported["general_safety_proved"] is False
            and imported["driver"] == file_hash("import_execution.py")
            and loop["driver"] == file_hash("import_loop_cost.py")
            and set(imported["rows"]) == {k for k, c in cases["rows"].items() if c["group"] == "preserved-import"},
            "explicit import execution")
    attempts = Counter()
    reasons = Counter()
    for k, x in imported["rows"].items():
        origin = failed[k]
        require(origin["source_core"] == x["core"] and origin["target_core"] == x["adapted"]
                and origin["emitted"] == x["object"] and sorted(x["calls"]) == sorted(origin["api"])
                and x["sigill"] == sum(x["reference_traps"].values())
                and sum(x["calls"].values()) == x["sigill"] + x["returned"] + len(x["not_executed_reference_step_limit"])
                and (k == loop["file"] or not x["not_executed_reference_step_limit"]), k)
        attempts.update(exports=len(x["calls"]), returns=x["returned"], signals=x["sigill"])
        reasons.update(x["reference_traps"])
    require(attempts == {"exports": 43, "returns": 2235, "signals": 34}
            and reasons == {"E_HIA_TRAP_BOUNDS": 31, "E_HIA_TRAP_OVERFLOW": 3}, "import totals")
    target = imported["rows"][loop["file"]]
    require(loop["source"] == old[loop["file"]]["input_sha256"] and loop["core"] == target["core"]
            and loop["vm"] == file_hash(ROOT.parents[1] / "hepta/hia_program_runtime.py")
            and loop["allocation_success_assumed"] is True and loop["machine_execution_authorized"] is False
            and (loop["base"], loop["per_iteration"], loop["max_default_iterations"]) == (14, 11, 90907)
            and len(loop["arithmetic_queries"]) == 4 and set(loop["arithmetic_queries"].values()) == {"unsat"}
            and loop["samples"] == [{"n": i, "return": 7, "observed": 14 + 11*i, "loans_ended": 1 + 2*i}
                for i in (0, 1, 2, 90907)] + [{"n": 90908, "stop": "steps", "observed": 1000001}]
            and target["not_executed_reference_step_limit"] == [{"function": "loop_reborrow",
                "return_type": "u8", "arguments": [i]} for i in (2**31, 2**32 - 1)], "reference limit")
    replay = read("sealed-replay")
    both = {**imported["rows"], **run["rows"]}
    require(replay["hepta"] == pin and replay["driver"] == file_hash("sealed_replay.py")
            and replay["reports"] == [file_hash("evidence/" + n + "-execution.json") for n in ("shared", "import")]
            and replay["rows"].keys() == both.keys() and len(both) == 38
            and all(replay[k] is False for k in ("trap_inputs_replayed", "libc_correctness_proved",
                "whole_language_proved", "production_activated")), "live replay identity")
    totals, relocations = Counter(), Counter()
    for name, info in replay["rows"].items():
        previous = both[name]
        exports = set(previous.get("exports") or previous["calls"])
        excluded = {"chain_empty_head"} if name == "examples/hia_recursive_chain/core_v7.hepta" else set()
        offsets = info["entry_offsets"]
        require(previous["object"] == info["object"] and previous["linked"] == info["linked"]
                and previous["observations_sha256"] == info["observations"]
                and info["before"] == info["after"] and len(info["after"]) == 64 and info["rx_bytes"] > 0
                and previous["returned"] == info["returns"] and set(offsets) == exports
                and len(set(offsets.values())) == len(offsets) and min(offsets.values()) > 0
                and sorted(exports - excluded) == info["called"], "live mapping " + name)
        totals.update(returns=info["returns"], resolved=len(exports), called=len(info["called"]),
                      bytes=info["rx_bytes"], with_imports=int(bool(info["relocations"])))
        relocations.update(info["relocations"])
    require(totals == {"returns": 5472, "resolved": 72, "called": 71, "bytes": 147482, "with_imports": 27}
            and relocations == {"calloc": 67, "free": 87} and len({s["linked"] for s in both.values()}) == 38,
            "live mapping totals")
    worker = pair["default_worker_installation"]
    require(pair["status"] == "SOURCE_PAIR_CHECKED" and pair["changed"] == [] and pair["tool_count"] == 12
            and pair["native_or_mcp_qualified"] is pair["production_activated"] is False
            and all(pair[k] is True for k in ("default_worker_observed", "source_bytes_checked",
                "source_revision_checked", "cross_repository_checked"))
            and worker["worker_sha256"] == "6f80b4edf31bc84acd95502c3c7532f4d17f3a9e5b2a50ce8ab1fd53f0b356ed"
            and worker["backend_sha256"] == "b657c65daaf6932af8847853e0952514b5ea973421d827917ef54504b2f52e98"
            and worker["catalog_sha256"] == pair["catalog_sha256"] ==
            "e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9", "new worker pin")
    live, previous = read("shared-mcp"), read("mcp-scalar-word")
    # The selected execution profile has a derived backend identity. The
    # Worker and catalog remain identical to the default discovery manifest.
    selected = read("shared-scalar-profile")
    payload = {"profile": "scalar-call-loaded-execution-v1", "worker_sha256": worker["worker_sha256"],
               "direct_implementation_sha256": worker["backend_sha256"]}
    profile_id = sha256(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    require(live["scope"]["execution_profile"] == payload["profile"] and profile_id != worker["backend_sha256"]
            and selected == {**worker, "backend_sha256": profile_id} and live["sessions"] == 4
            and sum(live["owner_calls"].values()) == 316, "independent scalar profile identity")
    require(live["hepta"] == live["sources"]["hepta"]["commit"] == pin
            and live["runtime"] == live["sources"]["runtime"]["commit"] == runtime
            and live["sources"]["hepta"]["tree"] == "d14139e8db83a4231413f2d64690a401ec6103d2"
            and live["sources"]["runtime"]["tree"] == "faf00c9d88f655b8181611101188ad2bcae6d7c7"
            and live["installation"] == selected and live["runtime_binary_sha256"] ==
            "4f8f147ecb5e3df5abaf3d8d28c923653314b670a7248584387a26f0d1396e5e",
            "new pair Rust binary and actual Worker")
    require(live["status"] == "PASS" and live["runtime_mcp_qualified"] is live["checked_release_complete"] is True
            and live["cleanup_errors"] == [] and live["active_leases_at_exit"] == 0
            and live["environment_profile"] == "private-local-ssh-v1"
            and live["scenes"] == ["repeated", "depth4"] and live["sessions"] >= 3
            and live["checks"] == previous["checks"] and len(live["checks"]) == 12
            and all(v is True for v in live["checks"].values())
            and live["checked_release_queries"] ==
            {"original_equivalence_queries": 3, "original_machine_queries": 5, "fresh_execution_queries": 30}
            and live["scope"] == previous["scope"] and live["scope"]["production_deployed"] is False
            and live["scope"]["native_worker_release_qualified"] is False
            and live["scope"]["changed_Core_execution_or_adoption_qualified"] is True
            and live["calls"] == sum(live["calls_by_tool"].values()) == 443
            and live["calls_by_tool"] == previous["calls_by_tool"]
            and live["raw_report_sha256"] != previous["raw_report_sha256"]
            and live["raw_calls_journal_sha256"] != previous["raw_calls_journal_sha256"],
            "real MCP with checked release and replay")
    return {"hepta": pin, "runtime": runtime, "mcp_calls": live["calls"], "raw": raw["counts"], "hosted_imports": 27,
            "newly_executed_files": len(outputs), "linked_returns": 3237, "bounds_traps": 90,
            "sealed_replay": dict(totals), "explicit_import": dict(attempts), "not_executed_reference_step_limit": 2}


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
    m3_runtime = check_m3_worker(m3, scalar, tools, catalog_path)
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
    hardware = read("apple-hardware")
    require(hardware["hepta"] == HEPTA and hardware["pack_sha256"] == file_hash("apple_word_pack.py")
            and hardware["harness_sha256"] == file_hash("apple_word_runner.c")
            and hardware["driver_sha256"] == file_hash("run_apple_word.py")
            and hardware["machine"] == "arm64" and hardware["system"] == "Darwin"
            and hardware["loaded_compare_before_and_after"] and hardware["abort_replaced_with_test_observer"]
            and not hardware["linux_loader"] and not hardware["memory_access_trace_captured"]
            and not hardware["macos_backend_qualified"], "Arm hardware observation")
    events = json.loads((ROOT.parent / "hia_aarch64_word/observations.json").read_bytes())["observations"]
    totals = {}
    for index, (actual, simulated) in enumerate(zip(hardware["rows"], events, strict=True)):
        require(actual["index"] == index and 0 < actual["entry_offset"] < actual["text_bytes"] < 4096
                and actual["core"] == simulated["core"] and actual["object"] == simulated["object"]
                and actual["text"] == simulated["linked_text"]
                and actual["observed"] == actual["expected"] == simulated["counts"]
                and sum(actual["observed"].values()) == simulated["cases"], "same observed word text and outcomes")
        for key, value in actual["observed"].items():
            totals[key] = totals.get(key, 0) + value
    require(totals == {"returned": 3422, "initial_trap": 10106, "extent_refusal": 1488,
                       "read_trap_after_store": 1352} and hardware["cases"] == sum(totals.values()) == 16368,
            "Arm hardware denominator")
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
    apk = check_test_apk(jni, shared)
    word = read("linked-word")
    observed = json.loads((ROOT.parent / "hia_aarch64_word/observations.json").read_bytes())
    require(len(word["records"]) == 8 and word["linker"] == observed["linker"], "A64 input")
    for a, b in zip(word["records"], observed["observations"], strict=True):
        require(all(a[k] == b[k] for k in ("core", "object", "linked_text", "kind", "read", "write"))
                and a["opposite_endian_control"] == "sat" and len(a["counterexample_queries"]) == 4
                and set(a["counterexample_queries"].values()) == {"unsat"}, "linked A64 results")
    return {"consistency_only": True, "shared_call": check_shared_call(census), "m3_runtime": m3_runtime, "apk": apk, "performance": performance(), "syntax_bytes": short["totals"],
            "arm64_hardware": totals, "polynomial": polynomial_results, "native_census": census["counts"], "schema_calls": controller["schema_calls"],
            "source_files": len(new), "portable_objects": len(mapping), "runtime": RUNTIME, "hepta": HEPTA}


if __name__ == "__main__":
    print(json.dumps(check(), sort_keys=True, indent=2))
