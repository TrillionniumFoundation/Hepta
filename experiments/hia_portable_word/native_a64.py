# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Offline HIA to A64 text, objects and archive replay with fixed inputs only."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
from struct import pack, pack_into
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
TRIAL = "6014d402f453968d68d40cf2ecec2dead28908ae0020721801ad5fcd76b696d4"
EMITTER = "edd45c688002f2f6a068016e462f616644a643aecd1ccc9af36cf0bef838c0c7"
TRACE = "2dfe5986721630d90159d165d2a419fd96f883722ac212ec1ec8d1a980450f1d"
EXECUTABLE = "1e61adbbec98de9e919d3c3665ff2089ac19709047e5d0be7b27f72001bbff35"
OBJECT_TRACE = "0651c312ccf72925076b7f760cf679b2d13f5d9ab82659933c84df1ad6d23c22"
MODES = {
    "aarch64-linux-android": 1, "arm64-apple-macos13": 2, "arm64-apple-ios16.0": 3,
    "arm64-apple-ios16.0-simulator": 4, "aarch64-pc-windows-msvc": 5,
}
SEEDS = {
    "f53305e5a323337b8cd9c845fde25efbc2f52c1b7e30e831cd88f32004323a7a": "X",
    "358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db": "FRAMES",
}
WIDTH = {"bool": 1, "u8": 8, "u32": 32, "u64": 64}
TAGS = ("param", "const", "int.add.wrap", "int.sub.wrap", "int.mul.wrap",
        "bit.and", "bit.or", "bit.xor", "bit.not", "int.shl.checked",
        "int.shr.checked", "int.div.checked", "compare.eq", "compare.ne",
        "compare.lt", "compare.le", "compare.gt", "compare.ge", "select",
        "int.cast.wrap", "int.cast.checked")


def need(ok, message):
    if not ok:
        raise AssertionError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def frame(params, ops, returned):
    return (pack("<8sQQQ", b"HIAWRD01", params, len(ops)-params, returned) +
            b"".join(pack("<6Q", *row) for row in ops))


def serialize(core):
    """Mechanical relabeling of verified SSA. No machine hints or trap analysis."""
    doc = core.as_dict()
    need(doc["schema"] == "hepta.hia.program.v8" and core.structured_bytes is None,
         "expected a primitive Core input")
    fn, = doc["functions"]
    block, = fn["blocks"]
    params = block["params"]
    need(params == fn["params"] and block["term"]["op"] == "ret" and
         set(fn["effects"]) <= {"trap"}, "single straight-line scalar")
    positions = {v["name"]: i for i, v in enumerate(params)}
    rows = [(0, WIDTH[v["type"]], 0, 0, 0, 0) for v in params]
    for instruction in block["ops"]:
        op = instruction["op"]
        result, = instruction["out"]
        if op == "int.cast":
            op += "." + instruction["attrs"]["mode"]
        args = [positions[name] for name in instruction["args"]]
        literal = instruction["attrs"]["value"] if op == "const" else 0
        need(result["name"] not in positions and len(args) <= 3, "SSA row")
        positions[result["name"]] = len(rows)
        rows.append((TAGS.index(op), WIDTH[result["type"]], *args, *([0]*(3-len(args))), literal))
    result, = block["term"]["values"]
    declared, = fn["returns"]
    need(WIDTH[declared] == rows[positions[result]][1],
         "return width")
    return frame(len(params), rows, positions[result])


def package(packet, mode, symbol):
    return packet + pack("<QQ", mode, len(symbol)) + symbol.encode("ascii")


def change(packet, index, value):
    data = bytearray(packet)
    pack_into("<Q", data, 8*index, value)
    return bytes(data)


