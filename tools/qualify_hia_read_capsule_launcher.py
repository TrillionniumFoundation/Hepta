"""Qualify the native retained-read capsule and its fixed launcher component.

Requires an original matching cold compiler. Runs the real authentication,
packer and launcher; protocol role records are never substituted for installed
Worker payloads and cannot authorize a native Worker installation receipt.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import platform
import sys
import tempfile
import traceback
import unittest

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools import build_hia_read_capsule_launcher as builder


def qualify(output, compiler, cold_report):
    if (sys.platform != "linux" or platform.machine() != "x86_64"
            or not sys.flags.isolated or not sys.flags.no_site
            or not sys.dont_write_bytecode or sys.flags.optimize):
        raise ValueError("run the Linux x86-64 component gate with Python -I -S -B and no -O")
    compiler_raw, cold_raw = compiler.read_bytes(), cold_report.read_bytes()
    admitted = admit_cold_build(compiler_raw, cold_raw)
    names = (*builder.SOURCE_FILES, "tools/qualify_hia_read_capsule_launcher.py",
             "tests/test_hia_read_capsule.py")
    sources = {name: (ROOT / name).read_bytes() for name in names}
    if any(admitted.get(name) != builder.digest(raw) for name, raw in sources.items()):
        raise ValueError("read capsule controls differ from the actual cold source contract")
    if (not output.is_absolute() or output.resolve(strict=False) != output
            or not output.parent.is_dir() or output.exists()):
        raise ValueError("read capsule qualification requires a fresh canonical output")
    output.mkdir(mode=0o700)
    report = {
        "schema": "hepta.hia.read-capsule-launcher-component.v1", "status": "FAILED",
        "compiler_sha256": builder.digest(compiler_raw), "cold_report_sha256": builder.digest(cold_raw),
        "source_sha256": {name: builder.digest(raw) for name, raw in sources.items()},
        "worker_role_payloads_built": False, "full_worker_installed": False,
        "native_worker_install_receipt_produced": False,
        "selected_release_lifecycle_qualified": False, "production_activated": False,
        "protocol_controls_are_component_only": True,
    }
    try:
        launcher = builder.build(output / "build", compiler, cold_report)
        build_path = output / "build" / "build.json"
        build_raw = build_path.read_bytes()
        build_report = json.loads(build_raw)
        report["build_report"] = str(build_path)
        report["build_report_sha256"] = builder.digest(build_raw)
        report["compile_receipts"] = build_report["compile_receipts"]
        images = {}
        for name, receipt in report["compile_receipts"].items():
            image = Path(receipt["produced_image"])
            if image.parent != output / "build":
                raise ValueError("native component receipt escaped the qualified build")
            raw = image.read_bytes()
            if builder.digest(raw) != receipt["produced_sha256"]:
                raise ValueError("native capsule output differs from its compilation receipt")
            images[name] = raw
        executable = launcher.read_bytes()
        builder.verify_native_launcher(executable, images["authority"])
        if executable != images["packing"]:
            raise ValueError("published read launcher differs from the native packer output")
        from tests.test_hia_read_capsule import CapsuleNativeControls, CapsuleSourceControls

        class QualifiedCapsuleNativeControls(CapsuleNativeControls):
            @classmethod
            def setUpClass(cls):
                cls.temp = tempfile.TemporaryDirectory(prefix="protocol-controls-", dir=output)
                cls.root = Path(cls.temp.name)
                cls.authority = images["authority"]
                cls.image = NativeHiaJsonImage(images["authority"], builder.digest(images["authority"]))
                cls.packer = NativeHiaJsonImage(images["packer"], builder.digest(images["packer"]))
                cls.receipt = report["compile_receipts"]["authority"]
                cls.packer_receipt = report["compile_receipts"]["packer"]
                cls.packing_receipt = report["compile_receipts"]["packing"]
                cls.executable, cls.launcher = executable, launcher

        suite = unittest.TestSuite((
            unittest.defaultTestLoader.loadTestsFromTestCase(CapsuleSourceControls),
            unittest.defaultTestLoader.loadTestsFromTestCase(QualifiedCapsuleNativeControls),
        ))
        with (output / "controls.txt").open("x") as log:
            result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
            log.flush()
            os.fsync(log.fileno())
        report["controls"] = {"run": result.testsRun, "failures": len(result.failures),
                              "errors": len(result.errors), "skipped": len(result.skipped),
                              "sha256": builder.digest((output / "controls.txt").read_bytes())}
        if not result.wasSuccessful() or result.testsRun != 9 or result.skipped:
            raise ValueError("actual native read capsule component controls failed")
        if (current_sources() != admitted or compiler.read_bytes() != compiler_raw
                or cold_report.read_bytes() != cold_raw or launcher.read_bytes() != executable
                or build_path.read_bytes() != build_raw
                or any((ROOT / name).read_bytes() != raw for name, raw in sources.items())
                or any(Path(receipt["produced_image"]).read_bytes() != images[name]
                       for name, receipt in report["compile_receipts"].items())):
            raise ValueError("read capsule qualification authority changed")
        report["checks"] = {
            "actual_matching_source_cold_compiler": True,
            "real_native_authentication_and_packing": True,
            "fixed_platform_and_exact_compiled_authority": True,
            "actual_launcher_missing_capabilities_rejected": True,
            "nine_component_controls": True, "source_and_inputs_unchanged": True,
        }
        report["status"] = "NATIVE_READ_CAPSULE_LAUNCHER_COMPONENT_PASS"
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        report["traceback"] = traceback.format_exc()
        raise
    finally:
        builder.write_new(output / "report.json", (json.dumps(report, sort_keys=True, indent=2) + "\n").encode())
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ("output", "compiler", "cold-report"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    result = qualify(args.output, args.compiler, args.cold_report)
    print(json.dumps({"status": result["status"], "controls": result["controls"],
                      "full_worker_installed": False}, sort_keys=True))


if __name__ == "__main__":
    main()
