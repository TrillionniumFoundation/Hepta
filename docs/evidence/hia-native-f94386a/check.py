"""Check recorded public projections and script identities without executing a payload."""
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
EXP = HERE.parents[2] / "experiments" / "hia_agent_rebuild"
COMMIT = "f94386a753e5812a18f73afab68d749010ac271d"
TREE = "a7768d39cef0dbec630f9234afd56763db4b0ad9"


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify():
    agent = json.loads((HERE / "agent.json").read_bytes())
    encoder = json.loads((HERE / "encoder.json").read_bytes())
    release = json.loads((EXP / "f94386a-release.json").read_bytes())
    check(agent["head"] == encoder["head"] == release["source"] == COMMIT, "source drift")
    check(encoder["tree"] == release["source_tree"] == TREE, "tree drift")
    check(agent["status"] == "NATIVE_AGENT_STDIO_REBUILD_PASS" and
          agent["whole_native_delivery_qualified"] is False, "Agent scope")
    check(digest(EXP / "run.py") == agent["observer_sha256"] and
          digest(EXP / "agent_rebuild.hepta") == agent["helper_source_sha256"], "rebuild source drift")
    check(encoder["receipts"]["agent/report.json"] == digest(HERE / "agent.json") and
          encoder["receipts"]["cold.json"] == agent["cold_sha256"], "cold and Agent receipts differ")
    rows = agent["generations"]
    check(len(rows) == 3 and rows[0] == rows[1] == rows[2], "successor drift")
    images = rows[0]["image_sha256"]
    check(set(images) == {"flat", "elf", "exec"} and len(set(images.values())) == 3, "profile drift")
    for pin in images.values():
        check(pin in (EXP / "rebuild.sh").read_text(), "missing profile pin")
    cold = encoder["cold"]
    check(cold["status"] == "COLD_SELFHOST_REPLAY_PASS" and len(cold["checks"]) == 11 and
          all(v is True for v in cold["checks"].values()) and
          cold["generation_sha256"] == [encoder["manifest"]["compiler_sha256"]] * 3, "cold scope")
    groups = encoder["encoder"]
    check(groups["status"] == "PASS" and groups["scope"] == "MATCHING_SOURCE_COLD_SELECTED_CALLERS"
          and groups["source_stable"] and groups["manifest_image_stable"]
          and not groups["retained_encoding_entries"], "encoder admission")
    check([(g["label"], g["tests_run"], g["strict_pass"]) for g in groups["groups"]] ==
          [("component", 9, True), ("original-callers", 56, True), ("checked-release", 8, True)],
          "caller inventory")
    for case in ("repeated", "depth4"):
        record = encoder[case]
        check(record["complete"] is True and record["processes"] == 23 and record["actual_owned_children"] == 3
              and record["runtime_mcp_qualified"] is False and record["durable_lease_reopened"] is True
              and record["released_lease_rejected"] == "E_HIA_LEASE"
              and record["evaluation"]["outcome"] == "unchanged", "Worker scope " + case)
    check(digest(EXP / "release.sh") == release["replay_script_sha256"] and
          digest(EXP / "release_rebuild.hepta") == release["release_framer_sha256"], "release source drift")
    check(release["standalone_replay_exit"] == 0 and release["service_default_changed"] is False and
          release["refusal_exit_codes"] == {"mismatched_install": 11, "stale_activation": 19,
                                            "mismatched_rollback": 11}, "release controls")
    records = release["receipts"]
    check(len(records) == 8, "missing receipt")
    (b, a) = [row["sha256"] for row in records[:2]]
    check(a != b and all(pin in (EXP / "release.sh").read_text() for pin in (a, b)), "package pins")
    for i, (operation, current, previous) in enumerate(
            [("activate", a, None), ("activate", b, a), ("rollback", a, b)], 1):
        for row, action in [(records[i+1], operation), (records[i+4], "verify")]:
            check(row == {"schema": "hepta.hia.release-selection.v1", "operation": action,
                          "sequence": i, "current": current, "previous": previous,
                          "release_verified": True}, "selection readback drift")


