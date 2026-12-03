"""Qualify all native VerifiedProgram record components in one target build.

The existing gate implementations and budgets remain the authorities for their
own domains. This driver joins their complete reports and captures every input;
it does not grant whole-program verification or default-import activation.
"""
from __future__ import annotations

import argparse
import gzip
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback

from tools.hia_verified_record_reference import REFERENCE, resolve_reference, require_current_record

SOURCE_INPUTS = (
    REFERENCE, "tools/hia_verified_record_reference.py",
    "hepta/hia_program.py", "hepta/native/verified_record_mechanical.c",
    "examples/hia_bootstrap/verified_record.hepta",
    "examples/hia_bootstrap/sha256.hepta",
    "tools/generate_hia_verified_record.py",
    "tools/generate_hia_verified_record_payload.py",
    "tools/hia_verified_record_state_source.py",
    "tools/hia_verified_record_report_source.py",
    "tools/hia_verified_record_replace_source.py",
    "tools/hia_verified_record_generator_source.py",
    "tools/qualify_hia_verified_record_build.py",
    "tools/qualify_hia_verified_record_objects.py",
    "tools/qualify_hia_verified_record_policy.py",
    "tools/qualify_hia_verified_record_private.py",
    "tools/qualify_hia_verified_record_payload.py",
    "tools/qualify_hia_verified_record_state.py",
    "tools/qualify_hia_verified_record_state_policy.py",
    "tools/qualify_hia_verified_record_reports.py",
    "tools/qualify_hia_verified_record_report_policy.py",
    "tools/qualify_hia_verified_record_generator_policy.py",
    "tools/qualify_hia_verified_record_replace.py",
    "tools/qualify_hia_verified_record_replace_policy.py",
    "tools/qualify_hia_verified_record_public.py", "tests/test_hia_program.py",
    "tools/qualify_hia_verified_record_components.py",
    "tools/qualify_hia_selfhost.py", "tools/hia_selfhost_child.py",
    "hepta/hia_sha256_native.py", "hepta/hia_json_preflight_native.py",
)


def pin(path):
    raw = Path(path).read_bytes()
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def save(path, value):
    temporary = path.with_suffix(path.suffix + ".pending")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    temporary.replace(path)


