"""Cross-check retained development reports. This summary grants no execution authority."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re


PROFILES = {
    "m0": ("", "module-manifest.json", "MODULE", "module_selection"),
    "m0core": ("native-core-", "module-core-manifest.json", "MODULE_NATIVE_CORE", "native_core_selection"),
    "m3": ("generational-", "module-generation-manifest.json", "GENERATION", "module_selection"),
    "core": ("generational-native-core-", "module-generation-core-manifest.json",
             "GENERATION_NATIVE_CORE", "native_core_selection"),
    "json": ("generational-native-json-core-", "module-generation-json-core-manifest.json",
             "GENERATION_NATIVE_JSON_CORE", "native_json_selection"),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def exact(row, **fields):
    for name, expected in fields.items():
        value = row[name]
        require(type(value) is type(expected) and value == expected, f"unexpected {name}")


def read(path):
    raw = path.read_bytes()
    return json.loads(raw), sha256(raw).hexdigest()


def checks(row, *keys):
    values = row["checks"]
    require(values and all(v is True for v in values.values()) and set(keys) <= values.keys(),
            "failed or incomplete controls")
    return len(values)


def terminal(jobs):
    ids = set()
    for job in jobs:
        exact(job, state="succeeded", exit_code=0, terminal_publication_confirmed=True,
              output_complete=True, automatic_retry=False, timed_out=False, cancelled=False)
        key = job["job_id"]
        require(type(key) is str and key and key not in ids, "missing or duplicate job")
        ids.add(key)
    require(ids, "empty owner inventory")
    return ids


def replay(subject, old, fresh, observation):
    exact(subject, object_sha256=observation["sha256"], object_bytes=observation["bytes"],
          generated_object_invocations=0)
    first = subject["original_worker_id"]
    require(first in old, "original owner missing")
    for label in ("controller_restart", "fresh_worker"):
        exact(subject[label], original_owner_id=first, exact_worker_receipt_equal=True,
              exact_response_equal=True, new_codegen_claimed=False)
    exact(subject["controller_restart"], owner_id=first)
    exact(subject["fresh_worker"], retained_build_receipt_bytes_equal=True)
    require(subject["fresh_worker"]["owner_id"] in fresh - old, "fresh owner missing")


def discovery(keyed):
    owners, requests = [], []
    for label in ("first", "fresh"):
        entry = keyed[label]
        key = entry["arguments"]["observation_key"]
        exact(entry["arguments"], section="manifest", observation_key="joint-discovery:" + label)
        exact(entry["response"], status="completed")
        exact(entry["response"]["result"], observation_key=key)
        receipt = entry["receipt"]
        owners.append(receipt["owner"]["id"])
        requests.append(receipt["worker"]["request_sha256"])
        exact(entry["restart"]["owner"], id=owners[-1])
        exact(entry["restart"], worker=receipt["worker"])
    require(owners[0] != owners[1] and requests[0] != requests[1], "discovery reused owner")
    conflict = keyed["conflict"]
    key = keyed["first"]["arguments"]["observation_key"]
    exact(conflict["request"]["params"], name="hia_describe",
          arguments={"section": "language", "observation_key": key})
    exact(conflict["response"], id=conflict["request"]["id"])
    error = conflict["response"]["error"]
    exact(error, code=-32603)
    exact(error["data"], code="HIA_OWNER_UNAVAILABLE", observation_key=key,
          tool="hia_describe", request_key=None, retry_action="observe_original")


def ssh_report(directory, sources, runtime):
    report, pin = read(directory / "report.json")
    exact(report, status="PASS", sources=sources, sources_after=sources, cleanup_errors=[],
          environment_profile="private-local-ssh-v1", runtime_binary_sha256=runtime)
    checks(report, "private_same_user_host_and_resource_properties_observed")
    cleanup, cleanup_pin = read(directory / "private-local-ssh-cleanup.json")
    exact(cleanup, errors=[], existing_ssh_configuration_restored_or_modified=False,
          original_daemon_returncode=0,
          removed_private_credentials=["client_key", "host_key", "authorized_keys"])
    require(re.fullmatch("[1-9][0-9]*", report["elapsed_ns"]), "invalid duration")
    return report, dict(report_sha256=pin, cleanup_sha256=cleanup_pin, elapsed_ns=report["elapsed_ns"],
                        transport_sessions=len(report["transport_sessions"]), checks=len(report["checks"]),
                        calls=len(report["calls"]))


def development(report, cold_sha256):
    exact(report, cold_report_sha256=cold_sha256)
    checks(report, "eleven_tool_scripted_loop", "restart_exact_replay_without_new_job",
           "native_lease_survives_rollback_and_release_refuses", "wrong_pin_unknown_keeps_original_job_across_restart",
           "assembly_v2_twelve_tool_native_cycle", "assembly_v2_restart_replays_without_new_job",
           "keyed_discovery_original_fresh_and_conflict", "keyed_discovery_restart_retains_both_workers")
    discovery(report["keyed_discovery"])
    exact(report["old_operation_observation"], state="succeeded", terminal_publication_confirmed=True)
    failed = report["wrong_pin_original_failure"]
    for key in ("response", "repeat", "after_restart"):
        exact(failed[key], status="unknown", operation=failed["response"]["operation"])
    exact(failed["owner_status"], state="failed", exit_code=2, terminal_publication_confirmed=True,
          job_id=failed["response"]["operation"]["job_id"])
    v2 = report["assembly_v2"]
    exact(v2, status="PASS")
    tools = {x["tool"] for x in report["calls"]}
    complete = {x["tool"] for x in v2["calls"]}
    require(len(tools) == 11 and len(complete) == 12 and tools < complete, "tool coverage differs")
    require([x["tool"] for x in v2["restart_replays"]] == ["hia_candidate", "hia_slot_status"],
            "assembly replay differs")
    return dict(tools=len(tools), assembly_tools=len(complete), assembly_calls=len(v2["calls"]))


def lease_cycle(scene):
    adopted, restored = scene["adoption"], scene["rollback"]
    exact(adopted, current={"generation": "1", "epoch": "1"})
    exact(restored, current={"generation": "0", "epoch": "2"})
    rows = scene["lease_observations"]
    require(len(rows) == 3 and rows[0]["lease"] == rows[1]["lease"], "held lease lost")
    for item, target, arg in zip(rows, (adopted, adopted, restored), (255, 128, 0)):
        exact(item, argument=arg)
        binding = dict(artifact=target["active_artifact"], generation=target["current"]["generation"])
        exact(item["lease"], **binding)
        exact(item["observation"], status="returned", values=[(arg + 7) & 255],
              termination_confirmed=True, **binding)
    require(len(scene["released"]) == 2 and all(r["released"] is True for r in scene["released"]),
            "lease release missing")
    exact(scene["released_lease_refusal"], ok=False)
    exact(scene["released_lease_refusal"]["error"], code="E_HIA_LEASE")
    return dict(calls=len(scene["calls"]), lease_invocations=len(rows), released_leases=2)


def execution(report, cold_pin):
    exact(report, cold_report_sha256=cold_pin)
    checks(report, "selfhost_MCP_object_executed_all_256_u8_inputs",
           "selfhost_execution_pair_actual_MCP_evaluated_all_256_inputs",
           "native_leaf_execution_pair_actual_MCP_evaluated_all_256_inputs",
           "selfhost_execution_MCP_adoption_replay_keeps_original_owner",
           "native_leaf_execution_MCP_adoption_replay_keeps_original_owner",
           "native_slot_status_key_conflict_keeps_original_owner",
           "native_slot_status_restart_keeps_original_snapshot_and_provenance")
    discovery(report["keyed_discovery"])
    slot = report["native_slot_status"]
    exact(slot, status="PASS")
    snapshots = slot["observations"]
    require(set(snapshots) == {"missing", "held-before-rollback", "held-after-rollback", "released"},
            "missing slot snapshot")
    require(len({slot["original_workers"][name]["owner"]["id"] for name in snapshots}) == 4,
            "slot owner reused")
    exact(slot, restart_replay=snapshots["held-before-rollback"]["response"],
          missing_replay_after_creation=snapshots["missing"]["response"])
    return dict(shared=lease_cycle(report["selfhost_scalar_shared_execution"]),
                leaf=lease_cycle(report["selfhost_scalar_leaf_execution"]), slot_snapshots=len(snapshots))


def arm_objects(report, cold_pin):
    exact(report, cold_report_sha256=cold_pin)
    checks(report, "hosted_arm64_proof_actual_sdist_wheel_and_installed_source_binding",
           "native_arm64_two_actual_matching_cold_components",
           "native_core_arm64_three_actual_matching_cold_components",
           "native_json_core_arm64_six_actual_matching_cold_components")
    discovery(report["keyed_discovery"])
    targets = {"macos": ("arm64-apple-macos13", "MACHO64"), "android": ("aarch64-linux-android", "ELF64")}
    summary = {}
    for key, proofs in (("hosted_arm64_objects", (False,)), ("hosted_arm64_object_proofs", (True,)),
                        ("native_arm64_owner_objects", (False, True)),
                        ("native_core_arm64_owner_objects", (False, True)),
                        ("native_json_core_arm64_owner_objects", (False, True))):
        cases = report[key]
        expected = {(name, proof) for name in targets for proof in proofs}
        for case in cases:
            exact(case, status="PASS")
            exact(case["scope"], output_kind="object", target_native_calls=0, target_hardware_observed=False,
                  target_linked_or_loaded=False, activation_attempted=False)
            name = case["selection"]["label"]
            item = (name, case.get("proof_profile") is not None)
            require(item in expected, "unexpected ARM target or proof selection")
            expected.remove(item)
            target, kind = targets[name]
            exact(case["selection"], target=target, format=kind)
            if len(proofs) == 2:
                exact(case, owner_inputs_after=case["owner_inputs_before"])
        require(not expected, "missing ARM target or proof selection")
        summary[key] = len(cases)
    return dict(scenarios=summary, target_native_calls=0, target_hardware_observed=False)


def typed_workspace(report, cold_pin):
    exact(report, cold_report_sha256=cold_pin)
    checks(report, "typed_workspace_actual_MCP_SSH_compile_only",
           "typed_workspace_original_raw_module_Core_ELF_binding",
           "typed_workspace_machine_proof_and_execution_routes_refused",
           "typed_workspace_restart_replay_keeps_original_owner")
    discovery(report["keyed_discovery"])
    scene = report["typed_workspace"]
    exact(scene, status="PASS", owner_manifests_after=scene["owner_manifests_before"],
          replay=scene["observation"]["emission_response"])
    exact(scene["scope"], owners=["graph", "object", "linker"], target_executed=False,
          independent_machine_proof_executed=False)
    for label in ("original_owner_terminal", "owner_after_replay"):
        exact(scene[label], job_id=scene["original_owner"]["id"], exit_code=0,
              state="succeeded", terminal_publication_confirmed=True)
    manifests = {}
    for role in ("graph", "object", "linker"):
        snapshot = scene["owner_manifests_before"][role]
        digest = sha256(snapshot["raw_utf8"].encode("utf-8")).hexdigest()
        exact(snapshot, sha256=digest)
        exact(scene["operator_selection"], **{f"typed_scalar_workspace_{role}_manifest_sha256": digest})
        manifests[role] = digest
    return dict(workspace_calls=len(scene["calls"]), manifests=manifests, target_executed=False)


def module(stage, install, worker, report):
    suffix, leaf, variant, selection = PROFILES[stage]
    profile = "module-built-classic-v9-" + suffix + "object-development-v1"
    exact(report["scope"], selected_profile=profile, object_only=True, generated_object_invocations=0,
          development_only=True, production_deployed=False)
    checks(report, "exact_sources_and_installation_unchanged", "fresh_worker_complete_original_refusal_group_observed",
           "public_tool_cannot_select_admin_profile_or_launch_worker", "complete_f0_resource_export_refused_by_original_core",
           "adoption_rollback_and_slot_access_refused_before_effects")
    manifest = sha256((install / "installation-files" / leaf).read_bytes()).hexdigest()
    receipt, receipt_pin = read(install / "installation-result.json")
    exact(receipt, manifest_sha256=manifest)
    exact(report[selection], manifest_sha256=manifest)
    local, worker_pin = read(worker / "report.json")
    exact(local, status=f"ACTUAL_INSTALLED_CURRENT_V9_{variant}_WORKER_TOOL_PATH_PASS",
          manifest_sha256=manifest, installation=report["installation"])
    checks(local)
    old = terminal(report["original_controller_terminal_jobs"])
    fresh = terminal(report["final_owned_jobs"])
    require(old.isdisjoint(fresh), "controller inventories overlap")
    objects = {}
    for label, file in (("word", "candidate.o"), ("complete", "complete-compiler.o")):
        raw = (worker / file).read_bytes()
        obj = objects[label] = dict(bytes=len(raw), sha256=sha256(raw).hexdigest())
        exact(report["expected_object_observations"][label], **obj)
        replay(report["subjects"][label], old, fresh, obj)
    exact(local["complete_compiler"], complete_compiler_object_emitted=True, native_target_executions=0,
          fresh_worker_request_replay_equal=True, object_sha256=objects["complete"]["sha256"],
          object_bytes=objects["complete"]["bytes"], functions=126, blocks=1520, operations=8057)
    return objects, dict(profile=profile, manifest_sha256=manifest, installation_report_sha256=receipt_pin,
                         worker_report_sha256=worker_pin,
                         worker_checks=len(local["checks"]), worker_processes=len(local["worker_calls"]),
                         original_jobs=len(old), fresh_jobs=len(fresh))


def summarize(chain, modules, ssh, hepta, runtime, binary, extended=False, arm64=False, typed=False):
    for commit in (hepta, runtime):
        require(re.fullmatch("[0-9a-f]{40}", commit), "expected exact commit")
    require(re.fullmatch("[0-9a-f]{64}", binary), "expected runtime binary digest")
    source, _ = read(ssh / "default" / "report.json")
    sources = source["sources"]
    require(set(sources) == {"hepta", "runtime"}, "unexpected source")
    for name, commit in (("hepta", hepta), ("runtime", runtime)):
        identity = sources[name]
        require(set(identity) == {"commit", "tree"} and re.fullmatch("[0-9a-f]{40}", identity["tree"]),
                "invalid tree")
        exact(identity, commit=commit)
    chain_result, chain_pin = read(chain / "chain.json")
    exact(chain_result, status="LOCAL_M3_DEVELOPMENT_CHAIN_PASS", head=hepta)
    steps = {row["step"]: row for row in chain_result["steps"]}
    require(len(steps) == len(chain_result["steps"]), "duplicate chain step")
    cold, cold_pin = read(chain / "cold.json")
    exact(steps["cold"], sha256=cold_pin)
    exact(cold, status="COLD_SELFHOST_REPLAY_PASS", qualification_wall_limit_seconds=180)
    require(checks(cold) == 11 and len(cold["generation_sha256"]) == 3
            and len(set(cold["generation_sha256"])) == 1, "missing cold fixed point")
    default, result = ssh_report(ssh / "default", sources, binary)
    result.update(development(default, cold_pin))
    profiles = {}
    objects = None
    for stage in PROFILES:
        report, row = ssh_report(ssh / (stage + "-mcp"), sources, binary)
        home = modules if stage in {"m0", "m0core"} else chain
        worker = home / (stage + "-worker")
        observed, extra = module(stage, (modules if stage == "m0core" else chain) / stage, worker, report)
        if stage != "m0core":
            exact(steps[stage], sha256=extra["installation_report_sha256"], returncode=0)
        if stage not in {"m0", "m0core"}:
            exact(steps[stage + "-worker"], sha256=extra["worker_report_sha256"], returncode=0)
        require(objects is None or observed == objects, "profile object bytes diverge")
        objects = observed
        profiles[stage] = {**row, **extra}
    summary = dict(schema="hepta.audit.hia-mcp-development-summary.v1", sources=sources,
                runtime_binary_sha256=binary, chain_sha256=chain_pin, cold_report_sha256=cold_pin,
                environment_profile="private-local-ssh-v1", default=result, modules=profiles, objects=objects)
    if extended:
        report, extra = ssh_report(ssh / "extended", sources, binary)
        summary["execution"] = {**extra, **execution(report, cold_pin)}
    if arm64:
        report, extra = ssh_report(ssh / "arm64", sources, binary)
        summary["arm64"] = {**extra, **arm_objects(report, cold_pin)}
    if typed:
        report, extra = ssh_report(ssh / "typed", sources, binary)
        summary["typed"] = {**extra, **typed_workspace(report, cold_pin)}
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("chain", "modules", "ssh", "hepta", "runtime", "binary"):
        parser.add_argument("--" + field, type=Path if field in {"chain", "modules", "ssh"} else str, required=True)
    parser.add_argument("--extended", action="store_true", help="Also require the selfhost and native slot cycle")
    parser.add_argument("--arm64", action="store_true", help="Also require all hosted and native ARM object paths")
    parser.add_argument("--typed", action="store_true", help="Also require the Typed workspace ELF cycle")
    print(json.dumps(summarize(**vars(parser.parse_args())), sort_keys=True, indent=2))
