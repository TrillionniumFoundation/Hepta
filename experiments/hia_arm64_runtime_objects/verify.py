# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Linux ARM64 compiler replay. Runtime output objects are only byte strings."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import json
from pathlib import Path
import re
from struct import unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import route
import object_writer
from model import reorder

PRIOR = "546204ab1e9fbf7b5de595aa82f6ba0e28785c60a0dca564bafe13d729bb0e02"
IMAGE = "a205463c1726175bf79a9d542f647391330e995c80959ce4d881bbbfdb5734ed"
MANIFEST = "d547257cbf30a0320fb557f81177295ff2636edac62df4e50a08b5a7a517856b"
EXTRA = "14c40fa6f17e6e8925b04d8348e57b2c4c8ee555306521c4b68641577f5f8d7e"
LABELS = ("route", "nominal", "task", "admission", "version", "emit", "frontend", "assembler", "writer")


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
    large.need(text[5] == 568 + sum(map(len,chunks)), "glue size")
    return obj[text[4]:text[4]+568]


def canonical_base(root,region,ext,cli,c):
    from types import SimpleNamespace
    g,base=ext.setup(root)
    patched=SimpleNamespace(**vars(g))
    patched.NAMES=g.once(g.NAMES,'id >= 192 or (ordinal == 0 and id != 0)','id >= 192')
    new=SimpleNamespace(**vars(ext))
    new.setup=lambda r:(patched,base)
    new.source=base.bind(ext.source,setup=new.setup)
    return c.layout4.source(root,region,new,cli)[0]


