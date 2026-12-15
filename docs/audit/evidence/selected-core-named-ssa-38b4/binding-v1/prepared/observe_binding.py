"""Observe only source/data projection and normal Lean kernel verification."""
from __future__ import annotations
from pathlib import Path
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "source"
PROOF = ROOT / "proof"
TOOLROOT = Path("/dev/shm/hia-selected-ssa-proof-38b4")
ALLOWED_AXIOMS = {"propext", "Quot.sound", "Classical.choice"}
MAX_STREAM = 1 << 20

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def pin(raw):
    return {"bytes": len(raw), "sha256": digest(raw)}

def json_file(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")

def snapshot(entries, root):
    table, errors = {}, []
    for row in entries:
        relative = row["path"]
        try:
            path = root / relative
            before = path.lstat()
            assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1, relative
            raw = path.read_bytes()
            after = path.lstat()
            keys = ("st_dev", "st_ino", "st_mode", "st_size", "st_mtime_ns", "st_ctime_ns",
                    "st_uid", "st_gid", "st_nlink")
            stamp = {key: str(getattr(before, key)) for key in keys}
            assert stamp == {key: str(getattr(after, key)) for key in keys}, relative
            actual = pin(raw)
            assert actual == {"bytes": row["bytes"], "sha256": row["sha256"]}, relative
            table[relative] = {**actual, "physical": stamp}
        except BaseException as error:
            errors.append({"path": relative, "error": repr(error)})
    return {"files": table, "errors": errors}

def toolchain_snapshot():
    raw = (TOOLROOT / "TOOLCHAIN.json").read_bytes()
    assert digest(raw) == "2ed4983afe0027c0c87086c504ad091f63f6d9a95d83f3860620e754d5da463e"
    record = json.loads(raw)
    entries = [{"path": path, "bytes": row["bytes"], "sha256": row["sha256"]}
               for path, row in record["files"].items()]
    observed = snapshot(entries, TOOLROOT / "toolchain")
    encoded = json.dumps(observed["files"], sort_keys=True, separators=(",", ":")).encode()
    return {"file_count": len(observed["files"]), "manifest_sha256": digest(encoded),
            "expanded_bytes": sum(row["bytes"] for row in observed["files"].values()),
            "errors": observed["errors"]}

def run_observed(argv, output, environment, cwd):
    output.mkdir(mode=0o700, exist_ok=False)
    row = {"argv": argv, "environment": environment, "cwd": str(cwd),
           "timeout_seconds": 60, "returncode": None, "timeout": False}
    stdout, stderr = b"", b""
    start = time.monotonic_ns()
    try:
        child = subprocess.run(argv, cwd=cwd, env=environment,
                               capture_output=True, timeout=60)
        stdout, stderr = child.stdout, child.stderr
        row["returncode"] = child.returncode
    except subprocess.TimeoutExpired as error:
        stdout, stderr = error.stdout or b"", error.stderr or b""
        row["timeout"] = True
        row["exception"] = {"type": type(error).__name__, "message": str(error)}
    except BaseException as error:
        row["exception"] = {"type": type(error).__name__, "message": str(error)}
    finally:
        row["elapsed_ns"] = str(time.monotonic_ns() - start)
        (output / "stdout").write_bytes(stdout)
        (output / "stderr").write_bytes(stderr)
        row["stdout"], row["stderr"] = pin(stdout), pin(stderr)
        row["within_stream_bound"] = len(stdout) + len(stderr) <= MAX_STREAM
        json_file(output / "PROCESS.json", row)
    return row, (stdout + stderr).decode("utf-8", errors="strict")

def dependencies(text):
    found = {}
    for name, used in re.findall(r"^'([^']+)' depends on axioms: \[([^\]]*)\]$", text, re.M):
        assert name not in found
        found[name] = [value.strip() for value in used.split(",") if value.strip()]
    for name in re.findall(r"^'([^']+)' does not depend on any axioms$", text, re.M):
        assert name not in found
        found[name] = []
    return found

def main():
    output = ROOT / "attempt-001"
    output.mkdir(mode=0o700, exist_ok=False)
    manifest = json.loads((ROOT / "INPUTS.json").read_bytes())
    report = {"schema": "hepta.audit.selected-source-production-binding.v1", "passed": False,
              "source_commit": manifest["source_commit"], "source_subset_not_whole_checkout": True,
              "calls": {}, "claims": {
                  "named_algorithm_refinement_previously_kernel_checked": True,
                  "actual_input_target_binding_kernel_checked": False,
                  "json_parser_proved": False, "python_exporter_proved": False,
                  "whole_language_proved": False, "native_refinement_proved": False,
                  "installed_gate_closed": False, "native_execution_requested": False,
                  "core_vm_execution_requested": False, "new_workflow": False}}
    failure = None
    try:
        report["inputs_before"] = snapshot(manifest["files"], ROOT)
        assert not report["inputs_before"]["errors"]
        report["toolchain_before"] = toolchain_snapshot()
        assert not report["toolchain_before"]["errors"] and report["toolchain_before"]["file_count"] == 781
        sys.path.insert(0, str(ROOT))
        import selected_binding as binding
        python_env = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"}
        row, text = run_observed(
            [sys.executable, "-I", "-S", "-B", str(ROOT / "test_selected_binding.py")],
            output / "data-controls", python_env, ROOT)
        report["calls"]["data-controls"] = row
        assert row["returncode"] == 0 and not row["timeout"] and row["within_stream_bound"]
        assert "Ran 4 tests" in text and "\nOK\n" in text and "skipped=" not in text
        row, text = run_observed(
            [sys.executable, "-I", "-S", "-B", str(ROOT / "produce_projection.py"),
             str(SOURCE), str(output / "production"), str(ROOT / "SOURCE_PINS.json")],
            output / "production-process", python_env, ROOT)
        report["calls"]["production"] = row
        assert row["returncode"] == 0 and not row["timeout"] and row["within_stream_bound"]
        produced = json.loads((output / "production/RESULT.json").read_bytes())
        assert produced["passed"] and produced["export_calls"] == 2 and not produced["source_after_errors"]
        assert produced["selected_environment"] == {} and produced["default_bundle"] is None
        assert produced["current_core_json_intake"] is None
        model = (PROOF / "HiaSelectedCore.lean").read_text()
        safety = (PROOF / "HiaRegisterSafety.lean").read_text()
        compiler = (PROOF / "HiaNamedSelectedCore.lean").read_text()
        expected_names = binding.theorem_names(model, safety, compiler)
        assert len(expected_names) == 28 and len(set(expected_names)) == 28
        lean_env = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8",
                    "LEAN_SYSROOT": str(TOOLROOT / "toolchain")}
        report["bindings"] = {}
        retained = {}
        for case in ("original", "changed_sub"):
            case_source = output / "production" / case
            raw = (case_source / "raw.core.json").read_bytes()
            document, projection = binding.decode_projection(raw)
            canonical = (case_source / "canonical.core.json").read_bytes()
            canonical_document, canonical_projection = binding.decode_projection(canonical)
            assert canonical_document == document and canonical_projection == projection
            checked = json.loads((case_source / "checked-document.json").read_bytes())
            assert json.dumps(checked, sort_keys=True, allow_nan=False) == json.dumps(document, sort_keys=True, allow_nan=False)
            generated = (case_source / "production-export.lean").read_text()
            mapping = json.loads((case_source / "production-map.json").read_bytes())
            declaration, target = binding.extract_actual_target(generated, model)
            binding.compare_production_mapping(document, mapping, target)
            folder = output / case
            folder.mkdir(mode=0o700)
            json_file(folder / "named-source.json", projection)
            json_file(folder / "actual-target.json", target)
            (folder / "actual-target.lean").write_text(declaration)
            source = binding.certificate(model, safety, compiler, projection, declaration)
            (folder / "input.lean").write_text(source)
            row, text = run_observed(
                [str(TOOLROOT / "toolchain/bin/lean"), str(folder / "input.lean")],
                folder / "kernel", lean_env, folder)
            axioms = dependencies(text)
            accepted = (row["returncode"] == 0 and not row["timeout"] and row["within_stream_bound"]
                        and set(axioms) == set(expected_names)
                        and all(set(value) <= ALLOWED_AXIOMS for value in axioms.values())
                        and "error:" not in text and "sorryAx" not in text)
            report["bindings"][case] = {
                "raw": pin(raw), "canonical": pin(canonical), "projection": pin((folder / "named-source.json").read_bytes()),
                "actual_target": pin(declaration.encode()), "certificate": pin(source.encode()),
                "kernel": row, "axioms": axioms, "accepted": accepted,
                "production_target_definition_copied_verbatim": True}
            retained[case] = (document, projection, declaration, target)
            assert accepted, case
        old_document, old_projection, declaration, old_target = retained["original"]
        new_document, new_projection, new_declaration, new_target = retained["changed_sub"]
        expected_document = json.loads(json.dumps(old_document))
        expected_document["functions"][0]["blocks"][0]["ops"][0]["op"] = "int.sub.wrap"
        assert expected_document == new_document
        assert old_projection["code"][0]["operation"] == "add" and new_projection["code"][0]["operation"] == "sub"
        assert old_target["code"][0]["operation"] == "add" and new_target["code"][0]["operation"] == "sub"
        assert declaration != new_declaration
        # An explicit derived mathematical control, never a claimed producer output.
        original_return = "  result := " + str(old_target["result"]) + "\n"
        assert old_target["result"] != 0 and declaration.count(original_return) == 1
        changed_return = declaration.replace(original_return, "  result := 0\n", 1)
        negative = output / "intentional-target-mismatch"
        negative.mkdir(mode=0o700)
        (negative / "derived-target.lean").write_text(changed_return)
        input_text = binding.certificate(model, safety, compiler, old_projection, changed_return)
        (negative / "input.lean").write_text(input_text)
        row, text = run_observed(
            [str(TOOLROOT / "toolchain/bin/lean"), str(negative / "input.lean")],
            negative / "kernel", lean_env, negative)
        axioms = dependencies(text)
        expected_failure = (row["returncode"] == 1 and not row["timeout"] and row["within_stream_bound"]
                            and "error:" in text
                            and set(axioms) == set(expected_names)
                            and "sorryAx" in axioms["HiaNamedSelectedBinding.bound_export_accepted"]
                            and all("sorryAx" not in axioms[name] for name in expected_names[:-2]))
        report["intentional_target_mismatch"] = {"derived_not_production": True,
            "original_target": pin(declaration.encode()), "derived_target": pin(changed_return.encode()),
            "certificate": pin(input_text.encode()), "kernel": row, "axioms": axioms,
            "correctly_rejected": expected_failure}
        assert expected_failure
        report["claims"]["actual_input_target_binding_kernel_checked"] = True
    except BaseException as error:
        failure = {"type": type(error).__name__, "message": str(error)}
        report["exception"] = failure
        traceback.print_exc()
    finally:
        report["inputs_after"] = snapshot(manifest["files"], ROOT)
        try:
            report["toolchain_after"] = toolchain_snapshot()
        except BaseException as error:
            report["toolchain_after"] = {"errors": [{"error": repr(error)}]}
        same = report.get("inputs_before") == report["inputs_after"]
        tool_same = report.get("toolchain_before") == report["toolchain_after"]
        report["inputs_unchanged"] = same
        report["toolchain_unchanged"] = tool_same
        report["passed"] = (failure is None and same and tool_same
                            and not report["inputs_after"]["errors"]
                            and not report["toolchain_after"].get("errors"))
        if not report["passed"]:
            report["claims"]["actual_input_target_binding_kernel_checked"] = False
        json_file(output / "RESULT.json", report)
    print(json.dumps({"passed": report["passed"], "output": str(output)}))
    return 0 if report["passed"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
