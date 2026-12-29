"""Qualify only the native installed-entry admission and packer components.

A full source-matching cold compiler is mandatory. This gate compiles real
policy/packer images and runs the existing native byte-protocol controls.
It cannot produce a Worker installation, install-v1 receipt or release subject.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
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

from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.generate_hia_installed_worker_entry import SOURCE, PACKER, ADAPTER
from tools.hia_native_adapter_binding import read_adapter_binding
from tools.qualify_hia_selfhost import compile_stage
from hepta.hia_json_preflight_native import NativeHiaJsonImage


def digest(raw):
    return sha256(raw).hexdigest()


def write_new(path, raw):
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def qualify(output, compiler, cold_report):
    if (sys.platform != "linux" or platform.machine() != "x86_64"
            or not sys.flags.isolated or not sys.flags.no_site
            or not sys.dont_write_bytecode or sys.flags.optimize):
        raise ValueError("run the Linux x86-64 component gate with Python -I -S -B and no -O")
    compiler_raw, cold_raw = compiler.read_bytes(), cold_report.read_bytes()
    admitted = admit_cold_build(compiler_raw, cold_raw)
    if (not output.is_absolute() or output.resolve(strict=False) != output
            or not output.parent.is_dir() or output.exists()):
        raise ValueError("component qualification requires a fresh canonical output")
    sources = {name: (ROOT / name).read_bytes() for name in (
        SOURCE, PACKER, ADAPTER, "tools/generate_hia_installed_worker_entry.py",
        "tools/build_hia_installed_worker_entry.py", "tools/qualify_hia_installed_worker_entry.py",
        "tests/test_hia_installed_worker_entry.py", "tools/hia_native_adapter_binding.py")}
    if any(admitted.get(name) != digest(raw) for name, raw in sources.items()):
        raise ValueError("entry component source differs from the actual cold compiler contract")
    binding = read_adapter_binding(sources[PACKER], sources[ADAPTER], calls=3)
    output.mkdir(mode=0o700)
    report = {
        "schema": "hepta.hia.installed-worker-entry-component.v1", "status": "FAILED",
        "compiler_sha256": digest(compiler_raw), "cold_report_sha256": digest(cold_raw),
        "source_sha256": {name: digest(raw) for name, raw in sources.items()},
        "adapter_text_sha256": binding[0].hex(), "adapter_call_offsets": list(binding[2]),
        "full_worker_installed": False, "native_worker_install_receipt_produced": False,
        "selected_release_lifecycle_qualified": False, "production_activated": False,
        "protocol_controls_are_component_only": True, "compile_receipts": {},
    }
    try:
        images = {}
        for label, source in (("entry", SOURCE), ("packer", PACKER)):
            path, receipt = compile_stage(output, label, compiler, sources[source])
            raw = path.read_bytes()
            if receipt["produced_sha256"] != digest(raw):
                raise ValueError("native entry component output changed")
            report["compile_receipts"][label] = receipt
            images[label] = raw
        from tests.test_hia_installed_worker_entry import EntryNativeControls, EntrySourceControls

        class QualifiedEntryNativeControls(EntryNativeControls):
            @classmethod
            def setUpClass(cls):
                cls.temp = tempfile.TemporaryDirectory(prefix="protocol-controls-", dir=output)
                cls.root = Path(cls.temp.name)
                cls.images = {name: NativeHiaJsonImage(raw, digest(raw)) for name, raw in images.items()}
                cls.receipts = report["compile_receipts"]
                cls.configure_protocol_inputs()

        suite = unittest.TestSuite((
            unittest.defaultTestLoader.loadTestsFromTestCase(EntrySourceControls),
            unittest.defaultTestLoader.loadTestsFromTestCase(QualifiedEntryNativeControls),
        ))
        with (output / "controls.txt").open("x") as log:
            result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
            log.flush()
            os.fsync(log.fileno())
        report["controls"] = {
            "run": result.testsRun, "failures": len(result.failures),
            "errors": len(result.errors), "skipped": len(result.skipped),
            "sha256": digest((output / "controls.txt").read_bytes()),
        }
        if not result.wasSuccessful() or result.testsRun != 8 or result.skipped:
            raise ValueError("actual native entry component controls failed")
        if (current_sources() != admitted or compiler.read_bytes() != compiler_raw
                or cold_report.read_bytes() != cold_raw
                or any((ROOT / name).read_bytes() != raw for name, raw in sources.items())
                or any((output / (name + ".image.bin")).read_bytes() != raw
                       for name, raw in images.items())):
            raise ValueError("entry component authority changed during qualification")
        report["checks"] = {
            "actual_matching_source_cold_compiler": True,
            "real_native_policy_and_packer": True,
            "three_bound_adapter_calls": True,
            "eight_component_controls": True,
            "source_and_inputs_unchanged": True,
        }
        report["status"] = "NATIVE_WORKER_ENTRY_COMPONENT_PASS"
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error)}
        report["traceback"] = traceback.format_exc()
        raise
    finally:
        write_new(output / "report.json", (json.dumps(report, sort_keys=True, indent=2) + "\n").encode())
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ("output", "compiler", "cold-report"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    report = qualify(args.output, args.compiler, args.cold_report)
    print(json.dumps({"status": report["status"], "controls": report["controls"],
                      "full_worker_installed": False}, sort_keys=True))


if __name__ == "__main__":
    main()
