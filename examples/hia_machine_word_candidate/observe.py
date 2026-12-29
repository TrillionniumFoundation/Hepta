"""Compare two explicitly selected HIA encoding candidates with the reviewed v8 image."""
import argparse
import ctypes
from hashlib import sha256
from itertools import permutations
import json
import os
from pathlib import Path
import statistics
from struct import pack
import subprocess
import sys
import time
from unittest.mock import patch

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(HERE)]
from prove import verify
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.qualify_hia_selfhost import compile_stage
from hepta.hia_machine_encoding_native import COMMANDS, NativeMachineEncoding, selected_code_class
from tests.test_hia_machine_encoding_native import cases, observe as observe_case
from importlib.util import module_from_spec, spec_from_file_location

spec = spec_from_file_location("machine_cases", HERE.parent / "hia_machine_author/observe.py")
machine = module_from_spec(spec)
spec.loader.exec_module(machine)
require, digest, identity = machine.require, machine.digest, machine.identity
LABELS = ("control", "word", "inline")
REPETITIONS = 2048
INVALID = 0xfffffffd


def wire(command, r=9, m=12, value=17, aux=1, mode=0, offset=0):
    return pack("<8s7Q", b"HIAX6402", command, r, m, value & ((1 << 64) - 1), aux, mode, offset)


def ordinary(command, r=9, m=12):
    if command == 1:
        return wire(command, r, m, aux=16, offset=(r ^ m))
    if command == 16:
        return wire(command, r, m, aux=(r + m) % 6)
    if command == 17:
        return wire(command, r, m, aux=(r + m) % 3)
    if command in (26, 27, 34):
        return wire(command, r, m, aux=(r + m) % 16)
    return wire(command, r, m)


def owners(build, suffix):
    result = {}
    for label in LABELS:
        raw = (build / (label + suffix)).read_bytes()
        result[label] = NativeMachineEncoding(raw, digest(raw))
    return result


def arguments(data, size=80, scratch=8):
    return (ctypes.create_string_buffer(data, max(1, len(data))), len(data),
            ctypes.create_string_buffer(b"\xa5" * size, max(1, size)), size,
            ctypes.create_string_buffer(b"\x5a" * scratch, max(1, scratch)), scratch)


def snapshot(args):
    return tuple(args[i].raw for i in (0, 2, 4))


def check_buffers(encoders):
    stream = sha256()
    counts = {"accepted": 0, "refused": 0}

    def compare(data, size=80, scratch=8, *, status=0):
        original = None
        for instance in encoders.values():
            args = arguments(data, size, scratch)
            before = snapshot(args)
            result = instance._entry(*args)
            after = snapshot(args)
            require(result == status and before[0] == after[0], "status or source differs")
            if result:
                require(before == after, "refusal modified a buffer")
            if original is None:
                original = after
            require(after == original, "output or workspace differs")
        counts["refused" if status else "accepted"] += 1
        stream.update(pack("<4Q", len(data), size, scratch, status) + b"".join(original))

    for i in range(1, 38):
        for r in range(16):
            for m in range(16):
                compare(ordinary(i, r, m))
        compare(ordinary(i), 97, 21)
        compare(ordinary(i), 79, 8, status=INVALID)
        compare(ordinary(i), 80, 7, status=INVALID)
    for offset in range(64):
        compare(wire(1, aux=64, offset=offset))
    for value in (-(1 << 63), -(1 << 31) - 1, -(1 << 31), -129, -128, -1, 0, 1, 127,
                  128, (1 << 31) - 1, 1 << 31, (1 << 32) - 1, 1 << 32):
        for cmd in (4, 5, 6, 7, 8, 16, 37):
            compare(wire(cmd, value=value), status=0 if -(1 << 31) <= value < 1 << 31 else INVALID)
        compare(wire(16, value=value, mode=1, offset=1), status=0 if -128 <= value < 128 else INVALID)
        compare(wire(3, value=value, mode=1))
    for data in (b"", wire(30)[:-1], wire(30) + b"x", b"HIAX6401" + wire(2)[8:],
                 wire(0), wire(38), wire(2, r=16), wire(2, m=16), wire(3, mode=2), wire(1, aux=3),
                 wire(17, value=64), wire(26, aux=16), wire(34, aux=16), wire(16, offset=2)):
        compare(data, status=INVALID)
    compare(wire(30), 0, 8, status=INVALID)
    compare(wire(30), 80, 0, status=INVALID)
    return {**counts, "transcript_sha256": stream.hexdigest(), "register_pairs_per_command": 256}


def public_trace(flat):
    stream = []

    class Capture(NativeMachineEncoding):
        def encode(self, command, *, r=0, m=0, value=0, auxiliary=0, mode=0, offset=0):
            stream.append(wire(COMMANDS.index(command) + 1, r, m, value, auxiliary, mode, offset))
            return super().encode(command, r=r, m=m, value=value, auxiliary=auxiliary, mode=mode, offset=offset)

    capture = Capture(flat, digest(flat))
    with patch.dict(os.environ, {}, clear=True):
        factory = selected_code_class(capture)
        for row in cases():
            observe_case(factory, row)
    require(len(stream) == 194 and set(capture.calls) == set(COMMANDS), "public call trace changed")
    return stream


