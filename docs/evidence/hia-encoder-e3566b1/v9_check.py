"""Check direct HIA BSWAP lowering with an operator-pinned encoder and the v9 byte oracle."""
import argparse
import ctypes
from hashlib import sha256
import json
from pathlib import Path
import sys

def run(args):
    sys.path.insert(0, str(args.source.resolve(strict=True)))
    from hepta.hia_machine_encoding_native import CheckedMachineEncoding
    from hepta.hia_machine_x64 import _checked_encoding_scope
    from hepta.hia_program import verify_program
    from hepta.hia_program_native import emit_program_machine, compile_program_machine
    from tools.hia_word_memory_cases import expected, owned_program

    args.output.mkdir(mode=0o700, exist_ok=False)
    checked = verify_program(owned_program())
    reference = emit_program_machine(checked)
    encoder = CheckedMachineEncoding(str(args.manifest), args.pin)
    dest = args.output.resolve() / "words.so"
    with _checked_encoding_scope(encoder.owner):
        actual = emit_program_machine(checked)
        first = encoder.owner.calls.copy()
        if actual.object_bytes != reference.object_bytes or first["bswap"] != 2:
            raise ValueError("direct v9 bytes or BSWAP count changed")
        receipt = compile_program_machine(actual, program=checked, output=dest, linker="ld")
    encoder.check()
    if encoder.owner.calls - first != first or sha256(dest.read_bytes()).hexdigest() != receipt["artifact_sha256"]:
        raise ValueError("re-emission or shared library changed")
    image = ctypes.CDLL(str(dest))
    counts = {}
    for name in actual.exports:
        mode, order = name.split("_")
        fn = getattr(image, name)
        fn.argtypes = [ctypes.c_uint64] * 4
        fn.restype = ctypes.c_uint64
        counts[name] = 0
        for n in (8, 9, 17, 32, 65):
            for offset in range(n - 7):
                for value in (0, 0x0123456789abcdef, 0xfedcba9876543210, 1 << 63, (1 << 64) - 1):
                    for probe in (range(n) if mode == "store" else (0,)):
                        observed = fn(n, offset, value, probe)
                        if observed != expected(mode, order, n, offset, value, probe):
                            raise ValueError("v9 independent byte oracle mismatch")
                        counts[name] += 1
    encoder.check()
    if set(counts) != {"load_be", "load_le", "store_be", "store_le"}:
        raise ValueError("v9 export set changed")
    print(json.dumps(dict(core_sha256=checked.sha256, machine_encoding=dict(encoder.identity),
                          object_sha256=actual.sha256, artifact_sha256=receipt["artifact_sha256"],
                          bswap_commands_per_emission=first["bswap"], cases=counts,
                          reference_object_matched=True, finite_native_observations=True,
                          release_approved=False), sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--pin", required=True)
    run(parser.parse_args())
