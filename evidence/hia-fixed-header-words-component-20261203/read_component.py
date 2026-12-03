"""Read the frozen fixed-header ABBA evidence without running product code.

This reader uses the standard library only. It never follows paths embedded in
child requests or reports, and it does not import or run the measurement driver.
The physical source checkout is verified against its original Git tree.
"""
from __future__ import annotations

import argparse
from hashlib import sha1, sha256
import json
import os
from pathlib import Path, PurePosixPath
import stat
import statistics

HEAD = "e116e3da5724337059570c87d28496baf4a9fe8f"
TREE = "f4bff933876cb7ce91008cb74eb29338f6a3b748"
PLAN_SHA256 = "6f4ec2d65649b0af8d449c987590fbd2903f3ee826506638fb6216b352c249bb"
PLAN_PATH = "docs/HIA_SELFHOST_FIXED_HEADER_WORDS_COMPONENT_PLAN_20261203.json"
MAX_FILE_BYTES = 32 << 20
SEEN = {}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def metadata(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def read(root, relative):
    require(type(relative) is str, "non-text local member")
    name = PurePosixPath(relative)
    require(not name.is_absolute() and str(name) == relative
            and ".." not in name.parts, "unsafe local member")
    path = root / relative
    for parent in path.parents:
        if parent == root:
            break
        require(not parent.is_symlink(), "symlink in member parents")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and 0 <= before.st_size <= MAX_FILE_BYTES,
                "member is not a bounded single-link regular file")
        parts, remaining = [], before.st_size
        while remaining:
            part = os.read(fd, min(1 << 20, remaining))
            require(bool(part), "member truncated during read")
            parts.append(part)
            remaining -= len(part)
        require(os.read(fd, 1) == b"", "member grew during read")
        raw = b"".join(parts)
        require(metadata(before) == metadata(os.fstat(fd))
                == metadata(path.lstat()), "member changed during read")
    finally:
        os.close(fd)
    key = (str(root), relative)
    current = (metadata(before), pin(raw))
    require(key not in SEEN or SEEN[key] == current, "member changed between reads")
    SEEN[key] = current
    return raw


def no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def decode(raw):
    return json.loads(raw, object_pairs_hook=no_duplicates)


def document(root, relative):
    return decode(read(root, relative))


def git_blob(raw):
    return sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def tree_digest(files):
    root = {}
    for row in files:
        parts = PurePosixPath(row["path"]).parts
        require(parts and not row["path"].startswith("/") and ".." not in parts,
                "invalid Git member")
        current = root
        for part in parts[:-1]:
            current = current.setdefault(part, {})
            require(type(current) is dict, "Git file-directory collision")
        require(parts[-1] not in current, "duplicate Git member")
        current[parts[-1]] = (row["mode"], row["git_blob"])

    def walk(entries):
        payload = bytearray()
        for name, value in sorted(entries.items(),
                                  key=lambda item: item[0].encode()
                                  + (b"/" if type(item[1]) is dict else b"")):
            mode, digest = ("40000", walk(value)) if type(value) is dict else value
            require(mode in ("40000", "100644", "100755"), "unexpected Git mode")
            payload += mode.encode() + b" " + name.encode() + b"\0" + bytes.fromhex(digest)
        return sha1(b"tree " + str(len(payload)).encode() + b"\0" + payload).hexdigest()

    return walk(root)


