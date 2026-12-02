"""Prospective public registration and common-state scaffold for real maintenance.

This module never reads hidden labels/tests, invokes a provider, installs code or
runs a benchmark. It emits a complete planned denominator and the identical
public request shape for adaptive arms. The execution gate stays closed until
real MCP, strategy and blind-evaluator adapters are delivered.
"""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
from pathlib import Path, PurePosixPath
import re

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "benchmarks/hia_agent_adaptive_maintenance/PROTOCOL.json"
ARMS = ("ordinary_adaptive", "ndu_adaptive", "ndu_disabled", "incumbent")
IDENTITY_FIELDS = {
    "hepta_commit", "runtime_commit", "catalog_sha256", "compiler_sha256",
    "checker_sha256", "install_manifest_sha256",
}
TASK_FIELDS = {
    "task_id", "repository", "parent_commit", "parent_tree",
    "maintenance_request", "public_requirements", "public_sources",
}


def require(condition, reason):
    if not condition:
        raise ValueError("E_HIA_ADAPTIVE_REGISTRATION: " + reason)


def strict_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, "duplicate JSON key")
            result[key] = value
        return result
    def invalid(_value):
        raise ValueError("E_HIA_ADAPTIVE_REGISTRATION: non-finite JSON value")
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def hex_id(value, size):
    return type(value) is str and re.fullmatch("[0-9a-f]{" + str(size) + "}", value) is not None


def text(value, maximum):
    return type(value) is str and 0 < len(value.encode()) <= maximum


def relative_source(value):
    if not text(value, 512) or "\\" in value:
        return False
    path = PurePosixPath(value)
    return (bool(path.parts) and not path.is_absolute() and str(path) == value and
            all(part not in {"", ".", "..", ".git", ".codex"} for part in path.parts))


def read_json(path):
    path = Path(path)
    require(not path.is_symlink() and path.is_file(), "regular input file required")
    require(path.stat().st_size <= 8 * 1024 * 1024, "input exceeds byte bound")
    return strict_json(path.read_bytes())


def validate_tasks(document, expected_count):
    require(type(document) is dict and set(document) == {"schema", "tasks"} and
            document["schema"] == "hepta.hia.adaptive-maintenance.public-tasks.v1",
            "only the public task manifest is accepted")
    tasks = document["tasks"]
    require(type(tasks) is list and len(tasks) == expected_count, "planned task count differs")
    ids = []
    for task in tasks:
        require(type(task) is dict and set(task) == TASK_FIELDS,
                "task fields differ; hidden labels/tests/reference patches are not accepted")
        task_id = task["task_id"]
        require(type(task_id) is str and re.fullmatch("[a-z0-9][a-z0-9_-]{0,63}", task_id),
                "invalid public task id")
        require(task_id not in ids, "duplicate task id")
        ids.append(task_id)
        require(text(task["repository"], 256) and
                re.fullmatch("[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", task["repository"]),
                "repository owner/name required")
        require(hex_id(task["parent_commit"], 40) and hex_id(task["parent_tree"], 40),
                "exact parent commit/tree required")
        request = task["maintenance_request"]
        require(type(request) is dict and set(request) == {"url", "text", "provenance_sha256"} and
                text(request["url"], 2048) and request["url"].startswith("https://") and
                text(request["text"], 32768) and hex_id(request["provenance_sha256"], 64),
                "actual request provenance must be frozen")
        requirements = task["public_requirements"]
        require(type(requirements) is list and 1 <= len(requirements) <= 32 and
                all(text(item, 8192) for item in requirements), "public requirements missing")
        sources = task["public_sources"]
        require(type(sources) is list and 1 <= len(sources) <= 256, "bounded source inventory required")
        paths = []
        for source in sources:
            require(type(source) is dict and set(source) == {"path", "sha256", "bytes"} and
                    relative_source(source["path"]) and hex_id(source["sha256"], 64) and
                    type(source["bytes"]) is int and 0 <= source["bytes"] <= 16 * 1024 * 1024,
                    "invalid public source identity")
            require(source["path"] not in paths, "duplicate public source")
            paths.append(source["path"])
    return copy.deepcopy(tasks)


