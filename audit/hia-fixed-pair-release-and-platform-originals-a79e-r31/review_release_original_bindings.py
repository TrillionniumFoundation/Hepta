#!/usr/bin/env python3
"""Read original b931/db57 release evidence without executing package contents."""
import hashlib
import json
import pathlib
import sys

BASE = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).parent)
ORIGINALS = BASE / "release-selected-originals"
def read(name):
    return json.loads((ORIGINALS / name).read_bytes())
def pin_bytes(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
def file_pin(name):
    return pin_bytes((ORIGINALS / name).read_bytes())
def require(condition, label):
    if not condition:
        raise AssertionError(label)
def same_pin(observed, expected, label):
    require(all(observed[k] == expected[k] for k in ("bytes", "sha256")), label)
def tree_id(rows):
    root = {}
    for row in rows:
        require(row["mode"] in ("100644", "100755"), "regular source mode")
        parts = pathlib.PurePosixPath(row["path"]).parts
        require(parts and ".." not in parts and not row["path"].startswith("/"), "relative source path")
        parent = root
        for part in parts[:-1]:
            parent = parent.setdefault(part, {})
        require(parts[-1] not in parent, "unique source path")
        parent[parts[-1]] = (row["mode"], row["git_blob"])
    def encode(node):
        entries = []
        for name, value in node.items():
            directory = isinstance(value, dict)
            mode, sha = ("40000", encode(value)) if directory else value
            entries.append((name.encode() + (b"/" if directory else b""), mode.encode() + b" " + name.encode() + b"\0" + bytes.fromhex(sha)))
        raw = b"".join(payload for _, payload in sorted(entries))
        return hashlib.sha1(b"tree " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    return encode(root)

byte_review = json.loads((BASE / "release-combined-package-root-review.json").read_bytes())
require(byte_review["status"] == "PASS_ALL_PACKAGE_BYTES_MODES_AND_COMPLETE_CORE_TREE", "prior complete byte review")
manifest = read("manifest.json")
source = read("qualification__source-before.json")
formal = read("qualification__formal-admission.json")
mcp = read("qualification__mcp.json")
cold = read("qualification__cold.json")
language = read("qualification__language.json")
language_assertions = read("qualification__language.assertions.json")
pair = byte_review["source_pair"]
require(manifest["sources"] == pair == mcp["sources"] == mcp["sources_after"], "one exact pair")
same_pin(file_pin("qualification__source-before.json"), manifest["source_manifest"], "source manifest pin")
require(manifest["build"]["source"] == source, "build source inventory equality")
same_pin(manifest["build"]["source_before"], manifest["source_manifest"], "build source before")
require(manifest["build"]["workflow"]["runtime_commit"] == pair["runtime"]["commit"], "built Runtime commit")
require(manifest["build"]["workflow"]["run_id"] == "53147431744", "build workflow run")
counts = {}
source_rows = {}
for repository, expected in pair.items():
    current = source["sources"][repository]
    require({k: current[k] for k in expected} == expected, repository + " source identity")
    require(tree_id(current["files"]) == expected["tree"], repository + " full metadata Git tree")
    source_rows[repository] = {x["path"]: x for x in current["files"]}
    counts[repository] = {"files": len(current["files"]), "bytes": sum(x["bytes"] for x in current["files"]),
                          "metadata_tree": expected["tree"],
                          "all_source_bytes_independently_read_from_package": repository == "hepta"}
require(counts["hepta"]["files"] == 7452 and counts["runtime"]["files"] == 12526, "complete source inventories")
for key, filename in {"cold":"qualification__cold.json", "formal":"qualification__formal-admission.json",
                      "language":"qualification__language.json", "language_assertions":"qualification__language.assertions.json",
                      "mcp":"qualification__mcp.json"}.items():
    same_pin(file_pin(filename), manifest["qualification"][key], key + " raw original pin")
require(mcp["runtime_binary_sha256"] == byte_review["runtime_binary"]["sha256"], "actual MCP binary equals shipped binary")
same_pin(manifest["catalog"], source["catalog"], "source catalog")
require(manifest["catalog"]["sha256"] == mcp["installation"]["catalog_sha256"], "installed catalog")
require(cold["status"] == "COLD_SELFHOST_REPLAY_PASS" and cold["returncode"] == 0, "original cold pass")
require(cold["qualification_wall_limit_seconds"] == 180 and cold["cleanup_wall_limit_seconds"] == 3, "original cold deadlines")
require(cold["wall_elapsed_ns"] < 180_000_000_000, "cold finishes within original deadline")
require(len(cold["checks"]) == 11 and all(v is True for v in cold["checks"].values()), "all cold checks")
owner = cold["process_owner"]
require(owner["returncode"] == 0 and owner["supervisor_returncode"] == 0 and not owner["timed_out"], "cold owner exit")
require(owner["exit_observed_before_deadline"] and owner["cleanup"]["complete"] and owner["cleanup"]["observed_echild"], "cold owner cleanup")
require(not owner["cleanup"]["errors"] and not owner["cleanup"]["remaining_direct_children"], "cold no remaining children")
require(len(cold["generation_sha256"]) == len(cold["modified_generation_sha256"]) == 3, "three original and modified generations")
require(cold["generation_sha256"][-1] == byte_review["cold_B3"]["sha256"] == mcp["cold_source_binding"]["compiler_sha256"], "same actual cold compiler")
require(mcp["cold_report_sha256"] == file_pin("qualification__cold.json")["sha256"], "MCP cold original")
require(cold["nested_report_sha256"] == mcp["cold_source_binding"]["nested_report_sha256"], "cold nested binding")
for name, obj in (("cold", cold), ("language", language), ("native identity build", mcp["native_build"])):
    require(obj["source_manifest"] == cold["source_manifest"], name + " identical cold source inventory")
    for path, sha in obj["source_manifest"].items():
        require(source_rows["hepta"][path]["sha256"] == sha, name + " source subset bound to complete Core")
require(len(cold["source_manifest"]) == 2914, "cold source subset size")
require(language["status"] == "PASS" or language["status"].endswith("_PASS"), "language original status")
require(all(v is True for v in language["checks"].values()), "language original checks")
require(language_assertions["passed"] and language_assertions["tests_run"] == 10, "ten original language assertions")
require(not language_assertions["errors"] and not language_assertions["failures"] and not language_assertions["skipped"], "language assertions complete")
require(language_assertions["report_sha256"] == file_pin("qualification__language.json")["sha256"], "language assertion raw binding")

formal_results = {}
require(not formal["full_language_formally_proved"] and not formal["receipt_authorizes_execution"], "formal original scope")
for name, admission in formal["profiles"].items():
    prefix = "qualification/formal/" + name + "/"
    receipt_name = "formal__" + name + "__receipt.json"
    receipt = read(receipt_name)
    same_pin(file_pin(receipt_name), admission["receipt"], name + " original receipt")
    require(receipt["source_summary"] == pair, name + " exact source pair")
    same_pin(receipt["source_before"], manifest["source_manifest"], name + " source before")
    same_pin(receipt["source_after"], manifest["source_manifest"], name + " source after")
    require(receipt["status"] == admission["status"] == "PASS", name + " original status")
    require(receipt["error"] is None and not receipt["interrupted_signals"] and not receipt["retention"]["missing"], name + " complete retention")
    require(receipt["timeout_minutes"] == admission["timeout_minutes"], name + " original time budget")
    require(receipt["elapsed_seconds"] < 60 * receipt["timeout_minutes"], name + " original deadline")
    require(receipt["core_workflow"] == formal["core_workflow"], name + " original Core workflow")
    same_pin(receipt["core_workflow"], source_rows["hepta"][".github/workflows/hia-formal.yml"], name + " workflow bytes source binding")
    require(receipt["formal_selection"] == formal["selection"], name + " formal selection")
    require(receipt["workflow"] == formal["workflow"], name + " same workflow")
    require(receipt["full_language_formally_proved"] is False and receipt["receipt_authorizes_execution"] is False, name + " bounded scope")
    for path, pin in admission["files"].items():
        same_pin(pin, manifest["files"][prefix + path], name + " complete profile file pin")
    require(len(receipt["steps"]) == admission["original_run_steps"], name + " original steps retained")
    for step in receipt["steps"]:
        require(step["returncode"] == step["owner"]["supervisor_returncode"] == 0, name + " step original exit")
        require(step["error"] is None and step["leader_reaped"] and step["observed_echild"], name + " step ownership")
        require(not step["group_remaining"] and not step["interrupted"], name + " step cleanup")
        for pin_key, path_key in (("receipt_pin", "receipt"), ("request_pin", "request")):
            same_pin(step["owner"][pin_key], admission["files"][step["owner"][path_key]], name + " owner raw pin")
    formal_results[name] = {"status": receipt["status"], "steps": len(receipt["steps"]),
        "files": len(admission["files"]), "elapsed_seconds": receipt["elapsed_seconds"],
        "original_timeout_minutes": receipt["timeout_minutes"], "source_before_after_identical": True,
        "receipt": file_pin(receipt_name)}
require(len(formal_results) == 6, "six original formal profiles")

require(mcp["status"] == "PASS" and not mcp["cleanup_errors"], "actual MCP pass and cleanup")
require(len(mcp["checks"]) == 37 and all(v is True for v in mcp["checks"].values()), "37 actual MCP checks")
require(all(mcp["checks"][k] is True for k in manifest["qualification"]["required_mcp_checks"]), "required release MCP checks")
require(mcp["retained_original_worker_report"]["complete"], "complete original worker report")
require(mcp["replayed_response"] == mcp["retained_original_worker_report"]["response"], "exact retained response replay")
require(mcp["old_operation_observation"]["output_complete"] and mcp["old_operation_observation"]["output_durable"], "original owner durable output")
require(mcp["old_operation_observation"]["exit_code"] == 0 and not mcp["old_operation_observation"]["automatic_retry"], "original owner no retry")
require(mcp["wrong_pin_original_failure"]["response"]["status"] == "unknown", "wrong pin refuses qualification")
consumer = mcp["selfhost_object"]["object_consumer"]
require(consumer["inputs"] == consumer["actual_outputs"] == consumer["expected_outputs"] == list(range(256)), "all identity u8 actual values")
require(consumer["cases_passed"] == consumer["expected_cases"] == 256 and consumer["native_returncode"] == 0, "actual object consumer")
require(consumer["cli_object_sha256"] == consumer["object_sha256"] == mcp["selfhost_object"]["object_sha256"], "CLI and MCP exact object identity")
execution_results = {}
for name in ("selfhost_scalar_leaf_execution", "selfhost_scalar_shared_execution"):
    execution = mcp[name]
    measurement = execution["measurements"]
    observations = measurement["observations"]
    require(len(observations) == measurement["planned_cases"] == 256 and measurement["planned_workload_complete"], name + " complete u8 workload")
    for i, observation in enumerate(observations):
        require(observation["index"] == i and observation["arguments"] == [i] and observation["function"] == "transform", name + " original inputs")
        expected = [(i + 7) % 256]
        for side in ("baseline", "candidate"):
            native = observation[side + "_native"]
            vm = observation[side + "_vm"]
            require(native["status"] == vm["status"] == "returned", name + " returned")
            require(native["values"] == vm["values"] == expected and native["mismatch"] is False, name + " actual output equals simple modulo oracle")
            require([int(x) for x in native["abi_probe_rax"]] == expected * 4, name + " all high-bit full RAX observations")
    runs = {}
    for side, normal_container in measurement["native_runs"].items():
        normal = normal_container["normal"]
        report = normal["report"]
        require(normal["returncode"] == 0 and normal["termination_confirmed"], name + " native owner completion")
        require(report["complete"] and report["original_child_deadline_met"] and report["fresh_execution_process"], name + " fresh deadline")
        require(report["native_code_executed"] and report["fresh_supplied_byte_validation"] and report["full_rax_observed"], name + " actual native proof/load/call")
        require(report["completed_cases"] == report["planned_cases"] == report["measured_calls"] == 256, name + " measured count")
        require(report["abi_probe_calls"] == 1024 and len(report["observations"]) == 256, name + " ABI probe count")
        for i, original in enumerate(report["observations"]):
            require(original == observations[i][side + "_native"], name + " direct original observation equality")
        for stage in ("loaded_before", "loaded_after"):
            binding = report[stage]
            require(binding["exact_live_executable_bytes_observed"] and binding["exact_sealed_file_bytes_observed"], name + " exact RX bytes")
            require(binding["serialized_evidence_is_authority"] is False, name + " no stored-evidence authority")
        require(report["loaded_before"]["loaded_executable_sha256"] == report["loaded_after"]["loaded_executable_sha256"], name + " RX bytes unchanged")
        validation = report["validation"]
        require(validation["ok"] and validation["complete"] and validation["status"] == "smt_validated", name + " fresh declared-profile validation")
        obligations = {item["property"]: item["status"] for item in validation["unproved_obligations"]}
        require(obligations == {"complete_x86_hardware_refinement": "unproved",
            "whole_HIA_language_refinement": "unproved", "foreign_pointer_provenance_and_liveness": "assumed",
            "concurrency_signals_faults_and_side_channels": "unproved", "execution_authorization": "not_granted"},
            name + " all original remaining obligations retained")
        require(validation["claims"]["all_input_refinement_in_independent_model"] is True, name + " declared finite-model proof")
        require(validation["claims"]["machine_checked_isa_refinement_proved"] is False
                and validation["claims"]["python_checker_soundness_proved"] is False
                and validation["claims"]["whole_language_soundness_proved"] is False, name + " original proof boundary")
        runs[side] = {"pid": report["worker_pid"], "actual_cases": report["completed_cases"],
            "full_rax_probe_calls": report["abi_probe_calls"], "stdout_sha256": normal["stdout_sha256"],
            "artifact_sha256": report["artifact_sha256"], "native_call_ns": normal_container["total_native_ns"],
            "child_wall_ns": normal["wall_ns"], "declared_validation_profile": validation["profile"],
            "original_unproved_obligations": validation["unproved_obligations"], "original_assumptions": validation["assumptions"]}
    require(execution["full_cost_ledger"]["net_optimization_benefit_proved"] is False, name + " original cost scope")
    execution_results[name] = {"status": "PASS_ORIGINAL_VALUES_AND_BINDINGS", "oracle": "(input + 7) mod 256",
                              "input_cases": 256, "runs": runs, "net_optimization_benefit_proved": False}
result = {"schema": "hepta.audit.b931-db57-original-release-binding-review.v1",
    "status": "PASS_ORIGINAL_RELEASE_SOURCE_FORMAL_COLD_MCP_BINDINGS", "source_pair": pair,
    "run_id": 53147431744, "run_attempt": 1, "complete_package_byte_review": pin_bytes((BASE / "release-combined-package-root-review.json").read_bytes()),
    "source_inventories": counts, "cold": {"status": cold["status"], "elapsed_ns": cold["wall_elapsed_ns"],
        "original_wall_seconds": 180, "original_cleanup_seconds": 3, "generations": 3, "modified_generations": 3,
        "bound_source_subset_files": len(cold["source_manifest"]), "all_checks": len(cold["checks"])},
    "language": {"status": language["status"], "original_checks": len(language["checks"]), "assertion_tests": 10},
    "formal_profiles": formal_results,
    "mcp": {"status": mcp["status"], "top_level_calls": len(mcp["calls"]), "tools": len(mcp["tools_list"]),
        "transport_sessions": len(mcp["transport_sessions"]), "all_checks": len(mcp["checks"]),
        "elapsed_ns": mcp["elapsed_ns"], "original_environment": mcp["environment_profile"],
        "runtime_binary_sha256": mcp["runtime_binary_sha256"], "object_identity_actual_u8_cases": 256,
        "actual_native_execution": execution_results, "exact_original_replay_without_new_owner": True,
        "scope": mcp["scope"]},
    "scope": manifest["scope"], "new_product_execution": False, "new_service_installation": False,
    "full_language_formally_proved": False, "net_optimization_benefit_proved": False}
target = BASE / "release-original-bindings-root-review.json"
target.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
print(json.dumps({"status": result["status"], "output": str(target), "pin": pin_bytes(target.read_bytes()),
                  "formal_profiles": len(formal_results), "original_formal_steps": sum(x["steps"] for x in formal_results.values()),
                  "actual_identity_u8_cases": 256, "native_transform_cases_per_side_per_profile": 256}))