def build(root,region,old,work,c,ext,cli):
    import boot_layout as large
    import replay as prior
    original = c.pin(old/"stream","b03c564669cf516ac99300cf87e411877cc7a94cd3de4f10475e550cf7181d74")
    c.pin(old/"g3",PRIOR)
    programs = re.split(rb"(?<=\n)(?=hia-asm.v1 )",original)
    c.need(len(programs) == 9,"module count")
    programs[0] = route.source(root)
    programs[7] = canonical_base(root,region,ext,cli,c)
    programs[8] = object_writer.source(root)
    data = b"".join(programs)
    subprocess.run(["bash",HERE/"build.sh",old,work],timeout=80,preexec_fn=c.limits,check=True,
                   env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
    c.need(data == (work/"stream").read_bytes(),"updated sources")
    parts = [ref(program)[1] for program in programs]
    _, original_glue = prior.complete(parts,cli)
    expected = large.image(cli,bridge(parts,large)+b"".join(parts),True)
    c.need(original_glue == (work/"g0").read_bytes(),"intermediate")
    for i in range(1,4):
        c.need(c.pin(work/f"g{i}",IMAGE) == expected,"generation")
    return dict(prior=PRIOR,stream=c.digest(data),intermediate=c.digest(original_glue),
                fixed_point=[c.digest(expected)]*3,bytes=len(expected))


def inspect_one(item):
    import compile_filters as c
    import private_symbols as ps
    import a64
    from hepta.hia_agent_assembly import assemble_program
    path, file, expected, old, exe = item
    data = c.pin(file,expected)
    record = dict(path=path,source=expected)
    previous = c.arm(old,data,None)
    fresh = c.arm(exe,data,None)
    for response in (previous,fresh):
        c.need(not response.stderr and response.returncode in (0,75)
               and (response.returncode == 0) == bool(response.stdout),path)
    if previous.returncode == 0:
        c.need(fresh.stdout == previous.stdout,("regression",path))
    record["prior"] = previous.returncode
    if fresh.returncode:
        if b"program.fp64_words_research.v1" in data.splitlines()[0]:
            reason = "research-fp64"
        elif path.endswith("/resource-wrapper.hepta"):
            reason = "fragment"
        elif b"buffer.try_new(" in data:
            reason = "allocation"
        elif b"\nexports(" in data:
            reason = "scalar-arity"
        else:
            reason = "stack-and-edges"
        return dict(record,rejected=reason)
    obj = fresh.stdout
    record.update(object=c.digest(obj),bytes=len(obj))
    if not re.match(rb"fn [^(]+\(\w+:readbuf,\w+:mutbuf,\w+:mutbuf\) -> \(u32\)",data.splitlines()[1]):
        doc = assemble_program(data).as_dict()
        code, labels, symbols = a64.statements(doc)
        c.need(a64.expected(a64.clang_text(code,labels),symbols) == obj, ("typed",path))
        return dict(record,functions=len(symbols),check="typed")
    branch = "direct"
    source = data
    if previous.returncode != 0:
        if not data.splitlines()[1].startswith(b"fn f0("):
            branch = "first-function"
        else:
            doc = assemble_program(data)
            source = reorder(doc)
            functions = doc.as_dict()["functions"]
            first = any(f["entry"] != f["blocks"][0]["id"] for f in functions)
            sparse = any(int(x) >= 3520 for x in re.findall(rb"\bv([0-9]+)\b",data))
            branch = "entry" if first else ("large-id" if sparse else "formals")
            record["oracle_source"] = c.digest(source)
    _, text = ref(source)
    model = {"text_bytes":len(text),"text":c.digest(text)}
    count = ps.check_private(data,obj,model,a64,c)
    c.need(obj[64:64+len(text)] == text,("body",path))
    return dict(record,functions=count,check=branch)


def verify(root,base,extra,manifest,region,core,boot,single,typed,old,tmp):
    global ref
    sys.path[1:1] = [str(p) for p in (boot,core,single,typed,root)]
    import compile_filters as c
    c.pin(typed/"a64.py","5476f84a37897c28b2cfb468bfb0fbae0a88caab5184058563c30652ba4e9bee")
    c.pin(boot/"replay.py","b66e3625981be60b6126127884c9a05eeae566f4191e817e77309eea632e08de")
    c.pin(boot/"boot_layout.py","6b8ae2c992651528d31b1995602505f5fdd6a0568db69201f3e466abb832f060")
    c.pin(single/"private_symbols.py","0f133fae811fc02bf3a080ece6c9c9bcfb32b3bdaeed9d36325639730b03e81d")
    import replay as prior
    c.need(Path(prior.__file__).resolve() == boot/"replay.py", "prior model")
    ext, ref, cli = c.layout4.setup(root,region)
    entries = [(p,base/p,key) for p,key,_ in map(json.loads,c.pin(manifest,MANIFEST).splitlines())]
    c.need(len(entries) == 791, "base corpus")
    entries.extend((p,extra/p,key) for p,key in json.loads(c.pin(HERE/"extra.json",EXTRA)))
    c.need(len(entries) == len({p for p,_,_ in entries}) == 796,"corpus")
    work = tmp/"bin"
    build_record = build(root,region,old,work,c,ext,cli)
    tasks = [(p,f,key,old/"g3",work/"g3") for p,f,key in entries]
    with ProcessPoolExecutor(max_workers=3,mp_context=get_context("fork")) as pool:
        rows = list(pool.map(inspect_one,tasks))
    old_count = sum(row["prior"] == 0 for row in rows)
    passed = [row for row in rows if "object" in row]
    failed = {row["path"]:row["rejected"] for row in rows if "rejected" in row}
    c.need((old_count,len(passed),len(failed)) == (751,786,10),"totals")
    c.need(all("object" in r for r in rows[791:]),"additions")
    for i,j in ((237,238),(241,242)):
        fragment = c.pin(entries[i][1],entries[i][2])
        complete = c.pin(entries[j][1],entries[j][2])
        c.need(complete.startswith(fragment),"fragment prefix")
    ledger = b"".join((json.dumps(r,sort_keys=True,separators=(",",":"))+"\n").encode() for r in rows)
    return dict(build=build_record,base=MANIFEST,extra=EXTRA,prior_count=old_count,count=len(rows),
                passed=len(passed),distinct_inputs=len({r["source"] for r in passed}),
                distinct_objects=len({r["object"] for r in passed}),bytes=sum(r["bytes"] for r in passed),
                functions=sum(r["functions"] for r in passed),checks=Counter(r["check"] for r in passed),
                rejected=failed,ledger=c.digest(ledger),executed_runtime_objects=False),ledger


if __name__ == "__main__":
    paths = [Path(x).resolve(strict=True) for x in sys.argv[1:11]]
    if len(sys.argv) not in (11,12):
        raise SystemExit("see README.md for the ten required inputs and optional ledger")
    with TemporaryDirectory() as folder:
        result, lines = verify(*paths,Path(folder))
    if len(sys.argv) == 12:
        with Path(sys.argv[11]).open("xb") as f:
            f.write(lines)
    print(json.dumps(result,indent=2,sort_keys=True))
