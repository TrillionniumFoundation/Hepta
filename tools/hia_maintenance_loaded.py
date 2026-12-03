"""Fresh independent checking and actual calls of supplied MCP artifact bytes.

No compiler or emitter is imported. This observer covers the registered scalar
Safe Core profile only. It binds both exact ELF files to the sealed live mapping
before and after the calls. The enclosing reader must authenticate the MCP
adoption and the owner receipt; a caller-supplied hash is never that authority.
"""
from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import re
import resource
import time

from tools.hia_maintenance_evidence import encoded, read_regular, write_new

SCHEMA = "hepta.hia.maintenance-loaded-scalar.v3"
TYPES = {"bool": (0, 1), "u8": (0, 255), "u32": (0, (1 << 32) - 1)}
MAX_IMAGE = 8 << 20
NATIVE_WALL_NS = 10_000_000_000
MEMORY_BYTES = 536_870_912


def require(condition, message):
    if not condition:
        raise ValueError("E_HIA_MAINTENANCE_LOADED: " + message)


def checked_abi_cases(abi, cases, repetitions):
    """Check the public scalar contract without loading or validating an image."""
    require(type(abi) is dict and set(abi) == {"function", "params", "returns"}
            and type(abi["function"]) is str
            and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}", abi["function"])
            and type(abi["params"]) is list and len(abi["params"]) <= 6
            and all(type(x) is str and x in TYPES for x in abi["params"])
            and type(abi["returns"]) is list and len(abi["returns"]) == 1
            and type(abi["returns"][0]) is str and abi["returns"][0] in TYPES,
            "registered scalar Safe Core ABI")
    require(type(repetitions) is int and 1 <= repetitions <= 10000,
            "original repetition bound")
    require(type(cases) is list and 1 <= len(cases) <= 512, "original case bound")
    for case in cases:
        require(type(case) is dict and set(case) == {"function", "arguments", "expected"}
                and case["function"] == abi["function"]
                and type(case["arguments"]) is list and len(case["arguments"]) == len(abi["params"]),
                "complete scalar case")
        expected = case["expected"]
        require(type(expected) is dict and set(expected) == {"status", "values"}
                and expected["status"] == "returned" and type(expected["values"]) is list
                and len(expected["values"]) == 1, "finite returned-value oracle")
        for kind, value in zip(abi["params"] + abi["returns"],
                               case["arguments"] + expected["values"]):
            require((type(value) is bool if kind == "bool" else type(value) is int)
                    and TYPES[kind][0] <= value <= TYPES[kind][1],
                    "exact ABI value type and range")


def checked_request(request):
    require(type(request) is dict and set(request) == {
        "schema", "program_sha256", "object_sha256", "final_sha256", "export_abi",
        "cases", "repetitions", "original_deadline_ns", "original_boot_id",
        "affinity", "parent_binding_sha256", "mcp_adoption_receipt_sha256"},
        "closed loaded-observation request")
    require(request["schema"] == SCHEMA, "request schema")
    for field in ("program_sha256", "object_sha256", "final_sha256",
                  "parent_binding_sha256", "mcp_adoption_receipt_sha256"):
        require(type(request[field]) is str and re.fullmatch(r"[0-9a-f]{64}", request[field]),
                "complete original subject identity: " + field)
    checked_abi_cases(request["export_abi"], request["cases"], request["repetitions"])
    require(type(request["original_deadline_ns"]) is int and request["original_deadline_ns"] > 0
            and type(request["original_boot_id"]) is str,
            "original absolute cell deadline and boot")
    affinity = request["affinity"]
    require(type(affinity) is list and 1 <= len(affinity) <= 1024
            and all(type(cpu) is int and 0 <= cpu < 65536 for cpu in affinity)
            and affinity == sorted(set(affinity)), "exact nonempty CPU affinity")
    return request


