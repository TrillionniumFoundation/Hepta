# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Rebuild the single ARM64 image, check all bytes, compile known inputs only."""
from collections import Counter
import json
from pathlib import Path
from struct import unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import route
import pack
import object_writer
import private_symbols

LABELS = ("route", "nominal", "task", "admission", "version", "emit", "frontend", "assembler", "writer")
TOOLS = ("route", "enum", "lower", "admit", "version", "emit", "frontend", "builder", "writer")


def bridge(chunks, large):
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
    large.need(text[5] == 368 + sum(map(len,chunks)), "glue size")
    return obj[text[4]:text[4]+368]


def rebuild(root, region, tools, fusion, frontend, emitter, work, c):
    c.pin(fusion/"large.py","93d511d2556da857a842daa6e9fffbe8efc3691882d4f1de11cdef9c3d140823")
    import large
    ext, ref, cli = c.layout4.setup(root,region)
    env = {"PATH":"/usr/bin:/bin","LC_ALL":"C"}
    subprocess.run(["bash", HERE/"build.sh", region/"g3",tools,fusion,frontend,emitter,work],
                   env=env,timeout=80,preexec_fn=c.limits,check=True)
    sources = {"large":large.source(root,ext,cli), "route":route.source(root),
               "pack":pack.source(root), "writer":object_writer.source(root)}
    for name, src in sources.items():
        path = fusion if name == "large" else HERE
        c.need(src == (path/(name+".hepta.inc")).read_bytes(),name)
    sources["emit"] = emitter.read_bytes()
    sources["frontend"] = frontend.read_bytes()
    sources["builder"], _ = c.layout4.source(root,region,ext,cli)
    c.need(c.digest(sources["builder"]) == c.SOURCE,"region tool input")
    for name, src in sources.items():
        ordinary, text = ref(src)
        image = ((tools if name == "builder" else work)/name).read_bytes()
        if name in ("large","builder"):
            expected = ordinary
        elif name == "pack":
            expected = large.image(cli,text)
        else:
            expected = c.layout4.image4(cli,text)
        c.need(expected == image,name+" model")
    modules = [((work if key in sources and key != "builder" else tools)/key).read_bytes() for key in TOOLS]
    chunks = [im[8192:unpack_from("<Q",im,96)[0]] for im in modules]
    glue = bridge(chunks,large)
    image = large.image(cli,glue+b"".join(chunks),True)
    c.need(image == c.pin(work/"hia-as",private_symbols.IMAGE), "complete image")
    bundle = b"".join(modules)
    for invalid in (bundle[:-1], b"X"+bundle[1:], b"".join(modules[:-2]+modules[-2:][::-1])):
        c.arm(work/"pack",invalid,75)
    return dict(image=private_symbols.IMAGE, bytes=len(image), bridge=c.digest(glue),
                components={label:dict(image=c.digest(item),body=c.digest(chunk),size=len(chunk))
                            for label,item,chunk in zip(LABELS,modules,chunks,strict=True)})


def checks(root,region,work,c,reference):
    ledger = [json.loads(line) for line in (region/"result.jsonl").read_bytes().splitlines()]
    candidates = [r for r in ledger if r["group"] == "tree"]
    by_path = {r["path"]:r for r in candidates}

    def source(path):
        return c.pin(root/path,by_path[path]["source"])

    exe = work/"hia-as"
    name = "experiments/hia_v9_arm64/word.hepta"
    regular = source(name)
    fresh = regular.replace(b"fn transfer(",b"fn changed_name(")
    actual = c.arm(exe,fresh)
    private_symbols.check_private(fresh,actual,by_path[name],reference,c)
    c.need(actual != c.arm(exe,regular),"local name")
    v2 = source("experiments/hia_native_rewrite_proof/after.hepta")
    changed = v2.replace(b"shift",b"projected_offset").replace(b"const 51",b"const 139")
    from hepta.hia_agent_assembly import assemble_program
    graph = assemble_program(changed).as_dict()
    code, labels, symbols = reference.statements(graph)
    newer = c.arm(exe,changed)
    c.need(newer == reference.expected(reference.clang_text(code,labels),symbols),"fresh v2")
    basic = source("examples/hia_program/counter.hepta")
    task = source("examples/hia_recursive_chain/composite_v2.hepta")
    bad = {"empty":b"", "json-short":basic[:-5], "duplicate":basic+basic,
           "task-short":task[:-8], "typed-limit":basic.ljust(262145),
           "bad-assembly":v2.replace(b"const 51",b"const 257"),
           "unknown-mode":v2.replace(b"asm.v2",b"asm.v3"),
           "wrong-operation":regular.replace(b"buffer.store(",b"buffer.missing("),
           "no-return":regular.split(b"  ret(")[0],
           "missing-definition":v2.replace(b"ret(result)",b"ret(missing)")}
    for label, variant in bad.items():
        c.need(variant not in (task,basic,v2,regular),label)
        c.arm(exe,variant,75)
    return dict(negative={n:c.digest(v) for n,v in bad.items()},
                named_object=c.digest(actual), changed_scalar=c.digest(newer))


def replay(root, prior, core, region, tools, fusion, frontend, emitter, receipts, scratch):
    sys.path[:0] = [str(core),str(prior),str(fusion),str(root)]
    import compile_filters as c
    c.pin(prior/"owned_reference.py","a28e4c0798a5a0efef19aefb035fe85513be28e4ffab626d125be89d847a1fe0")
    import owned_reference
    history = json.loads(receipts.read_bytes())["cases"]
    columns = {p:[v["raw"],v["object"],v["functions"],v["bytes"],v["route"]] for p,v in history.items()}
    c.need(c.digest(json.dumps(columns,sort_keys=True).encode()) ==
           "9d221dd878b2ec9db15661c848daac6f16b221c62f704fef9af94211314ac503","113 references")
    work = scratch/"tools"
    build = rebuild(root,region,tools,fusion,frontend,emitter,work,c)
    exe = work/"hia-as"
    controls = checks(root,region,work,c,owned_reference)
    ledger = c.pin(region/"result.jsonl",c.layout4.PINS["result.jsonl"])
    tree = [r for r in map(json.loads,ledger.splitlines()) if r["group"] == "tree"]
    rejected = {r["path"]:r["source"] for r in tree if r["new"] != 0}
    c.need({p:v["raw"] for p,v in history.items()} == rejected,"complement")
    counts = Counter()
    results = {}
    for label, r in sorted(history.items()):
        obj = c.arm(exe,c.pin(root/label,r["raw"]))
        c.need(c.digest(obj) == r["object"] and len(obj) == r["bytes"],label)
        results[label] = dict(object=r["object"],functions=r["functions"],size=len(obj))
        counts[r["route"]] += 1
    private = private_symbols.regions(root,region,exe,c)
    c.need(len(private) == 457 and len(results) == 113 and not set(results).intersection(private),"partition")
    counts["three_buffer"] = len(private)
    results.update(private)
    c.need(len(results) == len(tree) == 570,"all inputs")
    return dict(build=build, counts=counts, controls=controls, cases=results,
                bytes=sum(r["size"] for r in results.values()), functions=sum(r["functions"] for r in results.values()))


if __name__ == "__main__":
    paths = [Path(x).resolve(strict=True) for x in sys.argv[1:]]
    with TemporaryDirectory() as tmp:
        print(json.dumps(replay(*paths,Path(tmp)),indent=2,sort_keys=True))
