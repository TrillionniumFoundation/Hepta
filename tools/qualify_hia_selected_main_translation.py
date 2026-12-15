"""Check certificate-extended Core exports with the proved Lean SSA compiler.

This profile is independent of the retained x+y specification gate. It runs
Python source projection and the pinned Lean kernel only: no Core interpreter,
native backend, VM, supplied image or loaded-image gate is invoked. JSON
parsing and the production Python exporter are measured trust boundaries.
Declared source paths and bytes are observed; executed Python code is not
attested. The separate historical loaded-source recorder is not used here.
"""
from __future__ import annotations

import argparse
import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))
from tools import hia_selected_named_binding as binding
from tools import hia_selected_complete_export as complete

SCHEMA = "hepta.hia.selected-named-translation.certificate-extended.v1"
PROFILE = "selected-certificate-extended-named-u32-translation-v1"
SELECTED = ROOT / "formal/selected_u32_bias.core.hepta"
MAX_STREAM = 1 << 20
TIMEOUT_SECONDS = 60
ALLOWED_AXIOMS = frozenset({"propext", "Quot.sound", "Classical.choice"})
PROOF_FILES = {
    "formal/HiaSelectedCore.lean": (1968, "6e3ead9a3b3dc54a9a0aaa1748b4efc3274bbe8a24387fdc5702cb2ef7059b4d"),
    "formal/HiaRegisterSafety.lean": (4951, "40f10041a8031f5f459d30229d42528b2f990d88c0035b5c6d31d76608f7b10a"),
    "formal/selected/HiaNamedSelectedCore.lean": (17300, "7282295010f5d62a22a474c5c055998b3a80ceec091f1441309c51ca2a2039fc"),
    "formal/toolchain-lock.json": (517, "af6824b79535fcf144ff823444649ef218b8af84a211cb2e9fa3082629003036"),
    "formal/proof-dependencies.txt": (22994, "77616e1c541092ffc3f6c32b02cf37746bef0466732c381e99e28de1b23310fa"),
}
SOURCE_FILES = (
    "formal/HiaRegisterSafety.lean",
    "formal/HiaSelectedCore.lean",
    "formal/proof-dependencies.txt",
    "formal/selected/HiaNamedSelectedCore.lean",
    "formal/selected_u32_bias.core.hepta",
    "formal/toolchain-lock.json",
    "hepta/__init__.py",
    "hepta/hia_bounded_memory.py",
    "hepta/hia_capability_flow.py",
    "hepta/hia_capability_renaming_native.py",
    "hepta/hia_core_admission_native.py",
    "hepta/hia_function_shape_native.py",
    "hepta/hia_instruction_policy_native.py",
    "hepta/hia_json_canonical_native.py",
    "hepta/hia_json_decode.py",
    "hepta/hia_json_decode_native.py",
    "hepta/hia_json_preflight.py",
    "hepta/hia_json_preflight_native.py",
    "hepta/hia_native_helpers.py",
    "hepta/hia_opcodes.py",
    "hepta/hia_program.py",
    "hepta/hia_program_runtime.py",
    "hepta/hia_program_shape_native.py",
    "hepta/hia_schema.py",
    "hepta/hia_sha256_native.py",
    "pyproject.toml",
    "tools/evidence_checks.py",
    "tools/hia_selected_named_binding.py",
    "tools/qualify_hia_selected_formal.py",
    "tools/qualify_hia_selected_main_translation.py",
) + complete.SOURCE_FILES
CHECKER_FILES = (
    "hia_program.py", "hia_capability_flow.py", "hia_json_preflight.py",
    "hia_json_decode.py", "hia_json_canonical_native.py", "hia_sha256_native.py",
    "hia_opcodes.py", "hia_schema.py",
    "hia_core_admission_native.py", "hia_function_shape_native.py",
    "hia_instruction_policy_native.py", "hia_program_shape_native.py",
    "hia_native_helpers.py",
)
CLAIMS = {
    "lean_named_compiler_general_refinement_checked": True,
    "actual_raw_projection_to_actual_export_binding_checked": True,
    "two_actual_programs_bound_for_all_u32_argument_pairs": True,
    "derived_mismatched_target_rejected": True,
    "retained_fixed_specification_gate_replaced": False,
    "raw_json_parser_proved": False,
    "python_exporter_general_refinement_proved": False,
    "python_checker_soundness_proved": False,
    "executed_python_code_attested": False,
    "ssa_certificate_model_equivalence_proved": False,
    "isa_elf_abi_or_loaded_image_refinement_proved": False,
    "whole_language_soundness_proved": False,
    "core_vm_or_native_execution_performed": False,
    "receipt_authorizes_execution": False,
}
LIMITS = (
    "The general theorem quantifies over the Lean named AST accepted by compileNamed.",
    "The two per-input certificates bind independently projected raw JSON to the actual unchanged Python export.",
    "Parsing, projection, Python source behavior and receipt authenticity are not kernel-proved.",
    "The fixed x+y qualifier and its two changed-source rejection controls remain a separate required gate.",
    "The external certificate-checker model is not identified with this compiler's functional environment.",
    "Main source paths, import origins and present file bytes are observed; executed Python code is not attested.",
    "Qualification requires a newly launched isolated Python -I -S -B process with no declared-source bytecode caches.",
    "These process observations do not authenticate a hostile interpreter, import hook or prior process history.",
    "Lean's pinned binary, reviewed support libraries, Python and the host remain trusted.",
    "No VM, native code, ELF, ISA, ABI, memory, FFI, concurrency or installed rebuild is qualified here.",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")


def exact(left, right):
    return json.dumps(left, sort_keys=True, separators=(",", ":"), allow_nan=False) == json.dumps(
        right, sort_keys=True, separators=(",", ":"), allow_nan=False)


def read(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(binding.MAX_INPUT + 1)
    require(len(raw) <= binding.MAX_INPUT, "bounded data file exceeds one MiB: " + str(path))
    return raw


def read_json(path):
    return json.loads(read(path).decode("utf-8"), object_pairs_hook=binding.pairs,
                      parse_float=binding.forbidden_number, parse_constant=binding.forbidden_number)


def write_json(path, value):
    Path(path).write_bytes(encoded(value))


def identity(path):
    path = Path(path)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
            "source or support must be a regular single-link file: " + str(path))
    digest, size = sha256(), 0
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(65536), b""):
            digest.update(block)
            size += len(block)
    keys = ("st_dev", "st_ino", "st_mode", "st_size", "st_mtime_ns", "st_ctime_ns",
            "st_uid", "st_gid", "st_nlink")
    stamp = {key: str(getattr(before, key)) for key in keys}
    require(stamp == {key: str(getattr(path.lstat(), key)) for key in keys}
            and size == before.st_size, "file changed during identity read: " + str(path))
    return {"bytes": size, "sha256": digest.hexdigest(), "physical": stamp}


