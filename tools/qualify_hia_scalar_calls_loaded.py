"""Qualify original scalar-call Core, supplied ELF and its exact live RX bytes.

The two retained normal scalar programs are validated before loading and freshly
revalidated before and after finite native calls. This qualification grants no
release authority and does not extend the scalar-call model to resources or loops.
"""
from __future__ import annotations

import argparse
from contextlib import nullcontext
import ctypes
import _ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import shutil
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_program import verify_program
from hepta.hia_program_native import emit_program_machine, compile_program_machine
from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS, SCALAR_CALL_LAYOUT, validate_safe_core_artifact
from hepta.hia_safe_core_loaded import validate_loaded_scalar_call_artifact
from hepta.hia_native_differential import _pin_native_artifact
from tools.hia_core_source_identity import _source_state

SCHEMA = "hepta.hia.scalar-calls-loaded-qualification.v1"
CASES = (("scalar_calls_repeated", "entry", "u32"), ("scalar_calls_depth4", "fn0", "u8"))
SOURCE_FILES = tuple(sorted({
    *(path.relative_to(ROOT).as_posix() for path in (ROOT / "hepta").rglob("*.py")),
    "tools/qualify_hia_scalar_calls_loaded.py", "tools/hia_core_source_identity.py",
    "tools/run_hia_unittest_gate.py", "tests/test_hia_scalar_calls_loaded.py",
    "pyproject.toml", ".github/workflows/hia-formal.yml",
    "docs/HIA_CORE_LOWERING_ABI.json", "docs/HIA_CORE_EMITTER_ABI.json",
    "docs/HIA_BYTE_WRAPPER_ABI.json", "docs/HIA_MACHINE_OBJECT_ABI.json",
    "docs/HIA_SCALAR_CALLS_LOADED_V1.md",
    *(("examples/hia_safe_core/" + name + ".core.hepta") for name, _, _ in CASES),
}))
LIMITS = [
    "Only the existing unsigned straight-line 2-4-function scalar-call profile is admitted.",
    "The source call graph must be reachable and acyclic; original profile budgets remain unchanged.",
    "The five original supplied-ELF SMT obligations retain their original 15000 ms timeout per query.",
    "The checker independently interprets original Core and decodes supplied final x86-64 instructions.",
    "The exact closed function inventory, calls, returns, SysV stack and abort contract are required.",
    "Every observation reruns the independent checker; prior serialized receipts are not accepted.",
    "This qualifier requires the unselected source Core checker before/after; native admission needs its own qualification.",
    "The actual exported entry and the complete executable segment, including all callees and PLT, are observed.",
    "The caller retains its sealed descriptor and library reference during all live observations.",
    "Pre/post Linux r-xp permissions, device/inode, file offsets and executable bytes are recorded.",
    "Actual native calls are finite observations, distinct from all-input conclusions inside the SMT model.",
    "The Python checker, x86 model, ELF parser, Z3, CPython, libc, loader, kernel and hardware remain trusted.",
    "The sequential conforming SysV caller and the original bounded stack and external abort contracts remain assumptions.",
    "Concurrent or later host changes, runtime faults and complete hardware refinement are not proved.",
    "Borrowing, owned resources, recursive calls, branches and loops are outside this scalar-call profile.",
    "The resource-graph Lean proofs are not a machine refinement theorem for this separate scalar profile.",
    "No production release, adoption, execution authority or whole-language soundness is granted.",
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def write_json(path, value):
    Path(path).write_text(json.dumps(value, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def checked_checkout_identity(state, expected_head, *, required_sources=SOURCE_FILES):
    require(type(expected_head) is str and re.fullmatch(r"[0-9a-f]{40}", expected_head),
            "expected source head must be a full commit identity")
    require(state["head"] == expected_head and not state["status"],
            "qualification requires the exact clean source commit")
    require(set(required_sources) <= set(state["files"]),
            "qualification execution source is absent from the exact commit")
    for name in required_sources:
        require(sha256((ROOT / name).read_bytes()).hexdigest() == state["files"][name],
                "qualification source differs from the raw commit: " + name)
    return {
        "head": state["head"], "tree": state["tree"], "status": state["status"],
        "tracked_files": len(state["files"]),
        "file_inventory_sha256": sha256(json.dumps(state["files"], sort_keys=True,
            separators=(",", ":")).encode()).hexdigest(),
        "execution_sources": {name: state["files"][name] for name in required_sources},
    }


def checkout_identity(expected_head, *, required_sources=SOURCE_FILES):
    return checked_checkout_identity(_source_state(), expected_head, required_sources=required_sources)


def reference_admission():
    """Qualify this source checker without silently selecting a native checker."""
    from hepta import hia_native_helpers, hia_program
    require(not any(name.startswith("HEPTA_HIA_") and name.endswith("_MANIFEST")
                    for name in os.environ),
            "native admission selection requires a separate qualification profile")
    require(hia_native_helpers._SCOPE_OWNER is None,
            "selected native admission owner requires a separate qualification profile")
    require(Path(hia_program.__file__).resolve() == ROOT / "hepta/hia_program.py",
            "qualification Core checker source origin differs")
    return {"profile": "unselected-source-core-admission",
            "native_manifest_selected": False, "native_scope_owner_selected": False,
            "checker_source": "hepta/hia_program.py"}


def _observe(name, function):
    if name == "scalar_calls_repeated":
        function.argtypes, function.restype = [ctypes.c_uint32], ctypes.c_uint32
        arguments = (0, 1, 127, 255, 65535, 2**31, 2**32 - 1)
        expected = lambda value: (value + 2) & 0xffffffff
    elif name == "scalar_calls_depth4":
        function.argtypes, function.restype = [ctypes.c_uint8], ctypes.c_uint8
        arguments = range(256)
        expected = lambda value: (value - 3) & 255
    else:
        raise ValueError("unreviewed native observation case")
    observations = []
    for value in arguments:
        actual = function(value)
        require(actual == expected(value), "normal scalar native result differs")
        observations.append({"argument": value, "result": actual, "expected": expected(value)})
    return {
        "status": "passed", "native_calls": len(observations), "observations": observations,
        "caller_abi": {
            "calling_convention": "Linux x86-64 SysV via ctypes.CDLL",
            "argument_types": [kind.__name__ for kind in function.argtypes],
            "return_type": function.restype.__name__,
            "resolved_entry_address": ctypes.cast(function, ctypes.c_void_p).value,
            "conforming_caller_contract_assumed": True,
        },
        "whole_domain_hardware_correctness_proved": False,
    }


def _build(checked, directory, encoding):
    # Only emission and independent re-emission may select the byte producer.
    # Admission, the SMT decoder and the live observer remain unselected.
    from hepta.hia_machine_x64 import _checked_encoding_scope
    if encoding is not None:
        encoding.check()
        owner = encoding.owner
        start = owner.calls.copy()
    with _checked_encoding_scope(owner) if encoding is not None else nullcontext():
        image = emit_program_machine(checked)
        if encoding is not None:
            emitted = owner.calls.copy()
            encoding.check()
        (directory / "candidate.o").write_bytes(image.object_bytes)
        path = directory / "candidate.so"
        compile_program_machine(image, program=checked, output=path, linker="ld")
    if encoding is None:
        return image, path, {}
    encoding.check()
    first, second = emitted - start, owner.calls - emitted
    require(first["call_prefix"] > 0 and first["ret"] > 0 and first == second,
            "dedicated encoder did not handle both scalar-call emissions")
    return image, path, {"encoding_calls": {"emit": dict(first), "reemit": dict(second)},
                         "implementation_sha256": image.implementation_sha256}


def qualify(output, expected_head, *, encoding_manifest=None, encoding_manifest_sha256=None):
    output = Path(output).absolute()
    output.mkdir(parents=True, exist_ok=False)
    started = time.monotonic()
    report = {
        "schema": SCHEMA, "ok": False, "status": "started", "expected_head": expected_head,
        "source_before": None, "source_after": None, "cases": [], "limits": list(LIMITS),
        "original_smt_timeout_ms": 15000, "whole_language_soundness_proved": False,
        "python_checker_or_complete_isa_soundness_proved": False,
        "resource_loop_or_recursive_call_machine_refinement_proved": False,
        "default_release_changed": False, "serialized_receipt_is_authority": False,
    }
    write_json(output / "report.json", report)
    try:
        require(sys.implementation.name == "cpython" and sys.platform == "linux"
                and platform.machine().lower() in {"x86_64", "amd64"},
                "qualification requires the conforming Linux x86-64 CPython host")
        linker = shutil.which("ld")
        require(linker is not None, "the ordinary direct-machine linker is required")
        report["admission_before"] = reference_admission()
        encoding = None
        sources = SOURCE_FILES
        if encoding_manifest is not None or encoding_manifest_sha256 is not None:
            require(encoding_manifest is not None and encoding_manifest_sha256 is not None,
                    "the encoder manifest and its SHA256 must be supplied together")
            sources += ("examples/hia_bootstrap/machine_encoding.hepta",)
        report["source_before"] = checkout_identity(expected_head, required_sources=sources)
        if encoding_manifest is not None:
            from hepta.hia_machine_encoding_native import CheckedMachineEncoding
            encoding = CheckedMachineEncoding(encoding_manifest, encoding_manifest_sha256)
            report["machine_encoding"] = dict(encoding.identity)
        report["host"] = {
            "python": sys.version, "python_executable": sys.executable,
            "python_executable_sha256": sha256(Path(sys.executable).read_bytes()).hexdigest(),
            "platform": platform.platform(), "linker": linker,
            "linker_sha256": sha256(Path(linker).read_bytes()).hexdigest(),
        }
        for name, export, typ in CASES:
            directory = output / name
            directory.mkdir()
            row = {"case": name, "status": "started", "resources_closed": False}
            report["cases"].append(row)
            write_json(output / "report.json", report)
            raw = (ROOT / ("examples/hia_safe_core/" + name + ".core.hepta")).read_bytes()
            (directory / "source.core.hepta").write_bytes(raw)
            checked = verify_program(raw)
            core = checked.as_dict()
            require(core["exports"] == [export]
                    and core["functions"][0]["params"] == [{"name": "x", "type": typ}]
                    and core["functions"][0]["returns"] == [typ],
                    "retained normal scalar ABI changed")
            (directory / "canonical.core.hepta").write_bytes(checked.canonical_bytes)
            image, path, producer = _build(checked, directory, encoding)
            row.update(producer)
            final = path.read_bytes()
            row.update(source_sha256=sha256(raw).hexdigest(), core_sha256=checked.sha256,
                       object_sha256=sha256(image.object_bytes).hexdigest(),
                       final_image_sha256=sha256(final).hexdigest(),
                       function_names=[fn["name"] for fn in core["functions"]])
            # A fresh original all-input model check must complete before dlopen.
            preload = validate_safe_core_artifact(
                raw, image.object_bytes, final, profile_version=2,
                artifact_layout=SCALAR_CALL_LAYOUT, query_directory=directory / "preload-queries")
            require(preload["complete"] and preload["status"] == "smt_validated"
                    and [(item["name"], item["result"]) for item in preload["obligations"]]
                        == list(ARTIFACT_OBLIGATIONS),
                    "preload original scalar-call model validation is incomplete")
            row["preload_validation"] = preload
            write_json(directory / "preload-validation.json", preload)
            write_json(output / "report.json", report)
            pinned, _, descriptor = _pin_native_artifact(path)
            library = None
            try:
                require(pinned == final, "final file changed before sealing")
                library = ctypes.CDLL("/proc/self/fd/" + str(descriptor), mode=os.RTLD_LOCAL | os.RTLD_NOW)
                entry = getattr(library, export)
                before = validate_loaded_scalar_call_artifact(
                    raw, image.object_bytes, final, descriptor, entry,
                    query_directory=directory / "before-queries")
                require(before["semantic_validation"]["subject"] == preload["subject"]
                        and before["loaded_binding"]["image_binding"] == preload["image_binding"],
                        "preload and live semantic subjects differ")
                row["loaded_before"] = before
                write_json(directory / "before.json", before)
                write_json(output / "report.json", report)
                row["finite_observation"] = _observe(name, entry)
                write_json(directory / "observations.json", row["finite_observation"])
                after = validate_loaded_scalar_call_artifact(
                    raw, image.object_bytes, final, descriptor, entry,
                    query_directory=directory / "after-queries")
                row["loaded_after"] = after
                write_json(directory / "after.json", after)
                require(before["loaded_binding"] == after["loaded_binding"]
                        and before["subject"] == after["subject"]
                        and before["semantic_validation"]["source_identity"]
                            == after["semantic_validation"]["source_identity"]
                        and before["semantic_validation"]["solver"] == after["semantic_validation"]["solver"]
                        and before["loaded_checker_source_identity"] == after["loaded_checker_source_identity"],
                        "same semantic subject or complete live bytes changed across finite calls")
                require(path.read_bytes() == final
                        and (directory / "candidate.o").read_bytes() == image.object_bytes,
                        "retained supplied images changed across finite calls")
                row["status"] = "passed"
            finally:
                try:
                    if library is not None:
                        _ctypes.dlclose(library._handle)
                finally:
                    os.close(descriptor)
                row["resources_closed"] = True
                write_json(directory / "result.json", row)
                write_json(output / "report.json", report)
        report["admission_after"] = reference_admission()
        require(report["admission_before"] == report["admission_after"],
                "source admission selection changed during qualification")
        report["source_after"] = checkout_identity(expected_head, required_sources=sources)
        if encoding is not None:
            encoding.check()
        require(report["source_before"] == report["source_after"], "exact qualification source changed")
        report.update(ok=True, status="passed")
    except Exception as error:
        report.update(status="failed", error={"type": type(error).__name__, "message": str(error)})
        rejected = getattr(error, "validation", None)
        if type(rejected) is dict:
            write_json(output / "rejected-model-validation.json", rejected)
    report["elapsed_seconds"] = time.monotonic() - started
    write_json(output / "report.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--encoding-manifest")
    parser.add_argument("--encoding-manifest-sha256")
    args = parser.parse_args()
    result = qualify(args.output, args.expected_head, encoding_manifest=args.encoding_manifest,
                     encoding_manifest_sha256=args.encoding_manifest_sha256)
    print(json.dumps({"ok": result["ok"], "status": result["status"], "cases": len(result["cases"]),
                      "elapsed_seconds": result["elapsed_seconds"], "error": result.get("error")}))
    raise SystemExit(0 if result["ok"] else 1)


if __name__ == "__main__":
    main()
