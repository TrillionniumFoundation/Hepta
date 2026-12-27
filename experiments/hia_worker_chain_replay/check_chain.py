"""Read local, trusted e34644b qualification evidence. No build or execution."""
from __future__ import annotations
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "hia_pair_select8"))
import cold_native as cold

HEAD = "e34644b877621cb6e549c15f2cfd2f894d1b24ae"
TREE = "8ce93732979a069a2bd9ccf08fa43bd65eb8453b"
CHECKS = "20615abd4b690e737b5732ac817b793b3fbe6e9dbb05706ef486fd6f50717554"
OBJ = "f84ed62f275337a0aad8d69a4216116efb6791147b468d9f04f69d2f11f344f6"
MANIFESTS = {
    "m0": "module-manifest.json", "install": "module-generation-manifest.json",
    "core": "module-generation-core-manifest.json", "json-core": "module-generation-json-core-manifest.json",
}
PUBLISHED = {
    "install": "CURRENT_V9_GENERATION_INSTALLATION_PUBLISHED",
    "core": "CURRENT_M3_NATIVE_CORE_COMPOSITION_PUBLISHED",
    "json-core": "CURRENT_M3_NATIVE_JSON_CORE_COMPOSITION_PUBLISHED",
}
ROLES = {"install": "generation_installation", "core": "native_core_installation",
         "json-core": "native_json_installation"}


def require(flag, message):
    if not flag:
        raise ValueError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def owner_ok(owner):
    return (owner["status"] == "OWNED_PROCESS_COMPLETED" and type(owner["returncode"]) is int
            and owner["returncode"] == 0 and owner["timed_out"] is False
            and owner["exit_observed_before_deadline"] is True and owner["cleanup"]["complete"] is True
            and owner["cleanup"]["observed_echild"] is True)


def inventory(checks):
    require(type(checks) is dict and len(checks) == 19 and cold._json_sha(sorted(checks)) == CHECKS
            and all(v is True for v in checks.values()), "object Worker check set differs")


class LocalInputs:
    """Recheck every inspected input before emitting the summary."""

    def __init__(self, root):
        self.root = root
        self.files = {}

    def read(self, name, *, empty=False):
        relative = Path(name)
        require(not relative.is_absolute() and ".." not in relative.parts, "expected relative input")
        path = self.root / relative
        size = path.stat().st_size
        require((size or empty) and size < 64 << 20 and path.is_file() and not path.is_symlink(),
                "unexpected input file")
        data = path.read_bytes()
        value = digest(data)
        require(len(data) == size and self.files.setdefault(str(relative), value) == value, "file changed")
        return data

    def report(self, name):
        return cold._decode(self.read(name))

    def check(self):
        for name in list(self.files):
            self.read(name, empty=True)


def checkout(doc):
    require(doc["head"] == HEAD and doc["tree"] == TREE and doc.get("status", "") == "", "checkout drift")


def manifests(inputs):
    records, pins = {}, {}
    for role, filename in MANIFESTS.items():
        folder = f"m3-{role}/installation-files"
        raw = inputs.read(f"{folder}/{filename}")
        doc = cold._decode(raw)
        pin = digest(raw)
        require(len(doc["files"]) == {"m0": 30, "install": 166, "core": 12, "json-core": 17}[role],
                "installation inventory differs")
        for leaf, entry in doc["files"].items():
            require(Path(leaf).name == leaf, "non-leaf manifest path")
            data = inputs.read(f"{folder}/{leaf}", empty=True)
            require(digest(data) == entry["sha256"] and len(data) == entry["bytes"], "manifest file drift")
        if role in ("core", "json-core"):
            checkout(doc["checkout"])
            link = doc["module_manifest_pin" if role == "core" else "core_manifest_pin"]
            previous = pins["install" if role == "core" else "core"]
            require(all(link[k] == previous[k] for k in ("sha256", "bytes")), "predecessor pin differs")
        if role == "install":
            require(doc["baseline_module_manifest_sha256"] == pins["m0"]["sha256"], "baseline drift")
        records[role] = doc
        pins[role] = dict(sha256=pin, bytes=len(raw), files=len(doc["files"]))
    return records, pins

