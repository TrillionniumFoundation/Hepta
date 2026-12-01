"""Connect fresh all-input model checks to the exact loaded bytes and finite calls.

Only the three retained, explicitly qualified Safe Core examples are built and
executed. Semantic proof, actual mapping observation and finite results remain
separate evidence. This command does not activate a production release.
"""
from __future__ import annotations

import argparse
import ctypes
import _ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_program import verify_program
from hepta.hia_program_native import emit_program_machine, compile_program_machine
from hepta.hia_safe_core import validate_safe_core_artifact
from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact
from hepta.hia_native_differential import _pin_native_artifact
from tools.qualify_hia_formal_inventory import checkout_identity


def require(condition, message):
    if not condition:
        raise ValueError(message)


def _observe(name, function):
    calls = 0
    if name == "scalar_add":
        function.argtypes, function.restype = [ctypes.c_uint32, ctypes.c_uint32], ctypes.c_uint32
        values = (0, 1, 127, 255, 65535, 2**31 - 1, 2**31, 2**32 - 1)
        for left in values:
            for right in values:
                require(function(left, right) == (left + right) & 0xffffffff, "scalar observation differs")
                calls += 1
    elif name == "guarded_update":
        function.argtypes = [ctypes.c_void_p, ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint8, ctypes.c_bool]
        function.restype = ctypes.c_uint64
        for value in range(256):
            data = ctypes.create_string_buffer(b"L" + bytes([value]) + b"R")
            expected = (value + 137) & 255
            require(function(ctypes.addressof(data) + 1, 1, 0, 137, True) == expected
                    and data.raw == b"L" + bytes([expected]) + b"R\0", "guarded mutation differs")
            calls += 1
        data = ctypes.create_string_buffer(b"unchanged")
        original = data.raw
        for active, index in ((False, 0), (True, len(original)), (True, 2**64 - 1)):
            require(function(data, len(original), index, 99, active) == 0 and data.raw == original,
                    "guarded no-write path differs")
            calls += 1
        for pointer, length, status in ((None, 4097, 1), (None, 1, 2), (2**64 - 1, 1, 3)):
            require(function(pointer, length, 0, 99, True) == status << 32, "borrowed ABI refusal differs")
            calls += 1
    elif name == "read_byte":
        function.argtypes, function.restype = [ctypes.c_void_p, ctypes.c_uint64, ctypes.c_uint64], ctypes.c_uint64
        for length in (1, 64):
            values = bytes((i * 37 + 11) & 255 for i in range(length))
            data = ctypes.create_string_buffer(b"L" + values + b"R")
            original = data.raw
            for index, value in enumerate(values):
                require(function(ctypes.addressof(data) + 1, length, index) == value
                        and data.raw == original, "readonly observation differs")
                calls += 1
    else:
        raise ValueError("unreviewed native observation case")
    return {"native_calls": calls, "status": "passed", "whole_domain_native_execution_claimed": False}


def qualify(output, expected_head):
    output = Path(output).absolute()
    output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    report = {"schema": "hepta.hia.safe-core-loaded-qualification.v1", "ok": False, "status": "running",
              "expected_head": expected_head, "source_before": None, "source_after": None, "cases": [],
              "whole_language_soundness_proved": False, "isa_implementation_soundness_proved": False,
              "default_release_changed": False, "serialized_receipt_is_authority": False}
    try:
        report["source_before"] = checkout_identity(expected_head)
        for name, export, extent in (("scalar_add", "calculate", None), ("guarded_update", "update_byte", 4096),
                                     ("read_byte", "read_byte", 64)):
            directory = output / name
            directory.mkdir()
            source = (ROOT / "examples/hia_safe_core" / (name + ".core.hepta")).read_bytes()
            (directory / "source.core.hepta").write_bytes(source)
            checked = verify_program(source)
            require([f["name"] for f in checked.as_dict()["functions"]] == [export], "retained export changed")
            manifest = () if extent is None else ((export, extent),)
            image = emit_program_machine(checked, foreign_buffer_exports=manifest)
            (directory / "candidate.o").write_bytes(image.object_bytes)
            path = directory / "candidate.so"
            compile_program_machine(image, program=checked, output=path, linker="ld")
            final_bytes = path.read_bytes()
            # No image is loaded until a fresh independent all-input check passes.
            validation = validate_safe_core_artifact(checked, image.object_bytes, final_bytes,
                foreign_buffer_exports=manifest, query_directory=directory / "queries")
            pinned, _, descriptor = _pin_native_artifact(path)
            library = None
            row = {"case": name, "source_sha256": sha256(source).hexdigest(), "validation": validation}
            report["cases"].append(row)
            try:
                require(pinned == final_bytes, "file changed between semantic check and sealing")
                library = ctypes.CDLL("/proc/self/fd/" + str(descriptor), mode=os.RTLD_LOCAL | os.RTLD_NOW)
                function = getattr(library, export)
                row["loaded_before"] = bind_loaded_safe_core_artifact(image.object_bytes, final_bytes,
                                                                       export, descriptor, function)
                require(row["loaded_before"]["image_binding"] == validation["image_binding"],
                        "semantic checker and loaded mapping refer to different exact bytes")
                row["finite_observation"] = _observe(name, function)
                row["loaded_after"] = bind_loaded_safe_core_artifact(image.object_bytes, final_bytes,
                                                                      export, descriptor, function)
                require(row["loaded_before"] == row["loaded_after"], "mapping changed across finite calls")
            finally:
                try:
                    if library is not None:
                        _ctypes.dlclose(library._handle)
                finally:
                    os.close(descriptor)
            row["resources_closed"] = True
            (directory / "result.json").write_text(json.dumps(row, sort_keys=True, indent=2) + "\n")
        report["source_after"] = checkout_identity(expected_head)
        require(report["source_before"] == report["source_after"], "qualification source changed")
        report.update(ok=True, status="passed")
    except Exception as error:
        report.update(status="failed", error={"type": type(error).__name__, "message": str(error)})
    report["elapsed_seconds"] = time.monotonic() - started
    (output / "report.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--expected-head", required=True)
    args = parser.parse_args()
    report = qualify(args.output, args.expected_head)
    print(json.dumps({"ok": report["ok"], "status": report["status"], "cases": len(report["cases"]),
                      "elapsed_seconds": report["elapsed_seconds"], "error": report.get("error")}))
    raise SystemExit(0 if report["ok"] else 1)


if __name__ == "__main__":
    main()
