# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Measure arithmetic results by Core VM and by the bounded instruction models."""
from itertools import product
import json
from pathlib import Path
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_json import read_files, compare_one
from compile_filters import pin, digest, need, arm

RAW = "baca6faf64c4dc2e2f54681a255eb9bd735e20d56645d147586bb98a05e0807d"
EXE = "5fedc7d700e1609872d7c8b8b79e7e8f176b1ac6157af70e544ba2b4be6dea5d"
SIMPLE = "48075731b3b4f3e029b309ee29f2da6bb782fed686e2b40e14f1bbbdb00bc473"
BEFORE = "ce0033aa85eae8ea3e156427cdf3d62bfb3e7dba7d3460f3ea42dbdd332f25fd"
GRAPH = "d9fce718c1f750bd3161ef631349a60161786a6d4b788c7aa1a31c1ba5cca213"
CUTS = (0, 1, 2, 127, 128, 254, 255, 256, 257, 427465619, 427465620,
        427465621, 2**31-1, 2**31, 2**32-3, 2**32-2, 2**32-1)

FRESH = b"""hia-asm.v1 hepta.hia.program.v8 fresh_math
exports(twice)
fn twice(arg:u8) -> (u8) effects() entry(main)
block main(arg:u8)
  left:u8 = call(arg) {"function":"step"}
  right:u8 = call(left) {"function":"step"}
  both:u8 = int.add.wrap(left,right)
  ret(both)
end
fn step(x:u8) -> (u8) effects() entry(at)
block at(x:u8)
  scale:u8 = const() {"value":117}
  result:u8 = int.mul.wrap(x,scale)
  ret(result)
end
"""


def broken():
    for label, src, dst in [
        ("export", "exports(twice)", "exports(missing)"),
        ("unknown", '"step"', '"missing"'),
        ("cycle", '"step"', '"twice"'),
        ("argument", "call(arg)", "call(left)"),
        ("arity", "call(arg)", "call()"),
        ("parameter", "block main(arg:u8)", "block main(z:u8)"),
        ("mixed", "right:u8", "right:u32"),
        ("duplicate", "both:u8", "left:u8"),
        ("effect", "effects()", "effects(trap)"),
        ("range", "117", "256"),
        ("leading-zero", "117", "017"),
        ("unknown-op", "int.mul.wrap", "int.mul.checked"),
        ("version", "program.v8", "program.v1"),
        ("duplicate-fn", "fn step", "fn twice"),
        ("undefined", "ret(result)", "ret(other)"),
    ]:
        need(src.encode() in FRESH, label)
        yield label, FRESH.replace(src.encode(), dst.encode(), 1)
    yield "trailing", FRESH + b"abc"
    yield "unreachable", FRESH + FRESH[FRESH.index(b"fn step"):].replace(b"fn step", b"fn spare")
    yield "over-limit", FRESH + b" " * (8193 - len(FRESH))


def cases(label):
    name = Path(label).name.split(".")[0]
    if name == "baseline_k0":
        return [(x,) for x in CUTS], lambda x: 4
    if name == "constant_k32":
        return [(x,) for x in CUTS], lambda x: 1 if x < 427465620 else 4
    if name == "root_coin":
        return list(product(CUTS, repeat=2)), lambda x, k: 1 if x < k else 4
    if name in ("selected_u32_dead_literal", "selected_u32_bias"):
        return list(product(CUTS, repeat=2)), lambda x, y: (x + y) % 2**32
    if name == "source_static_calls_depth4_u8":
        return [()], lambda: 254
    if name == "source_static_calls_repeated_u8":
        return [()], lambda: 255
    all_bytes = [(x,) for x in sorted(set(range(256)) | set(CUTS))]
    if name == "fresh":
        return all_bytes, lambda x: (117*x + 117*117*x) % 256
    if name in ("scalar_calls_depth4", "source_calls_depth4_u8"):
        return all_bytes, lambda x: (x - 3) % 256
    if name == "source_calls_repeated_u8":
        return all_bytes, lambda x: (x + 2) % 256
    if name == "source_calls_depth4_u32":
        return all_bytes, lambda x: (x - 3) % 2**32
    if name in ("scalar_calls_repeated", "source_calls_repeated_u32"):
        return all_bytes, lambda x: (x + 2) % 2**32
    raise ValueError(name)


