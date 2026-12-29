# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independent, read-only checks on the HIA check-only experiment."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import runpy
import struct
import sys
from types import SimpleNamespace

import z3 as z


HERE = Path(__file__).resolve().parent
COMPANION = "d6ff40cae5da89e471f1074eeafdf2d2c9647a9c38a1acec7f8d0cf3a1d8581d"
REPLAY = "1231364bd208c4f9afe1cfa24a2dc2b37cfb6f1b67b1ae30c31d10b33a9df143"
MANIFEST = "d6d84293b289992404bea44e6ba0a29c53335e6cbf1246d5d167e33aa55e3cbf"
NATIVE = "9393c6ca9449230d9a69d8380c561883fb1f3af38935b3220847177dc1bb5a32"
SOURCES = {
    "admit": ("build/admit.v1", "d5dab2d184a06fd30528531117e588387d70ea0c2ad9c5206f18ce5ad786ce9f",
              "dce0dd29a128432552f0f17da80b35583a9df0ced962ed39c03df25ba9b33b32"),
    "before": ("build/before.probe", "ba2d49335c831a21099dc3f89599c74a4f10dcf07673f3a02090ed022b8e2492",
               "8209da211b6185bcaa9d7312ace87bd6dbb64a36c5ad9d47ab8695e8092103b3"),
    "after": ("build/after.probe", "71eee7f37cc75188c19ac7e055ef2e889b3911914fcb8c305d7de62716ab5fd8",
              "32228a31a3a91de94ccae58426fd2a49e89939ba4e91439ab6ae5b3af35b9978"),
}
BUFFERS = {"readbuf", "mutbuf"}


def need(test, label):
    if not test:
        raise ValueError(label)


def sha(raw):
    return sha256(raw).hexdigest()


def origins(doc, new):
    """Propagate possible entry-buffer origins to every buffer use."""
    blocks = {}
    origins = {}
    edges = []
    accesses = []
    for i, fn in enumerate(doc["functions"]):
        key = fn["name"]
        need(key == "f"+str(i) and fn["blocks"][0]["id"] == "b0", "numbered entry")
        for block in fn["blocks"]:
            label = key, block["id"]
            blocks[label] = block["params"]
            for p in block["params"]:
                if p["type"] in BUFFERS:
                    item = key, p["name"]
                    need(item not in origins, "unique buffer")
                    origins[item] = set()
            for op in block["ops"]:
                need(not any(res["type"] in BUFFERS for res in op["out"]), "no introduced buffers")
                if op["op"] == "call":
                    edges.append((key, op["args"], (op["attrs"]["function"], "b0")))
                elif op["op"].startswith("buffer."):
                    accesses.append((key, block["id"], op["op"], op["args"][0]))
            t = block["term"]
            if "values" in t:
                need(all((key, a) not in origins for a in t["values"]), "scalar return")
                continue
            for edge in ([t] if "target" in t else [t["then"], t["else"]]):
                edges.append((key, edge["args"], (key, edge["target"])))

    need([p["type"] for p in blocks["f0", "b0"]] == ["readbuf", "mutbuf", "mutbuf"],
         "three buffers")
    for name, role in zip(("v0", "v1", "v2"), ("input", "output", "work"), strict=True):
        origins["f0", name].add(role)
    links = []
    for key, args, target in edges:
        for a, p in zip(args, blocks[target], strict=True):
            need(((key, a) in origins) == (p["type"] in BUFFERS), "typed transfer")
            if p["type"] in BUFFERS:
                links.append(((key, a), (target[0], p["name"])))
    changed = True
    while changed:
        changed = False
        for src, dst in links:
            if not origins[src] <= origins[dst]:
                origins[dst].update(origins[src])
                changed = True
    need(all(origins.values()), "origin coverage")
    merged = [key for key, value in origins.items() if len(value) != 1]
    need(not merged if new else len(merged) == 6 and all(k == "f36" for k, _ in merged),
         "shared writer separation")
    actual = []
    for f, b, op, first in accesses:
        possible = origins[f, first]
        if op.startswith("buffer.store") or op == "buffer.fill_range":
            need("input" not in possible, "read-only input")
        if "output" in possible and op != "buffer.len":
            actual.append((f, b, op))
    echo = ("f0", "b67", "buffer.store")
    expected = [echo, ("f126", "b2", "buffer.load")] if new else [
        echo, ("f25", "b3", "buffer.store"), ("f26", "b2", "buffer.store"),
        ("f36", "b1", "buffer.store.u64.le"), ("f36", "b4", "buffer.store"),
        ("f45", "b14", "buffer.store")]
    need(actual == expected, "complete output accesses")
    targets = []
    for f, args, (g, b) in edges:
        if f != g and g in ("f36", "f126") and "output" in origins[f, args[0]]:
            targets.append((f, g))
    callers = ["f41", "f79", "f109", "f109", "f123"]
    if new:
        callers = ["f25", "f26"] + callers
    need(targets == [(k, "f126" if new else "f36") for k in callers], "output paths")
    counts = [len(blocks), len(origins), len(edges), len(accesses)]
    need(counts == ([1520, 2864, 3611, 206] if new else [1523, 2871, 3616, 207]), "coverage")
    return dict(blocks=len(blocks), buffer_values=len(origins), transfers=len(edges),
                buffer_transfers=len(links), buffer_ops=len(accesses), output_data_ops=actual,
                shared_buffer_values=len(merged))


