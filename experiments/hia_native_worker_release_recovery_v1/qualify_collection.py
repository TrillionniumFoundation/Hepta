"""Build the isolated native HIASET01 family with the exact current Core B3.

This development entry compiles through the current native buffer ABI, then
runs the unchanged historical 17-case domain. It neither publishes a Worker
subject nor substitutes a component result for a matching-source cold build.
"""
from __future__ import annotations

import argparse
from hashlib import sha1, sha256
import importlib.util
import json
import os
from pathlib import Path
import struct
import sys
import time
import traceback
import unittest

HERE = Path(__file__).resolve().parent
CORE_ROOT = HERE.parents[1]
if str(CORE_ROOT) not in sys.path:
    sys.path.insert(0, str(CORE_ROOT))

from experiments.hia_native_worker_release_recovery_v1 import collection_contract as contract
from experiments.hia_native_worker_release_recovery_v1 import source_admission as admission

B3_BYTES = 628108
B3_SHA256 = "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
B3_SOURCE = "examples/hia_bootstrap/selfhost.hepta"
B3_SOURCE_BYTES = 468872
B3_SOURCE_SHA256 = "30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
ORIGINAL_TESTS = (
    "test_hia_release_collection",
    "test_hia_release_collection_transport",
)
AUTHOR_FILES = ("__init__.py", "collection_contract.py", "qualify_collection.py", "source_admission.py")