# The driver at these exact commits predates the early cold timing gate.
# Retain the original hash and apply the total wall check to both versions.
PRIOR_DRIVER = "7871de70f1f9739403e167402ab454ba8b5b03386f95852c3e6db9dfb6826ee6"
PRIOR_HEADS = frozenset({
    COMMIT,
    "38c94faeeaa293b72e7c5b413e110257bb8f0e66",
    "4a937257d1763cead7844c905743bd5203fd2ba9",
    "699955c2a13b02a10aa0e8e15a3593f5abede054",
    "7601d11643de67fd4d0e01256395313f22030718",
    "79a31d33a707f6cdcec0c2e221a7cfc7eee77aea",
    "9f8f164237123334224cdfe8c7a393211a2faeda",
    "b348e7aa6a652750f05fb24b79fc38dbfb1e8586",
    "e61e6136b1751c7b596dfb9021fe8b3c0c75f43e",
    "281b2e792282a83220db2e36ccfe481b86a01c44",
    "0833b58fbced0cbeac2c45b3349ad9474f9aa81d",
    "0bb03a5f3207b4c5cc422a0a35da88e21f82e638",
    "0daf4382923ae3e4c93f2c968e2a508b77c09e48",
    "135c62a1adedf3b6f5305546c867b4cdfa9aacbf",
    "1bf9c52eff860b690035a26d36c0ffe5871ac3de",
    "399323c908b81c55857b08ed94bba332d7121a73",
    "42c18dc15b9fd93940264900eb969186aac872ab",
    "439ec91e217a13deec50d91043088c2dd1ffaeb1",
    "57627c2c9bf1f14af4938989fe1023ef56a3022c",
    "623459582c4c929197faf9c386c4088382e7019a",
    "630afeb50d97f85d5008cf8fcce3ba6626a6519b",
    "6b03eb1f7299c668791090c4b31210a7527eb53e",
    "7d5a2e5c7da34d7fed11ef0e99f238f438b55fb4",
    "9874cb6a039f133e9d097cf693174d933ec14c7b",
    "bb858187a9eca5801f2fd7c06c1f81d2210daf1a",
    "c3c44092470b22cca50bf97e709bd76947d97232",
    "c415ccc809b3c5e38ac12350494651d3ab242657",
    "c462f377d6c8da77b61e2f1ede73a70ddd1b59a4",
    "d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9",
    "e1c140d986f5e87e96db9566a2c074895e6aa5ec",
    "e24519bb0b20ff4df02c63801560eae6ff001d8b",
    "eab610672a3c2e3ffeea5ffa07544adba51693a0",
})


def check_chain(name, expected_commit=COMMIT):
    record = json.loads((HERE / name).read_bytes())
    check(record["head"] == expected_commit and record["status"] == "LOCAL_M3_DEVELOPMENT_CHAIN_PASS"
          and not record["ssh_exercised"] and not record["rust_mcp_exercised"]
          and not record["active_service_changed"], "local chain scope")
    driver = (PRIOR_DRIVER if expected_commit in PRIOR_HEADS else
              digest(HERE.parents[2] / "tools/qualify_hia_m3_chain.py"))
    check(record["driver_sha256"] == driver, "M3 driver")
    steps = record["steps"]
    check([r["step"] for r in steps] == [
        "cold", "m0", "generations", "m3-interrupted", "m3", "core-interrupted", "core",
        "json-interrupted", "json", "core-controls", "json-controls", "m3-worker", "core-worker",
        "json-worker"], "chain order")
    for r in steps:
        interrupted = r["step"].endswith("-interrupted")
        check(r["returncode"] == int(interrupted) and (r["status"] == "HOLD") == interrupted
              and r["elapsed_ns"] > 0 and len(r["sha256"]) == 64, "incomplete step")
    cold, m0, gen = steps[:3]
    alt = cold["modified_generation_sha256"]
    check(len(cold["checks"]) == 11 and all(cold["checks"].values())
          and cold["generation_sha256"] == [json.loads((HERE / "encoder.json").read_bytes())["manifest"]["compiler_sha256"]] * 3
          and len(alt) == 3 and alt[0] != alt[1] == alt[2] and type(cold.get("wall_elapsed_ns")) is int
          and 0 < cold["wall_elapsed_ns"] < 180_000_000_000,
          "M3 cold inputs")
    check(m0["native_calls"] == 38 and m0["original_owned_storage_reconciled_after_ECHILD"]
          and gen["stage_count"] == 19 and gen["completed_transitions"] == 3
          and gen["completed_native_calls"] == 175 and gen["all_published_products_reconciled_after_ECHILD"],
          "generation history")
    for i, key, count in [(3, "installation", 16), (5, "core", 1), (7, "json", 2)]:
        for j in range(2):
            row = steps[i+j]
            check(row[key + "_native_calls_reconciled"] == count and row["manifest_published"] is bool(j)
                  and row["original_guarded_storage_reconciled_after_ECHILD"] and not row["full_cold_qualification_inherited"]
                  and row["controlled_interrupt_requested"] is (not j)
                  and ("manifest_sha256" in row) == bool(j), "interruption or recovery")
    for row, count in zip(steps[9:11], (3, 5)):
        check(row["native_cases"] == count and row["package_positives"] == 2
              and row["package_rejections"] == 12 and row["source_unchanged"], "installation controls")
    for row, n in zip(steps[-3:], (49, 51, 73)):
        compiler = row["compiler"]
        check(row["worker_calls"] == n and row["status"].endswith("WORKER_TOOL_PATH_PASS")
              and compiler["complete_compiler_object_emitted"] and compiler["fresh_worker_request_replay_equal"]
              and compiler["all_original_function_bodies_retained"] and not compiler["full_compiler_execution_claimed"]
              and compiler["object_bytes"] == 629272 and compiler["object_sha256"] == steps[-1]["compiler"]["object_sha256"],
              "Worker artifact or scope")