def validate_provider(readiness):
    require(type(readiness) is dict and
            readiness.get("schema") == "hepta.hia.provider-readiness-result.v1" and
            readiness.get("status") == "ready", "actual provider readiness has not passed")
    process, usage = readiness.get("process"), readiness.get("usage")
    fields = {"input_tokens", "cached_input_tokens", "cache_write_input_tokens",
              "output_tokens", "reasoning_output_tokens"}
    require(type(usage) is dict and set(usage) == fields and
            all(type(value) is int and value >= 0 for value in usage.values()) and
            usage["cached_input_tokens"] <= usage["input_tokens"],
            "complete known provider usage required")
    require(type(process) is dict and process.get("status") == "exited" and
            process.get("returncode") == 0 and
            all(process.get(key) is True for key in
                ("cleanup_confirmed", "leader_reaped", "streams_complete")),
            "provider cleanup/exit is incomplete")
    require(readiness.get("tool_items") == [] and readiness.get("parse_errors") == [],
            "provider tool/stream violation")
    require(type(readiness.get("registration")) is dict and
            hex_id(readiness["registration"].get("sha256"), 64),
            "provider diagnostic registration identity required")
    return copy.deepcopy(readiness)


def validate_identity(identity):
    require(type(identity) is dict and set(identity) == IDENTITY_FIELDS,
            "one complete delivery tuple required")
    require(all(hex_id(value, 40 if key.endswith("_commit") else 64)
                for key, value in identity.items()), "malformed delivery identity")
    return copy.deepcopy(identity)


def make_plan(tasks, repeats):
    require(type(repeats) is int and repeats > 0, "positive repeat count required")
    rows = []
    for repeat in range(repeats):
        for task_index, task in enumerate(tasks):
            shift = (task_index + repeat) % len(ARMS)
            order = ARMS[shift:] + ARMS[:shift]
            for arm in order:
                rows.append({"cell_id": f'{task["task_id"]}--r{repeat}--{arm}',
                             "task_id": task["task_id"], "repeat": repeat, "arm": arm,
                             "status": "planned", "model_requests": 0, "mcp_requests": 0,
                             "result": None, "cost_receipts": []})
    require(len({row["cell_id"] for row in rows}) == len(rows), "cell identity collision")
    return rows


def registration(protocol, public_tasks, provider, identity, hidden_commitment):
    require(protocol.get("schema") == "hepta.hia.adaptive-maintenance-campaign.protocol.v1" and
            protocol.get("arms") == list(ARMS), "unknown protocol/arm set")
    require(hex_id(hidden_commitment, 64), "opaque evaluator commitment digest required")
    require(type(protocol.get("planned_tasks")) is int and protocol["planned_tasks"] == 12 and
            type(protocol.get("repeats")) is int and protocol["repeats"] == 2 and
            type(protocol.get("planned_cells")) is int and protocol["planned_cells"] == 96,
            "this protocol fixes the complete 12 x 4 x 2 denominator")
    limits = protocol.get("budgets", {})
    for name in ("cell_wall_seconds", "cleanup_reserve_seconds", "model_request_wall_seconds",
                 "max_model_requests", "max_mcp_requests", "max_public_candidate_checks",
                 "max_reported_model_tokens", "max_reported_output_tokens", "max_strategy_cpu_ns"):
        require(type(limits.get(name)) is int and limits[name] > 0, "known positive common budget required")
    require(limits["model_request_wall_seconds"] + limits["cleanup_reserve_seconds"] <=
            limits["cell_wall_seconds"] and limits["max_model_requests"] >= 2 and
            limits["max_public_candidate_checks"] <= limits["max_mcp_requests"] and
            limits["max_reported_output_tokens"] <= limits["max_reported_model_tokens"],
            "multi-turn or budget reserve contract differs")
    tasks = validate_tasks(public_tasks, protocol["planned_tasks"])
    ready = validate_provider(provider)
    delivery = validate_identity(identity)
    cells = make_plan(tasks, protocol["repeats"])
    require(len(cells) == protocol["planned_cells"], "planned denominator differs")
    value = {
        "schema": "hepta.hia.adaptive-maintenance.registration.v1",
        "protocol_sha256": digest(protocol), "protocol": copy.deepcopy(protocol),
        "public_tasks_sha256": digest(public_tasks), "public_tasks": copy.deepcopy(public_tasks),
        "provider_readiness_sha256": digest(ready), "provider_readiness": ready,
        "delivery": delivery, "hidden_evaluator_commitment_sha256": hidden_commitment,
        "cells": cells, "planned_cells": len(cells),
        "execution_enabled": False, "p1_acceptance": "HOLD",
        "scope": "public registration scaffold; no real task execution or hidden evaluation",
        "unseen_training_data_claim": False,
    }
    value["registration_sha256"] = digest(value)
    return value