def case(evidence, folder, name, source_pin, image_pin, compiler_pin,
         runner_pin, limits, *, fill=0, seed=False):
    base = "observations/" + folder + "/" + name
    files = {suffix: read(evidence, base + suffix) for suffix in (
        ".input.bin", ".output.bin", ".image.bin", ".request.json",
        ".stdout.log", ".stderr.log", ".receipt.json")}
    request = decode(files[".request.json"])
    stdout = decode(files[".stdout.log"])
    receipt = decode(files[".receipt.json"])
    require(set(request) == {"capacity", "format", "image", "image_sha256",
                             "output", "source", "source_sha256",
                             "workspace_fill", "workspace_size"}, "request fields")
    require(files[".stderr.log"] == b"", "nonempty original child stderr")
    require(pin(files[".input.bin"]) == source_pin, "complete source differs")
    require(pin(files[".image.bin"]) == image_pin, "complete emitted image differs")
    image = files[".image.bin"]
    expected_output = image + b"\xa5" * (limits["output_capacity"] - len(image))
    require(files[".output.bin"] == expected_output, "output image or untouched tail differs")
    require(request["capacity"] == limits["output_capacity"]
            and request["workspace_size"] == limits["workspace_bytes"]
            and request["workspace_fill"] == fill, "original capacity or fill differs")
    require(request["source_sha256"] == source_pin["sha256"]
            and request["image_sha256"] == compiler_pin["sha256"], "request input pin differs")
    require(request["format"] == ("seed-shared" if seed else "flat-x86-64"),
            "request ABI differs")
    # Embedded absolute paths are metadata only; none is opened.
    require(PurePosixPath(request["source"]).name == name + ".input.bin"
            and PurePosixPath(request["output"]).name == name + ".output.bin"
            and PurePosixPath(receipt["produced_image"]).name == name + ".image.bin",
            "case-local path identity differs")
    require(all(receipt.get(key) == value for key, value in stdout.items()),
            "receipt does not retain original child stdout")
    require(receipt["case"] == name and receipt["format"] == request["format"],
            "receipt case or format differs")
    require(receipt["runner_sha256"] == runner_pin["sha256"]
            and receipt["artifact_sha256"] == compiler_pin["sha256"]
            and receipt["image_sha256"] == compiler_pin["sha256"], "observer/compiler pin differs")
    require(receipt["input_bytes"] == source_pin["bytes"]
            and receipt["input_sha256"] == receipt["source_sha256"] == source_pin["sha256"],
            "receipt source differs")
    require(receipt["produced_bytes"] == len(image)
            and receipt["produced_sha256"] == image_pin["sha256"]
            and receipt["output_sha256"] == sha256(expected_output).hexdigest(),
            "receipt complete output differs")
    require(receipt["limits"] == limits and receipt["status"] == "returned"
            and receipt["source_unchanged"] is True
            and receipt["output_unchanged"] is False
            and receipt["forbidden_compiler_modules_loaded"] == [], "child outcome or limits differ")
    require(receipt["abi_status"] == 0
            and receipt["core_u32"] == receipt["result_u64"] == len(image),
            "actual ABI result differs")
    require(receipt["return_encoding"] == (
        "packed-ABI-status-and-u32" if seed else "zero-extended-u32"), "return encoding differs")
    require(type(receipt["native_elapsed_ns"]) is int
            and 0 < receipt["native_elapsed_ns"] <= receipt["wall_elapsed_ns"]
            <= 20_000_000_000, "original per-child observation bound differs")
    header = receipt["workspace_header"]
    require(all(header[str(offset)] == value for offset, value in {
        0: source_pin["bytes"], 24: source_pin["bytes"], 56: len(image),
        64: 127, 80: 1506, 112: 8187, 1024: 127}.items()), "private-header invariant differs")
    return receipt, pin(files[".receipt.json"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    evidence, source = args.evidence.resolve(strict=True), args.source.resolve(strict=True)
    require(not args.output.exists(), "output already exists")
    plan_raw = read(source, PLAN_PATH)
    require(sha256(plan_raw).hexdigest() == PLAN_SHA256, "frozen plan differs")
    plan = decode(plan_raw)
    require(plan["blocks"] == 8 and plan["samples"] == 64
            and plan["order"] == ["baseline", "candidate", "candidate", "baseline"]
            and plan["input_order"] == ["baseline-source", "candidate-source"],
            "frozen schedule differs")
    before_raw = read(evidence, "SOURCE-BEFORE.json")
    after_raw = read(evidence, "SOURCE-AFTER.json")
    before = decode(before_raw)
    require(before_raw == after_raw and len(before) == 8589
            and tree_digest(before) == TREE, "complete original source inventory differs")
    for row in before:
        raw = read(source, row["path"])
        expected_mode = 0o755 if row["mode"] == "100755" else 0o644
        require(stat.S_IMODE((source / row["path"]).lstat().st_mode) == expected_mode
                and pin(raw) == {key: row[key] for key in ("bytes", "sha256")}
                and git_blob(raw) == row["git_blob"], "physical source member differs")
    for name, expected in {**plan["candidate_source_files"], **plan["unchanged_observers"]}.items():
        require(pin(read(source, name)) == expected, "frozen source/observer differs")
    require(pin(read(source, "benchmarks/hia_selfhost_fixed_header_words/component.py"))
            == plan["driver"], "original driver differs")
    terminal = document(evidence, "TERMINAL.json")
    require(terminal["exit_code"] == 0 and "error" not in terminal
            and terminal["source_commit"] == HEAD and terminal["source_tree"] == TREE
            and terminal["exact_commit_object_verified"] is True
            and terminal["complete_source_unchanged"] is True
            and terminal["source_files"] == 8589, "original terminal outcome differs")
    require(terminal["observer_wall_ns"] < 240_000_000_000
            and read(evidence, "stderr") == b"", "original outer budget/stderr differs")
    for name in ("stdout", "stderr"):
        require(pin(read(evidence, name)) == terminal[name], "original launcher output differs")
    report = document(evidence, "observations/REPORT.json")
    require(report["status"] == "ALL_FROZEN_COMPONENT_CALLS_AND_COMPLETE_OUTPUTS_PASS"
            and "error" not in report and report["whole_cold_qualification_claimed"] is False,
            "original report outcome differs")
    require({key: report["plan"][key] for key in ("bytes", "sha256")} == pin(plan_raw),
            "report plan binding differs")
    for name, expected in report["source_before_and_after"].items():
        require(pin(read(source, name)) == expected, "driver source snapshot differs")
    limits = plan["original_child_limits"]
    runner = plan["unchanged_observers"]["tools/hia_selfhost_child.py"]
    preparation = []
    for arm, original in zip(("baseline", "candidate"), report["preparation"], strict=True):
        input_spec = plan["inputs"][arm + "-source"]
        prefix = "observations/prepare-" + arm + "/"
        seed_pin = pin(read(evidence, prefix + "B0.so"))
        seed_receipt_pin = pin(read(evidence, prefix + "B0.receipt.json"))
        require(original["arm"] == arm
                and {k: original["seed"][k] for k in ("bytes", "sha256")} == seed_pin
                and original["seed_receipt"] == seed_receipt_pin, "original seed binding differs")
        first, _ = case(evidence, "prepare-" + arm, "B1", input_spec["source"],
                        input_spec["expected_image"], seed_pin, runner, limits, seed=True)
        second, _ = case(evidence, "prepare-" + arm, "B2", input_spec["source"],
                         input_spec["expected_image"], input_spec["expected_image"], runner, limits)
        require(read(evidence, prefix + "B1.image.bin") == read(evidence, prefix + "B2.image.bin"),
                "fresh complete fixed point differs")
        require(original["B1_native_elapsed_ns"] == first["native_elapsed_ns"]
                and original["B2_native_elapsed_ns"] == second["native_elapsed_ns"],
                "preparation timing differs")
        preparation.append({"arm": arm, "wall_ns": original["wall_ns"],
                            "B1_native_elapsed_ns": first["native_elapsed_ns"],
                            "B2_native_elapsed_ns": second["native_elapsed_ns"],
                            "seed": seed_pin, "seed_receipt": seed_receipt_pin,
                            "image": input_spec["expected_image"]})
    workspace_controls = []
    for fill in (90, 165, 255):
        for arm in ("baseline", "candidate"):
            for name in plan["input_order"]:
                case_name = f"workspace-{fill:02x}-{arm}-{name}"
                spec = plan["inputs"][name]
                _, receipt_pin = case(evidence, "workspace-controls", case_name, spec["source"],
                    spec["expected_image"], plan["inputs"][arm + "-source"]["expected_image"],
                    runner, limits, fill=fill)
                workspace_controls.append({"case": case_name, "arm": arm, "input": name,
                    "workspace_fill": fill, "image": spec["expected_image"], "receipt": receipt_pin})
    require(workspace_controls == report["workspace_controls"], "workspace control schedule differs")
    rows_raw = read(evidence, "observations/ROWS.jsonl")
    rows = [decode(line) for line in rows_raw.splitlines()]
    require(rows == report["rows"] and len(rows) == 64, "complete timing row inventory differs")
    cursor = 0
    for block in range(8):
        for position, arm in enumerate(("baseline", "candidate", "candidate", "baseline")):
            for name in plan["input_order"]:
                case_name = f"block-{block:02d}-position-{position}-{arm}-{name}"
                row, spec = rows[cursor], plan["inputs"][name]
                receipt, receipt_pin = case(evidence, "measurements", case_name, spec["source"],
                    spec["expected_image"], plan["inputs"][arm + "-source"]["expected_image"],
                    runner, limits)
                require(set(row) == {"arm", "block", "case", "child_wall_elapsed_ns", "image",
                                     "input", "native_elapsed_ns", "observed_call_wall_ns",
                                     "position", "receipt"}, "unexpected public row metadata")
                expected = {"arm": arm, "block": block, "case": case_name, "position": position,
                            "input": name, "image": spec["expected_image"], "receipt": receipt_pin,
                            "native_elapsed_ns": receipt["native_elapsed_ns"],
                            "child_wall_elapsed_ns": receipt["wall_elapsed_ns"]}
                require(all(row[key] == value for key, value in expected.items())
                        and type(row["observed_call_wall_ns"]) is int
                        and row["observed_call_wall_ns"] >= row["child_wall_elapsed_ns"],
                        "original timing row differs")
                cursor += 1
    aggregates, blocks = {}, {}
    for name in plan["input_order"]:
        values = {arm: [r["native_elapsed_ns"] for r in rows
                       if r["arm"] == arm and r["input"] == name]
                  for arm in ("baseline", "candidate")}
        aggregates[name] = {arm: {"count": len(v), "mean_ns": statistics.mean(v),
                                 "median_ns": statistics.median(v), "min_ns": min(v),
                                 "max_ns": max(v)} for arm, v in values.items()}
        aggregates[name]["candidate_to_baseline_mean_ratio"] = (
            statistics.mean(values["candidate"]) / statistics.mean(values["baseline"]))
        blocks[name] = []
        for block in range(8):
            means = {arm: statistics.mean(r["native_elapsed_ns"] for r in rows
                     if r["block"] == block and r["arm"] == arm and r["input"] == name)
                     for arm in ("baseline", "candidate")}
            blocks[name].append({"block": block, **means,
                                "candidate_to_baseline_ratio": means["candidate"] / means["baseline"]})
    require(aggregates == report["aggregates"], "reported arithmetic differs")
    # Verify the directory inventories too: no unnoticed extra timed/control
    # case can be discarded by selecting only the frozen row names.
    suffixes = (".input.bin", ".output.bin", ".image.bin", ".request.json",
                ".stdout.log", ".stderr.log", ".receipt.json")
    for folder, cases in (("measurements", [r["case"] for r in rows]),
                          ("workspace-controls", [r["case"] for r in workspace_controls])):
        expected = {name + suffix for name in cases for suffix in suffixes}
        require({p.name for p in (evidence / "observations" / folder).iterdir()} == expected,
                "extra or missing case files")
    public = {
        "schema": "hepta.hia.fixed-header-words.independent-component-readback.v1",
        "status": "PASS", "measured_commit": HEAD, "measured_tree": TREE,
        "plan": pin(plan_raw), "full_physical_source_files": len(before),
        "source_before_after_inventory": pin(before_raw),
        "native_calls": {"preparation": 4, "nonzero_workspace": 12, "timed": 64},
        "all_complete_outputs_and_untouched_tails_equal": True,
        "original_limits": limits, "outer_observation_seconds": 240,
        "outer_cleanup_seconds": 3, "per_child_observation_seconds": 20,
        "driver": plan["driver"], "original_observers": plan["unchanged_observers"],
        "original_rows_file": pin(rows_raw), "original_report": pin(read(evidence, "observations/REPORT.json")),
        "preparation": preparation, "workspace_controls": workspace_controls,
        "rows": rows, "aggregates": aggregates, "paired_block_means": blocks,
        "measurement_wall_ns": report["measurement_wall_ns"],
        "driver_total_wall_ns": report["total_observed_wall_ns"],
        "observer_wall_ns": terminal["observer_wall_ns"],
        "prior_preflight_failures": ["Git fetch timeout before native calls",
                                     "commit-object reconstruction mismatch before native calls"],
        "rows_removed_or_retried": 0, "raw_archive_published": False,
        "deployment": "not-executed", "model_calls": "not-executed",
        "authoring_cost": "unknown; not recorded as zero",
        "whole_cold_qualified": False, "statistical_significance_claimed": False,
        "scope": "One registered component trial; no whole-cold speedup or release admission is inferred.",
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as stream:
        json.dump(public, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps({"status": public["status"], "native_calls": public["native_calls"],
                      "full_physical_source_files": len(before), "aggregates": aggregates,
                      "output": pin(args.output.read_bytes())}, sort_keys=True))


if __name__ == "__main__":
    main()
