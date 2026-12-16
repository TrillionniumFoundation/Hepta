"""Bind the fixed LOOP source and its nine actual successful owner-production calls.

This program only reads and writes data. It does not import project modules,
compile a program, map machine code, or execute any module target.
"""
from pathlib import Path
import hashlib
import json
import os
import stat

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "current-budgeted-build-002"
EMISSION = HERE.parent / "current-budgeted-loop-emission-001"
LOOP = HERE.parent / "current-budgeted-loop-001"
EMISSION_RESULT_PIN = {'bytes': 27449, 'sha256': '8b6b8b796ea8324f5e6c0187fc0b1815256f1d55ca401abd1b8147af316e28c1', 'git_blob': '4772b2d636cfdd6dae59363a3ba04316d835c1cd'}


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def row(path):
    value = path.lstat()
    assert stat.S_ISREG(value.st_mode) and value.st_nlink == 1 and value.st_uid in (0, os.getuid())
    return {"path": str(path), "mode": stat.S_IMODE(value.st_mode), **pin(path.read_bytes())}


def save(name, raw):
    path = HERE / name
    with path.open("xb") as stream:
        stream.write(raw)
    assert path.read_bytes() == raw
    return pin(raw)


def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def successful(call):
    return (call["returncode"] == 0 and call["timed_out"] is False
            and call["root_reaped"] is True and call["group_present_after_cleanup"] is False
            and call["stderr"]["bytes"] == 0)