def snapshot(root, paths):
    files, errors = {}, []
    for relative in paths:
        try:
            files[relative] = identity(Path(root) / relative)
        except BaseException as error:
            errors.append({"path": relative, "type": type(error).__name__, "message": str(error)})
    return {"files": files, "errors": errors}


def support_paths():
    paths = ["bin/lean", "lib/lean/libInit_shared.so",
             "lib/lean/libleanshared.so", "lib/lean/libleanshared_1.so"]
    paths += ["lib/lean/" + value for value in
              (ROOT / "formal/proof-dependencies.txt").read_text().splitlines()
              if value and not value.startswith("#")]
    require(len(paths) == len(set(paths)) == 781, "reviewed support inventory differs")
    require(all(not Path(value).is_absolute() and ".." not in Path(value).parts
                for value in paths), "reviewed support path differs")
    return tuple(sorted(paths))


def proof_sources():
    texts = []
    for relative, (size, digest) in PROOF_FILES.items():
        raw = read(ROOT / relative)
        require(pin(raw) == {"bytes": size, "sha256": digest},
                "reviewed named-translation proof source differs: " + relative)
        if relative.endswith(".lean"):
            texts.append(raw.decode("utf-8"))
    require(len(texts) == 3, "named-translation model inventory differs")
    names = binding.theorem_names(*texts)
    require(len(names) == len(set(names)) == 28, "named-translation theorem inventory differs")
    return tuple(texts), tuple(names)


def portable_profile():
    selected = {key: value for key, value in os.environ.items()
                if key.startswith(("HEPTA_", "HIA_"))}
    require(not selected, "main translation requires the unselected portable source profile")
    from hepta import hia_native_helpers as helpers
    require(Path(helpers.__file__).resolve() == ROOT / "hepta/hia_native_helpers.py",
            "main helper source path differs")
    require(not helpers.native_helpers_scope_active()
            and helpers._SCOPE_OWNER is None and helpers._CORE_ARM64_BINDING is None
            and helpers.current_core_json_intake() is None,
            "a native helper owner is outside this proof profile")