def verify_chain(inputs, cold_sha):
    records, pins = manifests(inputs)
    baseline = inputs.report("m3-m0/report.json")
    checkout(baseline["source_checkout"])
    require(baseline["status"] == "CURRENT_V9_MODULE_WORKER_INSTALLATION_PASS"
            and baseline["source_unchanged"] is True and baseline["cold_report_sha256"] == cold_sha
            and baseline["source_map_sha256"] == records["m0"]["source_map_sha256"]
            and all(owner_ok(row["owner"]) for row in baseline["stages"])
            and sum(row["completed_native_calls"] for row in baseline["stages"]) == 38, "M0 differs")
    generation = inputs.report("m3-gen/report.json")
    result = inputs.report("m3-gen/result.json")
    checkout(generation["baseline"])
    require(generation["status"] == "PASS" and result["status"] == "EXPERIMENT_COMPLETED"
            and generation["completed_native_calls"] == result["completed_native_calls"] == 175
            and generation["completed_transitions"] == 3 and owner_ok(result["owner"])
            and generation["all_published_products_reconciled_after_ECHILD"] is True
            and result["report_sha256"] == inputs.files["m3-gen/report.json"]
            and records["install"]["generation_result_sha256"] == inputs.files["m3-gen/result.json"]
            and records["install"]["generation_inputs_sha256"] == generation["inputs_sha256"]
            == digest(inputs.read("m3-gen/inputs.json")), "generation chain differs")
    controls = {}
    for role, status in PUBLISHED.items():
        good = inputs.report(f"m3-{role}/installation-result.json")
        stop = inputs.report(f"m3-{role}-interrupted/installation-result.json")
        owner = stop["owner"]
        require(good["head"] == stop["head"] == HEAD and good["status"] == status
                and good["manifest_sha256"] == pins[role]["sha256"] and good["manifest_published"] is True
                and good["full_cold_qualification_inherited"] is False and owner_ok(good["owner"])
                and stop["status"] == "HOLD" and stop["manifest_published"] is False
                and stop["controlled_interrupt_requested"] is True
                and stop["reason"] == "CONTROLLED_INTERRUPTION_OBSERVED_NOT_ADMITTED"
                and owner["returncode"] == -15 and owner["timed_out"] is False
                and owner["cleanup"]["complete"] is owner["cleanup"]["observed_echild"] is True
                and not (inputs.root / f"m3-{role}-interrupted/installation-files" / MANIFESTS[role]).exists(),
                "interruption or publication differs")
        if role == "install":
            continue
        record = inputs.report(f"m3-{role}-controls/report.json")
        checkout(record["source_checkout"])
        checkout(record["source_checkout_after"])
        label = role.upper().replace("-", "_")
        require(record["status"] == "ACTUAL_CURRENT_M3_NATIVE_" + label + "_CONTROLS_PASS"
                and record["source_unchanged"] is True and record["manifest_sha256"] == pins[role]["sha256"]
                and all(owner_ok(case["owner"]) for case in record["native_cases"]), "installation controls")
        fields = ("native_cases", "package_positives", "package_rejections")
        controls[role] = {k: len(record[k]) for k in fields}
        require(list(controls[role].values()) == [3 if role == "core" else 5, 2, 12], "control counts")
    return records, pins, controls


