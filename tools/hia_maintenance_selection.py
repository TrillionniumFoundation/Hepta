"""One separately owned native policy invocation within a cell's remainder.

The common exact cost conversion is the original packaged HIA arithmetic role;
the NDU arm additionally invokes the original admitted HIA ranker. No Python
arithmetic substitute or fabricated native response is available. This child
does not authenticate the supplied installation or its own process lifetime.
The enclosing cell must retain both complete physical admission and its owner.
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

SCHEMA = "hepta.hia.maintenance-owned-selection.v3"
NATIVE_NS = 10_000_000_000
MEMORY_BYTES = 536_870_912
VARIANTS = ("retain", "candidate.1", "candidate.2", "candidate.3")


def require(condition, message):
    if not condition:
        raise ValueError("E_HIA_MAINTENANCE_SELECTION: " + message)


def checked_request(request):
    require(type(request) is dict and set(request) == {
        "schema", "arm", "pool", "objective_sha256", "generation", "ndu_bridge",
        "parent_binding_sha256", "original_deadline_ns", "original_boot_id",
        "native_deadline_ns", "native_allowance_ns", "affinity"}, "closed selection request")
    require(request["schema"] == SCHEMA and request["arm"] in {"fixed", "greedy", "ordinary", "ndu"},
            "registered selection arm")
    require(type(request["generation"]) is int and 1 <= request["generation"] < (1 << 64),
            "positive exact generation")
    for field in ("objective_sha256", "parent_binding_sha256"):
        require(type(request[field]) is str and re.fullmatch(r"[0-9a-f]{64}", request[field]),
                "complete selection association: " + field)
    require(type(request["original_deadline_ns"]) is int and request["original_deadline_ns"] > 0
            and type(request["native_deadline_ns"]) is int
            and 0 < request["native_deadline_ns"] <= request["original_deadline_ns"]
            and type(request["native_allowance_ns"]) is int
            and 0 < request["native_allowance_ns"] <= NATIVE_NS
            and type(request["original_boot_id"]) is str, "original remaining selection interval")
    affinity = request["affinity"]
    require(type(affinity) is list and 1 <= len(affinity) <= 1024
            and all(type(cpu) is int and 0 <= cpu < 65536 for cpu in affinity)
            and affinity == sorted(set(affinity)), "complete actual affinity")
    pool = request["pool"]
    require(type(pool) is list and 1 <= len(pool) <= 4
            and all(type(row) is dict for row in pool), "complete finite selection pool")
    ids = [row.get("id") for row in pool]
    require(ids[0] == "retain" and ids == [name for name in VARIANTS if name in ids],
            "unique registered variant order")
    bridge = request["ndu_bridge"]
    require(bridge is None or type(bridge) is dict and set(bridge) == {"binary", "build_receipt"}
            and all(type(value) is str and Path(value).is_absolute() for value in bridge.values()),
            "complete explicit native bridge paths")
    require(request["arm"] != "ndu" or bridge is not None, "actual NDU bridge required")
    return request


def observe(request, output):
    started = time.monotonic_ns()
    request = checked_request(request)
    require(resource.getrlimit(resource.RLIMIT_AS) == (MEMORY_BYTES, MEMORY_BYTES),
            "original 512 MiB policy process limit")
    require(os.uname().machine == "x86_64"
            and Path("/proc/sys/kernel/random/boot_id").read_text().strip() == request["original_boot_id"]
            and sorted(os.sched_getaffinity(0)) == request["affinity"], "original timing host differs")
    require(started < request["native_deadline_ns"]
            and request["native_deadline_ns"] - started <= request["native_allowance_ns"],
            "original native selection allowance expired or renewed")
    evidence = Evidence(output)
    request_digest = evidence.put(request)
    observations = []

    def retain(value):
        if type(value) is bytes:
            return {"original_raw_sha256": evidence.put(value, binary=True), "bytes": len(value)}
        if type(value) is dict:
            return {key: retain(item) for key, item in value.items()}
        if type(value) in (tuple, list):
            return [retain(item) for item in value]
        return value

    def original_observation(value):
        observations.append(evidence.put(retain(value)))

    report = {"schema": SCHEMA, "status": "failed", "request_sha256": request_digest,
        "parent_binding_sha256": request["parent_binding_sha256"],
        "original_deadline_ns": request["original_deadline_ns"],
        "native_deadline_ns": request["native_deadline_ns"],
        "native_allowance_ns": request["native_allowance_ns"],
        "boot_id": request["original_boot_id"], "affinity": request["affinity"],
        "started_ns": started, "selection": None, "native_observations": observations,
        "installation_authenticated_by_this_child": False,
        "original_owner_terminal_receipt_required": True, "model_calls": 0}
    error = None
    try:
        from tools.hia_maintenance_strategy import select
        remaining_wall = request["original_deadline_ns"] - time.monotonic_ns()
        remaining_native = request["native_deadline_ns"] - time.monotonic_ns()
        require(remaining_wall > 0 and remaining_native > 0, "native selection deadline expired during import")
        report["selection"] = select(request["arm"], request["pool"],
            remaining_wall_ns=remaining_wall, objective_sha256=request["objective_sha256"],
            generation=request["generation"], bridge=request["ndu_bridge"],
            registered_ids=VARIANTS, observer=original_observation,
            remaining_native_ns=remaining_native)
        require(time.monotonic_ns() < request["native_deadline_ns"]
                and sorted(os.sched_getaffinity(0)) == request["affinity"],
                "native selection exceeded original interval or changed affinity")
        report["status"] = "completed"
    except BaseException as caught:
        error = caught
        report["error"] = {"type": type(caught).__name__, "message": str(caught)[:2048]}
    finally:
        report["ended_ns"] = time.monotonic_ns()
        report["outer_owner_includes_final_serialization"] = True
        evidence.named("RESULT.json", report)
    if error is not None:
        raise error
    return report


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    resource.setrlimit(resource.RLIMIT_AS, (MEMORY_BYTES, MEMORY_BYTES))
    from tools.hia_agent_codex_transport import strict_json
    report = observe(strict_json(read_regular(args.request, 1 << 20)), args.output)
    print(json.dumps({"schema": SCHEMA, "status": report["status"],
                      "request_sha256": report["request_sha256"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
