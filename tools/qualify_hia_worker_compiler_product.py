"""Freshly qualify actual selected-compiler execution and retained file custody.

The original 180-second native test gate covers selection, filesystem capture
and actual object production. Independent generated-object execution belongs
to the test observer; this gate does not qualify installed Worker selection or
shared delivery/evaluation.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def qualify(output, executables=None):
    from hepta.hia_program_selfhost import manifest_value
    from tools import generate_hia_worker_compiler_selection as selection
    from tools import generate_hia_worker_compiler_capture as capture
    from tools import generate_hia_worker_compiler_product as product
    from tools import generate_hia_worker_compiler_product_bind as admission
    from tools import generate_hia_worker_compiler_release as release
    from tools.generate_hia_release_collection_release import template
    from tools.generate_hia_subprocess import PACKER_MAGIC as SUBPROCESS_PACKER
    from tools.generate_hia_core_json_cli import MAGIC as COMPILER_PACKER
    from tools.qualify_hia_current_verified_record_bootstrap import bootstrap, PROFILE as RECORD_SOURCE_PROFILE
    from tools.qualify_hia_selfhost import compile_stage, invoke
    from tools.build_hia_source_build import _check_pack_output

    if not __debug__:
        raise ValueError("native assertions must remain enabled")
    output = Path(output).absolute()
    executables = output / "executables" if executables is None else Path(executables).absolute()
    if output.exists() or executables.exists() or output.is_relative_to(ROOT) or executables.is_relative_to(ROOT):
        raise ValueError("select new evidence and executable directories outside the checkout")
    output.mkdir(mode=0o700)
    executables.mkdir(mode=0o700)
    stages = {
        "selection": selection.SOURCE, "capture": capture.SOURCE, "capture-packer": capture.PACKER_SOURCE,
        "product": product.SOURCE, "product-bind": admission.SOURCE, "product-packer": product.PACKER_SOURCE,
        "sha": "examples/hia_bootstrap/sha256_stream.hepta",
        "subprocess": "examples/hia_bootstrap/subprocess.hepta",
        "subprocess-packer": "examples/hia_bootstrap/subprocess_packer.hepta",
        "frontend": "examples/hia_bootstrap/core_json_frontend.hepta",
        "compiler-packer": "examples/hia_bootstrap/core_json_cli_packer.hepta",
    }
    inputs = tuple(dict.fromkeys((*selection.SOURCE_FILES, *stages.values(),
        "tools/hia_worker_config_bind_syscalls.S", "tools/hia_subprocess_syscalls.S",
        "tools/generate_hia_worker_compiler_selection.py", "tools/generate_hia_worker_compiler_capture.py",
        "tools/generate_hia_worker_compiler_product.py", "tools/generate_hia_worker_compiler_product_bind.py",
        "tools/generate_hia_clang_object_inventory.py", "tools/generate_hia_clang_capture_common.py",
        "tools/generate_hia_controller_install.py", "tools/generate_hia_worker_config_bind.py",
        "tests/test_hia_worker_compiler_selection.py", "tests/test_hia_worker_compiler_capture.py",
        "tests/test_hia_worker_compiler_product.py", "tools/qualify_hia_worker_compiler_product.py",
        "tools/generate_hia_worker_compiler_release.py", release.RECIPE)))
    before = {name: pin((ROOT / name).read_bytes()) for name in inputs}
    report = {"schema": "hepta.hia.native-worker-selected-compiler-process.v1",
        "scope": "CANONICAL_COMPILER_OBJECT_PROCESS_AND_FILE_LIFETIME",
        "passed": False, "inputs": before, "file_capture_lifecycle_qualified": False,
        "selected_compiler_execution_qualified": False, "object_inventory_qualified": False,
        "installed_selection_binding_qualified": False, "shared_delivery_qualified": False,
        "generated_program_executed_by_native_owner": False,
        "whole_native_worker_qualified": False, "whole_native_delivery_qualified": False,
        "historical_qualification_reused": False, "executable_directory": str(executables)}
    started = time.monotonic_ns()

    def save():
        pending = output / "report.pending.json"
        pending.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
        pending.replace(output / "report.json")

    save()
    try:
        compiler = bootstrap(output / "compiler", source_profile=RECORD_SOURCE_PROFILE)
        code = compiler.read_bytes()
        report["compiler"] = {"path": str(compiler), **pin(code)}
        built = {}
        for label, source in stages.items():
            image, _ = compile_stage(output, label, compiler, (ROOT / source).read_bytes(), output_extension=".flat")
            built[label] = image.read_bytes()

        def packed(label, packer, packet, destination):
            receipt, raw = invoke(output, label, output / (packer + ".flat"), packet, capacity=1 << 20)
            data = _check_pack_output(receipt, raw, artifact=built[packer], source=packet, capacity=1 << 20)
            destination.write_bytes(data); destination.chmod(0o500)
            return data

        def three(magic, labels):
            return struct.pack("<8s3Q", magic, *(len(built[name]) for name in labels)) + b"".join(built[name] for name in labels)

        captured = packed("pack-capture", "capture-packer",
            three(capture.PACKER_MAGIC, ("capture", "selection", "sha")), executables / "hia-worker-compiler-capture")
        produced = packed("pack-product", "product-packer",
            three(product.PACKER_MAGIC, ("product", "product-bind", "sha")), executables / "hia-worker-compiler-product")
        supervisor = packed("pack-subprocess", "subprocess-packer",
            struct.pack("<QQ", SUBPROCESS_PACKER, len(built["subprocess"])) + built["subprocess"], executables / "hia-subprocess")
        actual = packed("pack-actual-compiler", "compiler-packer",
            struct.pack("<4Q", COMPILER_PACKER, len(built["frontend"]), len(code), 1) + built["frontend"] + code,
            output / "hia-core-json")
        prefix, holes, adapter_pin = template(ROOT, release.ADAPTER, release.CALLS)
        if adapter_pin.hex() != before[release.ADAPTER]["sha256"]:
            raise AssertionError("captured mechanical adapter differs")
        for actual_elf, labels in ((captured, ("capture", "selection", "sha")),
                                  (produced, ("product", "product-bind", "sha"))):
            parts_raw = [built[name] for name in labels]
            expected = bytearray(prefix + b"".join(parts_raw))
            struct.pack_into("<Q", expected, 96, len(expected))
            struct.pack_into("<Q", expected, 104, len(expected))
            for name, index in release.CALLS:
                target = len(prefix) + sum(len(part) for part in parts_raw[:index])
                struct.pack_into("<i", expected, holes[name], target - holes[name] - 4)
            if actual_elf != expected:
                raise AssertionError("native packed product differs from all captured bytes")
        recipe = release.build_recipe(ROOT)
        if recipe.binary() != (ROOT / release.RECIPE).read_bytes():
            raise AssertionError("standalone native release recipe differs from its author")
        report["complete_packed_elf_comparison"] = True
        report["release_recipe"] = {**pin(recipe.binary()), "nodes": len(recipe.nodes),
            "handles": recipe.next_handle - 1, "publications": recipe.published,
            "recipe_execution_qualified": False}
        manifest = manifest_value(output / "hia-core-json", compiler_sha256=sha256(code).hexdigest(),
            frontend_sha256=sha256(built["frontend"]).hexdigest(), packer_sha256=sha256(built["compiler-packer"]).hexdigest(),
            source_sha256={name: before[name]["sha256"] for name in selection.SOURCE_FILES}, cold_report_sha256=None)
        manifest_raw = json.dumps(manifest, sort_keys=True, separators=(",", ":")).encode()
        (output / "compiler-manifest.json").write_bytes(manifest_raw)
        (output / "compiler-manifest.json").chmod(0o400)
        parts = {
            "selection_sha256": sha256(built["selection"]).hexdigest(),
            "selection_source_sha256": before[selection.SOURCE]["sha256"],
            "capture_path": str(executables / "hia-worker-compiler-capture"), "capture_sha256": sha256(captured).hexdigest(),
            "product_path": str(executables / "hia-worker-compiler-product"), "product_sha256": sha256(produced).hexdigest(),
            "runner_path": str(executables / "hia-subprocess"), "runner_sha256": sha256(supervisor).hexdigest(),
            "source_sha256": {name: before[name]["sha256"] for name in stages.values()},
        }
        (output / "parts.json").write_text(json.dumps(parts, sort_keys=True, indent=2) + "\n")
        report.update(stages={name: pin(raw) for name, raw in built.items()}, capture_executable=pin(captured),
            product_executable=pin(produced), supervisor=pin(supervisor), selected_compiler=pin(actual),
            selected_manifest=pin(manifest_raw))
        save()
        environment = dict(os.environ, PYTHONDONTWRITEBYTECODE="1",
            HIA_TEST_WORKER_COMPILER_SELECTION=str(output), HIA_TEST_WORKER_COMPILER_CAPTURE=str(output),
            HIA_TEST_WORKER_COMPILER_PRODUCT=str(output))
        modules = ["tests.test_hia_worker_compiler_selection", "tests.test_hia_worker_compiler_capture",
                   "tests.test_hia_worker_compiler_product"]
        run = subprocess.run([sys.executable, "-B", "tools/run_hia_unittest_gate.py", *modules],
            cwd=ROOT, env=environment, capture_output=True, timeout=180)
        (output / "tests.stdout").write_bytes(run.stdout)
        (output / "tests.stderr").write_bytes(run.stderr)
        report["tests"] = {"modules": modules, "returncode": run.returncode, "wall_limit_seconds": 180,
            "stdout": pin(run.stdout), "stderr": pin(run.stderr)}
        if run.returncode:
            raise AssertionError(run.stderr.decode(errors="replace")[-12000:])
        if {name: pin((ROOT / name).read_bytes()) for name in inputs} != before:
            raise AssertionError("selected producer source changed during execution")
        report["actual_product_observation"] = pin((output / "observed-product/observation.json").read_bytes())
        report.update(passed=True, file_capture_lifecycle_qualified=True, selected_compiler_execution_qualified=True,
            object_inventory_qualified=True, independent_u8_object_caller_qualified=True, source_inputs_unchanged=True)
    finally:
        report["elapsed_ns"] = time.monotonic_ns() - started
        save()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--executables", type=Path)
    args = parser.parse_args()
    result = qualify(args.output, args.executables)
    print(json.dumps({name: result[name] for name in ("passed", "scope", "product_executable",
        "selected_compiler_execution_qualified", "installed_selection_binding_qualified", "whole_native_worker_qualified")}, sort_keys=True))


if __name__ == "__main__":
    main()