def source_process_conditions(paths=SOURCE_FILES):
    """Observe a normal isolated source-only launch; do not attest code objects.

    The caller must start a new trusted Python process. These flags and current
    cache observations do not prove the absence of prior interpreter activity.
    No custom loader, import hook or historical runtime module is installed.
    """
    flags = {"isolated": sys.flags.isolated, "no_site": sys.flags.no_site,
             "ignore_environment": sys.flags.ignore_environment,
             "dont_write_bytecode": sys.dont_write_bytecode,
             "pycache_prefix": sys.pycache_prefix}
    require(flags == {"isolated": 1, "no_site": 1, "ignore_environment": 1,
                      "dont_write_bytecode": True, "pycache_prefix": None},
            "main mathematical profile requires a new Python -I -S -B process")
    python_paths = tuple(sorted(relative for relative in paths if relative.endswith(".py")))
    require(len(python_paths) == len(set(python_paths)),
            "main source process inventory contains duplicates")
    caches = []
    for relative in python_paths:
        path = ROOT / relative
        adjacent = path.with_suffix(".pyc")
        if os.path.lexists(adjacent):
            caches.append(str(adjacent))
        cache = path.parent / "__pycache__"
        if cache.exists():
            caches.extend(str(value) for value in cache.glob(path.stem + ".*.pyc"))
    require(not caches, "declared main source bytecode cache is present")
    return {"schema": "hepta.hia.selected-main-source-process.v1", "flags": flags,
            "python_paths": list(python_paths), "bytecode_caches": [],
            "source_file_observation_only": True, "executed_python_code_attested": False}


def prepare_export(raw, models):
    document, projection = binding.decode_projection(raw)
    portable_profile()
    require(Path(complete.__file__).resolve() == ROOT / "tools/hia_selected_complete_export.py",
            "complete-export adapter source path differs")
    complete.imported_sources(ROOT)
    from tools import qualify_hia_selected_formal as exporter
    require(Path(exporter.__file__).resolve() == ROOT / "tools/qualify_hia_selected_formal.py",
            "production exporter source path differs")
    checked, generated, mapping = exporter.export_program(raw)
    require(checked.structured_bytes is None, "selected export must remain standalone Core")
    canonical = checked.canonical_bytes
    canonical_document, canonical_projection = binding.decode_projection(canonical)
    require(exact(document, canonical_document) and exact(document, checked.as_dict())
            and exact(projection, canonical_projection), "production and raw source projection differ")
    declaration, target, register_mapping, adapter = complete.adapt(
        ROOT, raw, generated, mapping, models[0])
    certificate = binding.certificate(*models, projection, declaration)
    portable_profile()
    return {
        "raw.core.json": raw, "canonical.core.json": canonical,
        "checked-document.json": encoded(checked.as_dict()),
        "production-export.lean": generated.encode("utf-8"),
        "production-map.json": encoded(mapping),
        "register-map.json": encoded(register_mapping),
        "complete-export-adapter.json": encoded(adapter),
        "named-source.json": encoded(projection), "actual-target.json": encoded(target),
        "actual-target.lean": declaration.encode("utf-8"),
        "input.lean": certificate.encode("utf-8"),
    }


def changed_source(raw):
    document, _ = binding.decode_projection(raw)
    changed = copy.deepcopy(document)
    operation = changed["functions"][0]["blocks"][0]["ops"][0]
    if operation["op"] == "const":
        operation["attrs"]["value"] = (operation["attrs"]["value"] + 1) % (2**32)
    else:
        operation["op"] = ("int.sub.wrap" if operation["op"] == "int.add.wrap" else "int.add.wrap")
    result = encoded(changed)
    require(result != raw, "positive source variant did not change the submitted bytes")
    return result


def mismatched_target(declaration):
    target = binding.decode_target_declaration(declaration)
    old = "  result := " + str(target["result"]) + "\n"
    replacement = 1 if target["result"] == 0 else 0
    require(declaration.count(old) == 1, "target return site differs")
    return declaration.replace(old, "  result := " + str(replacement) + "\n", 1)


def dependencies(log, names, *, original=None):
    rows = re.findall(r"^'([^']+)' depends on axioms: \[([^\]]*)\]$", log, re.M)
    rows += [(name, "") for name in re.findall(
        r"^'([^']+)' does not depend on any axioms$", log, re.M)]
    require(len(rows) == len(names) and {name for name, _ in rows} == set(names),
            "complete kernel axiom inventory differs")
    result = {name: [item.strip() for item in values.split(",") if item.strip()]
              for name, values in rows}
    require(all(set(values) <= ALLOWED_AXIOMS | ({"sorryAx"} if original is not None else set())
                for values in result.values()), "unreviewed kernel dependency")
    if original is None:
        require("error:" not in log and "sorryAx" not in log, "positive kernel input failed")
    else:
        require(set(original) == set(names), "positive dependency reference differs")
        require(all(result[name] == original[name] for name in names[:-2]),
                "mismatched target changed an original model dependency")
        require(all("sorryAx" in result[name] for name in names[-2:]),
                "mismatched target did not invalidate only the two binding theorems")
    return result


