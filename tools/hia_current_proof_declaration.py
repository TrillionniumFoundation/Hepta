"""Produce proof declaration data from actual native construction and original gates.

This is development authoring. Native release execution still enforces the
source, compiler, module, wrapper, product, and frozen declaration byte pins.
A completed cold campaign and all twenty original groups are mandatory before
this author can emit a qualified declaration. Inspection never grants one.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re

from tools.hia_cold_compiler import _regular, read_cold_build_inputs
from tools.hia_component_input_custody import (
    _name, _head_tree, _captured_tree_entries, _git_object,
    verify_component_custody,
)

RECEIPT = "docs/HIA_BACKGROUND_NATIVE_PROOF_QUALIFICATION.json"
BINDING_SCHEMA = "hepta.hia.current-proof-declaration-custody.v1"
EVIDENCE_SCHEMA = "hepta.hia.original-proof-groups-evidence.v1"
MAX_BYTES = 64 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def checked_pin(record):
    require(type(record) is dict and type(record.get("bytes")) is int
            and 0 <= record["bytes"] <= MAX_BYTES
            and type(record.get("sha256")) is str
            and re.fullmatch(r"[0-9a-f]{64}", record["sha256"]) is not None,
            "invalid proof evidence byte identity")
    return {key: record[key] for key in ("bytes", "sha256")}


def pinned_file(record, *, root=None):
    expected = checked_pin(record)
    path = Path(record["path"]) if root is None else root / _name(record["path"])
    raw = _regular(path.absolute(), MAX_BYTES, allow_empty=True)
    require(pin(raw) == expected, "proof evidence bytes differ: " + str(path))
    return raw


def current_compiler_pin(record, *, root):
    """Read a current proof binding; retain the old receipt's separate path.

    The qualified construction commit may precede the commit containing its
    derived declaration. Every native resource must nevertheless match both
    that exact Git tree and the consuming source tree, byte for byte.
    """
    require(record.get("schema") == "hepta.hia.current-proof-native-release.v1",
            "inspection or unknown data cannot supply a proof declaration")
    binding = record.get("current_construction_custody")
    if binding is None:
        return None
    require(type(binding) is dict and binding.get("schema") == BINDING_SCHEMA,
            "unknown current proof construction custody")
    require(record.get("component_qualified") is True
            and record.get("whole_native_release") is False,
            "an incomplete proof declaration cannot authorize a current compiler")
    custody = binding["component_custody"]
    require(custody.get("schema") == "hepta.hia.component-input-custody.v1"
            and custody.get("host_authoring_is_native_qualified") is False
            and custody.get("whole_native_delivery_qualified") is False,
            "proof component custody grants foreign authority")
    head, tree = custody["source_head"], custody["source_tree"]
    require(head == binding["source_head"] and tree == binding["source_tree"]
            and re.fullmatch(r"[0-9a-f]{40}", head) is not None
            and re.fullmatch(r"[0-9a-f]{40}", tree) is not None,
            "proof construction source commit/tree binding differs")
    cold = checked_pin(binding["cold_report"])
    generation = checked_pin(binding["cold_generation"])
    require(cold["sha256"] == custody["cold_report_sha256"]
            and generation["sha256"] == custody["compiler_sha256"],
            "proof cold report or B3 differs from source custody")
    require(checked_pin(binding["native_construction"])
            == checked_pin(record["native_construction"])
            and checked_pin(binding["original_qualification"])
            == checked_pin(record["original_qualification"]),
            "proof declaration detached from actual construction or original groups")
    groups = record["original_groups"]
    require(len(groups) == 20 and {row["index"] for row in groups} == set(range(20))
            and all(row.get("passed") is True and row.get("returncode") == 0
                    and row.get("current_products_bound") is True
                    and row.get("original_assertions_domains_timeouts_unchanged") is True
                    for row in groups),
            "all twenty complete original proof groups are required")
    phases = binding["physical_phase_readback"]
    require(len(phases) == 60 and len({row["id"] for row in phases}) == 60,
            "complete physical native cold evidence is required")
    for phase in phases:
        require(checked_pin(phase["archive"])["bytes"] > 0
                and checked_pin(phase["journal"])["bytes"] > 0,
                "empty physical native cold evidence")
    resources = record["source_files"]
    require(RECEIPT not in resources,
            "a proof declaration cannot pin its own earlier contents as a source")
    entries = {**custody["native_inputs"], **custody["host_authoring_inputs"]}
    require(set(entries) == set(resources), "proof source custody domain differs")
    root = Path(root).absolute()
    require(_head_tree(root, head) == tree, "qualified proof Git commit/tree differs")
    git_entries = _captured_tree_entries(root, tree, resources)
    for name, expected in resources.items():
        _name(name)
        mode, blob = git_entries[name]
        require(mode == entries[name]["git_mode"] and blob == entries[name]["git_blob"]
                and checked_pin(entries[name]) == checked_pin(expected),
                "proof resource Git/byte custody differs: " + name)
        original = _git_object(root, blob, "blob")
        actual = _regular(root / name, MAX_BYTES)
        require(actual == original and pin(actual) == checked_pin(expected),
                "consuming proof resource differs from its qualified source: " + name)
    selfhost = [row for row in record["modules"]
                if row["path"] == "examples/hia_bootstrap/selfhost.hepta"]
    require(len(selfhost) == 1 and checked_pin(selfhost[0]["flat"]) == generation,
            "qualified source compiler differs from the admitted physical B3")
    return checked_pin(record["compiler"])


def original_script_binding(row, bound, old, replacements, *, root):
    """Check script bytes independently; this grants no group qualification."""
    original = pinned_file(row["original_script"], root=root)
    candidate = pinned_file(row["candidate_script"], root=root)
    require(pin(original) == checked_pin(old["original_script"])
            and pin(original) == checked_pin(bound["original"])
            and pin(candidate) == checked_pin(bound["candidate"])
            and row["script"] == old["script"] == bound["name"],
            "original proof script or current candidate differs")
    inverse = candidate.decode("utf-8")
    for before, after in reversed(replacements):
        inverse = inverse.replace(after, before)
    require(inverse.encode("utf-8") == original,
            "current proof candidate changed an original assertion or domain")


def original_report_passed(script, report):
    """Preserve the success field used by each exact original control."""
    if script in ("qualify-bounded-public-facade-v8.py",
                  "qualify-bounded-concentrated-facade-v8.py"):
        return report.get("status") == "passed"
    return report.get("passed") is True


def original_groups(evidence_path, baseline, construction_pin, source_head):
    """Read original scripts, current candidates, and actual reports independently."""
    root = Path(evidence_path).absolute().parent
    raw = _regular(Path(evidence_path).absolute(), MAX_BYTES)
    evidence = json.loads(raw)
    require(evidence.get("schema") == EVIDENCE_SCHEMA
            and evidence.get("all_original_groups_executed") is True
            and evidence.get("cross_host_results_combined") is False
            and evidence.get("whole_native_release") is False,
            "complete single-host original proof evidence is required")
    require(checked_pin(evidence["native_construction"]) == construction_pin
            and pin(pinned_file(evidence["native_construction"], root=root)) == construction_pin
            and evidence.get("source_head") == source_head,
            "original proof groups used a different native construction or source")
    suite = json.loads(pinned_file(evidence["suite_request"], root=root))
    require(suite["host"] == evidence["execution_host"]
            and suite["all_20_indices"] == list(range(20))
            and suite["original_deadlines_assertions_domains_unchanged"] is True,
            "original proof execution host or domain differs")
    fixture_raw = pinned_file(evidence["fixture_manifest"], root=root)
    fixture = json.loads(fixture_raw)
    require(pin(fixture_raw)["sha256"] == suite["fixture_manifest_sha256"]
            and fixture.get("source_head") == source_head,
            "original proof execution detached from its fixed fixture or source")
    rows = evidence["groups"]
    require(len(rows) == 20 and {row["index"] for row in rows} == set(range(20)),
            "an original proof group is absent or duplicated")
    expected = {row["index"]: row for row in baseline["original_groups"]}
    result = []
    for row in sorted(rows, key=lambda value: value["index"]):
        index = row["index"]
        old, bound = expected[index], fixture["scripts"][index]
        original_script_binding(row, bound, old, fixture["replacements"], root=root)
        request = json.loads(pinned_file(row["request"], root=root))
        run = json.loads(pinned_file(row["result"], root=root))
        report_raw = pinned_file(row["report"], root=root)
        report = json.loads(report_raw)
        stdout = pinned_file(row["stdout"], root=root)
        stderr = pinned_file(row["stderr"], root=root)
        require(request["group"] == run["group"] == index
                and request["native_deadlines_unchanged"] is True
                and request["script"] == bound
                and request["products"] == fixture["products"]
                and checked_pin(request["source_construction"]) == construction_pin
                and checked_pin(run["source_construction"]) == construction_pin
                and run.get("returncode") == 0 and run.get("script_exit_zero") is True
                and run.get("bound_inputs_unchanged") is True
                and checked_pin(run["report"]) == pin(report_raw)
                and original_report_passed(old["script"], report),
                "an original proof execution or actual report did not pass")
        for name, product in fixture["products"].items():
            require(checked_pin(evidence["products"][name]) == checked_pin(product),
                    "proof products differ across original groups")
        metrics = {key: value for key, value in report.items()
                   if type(value) in (int, float, bool) or key == "counts"}
        counts = [report[key] for key in ("cases", "count", "tests")
                  if type(report.get(key)) is int]
        counts += [len(report[key]) for key in ("rows", "cases", "calls")
                   if isinstance(report.get(key), list)]
        result.append({
            "index": index, "script": old["script"], "passed": True,
            "current_products_bound": True,
            "original_script": {**old["original_script"]},
            "candidate_script": {**bound["candidate"]},
            "report": {**run["report"]},
            "log": {"path": row["stdout"]["path"], **pin(stdout)},
            "stderr": {"path": row["stderr"]["path"], **pin(stderr)},
            "returncode": 0, "elapsed_ns": run["elapsed_ns"],
            "original_assertions_domains_timeouts_unchanged": True,
            "case_count": counts[0] if counts else None,
            "reported_metrics": metrics,
            "execution_host": evidence["execution_host"],
        })
    return raw, evidence, result


def prepare(snapshot, cold_path, construction_path, *, evidence_path=None):
    snapshot = Path(snapshot).absolute()
    construction_path = Path(construction_path).absolute()
    raw_build = _regular(construction_path, MAX_BYTES)
    build = json.loads(raw_build)
    require(build.get("passed") is True
            and build.get("current_source_native_construction") is True
            and build.get("native_filter_construction_passed") is True
            and build.get("original_native_limits_unchanged") is True
            and build["source"] == build["source_after"]
            and build["source"]["tracked_status"] == "",
            "complete unchanged current native proof construction is required")
    baseline_raw = _regular(snapshot / RECEIPT, MAX_BYTES)
    baseline = json.loads(baseline_raw)
    require(pin(baseline_raw) == checked_pin(build["source_files"][RECEIPT]),
            "original qualification declaration differs from construction custody")
    inputs = read_cold_build_inputs(cold_path)
    require(inputs.native and inputs.source_head == build["source"]["head"],
            "original native cold campaign and construction commit differ")
    all_captured = {
        name: _regular(snapshot / _name(name), MAX_BYTES)
        for name in build["source_files"]
    }
    for name, raw in all_captured.items():
        require(pin(raw) == checked_pin(build["source_files"][name]),
                "native construction source changed: " + name)
    verify_component_custody(
        build["source_custody"], inputs.compiler_bytes, inputs.report_bytes,
        inputs.sources, all_captured, root=snapshot,
    )
    names = baseline["source_files"]
    require(RECEIPT not in names, "self-referential proof source declaration")
    captured = {name: all_captured[name] for name in names}
    custody = inputs.capture_custody(captured, root=snapshot)
    require(custody["source_tree"] == build["source"]["tree"],
            "original cold source tree and native construction tree differ")
    phases = []
    from tools.hia_native_cold_chain import retained_evidence_pin
    location = inputs.compiler.parent.parent.parent / "qualification"
    for row in inputs.report["phases"]:
        archive = retained_evidence_pin(location / (row["id"] + ".hiaqar"))
        journal = retained_evidence_pin(location / row["id"] / "evidence.hiaqj")
        require(archive["sha256"] == row["archive_sha256"]
                and journal["sha256"] == row["journal_sha256"],
                "physical original cold archive or journal differs")
        phases.append({"id": row["id"], "archive": archive, "journal": journal})
    require(len(phases) == 60, "complete original physical cold domain required")
    for product in build["products"].values():
        pinned_file(product)
    pinned_file(build["normalizer"])
    pinned_file(build["normalizer"]["build"])
    compiler_pins = [
        row["image"] for row in build["calls"]
        if isinstance(row.get("image"), dict)
        and checked_pin(row["image"]) == checked_pin(build["compiler"])
    ]
    require(compiler_pins, "actual executing source compiler file is absent")
    compiler_raw = pinned_file(compiler_pins[0])
    require(compiler_raw.count(inputs.compiler_bytes) == 1,
            "executing source compiler does not contain the exact admitted B3")
    for name, tree in build["recursive_algorithm_trees"].items():
        product = pinned_file(build["products"][name])
        require(tree["physical_byte_locations_verified"] is True
                and tree["recursive_algorithm_leaf_count"] == len(tree["leaves"]),
                "native recursive proof product was not physically read back")
        for leaf in tree["leaves"]:
            offset = leaf["physical_offset"]
            require(type(offset) is int and offset >= 0
                    and pin(product[offset:offset + leaf["bytes"]]) == checked_pin(leaf),
                    "physical recursive proof leaf differs")
    binding = {
        "schema": BINDING_SCHEMA,
        "source_head": custody["source_head"], "source_tree": custody["source_tree"],
        "cold_report": {"path": str(inputs.report_path), **pin(inputs.report_bytes)},
        "cold_generation": pin(inputs.compiler_bytes),
        "component_custody": custody,
        "native_construction": {"path": str(construction_path), **pin(raw_build)},
        "physical_phase_readback": phases,
    }
    inputs.unchanged()
    if evidence_path is None:
        return {
            "schema": "hepta.hia.current-proof-declaration-inspection.v1",
            "component_qualified": False, "whole_native_release": False,
            "original20_evidence_required": True,
            "construction_custody": binding,
            "compiler": checked_pin(build["compiler"]),
            "normalizer": checked_pin(build["normalizer"]),
            "products": {name: checked_pin(value) for name, value in build["products"].items()},
        }
    evidence_raw, evidence, groups = original_groups(
        evidence_path, baseline, pin(raw_build), build["source"]["head"])
    for name, product in build["products"].items():
        require(checked_pin(evidence["products"][name]) == checked_pin(product),
                "qualified proof executable differs from actual construction")
    record = deepcopy(baseline)
    for key in ("normalizer", "recursive_algorithm_trees", "modules", "compiler",
                "native_kit_composer", "kits", "wrappers", "combined_sha", "products"):
        record[key] = deepcopy(build[key])
    record["source_files"] = {name: pin(raw) for name, raw in captured.items()}
    record["native_construction"] = binding["native_construction"]
    record["original_qualification"] = {
        "path": str(Path(evidence_path).absolute()), **pin(evidence_raw),
    }
    record["original_groups"] = groups
    binding["original_qualification"] = record["original_qualification"]
    record["current_construction_custody"] = binding
    record["component_qualified"] = True
    record["source_only_release_owner_execution"] = False
    record["production_activation"] = False
    record["whole_native_release"] = False
    record["final_BG_parent_rebinding"] = False
    current_compiler_pin(record, root=snapshot)
    inputs.unchanged()
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-snapshot", required=True, type=Path)
    parser.add_argument("--cold-report", required=True, type=Path)
    parser.add_argument("--construction", required=True, type=Path)
    parser.add_argument("--original20-evidence", type=Path)
    parser.add_argument("--inspect", action="store_true")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    require(args.inspect != (args.original20_evidence is not None),
            "choose inspection or complete original20 evidence")
    record = prepare(
        args.source_snapshot, args.cold_report, args.construction,
        evidence_path=None if args.inspect else args.original20_evidence,
    )
    raw = (json.dumps(record, indent=2, sort_keys=True) + "\n").encode()
    with args.output.open("xb") as stream:
        stream.write(raw)
    print(json.dumps({
        "output": str(args.output), **pin(raw),
        "component_qualified": record["component_qualified"],
        "whole_native_release": False,
    }))


if __name__ == "__main__":
    main()