def compare(a, b):
    """Bind the range proofs to the changed functions of both fixed Core documents."""
    old, new = a["functions"], b["functions"]
    need(len(old) == 126 and len(new) == 127 and new[-1]["name"] == "f126", "helper")
    need([i for i, fn in enumerate(old) if fn != new[i]] == [25, 26, 41, 45, 79, 109, 123],
         "changed functions")
    same_header = lambda fn: {k:v for k, v in fn.items() if k != "blocks"}
    for i, left in enumerate(old):
        need(same_header(left) == same_header(new[i]), "same signatures")
    index = lambda fn: {q["id"]: q for q in fn["blocks"]}
    widths = Counter()

    def check_pair(pair, width):
        literal, call = pair
        need(literal["op"] == "const" and literal["attrs"] == {"value": width}
             and call["op"] == "call" and call["attrs"] == {"function":"f126"}
             and literal["out"] == [{"name":call["args"][2], "type":"u64"}], "guard width")
        widths[width] += 1

    for i, label in [(41, "b5"), (79, "b1"), (109, "b1"), (123, "b21"), (25, "b3")]:
        x, y = index(old[i]), index(new[i])
        need([k for k in x if x[k] != y[k]] == [label] and x.keys() == y.keys(), "only call block")
        x, y = x[label], y[label]
        need(x["term"] == y["term"] and x["params"] == y["params"], "same edges")
        if i == 25:
            need([op["op"] for op in x["ops"]] == ["int.cast", "int.cast", "buffer.store"]
                 and y["ops"][1]["args"][:2] == ["v21","v25"], "single store")
            check_pair(y["ops"], 1)
            continue
        j = 0
        for op in x["ops"]:
            item = y["ops"][j]
            if item != op:
                check_pair(y["ops"][j:j+2], 8)
                j += 1
                item = y["ops"][j]
                need(op["op"] == "call" and op["attrs"] == {"function":"f36"} and
                     op["args"][:2] == item["args"][:2] and op["out"] == item["out"],
                     "same span and result")
            j += 1
        need(j == len(y["ops"]), "exact edit")
    block, = new[26]["blocks"]
    check_pair(block["ops"], 4)
    need(block["ops"][1]["args"][:2] == ["v0", "v1"] and
         block["term"]["values"] == ["v4"] and widths == {1:1, 4:1, 8:5}, "four-byte writer")
    a45, b45 = index(old[45]), index(new[45])
    need(a45.keys() - b45.keys() == {"b11","b13","b14"} and not b45.keys() - a45.keys()
         and [k for k in b45 if a45[k] != b45[k]] == ["b9"], "loop removed")
    need(not b45["b9"]["ops"] and a45["b9"]["params"] == b45["b9"]["params"]
         and all(a45["b9"]["term"]["else"][k] == b45["b9"]["term"][k]
                 for k in ("target", "args")), "same size update")
    need(a45["b9"]["ops"][0]["attrs"] == {"value":2} and
         a45["b14"]["ops"][-4]["attrs"] == {"value":8}, "writer phase and shift")
    return widths