def run_lean(executable, folder):
    folder = Path(folder)
    argv = [str(executable), str(folder / "input.lean")]
    environment = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8",
                   "LEAN_SYSROOT": str(executable.parent.parent)}
    result = {"argv": argv, "cwd": str(folder), "environment": environment,
              "timeout_seconds": TIMEOUT_SECONDS, "returncode": None, "timeout": False}
    stdout, stderr = b"", b""
    start = time.monotonic_ns()
    try:
        completed = subprocess.run(argv, cwd=folder, env=environment,
                                   capture_output=True, timeout=TIMEOUT_SECONDS)
        result["returncode"] = completed.returncode
        stdout, stderr = completed.stdout, completed.stderr
    except subprocess.TimeoutExpired as error:
        result["timeout"] = True
        stdout, stderr = error.stdout or b"", error.stderr or b""
        result["exception"] = {"type": type(error).__name__, "message": str(error)}
    except BaseException as error:
        result["exception"] = {"type": type(error).__name__, "message": str(error)}
    finally:
        result["elapsed_ns"] = str(time.monotonic_ns() - start)
        (folder / "stdout").write_bytes(stdout)
        (folder / "stderr").write_bytes(stderr)
        result["stdout"], result["stderr"] = pin(stdout), pin(stderr)
        result["within_stream_bound"] = len(stdout) + len(stderr) <= MAX_STREAM
        write_json(folder / "PROCESS.json", result)
    return result


def check_kernel(folder, names, executable, *, original=None):
    folder = Path(folder)
    row = read_json(folder / "PROCESS.json")
    stdout, stderr = read(folder / "stdout"), read(folder / "stderr")
    require(exact(row.get("stdout"), pin(stdout)) and exact(row.get("stderr"), pin(stderr))
            and row.get("within_stream_bound") is True
            and len(stdout) + len(stderr) <= MAX_STREAM
            and row.get("timeout") is False and "exception" not in row
            and type(row.get("returncode")) is int
            and row["returncode"] == (0 if original is None else 1),
            "complete kernel process outcome differs")
    require(row.get("argv") == [str(executable), str(folder / "input.lean")]
            and row.get("cwd") == str(folder)
            and exact(row.get("environment"), {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8",
                  "LEAN_SYSROOT": str(executable.parent.parent)})
            and type(row.get("timeout_seconds")) is int
            and row["timeout_seconds"] == TIMEOUT_SECONDS,
            "kernel command or original time budget differs")
    require(type(row.get("elapsed_ns")) is str and row["elapsed_ns"].isdigit(),
            "kernel elapsed observation differs")
    log = (stdout + stderr).decode("utf-8")
    axioms = dependencies(log, names, original=original)
    if original is not None:
        source = read(folder / "input.lean").decode("utf-8")
        start = source.index("theorem bound_export_accepted :")
        position = source.index("  rfl\n", start)
        line = source[:position].count("\n") + 1
        diagnostic = str(folder / "input.lean") + ":" + str(line) + ":2: error: tactic 'rfl' failed"
        require(log.count("error:") == 1 and diagnostic in log,
                "target mismatch failed outside the intended acceptance theorem")
    return {"process": row, "axioms": axioms}


def checker_source_observation():
    """Record present imported-module origins and source bytes, not code attestation."""
    import importlib
    from importlib.machinery import SourceFileLoader

    portable_profile()
    files = {}
    for filename in CHECKER_FILES:
        name = "hepta." + filename[:-3]
        module = importlib.import_module(name)
        expected = ROOT / "hepta" / filename
        spec = module.__spec__
        require(Path(module.__file__).resolve() == expected
                and spec is not None and spec.name == name
                and spec.origin == str(expected)
                and isinstance(spec.loader, SourceFileLoader),
                "main checker module import origin differs: " + name)
        files[filename] = identity(expected)
    portable_profile()
    return {"schema": "hepta.hia.selected-main-checker-sources.v1",
            "observation": "normal_import_origins_and_present_source_file_bytes",
            "executed_python_code_attested": False, "files": files}