def worker(inputs, records, pins):
    base = "m3-json-core-worker"
    report = inputs.report(base + "/report.json")
    inventory(report["checks"])
    require(report["status"] == "ACTUAL_INSTALLED_CURRENT_V9_GENERATION_NATIVE_JSON_CORE_WORKER_TOOL_PATH_PASS"
            and report["manifest_sha256"] == pins["json-core"]["sha256"]
            and report["source_map_sha256"] == records["json-core"]["source_map_sha256"]
            and report["generation_installation"]["baseline_module_manifest_sha256"] == pins["m0"]["sha256"]
            and all(report[field]["manifest_sha256"] == pins[role]["sha256"]
                    and report[field]["source_map_sha256"] == records[role]["source_map_sha256"]
                    for role, field in ROLES.items()), "wrong Worker identity")
    scope, compiler = report["scope"], report["complete_compiler"]
    require(scope["actual_installed_worker"] is scope["object_only"] is True
            and all(scope[k] is False for k in ("default_selected", "full_cold_qualification_passed",
                                               "rust_mcp_exercised", "ssh_exercised"))
            and scope["generated_object_invocations"] == compiler["native_target_executions"] == 0
            and compiler["source_sha256"] == cold.COMPILER_SOURCE_SHA
            and compiler["object_sha256"] == OBJ and compiler["object_bytes"] == 629272
            and compiler["all_original_function_bodies_retained"] is True
            and compiler["complete_compiler_object_emitted"] is True
            and compiler["full_compiler_execution_claimed"] is compiler["compiler_entry_f0_exported"] is False,
            "different object or scope")
    refusals = {name: response["error"]["code"] for name, response in report["execution_refusals"].items()}
    require(refusals == {"hia_" + k: "E_HIA_MODULE_V9_PROFILE"
                         for k in ("adopt", "evaluate", "rollback", "slot_status")}
            and report["shared_refusal"]["error"]["code"] == "E_HIA_SELFHOST_PROFILE",
            "execution or shared output refusal drift")
    calls = report["worker_calls"]
    require(len(calls) == 73 and len(report["tool_calls"]) == 71
            and Counter(x["name"] for x in calls) == Counter(x["tool"] for x in report["tool_calls"])
            + Counter({"installation-manifest": 1, "hia_emit": 1}), "call inventory differs")
    times = []
    for index, row in enumerate(calls):
        name = f"worker-{index:03d}"
        require(row["directory"] == name, "wrong process sequence")
        prefix = f"{base}/{name}/"
        process = inputs.report(prefix + "owner.json")
        require(row["owner"] == dict(process, receipt_sha256=inputs.files[prefix + "owner.json"],
                                      supervisor_returncode=0)
                and owner_ok(process) and process["qualification_seconds"] == 45
                and process["cleanup_seconds"] == 3, "wrong supervisor receipt or timeout")
        for stream, leaf in (("stdin", "stdin.bin"), ("stdout", "stdout.raw"), ("stderr", "stderr.raw")):
            require(digest(inputs.read(prefix + leaf, empty=True)) == row[stream + "_sha256"], "stream differs")
        start, = (x["monotonic_ns"] for x in process["events"] if x["kind"] == "qualification_started")
        end, = (x["monotonic_ns"] for x in process["events"] if x["kind"] == "qualification_exit_observed")
        require(0 <= end - start <= 45_000_000_000, "process timing differs")
        times.append({"index": index, "tool": row["name"], "observed_ns": end - start})
    require(calls[36]["name"] == calls[38]["name"] == "hia_emit" and calls[37]["name"] == "hia_verify"
            and all(calls[36][k] == calls[38][k] for k in ("stdin_sha256", "stdout_sha256")),
            "compiler request replay differs")
    fields = ("functions", "blocks", "operations", "object_bytes", "object_sha256", "source_sha256",
              "all_original_function_bodies_retained", "compiler_entry_f0_exported",
              "canonical_core_sha256", "native_target_executions", "full_compiler_execution_claimed")
    return {"compiler": {k: compiler[k] for k in fields}, "scope": scope,
            "tool_calls": len(report["tool_calls"]), "processes": len(calls), "refusals": refusals,
            "worker_checks": report["checks"], "times": times,
            "slowest": max(times, key=lambda item: item["observed_ns"])}


def summarize(root, cold_path, cold_sha, worker_sha):
    sources, captures, _, _, _ = cold._capture(cold_path, cold_sha)
    inputs = LocalInputs(root)
    path = "m3-json-core-worker/report.json"
    require(digest(inputs.read(path)) == worker_sha, "wrong Worker report")
    records, pins, controls = verify_chain(inputs, cold_sha)
    summary = worker(inputs, records, pins)
    inputs.check()
    require(cold.current_sources() == sources and all(cold._read(x.path, len(x.raw)) == x for x in captures),
            "source or cold evidence changed")
    return {"schema": "hia.current-worker-chain.v1", "head": HEAD, "tree": TREE,
            "cold_sha256": cold_sha, "worker_sha256": worker_sha,
            "cold_elapsed_ns": cold._decode(captures[0].raw)["wall_elapsed_ns"],
            "manifest_files": sum(row["files"] for row in pins.values()), "manifest_pins": pins,
            "installation_controls": controls, "controlled_installation_interruptions": 3,
            "m0_native_calls": 38, "m3_generation_calls": 175, "m3_transitions": 3,
            "checked_local_files": len(inputs.files), "checked_inventory_sha256": cold._json_sha(inputs.files),
            "reports": {k: v for k, v in inputs.files.items() if k.endswith(
                ("/report.json", "/result.json", "/installation-result.json"))}, **summary}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--worker-sha256", required=True)
    parser.add_argument("--cold", type=Path, required=True)
    parser.add_argument("--cold-sha256", required=True)
    args = parser.parse_args()
    print(json.dumps(summarize(args.work, args.cold, args.cold_sha256, args.worker_sha256),
                     indent=2, sort_keys=True))

