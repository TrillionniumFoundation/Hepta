"""Replay the frozen blind edits, source observations and repair accounting."""
from __future__ import annotations

import argparse
from collections import defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
from hepta.hia_agent_assembly import assemble_program, diagnose_assembly
from hepta.hia_program import execute_program
from tools.hia_source_locations import format_compact, locate_assembly


FROZEN = {
    "full": "7edf5587b0933695076783eeb089d9ef4b2e8d746e897922a47ff45d3fc35348",
    "paged": "8b8a3dce0d3becedf6d3b939e27d28207dd92daec22ce6c952b657f1b62c8cd5",
    "confirm": "a7df12d4a48387697498c84344b0c48aaacf87ab9e157a694ab857cfdd286035",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_protocol(cohort):
    raw = gzip.decompress((HERE / f"{cohort}-protocol.json.gz").read_bytes())
    require(sha256(raw).hexdigest() == FROZEN[cohort], f"{cohort}: protocol hash changed")
    return json.loads(raw)


def read_result(source, request):
    lines = source.splitlines()
    args = request["args"]
    if request["operation"] == "read":
        first, last = map(int, args) if args else (1, len(lines))
        selected = [(n, s) for n, s in enumerate(lines, 1) if first <= n <= last]
    elif request["operation"] == "find" and len(args) == 1:
        selected = [(n, s) for n, s in enumerate(lines, 1) if args[0] in s]
    else:
        raise ValueError("unrecognized recorded source query")
    result = "".join(f"{number} | {s}\n" for number, s in selected) or "[no matching lines]\n"
    raw = result.encode()
    require(len(raw) == request["returned_bytes"], "source-query output length differs")
    require(sha256(raw).hexdigest() == request["sha256"], "source-query output hash differs")
    return result


def judge(task, edit, cohort):
    lines = task["source"].splitlines()
    if not (isinstance(edit, list) and len(edit) == 2 and type(edit[0]) is int
            and 1 <= edit[0] <= len(lines) and isinstance(edit[1], str)
            and "\n" not in edit[1] and "\r" not in edit[1]):
        return False, False, False, 0
    lines[edit[0] - 1] = edit[1]
    fixed = assemble_program("\n".join(lines) + "\n")
    reference = assemble_program(task["reference" if cohort == "full" else "clean"])
    require(reference.sha256 == task["reference_core"], "reference Core hash differs")

    def signatures(program):
        document = program.as_dict()
        return document["exports"], [(f["name"], f["params"], f["returns"])
                                     for f in document["functions"]]

    if signatures(fixed) != signatures(reference):
        return True, False, fixed.sha256 == reference.sha256, 0
    if cohort == "full":
        oracle = {name: task["observations"] for name in task["exports"]}
    else:
        oracle = task["observations"]
    observed = 0
    for name, cases in oracle.items():
        for a, b, value in cases:
            if execute_program(fixed, name, [a, b])["result"] != value:
                return True, False, fixed.sha256 == reference.sha256, observed
            observed += 1
    return True, True, fixed.sha256 == reference.sha256, observed


def verify_recorded_diagnostic(task):
    """Check current refusal semantics before reconstructing a historical packet.

    The frozen v1 packets predate source-bound spans. Their four recorded fields
    remain immutable; current coordinates are checked separately and are never
    substituted into the historical participant's bytes or cost measurements.
    """
    source = task["source"].encode("utf-8")
    origin = task.get("source_sha256") or task.get("sha256")
    require(sha256(source).hexdigest() == origin, "original source hash differs")
    recorded = task["diagnostic"]
    require(type(recorded) is dict and set(recorded) == {"code", "message", "phase", "line"},
            "frozen diagnostic structure differs")
    current = diagnose_assembly(source)
    require(current.get("schema") == "hepta.hia.assembly-diagnostic.v1"
            and current.get("accepted") is False
            and all(current.get(key) is False for key in (
                "deployment_authority", "safety_certificate", "native_artifact_created")),
            "current refusal authority differs")
    diagnostic = current["diagnostic"]
    require(all(diagnostic.get(key) == recorded[key] for key in ("code", "message", "phase")),
            "current refusal semantics differ")
    require(current.get("source_sha256") == diagnostic.get("source_sha256") == origin
            and current.get("source_bytes") == diagnostic.get("source_bytes") == len(source),
            "current diagnostic source binding differs")
    if recorded["line"] is not None:
        require(type(recorded["line"]) is int and recorded["line"] > 0
                and diagnostic.get("line") == recorded["line"],
                "recorded diagnostic line differs")
    return diagnostic


def projected_text(task, observation, cohort):
    source = task["source"].encode()
    origin = task.get("source_sha256") or task["sha256"]
    require(sha256(source).hexdigest() == origin, "original source hash differs")
    diagnostic = verify_recorded_diagnostic(task)
    result = locate_assembly(source, expected_sha256=origin)
    recorded = observation["observed_projections"][task["id"]]
    require(result["diagnostic"] == diagnostic, "current projection diagnostic differs")
    require(recorded["diagnostic"] == task["diagnostic"],
            "recorded projection diagnostic differs")
    require({key: value for key, value in result.items() if key != "diagnostic"}
            == {key: value for key, value in recorded.items() if key != "diagnostic"},
            "projection locations or source identity differ")
    if cohort == "confirm":
        return format_compact(recorded)
    return json.dumps(recorded, sort_keys=True) + "\n"


def replay_observations(export_visible=None):
    observations = json.loads((HERE / "observations.json").read_text())
    portfolios = observations["portfolios"]
    all_rows = {}
    segments = []
    for cohort in FROZEN:
        p = read_protocol(cohort)
        groups = ({"A": p["portfolio_A"], "B": p["portfolio_B"]}
                  if cohort == "full" else p["groups"])
        paired = defaultdict(dict)
        for group, order in groups.items():
            original = portfolios[group]
            edits = json.loads(original["reply"])
            recorded = {r["id"]: r for r in original["judgments"]}
            initial = observations["full_preamble"] if cohort == "full" else ""
            for index in order:
                task = p["tasks"][index - 1]
                tid = task["id"]
                arm = (p["arm_allocations"][group][str(index)] if cohort == "full"
                       else p["arms"][group][tid])
                one = recorded[tid]
                require(one["arm"] == arm, "assignment changed")
                verify_recorded_diagnostic(task)
                diag = "DIAGNOSTIC " + json.dumps(task["diagnostic"], sort_keys=True) + "\n"
                if arm == "location":
                    diag += "SOURCE LOCATIONS " + projected_text(task, observations, cohort)
                reads = []
                if cohort == "full":
                    source = "".join(f"{n:02} | {line}\n"
                                     for n, line in enumerate(task["source"].splitlines(), 1))
                    require(source.endswith("\n"), "empty source")
                    contract = f"\nTASK {tid}\nUSER REQUEST {task['contract']}\n"
                    initial += contract + diag + source
                    reads.append(source)
                else:
                    contract = f"{tid} {task['contract']}\n"
                    initial += contract + diag
                    queries = original["queries"][tid]
                    require(len(queries) <= 8, "source-query budget exceeded")
                    reads.extend(read_result(task["source"], query) for query in queries)
                    require(len(queries) == one["queries"] and
                            sum(len(s.encode()) for s in reads) == one["read_bytes"],
                            "recorded source-query accounting differs")
                    require(len(diag.encode()) == one["diagnostic_bytes"],
                            "diagnostic size differs")
                accepted, correct, exact, observed = judge(task, edits.get(tid), cohort)
                exact_key, calls_key = (("exact_reference", "vm_observations") if cohort == "full"
                                        else ("exact", "observations"))
                require((accepted, correct, exact, observed)
                        == (one["accepted"], one["correct"], one[exact_key], one[calls_key]),
                        "first-edit replay differs")
                row = {"correct": correct, "exact": exact, "vm_observations": observed,
                       "source_queries": len(reads) if cohort != "full" else 0,
                       "diagnostic_bytes": len(diag.encode()),
                       "source_bytes": sum(len(s.encode()) for s in reads)}
                row["charged_bytes"] = row["diagnostic_bytes"] + row["source_bytes"]
                paired[tid][arm] = row
                segments.append({"cohort": cohort, "group": group, "task": tid, "arm": arm,
                                 "contract": contract, "diagnostic": diag, "source_outputs": reads})
            raw_packet = initial.encode()
            require(len(raw_packet) == original["packet_bytes"] and
                    sha256(raw_packet).hexdigest() == original["packet_sha256"],
                    f"{group}: packet reconstruction differs")
        all_rows[cohort] = dict(paired)
    if export_visible is not None:
        export_visible.mkdir(parents=True, exist_ok=True)
        output = export_visible / "segments.jsonl"
        output.write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in segments))
    return all_rows


def summarize(rows):
    summary = {}
    for cohort, paired in rows.items():
        block = {}
        for arm in ["current", "location"]:
            values = [r[arm] for r in paired.values()]
            totals = {k: sum(r[k] for r in values) for k in values[0]}
            totals["cases"] = len(values)
            totals["median_charged_bytes"] = median(r["charged_bytes"] for r in values)
            totals["median_queries"] = median(r["source_queries"] for r in values)
            block[arm] = totals
        if cohort != "full":
            costs = [paired[k]["current"]["charged_bytes"] - paired[k]["location"]["charged_bytes"]
                     for k in sorted(paired)]
            block["median_paired_byte_savings_by_half"] = [median(costs[:4]), median(costs[4:])]
        summary[cohort] = block
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export-visible", type=Path,
                        help="write diagnostic and read result segments with group/arm/task IDs")
    options = parser.parse_args()
    print(json.dumps(summarize(replay_observations(options.export_visible)), indent=2))
