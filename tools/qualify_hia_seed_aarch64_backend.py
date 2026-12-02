"""Actual QEMU execution of the source-derived finite AArch64 seed backend.

This development observer keeps the original seed bounds. It compares complete
outputs with Python arithmetic/parallel-assignment oracles and the original x64
native seed, checks AAPCS64 state, and executes three self-compilation generations.
QEMU host memory is not a qualification of native target address-space limits.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import ast
import ctypes
import json
import os
import random
import resource
import struct
import subprocess
import time

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from tools.generate_hia_worker_config_json import document
from tools.generate_hia_seed_aarch64_backend import program
from tools.hia_aarch64_seed_test_support import observation_elf, observation, GUARD
from tools.hia_native_seed_test_support import NativeSeeds
from tools.qualify_hia_seed_cold_backend import Wire, fixture

ROOT = Path(__file__).resolve().parents[1]
SIZE = 1 << 20
MASK = (1 << 64) - 1


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def native_call(flat, source, output, workspace):
    image = NativeHiaJsonImage(flat, sha256(flat).hexdigest())
    original = (source, output, workspace)
    buffers = [ctypes.create_string_buffer(GUARD + raw + GUARD, len(raw) + 32)
               for raw in original]
    arguments = []
    for buf, raw in zip(buffers, original):
        arguments += [ctypes.byref(buf, 16), len(raw)]
    result = image._entry(*arguments)
    assert all(buf.raw[:16] == GUARD and buf.raw[-16:] == GUARD for buf in buffers)
    values = tuple(buf.raw[16:-16] for buf in buffers)
    assert values[0] == source
    return result, *values


def fixture_cases():
    """Concrete outcomes are derived without a machine emitter or Core lowering."""
    rng = random.Random(0xAA64CE9)
    operations = (1, 2, 3, 9, 10, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21,
                  22, 23, 24, 25, 27)
    for width, typ in ((1, 0), (8, 6), (16, 7), (32, 8), (64, 9)):
        mask = (1 << width) - 1
        pairs = [(0, 0), (mask, 1), (mask, mask),
                 (rng.getrandbits(width), rng.getrandbits(width))]
        for opcode in operations:
            for case, (a, b) in enumerate(pairs):
                if opcode in (9, 10):
                    b %= width
                c = rng.getrandbits(width)
                result = {
                    1: lambda: a + b, 2: lambda: a - b, 3: lambda: a * b,
                    9: lambda: a << b, 10: lambda: a >> b,
                    12: lambda: a & b, 13: lambda: a | b, 14: lambda: a ^ b,
                    15: lambda: ~a, 16: lambda: int(a == b), 17: lambda: int(a != b),
                    18: lambda: int(a < b), 19: lambda: int(a <= b),
                    20: lambda: int(a > b), 21: lambda: int(a >= b),
                    22: lambda: a & b, 23: lambda: a | b, 24: lambda: int(a == 0),
                    25: lambda: a, 27: lambda: b if a else c,
                }[opcode]() & mask
                wire = Wire(11)
                wire.label("entry", function=True)
                for slot, value in ((3, a), (4, b), (5, c)):
                    wire.constant(slot, value)
                wire.op(opcode, 6, 3, 4, 5, width, 0, typ)
                wire.snapshot([6], 7)
                wire.returned(6)
                yield (f"scalar-{width}-{opcode}-{case}", wire.pack(), b"abc",
                       struct.pack("<Q", result), result & 0xFFFFFFFF, False)
    for count in (1, 2, 3, 7, 31, 61):
        values = [rng.getrandbits(64) for _ in range(count)]
        mappings = (list(range(count)), list(reversed(range(count))),
                    list(range(1, count)) + [0], [0] * count)
        for index, mapping in enumerate(mappings):
            for mode in ("jump", "call", "branch"):
                wire, expected, result = fixture(values, mapping, mode,
                                                  condition=index & 1, registers=2048)
                yield (f"parallel-{count}-{index}-{mode}", wire, b"source",
                       expected, result, False)
        mapping = [0] + list(range(2, count)) + ([1] if count > 1 else [])
        wire, expected, result = fixture(values, mapping, "loop", iterations=17,
                                          registers=2048)
        yield (f"loop-{count}", wire, b"source", expected, result, False)
    for code, index, count in ((3, 0, 0), (4, 0, 0), (4, 11, 0),
                                (24, 0, 0), (24, 4, 0),
                                (5, 0, 0), (5, 63, 0),
                                (7, 0, 64), (7, 7, 11), (7, 64, 0)):
        source = bytes(range(12))
        expected = bytearray(b"\xa5" * 64)
        wire = resource_fixture(code, index, count)
        result = 0
        if code == 3:
            result = len(source)
        elif code == 4:
            result = source[index]
        elif code == 24:
            result = int.from_bytes(source[index:index + 8], "little")
        elif code == 5:
            expected[index] = 0x7D
        else:
            expected[index:index + count] = b"\x7d" * count
        yield (f"resource-{code}-{index}-{count}", wire, source, bytes(expected),
               result & 0xFFFFFFFF, False)
    for code, index, count in ((4, 12, 0), (4, MASK, 0), (24, 5, 0),
                                (24, MASK, 0), (5, 64, 0), (5, MASK, 0),
                                (7, 63, 2), (7, 65, 0), (7, 0, MASK)):
        yield (f"resource-trap-{code}-{index}-{count}", resource_fixture(code, index, count),
               bytes(range(12)), b"\xa5" * 64, None, True)
    for width, typ in ((1, 0), (8, 6), (16, 7), (32, 8), (64, 9)):
        for opcode in (9, 10):
            wire = Wire(6)
            wire.label("entry", function=True)
            wire.constant(3, 1)
            wire.constant(4, width)
            wire.op(opcode, 5, 3, 4, 0, width, 0, typ)
            wire.returned(5)
            yield (f"shift-trap-{width}-{opcode}", wire.pack(), b"abc", b"\xa5" * 64,
                   None, True)


def resource_fixture(code, index, count):
    wire = Wire(8)
    wire.label("entry", function=True)
    wire.constant(3, index)
    wire.constant(4, count)
    wire.constant(5, 0x7D)
    wire.constant(6, 0)
    owner = 0 if code in (3, 4, 24) else 1
    inputs = {3: [owner], 4: [owner, 3], 24: [owner, 3],
              5: [owner, 3, 5], 7: [owner, 3, 4, 5]}[code]
    outputs = [6] if code in (3, 4, 24) else []
    descriptor = wire.words([code, 3 if owner == 0 else 4, len(inputs), len(outputs)])
    wire.op(38, descriptor, wire.words(inputs), len(inputs), wire.words(outputs), len(outputs))
    wire.returned(6)
    return wire.pack()


def refusal_cases():
    wire = Wire(6)
    wire.label("entry", function=True)
    wire.constant(3, 1)
    wire.constant(4, 1)
    wire.op(1, 5, 3, 4, 0, 64, 0, 9)
    wire.returned(5)
    original = wire.pack()
    start = struct.unpack_from("<Q", original, 64)[0]
    def changed(at, value):
        raw = bytearray(original)
        struct.pack_into("<Q", raw, at, value)
        return bytes(raw)
    yield "bad-magic", changed(0, 0)
    yield "short-header", original[:79]
    yield "oversized-register-file", changed(8, 2049)
    yield "empty-bounce", changed(16, 0)
    yield "misaligned-function", changed(64, start + 1)
    yield "truncated-wire", original[:-1]
    yield "unknown-opcode", changed(start, 39)
    yield "out-of-range-register", changed(start + 8, 6)
    yield "signed-i64-refused", changed(start + 128 + 56, 5)
    yield "signed-i32-refused", changed(start + 128 + 56, 4)
    for opcode in (4, 5, 6, 7, 8, 11, 26):
        yield "unsupported-scalar-" + str(opcode), changed(start + 128, opcode)


def child_limits():
    for which, bound in ((resource.RLIMIT_CORE, 0), (resource.RLIMIT_CPU, 10),
                         (resource.RLIMIT_STACK, 8 << 20)):
        soft, hard = resource.getrlimit(which)
        resource.setrlimit(which, tuple(bound if x == resource.RLIM_INFINITY else min(x, bound)
                                       for x in (soft, hard)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bootstrap", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--qemu", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(mode=0o700, exist_ok=False)
    qemu = args.qemu.resolve(strict=True)
    before_qemu = pin(qemu.read_bytes())
    seeds = NativeSeeds(ROOT, args.bootstrap, output / "construction")
    report = {"schema": "hepta.hia.direct-aarch64-seed-qualification.v1", "passed": False,
              "scope": "finite unsigned borrowed-buffer seed; actual QEMU userspace component",
              "physical_board_qualified": False, "whole_cold_qualified": False,
              "installed_release_qualified": False, "qemu": before_qemu,
              "source_pins": {}, "cases": []}
    start = time.monotonic_ns()
    def save():
        seeds.save()
        (output / "qualification.json").write_text(json.dumps(report, indent=2) + "\n")
    def run(label, flat, source, out, work, trap=False):
        directory = output / label
        directory.mkdir(mode=0o700)
        elf = observation_elf(flat, source, out, work)
        path = directory / "observed.elf"
        path.write_bytes(elf)
        path.chmod(0o500)
        began = time.monotonic_ns()
        child = subprocess.run([str(qemu), str(path)], capture_output=True, timeout=20,
                               env={"PATH": "", "LANG": "C", "LC_ALL": "C"}, preexec_fn=child_limits)
        (directory / "stdout.bin").write_bytes(child.stdout)
        (directory / "stderr.bin").write_bytes(child.stderr)
        row = {"label": label, "flat": pin(flat), "elf": pin(elf), "source": pin(source),
               "stdout": pin(child.stdout), "stderr_hex": child.stderr.hex(),
               "returncode": child.returncode, "elapsed_ns": time.monotonic_ns() - began,
               "expected_trap": trap}
        report["cases"].append(row)
        if trap:
            assert child.returncode == -4 and not child.stdout, row
            row["passed"] = True
            return None
        assert child.returncode == 0 and not child.stderr, row
        result = observation(child.stdout, source, out, work)
        row["passed"] = True
        return result
    try:
        for name in ("tools/generate_hia_seed_aarch64_backend.py",
                     "tools/hia_aarch64_seed_test_support.py",
                     "tools/qualify_hia_seed_aarch64_backend.py",
                     "examples/hia_bootstrap/seed_aarch64_backend.hepta"):
            report["source_pins"][name] = pin((ROOT / name).read_bytes())
        source = render_assembly(document(program(), "seed_aarch64_backend")).encode()
        assert source == (ROOT / "examples/hia_bootstrap/seed_aarch64_backend.hepta").read_bytes()
        core = seeds.invoke(seeds.output / "hia-seed-assembly", source, "--agent-compact")
        wire = seeds.invoke(seeds.output / "hia-seed-projector", b'[' + core + b',"f0",1]')
        cross = seeds.invoke(seeds.output / "hia-seed-backend", wire)
        (output / "cross-backend.flat").write_bytes(cross)
        (output / "backend.wire").write_bytes(wire)
        def compile_target(wire):
            result = native_call(cross, wire, b"\xa5" * SIZE, b"\x6d" * SIZE)
            assert 0 < result[0] <= SIZE, result[0]
            assert result[2][result[0]:] == b"\xa5" * (SIZE - result[0])
            return result[2][:result[0]]
        generations = [compile_target(wire)]
        for index in (1, 2):
            result = run("self-compile-B" + str(index + 1), generations[-1], wire,
                         b"\xa5" * SIZE, b"\x6d" * SIZE)
            assert result[0] == len(generations[0])
            product = result[2][:result[0]]
            assert product == generations[0]
            assert result[2][result[0]:] == b"\xa5" * (SIZE - result[0])
            generations.append(product)
        report["generations"] = {"B" + str(i + 1): pin(raw) for i, raw in enumerate(generations)}
        for index, raw in enumerate(generations):
            (output / ("B" + str(index + 1) + ".flat")).write_bytes(raw)
        for label, wire, source, expected, value, trap in fixture_cases():
            flat = compile_target(wire)
            out, work = b"\xa5" * len(expected), b"\x6d" * 64
            result = run(label, flat, source, out, work, trap)
            if not trap:
                assert result[0] == value and result[2] == expected and result[3] == work, label
                original = seeds.invoke(seeds.output / "hia-seed-backend", wire)
                assert native_call(original, source, out, work) == result, label
        for label, malformed in refusal_cases():
            expected = native_call(cross, malformed, b"\xa5" * SIZE, b"\x6d" * SIZE)
            assert expected[0] in (0xFFFFFFFF, 0xFFFFFFFD) and expected[2] == b"\xa5" * SIZE
            result = run(label, generations[0], malformed, b"\xa5" * SIZE, b"\x6d" * SIZE)
            assert result == expected, label
        assert pin(qemu.read_bytes()) == before_qemu
        assert all(pin((ROOT / name).read_bytes()) == expected
                   for name, expected in report["source_pins"].items())
        report.update(passed=True, controls=len(report["cases"]),
                      elapsed_ns=time.monotonic_ns() - start,
                      full_source_and_tool_identity_readback=True)
    finally:
        save()
    print(json.dumps({k: v for k, v in report.items() if k != "cases"}), flush=True)


if __name__ == "__main__":
    main()
