"""Run only the unchanged production Core verifier and Lean text exporter."""
from __future__ import annotations
from pathlib import Path
import copy
import hashlib
import json
import os
import sys
import traceback

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def write_json(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n")

def main():
    source = Path(sys.argv[1]).resolve(strict=True)
    output = Path(sys.argv[2]).resolve()
    output.mkdir(mode=0o700, exist_ok=False)
    expected = json.loads(Path(sys.argv[3]).read_bytes())
    report = {"schema": "hepta.audit.selected-production-projection.v1", "passed": False,
              "export_calls": 0, "core_execution_invoked_by_observer": False,
              "native_entry_invoked_by_observer": False,
              "native_workflow": False, "source_before": {}, "source_after": {},
              "python_version": sys.version, "python_executable": sys.executable,
              "selected_environment": {key: value for key, value in os.environ.items()
                                       if key.startswith(("HEPTA_", "HIA_"))}}
    original_error = None
    try:
        assert not report["selected_environment"], "unexpected operator selection"
        assert sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
        for row in expected["files"]:
            raw = (source / row["path"]).read_bytes()
            assert pin(raw) == {"bytes": row["bytes"], "sha256": row["sha256"]}, row["path"]
            report["source_before"][row["path"]] = pin(raw)
        assert (source / "pyproject.toml").is_file()
        assert not (source / "hepta/_data").exists()
        assert not list(source.rglob("__pycache__"))
        sys.path.insert(0, str(source))
        from tools import qualify_hia_selected_formal as exporter
        from hepta import hia_native_helpers as helpers
        from hepta import hia_default_native_pin as portable
        from hepta.hia_default_native import capture_default_bundle
        assert Path(exporter.__file__).resolve() == source / "tools/qualify_hia_selected_formal.py"
        assert portable.RELEASE_PIN is None
        assert capture_default_bundle() is None
        assert not helpers.native_helpers_scope_active()
        assert helpers._SCOPE_OWNER is None and helpers._CORE_ARM64_BINDING is None
        assert helpers.current_core_json_intake() is None
        report["portable_default_pin"] = pin((source / "hepta/hia_default_native_pin.py").read_bytes())
        report["default_bundle"] = None
        report["current_core_json_intake"] = None
        raw = (source / "formal/selected_u32_bias.core.hepta").read_bytes()
        assert pin(raw) == {"bytes": 1017, "sha256": "e06a4ecd471ce2381140b51e89a08d39eed9809cea9e84788b4a7dff57d0d377"}
        document = json.loads(raw)
        changed = copy.deepcopy(document)
        assert changed["functions"][0]["blocks"][0]["ops"][0]["op"] == "int.add.wrap"
        changed["functions"][0]["blocks"][0]["ops"][0]["op"] = "int.sub.wrap"
        alternate = (json.dumps(changed, sort_keys=True, indent=2) + "\n").encode()
        report["cases"] = {}
        for case, submitted in (("original", raw), ("changed_sub", alternate)):
            folder = output / case
            folder.mkdir(mode=0o700)
            (folder / "raw.core.json").write_bytes(submitted)
            checked, generated, mapping = exporter.export_program(submitted)
            report["export_calls"] += 1
            assert checked.structured_bytes is None
            canonical = checked.canonical_bytes
            (folder / "canonical.core.json").write_bytes(canonical)
            write_json(folder / "checked-document.json", checked.as_dict())
            (folder / "production-export.lean").write_text(generated)
            write_json(folder / "production-map.json", mapping)
            report["cases"][case] = {
                "raw": pin(submitted), "canonical": pin(canonical),
                "generated": pin(generated.encode()),
                "mapping": pin((folder / "production-map.json").read_bytes()),
                "structured_bytes": None,
                "external_x_plus_y_theorem_from_exporter_executed": False,
            }
        from hepta.hia_loaded_source import loaded_source_identity
        report["executing_checker_source"] = loaded_source_identity("hepta.hia_program", (
            "hia_program.py", "hia_capability_flow.py", "hia_json_preflight.py",
            "hia_json_decode.py", "hia_json_canonical_native.py", "hia_sha256_native.py",
            "hia_opcodes.py", "hia_schema.py", "hia_native_admission_io.py",
            "hia_core_admission_native.py", "hia_function_shape_native.py",
            "hia_instruction_policy_native.py", "hia_program_shape_native.py",
            "hia_native_helpers.py", "hia_default_native.py",
        ))
        assert not helpers.native_helpers_scope_active()
        assert helpers._SCOPE_OWNER is None and helpers._CORE_ARM64_BINDING is None
        assert helpers.current_core_json_intake() is None
        assert capture_default_bundle() is None
        assert report["export_calls"] == 2
    except BaseException as error:
        original_error = {"type": type(error).__name__, "message": str(error)}
        report["exception"] = original_error
        traceback.print_exc()
    finally:
        failures = []
        for row in expected["files"]:
            try:
                observed = pin((source / row["path"]).read_bytes())
                report["source_after"][row["path"]] = observed
                if observed != {"bytes": row["bytes"], "sha256": row["sha256"]}:
                    failures.append(row["path"])
            except BaseException as error:
                failures.append(row["path"] + ": " + repr(error))
        report["source_after_errors"] = failures
        report["passed"] = original_error is None and not failures
        write_json(output / "RESULT.json", report)
    return 0 if report["passed"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
