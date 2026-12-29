# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Fixed-source checks for two freestanding HIA executables. No target runs."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
NATIVE = "8ca2684f17bb514e6630c8555672c82f75ae47021e654ba32cccdd824fbf16a4"
SOURCE = "4c4425b60e20e8dad0fd0071dc378808310df4f8b61ae90319839e771f93eae0"
EXECUTABLE = "29e5aef17994f6ff9a428fb5fbb9d22fe4a12e7fc3a041ec6ee9561e2ee1b19e"
TRACE = "42e0f8174fa826813db0a0124d4f61789816ac81ecc2f8d06711aa323ed47ce4"


def digest(data):
    return sha256(data).hexdigest()


def need(ok, why):
    if not ok:
        raise AssertionError(why)


def module(name, expected):
    path = HERE / name
    need(not path.is_symlink() and digest(path.read_bytes()) == expected, name)
    return runpy.run_path(str(path))


def request(source, mode):
    return ((str(mode) + "\n") if mode else "").encode("ascii") + source


def negatives(sources):
    for name, data in sources.items():
        yield "truncated_"+name, data[:-1], "frontend"
    gray = sources["gray8"]
    yield "empty", b"", "frontend"
    yield "oversize", gray+b"\n"*32768, "frontend"
    yield "wrong_mode", b"7\n"+gray, "frontend"
    yield "extra_line", gray+b"\n", "frontend"
    yield "embedded_zero", gray.replace(b"16646400", b"16\0"), "frontend"
    for origin, change in (
            (b"hia-asm.v2", b"hia-asm.v1"), (b"v8 ", b"v9 "),
            (b"exports(gray8)", b"exports(gray9)"), (b"fn gray8", b"fn start"),
            (b"effects(trap)", b"effects()"), (b"block start(*)", b"block later(*)"),
            (b"numerator:u32", b"numerator:i32"), (b"numerator:u32", b"9x:u32"),
            (b"ceiling:u32", b"numerator:u32"), (b"compare.gt", b"compare.gte"),
            (b",ceiling)", b",half)"), (b"int.add.wrap", b"int.add.checked"),
            (b"16646400", b"18446744073709551616"), (b"32640", b"0032640"),
            (b"65280", b"-1"), (b"select(high,", b"select("),
            (b"checked\"", b"other\""), (b"ret(pixel)", b"ret(rounded)"),
            (b"ret(pixel)", b"ret(missing)"), (b"end\n", b"end\nend\n")):
        need(origin in gray, "stale control")
        yield "replace_"+digest(origin+change)[:12], gray.replace(origin, change, 1), "frontend"
    for label, origin, change in (
            ("zero_divisor", b"65280", b"0"),
            ("narrowing", b"compare.gt", b"compare.lt"),
            ("type_disagreement", b"ceiling:u32", b"ceiling:u64"),
            ("non_boolean", b"select(high,", b"select(ceiling,"),
            ("width_overflow", b"16646400", b"18446744073709551615")):
        yield label, request(gray.replace(origin, change), 1), "backend"
    yield "bad_shift", request(sources["channel"].replace(b"const 16", b"const 32"), 6), "backend"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", type=Path, required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    args = parser.parse_args()
    need(sys.platform == "linux" and sys.flags.isolated and sys.dont_write_bytecode and
         not sys.flags.optimize and not any(k.startswith("HEPTA_") for k in os.environ), "clean Linux -IB")
    native = module("native_a64.py", NATIVE)
    reviewed = module("trial_windows.py", native["TRIAL"])
    trial, matrix, *_ = reviewed["setup"](args.hepta.resolve(strict=True))
    from hepta.hia_agent_assembly import assemble_program

    compiler = args.compiler.resolve(strict=True)
    seed = digest(compiler.read_bytes())
    need(seed in native["SEEDS"], "compiler identity")
    source_trace, raw_trace, packaging = sha256(), sha256(), sha256()
    sources, rows, denied = {}, [], []
    with TemporaryDirectory(prefix="hia-word-input-") as work:
        def run(path, data, *, reject=False):
            child = subprocess.run([str(path)], cwd=work, input=data, capture_output=True,
                                   env={"LANG":"C", "LC_ALL":"C"}, timeout=60)
            if reject:
                need(child.returncode > 0 and child.stdout == child.stderr == b"",
                     ("expected refusal", digest(data), child.returncode))
                return child.returncode
            need(child.returncode == 0 and not child.stderr and child.stdout,
                 ("expected success", digest(data), child.returncode))
            return child.stdout

        def compile_hia(stem, source_pin, executable_pin):
            raw = trial["checked"](HERE / (stem + ".hepta"), source_pin)
            output = run(compiler, raw)
            need(digest(output) == executable_pin and run(compiler, raw) == output,
                 (stem, "build", digest(output)))
            path = Path(work).resolve() / stem
            path.write_bytes(output)
            path.chmod(0o500)
            need(path.read_bytes() == output, "executable changed")
            return path

        parse = compile_hia("word_input", SOURCE, EXECUTABLE)
        emit = compile_hia("native_a64", native["EMITTER"], native["EXECUTABLE"])
        for name, text, pin, _ in reviewed["sources"](trial, matrix):
            source = text.encode("ascii")
            sources[name] = source
            # No hosted serializer or instruction writer supplies the next input.
            runs = []
            for mode in range(7):
                data = request(source, mode)
                packet = run(parse, data)
                result = run(emit, packet)
                runs.append((packet, result))
                source_trace.update((digest(data)+digest(packet)+"\n").encode("ascii"))
                trace = packaging if mode else raw_trace
                trace.update((digest(packet)+digest(result)+"\n").encode("ascii"))
            core = assemble_program(text)
            need(pin is None or core.sha256 == pin, "Core pin")
            reference = native["serialize"](core)
            symbol = core.as_dict()["functions"][0]["name"]
            for mode, (packet, _) in enumerate(runs):
                expected = native["package"](reference, mode, symbol) if mode else reference
                need(packet == expected, ("Core packet", name, mode))
            rows.append(dict(name=name, source_sha256=digest(source), core_sha256=core.sha256,
                             packet_sha256=digest(reference), result_sha256=[digest(y) for _, y in runs]))
        for label, data, stage in negatives(sources):
            packet = data if stage == "frontend" else run(parse, data)
            child = parse if stage == "frontend" else emit
            status = run(child, packet, reject=True)
            denied.append(dict(label=label, input_sha256=digest(data), stage=stage, status=status))
        need(digest(compiler.read_bytes()) == seed and digest(parse.read_bytes()) == EXECUTABLE and
             digest(emit.read_bytes()) == native["EXECUTABLE"], "changed executable")
    need(len(sources) == len(rows) == 42 and len(denied) == 73, "inventory")
    need(source_trace.hexdigest() == TRACE and raw_trace.hexdigest() == native["TRACE"] and
         packaging.hexdigest() == native["OBJECT_TRACE"],
         ("trace", source_trace.hexdigest(), raw_trace.hexdigest(), packaging.hexdigest()))
    return dict(schema="hepta.experiment.unsigned-word-native-input.v1",
                seed_sha256=seed, frontend_source_sha256=SOURCE, frontend_sha256=EXECUTABLE,
                emitter_sha256=native["EXECUTABLE"], oracle_driver_sha256=NATIVE,
                frontend_trace_sha256=TRACE, text_trace_sha256=raw_trace.hexdigest(),
                packaging_trace_sha256=packaging.hexdigest(), checked_packets=7*len(rows),
                source_count=len(rows), rows=rows, denied=denied, target_execution=False,
                device_accessed=False, deployment_authorized=False)


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, separators=(",", ":")))