def check_registration(value):
    require(type(value) is dict, "registration object required")
    body = copy.deepcopy(value)
    expected = body.pop("registration_sha256", None)
    require(hex_id(expected, 64) and digest(body) == expected, "registration bytes changed")
    regenerated = registration(body["protocol"], body["public_tasks"],
                               body["provider_readiness"], body["delivery"],
                               body["hidden_evaluator_commitment_sha256"])
    require(regenerated == value, "registration fields differ from public inputs")
    return value


def initial_public_request(value, task_id):
    check_registration(value)
    tasks = [task for task in value["public_tasks"]["tasks"] if task["task_id"] == task_id]
    require(len(tasks) == 1, "unknown public task")
    # This exact value is shared by adaptive arms. Hidden commitment and judge
    # state are intentionally absent; commitments are experiment metadata only.
    return {
        "schema": "hepta.hia.adaptive-maintenance.public-state.v1",
        "task": copy.deepcopy(tasks[0]), "delivery": copy.deepcopy(value["delivery"]),
        "budget": copy.deepcopy(value["protocol"]["budgets"]), "public_history": [],
        "instruction": (
            "Work only from the public task, sources and your own tool receipts. "
            "You may inspect, propose, measure, check, repair, retain or stop within "
            "the shared remaining budget. Do not access hidden evaluation material "
            "or another arm's observations. Existing user rules remain effective."
        ),
    }


def save_new(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(canonical(value) + b"\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("prepare")
    for option in ("public-tasks", "provider-readiness", "delivery-identity", "output"):
        prepare.add_argument("--" + option, type=Path, required=True)
    prepare.add_argument("--hidden-evaluator-commitment", required=True)
    inspect = commands.add_parser("public-request")
    inspect.add_argument("--registration", type=Path, required=True)
    inspect.add_argument("--task-id", required=True)
    inspect.add_argument("--output", type=Path, required=True)
    commands.add_parser("run")
    args = parser.parse_args()
    if args.command == "run":
        raise SystemExit("E_HIA_ADAPTIVE_EXECUTION_NOT_DELIVERED: actual provider, true MCP, "
                         "strong adaptive strategy and blind evaluator adapters are required; P1 HOLD")
    if args.command == "prepare":
        value = registration(read_json(PROTOCOL), read_json(args.public_tasks),
                             read_json(args.provider_readiness), read_json(args.delivery_identity),
                             args.hidden_evaluator_commitment)
    else:
        value = initial_public_request(read_json(args.registration), args.task_id)
    save_new(args.output, value)
    print(json.dumps({"command": args.command, "output": str(args.output),
                      "sha256": hashlib.sha256(args.output.read_bytes()).hexdigest(),
                      "execution_enabled": False, "p1_acceptance": "HOLD"}))


if __name__ == "__main__":
    main()