def run(root, matrix, folder, region, base, previous, extension, graphs, cross, comparator, work):
    data = read_files(root, matrix, folder)
    subprocess.run([sys.executable, "-IB", HERE/"leaf_build.py", root, region, previous, extension, work],
                   timeout=60, check=True)
    pin(work/"simple", BEFORE)
    pin(work/"inline", EXE)
    pin(graphs/"graph.py", GRAPH)
    pin(extension/"measure.py", "65a9c2e30d4bf4467e669d6698abb5767e28980c2b377cac7fd53e9ddaea73c3")
    sys.path[:0] = [str(extension), str(previous), str(base), str(root)] + [
        str(root/"experiments"/name) for name in ("hia_win64_source", "hia_win64_coff", "hia_portable_flow")]
    import measure
    for file in ("validate.py", "decode.py", "corpus.py"):
        pin(previous/file, measure.MACROS[file])
    import validate
    pin(base/"replay.py", validate.PREVIOUS)
    pin(base/"proof.py", validate.PROOF)
    # Extend only this isolated verifier process. Require exact declared
    # arity even when no incoming argument register may be read.
    import decode
    source = pin(previous/"decode.py", measure.MACROS["decode.py"]).decode()
    old = 'need(1 <= len(args) <= 6, "ABI")'
    new = 'need(len(fn["params"]) == len(args) <= 6, "ABI")'
    need(source.count(old) == 1, "expected decoder contract")
    scratch = {}
    exec(source.replace(old, new), scratch)
    decode.machine = scratch["machine"]
    import replay
    from proof import z
    from hepta.hia_agent_assembly import assemble_program, verify_program
    from hepta.hia_program_runtime import execute_program
    need(z.get_version_string() == "4.15.4", "solver")
    graph = runpy.run_path(str(graphs/"graph.py"))
    pin(cross, replay.A)
    pin(comparator, replay.X)
    commands = (["qemu-aarch64", cross], [comparator])
    front = (work/"inline", assemble_program(pin(HERE/"inline.hepta.inc", RAW)), None)
    simple = (work/"simple", assemble_program(pin(extension/"v1v2.hepta.inc", SIMPLE)), None)
    results = {}
    counterexamples = {}
    unmodified = 0
    for i, (label, raw) in enumerate([*data.items(), ("fresh", FRESH)]):
        if label == "fresh":
            original = assemble_program(raw)
            text = raw
        else:
            js = json.loads(raw)
            original = verify_program(js)
            if any(f["effects"] for f in original.as_dict()["functions"]):
                continue
            text, info = compare_one(folder, raw, work/str(i))
            need(info["pure"], "pure")
        doc = original.as_dict()
        entry = doc.get("exports", [doc["functions"][0]["name"]])[0]
        function, = [f for f in doc["functions"] if f["name"] == entry]
        types = [p["type"] for p in function["params"]]
        vectors, oracle = cases(label)
        multi = len(doc["functions"]) != 1
        # The unadapted canonical text cannot be credited as an object pass.
        if label != "fresh":
            for target in replay.TARGETS:
                frame = ("flow " + target + "\n").encode() + text
                arm(cross, frame, 2)
                unmodified += 1
        proposal, steps = measure.execute(front if multi else simple, text)
        adapted = assemble_program(proposal)
        if multi:
            report, proved = graph["equivalent"](text, proposal)
            need(proved is not None and report["action"] == "ProvedReturn", "graph")
            # A changed live literal must give a counterexample even for ().
            bad = proposal
            if label == "fresh":
                bad = bad.replace(b"const 117\n", b"const 118\n", 1)
            elif not types:
                bad = bad.replace(b"const 3\n", b"const 4\n", 1).replace(b"const 253\n", b"const 252\n", 1)
            if not types or label == "fresh":
                need(bad != proposal, "counterexample literal")
                record, proof = graph["equivalent"](text, bad)
                need(proof is None and record["action"] == "Reject", "unobserved error")
                # Avoid binding the report to a solver-specific witness.
                counterexamples[label] = dict(mutated=digest(bad), arity=len(record["arguments"]))
            args, _ = proved
            fn, = adapted.as_dict()["functions"]
            values, ret = validate.symbolic(fn, args)
            name = "abi_" + doc["module"] + "_from_" + ("_".join(types) or "void") + "_to_" + function["returns"][0]
            need(adapted.as_dict()["module"] == name, "type label")
        else:
            report, fn, args, values, ret = validate.semantics(text, proposal, vectors, oracle)
        checks = []
        for full in vectors:
            native = tuple(x & 255 if t == "u8" else x for x, t in zip(full, types, strict=True))
            want = oracle(*native)
            for program, symbol, argv in [(original, entry, native), (adapted, fn["name"], full)]:
                got = execute_program(program, symbol, argv, max_steps=256)
                need(got["status"] == "returned" and got["result"] == want, ("math", label, argv))
            checks.append([full, native, want])
        objects = validate.products(replay, commands, proposal, fn, args, values, ret)
        results[label] = dict(input=digest(raw), text=digest(text), export=entry, inputs=types,
                              output=function["returns"][0], proposal=digest(proposal), symbol=fn["name"],
                              actual_inputs=[p["type"] for p in fn["params"]], actual_output=fn["returns"][0],
                              inlined=report.get("calls", 0), frontend_vm_steps=steps, vectors=len(checks),
                              measurements=digest(json.dumps(checks).encode()),
                              objects={t: v["object"] for t, v in objects.items()})
    fresh = results.pop("fresh")
    need(len(results) == 13 and len(counterexamples) == 3 and unmodified == 78, "all pure examples")
    rejected = {}
    for name, packet in broken():
        _, rejected[name] = measure.execute(front, packet, True)
    return dict(inliner=EXE, simple=BEFORE, arm_cross=replay.A, comparator=replay.X, source_count=len(results),
                object_pairs=sum(len(v["objects"]) for v in results.values()),
                vectors=sum(v["vectors"] for v in results.values()),
                fresh=fresh, controls=rejected, cases=results, counterexamples=counterexamples,
                unadapted_arm64_flow_refusals=unmodified)


if __name__ == "__main__":
    with TemporaryDirectory() as name:
        args = [Path(s).resolve(strict=True) for s in sys.argv[1:]]
        print(json.dumps(run(*args, Path(name)), indent=2, sort_keys=True))
