#!/usr/bin/env python3
"""Review retained current-Core Android originals; never invoke a device."""
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).parent)
payload = json.loads((ROOT / "android-complete-originals-payload.json").read_bytes())
seal = json.loads((ROOT / "android-seal.json").read_bytes())
def require(ok, label):
    if not ok:
        raise AssertionError(label)
def pin(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()}
def check_pin(data, reference, label):
    actual = pin(data)
    require(all(actual[k] == reference[k] for k in ("bytes", "sha256", "git_blob") if k in reference), label)
    return actual
reports = payload["complete_report_originals"]
effects = payload["complete_originals"]
for name, record in list(reports.items()) + list(effects.items()):
    check_pin(record["utf8"].encode(), record["ref"], "complete original " + name)
require(len(reports) == 13 and len(effects) == 100, "all report and effect originals")
outer = json.loads(reports["outer_report"]["utf8"])
inner = json.loads(reports["original_report"]["utf8"])
build = json.loads(reports["build_original_report"]["utf8"])
evidence = json.loads(reports["build_build_evidence"]["utf8"])
plan = json.loads(reports["actual_plan"]["utf8"])
pair = {"core": "b9319740f37d115735655490a5f3a89a5132cd19", "runtime": "db57d18fba2ea3b3cee3cc5a97ab5467a6d32d2f"}
require(outer["source_pair"] == payload["source_pair"] == seal["source_pair"] == pair, "exact source pair metadata")
require(inner["final_core"] == pair["core"], "actual current Core")
require(inner["status"] == build["status"] == "PASS" and outer["status"] == "PASS_ORIGINAL_CURRENT_PAIR_ANDROID_A_B_A", "actual original statuses")
require(outer["error"] is None and not outer["closure"] and outer["original_main_returncode"] == 0, "outer original closure")
require(outer["whole_seconds"] == 960 and outer["original_device_seconds"] == inner["whole_seconds"] == 900, "original whole deadlines")
require(outer["original_cleanup_reserve"] == inner["cleanup_reserve"] == 90, "original cleanup reserve")
require(inner["elapsed"] < 900 and outer["elapsed_seconds"] < 960, "original deadlines met")
require(len(outer["commands"]) == 564, "all original commands")
for command in outer["commands"]:
    require(command["returncode"] == 0 and command["ECHILD"] and command["group_absent"], "outer command exit and reaping")
    require(not command["timed_out"] and not command["cleanup_errors"], "outer command deadline/cleanup")
require(build["device_commands"] == build["installations"] == 0, "build and actual consumer kept distinct")
require(len(build["commands"]) == 16 and all(x["returncode"] == 0 for x in build["commands"]), "original build commands")
require(outer["original_rounds"] == inner["rounds"] and outer["original_steps"] == inner["steps"], "outer binds actual inner rounds")
require(inner["source_before"] == inner["source_after"] == build["source_before"] == build["source_after"], "original complete source metadata unchanged")
source = inner["source_before"]
require(source["commit"] == pair["core"] and source["tree"] == "a12e52ce85da0ad483b8fc8b68351335323bb7b7" and source["files"] == 7452, "original full Core identity")
require(len(source["physical"]) == 7452, "all original physical source rows")
release_source = json.loads((ROOT / "release-selected-originals/qualification__source-before.json").read_bytes())
rows = {x["path"]: x for x in release_source["sources"]["hepta"]["files"]}
require(set(rows) == set(source["physical"]), "Android physical path inventory matches complete release Core")
for path, metadata in source["physical"].items():
    require(metadata["st_size"] == rows[path]["bytes"], "source size " + path)
    require((metadata["st_mode"] & 0o777) == int(rows[path]["mode"][-3:], 8), "source mode " + path)
for key in ("source", "git", "tool_domains"):
    before = outer[key + "_before"]
    after = outer[key + "_after"]
    require(before["sha256"] == after["sha256"] and before["bytes"] == after["bytes"], key + " original domain before/after")
require(outer["server_starts"] == outer["server_stops"] == 0 and outer["remote_before"]["server_mutations"] == outer["remote_after"]["server_mutations"] == 0, "existing remote service unchanged")
cleanup = outer["tunnel_cleanup"]
require(cleanup["ECHILD"] and cleanup["group_absent"] and not cleanup["errors"] and cleanup["remote_daemon_signal_count"] == 0, "only owned local SSH cleaned")
require(len(payload["all_device_requests"]) == 515 and len(payload["effects"]) == 25, "complete request and effect counts")
effect_results = []
for effect in payload["effects"]:
    stem = effect["stem"]
    req = json.loads(effects[stem + ".request.json"]["utf8"])
    result = json.loads(effects[stem + ".result.json"]["utf8"])
    require(req == effect["request"] and result == effect["result"], "original effect metadata equality")
    require(req["operation_key"] == inner["operation_key"] and req["status"] == "STARTED", "exact original operation")
    require(result["status"] == "COMPLETED", "effect terminal")
    for stream in ("stdout", "stderr"):
        raw = effects[stem + "." + stream]["utf8"].encode()
        require(len(raw) == result[stream + "_total_bytes"] and hashlib.sha256(raw).hexdigest() == result[stream + "_sha256"], "complete original effect stream")
    expected_exit = 1 if stem == "0209-install-B" else 0
    require(result["returncode"] == expected_exit, "original expected refusal vs actual completion")
    effect_results.append({"stem": stem, "returncode": result["returncode"],
                           "stdout": check_pin(effects[stem + ".stdout"]["utf8"].encode(), effects[stem + ".stdout"]["ref"], stem)})
