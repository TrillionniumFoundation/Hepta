"""Fresh four-image scalar checking and chronological ABBA native observations.

The independent audit invokes this child once within its original cumulative
native remainder. Each complete image is checked, sealed and bound to its live
RX bytes; the 48 workload observations use those same mappings. No emitter,
model, policy or deployment implementation is imported. Parent, adoption and
process-owner authentication remain obligations of the external reader.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import resource
import time

from tools.hia_maintenance_evidence import Evidence, encoded, read_regular
from tools.hia_maintenance_loaded import checked_abi_cases, MAX_IMAGE, MEMORY_BYTES

SCHEMA = "hepta.hia.maintenance-audit-loaded.v3"
VARIANTS = ("retain", "candidate.1", "candidate.2", "candidate.3")
NATIVE_NS = 10_000_000_000
FILES = {"program_sha256": "program.json", "object_sha256": "candidate.o",
         "final_sha256": "candidate.so"}


def require(condition, message):
    if not condition:
        raise ValueError("E_HIA_MAINTENANCE_AUDIT_LOADED: " + message)


def checked_request(request):
    require(type(request) is dict and set(request) == {
        "schema", "variants", "export_abi", "oracle_cases", "workload_cases", "repetitions",
        "original_deadline_ns", "native_deadline_ns", "native_allowance_ns", "original_boot_id",
        "affinity", "parent_binding_sha256", "registration_sha256", "submissions_sha256"},
        "closed independent audit request")
    require(request["schema"] == SCHEMA, "registered audit schema")
    for field in ("parent_binding_sha256", "registration_sha256", "submissions_sha256"):
        require(type(request[field]) is str and re.fullmatch(r"[0-9a-f]{64}", request[field])
                and request[field] != "0" * 64, "complete original association: " + field)
    checked_abi_cases(request["export_abi"], request["oracle_cases"], 1)
    checked_abi_cases(request["export_abi"], request["workload_cases"], request["repetitions"])
    variants = request["variants"]
    require(type(variants) is list and len(variants) == 4, "all four original variants required")
    for name, row in zip(VARIANTS, variants):
        require(type(row) is dict and set(row) == {"id", *FILES} and row["id"] == name,
                "complete original variant order")
        for field in FILES:
            require(type(row[field]) is str and re.fullmatch(r"[0-9a-f]{64}", row[field])
                    and row[field] != "0" * 64, "complete variant subject: " + field)
    require(len({row["program_sha256"] for row in variants}) == 4,
            "four distinct complete Core programs required")
    require(type(request["original_deadline_ns"]) is int and request["original_deadline_ns"] > 0
            and type(request["native_deadline_ns"]) is int
            and 0 < request["native_deadline_ns"] <= request["original_deadline_ns"]
            and type(request["native_allowance_ns"]) is int
            and 0 < request["native_allowance_ns"] <= NATIVE_NS
            and type(request["original_boot_id"]) is str, "original native remainder required")
    affinity = request["affinity"]
    require(type(affinity) is list and 1 <= len(affinity) <= 1024
            and all(type(cpu) is int and 0 <= cpu < 65536 for cpu in affinity)
            and affinity == sorted(set(affinity)), "exact original CPU affinity")
    return request


class WorkloadIncomplete(ValueError):
    """Retain observed work; a late or partial call sequence is never a pass."""

    def __init__(self, observation):
        self.observation = observation
        super().__init__("original workload did not complete within its allowance")


def call_workload(function, cases, repetitions, deadline):
    """Measure the same complete ctypes/check/hash loop for every image."""
    started = time.monotonic_ns()
    count, hashed, mismatches, checksum, inflight = 0, 0, [], sha256(), False
    failure = None
    try:
        require(started < deadline, "original workload allowance exhausted")
        for repetition in range(repetitions):
            for index, case in enumerate(cases):
                if count % 64 == 0:
                    require(time.monotonic_ns() < deadline, "original workload allowance exhausted")
                inflight = True
                observed = function(*case["arguments"])
                inflight = False
                count += 1
                checksum.update(int(observed).to_bytes(4, "little"))
                hashed += 1
                expected = case["expected"]["values"][0]
                if type(observed) is not type(expected) or observed != expected:
                    if len(mismatches) < 16:
                        mismatches.append({"repetition": repetition, "case": index,
                                           "observed": observed, "expected": expected})
        ended = time.monotonic_ns()
        require(started < ended <= deadline, "workload ended outside its original interval")
    except BaseException as error:
        failure = error
        ended = time.monotonic_ns()
    result = {"status": "passed" if not mismatches else "refused", "start_ns": started,
            "end_ns": ended, "wall_ns": ended - started, "native_calls": count,
            "completed_cases": min(count, len(cases)), "repetitions": repetitions,
            "expected_native_calls": len(cases) * repetitions,
            "full_workload_completed": count == len(cases) * repetitions and not inflight,
            "hashed_results": hashed, "inflight_call_outcome_unknown": inflight,
            "output_sequence_sha256": checksum.hexdigest(), "mismatch_examples": mismatches,
            "timing_scope": "complete ctypes calls, scalar comparisons and result hashing"}
    if failure is not None:
        result.update(status="timed_out" if ended >= deadline else "unknown",
                      error={"type": type(failure).__name__, "message": str(failure)[:512]})
        raise WorkloadIncomplete(result) from failure
    return result


def observe(request, inputs, output):
    started = time.monotonic_ns()
    request = checked_request(request)
    require(resource.getrlimit(resource.RLIMIT_AS) == (MEMORY_BYTES, MEMORY_BYTES),
            "original 512 MiB process limit required")
    require(os.uname().machine == "x86_64"
            and Path("/proc/sys/kernel/random/boot_id").read_text().strip() == request["original_boot_id"]
            and sorted(os.sched_getaffinity(0)) == request["affinity"], "original timing host differs")
    deadline = request["native_deadline_ns"]
    require(started < deadline and deadline - started <= request["native_allowance_ns"],
            "original native allowance expired or renewed")
    inputs = Path(inputs).absolute()
    require(inputs.resolve(strict=True) == inputs and inputs.is_dir(), "physical original inputs required")
    evidence = Evidence(output)
    request_sha = evidence.put(request)
    report = {"schema": SCHEMA, "status": "failed", "request_sha256": request_sha,
        "parent_binding_sha256": request["parent_binding_sha256"],
        "registration_sha256": request["registration_sha256"],
        "submissions_sha256": request["submissions_sha256"],
        "original_deadline_ns": request["original_deadline_ns"], "native_deadline_ns": deadline,
        "native_allowance_ns": request["native_allowance_ns"], "memory_bytes": MEMORY_BYTES,
        "boot_id": request["original_boot_id"], "machine": os.uname().machine,
        "affinity": request["affinity"], "started_ns": started, "variants": [], "blocks": [],
        "native_calls": 0, "resources_closed": False,
        "input_sha256": sha256(encoded(request["workload_cases"])).hexdigest(),
        "oracle_sha256": sha256(encoded(request["oracle_cases"])).hexdigest(),
        "layout_sha256": sha256(encoded({"abi": request["export_abi"],
            "repetitions": request["repetitions"], "case_order": request["workload_cases"]})).hexdigest(),
        "parent_and_submissions_authenticated_by_this_child": False,
        "normal_generation_lease_path_exercised": False,
        "original_owner_terminal_receipt_required": True, "model_calls": 0,
        "whole_domain_native_execution_claimed": False, "qualified_task_label": "UNSETTLED"}
    mappings, supplied, failure = {}, {}, None
    try:
        import ctypes
        import _ctypes
        from hepta.hia_program import verify_program
        from hepta.hia_safe_core import validate_safe_core_artifact
        from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact
        from hepta.hia_native_differential import _pin_native_artifact

        abi = request["export_abi"]
        c_types = {"bool": ctypes.c_bool, "u8": ctypes.c_uint8, "u32": ctypes.c_uint32}
        for variant in request["variants"]:
            name = variant["id"]
            row = {"id": name, "status": "unknown", "subject": dict(variant),
                   "load_start_ns": time.monotonic_ns(), "load_end_ns": None}
            report["variants"].append(row)
            raw = {}
            for field, filename in FILES.items():
                value = read_regular(inputs / name / filename, MAX_IMAGE)
                require(0 < len(value) <= MAX_IMAGE and sha256(value).hexdigest() == variant[field],
                        "complete original subject differs: " + name + "/" + filename)
                require(evidence.put(value, binary=True) == variant[field], "retained original bytes differ")
                raw[field] = value
            supplied[name] = raw
            checked = verify_program(raw["program_sha256"])
            require(checked.canonical_bytes == raw["program_sha256"], "complete canonical Core required")
            functions = checked.as_dict()["functions"]
            require(len(functions) == 1 and functions[0]["name"] == abi["function"]
                    and [p["type"] for p in functions[0]["params"]] == abi["params"]
                    and functions[0]["returns"] == abi["returns"]
                    and set(functions[0]["effects"]) <= {"trap"}, "complete Core and ABI differ")
            remaining_ms = (deadline - time.monotonic_ns()) // 1_000_000
            require(remaining_ms >= 100, "insufficient original checker allowance")
            validation = validate_safe_core_artifact(checked, raw["object_sha256"], raw["final_sha256"],
                timeout_ms=min(10000, remaining_ms), query_directory=evidence.root / (name + "-queries"),
                profile_version=1)
            row["validation_sha256"] = evidence.put(validation)
            require(type(validation) is dict and validation.get("ok") is True
                    and validation.get("complete") is True and validation.get("status") == "smt_validated",
                    "fresh independent checker did not establish the complete exact image")
            require(time.monotonic_ns() < deadline, "original allowance exhausted during validation")
            sealed, physical, descriptor = _pin_native_artifact(
                evidence.root / "objects" / variant["final_sha256"], maximum_bytes=MAX_IMAGE)
            # Record transferred ownership before any refusal or dynamic load.
            mapping = {"descriptor": descriptor, "library": None}
            mappings[name] = mapping
            require(sealed == raw["final_sha256"], "complete final bytes changed before pinning")
            library = ctypes.CDLL("/proc/self/fd/" + str(descriptor), mode=os.RTLD_LOCAL | os.RTLD_NOW)
            mapping["library"] = library
            function = getattr(library, abi["function"])
            function.argtypes = [c_types[x] for x in abi["params"]]
            function.restype = c_types[abi["returns"][0]]
            mapping["function"] = function
            binding = bind_loaded_safe_core_artifact(raw["object_sha256"], raw["final_sha256"],
                abi["function"], descriptor, function)
            require(binding["image_binding"] == validation["image_binding"],
                    "checker and actual loaded image differ")
            mapping["binding"] = binding
            row.update(physical_image=physical, loaded_before_sha256=evidence.put(binding))
            incomplete = None
            try:
                oracle = call_workload(function, request["oracle_cases"], 1, deadline)
            except WorkloadIncomplete as error:
                oracle, incomplete = error.observation, error
            report["native_calls"] += oracle["native_calls"]
            row["oracle_sha256"] = evidence.put(oracle)
            if incomplete is not None:
                row["incomplete_oracle"] = oracle
                raise incomplete
            after_oracle = bind_loaded_safe_core_artifact(raw["object_sha256"], raw["final_sha256"],
                abi["function"], descriptor, function)
            require(after_oracle == binding, "live executable bytes changed across the hidden oracle")
            row.update(status=oracle["status"], load_end_ns=time.monotonic_ns(),
                       oracle_native_calls=oracle["native_calls"], complete_oracle_cases=oracle["completed_cases"])
            require(row["load_end_ns"] <= deadline, "load checking exceeded original native allowance")
            evidence.named(name + "-checked.json", row)
            require(name != "retain" or row["status"] == "passed", "unchanged original failed the oracle")

        for alternative in VARIANTS[1:]:
            row = next(item for item in report["variants"] if item["id"] == alternative)
            if row["status"] == "refused":
                continue
            for block_index in range(4):
                block = {"alternative_id": alternative, "index": block_index, "events": []}
                report["blocks"].append(block)
                for position, name in enumerate(("retain", alternative, alternative, "retain")):
                    mapping, raw = mappings[name], supplied[name]
                    before = bind_loaded_safe_core_artifact(raw["object_sha256"], raw["final_sha256"],
                        abi["function"], mapping["descriptor"], mapping["function"])
                    require(before == mapping["binding"], "live bytes changed before an ABBA workload")
                    incomplete = None
                    try:
                        event = call_workload(mapping["function"], request["workload_cases"],
                                              request["repetitions"], deadline)
                    except WorkloadIncomplete as error:
                        event, incomplete = error.observation, error
                    report["native_calls"] += event["native_calls"]
                    event.update(id=alternative + ".block." + str(block_index) + ".call." + str(position),
                                 variant_id=name, final_sha256=request["variants"][VARIANTS.index(name)]["final_sha256"])
                    # Preserve an actually completed call even if the following
                    # live-byte check refuses. The unbound receipt cannot be
                    # mistaken for a successfully checked workload observation.
                    raw_call_sha = evidence.put(event)
                    entry = {"event": event, "receipt_sha256": None,
                             "original_call_receipt_sha256": raw_call_sha,
                             "loaded_bytes_checked_after_call": False}
                    block["events"].append(entry)
                    evidence.named(event["id"] + ".call.json", event)
                    if incomplete is not None:
                        raise incomplete
                    after = bind_loaded_safe_core_artifact(raw["object_sha256"], raw["final_sha256"],
                        abi["function"], mapping["descriptor"], mapping["function"])
                    require(before == after, "live executable bytes changed across an ABBA workload")
                    event.update(loaded_before_sha256=evidence.put(before), loaded_after_sha256=evidence.put(after))
                    entry.update(receipt_sha256=evidence.put(event), loaded_bytes_checked_after_call=True)
                    evidence.named(event["id"] + ".json", event)
                    require(event["status"] == "passed", "registered public workload returned an incorrect value")
                    require(time.monotonic_ns() < deadline, "complete ABBA readback exceeded original allowance")
        for row in report["variants"]:
            name, raw = row["id"], supplied[row["id"]]
            mapping = mappings[name]
            final_binding = bind_loaded_safe_core_artifact(raw["object_sha256"], raw["final_sha256"],
                abi["function"], mapping["descriptor"], mapping["function"])
            require(final_binding == mapping["binding"], "live image changed at final complete readback")
            row["loaded_after_sha256"] = evidence.put(final_binding)
            for field, filename in FILES.items():
                require(read_regular(inputs / name / filename, MAX_IMAGE) == raw[field]
                        and evidence.get(row["subject"][field]) == raw[field],
                        "complete original or retained subject changed")
        require(sorted(os.sched_getaffinity(0)) == request["affinity"], "original affinity changed")
        require(time.monotonic_ns() < deadline, "final complete readback exceeded original allowance")
        report["status"] = "completed"
    except BaseException as caught:
        failure = caught
        report["error"] = {"type": type(caught).__name__, "message": str(caught)[:2048]}
    finally:
        cleanup_errors = []
        for name, mapping in reversed(tuple(mappings.items())):
            try:
                if mapping["library"] is not None:
                    _ctypes.dlclose(mapping["library"]._handle)
            except BaseException as error:
                cleanup_errors.append({"id": name, "operation": "dlclose", "error": str(error)[:512]})
            finally:
                try:
                    os.close(mapping["descriptor"])
                except BaseException as error:
                    cleanup_errors.append({"id": name, "operation": "close", "error": str(error)[:512]})
        report.update(resources_closed=not cleanup_errors, cleanup_errors=cleanup_errors,
                      ended_ns=time.monotonic_ns(), outer_owner_includes_final_serialization=True)
        if cleanup_errors or report["ended_ns"] > deadline:
            report["status"] = "failed"
            if failure is None:
                failure = ValueError("independent audit cleanup exceeded its original allowance or failed")
                report["error"] = {"type": type(failure).__name__, "message": str(failure)}
        evidence.named("RESULT.json", report)
    if failure is not None:
        raise failure
    return report


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("request", "inputs", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    resource.setrlimit(resource.RLIMIT_AS, (MEMORY_BYTES, MEMORY_BYTES))
    from tools.hia_agent_codex_transport import strict_json
    report = observe(strict_json(read_regular(args.request, 1 << 20)), args.inputs, args.output)
    print(json.dumps({"schema": SCHEMA, "status": report["status"],
                      "native_calls": report["native_calls"], "request_sha256": report["request_sha256"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
