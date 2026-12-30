# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Rebuild the single ARM64 image, check all bytes, compile known inputs only."""
from collections import Counter
import json
from pathlib import Path
import runpy
from struct import unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import large
import pack
import route

SINGLE = "62241588a2a83d7dfbd499ef390cc79a622fe139983c95e8879c14369c4bbdff"
RECEIPT = "dac08e64d876f99c9e22bd01b6ca144598c5d4e141e66615c37d56bb526d8570"
LABELS = ("route", "nominal", "task", "admission", "version", "emit")
TOOLS = ("route", "enum", "lower", "admit", "version", "emit")


def bridge(chunks):
    # Independent BL displacement oracle. The assembler sees only labels,
    # zero-filled gaps and the separate reference source.
    src = (HERE/"bridge.S").read_text()
    for name, chunk in zip(LABELS,chunks,strict=True):
        src += f"\n{name}:\n    .space {len(chunk)}\n"
    obj = subprocess.check_output(["clang-21", "-target", "aarch64-linux-gnu", "-x", "assembler",
                                   "-c", "-", "-o", "-"], input=src.encode(), timeout=10)
    off, = unpack_from("<Q",obj,40)
    n, = unpack_from("<H",obj,60)
    sections = [unpack_from("<IIQQQQIIQQ",obj,off+64*i) for i in range(n)]
    large.need(not any(s[1] in (4,9) for s in sections), "unresolved glue")
    text, = [s for s in sections if s[1] == 1 and s[2] == 6]
    large.need(text[5] == 240 + sum(map(len,chunks)), "glue size")
    return obj[text[4]:text[4]+240]


def rebuild(root, prior, tools, region, work, old, c):
    ext, ref, cli = c.layout4.setup(root,region)
    env = {"PATH":"/usr/bin:/bin","LC_ALL":"C"}
    subprocess.run(["bash", HERE/"build.sh", region/"g3", tools, prior, work],
                   env=env, timeout=65, preexec_fn=c.limits, check=True)
    for name, src in (("large",large.source(root,ext,cli)),
                      ("route",route.source(root)),("pack",pack.source(root))):
        c.need(src == (HERE/(name+".hepta.inc")).read_bytes(), name)
        ordinary, text = ref(src)
        image = (work/name).read_bytes()
        expected = {"large": lambda: ordinary, "route": lambda: c.layout4.image4(cli,text),
                    "pack": lambda: large.image(cli,text)}[name]()
        c.need(image == expected, name + " model")
    old["build"](root,region,tools,work/"checked-emit",c)
    c.need((work/"emit").read_bytes() == (work/"checked-emit").read_bytes(), "emitter")
    inputs = [((work if key in ("route","emit") else tools)/key).read_bytes() for key in TOOLS]
    chunks = [im[8192:unpack_from("<Q",im,96)[0]] for im in inputs]
    glue = bridge(chunks)
    expected = large.image(cli,glue+b"".join(chunks),True)
    c.need(expected == c.pin(work/"hia-json",SINGLE), "single image")
    bundle = b"".join(inputs)
    for invalid in [bundle[:-1], bundle + b"0", b"X"+bundle[1:]]:
        c.arm(work/"pack",invalid,75)
    return dict(image=SINGLE, bytes=len(expected), bridge=c.digest(glue),
                components={label:dict(image=c.digest(item), body=c.digest(chunk), size=len(chunk))
                            for label,item,chunk in zip(LABELS,inputs,chunks,strict=True)})


def variants(data, old, run, c):
    from hepta.hia_agent_assembly import verify_program
    examples = {}
    for name, (before, after) in {
            "generic_owned_enum": (10,31), "partial_record": (17,142),
            "stored_loan_record": (91,217), "cooperative_task": (250,245),
            "composite_v2": (3000000,3000043)}.items():
        key, = [p for p in data if p.endswith("/"+name+".hepta")]
        doc = json.loads(data[key])
        doc["module"] = "fresh_"+name
        seq = [ins for fn in doc["functions"] for block in fn["blocks"] for ins in block["ops"]
               if ins["op"] == "const" and ins["attrs"]["value"] == before]
        c.need(seq, "no literal")
        seq[0]["attrs"]["value"] = after
        raw = json.dumps(doc).encode()
        expected = verify_program(doc).canonical_bytes
        actual = run(raw)
        c.need(actual == c.arm(old,expected) and actual != run(data[key]), "new literal")
        examples[name] = dict(source=c.digest(raw), object=c.digest(actual))
    return examples


def checks(data, run, c):
    simple = data["examples/hia_program/counter.hepta"]
    nominal = data["examples/hia_program/partial_record.hepta"]
    task = data["examples/hia_program/cooperative_task.hepta"]
    malformed = {
        "empty": b"", "truncated": simple[:-3], "wrong-op": simple.replace(b"int.add.checked",b"int.unknown"),
        "unknown-schema": simple.replace(b"program.v1",b"program.v0"),
        "escaped": simple.replace(b"counter",br"cou\u006eter"),
        "duplicate-schema": simple.replace(b"{",b'{"schema":"hepta.hia.program.v1",',1),
        "extra": simple+b"{}", "bad-nominal": nominal[:-4], "bad-task": task[:-4],
        "wrong-task": task.replace(b'"kind": "task"', b'"kind": "unknown"'),
        "core-limit": simple.ljust(262145), "nominal-limit": nominal.ljust(131073),
    }
    for tag, raw in malformed.items():
        c.need(raw not in (simple,nominal,task), tag)
        run(raw,75)
    c.need(run(simple.ljust(262144)) == run(simple), "limit")
    return {tag:c.digest(raw) for tag,raw in malformed.items()}


def replay(root, prior, core, matrix, region, tools, scratch):
    sys.path[:0] = [str(core), str(prior), str(root)]
    import compile_filters as c
    import check_json
    c.pin(prior/"verify.py","432670a8968bf504b805d36ceac582050ffd42cbbfb99f2215f0a5989fd4103a")
    previous = runpy.run_path(str(prior/"verify.py"))
    for file, stamp in previous["PRIOR"].items():
        c.pin(core/file,stamp)
    data = check_json.read_files(root,matrix,tools)
    receipts = json.loads(c.pin(prior/"results.json",RECEIPT))["cases"]
    work = scratch/"tools"
    build = rebuild(root,prior,tools,region,work,previous,c)

    def run(raw,status=0):
        return c.arm(work/"hia-json",raw,status)

    results = {}
    counts = Counter()
    for label, raw in sorted(data.items()):
        old = receipts[label]
        actual = run(raw)
        c.need(c.digest(raw) == old["input"] and c.digest(actual) == old["object"],label)
        results[label] = dict(source=c.digest(raw), object=c.digest(actual), protocol=old["protocol"])
        counts[old["protocol"]] += 1
    c.need(len(results) == 56, "closed corpus")
    fresh = variants(data,work/"checked-emit",run,c)
    return dict(build=build, examples=fresh, counts=counts, cases=results, controls=checks(data,run,c))


if __name__ == "__main__":
    paths = [Path(x).resolve(strict=True) for x in sys.argv[1:]]
    with TemporaryDirectory() as tmp:
        print(json.dumps(replay(*paths,Path(tmp)),indent=2,sort_keys=True))