def capture_author():
    result = {}
    for name in AUTHOR_FILES:
        raw = admission.read_regular(HERE / name)
        expected = {"bytes": len(raw), "mode": "100644",
                    "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
        if admission.capture(HERE, name, expected) != raw:
            raise admission.SourceRefused("author changed during capture: " + name)
        result[name] = admission.pin(raw)
    return result


def compile_inputs(output, compiler, captured, report):
    from tools.qualify_hia_selfhost import compile_stage
    images = {}
    for label, (filename, destination) in contract.PARTS.items():
        logical = "examples/hia_bootstrap/" + filename
        raw = captured[logical]
        start = time.monotonic()
        image, receipt = compile_stage(
            output / destination, label, compiler, raw, output_extension=".flat")
        data = image.read_bytes()
        images[filename] = data
        report["compilations"][logical] = {
            "source": admission.pin(raw), "image": admission.pin(data),
            "elapsed_seconds": time.monotonic() - start,
            "native_compile_receipt": receipt,
            "compiler_path": "current Core compile_stage / flat-x86-64",
            "original_current_compile_wall_limit_seconds": 20,
        }
    return images


def construct_products(output, images, captured, report):
    for name, packer, magic, components, adapter, calls in contract.SPECS:
        parts = [images[filename] for filename in components]
        wire = magic + struct.pack("<" + "Q" * len(parts), *map(len, parts)) + b"".join(parts)
        actual = contract.Native(images[packer]).invoke(wire)
        target = output / "adapter-inputs" / adapter
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(captured[adapter])
        prefix, offsets, adapter_pin = contract.template(output / "adapter-inputs", adapter, calls)
        if adapter_pin != sha256(captured[adapter]).digest():
            raise admission.SourceRefused("captured independent adapter changed")
        expected = bytearray(prefix + b"".join(parts))
        struct.pack_into("<Q", expected, 96, len(expected))
        struct.pack_into("<Q", expected, 104, len(expected))
        for label, index in calls:
            destination = len(prefix) + sum(map(len, parts[:index]))
            struct.pack_into("<i", expected, offsets[label], destination - offsets[label] - 4)
        if actual != expected:
            raise admission.SourceRefused("complete native ELF differs: " + name)
        executable = output / "transport" / name
        executable.write_bytes(actual)
        executable.chmod(0o500)
        report["products"][name] = {
            **admission.pin(actual), "complete_elf_comparison": True,
            "native_packer": packer, "adapter": adapter,
            "adapter_sha256": adapter_pin.hex(),
        }


def run_original_tests(output, historical, report):
    os.environ["HIA_COLLECTION_CORE_ARTIFACTS"] = str(output / "core")
    os.environ["HIA_COLLECTION_ARTIFACTS"] = str(output / "transport")
    suite, modules = unittest.TestSuite(), []
    for stem in ORIGINAL_TESTS:
        path = historical / "tests" / (stem + ".py")
        spec = importlib.util.spec_from_file_location(stem, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        modules.append(module)
        suite.addTests(unittest.defaultTestLoader.loadTestsFromModule(module))
    if suite.countTestCases() != 17:
        raise admission.SourceRefused("original collection test inventory differs")
    with (output / "tests.log").open("w") as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    report["tests"] = {"run": result.testsRun, "failures": len(result.failures),
                       "errors": len(result.errors), "skipped": len(result.skipped)}
    report["observations"] = [row for module in modules for row in module.ROWS]
    if not result.wasSuccessful() or result.skipped or result.testsRun != 17:
        raise admission.SourceRefused("original 17 collection controls did not all execute and pass")


def qualify(output, compiler):
    output = Path(output).absolute()
    output.mkdir(mode=0o700, parents=False, exist_ok=False)
    for name in ("core", "transport", "adapter-inputs"):
        (output / name).mkdir(mode=0o700)
    report = {
        "schema": "hepta.hia.native-worker-source-recovery-components.v1",
        "component_profile": "isolated-historical-hiaset01-on-core7f-development-v1",
        "passed": False, "whole_release_qualified": False,
        "full_worker_release_qualified": False, "subject_publication_authorized": False,
        "cold_qualified": False, "production_activated": False,
        "compilations": {}, "products": {},
        "host_role": "development compiler invocation, independent adapter assembly, fixtures and observation",
        "product_execution": "actual current B3 compiled HIA images and original native syscall adapters",
        "current_native_compile_budget_unchanged": True,
        "current_native_compile_limit_seconds": 20,
        "historical_component_compile_limit_seconds": 120,
        "original_tests_changed": False,
    }
    manifest = None
    try:
        author_before = capture_author()
        report["author_sources_before"] = author_before
        manifest, manifest_raw = admission.load_manifest()
        report["source_manifest"] = admission.pin(manifest_raw)
        report["core"] = manifest["core"]
        report["historical"] = manifest["historical"]
        before = admission.capture_core(CORE_ROOT, manifest)
        report["core_sources_before"] = before
        historical = HERE / "historical"
        captured = admission.capture_component(historical, manifest)
        report["component_sources"] = {n: admission.pin(raw) for n, raw in captured.items()}
        compiler = Path(compiler).resolve(strict=True)
        compiler_raw = admission.read_regular(compiler, max_bytes=B3_BYTES)
        if (len(compiler_raw) != B3_BYTES or sha256(compiler_raw).hexdigest() != B3_SHA256
                or before[B3_SOURCE] != {"bytes": B3_SOURCE_BYTES, "sha256": B3_SOURCE_SHA256}):
            raise admission.SourceRefused("compiler or original source is outside the frozen Core7f B3 pair")
        report["compiler"] = {"path": str(compiler), **admission.pin(compiler_raw)}
        report["full_worker_source_admission"] = admission.full_worker_source_status(
            CORE_ROOT, historical, manifest)
        images = compile_inputs(output, compiler, captured, report)
        construct_products(output, images, captured, report)
        run_original_tests(output, historical, report)
        after = admission.capture_core(CORE_ROOT, manifest)
        report["core_sources_after"] = after
        author_after = capture_author()
        report["author_sources_after"] = author_after
        if (after != before or admission.capture_component(historical, manifest) != captured
                or author_after != author_before or admission.load_manifest()[1] != manifest_raw
                or admission.read_regular(compiler, max_bytes=B3_BYTES) != compiler_raw):
            raise admission.SourceRefused("captured source or compiler changed during qualification")
        report["passed"] = True
        return report
    except BaseException as exc:
        report["error"] = repr(exc)
        report["traceback"] = traceback.format_exc()
        raise
    finally:
        raw = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
        (output / "qualification.json").write_bytes(raw)
        print(json.dumps({"passed": report["passed"], "tests": report.get("tests"),
                          "report": str(output / "qualification.json"),
                          "sha256": sha256(raw).hexdigest(),
                          "whole_release_qualified": False}, sort_keys=True), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    qualify(args.output, args.compiler)


if __name__ == "__main__":
    main()
