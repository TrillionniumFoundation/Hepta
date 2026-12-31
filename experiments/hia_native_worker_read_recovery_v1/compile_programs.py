"""Compile the current retained-read programs with the retained development B3.

This is an explicit component build. It does not accept or create a cold
campaign, installed Worker subject, public provider selection or recovery
qualification.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from experiments.hia_native_worker_release_recovery_v1 import source_admission as admission
from experiments.hia_native_worker_read_recovery_v1 import current_author

B3_BYTES = 628108
B3_SHA256 = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
B3_SOURCE = "examples/hia_bootstrap/selfhost.hepta"
B3_SOURCE_PIN = {"bytes": 468872,
                 "sha256": "30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"}
HERE = Path(__file__).resolve().parent


def require(value, message):
    if not value:
        raise admission.SourceRefused(message)


def validate_compilation(receipt, source, image):
    """Bind each actual call to the B3 captured for this complete build."""
    require(type(receipt) is dict
            and receipt.get("artifact_sha256") == B3_SHA256
            and receipt.get("image_sha256") == B3_SHA256
            and receipt.get("format") == "flat-x86-64"
            and receipt.get("status") == "returned"
            and type(receipt.get("abi_status")) is int and receipt["abi_status"] == 0
            and receipt.get("source_unchanged") is True
            and receipt.get("forbidden_compiler_modules_loaded") == []
            and type(receipt.get("input_bytes")) is int and receipt["input_bytes"] == len(source)
            and receipt.get("input_sha256") == sha256(source).hexdigest()
            and receipt.get("source_sha256") == sha256(source).hexdigest()
            and type(receipt.get("produced_bytes")) is int and receipt["produced_bytes"] == len(image)
            and receipt.get("produced_sha256") == sha256(image).hexdigest(),
            "native compile receipt is not bound to the captured development B3 and source")


def build(core_root, compiler, output):
    core_root, compiler, output = Path(core_root), Path(compiler), Path(output)
    manifest, manifest_raw, baseline, _, _ = current_author.load_inputs(core_root)
    sources_before = admission.capture_core(core_root, baseline)
    compiler_raw = admission.read_regular(compiler, max_bytes=B3_BYTES)
    require(len(compiler_raw) == B3_BYTES and sha256(compiler_raw).hexdigest() == B3_SHA256
            and sources_before[B3_SOURCE] == B3_SOURCE_PIN,
            "development compiler and current compiler source differ")
    driver_raw = admission.read_regular(HERE / "compile_programs.py")
    author_raw = admission.read_regular(HERE / "current_author.py")
    output.mkdir(mode=0o700)
    authored = output / "authored"
    command = [sys.executable, "-B", "-m",
               "experiments.hia_native_worker_read_recovery_v1.current_author",
               "--core-source-root", str(core_root), "--output", str(authored)]
    process = subprocess.run(command, cwd=core_root,
                             env={"PATH": "", "PYTHONDONTWRITEBYTECODE": "1"},
                             capture_output=True, timeout=90, check=False)
    (output / "source-author.stdout").write_bytes(process.stdout)
    (output / "source-author.stderr").write_bytes(process.stderr)
    require(process.returncode == 0, "complete current read source author failed")
    author_report_raw = admission.read_regular(authored / "REPORT.json")
    author_report = json.loads(author_report_raw, object_pairs_hook=admission.unique_object)
    require(author_report.get("status") == "CURRENT_READ_AUTHORS_REPRODUCED"
            and author_report.get("core") == manifest["core"]
            and author_report.get("native_target_entries") == 0
            and author_report.get("complete_core_source_files") == 4298
            and set(author_report.get("programs", {})) == set(current_author.PROGRAMS)
            and author_report.get("role_programs") == current_author.ROLE_PROGRAMS
            and author_report.get("source_manifest") == admission.pin(manifest_raw),
            "source author relation differs from the selected read profile")
    for name in ("whole_worker_release_qualified", "ordinary_mcp_worker_qualified",
                 "subject_publication_authorized", "cold_qualified",
                 "installed_worker_qualified", "release_or_recovery_qualified"):
        require(author_report.get(name) is False, "source author promoted an unqualified boundary")
    from tools.qualify_hia_selfhost import compile_stage
    compiled, inputs = {}, {}
    directory = output / "compiles"
    directory.mkdir(mode=0o700)
    for name in current_author.PROGRAMS:
        source = admission.read_regular(authored / (name + ".hepta"))
        expected = {key: author_report["programs"][name][key] for key in ("bytes", "sha256")}
        require(admission.pin(source) == expected, "current read program changed before compilation")
        image, receipt = compile_stage(directory, name, compiler, source, output_extension=".flat")
        data = admission.read_regular(image)
        validate_compilation(receipt, source, data)
        compiled[name] = {"source": expected, "image_path": image.relative_to(output).as_posix(),
                          "image": admission.pin(data), "native_compile_receipt": receipt,
                          "original_compile_wall_limit_seconds": 20}
        inputs[name] = source
    require(admission.capture_core(core_root, baseline) == sources_before,
            "complete current Core changed during native component build")
    require(admission.read_regular(compiler, max_bytes=B3_BYTES) == compiler_raw,
            "development compiler changed")
    require(admission.read_regular(HERE / "current_author.py") == author_raw
            and admission.read_regular(HERE / "compile_programs.py") == driver_raw
            and admission.read_regular(HERE / "SOURCE_PINS.json") == manifest_raw,
            "current read builder changed")
    require(admission.read_regular(authored / "REPORT.json") == author_report_raw,
            "source author report changed")
    for name, source in inputs.items():
        require(admission.read_regular(authored / (name + ".hepta")) == source,
                "current read program changed after native compilation")
        require(admission.pin(admission.read_regular(output / compiled[name]["image_path"]))
                == compiled[name]["image"], "native component changed after compilation")
    report = {
        "schema": "hepta.hia.current-retained-read-development-build.v1",
        "status": "CURRENT_READ_COMPONENTS_COMPILED",
        "core": manifest["core"], "complete_core_source_files": len(sources_before),
        "complete_core_snapshot": admission.pin(current_author.json_bytes(sources_before)),
        "compiler": admission.pin(compiler_raw), "compiler_source": sources_before[B3_SOURCE],
        "compiler_scope": "retained-development-B3", "fresh_cold_campaign": None,
        "source_author_command": command, "source_author_returncode": process.returncode,
        "source_author_report": admission.pin(author_report_raw),
        "source_author_driver": admission.pin(author_raw), "build_driver": admission.pin(driver_raw),
        "programs": compiled, "role_programs": current_author.ROLE_PROGRAMS,
        "native_compiler_calls": len(compiled), "business_functional_calls": 0,
        "whole_worker_release_qualified": False, "ordinary_mcp_worker_qualified": False,
        "subject_publication_authorized": False, "cold_qualified": False,
        "installed_worker_qualified": False, "release_or_recovery_qualified": False,
    }
    with (output / "BUILD.json").open("xb") as stream:
        stream.write(current_author.json_bytes(report))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core-source-root", required=True, type=Path)
    parser.add_argument("--compiler", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    report = build(args.core_source_root, args.compiler, args.output)
    print(json.dumps({"status": report["status"], "compiled": len(report["programs"]),
                      "whole_worker_release_qualified": False}, sort_keys=True))


if __name__ == "__main__":
    main()
