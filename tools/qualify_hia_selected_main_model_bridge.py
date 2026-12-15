"""Bind two certificate-extended selected exports to the checked SSA correspondence.

This independent profile preserves the named-translation input and uses its
unchanged production exporter. It checks Python source data and three pinned
Lean inputs only. The fixed x+y specification qualifier remains a separate gate.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))
from tools import hia_selected_model_bridge as bridge
from tools import hia_selected_named_binding as binding
from tools import qualify_hia_selected_main_translation as retained

SCHEMA = "hepta.hia.selected-model-bridge.certificate-extended.v1"
PROFILE = "selected-certificate-extended-named-and-certificate-u32-translation-v1"
SELECTED = retained.SELECTED
MAX_STREAM = retained.MAX_STREAM
TIMEOUT_SECONDS = retained.TIMEOUT_SECONDS
SOURCE_FILES = retained.SOURCE_FILES + tuple(bridge.MODEL_FILES) + (
    "tools/hia_selected_model_bridge.py",
    "tools/qualify_hia_selected_main_model_bridge.py",
)
CLAIMS = {
    "lean_named_compiler_general_refinement_checked": True,
    "generic_named_and_list_ssa_semantics_equal": True,
    "accepted_certificate_implies_exact_named_compilation": True,
    "actual_raw_projection_to_actual_export_binding_checked": True,
    "actual_map_certificate_accepted_and_equal_actual_export": True,
    "two_actual_programs_bound_for_all_u32_argument_pairs": True,
    "derived_mismatched_target_rejected": True,
    "certificate_generation_complete_proved": False,
    "retained_fixed_specification_gate_replaced": False,
    "raw_json_parser_proved": False,
    "python_exporter_general_refinement_proved": False,
    "python_checker_soundness_proved": False,
    "executed_python_code_attested": False,
    "isa_elf_abi_or_loaded_image_refinement_proved": False,
    "whole_language_soundness_proved": False,
    "core_vm_or_native_execution_performed": False,
    "receipt_authorizes_execution": False,
}
LIMITS = (
    "The generic bridge identifies the two Lean source semantics and proves accepted certificate to exact compileNamed.",
    "That implication is one-way; certificate-generation completeness is not a theorem of this profile.",
    "Two actual unchanged Python exports are bound to independently projected raw Core and actual mapping rows.",
    "The complete prior named-binding input is retained and checked as a prefix of each extended input.",
    "JSON parsing, Python projection, Python export, receipt authenticity and source loading remain trust boundaries.",
    "The old fixed x+y specification qualifier and its changed-source rejection controls remain separate required gates.",
    "Only the seven exact mathematical models and the explicit source subset are observed; no whole checkout is qualified.",
    "Main source paths, normal import origins and file bytes are observed; executed Python code is not attested.",
    "Qualification requires a newly launched trusted Python -I -S -B process without declared-source bytecode caches.",
    "Lean's pinned binary, its reviewed support inventory, Python and the host remain trusted.",
    "No VM, native code, ELF, ISA, ABI, memory, FFI, concurrency or installed rebuild is qualified here.",
)

require = retained.require
pin = retained.pin
encoded = retained.encoded
exact = retained.exact
read = retained.read
read_json = retained.read_json
write_json = retained.write_json
identity = retained.identity
snapshot = retained.snapshot


def imported_sources():
    for module, relative in (
        (bridge, "tools/hia_selected_model_bridge.py"),
        (binding, "tools/hia_selected_named_binding.py"),
        (retained, "tools/qualify_hia_selected_main_translation.py"),
    ):
        require(Path(module.__file__).resolve() == ROOT / relative,
                "selected bridge imported source path differs: " + relative)
    require(retained.ROOT == ROOT and binding.MAX_INPUT == MAX_STREAM == 1 << 20
            and TIMEOUT_SECONDS == 60 and len(SOURCE_FILES) == len(set(SOURCE_FILES)) == 40,
            "selected bridge retained source domain or limit differs")


def proof_sources():
    imported_sources()
    legacy, legacy_names = retained.proof_sources()
    models = []
    for relative, (size, digest) in bridge.MODEL_FILES.items():
        raw = read(ROOT / relative)
        require(pin(raw) == {"bytes": size, "sha256": digest},
                "reviewed model bridge source differs: " + relative)
        models.append(raw.decode("utf-8"))
    return (legacy, tuple(models)), bridge.theorem_names(legacy_names, models)


def decode_mapping(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=binding.pairs,
                      parse_float=binding.forbidden_number, parse_constant=binding.forbidden_number)


def prepare_export(raw, models):
    """One actual retained export; append mathematics without modifying it."""
    legacy, extra = models
    files = retained.prepare_export(raw, legacy)
    original = files["input.lean"]
    combined, data = bridge.extend(
        original.decode("utf-8"), raw, decode_mapping(files["register-map.json"]),
        legacy, extra, files["actual-target.lean"].decode("utf-8"))
    return {**files, "retained-named-input.lean": original,
            "ssa-certificate.lean": data.encode("utf-8"),
            "input.lean": combined.encode("utf-8")}


def prepare_negative(original, models):
    """Only the target return changes; raw Core and actual map remain retained."""
    legacy, extra = models
    raw = original["raw.core.json"]
    declaration = retained.mismatched_target(original["actual-target.lean"].decode("utf-8"))
    _, projection = binding.decode_projection(raw)
    named_input = binding.certificate(*legacy, projection, declaration)
    combined, data = bridge.extend(
        named_input, raw, decode_mapping(original["register-map.json"]),
        legacy, extra, declaration)
    return {
        "derived-target.lean": declaration.encode("utf-8"),
        "retained-raw.core.json": raw,
        "retained-production-map.json": original["production-map.json"],
        "retained-production-export.lean": original["production-export.lean"],
        "retained-register-map.json": original["register-map.json"],
        "retained-complete-export-adapter.json": original["complete-export-adapter.json"],
        "retained-named-input.lean": named_input.encode("utf-8"),
        "ssa-certificate.lean": data.encode("utf-8"),
        "input.lean": combined.encode("utf-8"),
    }


def negative_dependencies(log, names, original):
    rows = re.findall(r"^'([^']+)' depends on axioms: \[([^\]]*)\]$", log, re.M)
    rows += [(name, "") for name in re.findall(
        r"^'([^']+)' does not depend on any axioms$", log, re.M)]
    require(len(rows) == len(names) == 96 and {name for name, _ in rows} == set(names)
            and set(original) == set(names), "complete negative model-bridge axiom inventory differs")
    result = {name: [item.strip() for item in values.split(",") if item.strip()]
              for name, values in rows}
    for name in names:
        if name in bridge.NEGATIVE_BINDINGS:
            require("sorryAx" in result[name]
                    and set(result[name]) <= retained.ALLOWED_AXIOMS | {"sorryAx"},
                    "target mismatch did not invalidate the exact dependent binding: " + name)
        else:
            require(result[name] == original[name]
                    and set(result[name]) <= retained.ALLOWED_AXIOMS,
                    "target mismatch changed an independent theorem: " + name)
    return result


def negative_diagnostics(source, path):
    expected = []
    for marker in bridge.NEGATIVE_RFL_MARKERS:
        require(source.count(marker) == 1, "negative acceptance theorem site differs")
        start = source.index(marker)
        position = source.index("  rfl\n", start)
        next_theorem = source.find("\ntheorem ", start + len(marker))
        require(next_theorem == -1 or position < next_theorem,
                "negative rfl site is outside its intended theorem")
        line = source[:position].count("\n") + 1
        expected.append(str(path) + ":" + str(line) + ":2: error: tactic 'rfl' failed")
    return tuple(expected)


def check_negative(folder, names, executable, original):
    folder = Path(folder)
    row = read_json(folder / "PROCESS.json")
    stdout, stderr = read(folder / "stdout"), read(folder / "stderr")
    require(exact(row.get("stdout"), pin(stdout)) and exact(row.get("stderr"), pin(stderr))
            and row.get("within_stream_bound") is True
            and len(stdout) + len(stderr) <= MAX_STREAM
            and row.get("timeout") is False and "exception" not in row
            and type(row.get("returncode")) is int and row["returncode"] == 1,
            "complete negative kernel process outcome differs")
    require(row.get("argv") == [str(executable), str(folder / "input.lean")]
            and row.get("cwd") == str(folder)
            and exact(row.get("environment"), {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8",
                  "LEAN_SYSROOT": str(executable.parent.parent)})
            and type(row.get("timeout_seconds")) is int
            and row["timeout_seconds"] == TIMEOUT_SECONDS,
            "negative kernel command or original time budget differs")
    require(type(row.get("elapsed_ns")) is str and row["elapsed_ns"].isdigit(),
            "negative kernel elapsed observation differs")
    log = (stdout + stderr).decode("utf-8")
    axioms = negative_dependencies(log, names, original)
    diagnostics = negative_diagnostics(
        read(folder / "input.lean").decode("utf-8"), folder / "input.lean")
    require(log.count("error:") == len(diagnostics) == 2
            and all(value in log for value in diagnostics),
            "target mismatch failed outside its two intended equality theorems")
    return {"process": row, "axioms": axioms}


def write_files(folder, files):
    for relative, raw in files.items():
        (folder / relative).write_bytes(raw)


def portable_profile():
    imported_sources()
    retained.portable_profile()


def qualify(lean, output_directory, *, core_path=SELECTED):
    executable = Path(lean).resolve(strict=True)
    models, names = proof_sources()
    lock = read_json(ROOT / "formal/toolchain-lock.json")
    require(identity(executable)["sha256"] == lock["lean_binary_sha256"],
            "Lean must match the pinned binary SHA-256")
    support = retained.support_paths()
    source_path = Path(core_path).resolve(strict=True)
    output = Path(output_directory).absolute()
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    report = {"schema": SCHEMA, "profile": PROFILE, "ok": False, "status": "running",
              "claims": {}, "limits": list(LIMITS), "subjects": {}, "negative": {},
              "source_subset_not_whole_checkout": True, "core_path": str(source_path),
              "lean_executable": str(executable), "theorems": list(names),
              "fixed_specification_theorem_executed_by_this_profile": False}
    error = None
    try:
        report["source_before"] = snapshot(ROOT, SOURCE_FILES)
        report["support_before"] = snapshot(executable.parent.parent, support)
        report["input_before"] = identity(source_path)
        require(not report["source_before"]["errors"] and not report["support_before"]["errors"],
                "source or proof support could not be completely observed")
        report["python_source_process"] = retained.source_process_conditions(SOURCE_FILES)
        raw = read(source_path)
        require(pin(raw) == {key: report["input_before"][key] for key in ("bytes", "sha256")},
                "raw input differs from the observed source")
        subjects = (("original", raw), ("changed_source", retained.changed_source(raw)))
        prepared = {}
        for name, submitted in subjects:
            folder = output / name
            folder.mkdir(mode=0o700)
            files = prepare_export(submitted, models)
            for relative, body in files.items():
                (folder / relative).write_bytes(body)
            prepared[name] = files
            retained.run_lean(executable, folder)
            observation = retained.check_kernel(folder, names, executable)
            report["subjects"][name] = {"files": {key: pin(value) for key, value in files.items()},
                                       **observation}
        require(prepared["original"]["actual-target.lean"] != prepared["changed_source"]["actual-target.lean"],
                "valid source variant did not change the actual production target")
        report["checker_source_observation"] = retained.checker_source_observation()
        folder = output / "intentional-target-mismatch"
        folder.mkdir(mode=0o700)
        files = prepare_negative(prepared["original"], models)
        write_files(folder, files)
        retained.run_lean(executable, folder)
        report["negative"] = {
            "derived_not_production": True,
            "files": {key: pin(value) for key, value in files.items()},
            **check_negative(folder, names, executable, report["subjects"]["original"]["axioms"])}
        portable_profile()
        require(exact(report["python_source_process"], retained.source_process_conditions(SOURCE_FILES)),
                "main source process observations changed during qualification")
    except BaseException as caught:
        error = {"type": type(caught).__name__, "message": str(caught)}
        report["error"] = error
    finally:
        report["source_after"] = snapshot(ROOT, SOURCE_FILES)
        report["support_after"] = snapshot(executable.parent.parent, support)
        try:
            report["input_after"] = identity(source_path)
        except BaseException as caught:
            report["input_after_error"] = {"type": type(caught).__name__, "message": str(caught)}
        report["source_unchanged"] = exact(report.get("source_before"), report["source_after"])
        report["support_unchanged"] = exact(report.get("support_before"), report["support_after"])
        report["input_unchanged"] = exact(report.get("input_before"), report.get("input_after"))
        report["ok"] = (error is None and set(report["subjects"]) == {"original", "changed_source"}
                        and report["negative"].get("derived_not_production") is True
                        and report["source_unchanged"] and report["support_unchanged"]
                        and report["input_unchanged"] and not report["source_after"]["errors"]
                        and not report["support_after"]["errors"])
        report["status"] = "kernel_checked_model_bridge" if report["ok"] else "rejected"
        report["claims"] = dict(CLAIMS) if report["ok"] else {key: False for key in CLAIMS}
        write_json(output / "qualification.json", report)
    return report


def validate_report(report, directory):
    """Recreate projection and actual export; read retained kernel streams.

    This is consistency checking under the recorded source and host assumptions,
    not authentication of a hostile report or permission to execute any input.
    No new Lean, VM or native process is started by this reader.
    """
    directory = Path(directory).absolute()
    models, names = proof_sources()
    require(type(report) is dict and report.get("schema") == SCHEMA and report.get("profile") == PROFILE
            and report.get("ok") is True and report.get("status") == "kernel_checked_model_bridge",
            "model bridge terminal result differs")
    require(exact(report.get("claims"), CLAIMS) and exact(report.get("limits"), list(LIMITS))
            and report.get("source_subset_not_whole_checkout") is True
            and report.get("fixed_specification_theorem_executed_by_this_profile") is False
            and exact(report.get("theorems"), list(names)), "model bridge scope differs")
    require(exact(report.get("python_source_process"), retained.source_process_conditions(SOURCE_FILES)),
            "main source process observation differs")
    executable = Path(report["lean_executable"]).resolve(strict=True)
    lock = read_json(ROOT / "formal/toolchain-lock.json")
    require(identity(executable)["sha256"] == lock["lean_binary_sha256"], "pinned Lean identity differs")
    current_source = snapshot(ROOT, SOURCE_FILES)
    current_support = snapshot(executable.parent.parent, retained.support_paths())
    require(not current_source["errors"] and not current_support["errors"]
            and exact(current_source, report.get("source_before"))
            and exact(current_source, report.get("source_after"))
            and exact(current_support, report.get("support_before"))
            and exact(current_support, report.get("support_after"))
            and all(report.get(key) is True for key in
                    ("source_unchanged", "support_unchanged", "input_unchanged")),
            "source or support observation differs")
    source_path = Path(report["core_path"]).resolve(strict=True)
    current_input = identity(source_path)
    raw = read(directory / "original/raw.core.json")
    require(exact(current_input, report.get("input_before"))
            and exact(current_input, report.get("input_after"))
            and raw == read(source_path), "retained original Core input differs")
    require(type(report.get("subjects")) is dict
            and set(report["subjects"]) == {"original", "changed_source"},
            "actual subject denominator differs")
    expected = {}
    for name, submitted in (("original", raw), ("changed_source", retained.changed_source(raw))):
        files = prepare_export(submitted, models)
        folder = directory / name
        require(all(read(folder / relative) == body for relative, body in files.items()),
                "actual source, projection, mapping, target or certificate differs: " + name)
        row = report["subjects"][name]
        observation = retained.check_kernel(folder, names, executable)
        require(exact(row, {"files": {key: pin(value) for key, value in files.items()}, **observation}),
                "retained kernel or actual subject identities differ")
        expected[name] = files
    require(expected["original"]["actual-target.lean"] != expected["changed_source"]["actual-target.lean"],
            "actual source mutation no longer changes the production target")
    require(exact(report.get("checker_source_observation"), retained.checker_source_observation()),
            "main checker source observation differs")
    files = prepare_negative(expected["original"], models)
    folder = directory / "intentional-target-mismatch"
    require(all(read(folder / relative) == body for relative, body in files.items()),
            "derived mathematical negative differs")
    negative = {
        "derived_not_production": True,
        "files": {key: pin(value) for key, value in files.items()},
        **check_negative(folder, names, executable, report["subjects"]["original"]["axioms"])}
    require(exact(report.get("negative"), negative), "negative evidence differs")
    portable_profile()
    require(exact(report.get("python_source_process"), retained.source_process_conditions(SOURCE_FILES)),
            "main source process observation changed during evidence replay")
    require(exact(snapshot(ROOT, SOURCE_FILES), current_source)
            and exact(snapshot(executable.parent.parent, retained.support_paths()), current_support)
            and exact(identity(source_path), current_input),
            "source, checker or original input changed during evidence replay")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lean", required=True)
    parser.add_argument("--output-directory", type=Path, required=True)
    parser.add_argument("--core", type=Path, default=SELECTED)
    args = parser.parse_args(argv)
    try:
        report = qualify(args.lean, args.output_directory, core_path=args.core)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        print(json.dumps({"schema": SCHEMA, "ok": False, "status": "rejected",
                          "error": {"type": type(error).__name__, "message": str(error)}}))
        return 2
    print(json.dumps({"schema": SCHEMA, "ok": report["ok"], "status": report["status"],
                      "actual_subjects": len(report["subjects"]),
                      "theorem_count_per_positive": len(report["theorems"])}))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