require(inner["original_R_refusal"] and "INSTALL_FAILED_ALREADY_EXISTS" in effects["0209-install-B.stdout"]["utf8"], "actual original R refusal")
require(" -R " in " ".join(json.loads(effects["0209-install-B.request.json"]["utf8"])["argv"]), "explicit original R command")
expected_generations = ["A", "A", "B", "B", "A", "A"]
round_records = []
for i, round_record in enumerate(inner["rounds"], 1):
    matches = [name for name in effects if re.fullmatch(r"\d+-trial-" + str(i) + r"\.stdout", name)]
    require(len(matches) == 1, "one original round stdout")
    name = matches[0]
    raw = effects[name]["utf8"]
    parsed = {}
    for line in raw.splitlines():
        if line.startswith("INSTRUMENTATION_RESULT: "):
            key, value = line[len("INSTRUMENTATION_RESULT: "):].split("=", 1)
            require(key not in parsed, "unique instrumentation key")
            parsed[key] = value
    require(parsed == round_record and "INSTRUMENTATION_CODE: -1" in raw, "exact original successful round")
    require(parsed["generation"] == expected_generations[i-1] and parsed["source"] == pair["core"], "actual A/A/B/B/A/A")
    require(parsed["verified"] == "round-" + str(i) + "-checks-936", "original internal compare completion")
    require(parsed["uid"] == "10496" and parsed["package"] == plan["package"], "same package UID")
    require(parsed["previous"] == (expected_generations[i-2] if i > 1 else ""), "persistent previous generation")
    round_records.append({**parsed, "original_stdout": check_pin(raw.encode(), effects[name]["ref"], "round output")})
require(len({x["pid"] for x in round_records}) == 6 and len(round_records) == inner["processes"] == outer["processes"] == 6, "six fresh processes")
require(len(inner["native_relation"]["functions"]) == 18 and len(inner["native_relation"]["objects"]) == 2, "current Core native object relation")
for key in ("package_removed", "stage_removed", "restored_exact_A"):
    require(inner[key] and outer[key], "original " + key)
require(not inner["unknown_effect"] and not outer["prior_qualification_transferred"], "no unknown effects or inherited qualification")
require(outer["runtime_code_consumed"] is False and outer["whole_android_release_qualified"] is False and outer["android_worker_supported"] is False, "original Runtime scope")
require(inner["whole_android_release_qualified"] is False and inner["android_worker_supported"] is False, "original Android scope")
prep = json.loads((ROOT / "android-preparation.json").read_bytes())
input_data = json.loads(prep["preparation"]["input"]["utf8"])
java = input_data["sources"]["Probe.java"].encode()
c = (ROOT / "android-probe.c").read_bytes()
check_pin(java, evidence["build_inputs"]["Probe.java"], "actual Java probe build input")
require(hashlib.sha256(java).hexdigest() == "c090a94354920944fe2c9fc417f85a15ad4fb8d6459175a7033722524d1dd293", "reviewed original Java probe")
require(pin(c)["git_blob"] == "cb6e798ed4c5c91dc85fd22da90e9d191e21f1b2", "reviewed original JNI probe")
result = {"schema":"hepta.audit.current-android-originals-root-review.v1",
    "status":"PASS_COMPLETE_ORIGINALS_AND_ACTUAL_SIX_ROUND_TRANSITIONS",
    "source_pair":pair, "source_tree":source["tree"], "source_files":source["files"],
    "complete_original_report_files":13, "complete_effect_files":100, "original_device_requests":515,
    "actual_outer_commands":564, "original_outer_commands_zero_and_reaped":True,
    "source_metadata_unchanged":True, "release_core_path_size_mode_inventory_equal":True,
    "device_source_bytes_rehashed_by_this_review":False,
    "original_inner_seconds":inner["elapsed"], "original_outer_seconds":outer["elapsed_seconds"],
    "original_deadlines":{"inner":900,"outer":960,"cleanup_reserve":90},
    "actual_rounds":round_records, "effect_results":effect_results, "native_functions":18,"native_objects":2,
    "comparison_count":{"reported":5616,"derivation":"18 functions x (10 boundary + 3 null/extent) x 4 JNI calls x 6 rounds",
        "original_stdout_success_markers":6,"individual_return_values_printed":False,
        "basis":"Reviewed pinned JNI code compares actual return values and code bytes internally; pinned Java probe requires 234 comparisons at each of initial/service/activity/final stages before writing its 936 completion marker.",
        "jni_probe":pin(c),"java_probe":pin(java)},
    "original_R_install_refusal":True,"exact_A_restored":True,"package_and_stage_removed":True,
    "scope":seal["scope"],"new_device_execution":False,"whole_android_release_qualified":False,
    "android_worker_supported":False,"runtime_code_consumed":False}
dest = ROOT / "android-current-originals-root-review.json"
dest.write_text(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
print(json.dumps({"status":result["status"],"output":str(dest),"pin":pin(dest.read_bytes()),
                  "rounds":6,"effects":25,"complete_original_files":113}))