def negatives(inputs):
    gray = inputs["gray8"]
    yield "mode_zero", package(gray, 0, "gray8")
    yield "mode_unknown", package(gray, 7, "gray8")
    yield "missing_symbol", package(gray, 1, "")
    yield "too_long", package(gray, 2, "x"*97)
    yield "leading_digit", package(gray, 3, "2d")
    yield "leading_underscore", package(gray, 4, "_gray")
    yield "nul", package(gray, 5, "g\0ray")
    yield "punctuation", package(gray, 6, "g.ray")
    yield "reserved_main", package(gray, 5, "main")
    yield "reserved_start", package(gray, 6, "start")
    yield "extra_symbol", package(gray, 6, "gray8")+b"0"
    yield "short_symbol", package(gray, 2, "gray8")[:-1]
    yield "word_as_name", package(gray, 3, "gray8")[:-1]+b"\xff"
    yield "length_wrap", gray+pack("<QQ", 1, 2**64-1)+b"x"
    yield "invalid_ir_inside_object", package(change(gray, 4+6*6+5, 0), 1, "gray8")
    yield "empty", b""
    yield "short", gray[:31]
    yield "truncated", gray[:-1]
    yield "suffix", gray+b"\0"
    yield "no_value", frame(0, [], 0)
    yield "tag", change(gray, 4+6*2, 21)
    yield "return_bool", change(gray, 3, 2)
    yield "unknown_width", change(gray, 5, 16)
    yield "mismatched_operands", change(gray, 5, 64)
    yield "forward_edge", change(gray, 4+6*2+2, 3)
    yield "bad_select", change(gray, 4+6*3+2, 0)
    yield "wrong_minimum", change(gray, 4+6*2, 14)
    yield "zero_divisor", change(gray, 4+6*6+5, 0)
    yield "dynamic_divisor", change(gray, 4+6*7+3, 0)
    yield "unchecked_bound", change(gray, 4+6*8+2, 0)
    yield "shift_past_end", change(inputs["channel"], 4+6+5, 32)
    yield "shift_dynamic", change(inputs["channel"], 4+2*6+3, 0)
    yield "cast_predicate", change(gray, 4+6*8+2, 2)
    yield "unused_edge", change(gray, 4+6+2, 1)
    yield "extra_immediate", change(gray, 4+5, 7)
    yield "excess_literal", change(gray, 4+6+5, 2**32)
    definitions = [(1,32,0,0,0,i) for i in range(10)]
    uses = [(2,32,0,1,0,0)] + [(2,32,8+i,i,0,0) for i in range(2,10)]
    yield "ten_live", frame(0, definitions+uses, 18)
    yield "too_many_parameters", frame(7, [(0,32,0,0,0,0)]*7, 0)
    yield "too_many_ops", frame(0, [definitions[0]]*65, 64)
    # Stress all header and row fields of the four authored examples.
    for name in ("gray8", "channel", "invert", "weighted"):
        for i in range(len(inputs[name])//8):
            yield f"{name}_{i}", change(inputs[name], i, 2**64-1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", type=Path, required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--prove", action="store_true")
    args = parser.parse_args()
    path = HERE / "trial_windows.py"
    need(sys.platform == "linux" and not path.is_symlink() and digest(path.read_bytes()) == TRIAL,
         "Linux and reviewed driver required")
    reviewed = runpy.run_path(str(path))
    trial, matrix, win, arm, windows = reviewed["setup"](args.hepta.resolve(strict=True))
    from hepta.hia_agent_assembly import assemble_program

    raw = trial["checked"](HERE / "native_a64.hepta", EMITTER)
    seed = args.compiler.resolve(strict=True)
    seed_pin = digest(seed.read_bytes())
    need(seed_pin in SEEDS and os.access(seed, os.X_OK), "unrecognized compiler")
    target_windows, = [t for t, m in win["MACHINES"].items() if m == win["ARM64"]]
    targets = [t for t, b in win["word"]["targets"]().items() if b in win["word"]["ARM"]]
    targets.append(target_windows)
    need(len(targets) == 5 and set(targets) == set(MODES) and MODES[target_windows] == 5,
         "ARM target list")
    object_trace, object_total = sha256(), 0
    records, inputs, rejected, trace = [], {}, [], sha256()
    with TemporaryDirectory(prefix="hia-arm-word-") as tmp:
        def call(path, data):
            return subprocess.run([str(path)], input=data, capture_output=True, timeout=60,
                                  cwd=tmp, env={"LC_ALL":"C", "LANG":"C"})

        build = call(seed, raw)
        executable = build.stdout
        need(build.returncode == 0 and not build.stderr and executable[:4] == b"\x7fELF" and
             0 < len(executable) <= 1048576, ("build", build.returncode, build.stderr[:80]))
        need(digest(executable) == EXECUTABLE, ("emitter mismatch", digest(executable)))
        rebuilt = call(seed, raw)
        need(rebuilt.returncode == 0 and not rebuilt.stderr and rebuilt.stdout == executable and
             digest(seed.read_bytes()) == seed_pin, "repeat build or compiler identity")
        program = Path(tmp).resolve() / "emit"
        program.write_bytes(executable)
        program.chmod(0o500)
        need(program.read_bytes() == executable, "emitter identity")
        for name, source, pin, _ in reviewed["sources"](trial, matrix):
            core = assemble_program(source)
            need(pin is None or core.sha256 == pin, "Core pin")
            symbol = core.as_dict()["functions"][0]["name"]
            packet = serialize(core)
            inputs[name] = packet
            # Obtain raw text twice before calling any differential oracle.
            result = call(program, packet)
            again = call(program, packet)
            code = result.stdout
            need(result.returncode == again.returncode == 0 and not result.stderr and
                 not again.stderr and 0 < len(code) <= 4096 and len(code) % 4 == 0 and
                 code == again.stdout, ("native emit", name, result.returncode, len(code)))
            trace.update((digest(packet)+digest(code)+"\n").encode("ascii"))
            # No native packaging request contains text, relocations or file offsets.
            products = {}
            for mode in range(1, 7):
                request = package(packet, mode, symbol)
                answer = call(program, request)
                need(answer.returncode == 0 and not answer.stderr and 0 < len(answer.stdout) <= 8192,
                     ("native packaging", mode, name, answer.returncode))
                products[mode] = answer.stdout
                object_trace.update((digest(request)+digest(answer.stdout)+"\n").encode("ascii"))
                object_total += len(answer.stdout)
            objects = {}
            proof = None
            for target, mode in MODES.items():
                product = win["emit"](core, target=target)
                obj = products[mode]
                need(obj == product.object_bytes, (name, target, "object disagreement"))
                if target == target_windows:
                    need(products[6] == product.library_bytes and
                         windows["read_library"](products[6], symbol) == obj, (name, "library"))
                    extracted = windows["read_object"](obj, win["ARM64"], symbol)
                else:
                    extracted = arm["extract"](obj, target, symbol)
                need(code == extracted == product.text_bytes and product.target == target and
                     product.core_sha256 == core.sha256, (name, target, "raw text disagreement"))
                objects[target] = digest(obj)
                if args.prove and target == "aarch64-linux-android":
                    proof = arm["validate"](core, target, obj)
                    need(proof["result"] == "unsat" and proof["text_sha256"] == digest(code) and
                         proof["core_sha256"] == core.sha256, "SMT check")
            need(not args.prove or proof, "missing text check")
            records.append(dict(name=name, source_sha256=digest(source.encode()), core_sha256=core.sha256,
                                packet_bytes=len(packet), packet_sha256=digest(packet),
                                text_bytes=len(code), text_sha256=digest(code), proof=proof,
                                hia_objects_sha256=objects, hia_library_sha256=digest(products[6])))
        for name, data in negatives(inputs):
            result = call(program, data)
            need(result.returncode > 0 and result.stdout == result.stderr == b"",
                 (name, "expected explicit refusal", result.returncode, len(result.stdout)))
            rejected.append(dict(name=name, packet_sha256=digest(data), status=result.returncode))
        need(program.read_bytes() == executable and digest(seed.read_bytes()) == seed_pin,
             "compiler or emitter changed")
    need(object_trace.hexdigest() == OBJECT_TRACE and object_total == 110314,
         ("packaging trace", object_trace.hexdigest(), object_total))
    need(len(inputs) == len(records) == 42 and trace.hexdigest() == TRACE and len(rejected) == 265,
         ("fixture identity", trace.hexdigest(), len(rejected)))
    return dict(schema="hepta.experiment.native-word-a64.v1", compiler=SEEDS[seed_pin],
                compiler_sha256=seed_pin, emitter_source_sha256=EMITTER,
                emitter_executable_sha256=digest(executable), emitter_bytes=len(executable),
                fixture_driver_sha256=TRIAL, packet_text_trace_sha256=trace.hexdigest(),
                repeated_emissions=2*len(records), compared_sections=len(records)*len(targets),
                packet_bytes=sum(x["packet_bytes"] for x in records),
                text_bytes=sum(x["text_bytes"] for x in records),
                proved=sum(x["proof"] is not None for x in records),
                records=records, rejections=rejected, target_execution=False,
                native_object_packaging=True, hia_objects=5*len(records), hia_libraries=len(records),
                packaging_trace_sha256=object_trace.hexdigest(), packaged_bytes=object_total,
                device_accessed=False, deployment_authorized=False)


if __name__ == "__main__":
    print(json.dumps(main(), sort_keys=True, separators=(",", ":")))