def qualify(lean, output_directory, *, core_path=SELECTED):
    executable = Path(lean).resolve(strict=True)
    models, names = proof_sources()
    lock = read_json(ROOT / "formal/toolchain-lock.json")
    require(identity(executable)["sha256"] == lock["lean_binary_sha256"],
            "Lean must match the pinned binary SHA-256")
    support = support_paths()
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
        report["python_source_process"] = source_process_conditions()
        raw = read(source_path)
        require(pin(raw) == {key: report["input_before"][key] for key in ("bytes", "sha256")},
                "raw input differs from the observed source")
        subjects = (("original", raw), ("changed_source", changed_source(raw)))
        prepared = {}
        for name, submitted in subjects:
            folder = output / name
            folder.mkdir(mode=0o700)
            files = prepare_export(submitted, models)
            for relative, body in files.items():
                (folder / relative).write_bytes(body)
            prepared[name] = files
            run_lean(executable, folder)
            observation = check_kernel(folder, names, executable)
            report["subjects"][name] = {"files": {key: pin(value) for key, value in files.items()},
                                       **observation}
        require(prepared["original"]["actual-target.lean"] != prepared["changed_source"]["actual-target.lean"],
                "valid source variant did not change the actual production target")
        report["checker_source_observation"] = checker_source_observation()
        folder = output / "intentional-target-mismatch"
        folder.mkdir(mode=0o700)
        original = prepared["original"]
        declaration = mismatched_target(original["actual-target.lean"].decode("utf-8"))
        _, projection = binding.decode_projection(raw)
        text = binding.certificate(*models, projection, declaration)
        (folder / "derived-target.lean").write_text(declaration, encoding="utf-8")
        (folder / "input.lean").write_text(text, encoding="utf-8")
        run_lean(executable, folder)
        report["negative"] = {
            "derived_not_production": True,
            "target": pin(declaration.encode("utf-8")), "certificate": pin(text.encode("utf-8")),
            **check_kernel(folder, names, executable,
                           original=report["subjects"]["original"]["axioms"])}
        portable_profile()
        require(exact(report["python_source_process"], source_process_conditions()),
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
        report["status"] = "kernel_checked_translation" if report["ok"] else "rejected"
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
            and report.get("ok") is True and report.get("status") == "kernel_checked_translation",
            "named translation terminal result differs")
    require(exact(report.get("claims"), CLAIMS) and exact(report.get("limits"), list(LIMITS))
            and report.get("source_subset_not_whole_checkout") is True
            and report.get("fixed_specification_theorem_executed_by_this_profile") is False
            and exact(report.get("theorems"), list(names)), "named translation scope differs")
    require(exact(report.get("python_source_process"), source_process_conditions()),
            "main source process observation differs")
    executable = Path(report["lean_executable"]).resolve(strict=True)
    lock = read_json(ROOT / "formal/toolchain-lock.json")
    require(identity(executable)["sha256"] == lock["lean_binary_sha256"], "pinned Lean identity differs")
    current_source = snapshot(ROOT, SOURCE_FILES)
    current_support = snapshot(executable.parent.parent, support_paths())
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
    for name, submitted in (("original", raw), ("changed_source", changed_source(raw))):
        files = prepare_export(submitted, models)
        folder = directory / name
        require(all(read(folder / relative) == body for relative, body in files.items()),
                "actual source, projection, mapping, target or certificate differs: " + name)
        row = report["subjects"][name]
        observation = check_kernel(folder, names, executable)
        require(exact(row, {"files": {key: pin(value) for key, value in files.items()}, **observation}),
                "retained kernel or actual subject identities differ")
        expected[name] = files
    require(expected["original"]["actual-target.lean"] != expected["changed_source"]["actual-target.lean"],
            "actual source mutation no longer changes the production target")
    require(exact(report.get("checker_source_observation"), checker_source_observation()),
            "main checker source observation differs")
    declaration = mismatched_target(expected["original"]["actual-target.lean"].decode("utf-8"))
    _, projection = binding.decode_projection(raw)
    text = binding.certificate(*models, projection, declaration)
    folder = directory / "intentional-target-mismatch"
    require(read(folder / "derived-target.lean") == declaration.encode("utf-8")
            and read(folder / "input.lean") == text.encode("utf-8"),
            "derived mathematical negative differs")
    negative = {"derived_not_production": True, "target": pin(declaration.encode("utf-8")),
                "certificate": pin(text.encode("utf-8")),
                **check_kernel(folder, names, executable,
                               original=report["subjects"]["original"]["axioms"])}
    require(exact(report.get("negative"), negative), "negative evidence differs")
    portable_profile()
    require(exact(report.get("python_source_process"), source_process_conditions()),
            "main source process observation changed during evidence replay")
    require(exact(snapshot(ROOT, SOURCE_FILES), current_source)
            and exact(snapshot(executable.parent.parent, support_paths()), current_support)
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