def measure(variants, data, control):
    expected = []
    for packet in data:
        args = arguments(packet)
        require(control._entry(*args) == 0, "invalid benchmark packet")
        expected.append(snapshot(args))
    samples = []

    def trial(label):
        calls = [arguments(packet) for packet in data]
        target = variants[label]._entry
        status = 0
        t0 = time.perf_counter_ns()
        c0 = time.process_time_ns()
        for args in calls:
            status |= target(*args)
        cpu = time.process_time_ns() - c0
        elapsed = time.perf_counter_ns() - t0
        require(status == 0 and [snapshot(args) for args in calls] == expected,
                "timed result differs from one control call")
        return {"variant": label, "cpu_ns": cpu, "wall_ns": elapsed}

    for label in LABELS:
        trial(label)
    for order in permutations(LABELS):
        samples.extend(trial(label) for label in order)
    count = len(data) * REPETITIONS
    rows = {}
    for field in ("cpu_ns", "wall_ns"):
        medians = {label: statistics.median(s[field] for s in samples if s["variant"] == label)
                   for label in LABELS}
        rows[field] = {k: {"per_encoding": round(v/count, 3),
                          "control_over_variant": round(medians["control"]/v, 3)} for k, v in medians.items()}
    return {"packet_count": len(data), "packet_sha256": digest(b"".join(data)),
            "encodings_per_sample": count, "median": rows, "samples": samples}


def observe(cold, pin, base, kit, out, timing):
    require(not any(out.is_relative_to(p) for p in (ROOT, HERE, kit, base)), "external output required")
    raw = cold.read_bytes()
    require(digest(raw) == pin, "cold report differs")
    outer = json.loads(raw)
    nested_path = Path(outer["nested_report"])
    nested = nested_path.read_bytes()
    require(digest(nested) == outer["nested_report_sha256"], "nested report differs")
    last = json.loads(nested)["generations"][-1]
    b3 = Path(last["produced_image"])
    image = b3.read_bytes()
    require(last["case"] == "B3" and last["produced_sha256"] == digest(image), "B3 differs")
    admitted = admit_cold_build(image, raw)
    inputs = {p.name: p.read_bytes() for p in HERE.iterdir()
              if p.is_file() and p.suffix in (".py", ".sh", ".inc", ".sha256")}
    out.mkdir(mode=0o700)
    build = out / "native"
    machine.call(["/bin/sh", HERE / "rebuild.sh", base, kit, build], timeout=180)
    canonical = "examples/hia_bootstrap/machine_encoding.hepta"
    body = (build / "machine_encoding.hepta").read_bytes()
    require(body == (ROOT / canonical).read_bytes() and digest(body) == admitted[canonical],
            "ordinary machine encoder differs")
    direct, _ = compile_stage(out, "v8", b3, body)
    require(direct.read_bytes() == (build / "control.flat").read_bytes(), "control image differs")
    summaries = {}
    reference = None
    for label in LABELS:
        for extension, suffix in (("", ".flat"), (".command", ".elf"), (".loop", ".loop.flat")):
            source = (build / (label + extension + ".hepta")).read_bytes()
            b3_path, _ = compile_stage(out, label + extension, b3, source)
            require(b3_path.read_bytes() == (build / (label + suffix)).read_bytes(),
                    "B3 comparison differs: " + label + extension)
        case = out / label
        case.mkdir()
        command = (build / (label + ".elf")).read_bytes()
        exe = case / "encode"
        exe.write_bytes(command)
        exe.chmod(0o500)
        flat = (build / (label + ".flat")).read_bytes()
        result = machine.matrix(case, flat)
        if reference is None:
            reference = result
        require(result == reference, "public call trace or outcomes differ")
        summaries[label] = {"flat": identity(flat), "command": identity(command),
                            "loop": identity((build / (label + ".loop.flat")).read_bytes())}
    encoders = owners(build, ".flat")
    observations = check_buffers(encoders)
    lemmas = verify(build)
    measurements = None
    if timing:
        loops = owners(build, ".loop.flat")
        workloads = {"per_command": [ordinary(i) for i in range(1, 38)],
                     "public_calls": public_trace(direct.read_bytes())}
        measurements = {key: measure(loops, packets, encoders["control"])
                        for key, packets in workloads.items()}
    require(current_sources() == admitted and b3.read_bytes() == image and cold.read_bytes() == raw
            and nested_path.read_bytes() == nested, "cold source identity changed")
    require(all((HERE / k).read_bytes() == v for k, v in inputs.items()), "input changed")
    return {"schema": "hepta.hia.machine-word-observation.v1",
            "head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            "cold_report_sha256": pin, "nested_report_sha256": digest(nested), "B3": identity(image),
            "admitted_files": len(admitted), "v8_unchanged_in_v9_control": True,
            "inputs": {k: identity(v) for k, v in inputs.items()}, "variants": summaries,
            "public_cases_each_variant": reference, "raw_abi": observations, "proof": lemmas,
            "measurements": measurements, "repetitions_in_HIA": REPETITIONS,
            "production_activated": False, "cross_language_claim": False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--machine-build", type=Path, required=True)
    p.add_argument("--kit", type=Path, required=True)
    p.add_argument("--cold", type=Path, required=True)
    p.add_argument("--cold-pin", required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--timing", action="store_true")
    args = p.parse_args()
    result = observe(args.cold.resolve(strict=True), args.cold_pin, args.machine_build.resolve(strict=True),
                     args.kit.resolve(strict=True), args.output.resolve(), args.timing)
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
