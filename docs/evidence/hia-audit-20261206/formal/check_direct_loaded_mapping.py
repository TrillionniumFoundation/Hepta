"""Independent audit: direct-emitted Safe Core images and the actual loaded entry.

The historical LLVM/adaptive integration tests require Clang. This separate
diagnostic uses GNU ld and the direct backend; it makes no adaptive-runtime
integration claim.
"""
import _ctypes
import ctypes
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

root = Path(sys.argv[1]).resolve(strict=True)
output = Path(sys.argv[2])
sys.path.insert(0, str(root))
from hepta.hia_safe_core import build_safe_core
from hepta.hia_native_differential import _pin_native_artifact
from hepta.native_mapping_identity import NativeMappingRejected, verify_loaded_symbols
from tests.test_hia_program import arithmetic

with tempfile.TemporaryDirectory(prefix="hia-audit-mapping-") as tmp:
    tmp = Path(tmp)
    a = build_safe_core(arithmetic("int.add.wrap", "u32"), tmp / "add.so")
    b = build_safe_core(arithmetic("int.sub.wrap", "u32"), tmp / "sub.so")
    a_bytes, _, a_fd = _pin_native_artifact(tmp / "add.so")
    old = ctypes.CDLL("/proc/self/fd/" + str(a_fd), mode=os.RTLD_LOCAL | os.RTLD_NOW)
    fn = old.calculate
    fn.argtypes, fn.restype = [ctypes.c_uint32, ctypes.c_uint32], ctypes.c_uint32
    first = verify_loaded_symbols(a_fd, {"calculate": fn})
    assert fn(7, 2) == 9
    original_fd = a_fd
    os.close(a_fd)
    b_bytes, _, b_fd = _pin_native_artifact(tmp / "sub.so")
    assert b_fd == original_fd, "this audit requires observed descriptor reuse"
    assert a_bytes != b_bytes
    try:
        verify_loaded_symbols(b_fd, {"calculate": fn})
    except NativeMappingRejected as error:
        old_refusal = str(error)
    else:
        raise AssertionError("old function admitted against different sealed file")
    cached = ctypes.CDLL("/proc/self/fd/" + str(b_fd), mode=os.RTLD_LOCAL | os.RTLD_NOW)
    cached_fn = cached.calculate
    cached_fn.argtypes, cached_fn.restype = [ctypes.c_uint32, ctypes.c_uint32], ctypes.c_uint32
    try:
        verify_loaded_symbols(b_fd, {"calculate": cached_fn})
    except NativeMappingRejected as error:
        cache_refusal = str(error)
    else:
        raise AssertionError("expected actual same-path ld.so cache reproduction")
    assert fn(7, 2) == 9
    _ctypes.dlclose(cached._handle)
    _ctypes.dlclose(old._handle)
    current = ctypes.CDLL("/proc/self/fd/" + str(b_fd), mode=os.RTLD_LOCAL | os.RTLD_NOW)
    current_fn = current.calculate
    current_fn.argtypes, current_fn.restype = [ctypes.c_uint32, ctypes.c_uint32], ctypes.c_uint32
    second = verify_loaded_symbols(b_fd, {"calculate": current_fn})
    assert current_fn(7, 2) == 5
    assert second["inode"] == os.fstat(b_fd).st_ino
    _ctypes.dlclose(current._handle)
    os.close(b_fd)
    report = {
        "status": "passed",
        "scope": "direct-backend Safe Core plus actual Linux sealed-file/loaded-entry identity",
        "same_numeric_descriptor_observed": True,
        "old_function_rejected": old_refusal,
        "actual_loader_cache_rejected": cache_refusal,
        "fresh_subtraction_value": 5,
        "original_addition_value": 9,
        "add_sha256": hashlib.sha256(a_bytes).hexdigest(),
        "sub_sha256": hashlib.sha256(b_bytes).hexdigest(),
        "old_mapping": first, "new_mapping": second,
        "adaptive_integration_test_claim": False,
        "entire_hardware_or_OS_proved": False,
    }
    output.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))
