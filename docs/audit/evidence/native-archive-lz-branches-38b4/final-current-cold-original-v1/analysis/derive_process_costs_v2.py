"""Derive actual current failed-cold process annotations using only fixed original data."""
from pathlib import Path
from collections import Counter, defaultdict
from decimal import Decimal
import hashlib
import json
import re

HERE = Path(__file__).resolve().parent
EXPECTED = {
    "../PHASE_INVENTORY.json": {
        "bytes": 17648,
        "git_blob": "6720f0684bd9ce4bbf73695c3b3d50db8f2253c7",
        "sha256": "5bfd7a0e8f286e40a813fca56aefc004430ffbfd02a12f3ffd000e57a6d98dda"
    },
    "../readback/MANIFEST.json": {
        "bytes": 760388,
        "git_blob": "e3dacee79405a11a14ac7580feb82e9b21aef29c",
        "sha256": "d69ba05418483e9ce203712e89a76d9299ad0d2011590049bf14768ecfc8f527"
    },
    "EXEC_DECOMPOSITION.json": {
        "bytes": 32827,
        "git_blob": "ecc67e708887d14fa7d480254cdf9cced3264a23",
        "sha256": "b159a7490e5a0c1f403c049355a445557eb4290003c581e430515c6a4bab1c60"
    },
    "PHASE_PREFIX_MAP.json": {
        "bytes": 39422,
        "git_blob": "c9cfd8a0c0e1f0b98bc49ff83ffde5ad8a64262f",
        "sha256": "83ba38c0a26b15fafd1c0c87c78da01ee4cf9c4bab999bdf54a134af62c45e07"
    },
    "PID_ROWS.json": {
        "bytes": 7036056,
        "git_blob": "eb5169a2869599f787eec12964af7c8761792444",
        "sha256": "c5e82ba245dec8eebe38f817767586a97e3326e4e2625235682aa3027dd0673e"
    },
    "full-cold.exec.trace": {
        "bytes": 4893961,
        "git_blob": "818b02bd9e383c9369434253964978faa65392a4",
        "sha256": "9345401238444ea9562043bb452b9e33bbebb52d505ffe6b78d6590ddf5bd95e"
    },
    "ACTUAL_PHASE_PLANS.json": {
        "bytes": 21936,
        "git_blob": "bb783bba344be7add9b5a90de52af6ee2fc9dac0",
        "sha256": "89f82bd8ce146f90688ae6840a872db2125495e9e77d2db6db3b32d5e6ef1610"
    }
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
    assert len(rows) == decomposed["unique_pid_rows"] == 19944
    assert len(signals) == decomposed["sigchld_records"] == 19943
    assert dict(counts) == decomposed["exec_syscalls"] == {"execve": 1, "execveat": 19943}
    annotations = re.findall(r"si_[us]time=(\d+) /\* ([0-9.]+) s \*/", trace)
    assert len(annotations) == 1941
    assert all(Decimal(seconds) * 100 == Decimal(ticks) for ticks, seconds in annotations)

    assert mapping["passed"] is True and mapping["product_execution"] is False
    assert mapping["source_head"] == "1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0"
    assert len(mapping["rows"]) == 24
    driver_ids = {r["phase_driver_pid"] for r in mapping["rows"]}
    assert len(driver_ids) == 24 and driver_ids <= masters
    roots = {pid for pid in masters if any(role_of[c] == "hia-cold-master" for c in children[pid])}
    assert roots == {2663}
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
    assert len(owner_ids) == len(target_ids) == 9947

    manifest = json.loads(fixed("../readback/MANIFEST.json"))
    assert manifest["run_id"] == 49752910836 and manifest["artifact_id"] == 16978330555
    names = [row["path"] for row in manifest["members"]]
    assert len(names) == len(set(names)) == 2028
    journals = [n for n in names if n.endswith("/evidence.hiaqj")]
    archives = [n for n in names if n.endswith(".hiaqar")]
    assert len(journals) == 24 and len(archives) == 22
    inventory = json.loads(fixed("../PHASE_INVENTORY.json"))
    plans = json.loads(fixed("ACTUAL_PHASE_PLANS.json"))
    assert plans["passed"] is True and plans["actual_plan_count"] == 60 and plans["actual_plan_nodes"] == 479890
    assert plans["source_head"] == mapping["source_head"]
    assert inventory["journal_count"] == len(journals) and inventory["archive_count"] == len(archives)
    assert {r["phase"] for r in mapping["rows"]} == {Path(r["path"]).parent.name for r in inventory["journals"]}
    report = {
        "schema": "hepta.actual-failed-cold-process-role-costs.v1",
        "run_id": 49752910836, "source_head": mapping["source_head"],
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
    (HERE / "PROCESS_COSTS.json").open("xb").write(raw)
    result = {"schema": "hepta.actual-failed-cold-process-data-readback.v1",
              "status": "COMPLETE_ORIGINAL_PROCESS_DERIVATION_PASS", "original_run_status": "FAIL",
              "run_id": 49752910836, "product_executed": False,
              "whole_cold_qualified": False, "complete_raw_trace_reparsed": True,
              "report": pin(raw), "raw_trace": pin(trace_raw),
              "unique_observed_pids": len(rows), "matched_phase_drivers": len(driver_ids),
              "matched_subprocess_owners": len(owner_ids), "matched_targets": len(target_ids),
              "complete_input_pins_checked": True, "missing_driver_cpu_pids": cpu(driver_ids, rows)["missing_cpu_pids"],
              "archiver_phase_identity_inferred": False}
    (HERE / "PROCESS_COSTS_READBACK.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