def qualify(root, compiler, compiler_sha, output, cc, *, reference_source=None):
    if not __debug__:
        raise ValueError("qualification requires enabled assertions")
    root = root.resolve(strict=True)
    reference_source = resolve_reference(root, reference_source)
    reference_before = pin(reference_source)
    require_current_record((root / 'hepta/hia_program.py').read_bytes(), reference_source.read_bytes())
    compiler = compiler.resolve(strict=True)
    output = output.absolute()
    if output == root or output.is_relative_to(root):
        raise ValueError("qualification output must be outside the source tree")
    inputs = {name: pin(root / name) for name in SOURCE_INPUTS}
    compiler_before = pin(compiler)
    if compiler_before["sha256"] != compiler_sha:
        raise ValueError("compiler SHA256 differs")
    output.mkdir(mode=0o700, exist_ok=False)
    environment = {k: v for k, v in os.environ.items()
                   if k not in ("PYTHONPATH", "PYTHONHOME", "PYTHONOPTIMIZE")}
    environment.update(PYTHONPATH=str(root), PYTHONDONTWRITEBYTECODE="1")
    report = {
        "schema": "hepta.verified-record-components.v1",
        "scope": "NATIVE_RECORD_COMPONENTS_ON_ONE_COMPILED_IMAGE",
        "passed": False, "source": str(root), "source_inputs": inputs,
        "compiler": {"path": str(compiler), **compiler_before},
        "python": sys.version, "python_binary": pin(sys.executable),
        "commands": [], "gate_reports": {},
        "reference_source": {"path": str(reference_source), **reference_before},
        "whole_program_verification_qualified": False,
        "default_public_import_activation_qualified": False,
    }
    report_path = output / "report.json"

    def unchanged():
        if pin(reference_source) != reference_before:
            raise AssertionError("original reference changed during qualification")
        if pin(compiler) != compiler_before:
            raise AssertionError("compiler changed during qualification")
        for name, expected in inputs.items():
            if pin(root / name) != expected:
                raise AssertionError("source input changed: " + name)

    def run(label, arguments):
        unchanged()
        argv = [sys.executable, "-B", *map(str, arguments)]
        row = {"label": label, "argv": argv, "returncode": None}
        report["commands"].append(row)
        save(report_path, report)
        started = time.monotonic_ns()
        stdout = output / (label + ".stdout")
        stderr = output / (label + ".stderr")
        try:
            with stdout.open("xb") as out, stderr.open("xb") as err:
                child = subprocess.run(argv, cwd=root, env=environment,
                                       stdin=subprocess.DEVNULL, stdout=out, stderr=err)
            row["returncode"] = child.returncode
        finally:
            row["elapsed_ns"] = time.monotonic_ns() - started
            if stdout.exists():
                row["stdout"] = pin(stdout)
            if stderr.exists():
                row["stderr"] = pin(stderr)
            save(report_path, report)
        unchanged()
        if row["returncode"] != 0:
            raise RuntimeError("component gate failed: " + label)
        print(json.dumps({"gate": label, "returncode": row["returncode"]}), flush=True)

    def gate(label, module, arguments):
        run(label, ["-m", module, *arguments, "--output", output / label])
        observed = json.loads((output / label / "report.json").read_text())
        if observed.get("passed") is not True:
            raise AssertionError("component report is not passing: " + label)
        report["gate_reports"][label] = observed
        save(report_path, report)

    save(report_path, report)
    try:
        run("build", ["-m", "tools.qualify_hia_verified_record_build",
                     "--root", root, "--compiler", compiler,
                     "--compiler-sha", compiler_sha, "--cc", cc,
                     "--output", output / "build"])
        extensions = list((output / "build").glob("*.so"))
        if len(extensions) != 1:
            raise AssertionError("build did not emit exactly one extension")
        extension = extensions[0]
        image = output / "build/verified_record.image.bin"
        source = reference_source
        gate("objects", "tools.qualify_hia_verified_record_objects",
             ["--source", source, "--extension", extension])
        gate("abi", "tools.qualify_hia_verified_record_policy", ["--image", image])
        gate("private", "tools.qualify_hia_verified_record_private", ["--extension", extension])
        sha_output = output / "sha-build"
        code = ("from pathlib import Path; from tools.qualify_hia_selfhost import compile_stage; "
                + "p=Path(" + repr(str(sha_output)) + "); p.mkdir(); "
                + "compile_stage(p,'sha256',Path(" + repr(str(compiler)) + "),"
                + "Path(" + repr(str(root / "examples/hia_bootstrap/sha256.hepta")) + ").read_bytes())")
        run("sha-build", ["-c", code])
        gate("payload", "tools.qualify_hia_verified_record_payload",
             ["--source", source, "--extension", extension, "--image", image,
              "--sha-image", sha_output / "sha256.image.bin"])
        gate("state-objects", "tools.qualify_hia_verified_record_state",
             ["--source", source, "--extension", extension])
        gate("state-abi", "tools.qualify_hia_verified_record_state_policy", ["--image", image])
        gate("report-objects", "tools.qualify_hia_verified_record_reports",
             ["--source", source, "--extension", extension])
        gate("report-abi", "tools.qualify_hia_verified_record_report_policy", ["--image", image])
        gate("generator-abi", "tools.qualify_hia_verified_record_generator_policy", ["--image", image])
        gate("replace-objects", "tools.qualify_hia_verified_record_replace",
             ["--source", source, "--extension", extension])
        gate("replace-abi", "tools.qualify_hia_verified_record_replace_policy", ["--image", image])
        gate("public-import", "tools.qualify_hia_verified_record_public",
             ["--root", root, "--extension", extension, "--image", image,
              "--reference-source", reference_source])
        unchanged()
        report.update(passed=True, source_and_compiler_unchanged=True,
                      image=pin(image), extension=pin(extension))
        save(report_path, report)
        evidence = {"qualification": report,
                    "build": json.loads((output / "build/build.json").read_text()),
                    "logs": {p.name: p.read_text(errors="backslashreplace")
                             for p in sorted(output.glob("*.std*"))}}
        archive = output / "evidence.json.gz"
        with archive.open("xb") as destination:
            with gzip.GzipFile(filename="", mode="wb", fileobj=destination, mtime=0) as stream:
                stream.write(json.dumps(evidence, sort_keys=True).encode())
        print(json.dumps({"passed": True, "image": report["image"],
                          "reports": len(report["gate_reports"]),
                          "evidence": {"path": str(archive), **pin(archive)}}), flush=True)
        return report
    except BaseException as error:
        report.update(passed=False, error=repr(error), traceback=traceback.format_exc())
        save(report_path, report)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "compiler", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--reference-source", type=Path)
    parser.add_argument("--compiler-sha", required=True)
    parser.add_argument("--cc", default="cc")
    args = parser.parse_args()
    qualify(args.root, args.compiler, args.compiler_sha, args.output, args.cc,
            reference_source=args.reference_source)


if __name__ == "__main__":
    main()
