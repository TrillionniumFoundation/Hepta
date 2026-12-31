"""Selector controls over one real current-v9 builder installation.

Negative subjects are separate physical copies of that admitted installation.
Transport digests are rebound so a semantic refusal is not credited to a stale
outer pin. These invalid test subjects are never builder qualifications. No
target is mapped or run; the only positive originates from the actual builder.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from hepta import hia_module_compiler_v9_capacity_v97_producer as policy
from hepta.hia_program_selfhost import SelfhostBuildRejected

REPORT_SCHEMA = "hepta.audit.current-v9-capacity-v97-module-admission-controls.v1"
MANIFEST_NAME = "module-manifest.json"
BASE_NAME = "compiler-manifest.json"
V8_OBJECT_SOURCE = "experiments/hia_compiler_owners_modular/object_recursive_bool_ops.hepta"
V8_OBJECT_SOURCE_SHA = "61a5c75bf41033c446f92a40287138d1b9a297c6c6157e8cce132a308ee58c58"


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def write_new(path, raw, *, executable=False):
    mode = 0o700 if executable else 0o600
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def decoded(files, name):
    return policy._decode(files[name])


def replace_json(files, name, value):
    files[name] = policy.canonical(value)


def edit_json(files, name, edit):
    value = decoded(files, name)
    edit(value)
    replace_json(files, name, value)


def proof_rows(proof):
    return {row["stage"]: row for row in proof["stages"]}


def rebind_records(files, proof, *, wrong_lineage=False):
    """Rebind copied record identities, never manufacture native observations.

    Original observation arrays, returns, output hashes, timings and ownership
    receipts stay intact except for the explicitly named negative mutation.
    """
    rows = proof_rows(proof)
    source_sha = policy.digest(files["source-map.json"])
    cold_sha = policy.digest(files["cold-report.json"])
    proof["source_map_sha256"] = source_sha
    proof["cold_report_sha256"] = cold_sha
    for stage in policy.STAGE_CALLS:
        row = rows[stage]
        row["owner"]["receipt_sha256"] = policy.digest(files[stage + "-owner.json"])
        request = decoded(files, stage + "-request.json")
        request["source_map_sha256"] = source_sha
        request["prior"] = {
            prior: policy.digest(policy.canonical(rows[prior]))
            for prior in policy.PRIOR_STAGES[stage]
        }
        if wrong_lineage and stage == "installation":
            # An actual predecessor digest of the wrong role, not a malformed pin.
            request["prior"]["compiler"] = policy.digest(policy.canonical(rows["owners"]))
        if stage == "owners":
            request["seed_files"]["cold-report.json"] = cold_sha
        elif stage == "compiler":
            request["owners"] = deepcopy(proof["owners"])
        request_raw = policy.canonical(request)
        files[stage + "-request.json"] = request_raw
        row["request_sha256"] = policy.digest(request_raw)
        native = decoded(files, stage + "-native.json")
        native["request_sha256"] = row["request_sha256"]
        native["result"] = deepcopy(
            {"owners": proof["owners"]} if stage == "owners"
            else proof["compiled" if stage == "compiler" else stage]
        )
        native_raw = policy.canonical(native)
        files[stage + "-native.json"] = native_raw
        row["native_report_sha256"] = policy.digest(native_raw)
    replace_json(files, "build-observations.json", proof)


def rebound_manifest(original, files, base):
    value = deepcopy(original)
    value["source_map_sha256"] = policy.digest(files["source-map.json"])
    base_raw = policy.canonical(base)
    value["compiler_manifest_sha256"] = policy.digest(base_raw)
    value["files"] = {
        name: {"bytes": len(files[name]), "sha256": policy.digest(files[name])}
        for name in policy.IMAGE_FILES + policy.RECORD_FILES
    }
    return policy.canonical(value), base_raw


def publish_copy(directory, files, base_raw, manifest_raw):
    directory.mkdir(mode=0o700, parents=False, exist_ok=False)
    for name in policy.IMAGE_FILES + policy.RECORD_FILES:
        require(Path(name).name == name, "unexpected nested installation member")
        write_new(directory / name, files[name], executable=name == "hia-core-json")
    write_new(directory / BASE_NAME, base_raw)
    write_new(directory / MANIFEST_NAME, manifest_raw)
    expected = {**files, BASE_NAME: base_raw, MANIFEST_NAME: manifest_raw}
    for name, raw in expected.items():
        limit = policy.MANIFEST_LIMIT if name == MANIFEST_NAME else policy.LIMIT
        require(policy._read(directory / name, limit).raw == raw,
                "control subject changed during physical readback: " + name)
    return directory / MANIFEST_NAME, policy.digest(manifest_raw)


def mutate(name, files, base):
    proof = decoded(files, "build-observations.json")
    rows = proof_rows(proof)
    if name == "scope_cold_claim":
        proof["scope"]["full_cold_qualification_passed"] = True
    elif name == "legacy_cold_claim":
        base["cold_report_sha256"] = policy.digest(files["cold-report.json"])
    elif name == "cold_cleanup_refusal":
        edit_json(files, "cold-report.json", lambda v:
                  v["checks"].update(owned_process_tree_cleanup_confirmed=False))
    elif name == "cold_source_mismatch":
        edit_json(files, "cold-report.json", lambda v:
                  v["source_manifest"].update({"tools/hia_selfhost_contract.py": "0" * 64}))
    elif name == "current_source_map_mismatch":
        edit_json(files, "source-map.json", lambda v:
                  v["files"]["examples/hia_bootstrap/selfhost.hepta"].update(sha256="0" * 64))
    elif name == "owner_cleanup_incomplete":
        edit_json(files, "owners-owner.json", lambda v:
                  v["cleanup"].update(observed_echild=False))
        rows["owners"]["owner"]["cleanup"]["observed_echild"] = False
    elif name == "boolean_completed_calls":
        rows["owners"]["completed_native_calls"] = True
        edit_json(files, "owners-native.json", lambda v: v.update(completed_native_calls=True))
    elif name == "boolean_sequence_alias":
        # True == 1 in Python; the original second sequence number really is 1.
        require(decoded(files, "compiler-native.json")["observations"][1]["sequence"] == 1,
                "the original compiler sequence no longer has this control subject")
        edit_json(files, "compiler-native.json", lambda v:
                  v["observations"][1].update(sequence=True))
    elif name == "historical_entry_offset":
        proof["compiled"]["entry"]["callable_offset"] = 676804
    elif name == "v8_object_source_substitution":
        # No old image or successful old-owner observation is fabricated.
        proof["owners"]["object"].update(source=V8_OBJECT_SOURCE,
                                             source_sha256=V8_OBJECT_SOURCE_SHA)
    elif name == "wrong_stage_lineage":
        pass  # Apply after the legitimate predecessor hashes are rebound.
    elif name == "packaged_byte_changed":
        image = bytearray(files["hia-core-json"])
        image[-1] ^= 1
        files["hia-core-json"] = bytes(image)
        base["executable_sha256"] = policy.digest(image)
        base["executable_bytes"] = len(image)
    else:
        raise AssertionError("unknown admission control")
    rebind_records(files, proof, wrong_lineage=name == "wrong_stage_lineage")


CASES = (
    ("scope_cold_claim", "E_HIA_MODULE_V9_CAPACITY_V97_INSTALLATION", "current-module build provenance differs"),
    ("legacy_cold_claim", "E_HIA_MODULE_V9_CAPACITY_V97_INSTALLATION", "module-built delivery provenance differs"),
    ("cold_cleanup_refusal", None, "a completed matching native cold qualification is required"),
    ("cold_source_mismatch", None, "cold qualification source identity does not match current source"),
    ("current_source_map_mismatch", "E_HIA_MODULE_V9_CAPACITY_V97_INSTALLATION", "current-module installation source closure differs"),
    ("owner_cleanup_incomplete", "E_HIA_MODULE_V9_CAPACITY_V97_INSTALLATION", "native stage lacks its original completed owner"),
    ("boolean_completed_calls", "E_HIA_MODULE_V9_CAPACITY_V97_INSTALLATION", "native stage request, observations or exact original call count differs"),
    ("boolean_sequence_alias", "E_HIA_MODULE_V9_CAPACITY_V97_INSTALLATION", "current compiler graph/frontend/object/link native sequence differs"),
    ("historical_entry_offset", "E_HIA_MODULE_V9_CAPACITY_V97_INSTALLATION", "current v9 module slot descriptor differs"),
    ("v8_object_source_substitution", "E_HIA_MODULE_V9_CAPACITY_V97_INSTALLATION", "exact source checkout or owner build differs"),
    ("wrong_stage_lineage", "E_HIA_MODULE_V9_CAPACITY_V97_INSTALLATION", "original bounded native stage lineage differs"),
    ("packaged_byte_changed", "E_HIA_MODULE_V9_CAPACITY_V97_INSTALLATION", "native product or untouched output tail differs: native-cli-pack"),
)


def run(manifest, expected_sha256, output):
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,
            "run the admission controls with isolated unoptimized Python -I -B")
    require(manifest.is_absolute() and output.is_absolute(), "absolute input/output paths required")
    require(output.parent.is_dir() and output.parent.resolve(strict=True) == output.parent,
            "new control output must have an ordinary existing parent")
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    report = {"schema": REPORT_SCHEMA, "status": "PENDING",
        "manifest": str(manifest), "manifest_sha256": expected_sha256,
        "harness_sha256": policy.digest(Path(__file__).read_bytes()),
        "selector_sha256": policy.digest((ROOT / "hepta/hia_module_compiler_v9_capacity_v97_producer.py").read_bytes()),
        "positive_subjects": [], "controls": [],
        "scope": {"selector_admission_only": True, "native_artifact_executions": 0,
            "native_artifact_mappings": 0, "builder_executions": 0,
            "qualification_replayed": False, "rust_mcp_exercised": False,
            "full_cold_qualification_passed": False, "release_qualified": False,
            "default_selected": False, "original_installation_modified": False}}
    try:
        # This is the sole source of a passing subject. No fabricated build record.
        original = policy.ModuleV9CapacityV97Selection(manifest, expected_sha256)
        identity = original.identity()
        report["positive_subjects"].append({"name": "actual_builder_installation", "identity": identity})
        snapshots = {item.path: item.raw for item, _limit in original.snapshots}
        files = {name: snapshots[manifest.parent / name]
                 for name in policy.IMAGE_FILES + policy.RECORD_FILES}
        base_raw = next(item.raw for item, _limit in original.base.snapshots
                        if item.path == original.base_path)
        manifest_raw = snapshots[manifest]
        original_value = policy._decode(manifest_raw)
        original_base = policy._decode(base_raw)
        require(original_base["executable_path"] == "hia-core-json",
                "the positive must be an actual current builder installation")
        copied_path, copied_pin = publish_copy(output / "positive-copy", files, base_raw, manifest_raw)
        copied = policy.ModuleV9CapacityV97Selection(copied_path, copied_pin)
        require(policy.same_json(copied.identity(), identity), "unmodified physical copy differs")
        report["positive_subjects"].append({"name": "unmodified_physical_copy",
            "manifest": str(copied_path), "identity": copied.identity()})
        original.check()
        for name, code, message in CASES:
            altered_files, altered_base = dict(files), deepcopy(original_base)
            mutate(name, altered_files, altered_base)
            altered_manifest, altered_base_raw = rebound_manifest(original_value, altered_files, altered_base)
            changed = [key for key in files if files[key] != altered_files[key]]
            if altered_base_raw != base_raw:
                changed.append(BASE_NAME)
            require(changed, "control did not alter its original subject: " + name)
            path, pin = publish_copy(output / name, altered_files, altered_base_raw, altered_manifest)
            row = {"name": name, "manifest": str(path), "manifest_sha256": pin,
                "changed_members": sorted(changed), "outer_pins_rebound": True,
                "expected_code": code, "expected_message": message, "status": "PENDING"}
            report["controls"].append(row)
            try:
                policy.ModuleV9CapacityV97Selection(path, pin)
            except Exception as exc:
                row["observed"] = {"type": type(exc).__name__, "code": getattr(exc, "code", None),
                                   "message": str(exc)}
                if code is None:
                    matched = type(exc) is ValueError and str(exc) == message
                else:
                    matched = (type(exc) is SelfhostBuildRejected and exc.code == code
                               and str(exc) == code + ": " + message)
                require(matched, "control refused at the wrong boundary: " + name)
                row["status"] = "EXPECTED_REFUSAL"
            else:
                row["status"] = "UNEXPECTED_ACCEPTANCE"
                raise AssertionError("invalid installation admitted: " + name)
            original.check()
            copied.check()
        require(len(report["controls"]) == len(CASES)
                and all(row["status"] == "EXPECTED_REFUSAL" for row in report["controls"]),
                "incomplete admission controls")
        report["original_identity_after"] = original.identity()
        require(policy.same_json(report["original_identity_after"], identity),
                "original installation identity changed during controls")
        report["status"] = "CURRENT_V9_CAPACITY_V97_MODULE_ADMISSION_CONTROLS_PASS"
    except BaseException as exc:
        report.update(status="FAIL", error={"type": type(exc).__name__, "message": str(exc)})
        raise
    finally:
        write_new(output / "report.json", policy.canonical(report))
        print(json.dumps({"status": report["status"], "positive_subjects": len(report["positive_subjects"]),
            "controls": len(report["controls"]), "native_artifact_executions": 0}, sort_keys=True), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run(args.manifest.absolute(), args.manifest_sha256, args.output.absolute())