def prove(doc):
    # Interpret the guard over all u64 offsets, bounded buffer sizes
    # and each width from the actual seven call sites.
    args = z.BitVecs("offset size width index", 64)
    pos, cap, n, i = args
    guard, yes, no = doc["functions"][126]["blocks"]
    env = {"v0": "output", "v1":pos, "v2":n}
    for op in guard["ops"]:
        a = [env[k] for k in op["args"]]
        kind = op["op"]
        if kind == "buffer.len":
            need(a == ["output"], "length origin")
            value = cap
        elif kind == "int.cast":
            need(op["attrs"] == {"mode":"wrap"} and op["out"][0]["type"] == "u64", "width")
            value, = a
        else:
            x, y = a
            value = {"compare.le":z.ULE, "int.sub.wrap":lambda x,y:x-y,
                     "bool.and":z.And}[kind](x,y)
        env[op["out"][0]["name"]] = value
    term = guard["term"]
    need(term["then"]["target"] == yes["id"] and term["else"]["target"] == no["id"]
         and term["else"]["args"] == ["v0","v3"], "range branches")
    need(yes["ops"][0]["attrs"] == {"value":0} and yes["term"]["values"] == ["v9"]
         and no["ops"][0]["op"] == "buffer.load" and no["ops"][0]["args"] == ["v10","v11"],
         "return zero or force the byte bounds trap")
    fits = env[term["cond"]]
    results = {}

    def check(name, claim, expected="unsat"):
        solver = z.Solver()
        solver.set(timeout=10000)
        solver.add(z.ULE(cap, 2**20), claim)
        result = str(solver.check())
        need(result == expected, name + " " + result)
        results[name] = result

    for width in (1, 4, 8):
        # Short spans in the old 8-byte helper fall back to byte stores.
        full = z.And(*[z.ULT(pos + k, cap) for k in range(width)])
        check("byte_ranges_"+str(width), z.And(n == width, fits != full))
    check("trap_address", z.ULT(env["v3"], cap))
    # The f45 body is reached only in phase 2 after both unsigned bounds
    # checks. Its checked shift by 8 is defined for every u64 value.
    loop = z.And(z.ULE(pos, cap), z.ULE(n, cap-pos), z.ULT(i, n))
    check("span_loop", z.And(loop, z.Or(z.UGE(pos+i, cap), z.ULT(pos+i, pos),
          z.ULE(i+1, i), z.UGT(i+1, n), z.ULT(pos+n, pos))))
    # A changed width or a missing first comparison is observably wrong.
    check("width_change", z.And(n == 4, fits, z.UGE(pos+4,cap)), "sat")
    check("wrapped_subtraction", z.And(n == 1, z.ULE(n,cap-pos), z.Not(fits)), "sat")
    return results