def check_modules():
    roles = json.loads((HERE / "roles.json").read_bytes())
    lineage = json.loads((HERE / "modular.json").read_bytes())
    check(roles["head"] == lineage["head"] == COMMIT and roles["tree"] == lineage["tree"] == TREE,
          "compiler inventory source")
    check(roles["status"] == "PARTIAL" and roles["generated_service_executions"] == 0, "monolithic result")
    check((roles["matched_roles"], roles["matched_sources"], roles["roles"], roles["unique_sources"]) ==
          (60, 58, 64, 62), "roles")
    observed = {}
    missed = {}
    for row in roles["cases"]:
        a, b = row["compiler"], row["flat"]
        if row["match"]:
            check(a["bytes"] == b["bytes"] > 0 and a["sha256"] == b["sha256"]
                  and a["returncode"] == b["returncode"] == a["stderr_bytes"] == b["stderr_bytes"] == 0, "image")
        else:
            check(a["returncode"] == b["returncode"] == 2 and a["bytes"] == b["bytes"] == 0, "refusal")
            missed[row["path"]] = row["source_sha256"]
        for label in row["roles"]:
            check(label not in observed, "duplicate role")
            observed[label] = row["path"]
    check(len(observed) == 64 and len(set(observed.values())) == len(roles["cases"]) == 62, "inventory")
    check(len(missed) == 4 and set(missed) == set(lineage["consumers"]), "uncovered refusal")
    source = lineage["authors"]
    check(source["status"] == "CURRENT_AUTHORS_REPRODUCED" and source["source_members"] == 220
          and source["canonical_role_count"] == 64 and source["public_tool_count"] == 12
          and source["all_outputs_complete_core_round_trip"] and source["native_target_entries"] == 0, "authors")
    for key, count in (("modular", 124), ("generations", 160)):
        item = lineage[key]
        check(item["all_successor_products_equal"] and item["completed_native_calls"] ==
              item["completed_admitted_native_calls"] == count and not item["ordinary_compiler_profile_changed"],
              "G3 history")
    fixed = lineage["fixed_point"]
    check(fixed["status"] == "CURRENT_G3_WORD64_COMPLETE_SELFHOST_FIXED_POINT_PASS"
          and fixed["original_native_calls_admitted"] == 20 and not fixed["whole_product_native_complete"]
          and fixed["source_sha256"] == lineage["word64"]["source_sha256"] == lineage["word-self"]["source_sha256"]
          and lineage["word64"]["linked_image_sha256"] == lineage["word-self"]["linked_image_sha256"], "word owner")
    for path, row in lineage["consumers"].items():
        check(row["status"] == "CURRENT_G3_WORD64_COMPLETE_CONSUMER_COMPILED_UNEXECUTED"
              and row["source_sha256"] == missed[path] and row["completed_native_calls"] == 10
              and row["all_160_predecessor_calls_admitted"] and row["native_products_bound_to_actual_outputs"] == 10
              and row["whole_Core_admission_retained_in_original_owner"] and not row["target_image_executed"]
              and not row["target_image_loaded"], "split consumer")


