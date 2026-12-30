# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Rebuild all nine components, compare entire images, check source-only fixed points."""
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import json
from pathlib import Path
from struct import unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import route
import boot_layout as large
import object_writer


LABELS = ("route", "nominal", "task", "admission", "version", "emit", "frontend", "assembler", "writer")
TOOLS = ("route", "enum", "lower", "admit", "version", "emit", "frontend", "assembler", "writer")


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
    large.need(text[5] == 552 + sum(map(len,chunks)), "glue size")
    return obj[text[4]:text[4]+552]


IMAGE = "546204ab1e9fbf7b5de595aa82f6ba0e28785c60a0dca564bafe13d729bb0e02"
HISTORY = "eb82c01329aa63f038e86069c57a12992d14a3052b9625f3110888428a744725"


# Make each module longer along a live path, and give its bound a new value.
# These derivatives are never executed.
CHANGES = (
    ("v5", "u64", 2, "add"),
    ("v5", "u64", 131072, "sub"),
    ("v5", "u64", 131072, "sub"),
    ("v43", "u64", 4294967293, "sub"),
    ("bound", "u8", 8, "sub"),
    ("v5", "u64", 4194304, "add"),
    ("v5", "u64", 65536, "add"),
    ("v5", "u64", 1048576, "add"),
    ("v5", "u64", 4194304, "add"),
)


def changed(src, change):
    var, kind, n, op = change
    needle = f'  {var}:{kind} = const() {{"value":{n}}}\n'
    replacement = (f'  oldvalue:{kind} = const() {{"value":{n}}}\n'
                   f'  deltaone:{kind} = const() {{"value":1}}\n'
                   f'  {var}:{kind} = int.{op}.wrap(oldvalue,deltaone)\n')
    if needle.encode() not in src or b"oldvalue:" in src or b"deltaone:" in src:
        raise ValueError("missing binding")
    return src.replace(needle.encode(),replacement.encode(),1)


def complete(chunks, cli):
    glue = bridge(chunks,large)
    return glue, large.image(cli,glue+b"".join(chunks),True)


