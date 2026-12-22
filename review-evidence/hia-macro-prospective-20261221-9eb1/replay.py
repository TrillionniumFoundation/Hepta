#!/usr/bin/env python3
"""Independent, stdlib-only ledger replay of the retained no-model controls.

This reads original bytes. It executes no recorded source, provider, native
image, or compiler. It is not an authentication or an economic-value proof.
"""
from __future__ import annotations
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import tarfile

ARCHIVE_SHA256 = "ab550ae514d9e8bdf8258dc8b940b6fffe01ee7c23f255b24a9a277acc6c8f4a"
MANIFEST = "macro-prospective-native-controls-r1-r4.manifest.json"
BUDGET = {"wall_ns": 180_000_000_000, "model_tokens": 32768}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def document(raw):
    def pairs(rows):
        out = {}
        for key, value in rows:
            check(key not in out, "duplicate JSON key")
            out[key] = value
        return out
    return json.loads(raw, object_pairs_hook=pairs,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")))


def load_archive(path):
    raw = Path(path).read_bytes()
    check(sha256(raw).hexdigest() == ARCHIVE_SHA256, "original archive SHA differs")
    files, total = {}, 0
    with tarfile.open(path, "r:xz") as archive:
        for item in archive:
            name = PurePosixPath(item.name)
            check(item.isfile() and not name.is_absolute() and ".." not in name.parts
                  and str(name) == item.name and item.name not in files, "unsafe/duplicate archive member")
            check(item.size <= 64 * 1024 * 1024 and len(files) < 4096, "archive member bound")
            data = archive.extractfile(item).read()
            check(len(data) == item.size, "truncated archive member")
            total += len(data)
            check(total <= 128 * 1024 * 1024, "archive total bound")
            files[item.name] = data
    manifest = document(files[MANIFEST])
    declared = {r["path"]: r for r in manifest["files"]}
    check(set(files) == set(declared) | {MANIFEST}, "unregistered/missing archive member")
    for name, record in declared.items():
        data = files[name]
        check(len(data) == record["bytes"] and sha256(data).hexdigest() == record["sha256"],
              "archive original differs: " + name)
    check(manifest["regular_files"] == len(declared) == 951, "original file count differs")
    check(manifest["bytes"] == sum(len(files[n]) for n in declared), "original byte denominator differs")
    return files, manifest


def amounts(rows):
    wall = tokens = failed = 0
    complete = True
    for row in rows:
        check(type(row["wall_ns"]) is int and row["wall_ns"] >= 0, "invalid elapsed cost")
        wall += row["wall_ns"]
        if row["model_tokens"] is None:
            complete = False
        else:
            check(type(row["model_tokens"]) is int and row["model_tokens"] >= 0, "invalid usage cost")
            tokens += row["model_tokens"]
        if row["status"] != "completed":
            failed += row["wall_ns"]
    return wall, tokens, complete, failed


def native_complete(use, cases, artifact):
    check(use["status"] == "returned" and use["started"] is True
          and use["termination_confirmed"] is True and use["returncode"] == 0, "native child not settled")
    report = use["report"]
    check(report["schema"] == "hepta.hia.agent.native-observation.v1"
          and report["artifact_sha256"] == artifact and report["complete"] is True
          and report["planned_cases"] == report["completed_cases"] == report["measured_calls"] == 256
          and report["repetitions"] == 1 and report["warmup"] == 0, "full-domain native binding differs")
    check(len(report["observations"]) == len(cases) == 256, "native case denominator differs")
    for observed, case in zip(report["observations"], cases):
        check(observed["mismatch"] is False
              and {k: observed[k] for k in ("status", "values")} == case["expected"],
              "native return differs from original independent oracle")


def replay_cell(arm, record, objects, successful):
    row = record["row"]
    obj = lambda key: document(objects[key])
    result = obj(row["result_receipt_sha256"])
    check(result["arm"] == arm and result["task_id"] == row["task_id"]
          and result["driver_kind"] == "authored_no_model_control"
          and result["teacher_used_by_provider"] is True, "fixture scope differs")
    check(result["original_budget"] == BUDGET and result["calibration"] == [], "original budget/calibration differs")
    check(result["p2_acceptance"] == "HOLD" and result["economic_benefit_established"] is False,
          "mechanism promoted to economic evidence")
    entries, events, cursor, searches, decisions = row["ledger"], [], 0, 0, []
    last_plan = last_dispatch = None
    prefix = []
    for ledger in entries:
        event = obj(ledger["receipt_sha256"])
        check(all(event[k] == ledger[k] for k in ("id", "phase", "status", "wall_ns", "model_tokens")),
              "ledger not bound to original event")
        check(event["task_id"] == row["task_id"] and event["arm"] == arm
              and event["start_offset_ns"] == cursor
              and cursor <= event["operation_start_offset_ns"] <= event["end_offset_ns"]
              and event["wall_ns"] == event["end_offset_ns"] - cursor
              and event["nested_tool_costs_charged_separately"] is False, "gap/overlap or doubled nested cost")
        cursor = event["end_offset_ns"]
        if event["label"].startswith("prospective decision ") and event["status"] == "completed":
            check(len(decisions) == searches, "search was observed before its decision")
            last_plan, last_dispatch = event["output"], None
            state, advice = last_plan["state"], last_plan["advice"]
            wall, tokens, known, _ = amounts(prefix)
            check(state["ledger"] == prefix and state["observed_costs"]["observed_wall_ns"] == wall
                  and state["observed_costs"]["observed_model_tokens"] == tokens
                  and state["observed_costs"]["complete"] == known, "planning refunded prior cost")
            check(max(0, BUDGET["wall_ns"] - event["end_offset_ns"]) <= state["remaining_wall_ns"]
                  <= max(0, BUDGET["wall_ns"] - event["operation_start_offset_ns"]), "planning renewed time")
            check(len(state["attempts"]) == searches and state["attempts"] == result["attempts"][:searches],
                  "forecast used a future or omitted failed attempt")
            check(advice["decision_precedes_search"] is True
                  and advice["counterfactual_is_a_measured_ordinary_arm"] is False, "prospective scope differs")
            decisions.append(ledger["receipt_sha256"])
        elif event["label"].startswith("prospective dispatch "):
            check(last_plan is not None and last_dispatch is None and event["status"] == "completed",
                  "dispatch has no prior complete decision")
            last_dispatch = event["output"]
            wall, tokens, known, _ = amounts(prefix)
            costs = last_dispatch["observed_costs"]
            check(costs["observed_wall_ns"] == wall and costs["observed_model_tokens"] == tokens
                  and costs["complete"] == known, "dispatch omitted controller/failure spend")
            check(last_dispatch["remaining_wall_ns"] <= last_plan["state"]["remaining_wall_ns"]
                  and last_dispatch["selected_id"] == last_plan["advice"]["selected_id"],
                  "dispatch changed its selected continuation")
        if event["phase"] == "model":
            check(last_dispatch is not None and last_dispatch["allowed"]
                  and last_dispatch["first_action"] != "stop" and len(decisions) == searches + 1,
                  "proposal has no earlier admitted search")
            current = result["rounds"][searches]
            check(current["action"] == last_dispatch["first_action"]
                  and current["decision_receipt_sha256"] == decisions[-1]
                  and current["dispatch_receipt_sha256"] == prefix[-1]["receipt_sha256"],
                  "actual transformation differs from selected action")
            receipt = event["output"]
            check(receipt["driver_kind"] == "authored_no_model_control" and receipt["model_invocations"] == 0
                  and event["model_tokens"] == receipt["charged_model_tokens"] == 0,
                  "authored proposal claimed model usage")
            request = obj(current["request_sha256"])
            check(receipt["request_sha256"] == current["request_sha256"]
                  and request["history"] == result["rounds"][:searches]
                  and request["prospective_controller"]["action"] == current["action"],
                  "provider request differs from prior observations")
            searches += 1
            last_dispatch = None
        events.append(event)
        prefix.append(ledger)
    check(cursor == result["measurement_endpoint_ns"] and decisions == result["decision_event_receipts"]
          and searches == len(result["rounds"]) <= 3 and len(decisions) <= 4, "complete denominator differs")
    model_positions = [i for i, event in enumerate(events) if event["phase"] == "model"]
    attempt_rows = []
    for index, current in enumerate(result["rounds"]):
        attempt = obj(current["attempt_receipt_sha256"])
        first = model_positions[index]
        end = next(i for i in range(first + 1, len(events))
                   if events[i]["label"].startswith("prospective decision ")
                   or events[i]["label"] == "close measurement interval")
        charged = entries[first:end]
        wall, tokens, known, _ = amounts(charged)
        check(attempt["event_receipts"] == [e["receipt_sha256"] for e in charged]
              and attempt["start_offset_ns"] == events[first]["start_offset_ns"]
              and attempt["end_offset_ns"] == events[end-1]["end_offset_ns"]
              and attempt["wall_ns"] == current["attempt_wall_ns"] == wall
              and attempt["model_tokens"] == current["attempt_model_tokens"] == (tokens if known else None),
              "failed/search attempt interval was excluded or rescaled")
        attempt_rows.append({"round": index + 1, "action": current["action"], "wall_ns": wall,
                             "model_tokens": tokens if known else None,
                             "quality_complete": current["quality_complete"], "settled": current["settled"]})
    for phase, declaration in row["phase_inventory"].items():
        inventory = obj(declaration["receipt_sha256"])
        expected = [e["receipt_sha256"] for e in entries if e["phase"] == phase]
        check(inventory["event_receipts"] == expected and declaration["performed"] == bool(expected)
              and inventory["driver_kind"] == "authored_no_model_control", "phase hid actual work")
    wall, tokens, known, failed = amounts(entries)
    check(wall == cursor and result["within_original_budget"] ==
          (known and wall <= BUDGET["wall_ns"] and tokens <= BUDGET["model_tokens"]), "cell totals differ")
    native = [obj(key) for key in result["native_original_observations"]]
    check((arm == "ndu" or not native) and len(native) == record["native_original_observations"],
          "native process denominator differs")
    for decision in decisions:
        advice = obj(decision)["output"]["advice"]
        if arm == "ndu":
            matching = [n for n in native if obj(n["stdin_sha256"]) == advice["native_request"]]
            check(len(matching) == 1, "native request lacks unique original process")
            original, = matching
            pump = original["pump"]
            check(original["response_admitted"] is True and original["error"] is None
                  and pump["started"] is True and pump["returncode"] == 0 and pump["error"] is None
                  and pump["cleanup_confirmed"] is True and pump["streams_complete"] is True
                  and obj(pump["stdout_sha256"]) == advice["native_response"], "native process/response differs")
        else:
            check(advice["native_ndu_evaluated"] is False, "ordinary fabricated native call")
    check(row["correct"] == result["quality_complete"] == successful
          and row["status"] == ("completed" if successful else "failed"), "original pass/failure changed")
    if successful:
        check(searches == record["fixture_proposal_calls"] == 2 and len(decisions) == 3
              and record["first_round_rejected"] is True and result["failure"] is None,
              "required refusal/search/stop sequence incomplete")
        check(attempt_rows[0]["quality_complete"] is False and attempt_rows[0]["wall_ns"] > 0
              and attempt_rows[1]["quality_complete"] is True, "original failure was concealed")
        hidden = obj(row["hidden_sha256"])
        native_complete(result["baseline_use"], hidden["cases"], result["baseline_build"]["native_artifact"]["sha256"])
        support = obj(result["selected_support_sha256"])
        native_complete(support["probe"], hidden["cases"], support["build"]["native_artifact"]["sha256"])
        native_complete(result["final_use"], hidden["cases"], support["build"]["native_artifact"]["sha256"])
        check(support["artifact_bytes"] < result["baseline_bytes"], "unchanged artifact became delivered")
        for phase in ("adoption", "future_use", "rollback"):
            check(sum(e["phase"] == phase and e["status"] == "completed" for e in events) == 1,
                  "missing actual adoption/use/rollback")
    return {"correct": successful, "wall_ns": wall, "model_tokens": tokens if known else None,
            "failed_event_wall_ns": failed, "events": len(events), "searches": searches,
            "decisions": len(decisions), "native_ndu_originals": len(native), "attempts": attempt_rows}


def replay(path):
    files, manifest = load_archive(path)
    all_digests = {sha256(raw).hexdigest() for raw in files.values()}
    runs, r4_objects, r4_control = {}, None, None
    for revision in ("r1", "r2", "r3", "r4"):
        prefix = "native-control-" + revision + "/"
        control = document(files[prefix + "CONTROL.json"])
        check(control["kind"] == "authored_no_model_native_control" and control["model_calls"] == 0
              and control["real_agent_campaign"] is False and control["economic_benefit_established"] is False
              and control["hidden_teacher_used_by_authored_fixture"] is True
              and control["p2_acceptance"] == "HOLD", "authored control promoted to real Agent evidence")
        check(control["source_identity"] == control["source_identity_after"]
              and set(control["source_identity"].values()) <= all_digests, "frozen source bytes absent or changed")
        objects = {}
        for row in control["objects"]:
            raw = files[prefix + "objects/" + row["sha256"]]
            check(len(raw) == row["byte_size"] and sha256(raw).hexdigest() == row["sha256"], "control original differs")
            objects[row["sha256"]] = raw
        successful = revision in ("r3", "r4")
        check(control["passed"] == successful, "historical failure/pass changed")
        cells = {arm: replay_cell(arm, row, objects, successful) for arm, row in control["results"].items()}
        check(set(cells) == {"ordinary", "ndu"}
              and control["wall_ns"] >= sum(c["wall_ns"] for c in cells.values()), "control wall denominator differs")
        process = document(files["native-control-" + revision + "-process.json"])
        check(process["original_child_reaped"] is True and process["timeout"] is False
              and process["returncode"] == (0 if successful else 2), "original process status differs")
        runs[revision] = {"passed": successful, "control_sha256": sha256(files[prefix+"CONTROL.json"]).hexdigest(),
                          "process_wall_ns": process["wall_ns"], "cells": cells}
        if revision == "r4":
            r4_objects, r4_control = objects, control
    negative_controls = []
    for mutation in ("omit_failed_parser_event", "move_model_before_decision"):
        bad = deepcopy(r4_control["results"]["ordinary"])
        if mutation == "omit_failed_parser_event":
            bad["row"]["ledger"] = [r for r in bad["row"]["ledger"]
                if document(r4_objects[r["receipt_sha256"]])["status"] != "failed"]
        else:
            rows = bad["row"]["ledger"]
            index = next(i for i,r in enumerate(rows) if r["phase"] == "model")
            rows[index-1], rows[index] = rows[index], rows[index-1]
        try:
            replay_cell("ordinary", bad, r4_objects, True)
        except ValueError as error:
            negative_controls.append({"mutation": mutation, "rejected": True, "reason": str(error)})
        else:
            raise ValueError("negative control accepted: " + mutation)
    return {"schema": "hepta.hia.prospective-independent-ledger-replay.v1",
            "archive_sha256": ARCHIVE_SHA256, "regular_files": manifest["regular_files"],
            "original_bytes_verified": True, "runs": runs, "negative_controls": negative_controls,
            "model_calls": 0, "native_processes_executed_by_replay": 0, "code_from_archive_executed": False,
            "clock_or_provider_authentication": False, "p2_acceptance": "HOLD",
            "economic_benefit_established": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", default=str(Path(__file__).with_name("originals.tar.xz")))
    args = parser.parse_args()
    print(json.dumps(replay(args.archive), sort_keys=True, indent=2))