def observe(request, program_raw, object_raw, final_raw, output):
    """Check supplied bytes afresh, then load and call the same sealed image.

    Use the original process owner around this command. Its terminal receipt is
    required even when this function returns; this is not an ownership oracle.
    """
    started = time.monotonic_ns()
    request = checked_request(request)
    output = Path(output).absolute()
    require(output.parent.resolve(strict=True) == output.parent,
            "physical observation destination")
    output.mkdir(mode=0o700, exist_ok=False)
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    require(boot == request["original_boot_id"] and os.uname().machine == "x86_64"
            and sorted(os.sched_getaffinity(0)) == request["affinity"],
            "actual host/boot/ISA/affinity differs")
    deadline = min(started + NATIVE_WALL_NS, request["original_deadline_ns"])
    require(time.monotonic_ns() < deadline, "original allowance expired before validation")
    require(resource.getrlimit(resource.RLIMIT_AS) == (MEMORY_BYTES, MEMORY_BYTES),
            "the original 512 MiB process limit is required")
    for field, raw, filename in (("program_sha256", program_raw, "program.json"),
                                  ("object_sha256", object_raw, "candidate.o"),
                                  ("final_sha256", final_raw, "candidate.so")):
        require(type(raw) is bytes and 0 < len(raw) <= MAX_IMAGE
                and sha256(raw).hexdigest() == request[field], "complete subject bytes differ")
        write_new(output / filename, raw)
    write_new(output / "REQUEST.json", encoded(request) + b"\n")
    # Imports are inside the original interval and this child memory limit.
    import ctypes
    import _ctypes
    from hepta.hia_program import verify_program
    from hepta.hia_safe_core import validate_safe_core_artifact
    from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact
    from hepta.hia_native_differential import _pin_native_artifact

    checked = verify_program(program_raw)
    require(checked.canonical_bytes == program_raw, "the complete canonical Core bytes are required")
    functions = checked.as_dict()["functions"]
    abi = request["export_abi"]
    require(len(functions) == 1 and functions[0]["name"] == abi["function"]
            and [p["type"] for p in functions[0]["params"]] == abi["params"]
            and functions[0]["returns"] == abi["returns"]
            and set(functions[0]["effects"]) <= {"trap"}, "Core and public scalar ABI differ")
    remaining_ms = (deadline - time.monotonic_ns()) // 1_000_000
    require(remaining_ms >= 100, "insufficient original independent-check allowance")
    validation = validate_safe_core_artifact(checked, object_raw, final_raw,
        timeout_ms=min(10000, remaining_ms), query_directory=output / "queries", profile_version=1)
    write_new(output / "VALIDATION.json", encoded(validation) + b"\n")
    require(type(validation) is dict and validation.get("ok") is True
            and validation.get("complete") is True
            and validation.get("status") == "smt_validated",
            "fresh checker did not establish complete exact-image validation")
    require(time.monotonic_ns() < deadline, "validation consumed original native allowance")
    sealed, physical, descriptor = _pin_native_artifact(output / "candidate.so", maximum_bytes=MAX_IMAGE)
    library = None
    try:
        # _pin_native_artifact transfers this descriptor even if the original
        # path changed. All subsequent refusal paths must retain one owner.
        require(sealed == final_raw, "image changed before sealing")
        report = {"schema": SCHEMA, "status": "running", "request_sha256": sha256(encoded(request)).hexdigest(),
                  "subject": {key: request[key] for key in ("program_sha256", "object_sha256", "final_sha256")},
                  "parent_binding_sha256": request["parent_binding_sha256"],
                  "mcp_adoption_receipt_sha256": request["mcp_adoption_receipt_sha256"],
                  "adoption_authenticated_by_this_observer": False,
                  "normal_generation_lease_path_exercised": False,
                  "native_function_invoked": False, "owner_terminal_receipt_required": True,
                  "validation": validation, "physical_image": physical,
                  "boot_id": boot, "machine": os.uname().machine,
                  "affinity": sorted(os.sched_getaffinity(0)),
                  "input_sha256": sha256(encoded(request["cases"])).hexdigest(),
                  "layout_sha256": sha256(encoded({"abi": abi, "repetitions": request["repetitions"],
                                                    "case_order": request["cases"]})).hexdigest(),
                  "scope": "independently checked scalar ELF and actual finite calls from one sealed mapping"}
        library = ctypes.CDLL("/proc/self/fd/" + str(descriptor), mode=os.RTLD_LOCAL | os.RTLD_NOW)
        function = getattr(library, abi["function"])
        c_types = {"bool": ctypes.c_bool, "u8": ctypes.c_uint8, "u32": ctypes.c_uint32}
        function.argtypes = [c_types[x] for x in abi["params"]]
        function.restype = c_types[abi["returns"][0]]
        before = bind_loaded_safe_core_artifact(object_raw, final_raw, abi["function"], descriptor, function)
        require(before["image_binding"] == validation["image_binding"],
                "fresh checker and loaded image refer to different bytes")
        count, wrong, checksum = 0, [], sha256()
        call_started = time.monotonic_ns()
        for repetition in range(request["repetitions"]):
            for index, case in enumerate(request["cases"]):
                if count % 64 == 0:
                    require(time.monotonic_ns() < deadline, "original call allowance exhausted")
                result = function(*case["arguments"])
                count += 1
                checksum.update(int(result).to_bytes(4, "little"))
                if type(result) is not type(case["expected"]["values"][0]) or result != case["expected"]["values"][0]:
                    if len(wrong) < 16:
                        wrong.append({"repetition": repetition, "case": index, "observed": result,
                                      "expected": case["expected"]["values"][0]})
        call_ended = time.monotonic_ns()
        require(call_ended <= deadline, "calls completed after original native deadline")
        after = bind_loaded_safe_core_artifact(object_raw, final_raw, abi["function"], descriptor, function)
        require(before == after, "actual executable mapping changed across calls")
        require(sorted(os.sched_getaffinity(0)) == request["affinity"], "CPU affinity changed")
        report.update(status="passed" if not wrong else "incorrect", native_function_invoked=True,
                      native_calls=count, mismatch_examples=wrong, finite_cases_passed=not wrong,
                      output_sequence_sha256=checksum.hexdigest(), loaded_before=before, loaded_after=after,
                      call_started_ns=call_started, call_ended_ns=call_ended,
                      call_loop_wall_ns=call_ended - call_started,
                      timing_scope="complete repeated ctypes calls, scalar comparisons and result hashing; same observer for both arms",
                      whole_domain_native_execution_claimed=False)
    finally:
        try:
            if library is not None:
                _ctypes.dlclose(library._handle)
        finally:
            os.close(descriptor)
    require(time.monotonic_ns() < deadline, "mapping/resource cleanup exceeded original native allowance")
    for filename, expected in (("program.json", program_raw), ("candidate.o", object_raw),
                               ("candidate.so", final_raw)):
        require(read_regular(output / filename, MAX_IMAGE, mode=0o400) == expected,
                "original supplied subject changed")
    report.update(resources_closed=True, started_ns=started, ended_ns=time.monotonic_ns(),
                  original_deadline_ns=request["original_deadline_ns"],
                  effective_native_deadline_ns=deadline, native_wall_limit_ns=NATIVE_WALL_NS,
                  memory_bytes=MEMORY_BYTES, end_to_end_budget_established=False)
    require(report["ended_ns"] <= deadline, "final complete readback exceeded original allowance")
    write_new(output / "RESULT.json", encoded(report) + b"\n")
    return report


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("request", "program", "object", "final", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    resource.setrlimit(resource.RLIMIT_AS, (MEMORY_BYTES, MEMORY_BYTES))
    request_raw = read_regular(args.request, 1 << 20)
    from tools.hia_agent_codex_transport import strict_json
    request = strict_json(request_raw)
    report = observe(request, *(read_regular(path, MAX_IMAGE) for path in (
        args.program, args.object, args.final)), args.output)
    print(json.dumps({"schema": SCHEMA, "status": report["status"],
                      "native_calls": report["native_calls"], "subject": report["subject"]}))
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