def proof(c, root, work):
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program

    manifest = c.read(work, "products.sha256", MANIFEST)
    products = {}
    for line in manifest.decode("ascii").splitlines():
        digest, path = line.split("  ", 1)
        need(path not in products, "unique file")
        products[path] = c.read(work, path, digest)
    old = products["input/previous.v1"]
    need(sha(old) == c.ADMIT and sha(products["input/selfhost.hepta"]) == c.ORIGINAL, "prior source")
    previous = assemble_program(old).as_dict()
    emitted = c.prove_gate(assemble_program(products["input/selfhost.hepta"]).as_dict(), previous)
    standalone, reference = c.references(root)
    units, images = {}, {}
    for label, (filename, pin, image) in SOURCES.items():
        data = products[filename]
        need(sha(data) == pin, filename)
        unit = assemble_program(data)
        doc = units[label] = unit.as_dict()
        text = reference(SimpleNamespace(doc=doc))
        blob = products["arm/"+label]
        need(standalone(text) == blob and sha(blob) == image, label + " reference ELF")
        images[label] = dict(image=sha(blob), core=unit.sha256, text=sha(text), text_bytes=len(text))
    current = units["admit"]
    bound = compare(previous, current)
    flow = [origins(previous, False), origins(current, True)]

    for label, base in (("before", previous), ("after", current)):
        probe = units[label]["functions"]
        need(probe[1:] == base["functions"][1:] and
             probe[0]["blocks"][:-1] == base["functions"][0]["blocks"][:-4], "paired probe")
        end = probe[0]["blocks"][-1]
        op, = end["ops"]
        need(end["id"] == "b65" and op["op"] == "const" and
             op["attrs"]["value"] == 0xffffffff and end["term"]["values"] == ["v560"],
             "stop before source copy")

    earlier = c.read(HERE, "admit_cli.receipts.txt", REPLAY).decode("ascii").splitlines()
    events = products["receipts.txt"].decode("ascii").splitlines()
    need(len(earlier) == 104 and len(events) == 122, "event count")
    replacements = dict.fromkeys(("arm/admit", "arm/again", "arm/regated"), SOURCES["admit"][2])
    replacements.update(dict.fromkeys(("x64/admit", "x64/again"), NATIVE))
    replacements.update(dict.fromkeys(("accepted/gate", "returned/gate.copy"), SOURCES["admit"][1]))
    for left, right in zip(earlier, events[:104], strict=True):
        cpu, role, src, dst, rc, pin = left.split()
        need(right.split() == [cpu, role, src, dst, rc, replacements.pop(dst, pin)], "prior schedule")
    need(not replacements, "all changed outputs")
    reads = iter(products["readbacks.txt"].decode("ascii").splitlines())
    scratch = []
    refusals = observations = 0
    for event in events:
        cpu, role, src, dst, rc, digest = event.split()
        need(src in products and sha(products[dst]) == digest, "actual input and output")
        if role == "admit" and rc == "0":
            need(products[dst] == products[src], "accepted bytes")
        if cpu == "x64":
            continue
        need(cpu == "a64", "architecture")
        image = products["arm/"+role]
        end, = struct.unpack_from("<Q", image, 96)
        text = image[8192:end]
        record = work / ("audit/" + dst.replace("/", "-") + ".record")
        need(record.is_file() and not record.is_symlink() and record.resolve().is_relative_to(work),
             "audit path")
        code, elapsed, same = struct.unpack("<QQQ", record.read_bytes())
        need(0 < elapsed <= 20_000_000_000 and same in (0, 1), "audit fields")
        need(next(reads).split() == [role, dst, str(len(text)), sha(text), sha(text), str(code), str(same)],
             "both text readbacks")
        if rc == "75":
            need(code == 0xffffffff and products[dst] == b"", "no publication")
            if role == "admit":
                need(same == 1, "unchanged scratch on rejected source")
                refusals += 1
        else:
            need(rc == "0" and code == len(products[dst]) > 0, "published size")
        if role in ("before", "after"):
            need(rc == "75" and same == int(role == "after"), "paired scratch")
            scratch.append(f"{role} {src} {same}")
        observations += 1
    need(next(reads, None) is None and refusals == 14, "full coverage")
    need(scratch == products["scratch.txt"].decode("ascii").splitlines() and len(scratch) == 14 and
         [line.split()[1] for line in scratch[:7]] == [line.split()[1] for line in scratch[7:]],
         "seven pairs")
    return dict(schema="hia.check_only.v1", z3=z.get_version_string(), new_image_executions=0,
                changed_outputs=7, unchanged_outputs=97, images=images, flow=flow, echo=emitted,
                width_counts=dict(bound), checks=prove(current), products_checked=len(products),
                observations=len(events), complete_arm_records=observations, scratch_pairs=7,
                unchanged_on_arm_refusal=refusals)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hepta", required=True, type=Path)
    parser.add_argument("--checked", required=True, type=Path)
    args = parser.parse_args()
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         z.get_version_string() == "4.15.4" and
         not any(k.startswith("HEPTA_") for k in os.environ), "clean Python -IB")
    helper = HERE / "prove_admit.py"
    need(not helper.is_symlink() and sha(helper.read_bytes()) == COMPANION, "helper identity")
    c = SimpleNamespace(**runpy.run_path(str(helper)))
    result = proof(c, args.hepta.resolve(strict=True), args.checked.resolve(strict=True))
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
