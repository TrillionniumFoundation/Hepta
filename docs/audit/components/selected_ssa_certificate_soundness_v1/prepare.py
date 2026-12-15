"""Prepare exact generic SSA certificate proof inputs; never invoke a checker.

This component adds an unchecked general theorem for the existing e367 checker.
The original exporter and fixed-data renderer remain pinned input producers.
No generic Core program, arbitrary native entry, or execution approval is added.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import sys

PINS = json.loads(r'''{
  "component_base_commit": "e3675e4e1ccec0ae3f62fc48c29591ec7affe21a",
  "component_base_tree": "0b00482636876fd128f6d140b82819d03cf25c36",
  "content_base_commit": "2f338f92064e5b67f2d3b77f15ab4469ab4a67b1",
  "content_base_tree": "9c9c34ea948af14fa1ab79b5ea017403cf28fae8",
  "source_map": {
    "bytes": 937917,
    "sha256": "a9f81917260c9b961f354fd2a61ee686f039b2c127dcf6bdf6b69d71ba7c64a3",
    "git_blob": "1f2588fae7193a8cf7a04144b11416c6cbbd435a"
  },
  "legacy_component": [
    {
      "path": "docs/audit/components/selected_ssa_reflection_v1/HiaSelectedSsaReflection.lean",
      "bytes": 10082,
      "sha256": "715dc98923b712cd4c7f4c9967532aa4212859186dd2982c168b3bf47606b6b9",
      "git_blob": "e4fd1a4db19c3c261107a0d60c558a1b48383c0a"
    },
    {
      "path": "docs/audit/components/selected_ssa_reflection_v1/README.md",
      "bytes": 9513,
      "sha256": "808d8b00aa4866977f35e7029bc9dd49c4f3bef4ae08b68afe9ec2b9164e9749",
      "git_blob": "dd04e11e2b01ba838179e265ccdcf11a5cad504b"
    },
    {
      "path": "docs/audit/components/selected_ssa_reflection_v1/plan.json",
      "bytes": 666,
      "sha256": "088b3b59860d05a25478078ced8921c267f94be609640ae689d1a8e12b7b5aaf",
      "git_blob": "0f5f6d7ce0d93a56c9a9a4223f7e72f3ca2708fd"
    },
    {
      "path": "docs/audit/components/selected_ssa_reflection_v1/prepare.py",
      "bytes": 20091,
      "sha256": "4c67751cafd8f07989122c6c2c20351a66f964f49e9645ddf6329bb09b5599ab",
      "git_blob": "2d6d38e34f4305e09f31649968e34adb339459f4"
    }
  ],
  "legacy_preparer": "docs/audit/components/selected_ssa_reflection_v1/prepare.py",
  "legacy_fragment": "docs/audit/components/selected_ssa_reflection_v1/HiaSelectedSsaReflection.lean",
  "fragment": {
    "bytes": 18366,
    "sha256": "12a28d9e33997b38c0b5c61693645ca792c14791cb767e7b5a5eea008c32f988",
    "git_blob": "b5fadb6c34cca2a37515c5195b3c6eea413420ac"
  },
  "original_positive_theorems": [
    "HiaSelectedCore.run_append",
    "HiaSelectedCore.read_defined",
    "HiaSelectedCore.evaluate_total",
    "HiaSelectedCore.executeOne_total",
    "HiaSelectedCore.run_total",
    "HiaSelectedCore.execute_total",
    "HiaSelectedCore.read_append_existing",
    "HiaSelectedCore.dead_literal_preserves",
    "HiaSelectedSsaReflection.selected_certificate_checked",
    "HiaSelectedSsaReflection.selected_register_well_formed",
    "HiaSelectedSsaReflection.selected_register_correct",
    "HiaSelectedSsaReflection.selected_ssa_correct",
    "HiaSelectedSsaReflection.selected_semantics_agree",
    "HiaSelectedSsaReflection.selected_reflection",
    "HiaSelectedSsaReflection.selected_register_total",
    "HiaSelectedSsaReflection.wrong_operand_order_rejected",
    "HiaSelectedSsaReflection.wrong_output_slot_rejected",
    "HiaSelectedSsaReflection.wrong_return_register_rejected",
    "HiaSelectedSsaReflection.wrong_literal_rejected",
    "HiaSelectedSsaReflection.wrong_output_slot_program_unchanged",
    "HiaSelectedSsaReflection.wrong_output_slot_still_meets_specification",
    "HiaSelectedSsaReflection.wrong_return_register_still_meets_specification"
  ],
  "new_theorems": [
    "HiaSsaCertificateSoundness.aligned_length",
    "HiaSsaCertificateSoundness.aligned_append",
    "HiaSsaCertificateSoundness.position_bound",
    "HiaSsaCertificateSoundness.aligned_read",
    "HiaSsaCertificateSoundness.aligned_missing",
    "HiaSsaCertificateSoundness.bind_arguments_aligned",
    "HiaSsaCertificateSoundness.checked_operation_valid",
    "HiaSsaCertificateSoundness.checked_operation_agrees",
    "HiaSsaCertificateSoundness.check_rows_cons_facts",
    "HiaSsaCertificateSoundness.check_certificate_facts",
    "HiaSsaCertificateSoundness.checked_rows_valid",
    "HiaSsaCertificateSoundness.checked_rows_simulate",
    "HiaSsaCertificateSoundness.checked_certificate_well_formed",
    "HiaSsaCertificateSoundness.checked_certificate_semantics",
    "HiaSsaCertificateSoundness.checked_certificate_total",
    "HiaSsaCertificateSoundness.checked_certificate_soundness",
    "HiaSsaCertificateSoundness.selected_reflection_from_generic",
    "HiaSsaCertificateSoundness.selected_specification_from_generic"
  ],
  "allowed_axioms": [
    "propext",
    "Quot.sound",
    "Classical.choice"
  ]
}''')

MAX_INPUT_BYTES = 1 << 20
MAX_OUTPUT_BYTES = 1 << 20
FRAGMENT = "HiaSsaCertificateSoundness.lean"
NAMESPACE = "HiaSsaCertificateSoundness"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode("ascii")
                                    + b"\0" + raw).hexdigest()}


def wire(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True,
                      allow_nan=False, indent=2).encode("ascii") + b"\n"


def identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def read_regular(path, cap):
    require(path.is_absolute() and path.resolve(strict=True) == path,
            "input path must be canonical")
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW
                         | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and not before.st_mode & 0o022 and 0 <= before.st_size <= cap,
                "input file conditions differ")
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            raw = stream.read(cap + 1)
        require(len(raw) == before.st_size
                and identity(os.fstat(descriptor)) == identity(before)
                and identity(path.stat(follow_symlinks=False)) == identity(before),
                "input changed during read")
        return raw
    finally:
        os.close(descriptor)


def read_pinned(path, expected):
    raw = read_regular(path, MAX_INPUT_BYTES)
    require(pin(raw) == expected, "fixed input bytes differ")
    return raw


def write_new(path, raw):
    require(len(raw) <= MAX_OUTPUT_BYTES, "prepared file byte bound")
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                         | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def component_snapshot(root):
    result = {}
    for row in PINS["legacy_component"]:
        expected = {key: row[key] for key in ("bytes", "sha256", "git_blob")}
        result[row["path"]] = read_pinned(root / row["path"], expected)
    return result


def checked_legacy_module(root, sources):
    path = root / PINS["legacy_preparer"]
    require(pin(sources[PINS["legacy_preparer"]]) ==
            {key: next(row for row in PINS["legacy_component"]
                       if row["path"] == PINS["legacy_preparer"])[key]
             for key in ("bytes", "sha256", "git_blob")},
            "legacy preparer bytes differ")
    spec = importlib.util.spec_from_file_location(
        "hia_selected_ssa_reflection_fixed_input_preparer", path)
    require(spec is not None and spec.loader is not None,
            "legacy preparer loader unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    require(Path(module.__file__).resolve(strict=True) == path
            and component_snapshot(root) == sources,
            "legacy preparer identity changed")
    require(module.PINS["base_commit"] == PINS["content_base_commit"]
            and module.PINS["base_tree"] == PINS["content_base_tree"]
            and wire(module.PINS["source_map"]) == wire(PINS["source_map"])
            and wire(module.PINS["positive_theorems"]) ==
                wire(PINS["original_positive_theorems"]),
            "legacy preparation interface changed")
    return module


def check_generic_fragment(raw):
    require(pin(raw) == PINS["fragment"], "generic fragment bytes differ")
    text = raw.decode("utf-8", errors="strict")
    require(re.search(r"\b(?:sorry|admit|axiom|native_decide|unsafe|opaque|constant|"
                      r"initialize|builtin_initialize|run_elab|run_cmd|run_tac|run_meta|"
                      r"elab|macro|syntax|set_option|partial|import)\b|#|@\[\s*",
                      text) is None,
            "unreviewed generic proof declaration")
    require(re.findall(r"(?m)^namespace (\w+)$", text) == [NAMESPACE]
            and re.findall(r"(?m)^end (\w+)$", text) == [NAMESPACE],
            "generic fragment namespace differs")
    names = [NAMESPACE + "." + name for name in
             re.findall(r"(?m)^theorem (\w+)", text)]
    require(names == PINS["new_theorems"], "generic theorem inventory differs")
    return text


def compose_inputs(legacy, sources, old_fragment, generic, core, mapping):
    old_files, old_controls = legacy.input_files(sources, old_fragment, core, mapping)
    old_names = PINS["original_positive_theorems"]
    all_names = old_names + PINS["new_theorems"]
    require(len(old_names) == 22 and len(all_names) == 40
            and len(set(all_names)) == 40, "closed theorem inventory differs")
    old_prints = "".join("#print axioms " + name + "\n" for name in old_names).encode()
    all_prints = "".join("#print axioms " + name + "\n" for name in all_names).encode()
    old_positive = old_files["positive.lean"]
    require(old_positive.endswith(old_prints), "legacy dependency trailer differs")
    prefix = old_positive[:-len(old_prints)]
    combined = prefix + b"\n" + generic.encode("utf-8") + b"\n"
    result = {"positive.lean": combined + all_prints}
    controls = []
    expected_names = {"positive.lean"}
    for control in old_controls:
        name = control["file"]
        expected_names.add(name)
        target = control["intended_rejected_theorem"]
        old_trailer = old_prints + ("#print axioms " + target + "\n").encode()
        original = old_files[name]
        require(original.startswith(prefix) and original.endswith(old_trailer),
                "legacy negative composition differs")
        assertion = original[len(prefix):-len(old_trailer)]
        require(assertion.count(b"\n  decide\n") == 1,
                "negative assertion error site differs")
        result[name] = combined + assertion + all_prints + (
            "#print axioms " + target + "\n").encode()
        error_offset = (combined + assertion).index(b"\n  decide\n", len(combined)) + 1
        error_line = (combined + assertion)[:error_offset].count(b"\n") + 1
        controls.append({
            "file": name, "intended_rejected_theorem": target,
            "expected_returncode": 1, "expected_error_line": error_line,
            "expected_error_column": 2, "positive_dependency_rows": 40,
            "negative_dependency_rows": 41,
            "unchanged_dependency_rows_must_equal_positive": True,
            "actual_returncode": None,
            "legacy_assertion": pin(assertion),
        })
    require(set(old_files) == expected_names and len(controls) == 4,
            "legacy negative input inventory differs")
    require(sum(map(len, result.values())) <= MAX_OUTPUT_BYTES,
            "combined proof input byte bound")
    composition = {
        "old_input_prefix": pin(prefix),
        "old_positive_input": pin(old_positive),
        "generic_fragment": PINS["fragment"],
        "positive_theorems": all_names,
        "negative_controls": controls,
        "original_evaluators_and_checker_modified": False,
        "original_fixed_data_modified": False,
        "old_22_dependency_targets_retained": True,
    }
    return result, composition


def expected_plan():
    return {
        "schema": "hia.audit.selected-ssa-certificate-soundness-preparation.v1",
        "enabled": True,
        "component_base_commit": PINS["component_base_commit"],
        "component_base_tree": PINS["component_base_tree"],
        "content_base_commit": PINS["content_base_commit"],
        "content_base_tree": PINS["content_base_tree"],
        "source_map": PINS["source_map"],
        "legacy_component": PINS["legacy_component"],
        "fragment": PINS["fragment"],
        "positive_dependency_rows": 40,
        "negative_cases": 4,
        "negative_dependency_rows_each": 41,
        "allowed_axioms": PINS["allowed_axioms"],
        "kernel_execution": False,
        "native_execution": False,
        "product_qualification": False,
    }


def prepare(root, map_path, output, plan_path, approved_plan_sha256):
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode,
            "use an isolated bytecode-free Python process")
    root = root.resolve(strict=True)
    component = Path(__file__).resolve(strict=True).parent
    plan_raw = read_regular(plan_path, 16 << 10)
    require(hashlib.sha256(plan_raw).hexdigest() == approved_plan_sha256,
            "externally reviewed plan hash differs")
    require(wire(json.loads(plan_raw)) == wire(expected_plan()),
            "closed preparation plan differs")
    map_raw = read_pinned(map_path, PINS["source_map"])
    inventory = json.loads(map_raw)
    require(inventory["file_count"] == 3394 and len(inventory["files"]) == 3394,
            "original content-base map count differs")
    rows = {row["path"]: row for row in inventory["files"]}
    require(len(rows) == 3394, "original content-base map paths not unique")
    old_component = component_snapshot(root)
    generic_raw = read_pinned(component / FRAGMENT, PINS["fragment"])
    generic = check_generic_fragment(generic_raw)
    require(not any(name == "hepta" or name.startswith("hepta.")
                    or name == "tools" or name.startswith("tools.") for name in sys.modules),
            "fresh product import namespace required")
    legacy = checked_legacy_module(root, old_component)
    for row in legacy.PINS["required_source_rows"]:
        require(all(rows[row["path"]][key] == row[key] for key in row),
                "required content-base map row differs")
    sources = legacy.source_snapshot(root)
    sys.path.insert(0, str(root))
    formal = importlib.import_module("tools.qualify_hia_selected_formal")
    require(Path(formal.__file__).resolve(strict=True)
            == root / "tools/qualify_hia_selected_formal.py",
            "selected exporter import path differs")
    checked, register_export, mapping = formal.export_program(sources[legacy.SELECTED])
    files, composition = compose_inputs(
        legacy, sources, old_component[PINS["legacy_fragment"]].decode("utf-8"),
        generic, checked.as_dict(), mapping)
    files["source.core.hepta"] = sources[legacy.SELECTED]
    files["canonical.core.hepta"] = checked.canonical_bytes
    files["original-register-export.lean"] = register_export.encode("utf-8")
    files["instruction-map.json"] = wire(mapping)
    files["composition.json"] = wire(composition)
    require(sum(map(len, files.values())) <= MAX_OUTPUT_BYTES,
            "complete prepared input byte bound")
    require(legacy.source_snapshot(root) == sources
            and component_snapshot(root) == old_component
            and read_pinned(component / FRAGMENT, PINS["fragment"]) == generic_raw,
            "source changed during input preparation")
    require(output.is_absolute() and output.parent.resolve(strict=True) == output.parent
            and not os.path.lexists(output), "new canonical output directory required")
    output.mkdir(mode=0o700)
    for name, raw in files.items():
        write_new(output / name, raw)
    receipt = {
        "schema": "hia.audit.selected-ssa-certificate-soundness-prepared-inputs.v1",
        "status": "PREPARED_NOT_KERNEL_CHECKED",
        "component_base_reference": {
            "commit": PINS["component_base_commit"], "tree": PINS["component_base_tree"]},
        "content_base_reference": {
            "commit": PINS["content_base_commit"], "tree": PINS["content_base_tree"],
            "source_map": PINS["source_map"]},
        "source_identity_scope": "Exact15 content sources,4 legacy component files and new fragment; not an observed full checkout or Git HEAD",
        "source_files": {name: pin(raw) for name, raw in sources.items()},
        "legacy_component_files": {name: pin(raw) for name, raw in old_component.items()},
        "fragment": PINS["fragment"], "plan": pin(plan_raw),
        "actual_core_sha256": checked.sha256,
        "files": {name: pin(raw) for name, raw in files.items()},
        **composition,
        "actual_kernel": None, "kernel_returncode": None, "kernel_checked": False,
        "generic_certificate_soundness_kernel_checked": False,
        "python_exporter_refinement_proved": False,
        "python_verifier_soundness_proved": False,
        "llvm_or_native_refinement_proved": False,
        "whole_language_soundness_proved": False,
        "existing_formal_qualification_counts_changed": False,
    }
    require(legacy.source_snapshot(root) == sources
            and component_snapshot(root) == old_component
            and read_pinned(component / FRAGMENT, PINS["fragment"]) == generic_raw,
            "source changed while writing prepared files")
    receipt_raw = wire(receipt)
    require(sum(map(len, files.values())) + len(receipt_raw) <= MAX_OUTPUT_BYTES,
            "complete prepared output and receipt byte bound")
    write_new(output / "prepared-inputs.json", receipt_raw)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--source-map", required=True, type=Path)
    parser.add_argument("--output-directory", required=True, type=Path)
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--approved-plan-sha256", required=True)
    args = parser.parse_args()
    try:
        receipt = prepare(args.source_root, args.source_map, args.output_directory,
                          args.plan, args.approved_plan_sha256)
    except Exception as error:
        print(json.dumps({"status": "PREPARATION_REJECTED",
                          "error_type": type(error).__name__, "kernel_checked": False}))
        return 1
    print(json.dumps({"status": receipt["status"], "kernel_checked": False,
                      "positive_dependency_rows": len(receipt["positive_theorems"]),
                      "negative_controls": len(receipt["negative_controls"])}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
