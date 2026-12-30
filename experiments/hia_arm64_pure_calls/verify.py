# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Fixed 13-program QEMU test. No provision for user objects or source."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
sys.path.insert(0, str(Path(__file__).resolve().parent))
from driver import digest, pin, need, link, measure, stimulus

HERE = Path(__file__).resolve().parent
LOCK = "6dd9722985aac3f0b065962d9e22405c843620d111810d863fc75a3291fee290"
ALLOWED = {"const", "compare.lt", "select", "call", "int.add.wrap", "int.sub.wrap", "bit.and"}


def adapted_text(reference, fn):
    """Reconstruct the older flow backend's single-block layout in assembly."""
    words = ["sub sp, sp, #576"]
    slots = {}

    def store(name, reg):
        need(name not in slots and len(slots) < 128, "definition")
        slots[name] = 64 + 4*len(slots)
        words.append(f"str w{reg}, [sp, #{slots[name]}]")

    for i, p in enumerate(fn["params"]):
        store(p["name"], i)
    block, = fn["blocks"]
    for op in block["ops"]:
        dest, = op["out"]
        for i, name in enumerate(op["args"]):
            words.append(f"ldr w{9+i}, [sp, #{slots[name]}]")
        if op["op"] == "const":
            n = op["attrs"]["value"]
            words.extend((f"movz w9, #{n & 65535}", f"movk w9, #{n >> 16}, lsl #16"))
        elif op["op"] == "compare.lt":
            words.extend(("cmp w9, w10", "cset w9, lo"))
        elif op["op"] == "select":
            words.extend(("cmp w9, #0", "csel w9, w10, w11, ne"))
        else:
            mnemonic = {"int.add.wrap": "add", "int.sub.wrap": "sub", "bit.and": "and"}[op["op"]]
            words.append(mnemonic+" w9, w9, w10")
        store(dest["name"], 9)
    output, = block["term"]["values"]
    words.extend((f"ldr w0, [sp, #{slots[output]}]", "add sp, sp, #576", "ret"))
    return reference.clang_text(words, {})


def audit(program, name, types, result):
    doc = program.as_dict()
    entry, = [f for f in doc["functions"] if f["name"] == name]
    need([p["type"] for p in entry["params"]] == types and entry["returns"] == [result], "ABI")
    for fn in doc["functions"]:
        block, = fn["blocks"]
        need(fn["effects"] == [] and block["term"]["op"] == "ret", "pure return")
        need(all(o["op"] in ALLOWED for o in block["ops"]), "unsupported arithmetic")
    return doc, entry


