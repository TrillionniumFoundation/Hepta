"""Reproduce the actual failed-cold process annotations using only fixed data."""
from pathlib import Path
from collections import Counter, defaultdict
from decimal import Decimal
import hashlib
import json
import re

HERE = Path(__file__).resolve().parent
EXPECTED = {
    "PID_ROWS.json": {"bytes": 5686816, "git_blob": "ac5c4524607d0aaeea0b02795d0a0706c7c0ade0", "sha256": "09e1698debf46d3b6aea15f9ed59c22cde8c19492ddea1f2c425d7728d432876"},
    "../PHASE_INVENTORY.json": {"bytes": 18817, "git_blob": "8b7e845f10d5f5517de471ce78526db090536caf", "sha256": "c5639976510379563d67d59d64fc1354cfc52d652984f69c9baafaca83d47c13"},
    "../readback/MANIFEST.json": {"bytes": 759991, "git_blob": "8d281280d1c9ce3fe06b5e56a1448d7d93dac3f3", "sha256": "4d4c166353950051c7e03c7397924556f16dc8102131be014112a9f1eddd5cd5"},
    "full-cold.exec.trace": {"bytes": 3931412, "git_blob": "8b467fa44b16a34faae200d90a150c9d9492ea1e", "sha256": "0071c97a1c9b405b8c394c53da100b3cee2e00228d0c39804a16e23bafb8ef37"},
    "EXEC_DECOMPOSITION.json": {"bytes": 32560, "git_blob": "618a532551ed349c13e40c785a3f5eea9c7a3c34", "sha256": "ecf2fbb7180d4a77a62f568ebb5fb83f21083a23afea1f906027103b0ef267c4"},
    "PHASE_PREFIX_MAP.json": {"bytes": 39422, "git_blob": "6f1b7d2e04576de47a872096af095f1c23d3f5c9", "sha256": "773f021ec368c2b7edcad1bffb9f89c18e790e7a3b7c7c0073016da3e6dbc1dc"},
    "PROCESS_COSTS.json": {"bytes": 20208, "git_blob": "687fd075ee49a5979707ff9e96dfe6cf429ff2f4", "sha256": "37f9d1629e2bf06d102e47d370cbfbfd5e0011c5e05d2df59ec35b27b536b715"},
}


def pin(raw):
    return {"bytes": len(raw), "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(),
            "sha256": hashlib.sha256(raw).hexdigest()}


def fixed(name):
    raw = (HERE / name).read_bytes()
    assert pin(raw) == EXPECTED[name], (name, pin(raw))
    return raw


def cpu(pids, rows):
    pids = sorted(pids)
    values = []
    missing = []
    for pid in pids:
        records = rows[pid].get("sigchld", [])
        assert len(records) <= 1, (pid, records)
        if records:
            values.extend(records)
        else:
            missing.append(pid)
    return {"observed_processes": len(pids), "with_sigchld_cpu": len(values),
            "user_ticks": sum(r["utime_ticks"] for r in values),
            "system_ticks": sum(r["stime_ticks"] for r in values),
            "missing_cpu_pids": missing}


