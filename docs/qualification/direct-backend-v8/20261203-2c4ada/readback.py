"""Read-only physical readback of a completed frozen v8 campaign.

This evidence observer does not execute kernels or confer cold qualification.
It re-reads every retained command stream/receipt and joins all actual samples
to the complete case inventory and original independent layout validator.
"""
from collections import Counter
from hashlib import sha256
import importlib.util
import json
import math
from pathlib import Path
import statistics
import subprocess
import sys


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


def jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def identity(row):
    return tuple(row[k] for k in ("mode", "length", "gap", "address_order", "arm"))


def readback(source, output, head):
    source, output = Path(source), Path(output)
    raw = (output / "RESULT.json").read_bytes()
    report = json.loads(raw)
    require(report["ok"] is True and report["status"] == "PASS", "campaign did not pass")
    require(report["expected_head"] == head, "source head differs")
    require(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source,
                                   text=True).strip() == head, "physical source head differs")
    require(not subprocess.check_output(["git", "status", "--porcelain=v1", "--untracked-files=all"],
                                        cwd=source), "physical source changed")
    for path, pin in report["source_identity"].items():
        require(digest(source / path) == pin, "source bytes differ: " + path)
    protocol = json.loads((output / "protocol.json").read_bytes())
    require(protocol == report["protocol"], "protocol copy differs")
    require(digest(output / "protocol.json") ==
            "2dbd9ffb043871079871e8ecad3afb4981d1e5f7c17a609ac12776f0f7f7f748", "protocol pin differs")
    require(protocol["budgets"] == {"single_command_seconds": 120, "cleanup_seconds": 3,
                                     "whole_campaign_seconds": 7200}, "budget differs")
    require(report["elapsed_seconds"] < 7200, "whole campaign budget exceeded")
    require(len(report["rows"]) == len(report["validation_rows"]) == 828, "case inventory incomplete")
    require(sum(len(row["samples"]) for row in report["rows"]) == 17388, "sample inventory incomplete")
    arms = protocol["arms"]
    expected = set()
    for mode in ("sum", "zero", "copy"):
        for length in protocol["lengths"]:
            layouts = ((gap, order) for gap in (131072, 131136)
                       for order in ("src-low", "src-high")) if mode == "copy" else [(131072, "src-low")]
            for gap, order in layouts:
                expected.update((mode, length, gap, order, arm) for arm in arms)
    require(len(expected) == 828 and {identity(r) for r in report["rows"]} == expected,
            "independent complete layout matrix differs")
    require([identity(r) for r in report["rows"]] == [identity(r) for r in report["case_order"]]
            == [identity(r) for r in report["validation_rows"]], "actual frozen order differs")
    require(jsonl(output / "SAMPLES.jsonl") == report["rows"], "sample journal differs")
    require(jsonl(output / "VALIDATION.jsonl") == report["validation_rows"], "validation journal differs")
    require(jsonl(output / "COMMANDS.jsonl") == report["commands"], "command journal differs")
    commands = {}
    for row in report["commands"]:
        label = row["label"]
        require(label not in commands, "duplicate command label")
        commands[label] = row
        owner_path = output / "commands" / (label + ".owner.json")
        receipt = json.loads(owner_path.read_bytes())
        returned = dict(row["owner"])
        require(returned.pop("receipt_sha256") == digest(owner_path),
                "physical owner receipt hash differs: " + label)
        require(returned.pop("supervisor_returncode") == 0, "supervisor did not return zero: " + label)
        require(receipt == returned, "physical owner receipt differs: " + label)
        require(receipt["status"] == "OWNED_PROCESS_COMPLETED" and
                receipt["returncode"] == 0,
                "failed command retained in successful campaign: " + label)
        require(all(receipt["cleanup"][key] is True for key in
                    ("complete", "observed_echild", "leader_reaped")), "cleanup incomplete: " + label)
        for stream in ("stdout", "stderr"):
            path = output / "commands" / (label + "." + stream)
            require(path.stat().st_size == row[stream + "_bytes"] and
                    digest(path) == row[stream + "_sha256"], "command stream differs: " + label)
    validator_path = source / "tools/benchmark_hia_verified_kernels_layout.py"
    require(digest(validator_path) ==
            "54cce49b15be996a117bca542966c70f675363e6c1a826d1580e4b6e4af809fe",
            "original independent validator differs")
    spec = importlib.util.spec_from_file_location("v8_original_validator", validator_path)
    validator = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = validator
    spec.loader.exec_module(validator)
    for index, row in enumerate(report["rows"]):
        observed = jsonl(output / "commands" / ("measure-%04d.stdout" % index))
        require(len(observed) == 22 and observed[0] == row["layout_observation"] and
                observed[1:] == row["samples"], "measurement stream join differs")
        calls = protocol["span_iterations"][str(row["length"])]
        validator.validate_samples(row, observed[0], observed[1:], calls)
        require(row["median_ns_per_call"] == statistics.median(x["ns_per_call"] for x in observed[1:]),
                "recorded median differs")
        untimed = jsonl(output / "commands" / ("validate-%04d.stdout" % index))
        require(untimed == report["validation_rows"][index]["observation"] and
                untimed[1]["ok"] is True and untimed[1]["timed_samples"] == 0,
                "untimed stream join differs")
    for name, pin in report["binaries"].items():
        require((output / name).stat().st_size == pin["bytes"] and
                digest(output / name) == pin["sha256"], "actual binary differs: " + name)
    copies = report["costs"]["artifact_copy_rows"]
    require(len(copies) == 10, "complete ten-library deployment missing")
    for row in copies:
        require(digest(Path(row["source"])) == digest(Path(row["destination"])) == row["sha256"],
                "deployed bytes differ")
    require(len(report["actual_loaded_code"]) == 10, "complete loaded-code audit missing")
    bindings = []
    for index, row in enumerate(report["actual_loaded_code"]):
        require(json.loads((output / ("loaded-%02d.json" % index)).read_bytes()) == row,
                "physical loaded-code receipt differs")
        require(row["ok"] is True and digest(Path(row["path"])) == row["elf_sha256"]
                and all(s["exact_file_bytes_match"] is True for s in row["executable_segments"]),
                "actual loaded-byte observation differs")
        isa = row["kernel_isa"]
        require(isa["ok"] is True and isa["feature_check"]["profile"] == "x86-64-v3"
                and isa["environment_selectors_modified"] is False, "ISA observation differs")
        for image in isa["images"]:
            require(digest(Path(image["path"])) == image["sha256"], "observed ISA image changed")
            bindings.extend(dict(consumer=row["path"], **binding) for binding in image["imports"])
    for path, pin in report["dynamic_dependencies"].items():
        require(digest(Path(path)) == pin, "runtime dependency changed")
    for arm in arms:
        cost = report["costs"]["by_arm"][arm]
        require(cost["measured_cases"] == 138 and cost["measured_samples"] == 2898,
                "per-arm denominator differs")
        for phase in ("package_installation", "service_restart", "rollback"):
            require(cost[phase] == {"status": "not-executed", "wall_seconds": None},
                    "unperformed lifecycle cost is not null")
        require(cost["authoring_and_prior_research"]["status"] == "unknown" and
                cost["authoring_and_prior_research"]["dollars"] is None,
                "unknown author cost is not null")
    return {"schema": "hepta.hia.direct-v8.physical-readback.v1", "ok": True,
            "head": head, "result_bytes": len(raw), "result_sha256": sha256(raw).hexdigest(),
            "cases": 828, "samples": 17388, "commands": len(commands),
            "libraries": 10, "all_command_streams_and_receipts_reopened": True,
            "all_samples_rechecked_with_original_independent_validator": True,
            "all_sources_binaries_dependencies_reopened": True,
            "complete_case_counts": dict(Counter(row["arm"] for row in report["rows"])),
            "actual_import_bindings": bindings,
            "costs": report["costs"], "elapsed_seconds": report["elapsed_seconds"],
            "scope": "physical evidence consistency; no new kernel execution or cold qualification"}


if __name__ == "__main__":
    require(len(sys.argv) == 4, "usage: readback.py SOURCE OUTPUT HEAD")
    result = readback(*sys.argv[1:])
    print(json.dumps(result, sort_keys=True, indent=2))