def check_install():
    wheel = json.loads((HERE / "wheel.json").read_bytes())
    encoder = json.loads((HERE / "encoder.json").read_bytes())
    check(wheel["source_commit"] == COMMIT and wheel["source_tree"] == TREE and wheel["installed_only"]
          and wheel["status"] == "PASS" and wheel["installed_payloads_checked"] == 512
          and wheel["worker_processes"] == 46 and wheel["original_queries_checked"] == 90
          and wheel["pins"]["manifest.json"] == encoder["receipts"]["encoder/build/manifest.json"]
          and wheel["pins"]["cold.json"] == encoder["receipts"]["cold.json"]
          and not wheel["runtime_mcp_qualified"], "installed provenance")
    check(wheel["controls"] == {"missing-manifest": 2, "missing-pin": 2, "no-profile": 2,
                                "pinned": 0, "wrong-pin": 2}, "installed controls")
    for key in ("repeated", "depth4"):
        case = wheel["cases"][key]
        check(case["lease_reopened"] and case["release_rejection"] == "E_HIA_LEASE"
              and case["workers"] == 23 and case["loaded_checks"] == 6 and case["owned_children"] == 3
              and case["behavior_equivalence_scope"] == "reflexive", "installed case")


def check_system():
    local = json.loads((HERE / "m3.json").read_bytes())
    second = json.loads((HERE / "m3-second.json").read_bytes())
    parts = json.loads((HERE / "components.json").read_bytes())
    remote = json.loads((HERE.parent / "hia-mcp-20261228/matrix.json").read_bytes())
    check(remote["sources"]["hepta"] == {"commit": COMMIT, "tree": TREE}
          and remote["sources"]["runtime"]["commit"] == "da8f1cf2ec674b5a88358a9191de2671d075231c"
          and remote["environment_profile"] == "private-local-ssh-v1"
          and remote["chain_sha256"] == local["private_chain_sha256"] != second["private_chain_sha256"]
          and remote["cold_report_sha256"] == local["steps"][0]["sha256"] != second["steps"][0]["sha256"],
          "source pair or SSH provenance")
    artifact = remote["objects"]["complete"]
    for record in (local, second):
        for row in record["steps"][-3:]:
            check(row["compiler"]["object_bytes"] == artifact["bytes"]
                  and row["compiler"]["object_sha256"] == artifact["sha256"], "replay object mismatch")
    modules = remote["modules"]
    check(set(modules) == {"m0", "m0core", "m3", "core", "json"}, "module domain")
    check(sum(row["calls"] for row in modules.values()) == 585
          and sum(row["original_jobs"] + row["fresh_jobs"] for row in modules.values()) == 512
          and sum(row["checks"] for row in modules.values()) == 119
          and [remote[k]["checks"] for k in ("default", "execution", "typed", "arm64")] == [16, 44, 18, 90],
          "MCP coverage")
    for key, index in (("m3", 4), ("core", 6), ("json", 8)):
        check(modules[key]["manifest_sha256"] == local["steps"][index]["manifest_sha256"]
              and modules[key]["installation_report_sha256"] == local["steps"][index]["sha256"],
              "MCP installation differs")
    store = parts["store"]
    check(parts["commit"] == COMMIT and parts["tree"] == TREE
          and store["cold_report_sha256"] == second["steps"][0]["sha256"]
          and store["compiler_sha256"] == second["steps"][0]["generation_sha256"][2]
          and store["status"] == "NATIVE_STORE_DIRECT_PASS" and store["tests_run"] == 3
          and store["artifacts"]["engine"] == "133d2faea38dca23389eaaa3e1616c8b3231cc93f3269738a9b35bd566e2041e"
          and not any(store[k] for k in ("release_promoted", "default_sqlite_replaced", "public_agent_backend_qualified",
                                          "historical_compiler_binary_used", "errors", "failures", "skipped")),
          "Store profile")
    for key, count in (("controller-stdio", 7), ("stateful", 9), ("controller-tools", 3)):
        data = parts[key]
        check(data["complete"] and len(data["products"]) == count
              and not data["whole_controller_qualified"] and not data["production_activated"], "component scope")
    entry = parts["entry"]
    check(entry["driver_sha256"] == digest(EXP.parent / "hia_controller_components/qualify_hia_job_entry.py")
          and entry["entry_sha256"] == parts["stateful"]["products"]["job-entry"]["sha256"]
          and entry["status"] == "passed" and entry["passed"] == 66
          and entry["positive_cases"] == 16 and entry["refusal_cases"] == 50
          and parts["controller-stdio"]["tests"] == 26 and parts["controller-stdio"]["native_calls"] == 681
          and parts["stateful"]["tests"] == 58 and parts["release_tests"]["tests"] == 55
          and parts["subprocess_tests"]["tests"] == 17, "component controls")


if __name__ == "__main__":
    verify()
    check_chain("m3.json")
    check_chain("m3-second.json")
    check_system()
    check_modules()
    check_install()
    print("Agent, encoder, M3, G3, wheel, controller, Store and SSH projections agree")