def main():
    trace_raw = fixed("full-cold.exec.trace")
    trace = trace_raw.decode("utf-8", "strict")
    decomposed = json.loads(fixed("EXEC_DECOMPOSITION.json"))
    mapping = json.loads(fixed("PHASE_PREFIX_MAP.json"))
    expected_report_raw = fixed("PROCESS_COSTS.json")
    rows, signals, counts = {}, [], Counter()
    for no, line in enumerate(trace.splitlines(), 1):
        m = re.match(r"^(\d+)\s+(execveat|execve)\(", line)
        if m:
            pid = int(m[1])
            a = re.search(r'\["([^"]*)"', line)
            role = a[1] if a else "unparsed"
            row = rows.setdefault(pid, {"pid": pid, "execs": []})
            row["execs"].append({"line": no, "role": role, "raw": line.strip()})
            counts[m[2]] += 1
        terminal = re.match(r"^(\d+)\s+\+\+\+ (exited with (\d+)|killed by ([A-Z0-9]+))", line)
        if terminal:
            pid = int(terminal[1])
            row = rows.setdefault(pid, {"pid": pid, "execs": []})
            assert "termination" not in row, pid
            row["termination"] = {"line": no, "exit_code": int(terminal[3]) if terminal[3] else None,
                                  "signal": terminal[4]}
        event = re.match(r"^(\d+)\s+--- SIGCHLD .*si_pid=(\d+),.*si_status=([^,}]+).*si_utime=(\d+).*si_stime=(\d+)", line)
        if event:
            parent, child = int(event[1]), int(event[2])
            rec = {"parent": parent, "child": child, "line": no, "status": event[3].strip(),
                   "utime_ticks": int(event[4]), "stime_ticks": int(event[5])}
            signals.append(rec)
            rows.setdefault(child, {"pid": child, "execs": []}).setdefault("sigchld", []).append(rec)
    role_of = {pid: row["execs"][-1]["role"] if row["execs"] else "<unobserved exec>"
               for pid, row in rows.items()}
    children = defaultdict(list)
    for rec in signals:
        children[rec["parent"]].append(rec["child"])
    masters = {pid for pid, role in role_of.items() if role == "hia-cold-master"}
    for pid in masters:
        rows[pid]["direct_observed_child_count"] = len(children[pid])
        rows[pid]["direct_child_roles"] = dict(Counter(role_of[x] for x in children[pid]))
    retained_rows = json.loads(fixed("PID_ROWS.json"))
    assert {str(k): v for k, v in rows.items()} == retained_rows
    assert len(rows) == decomposed["unique_pid_rows"] == 16144
    assert len(signals) == decomposed["sigchld_records"] == 16142
    assert dict(counts) == decomposed["exec_syscalls"] == {"execve": 1, "execveat": 16143}
    annotations = re.findall(r"si_[us]time=(\d+) /\* ([0-9.]+) s \*/", trace)
    assert len(annotations) == 1754
    assert all(Decimal(seconds) * 100 == Decimal(ticks) for ticks, seconds in annotations)

    assert mapping["passed"] is True and mapping["product_execution"] is False
    assert mapping["source_head"] == "27cf72205df9af0c740f13c1f54acc078ee2b0df"
    assert len(mapping["rows"]) == 24
    driver_ids = {r["phase_driver_pid"] for r in mapping["rows"]}
    assert len(driver_ids) == 24 and driver_ids <= masters
    roots = {pid for pid in masters if any(role_of[c] == "hia-cold-master" for c in children[pid])}
    assert roots == {2652}
    archive_ids = masters - driver_ids - roots
    assert len(archive_ids) == 22
    assert all(not children[p] for p in archive_ids)
    owner_ids, target_ids, phase_rows = set(), set(), []
    for row in sorted(mapping["rows"], key=lambda r: r["phase"]):
        driver = row["phase_driver_pid"]
        owners = set(children[driver])
        assert len(owners) == len(children[driver])
        assert all(role_of[p] == "hia-cold-child" for p in owners)
        targets = {c for parent in owners for c in children[parent]}
        assert all(len(children[p]) == 1 for p in owners)
        assert len(targets) == len(owners)
        assert all(role_of[p] == "child" for p in targets)
        assert row["first_target_pid"] in targets
        assert row["plan_inputs_before_first_execution_matched"] is True
        assert not owner_ids & owners and not target_ids & targets
        owner_ids |= owners
        target_ids |= targets
        phase_rows.append({
            "phase": row["phase"], "driver_pid": driver, "driver": cpu({driver}, rows),
            "subprocess_owners": cpu(owners, rows), "targets": cpu(targets, rows),
            "target_statuses": dict(Counter(str(rows[p]["termination"]["exit_code"]) for p in targets)),
            "target_signals": dict(Counter(str(rows[p]["termination"]["signal"]) for p in targets)),
        })
    assert owner_ids == {p for p, r in role_of.items() if r == "hia-cold-child"}
    assert target_ids == {p for p, r in role_of.items() if r == "child"}
    assert len(owner_ids) == len(target_ids) == 8047

    manifest = json.loads(fixed("../readback/MANIFEST.json"))
    assert manifest["run_id"] == 49697254040 and manifest["artifact_id"] == 16952804621
    names = [row["path"] for row in manifest["members"]]
    assert len(names) == len(set(names)) == 2027
    journals = [n for n in names if n.endswith("/evidence.hiaqj")]
    archives = [n for n in names if n.endswith(".hiaqar")]
    assert len(journals) == 24 and len(archives) == 22
    inventory = json.loads(fixed("../PHASE_INVENTORY.json"))
    assert inventory["actual_plan_count"] == 60 and inventory["actual_plan_nodes"] == 479890
    assert inventory["journal_count"] == len(journals) and inventory["archive_count"] == len(archives)
    assert {r["phase"] for r in mapping["rows"]} == {r["label"] for r in inventory["phases"] if r["journal_present"]}
    report = {
        "schema": "hepta.actual-failed-cold-process-role-costs.v1",
        "run_id": 49697254040, "source_head": mapping["source_head"],
        "inputs": {name: EXPECTED[name] for name in ("EXEC_DECOMPOSITION.json", "PHASE_PREFIX_MAP.json", "full-cold.exec.trace")},
        "product_executed": False, "whole_cold_qualified": False,
        "exec_counts": dict(counts), "complete_observed_phase_pid_mapping": len(phase_rows),
        "actual_journals_present": len(journals), "actual_archives_present": len(archives),
        "target_cpu_annotations": cpu(target_ids, rows),
        "role_cpu_annotations": [
            {"role": "phase_drivers", **cpu(driver_ids, rows)},
            {"role": "phase_archivers", **cpu(archive_ids, rows)},
            {"role": "master", **cpu(roots, rows)},
        ],
        "phase_rows": phase_rows,
        "ticks_per_annotated_second": 100, "matched_tick_annotations": len(annotations),
        "timestamps_or_syscall_durations_present": False,
        "per_archive_phase_pid_assignment_claimed": False,
        "limitations": [
            "SIGCHLD CPU annotations are retained raw sums, not wall-time measurements or an independently isolated process budget.",
            "Missing CPU records and zero-tick subprocess owners do not establish zero cost.",
            "Archiver invocation lacks a phase label in this trace; per-archive identity is not inferred from PID order.",
            "Existing .hiaqar files are retained bytes; presence alone does not prove the complete cold gate.",
        ],
    }
    raw = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
    assert raw == expected_report_raw, (pin(raw), pin(expected_report_raw))
    result = {"schema": "hepta.actual-failed-cold-process-data-readback.v1",
              "status": "DATA_REPRODUCTION_PASS", "original_run_status": "FAIL",
              "run_id": 49697254040, "product_executed": False,
              "whole_cold_qualified": False, "full_report_bytes_reproduced": True,
              "report": pin(raw), "raw_trace": pin(trace_raw),
              "unique_observed_pids": len(rows), "matched_phase_drivers": len(driver_ids),
              "matched_subprocess_owners": len(owner_ids), "matched_targets": len(target_ids),
              "complete_input_pins_checked": True, "missing_driver_cpu_pids": [17913],
              "archiver_phase_identity_inferred": False}
    (HERE / "PROCESS_COSTS_READBACK.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