def plan(root, prior, core, matrix, region, tools, v2, extension, cross, work):
    pin(HERE/"caller.S", "2aad74ab31543848eb44bd8b90e0c774306de0a3d1ee05319b06c5e35c396f46")
    pin(HERE/"layout.ld", "29cbb4fcf5b5252859109e7216ed125cdeb3dc50b53ba5fb08ce32d3f46b39de")
    native = json.loads(pin(prior/"results.json", "dac08e64d876f99c9e22bd01b6ca144598c5d4e141e66615c37d56bb526d8570"))
    adapted = json.loads(pin(core/"numeric.json", "f95dd174a9774d5534b4cfa8777475c8eadc3da99a31a1a8440bb79d40e87a6b"))
    pin(prior/"verify.py", "432670a8968bf504b805d36ceac582050ffd42cbbfb99f2215f0a5989fd4103a")
    pin(prior/"owned_reference.py", "a28e4c0798a5a0efef19aefb035fe85513be28e4ffab626d125be89d847a1fe0")
    pin(core/"numeric.py", "43a4c556cac1b24ef44cb65ed9ff3948d888c78d49313b3eedd6513e798caea7")
    pin(core/"leaf_build.py", "84f74423fbf870f1a4011276d25b41c06bf7d1f6d2efe6e499d8bf0a8142ddaf")
    pin(cross, adapted["arm_cross"])
    sys.path[:0] = [str(prior), str(core), str(root)]
    import verify as old
    for name, wanted in old.PRIOR.items():
        pin(core/name, wanted)
    import numeric
    import check_json
    import compile_filters as c
    import owned_reference as reference
    from hepta.hia_agent_assembly import verify_program, assemble_program
    from hepta.hia_program_runtime import execute_program
    data = check_json.read_files(root, matrix, tools)
    old.build(root, region, tools, work/"emit", c)
    pin(work/"emit", native["compiler"])
    subprocess.run([sys.executable, "-IB", core/"leaf_build.py", root, region, v2, extension, work],
                   check=True, timeout=60)
    pin(work/"inline", adapted["inliner"])
    pin(work/"simple", adapted["simple"])
    cases = {}
    for i, (label, base) in enumerate(sorted(adapted["cases"].items())):
        raw = data[label]
        rec = native["cases"][label]
        need(digest(raw) == base["input"] == rec["input"] and rec["group"] == "pure", label)
        name = base["export"]
        types = base["inputs"]
        original = verify_program(json.loads(raw))
        doc, entry = audit(original, name, types, base["output"])
        private = "exports" not in doc
        need(private == (rec["binding"] == "local") and doc.get("exports", [name]) == [name], "exports")
        code, labels, symbols = reference.statements(doc)
        text = reference.clang_text(code, labels)
        a = c.arm(work/"emit", raw)
        need(digest(a) == rec["object"] and a == reference.expected(text, symbols), "native object")
        asm, info = check_json.compare_one(tools, raw, work/f"stage{i}")
        need(digest(asm) == base["text"] and info["pure"], "plain text")
        proposal = c.arm(work/("simple" if private else "inline"), asm)
        need(digest(proposal) == base["proposal"], "projection")
        numeric_program = assemble_program(proposal)
        out = base["actual_output"]
        other_name = base["symbol"]
        new, fn = audit(numeric_program, other_name, base["actual_inputs"], out)
        need(len(new["functions"]) == 1 and new["exports"] == [other_name], "single export")
        b = c.arm(cross, b"flow aarch64-unknown-linux-gnu\n"+proposal)
        need(digest(b) == base["objects"]["aarch64-unknown-linux-gnu"], "adapted object")
        old_text = adapted_text(reference, fn)

        vectors, math = numeric.cases(label)
        checks = []
        for full in vectors:
            low = tuple(x & 255 if t == "u8" else x for x,t in zip(full, types, strict=True))
            expected = math(*low)
            for program, symbol, args in ((original, name, low), (numeric_program, other_name, full)):
                observed = execute_program(program, symbol, args, max_steps=256)
                need(observed["status"] == "returned" and observed["result"] == expected, "VM and math")
            checks.append([full, low, expected])
        need(digest(json.dumps(checks).encode()) == base["measurements"], "fixed vectors")
        low_data = stimulus(types, base["output"], [(low,v) for _,low,v in checks])
        full_data = stimulus(base["actual_inputs"], out, [(x,v) for x,_,v in checks])
        path = work/str(i)
        path.mkdir()
        left = link(path/"original", a, text, name, private, low_data)
        right = link(path/"adapted", b, old_text, other_name, False, full_data)
        cases[label] = dict(source=digest(raw), binding=rec["binding"], entry=name, params=types,
                            result=base["output"], adapted_entry=other_name, adapted_params=base["actual_inputs"],
                            adapted_result=out, pairs=len(checks), projected=sum(x != y for x,y,_ in checks),
                            original=left, adapted=right)
    need(len(cases) == 13 and sum(r["pairs"] for r in cases.values()) == 2499, "fixed corpus")
    return cases


def replay(cases, work):
    table = {}
    for i, (name, row) in enumerate(sorted(cases.items())):
        table[name] = {kind:measure(work/str(i)/kind, row[kind]) for kind in ("original", "adapted")}
    return dict(cases=table, original_calls=sum(r["original"]["calls"] for r in table.values()),
                adapted_calls=sum(r["adapted"]["calls"] for r in table.values()), lock=LOCK,
                private=sum(r["binding"] == "local" for r in cases.values()), wrong_expectation=2*len(table))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan", action="store_true", help="link and check only, no sample execution")
    parser.add_argument("paths", type=Path, nargs=9)
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        rows = plan(*(p.resolve(strict=True) for p in args.paths), work)
        if not args.plan:
            need(json.loads(pin(HERE/"images.json", LOCK)) == rows, "fixed test images")
            rows = replay(rows, work)
        print(json.dumps(rows, indent=2, sort_keys=True))
