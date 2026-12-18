"""One fresh native scalar-record lowering child; never an activation daemon."""
from __future__ import annotations

from hashlib import sha256
import json
import math
import os
from pathlib import Path
import resource
import sys
import time
import traceback

ROOT = Path(__file__).absolute().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))


def run(raw, manifest, manifest_sha256, deadline):
    # This process has no ambient product selectors or site-package imports.
    # A task-local 1 GiB address-space cap covers the existing native arenas;
    # it never raises an inherited limit and does not change old image limits.
    if (sys.flags.isolated != 1 or sys.flags.no_site != 1 or not sys.dont_write_bytecode
            or Path(__file__).resolve(strict=True) != Path(__file__).absolute()
            or ROOT.resolve(strict=True) != ROOT
            or type(deadline) not in (int, float) or not math.isfinite(deadline)
            or not 0 < deadline - time.monotonic() <= 20
            or any(key.startswith("HEPTA_HIA_") for key in os.environ)
            or sys.getprofile() is not None):
        raise ValueError("fresh isolated source child, clean selectors and original deadline required")
    from hepta import hia_core_api  # load the actual public entry for source custody
    from hepta import hia_scalar_record_pipeline_source as source
    from hepta import hia_program_composite as composite
    from hepta.hia_composite_constructor_native import NativeConstructorInvocation
    from hepta.hia_composite_types_native import NativeCompositeTypeSession
    from hepta.hia_composite_functions_native import NativeFunctionSession
    from hepta.hia_composite_outer_native import NativeOuterInvocation
    from hepta.hia_program import HIAProgramRejected, verify_program
    source._unselected(); source.primitive._pipeline(ROOT)
    soft, hard = resource.getrlimit(resource.RLIMIT_AS)
    bounded = source.MAX_WORKER_ADDRESS if soft == resource.RLIM_INFINITY else min(soft, source.MAX_WORKER_ADDRESS)
    resource.setrlimit(resource.RLIMIT_AS, (bounded, hard))
    core_soft, core_hard = resource.getrlimit(resource.RLIMIT_CORE)
    resource.setrlimit(resource.RLIMIT_CORE, (0, core_hard))
    document, canonical = source._profile(raw)
    bundle = source._bundle(manifest, manifest_sha256, deadline)
    sources = bundle.value["source_manifest"]
    source._loaded_source_binding(ROOT, sources)
    child = ROOT / source.CHILD
    if sha256(child.read_bytes()).hexdigest() != sources.get(source.CHILD):
        raise ValueError("actual child is outside this complete source export")
    forbidden_names = (
        "_reference_initialize", "_reference_function", "_reference_parameters",
        "_reference_check_task", "loan_origins", "_reference_helper", "parameters",
        "check_task", "fresh", "reserve_values", "flat_parameters", "constant",
        "zeros", "drop_padding", "helper", "_reference_lower", "function",
    )
    forbidden = {getattr(composite._Elaborator, name).__code__ for name in forbidden_names}
    forbidden.add(composite._Types.__init__.__code__)
    observed = {NativeConstructorInvocation._invoke.__code__: "constructor",
                NativeCompositeTypeSession._command.__code__: "types",
                NativeFunctionSession._invoke_bytes.__code__: "functions",
                NativeOuterInvocation._invoke.__code__: "outer"}
    counts = dict.fromkeys(observed.values(), 0)
    host_calls = 0
    def observe(frame, event, arg):
        nonlocal host_calls
        if event == "call" and frame.f_code in forbidden:
            host_calls += 1
            raise HIAProgramRejected("hosted nominal lowering is forbidden in the native record child", "E_HIA_SCALAR_RECORD_FALLBACK")
        if event == "return" and frame.f_code in observed:
            counts[observed[frame.f_code]] += 1
    selected = {source.SELECTORS[role]: bundle.value["selectors"][role] for role in source.ROLES}
    try:
        os.environ.update(selected)
        sys.setprofile(observe)
        try:
            # Crucial: raw is the ORIGINAL structured input. No hosted
            # elaboration or primitive replacement is prepared before this call.
            checked = verify_program(raw)
        finally:
            sys.setprofile(None)
        if (checked.structured_bytes != canonical or host_calls
                or any(value <= 0 for value in counts.values())):
            raise ValueError("complete selected native lowering/provenance observations required")
    except BaseException as error:
        error.native_transport_calls = dict(counts)
        error.hosted_lowering_calls = host_calls
        raise
    finally:
        sys.setprofile(None)
        for key in selected:
            os.environ.pop(key, None)
    source._remaining(deadline)
    primitive_raw = checked.canonical_bytes
    if type(primitive_raw) is not bytes or len(primitive_raw) > source.MAX_PRIMITIVE:
        raise ValueError("lowered Core exceeds the selected primitive output bound")
    if source._bundle(manifest, manifest_sha256, deadline) != bundle:
        raise ValueError("native lowering source/control/image graph changed")
    loaded = set(source._loaded_source_binding(ROOT, sources)) | {source.CHILD}
    loaded_pins = {}
    for path in sorted(loaded):
        actual = sha256((ROOT / path).read_bytes()).hexdigest()
        if actual != sources.get(path):
            raise ValueError("native child loaded source changed: " + path)
        loaded_pins[path] = actual
    result = {"schema": source.RESULT_SCHEMA, "status": "NATIVE_SCALAR_RECORD_LOWERED",
        "input_bytes": len(raw), "input_sha256": sha256(raw).hexdigest(),
        "structured_sha256": sha256(canonical).hexdigest(),
        "primitive_core": primitive_raw.decode("utf-8"), "primitive_sha256": sha256(primitive_raw).hexdigest(),
        "operator_sha256": manifest_sha256, "source_manifest_sha256": source._map_sha(sources),
        "loaded_source_sha256": loaded_pins, "native_transport_calls": counts,
        "hosted_lowering_calls": host_calls, "primitive_admission_rechecked": True,
        "generated_object_executed": False, "machine_refinement_proved": False}
    # Interface/result binding is rechecked independently in the parent too.
    source._admit_result(result, raw, bundle)
    source._remaining(deadline)
    return source.bounded_json_wire(result, source.MAX_STDOUT - 1) + b"\n"


def main():
    raw = b""
    try:
        if len(sys.argv) != 4:
            raise ValueError("fixed manifest, independent SHA256 and absolute deadline arguments required")
        # No product import is needed to enforce the input stream bound.
        raw = sys.stdin.buffer.read((64 << 10) + 1)
        if not 0 < len(raw) <= 64 << 10:
            raise ValueError("original structured input exceeds the fixed bound")
        result = run(raw, sys.argv[1], sys.argv[2], float(sys.argv[3]))
        sys.stdout.buffer.write(result); sys.stdout.buffer.flush()
        return 0
    except BaseException as error:
        failure = {"schema": "hepta.hia.scalar-record-native-lowering-failure.v1",
            "status": "REFUSED", "input_bytes": len(raw), "input_sha256": sha256(raw).hexdigest(),
            "error_type": type(error).__name__, "error_code": getattr(error, "code", None),
            "error": str(error), "native_transport_calls": getattr(error, "native_transport_calls", None),
            "hosted_lowering_calls": getattr(error, "hosted_lowering_calls", None),
            "primitive_output_accepted": False, "generated_object_executed": False}
        sys.stdout.write(json.dumps(failure, sort_keys=True, separators=(",", ":")) + "\n")
        sys.stdout.flush()
        traceback.print_exc(file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