def main():
    previous = json.loads((PREVIOUS / "INPUTS.json").read_bytes())
    emission_inputs = json.loads((EMISSION / "INPUTS.json").read_bytes())
    raw = (EMISSION / "RESULT.json").read_bytes()
    assert pin(raw) == EMISSION_RESULT_PIN
    report = json.loads(raw)
    assert report["status"] == "NATIVE_LOOP_OWNER_EMISSION_PASS"
    assert report["source_unchanged"] and report["frozen_unchanged"] and report["images_unchanged"]
    assert report["finally_errors"] == {} and len(report["calls"]) == 9
    assert report["source_candidate"] == emission_inputs["source_candidate"] == "1c22ede4077bafaf7159138c43d12d8d7eff7c4e"
    calls = {c["label"]: c for c in report["calls"]}
    assert len(calls) == 9 and all(successful(c) for c in calls.values())
    producer_files = list(previous["producer_files"])
    current_files = [EMISSION / "RESULT.json"]
    for call in report["calls"]:
        for suffix, field in (("stdin", "input"), ("stdout", "stdout"), ("stderr", "stderr")):
            path = EMISSION / "calls" / (call["label"] + "." + suffix + ".bin")
            assert pin(path.read_bytes()) == call[field]
            current_files.append(path)
    current_files.extend(EMISSION / "images" / name for name in report["images"])
    assert len(current_files) == 32
    producer_files.extend({"group": "loop_emission", **row(p)} for p in current_files)
    support_files = [EMISSION / name for name in ("INPUTS.json", "observe.py", "SOURCE_BEFORE.json",
                                                "SOURCE_AFTER.json", "FROZEN_BEFORE.json", "FROZEN_AFTER.json")]
    support_files.extend(Path(r["path"]) for r in emission_inputs["canonical_core"].values())
    support_files.append(LOOP / "author-attempt001/AUTHOR_RESULT.json")
    producer_files.extend({"group": "loop_emission_support", **row(p)} for p in support_files)
    assert len(producer_files) == 99
    source_root = Path(emission_inputs["source_root"])
    source_files = emission_inputs["source_files"]
    assert len(source_files) == 135
    assert sorted(str(p.relative_to(source_root)) for p in source_root.rglob("*") if p.is_file()) == sorted(source_files)
    for relative, expected in source_files.items():
        actual = row(source_root / relative)
        assert all(actual[k] == expected[k] for k in ("bytes", "sha256", "git_blob", "mode"))
    roles = {}
    for role in ("frontend", "object", "linker"):
        profile = "div" if role == "linker" else "v1"
        label = role + "-flat"
        call = calls[label]
        image = EMISSION / "calls" / (label + ".stdout.bin")
        image_pin = pin(image.read_bytes())
        compiler = EMISSION / "images" / profile
        compiler_pin = pin(compiler.read_bytes())
        assert call["image"] == profile and call["stdout"] == image_pin
        assert report["images"][profile]["pin"] == compiler_pin
        assert report["programs"][role]["actual_compiler_image"] == compiler_pin
        source_path = "examples/hia_bootstrap/current_budgeted_loop_" + role + ".hepta"
        source_pin = pin((source_root / source_path).read_bytes())
        assert source_pin == calls[role + "-core"]["input"]
        canonical = Path(emission_inputs["canonical_core"][role]["path"]).read_bytes()
        assert canonical == (EMISSION / "calls" / (role + "-core.stdout.bin")).read_bytes()
        manifest = {"schema": "hepta.hia.current-budgeted-loop-" + role + "-native.v1",
                    "source_sha256": source_pin["sha256"], "image_path": role + ".flat",
                    "image_sha256": image_pin["sha256"], "compiler_sha256": compiler_pin["sha256"]}
        roles[role] = {"role": "current-budgeted-loop-" + role,
            "source_path": source_path, "source_pin": source_pin,
            "image_original": str(image), "image_pin": image_pin,
            "compiler_original": str(compiler), "compiler_pin": compiler_pin,
            "compiler_origin": {"kind": "retained_normal_profile_image", "image_key": profile,
                                "normal_profile": profile, "original_report": previous["roles"]["linker"]["producer_report_pin"]},
            "producer_label": label, "producer_report": str(EMISSION / "RESULT.json"),
            "producer_report_pin": pin(raw), "manifest": manifest, "manifest_pin": pin(wire(manifest))}
    config = {
        "schema": "hepta.current-budgeted-loop-module-positive-inputs.v1",
        "source_candidate": emission_inputs["source_candidate"], "source_tree": emission_inputs["source_tree"],
        "source_root": str(source_root), "source_files": source_files,
        "actual_compiler_source": previous["actual_compiler_source"],
        "actual_compiler_source_pin": previous["actual_compiler_source_pin"],
        "roles": roles, "producer_files": producer_files,
        "original_report_status": previous["original_report_status"],
        "retained_roles": previous["roles"],
        "canonical_core": emission_inputs["canonical_core"],
        "recovery": {"kind": "new-observation-of-existing-source-and-new-actual-loop-owner-products",
                     "old_physical_stamps_inherited": False, "source_files": 135,
                     "new_owner_producer_calls_completed": 9, "previous_module_calls_inherited": 0},
        "limits": {**previous["limits"], "native_calls": 5, "module_count": 2},
        "scope": {"original_emission_repeated": False, "target_execution_requested": False,
                  "installed_entry_requested": False, "whole_cold_qualification_inherited": False,
                  "component_manifest_proves_compiler_correctness": False,
                  "executed_python_code_attested": False, "physical_source_is_complete_repository": False},
    }
    for item in producer_files:
        actual = row(Path(item["path"]))
        assert all(actual[k] == item[k] for k in ("bytes", "sha256", "git_blob", "mode"))
    result_pin = save("INPUTS.json", wire(config))
    save("observation_io.py", (PREVIOUS / "observation_io.py").read_bytes())
    # The actual interpreter's fixed full identity is rechecked by the unchanged
    # capture_host_interpreter function before every phase and in finalization.
    save("HOST_INTERPRETER.json", (PREVIOUS / "HOST_INTERPRETER.json").read_bytes())
    summary = {"schema": "hepta.current-budgeted-loop-build-input-preparation.v1",
               "status": "INPUTS_FROZEN", "inputs": result_pin, "source_files": 135,
               "producer_files": len(producer_files), "module_count": 2,
               "native_component_calls_run": 0, "prior_owner_producer_calls": 9,
               "target_executed": False, "source_or_old_observation_modified": False}
    save("INPUT_PREPARATION.json", wire(summary))
    print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
