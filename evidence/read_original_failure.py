"""Read the complete original Source72 artifact; never execute product code.

An interrupted prefix remains a failed original gate.  This reader independently
binds every ZIP byte, original terminal, full original domain, and completed VM
prefix.  No provider output, traceback, late channel, or source file is rewritten.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import time
import zipfile

ARTIFACT = 15861454929
SIZE = 130971185
SHA256 = "a269a70971bd8a9851a7525313a77d3d9ea4b55707b7b02856b0ba1a7bb8aa08"
HEAD = "3e09c2e943706e049a8bfdc65a85aaa705ce9e6b"
FIELDS = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_uid", "st_gid", "st_size", "st_mtime_ns", "st_ctime_ns")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, "duplicate JSON key")
        value[key] = item
    return value


def parse(raw):
    return json.loads(raw, object_pairs_hook=unique)


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + bytes([0]) + raw).hexdigest()}


def stamp(st):
    return {key: str(getattr(st, key)) for key in FIELDS}


def stream_pin(stream, size):
    digest = hashlib.sha256()
    git = hashlib.sha1(b"blob " + str(size).encode() + bytes([0]))
    total = 0
    while True:
        raw = stream.read(1 << 20)
        if not raw:
            break
        total += len(raw)
        digest.update(raw)
        git.update(raw)
    require(total == size, "whole stream size changed")
    return {"bytes": total, "sha256": digest.hexdigest(), "git_blob": git.hexdigest()}


def match_pin(actual, expected):
    require(actual["bytes"] == expected["bytes"] and actual["sha256"] == expected["sha256"],
            "original declared file pin differs")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    started = time.monotonic_ns()
    args.output.mkdir(mode=0o700, exist_ok=False)
    fd = os.open(args.archive, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as held:
        before = os.fstat(held.fileno())
        require(stat.S_ISREG(before.st_mode) and before.st_size == SIZE, "wrong original regular ZIP")
        original_pin = stream_pin(held, SIZE)
        require(original_pin["sha256"] == SHA256, "original artifact SHA differs")
        held.seek(0)
        with zipfile.ZipFile(held) as archive:
            infos = archive.infolist()
            require(len(infos) == 103, "original member count differs")
            names = [info.filename for info in infos]
            require(len(set(names)) == len(names), "duplicate ZIP member")
            inventory = {}
            for info in infos:
                path = PurePosixPath(info.filename)
                require(not path.is_absolute() and ".." not in path.parts and not info.is_dir(), "unsafe ZIP name")
                require(info.flag_bits & 1 == 0, "encrypted original member")
                with archive.open(info) as stream:
                    row = stream_pin(stream, info.file_size)
                inventory[info.filename] = {**row, "crc32": format(info.CRC, "08x"),
                    "compressed_bytes": info.compress_size, "compression_type": info.compress_type,
                    "external_attr": info.external_attr, "date_time": list(info.date_time)}
            require(sum(row["bytes"] for row in inventory.values()) == 2185608671, "decoded original size differs")

            def raw(name):
                require(inventory[name]["bytes"] <= 16 << 20, "non-streaming read exceeds explicit 16 MiB bound")
                value = archive.read(name)
                match_pin(pin(value), inventory[name])
                return value

            def value(name):
                return parse(raw(name))

            def same(left, right):
                require(inventory[left]["bytes"] == inventory[right]["bytes"], "original channel sizes differ")
                count = 0
                with archive.open(left) as a, archive.open(right) as b:
                    while True:
                        x, y = a.read(1 << 20), b.read(1 << 20)
                        require(x == y, "original complete channels differ")
                        count += len(x)
                        if not x:
                            break
                return count

            bases = {name.split("/originals/")[0] for name in names if "/originals/" in name}
            require(len(bases) == 1, "ambiguous original invocation")
            base = bases.pop()
            orig = base + "/originals/"
            candidate = base + "/complete-vm/candidate/"
            authority = value(orig + "authority.json")
            full = value(orig + "complete-inputs.json")
            basis = value(orig + "base-inputs.json")
            cases, base_cases = full["cases"], basis["cases"]
            ids, base_ids = [case["id"] for case in cases], [case["id"] for case in base_cases]
            require(len(ids) == len(set(ids)) == 15830 and len(base_ids) == len(set(base_ids)) == 232, "original input coverage differs")
            require(authority["schema"] == "hepta.hia.service-bootstrap-original-authority.v3", "wrong authority schema")
            require(authority["ordered_ids"] == ids and authority["count"] == 15830 and authority["base_count"] == 232, "authority domain differs")
            require(authority["source_before"] == authority["source_after"], "original source changed")
            source = authority["source_before"]
            require(len(source) == 586, "source domain differs")
            require(authority["process_terminal_complete"] is True and authority["checkpoint_reports_preserved"] is True,
                    "original terminal authority absent")
            require(authority["native_or_VM_entries"] == 0 and authority["whole_native_stack_qualified"] is False,
                    "originals claimed a candidate or whole-stack result")
            for member, field in (("base-inputs.json", "base_inputs"), ("complete-inputs.json", "complete_inputs"),
                                  ("derived-input-freeze.json", "derived_input_freeze")):
                match_pin(inventory[orig + member], authority[field])
            freeze = value(orig + "derived-input-freeze.json")
            require(freeze["ordered_ids"] == ids, "derived domain freeze differs")
            match_pin(inventory[orig + "complete-inputs.json"], freeze["complete_inputs"])
            original_rows = []
            labels = ["basis-first", "basis-second", "complete-first", "complete-second"]
            require([row["label"] for row in authority["lanes"]] == labels, "original lanes differ")
            for lane in authority["lanes"]:
                label = lane["label"]
                prefix = orig + label + "/"
                for suffix, field in ((".start.json", "start"), (".result.json", "result")):
                    match_pin(inventory[orig + label + suffix], lane[field])
                match_pin(inventory[prefix + "report.json"], lane["report"])
                start = value(orig + label + ".start.json")
                result = value(orig + label + ".result.json")
                report = value(prefix + "report.json")
                terminal = value(prefix + "process-terminal.json")
                match_pin(inventory[prefix + "process-terminal.json"], lane["terminal"])
                require(result["returncode"] == 0 and result["timeout"] is False and result["reaped"] is True,
                        "original child did not exit normally")
                require(result["cleanup_error"] is None and result["supervisor_error"] is None and result["cleanup"]["after"] == [],
                        "original cleanup incomplete")
                require(result["command"] == start["command"] and result["pid"] == start["pid"] == report["pid"] == terminal["pid"],
                        "original process identity differs")
                require(report["source_before"] == report["source_after"] == source, "original source coverage differs")
                require(report["runtime"] == authority["runtime"] and report["implementation"] == authority["implementation"], "runtime differs")
                expected_ids = base_ids if label.startswith("basis") else ids
                require(report["ordered_ids"] == expected_ids and report["count"] == len(expected_ids), "original ordered coverage differs")
                require(report["differences"] == 0 and report["native_or_VM_entries"] == 0, "original comparison differs")
                require(terminal["natural_exit"] is True and terminal["owned_group_gone"] is True, "original natural terminal absent")
                for mapping in (report["files"], terminal["files"], terminal["checkpoint_files"], lane["files"]):
                    for name, expected in mapping.items():
                        match_pin(inventory[prefix + name], expected)
                for channel in ("stdout", "stderr"):
                    match_pin(inventory[orig + label + "." + channel + ".log"], result[channel])
                    require(result[channel]["bytes"] == 0, "original diagnostic channel nonempty")
                original_rows.append({"label": label, "count": len(expected_ids), "elapsed_seconds": result["elapsed_seconds"],
                    "pid": result["pid"], "returncode": 0, "natural_exit": True,
                    "original_report": inventory[prefix + "report.json"], "terminal": inventory[prefix + "process-terminal.json"]})
            identical_channels = {}
            for group in ("basis", "complete"):
                for channel in ("observations.jsonl", "late-events.jsonl", "raw-tracebacks.jsonl", "case-terminals.jsonl"):
                    identical_channels[group + "/" + channel] = same(orig + group + "-first/" + channel, orig + group + "-second/" + channel)

            admitted = value(candidate + "expected-admission.json")
            match_pin(inventory[orig + "authority.json"], admitted["authority"])
            require(admitted["all_original_bytes_admitted_before_candidate_import"] is True and admitted["ordered_ids"] == ids,
                    "candidate prior original admission differs")
            require(value(candidate + "source-before.json") == source, "candidate source domain differs")
            completed = 0
            compared_bytes = 0
            with archive.open(orig + "complete-first/observations.jsonl") as first, archive.open(orig + "complete-second/observations.jsonl") as second, archive.open(candidate + "observations.jsonl") as actual:
                for ordinal, case in enumerate(cases):
                    left, right = first.readline(), second.readline()
                    require(left and left.endswith(bytes([10])) and left == right, "original ordered bytes differ")
                    original = parse(left)
                    require(original["id"] == case["id"], "original record order differs")
                    require(all(part["unraisable"] == [] and part["thread_errors"] == [] for part in original["parts"]), "original provider failure")
                    observed = actual.readline()
                    if observed:
                        require(observed.endswith(bytes([10])) and observed == left, "VM completed record bytes differ")
                        require(completed == ordinal, "VM prefix contains a gap")
                        completed += 1
                        compared_bytes += len(observed)
                require(first.read(1) == second.read(1) == actual.read(1) == b"", "unaccounted observations")
            require(completed == 11765 and compared_bytes == 519574930, "actual interrupted VM prefix differs")
            require(inventory[candidate + "differences.jsonl"]["bytes"] == 0, "VM recorded differences")
            entry_rows = [parse(line) for line in raw(candidate + "entry-counts.jsonl").splitlines()]
            terminals = [parse(line) for line in raw(candidate + "case-terminals.jsonl").splitlines()]
            progress = [parse(line) for line in raw(candidate + "progress.jsonl").splitlines()]
            require(len(entry_rows) == len(terminals) == completed and len(progress) == completed * 2 + 1, "VM prefix terminal cardinality differs")
            entries = 0
            for ordinal, (entry, terminal) in enumerate(zip(entry_rows, terminals)):
                require(entry["id"] == terminal["id"] == ids[ordinal], "VM terminal ordering differs")
                require(type(entry["entries"]) is int and entry["entries"] >= 0, "invalid VM count")
                entries += entry["entries"]
                for offset, event in ((0, "start"), (1, "stop")):
                    require(progress[ordinal * 2 + offset] == {"event": event, "id": ids[ordinal], "ordinal": ordinal}, "VM progress ordering differs")
            require(progress[-1] == {"event": "start", "id": ids[completed], "ordinal": completed}, "pending case differs")
            for absent in ("report.json", "process-terminal.json", "source-after.json", "execution-progress.json"):
                require(candidate + absent not in inventory, "unexpected VM final artifact")

            suite = value("suite.result.json")
            tree = value("suite.tree-terminal.json")
            require(suite["timeout"] is True and suite["timeout_seconds"] == 1800 and suite["cleanup_seconds"] == 3 and suite["returncode"] == -9,
                    "original suite failure is not the captured 1800 second timeout")
            require(suite["reaped"] is True and suite["cleanup"]["after"] == [] and suite["cleanup_error"] is None,
                    "captured suite cleanup incomplete")
            require(tree["all_captured_reaped"] is True and tree["unattributed_children"] == [], "captured tree terminal incomplete")
            require(tree["descendants_captured"] == suite["cleanup"]["descendants_captured"] and tree["descendants_reaped"] == suite["cleanup"]["descendants_reaped"],
                    "captured process tree identity differs")
            suite_start = value("suite.start.json")
            candidate_start = value(base + "/complete-vm/candidate.start.json")
            require(suite_start["command"] == suite["command"] and suite_start["pid"] == suite["pid"], "suite start identity differs")
            require({row["pid"] for row in tree["descendants_captured"]} == {suite["pid"], candidate_start["pid"]}, "unexpected captured descendants")
            for channel in ("stdout", "stderr"):
                match_pin(inventory["suite." + channel + ".log"], suite[channel])
            events = [parse(line) for line in raw("suite/events.jsonl").splitlines()]
            successful = [row["id"] for row in events if row["event"] == "stop" and row["status"] == "success"]
            require(len(successful) == 6 and len(events) == 13 and events[-1]["event"] == "start", "suite method completion differs")
            invocation = value(base + "/parent.json")
            require(invocation["runtime"] == authority["runtime"] and invocation["pid"] == suite["pid"], "invocation differs")
            result = {"schema": "hepta.hia.original-source72-interrupted-full-read.v1",
                "status": "PASS_DATA_READ_ORIGINAL_GATE_REMAINS_FAILED", "source_head": HEAD,
                "original_run": 47348539922, "original_job": 145094544439, "artifact_id": ARTIFACT,
                "original_zip": original_pin, "members": len(inventory), "decoded_bytes": sum(row["bytes"] for row in inventory.values()),
                "all_members_complete_crc_sha256_git": True, "source_domain_files": len(source),
                "source_before_originals_and_candidate_equal": True, "candidate_source_after_present": False,
                "runtime": invocation["runtime"], "original_lanes": original_rows,
                "original_identical_full_channels": identical_channels,
                "candidate_completed_cases": completed, "candidate_complete_record_bytes_equal_to_both_originals": compared_bytes,
                "candidate_uncompleted_cases": len(ids) - completed, "candidate_pending_case": progress[-1],
                "candidate_completed_VM_entries": entries, "candidate_natural_process_terminal_present": False,
                "candidate_late_terminal_equality_qualified": False, "candidate_full_domain_qualified": False,
                "candidate_started_after_outer_start_seconds": (candidate_start["started_time_ns"] - suite_start["started_time_ns"]) / 1e9,
                "outer_original_elapsed_seconds": suite["elapsed_seconds"], "outer_original_budget_seconds": 1800,
                "original_cleanup_budget_seconds": 3, "captured_cleanup": tree,
                "completed_suite_methods": successful, "pending_suite_method": events[-1]["id"],
                "following_methods_observed": False, "original_source72_passed": False, "original_source73_passed": False,
                "native_workload_executed_by_reader": False, "product_code_executed_by_reader": False,
                "whole_native_stack_qualified": False, "causal_performance_claim": None,
                "inventory": inventory}
        held.seek(0)
        require(stream_pin(held, SIZE) == original_pin, "held ZIP changed during complete data read")
        after = os.fstat(held.fileno())
        require(stamp(before) == stamp(after) == stamp(args.archive.lstat()), "original ZIP physical identity changed")
        result["original_zip_before"] = stamp(before)
        result["original_zip_after"] = stamp(after)
        result["elapsed_ns"] = time.monotonic_ns() - started
        payload = (json.dumps(result, sort_keys=True, indent=2) + "\n").encode()
        with (args.output / "report.json").open("xb") as stream:
            stream.write(payload)
        print(json.dumps({"status": result["status"], "report": pin(payload), "elapsed_ns": result["elapsed_ns"],
            "completed": completed, "uncompleted": len(ids) - completed, "completed_VM_entries": entries}))


if __name__ == "__main__":
    main()
