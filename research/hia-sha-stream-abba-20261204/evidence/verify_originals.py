#!/usr/bin/env python3
"""Read the complete retained component/ABBA records; execute no native code.

The original owner request stays private because it records host paths. This
reader requires that original when checking its complete-byte SHA. A published
projection of that request cannot substitute for it. Source inventories are
cross-related here; this is not a new physical checkout or cold qualification.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from fractions import Fraction
from pathlib import Path
from statistics import median

HEAD = "fe44bea60685fc11ffe64de841037d61990fbf97"
TREE = "a62edd1f17b285417b239f9f62952abdcad17f00"
OWNER = "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"
B3 = "acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9"


def require(value, message):
    if not value:
        raise ValueError(message)


def integer(value, message):
    require(type(value) is int, message)
    return value


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def strict_json(raw):
    def pairs(items):
        out = {}
        for key, value in items:
            require(key not in out, "duplicate JSON key")
            out[key] = value
        return out
    return json.loads(raw, object_pairs_hook=pairs)


def verify(root):
    captured = {}

    def raw(name):
        value = (root / name).read_bytes()
        captured[name] = {"bytes": len(value), "sha256": hashlib.sha256(value).hexdigest()}
        return value

    def read(name):
        return strict_json(raw(name))

    pins = read("PHYSICAL-READBACK-PINS.json")
    require(len(pins) == 12, "complete physical original inventory differs")
    for name, pin in pins.items():
        raw(name)
        require(captured[name] == pin, "complete retained bytes differ: " + name)

    source = read("native-controls-v1/source-before.json")
    files = read("registered-source-prep-v2/FILES.json")
    api = read("API-GIT-MATERIALIZED-PINS.json")
    prep = read("registered-source-prep-v2/RESULT.json")
    require(len(source) == 3911 and len(files) == len(api) == 3913, "source inventory count differs")
    require(files.keys() == api.keys(), "materialized Git path inventory differs")
    for name, row in files.items():
        require({k: row[k] for k in ("blob", "bytes", "mode")} == api[name], "API Git blob/mode/size differs: " + name)
    for name, row in source.items():
        require(row == {"bytes": files[name]["bytes"], "sha256": files[name]["sha256"],
                        "mode": int(files[name]["mode"], 8) & 0o7777}, "component source relationship differs: " + name)
    require(set(files) - set(source) == {"examples/hia_bootstrap/selfhost.hepta", "tests/fixtures/sha256_stream_a7710b5.hepta.txt"}, "source inventory additions differ")
    require(prep["head"] == HEAD and prep["tree"] == TREE and prep["git_clean"] is True
            and prep["all_materialized_git_blobs_and_modes_match"] is True
            and prep["original_qualified_component_inventory_equal"] is True, "registered preparation incomplete")
    require(sum(x["bytes"] for x in files.values()) == prep["materialized_bytes"] == 53591915, "materialized bytes differ")

    component = read("native-controls-v1/RESULT.json")
    native = read("native-controls-v1/native-observations.json")
    vm = read("native-controls-v1/independent-VM-before-native.json")
    aliases = read("native-controls-v1/independent-alias-VM-before-native.json")
    require(component["passed"] is True and component["native_calls"] == 120
            and component["compiler_sha256"] == B3 and component["compiler_unchanged"] is True
            and component["source_unchanged"] is True and component["cold_qualification_granted"] is False,
            "original native component result incomplete")
    require(sum(x["bytes"] for x in source.values()) == component["source_bytes"] == 53086208, "component source bytes differ")
    require(native["complete"] is True and native["tests_run"] == 3
            and all(native[k] == 0 for k in ("errors", "failures", "skips")), "retained native tests incomplete")
    expected = {row["case"]: row for row in vm}
    require(len(vm) == len(expected) == 54 and len(native["observations"]) == 108, "public cases missing or duplicated")
    seen = set()
    for row in native["observations"]:
        key = (row["case"], row["image"])
        require(key not in seen and key[0] in expected and key[1] in ("original", "candidate"), "unexpected public observation")
        seen.add(key)
        witness = expected[key[0]]
        require(all(row[k] == witness[k] for k in ("input_bytes", "input_sha256", "result_u64")), "public witness return/input differs")
        require(row["output_hex"] == witness["output_after_hex"] and row["state_hex"] == witness["state_after_hex"], "complete public output/state differs from independent VM")
        require(row["all_six_canaries_unchanged"] is True and row["full_input_output_state_equal_VM"] is True, "public canaries or VM comparison failed")
    require(seen == {(name, image) for name in expected for image in ("original", "candidate")}, "public image cross-product incomplete")
    alias_expected = {row["case"]: row for row in aliases}
    require(len(alias_expected) == len(aliases) == 6 and len(native["foreign_alias_observations"]) == 12, "alias cases missing")
    seen = set()
    for row in native["foreign_alias_observations"]:
        key = (row["case"], row["image"])
        require(key not in seen and key[0] in alias_expected and key[1] in ("original", "candidate"), "unexpected alias observation")
        seen.add(key)
        witness = alias_expected[key[0]]
        require(all(row[k] == witness[k] for k in ("aliases", "owner_bytes_after_hex", "result_u64")), "whole aliased storage differs from independent VM")
        require(row["complete_storage_equals_original_VM"] is True, "alias comparison failed")
    require(seen == {(name, image) for name in alias_expected for image in ("original", "candidate")}, "alias image cross-product incomplete")
    for label in ("original", "candidate"):
        receipt = read("native-controls-v1/" + label + ".receipt.json")
        product = component["products"][label]
        selected_source = component[label + "_source_sha256"]
        require(receipt["produced_bytes"] == receipt["result_u64"] == receipt["core_u32"] == product["bytes"], "actual compiler return extent differs")
        require(receipt["produced_sha256"] == product["sha256"] and receipt["source_sha256"] == receipt["input_sha256"] == selected_source,
                "actual compiler output/source differs")
        require(receipt["artifact_sha256"] == receipt["image_sha256"] == B3 and receipt["source_unchanged"] is True
                and receipt["forbidden_compiler_modules_loaded"] == [] and receipt["status"] == "returned" and receipt["abi_status"] == 0,
                "actual compiler receipt incomplete")
        require(receipt["limits"] == {"address_bytes": 268435456, "core_dumpable": False, "cpu_seconds": 10,
                    "output_capacity": 1048576, "stack_bytes": 8388608, "workspace_bytes": 1048576}, "compiler limits changed")

    registration_path = root.parent / "research/hia-sha-stream-abba-20261204/REGISTRATION.json"
    registration_raw = registration_path.read_bytes()
    registration = strict_json(registration_raw)
    observer_raw = (registration_path.parent / "measure.py").read_bytes()
    registration_sha = hashlib.sha256(registration_raw).hexdigest()
    observer_sha = hashlib.sha256(observer_raw).hexdigest()
    require(registration_sha == "4358b3a1e711920a22e6e9553b57b614c8b2b5f3b53e73eba80c02f4322e5147"
            and observer_sha == "81ad05c862bf77b65160f97356225cc64d50654ad46bb08228de75cda0d3610a", "registered observer/source changed")
    require(registration["products"] == component["products"] and registration["component_result_sha256"] == captured["native-controls-v1/RESULT.json"]["sha256"], "component registration mismatch")
    require(registration["head"] == HEAD and registration["tree"] == TREE and registration["order"] == ["original", "candidate", "candidate", "original"], "registered identity/order changed")
    for item in registration["inputs"]:
        if item["kind"] == "source":
            row = files[item["path"]]
            require(all(row[k] == item[k] for k in ("bytes", "sha256")) and row["blob"] == item["git_blob"], "registered input Git relationship differs")
        else:
            require(item["id"] == "original-B3" and item["sha256"] == B3 and item["bytes"] == 641344, "registered compiler input differs")

    result = read("abba-v1/RESULT.json")
    observation = read("abba-v1/OBSERVATION.json")
    owner = read("abba-v1/owner.json")
    request = read("abba-v1/owner.json.request.json")
    require(result["owner"] == dict(owner, receipt_sha256=captured["abba-v1/owner.json"]["sha256"], supervisor_returncode=0), "whole original owner differs from result")
    require(owner["request_sha256"] == captured["abba-v1/owner.json.request.json"]["sha256"], "whole original owner request hash differs")
    require(owner["implementation_sha256"] == request["implementation_sha256"] == OWNER, "original supervisor changed")
    start = integer(request["started_ns"], "owner start must be exact integer")
    deadline = integer(request["deadline_ns"], "owner deadline must be exact integer")
    require(deadline - start == 20_000_000_000 and request["qualification_seconds"] == owner["qualification_seconds"] == 20
            and request["cleanup_seconds"] == owner["cleanup_seconds"] == 3, "original owner interval changed")
    require(owner["status"] == "OWNED_PROCESS_COMPLETED" and owner["returncode"] == 0
            and owner["timed_out"] is False and owner["exit_observed_before_deadline"] is True
            and owner["event_overflow"] is False and owner["interrupted_signals"] == [], "original owner not completed")
    cleanup = owner["cleanup"]
    require(cleanup["complete"] is True and cleanup["observed_echild"] is True and cleanup["leader_reaped"] is True
            and cleanup["remaining_direct_children"] == [] and cleanup["errors"] == []
            and cleanup["deadline_exceeded"] is False and 0 <= cleanup["elapsed_ns"] <= 3_000_000_000, "original cleanup incomplete")
    starts = [e for e in owner["events"] if e["kind"] == "qualification_started"]
    exits = [e for e in owner["events"] if e["kind"] == "qualification_exit_observed"]
    require(len(starts) == len(exits) == 1 and starts[0]["pid"] == exits[0]["pid"] == owner["qualification_pid"], "owner process identity mismatch")
    require(start <= starts[0]["monotonic_ns"] <= exits[0]["monotonic_ns"] <= deadline and exits[0]["si_code"] == 1 and exits[0]["si_status"] == 0, "original exit/deadline mismatch")
    require(result["observation_sha256"] == captured["abba-v1/OBSERVATION.json"]["sha256"], "whole observation differs")
    for doc in (result, observation):
        require(doc["passed"] is True and doc["head"] == HEAD and doc["tree"] == TREE
                and doc["source_unchanged"] is True and doc["whole_cold_qualification_granted"] is False, "component ABBA scope/result mismatch")
    require(observation["registration_sha256"] == registration_sha and observation["observer_sha256"] == observer_sha
            and observation["digest_calls"] == 64 and observation["abi_entry_calls"] == 192
            and observation["mapping_resources_closed"] is True and observation["warmups"] == observation["retries"] == 0,
            "ABBA registration/inventory/resource mismatch")
    env = observation["environment"]
    require(env["cpu_affinity_during"] == [env["selected_cpu"]] and env["selected_cpu"] == min(env["cpu_affinity_before"])
            and env["same_process"] is True and env["same_input_output_state_addresses_for_both_images"] is True
            and env["clock"] == "time.monotonic_ns" and env["system"] == "Linux" and env["machine"] == "x86_64", "registered timing environment differs")
    raws = [strict_json(line) for line in raw("abba-v1/RAW.jsonl").splitlines()]
    intents = [strict_json(line) for line in raw("abba-v1/INTENTS.jsonl").splitlines()]
    rows = observation["rows"]
    require(len(raws) == len(intents) == len(rows) == 64, "actual raw sample/intent/observation inventory incomplete")
    schedule = [(block, item, label) for block in range(4) for item in registration["inputs"] for label in registration["order"]]
    references = {}
    previous_end = starts[0]["monotonic_ns"]
    for index, (row, original, intent, (block, item, label)) in enumerate(zip(rows, raws, intents, schedule)):
        identity = {"index": index, "block": block, "input": item["id"], "image": label}
        require(all(doc[k] == v for doc in (row, original, intent) for k, v in identity.items()), "registered raw ABBA schedule differs")
        require(original["post_call_validation"] == "pending" and row["post_call_validation"] == "passed", "raw prevalidation record lost")
        require(all(row[k] == v for k, v in original.items() if k != "post_call_validation"), "actual raw completed work was changed")
        require(intent["state"] == "before-three-ABI-calls", "dispatch intent state differs")
        a, b, elapsed = (integer(row[k], "actual timing must be exact integer") for k in ("started_ns", "ended_ns", "elapsed_ns"))
        require(previous_end <= intent["intent_ns"] <= a < b <= exits[0]["monotonic_ns"] <= deadline and elapsed == b - a, "actual timing violates original interval")
        previous_end = b
        require(row["returncodes"] == [0, 0, 32] and row["complete_three_calls_returned"] is True, "actual ABI calls incomplete")
        require(all(row[k] is True for k in ("all_ten_canaries_unchanged", "digest_equal_independent_sha256", "entire_input_output_state_equal_original")), "complete actual comparison failed")
        product = registration["products"][label]
        mapping = row["before_mapping"]
        require(mapping == row["after_mapping"] and all(mapping[k] == product[k] for k in ("bytes", "sha256")), "complete actual mapped product changed")
        extent = 0
        for region in mapping["regions"]:
            require(region["relative_start"] == extent and region["relative_end"] > extent
                    and "r" in region["permissions"] and "x" in region["permissions"] and "w" not in region["permissions"], "actual full RX coverage failed")
            extent = region["relative_end"]
        require(extent == product["bytes"], "actual mapping leaves a code gap")
        output, state = bytes.fromhex(row["output_hex"]), bytes.fromhex(row["state_hex"])
        require(len(output) == 41 and len(state) == 1201 and output[:32].hex() == item["sha256"], "full output/state/digest incorrect")
        observed = (row["returncodes"], row["output_hex"], row["state_hex"])
        if item["id"] not in references:
            require(label == "original", "first complete reference is not the original")
            references[item["id"]] = observed
        require(observed == references[item["id"]], "whole original/candidate output/state differs")
    summaries, display = [], []
    for item in registration["inputs"]:
        blocks = []
        for block in range(4):
            group = [row for row in rows if row["input"] == item["id"] and row["block"] == block]
            require([row["image"] for row in group] == registration["order"], "all ABBA blocks must remain")
            old = Fraction(group[0]["elapsed_ns"] + group[3]["elapsed_ns"], 2)
            new = Fraction(group[1]["elapsed_ns"] + group[2]["elapsed_ns"], 2)
            ratio = old / new
            blocks.append({"block": block, "original_mean_ns": [old.numerator, old.denominator],
                           "candidate_mean_ns": [new.numerator, new.denominator], "speed_ratio": [ratio.numerator, ratio.denominator]})
        middle = median(Fraction(*b["speed_ratio"]) for b in blocks)
        summaries.append({"input": item["id"], "blocks": blocks, "median_block_speed_ratio": [middle.numerator, middle.denominator]})
        display.append({"input": item["id"], "bytes": item["bytes"], "original_mean_ns": sum(Fraction(*b["original_mean_ns"]) for b in blocks) / 4,
                        "candidate_mean_ns": sum(Fraction(*b["candidate_mean_ns"]) for b in blocks) / 4, "median_block_speed_ratio": middle})
    require(summaries == observation["summaries"] == result["summaries"], "exact Fraction result differs from all retained samples")
    for item in display:
        for key, value in list(item.items()):
            if isinstance(value, Fraction):
                item[key] = {"numerator": value.numerator, "denominator": value.denominator, "decimal": float(value)}
    return {"schema": "hepta.hia.sha-stream-retained-record-readback.v1", "passed": True,
            "source_head": HEAD, "source_tree": TREE, "captured_files": captured,
            "public_VM_pairs": 108, "foreign_alias_VM_pairs": 12, "component_source_inventory": 3911,
            "registered_source_inventory": 3913, "ABBA_samples": 64, "ABI_entries": 192,
            "complete_code_RX_checks": 128, "retries": 0, "warmups": 0,
            "original_work_ns": 20_000_000_000, "original_cleanup_ns": 3_000_000_000,
            "worker_observed_ns": exits[0]["monotonic_ns"] - starts[0]["monotonic_ns"],
            "cleanup_observed_ns": cleanup["elapsed_ns"], "ECHILD": True,
            "summary": display, "scope": "independent complete retained-record consistency; no additional native execution",
            "all_inputs_proved": False, "whole_cold_qualification_granted": False,
            "private_original_owner_request_required": True}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--originals", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    report = verify(args.originals)
    args.output.write_bytes(encoded(report))
    print(json.dumps({"passed": report["passed"], "public_VM_pairs": report["public_VM_pairs"],
                      "foreign_alias_VM_pairs": report["foreign_alias_VM_pairs"], "ABBA_samples": report["ABBA_samples"],
                      "complete_code_RX_checks": report["complete_code_RX_checks"], "summary": report["summary"]}, sort_keys=True))