def rebuild(root, region, source, frontend, emitter, work, c):
    ext, ref, cli = c.layout4.setup(root,region)
    expanded, delta = c.layout4.source(root,region,ext,cli)
    c.need(c.digest(expanded) == c.SOURCE, "builder source")
    c.need(delta == (Path(c.__file__).parent/"entry.patch").read_bytes(), "patch")
    builder_input = work.parent/"json4.hepta"
    builder_input.write_bytes(expanded)
    wide = large.source(root,ext,cli)
    c.need(wide == (HERE/"wide.hepta.inc").read_bytes(), "wide")
    route_input = route.source(root)
    emitter_input = object_writer.source(root)
    c.need(route_input == (HERE/"route.hepta.inc").read_bytes(), "route")
    c.need(emitter_input == (HERE/"writer.hepta.inc").read_bytes(), "writer")
    programs = [route_input]
    programs.extend((source/c.TOOLS[key]).read_bytes() for key in TOOLS[1:5])
    programs.extend([emitter.read_bytes(),frontend.read_bytes(),expanded,emitter_input])
    stream = b"".join(programs)
    env = {"PATH":"/usr/bin:/bin","LC_ALL":"C"}
    subprocess.run(["bash", HERE/"build.sh",region/"g3",builder_input,source,frontend,emitter,work],
                   env=env,timeout=100,preexec_fn=c.limits,check=True)
    c.need((work/"stream").read_bytes() == stream, "raw source stream")
    c.need(ref(wide)[0] == (work/"wide").read_bytes(), "wide model")
    parts, modules = [], []
    for name, src in zip(TOOLS,programs,strict=True):
        ordinary, text = ref(src)
        if name == "assembler":
            c.need(ordinary == c.pin(work/"builder",c.IMAGE), "builder model")
        if name == "writer":
            c.need(large.image(cli,text) == (work/"pack").read_bytes(), "cold packer")
        image = (work/name).read_bytes()
        c.need(c.layout4.image4(cli,text) == image, name+" model")
        parts.append(text)
        modules.append(image)
    glue, expected = complete(parts,cli)
    generations = []
    for i in range(4):
        data = c.pin(work/f"g{i}",IMAGE)
        c.need(data == expected,"complete image")
        generations.append({"generation":i,"image":c.digest(data),"bytes":len(data)})
    result = dict(input=c.digest(stream),input_bytes=len(stream),generations=generations,bridge=c.digest(glue),
                  components={key:dict(source=c.digest(src),image=c.digest(item),body=c.digest(chunk),size=len(chunk))
                              for key,src,item,chunk in zip(TOOLS,programs,modules,parts,strict=True)})
    exe = work/"g3"
    result["variants"] = {}
    for i, edit in enumerate(CHANGES):
        candidate = programs.copy()
        candidate[i] = changed(candidate[i],edit)
        newparts = parts.copy()
        newparts[i] = ref(candidate[i])[1]
        c.need(len(newparts[i]) > len(parts[i]), "program growth")
        moved, image = complete(newparts,cli)
        c.need((moved != glue) == (i+1 < len(parts)), "subsequent calls")
        changes = [offset for offset in range(0,len(glue),4)
                   if moved[offset:offset+4] != glue[offset:offset+4]]
        for offset in changes:
            before, = unpack_from("<I",glue,offset)
            after, = unpack_from("<I",moved,offset)
            c.need((before >> 26) == (after >> 26) == 37 and
                   4*(after-before) == len(newparts[i])-len(parts[i]), "BL delta")
        raw = b"".join(candidate)
        actual = c.arm(exe,raw)
        c.need(actual == image and image != expected, "variant "+TOOLS[i])
        result["variants"][TOOLS[i]] = dict(input=c.digest(raw),image=c.digest(actual),
                                            growth=len(newparts[i])-len(parts[i]),updated_calls=changes,
                                            body=c.digest(newparts[i]),expression=list(edit))
    c.need(len({v["image"] for v in result["variants"].values()}) == 9,"distinct outputs")
    result["rejected"] = {}
    bad = {"missing":b"".join(programs[:-1]), "extra":stream+programs[0],
           "no-final-lf":stream[:-1], "bad-op":stream.replace(b"buffer.len(",b"buffer.na(",1),
           "oversize-module":programs[0].ljust(1048577)+b"\n"+b"".join(programs[1:]),
           "wrong-dialect":stream.replace(b"hia-asm.v1",b"hia-asm.v2",1)}
    for key, data in bad.items():
        c.arm(exe,data,75)
        result["rejected"][key] = c.digest(data)
    bundle = b"".join(modules)
    for key,data in {"short":bundle[:-1],"magic":b"X"+bundle[1:],"extra":bundle+b"\0"}.items():
        c.arm(work/"pack",data,75)
        result["rejected"]["cold-"+key] = c.digest(data)
    return result


def one(params):
    import compile_filters as c
    path, source, exe, item = params
    obj = c.arm(exe,c.pin(path,source))
    c.need(c.digest(obj) == item["object"] and len(obj) == item["size"], path)
    return len(obj)


def replay(root, prior, core, region, source, frontend, emitter, scratch):
    sys.path[:0] = [str(core),str(root)]
    import compile_filters as c
    history = json.loads(c.pin(prior/"results.json",HISTORY))
    ledger = c.pin(region/"result.jsonl",c.layout4.PINS["result.jsonl"])
    tree = {r["path"]:r["source"] for r in map(json.loads,ledger.splitlines()) if r["group"] == "tree"}
    c.need(len(tree) == 570 and set(tree) == set(history["cases"]), "historical tree")
    work = scratch/"boot"
    result = rebuild(root,region,source,frontend,emitter,work,c)
    rows = [(root/p,tree[p],work/"g3",history["cases"][p]) for p in sorted(tree)]
    with ProcessPoolExecutor(max_workers=3,mp_context=get_context("spawn")) as pool:
        sizes = list(pool.map(one,rows))
    c.need(sum(sizes) == history["bytes"],"regression bytes")
    result["objects"] = dict(receipt=HISTORY,count=len(sizes),size=sum(sizes),groups=history["counts"])
    return result


if __name__ == "__main__":
    paths = [Path(x).resolve(strict=True) for x in sys.argv[1:]]
    with TemporaryDirectory() as tmp:
        print(json.dumps(replay(*paths,Path(tmp)),indent=2,sort_keys=True))
