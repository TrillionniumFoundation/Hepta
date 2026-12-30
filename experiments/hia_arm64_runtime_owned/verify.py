# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Linux ARM64 compiler replay. Runtime output objects are only byte strings."""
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
from model_owned import upgraded
from types import SimpleNamespace
from struct import pack_into

PRIOR = "a205463c1726175bf79a9d542f647391330e995c80959ce4d881bbbfdb5734ed"
IMAGE = "c8c8f5eb3def409014dc6efef27197edbcb49a79613101066304f57e9025b5b9"
LEDGER = "2d6d5560eecd9f3007190f973bb1e84b0f4576fa07ad0ddf9dca3e1d4bd26317"
LARGE = (238,242,247,564)
LABELS = ("route", "nominal", "task", "admission", "version", "emit", "frontend", "assembler", "writer")


def bridge(chunks, large, location, size):
    # Independent BL displacement oracle. The assembler sees only labels,
    # zero-filled gaps and the separate reference source.
    src = (location/"bridge.S").read_text()
    for name, chunk in zip(LABELS,chunks,strict=True):
        src += f"\n{name}:\n    .space {len(chunk)}\n"
    obj = subprocess.check_output(["clang-21", "-target", "aarch64-linux-gnu", "-x", "assembler",
                                   "-c", "-", "-o", "-"], input=src.encode(), timeout=10)
    off, = unpack_from("<Q",obj,40)
    n, = unpack_from("<H",obj,60)
    sections = [unpack_from("<IIQQQQIIQQ",obj,off+64*i) for i in range(n)]
    large.need(not any(s[1] in (4,9) for s in sections), "unresolved glue")
    text, = [s for s in sections if s[1] == 1 and s[2] == 6]
    large.need(text[5] == size + sum(map(len,chunks)), "glue size")
    return obj[text[4]:text[4]+size]


def independent(typed,wide,c):
    path = typed/"a64.py"
    c.pin(path,"5476f84a37897c28b2cfb468bfb0fbae0a88caab5184058563c30652ba4e9bee")
    delta = c.pin(wide/"abi.patch","a4a3a739a14d4645fc0d762af4f7bfeaffb6a38926104fa3fa3bf0c47fee92b9")
    text = subprocess.check_output(["patch","-s","-F0","-o","-",path],input=delta,timeout=15)
    c.need(c.digest(text) == "b0dbb26b8422dcc0487b90016904bd49e734e536e30dec2d261f761b3dc888a3","oracle")

    def api(code):
        namespace = {}
        exec(code,namespace)
        return SimpleNamespace(**namespace)
    return api(text),api(upgraded(text.decode()))


def build(root,region,previous,old,work,owned,typed,wide,c):
    import boot_layout as large
    _,ref,cli = c.layout4.setup(root,region)
    c.pin(owned/"emit.py","7da5ef4837b643f5849a6a53be795690458625c79c298f9305ae953ba7999b30")
    c.pin(typed/"generate.py","91e958de950c1beaa7e946dfb40c079e402eff3e709d57e5b786ac1ed3fbb561")
    c.pin(wide/"expand.py","a8bbda03473ecb43884bfe2af717ed7b68f1ed609a6805fe31dc5882bbd43912")
    original = c.pin(old/"stream","593e98a85c72a1266181be7fe199f8dad5cea88c64bd62bbac0e965a76483e58")
    c.pin(old/"g3",PRIOR)
    sources = re.split(rb"(?<=\n)(?=hia-asm.v1 )",original)
    c.need(len(sources) == 9,"module count")
    sources[0] = route.source(root)
    sources[5] = subprocess.check_output(
        [sys.executable,"-IB",HERE/"extend_owned.py",root,owned,typed,wide],timeout=60)
    sources[8] = object_writer.source(root)
    data = b"".join(sources)
    subprocess.run(["bash",HERE/"build.sh",old,work],timeout=80,preexec_fn=c.limits,check=True,
                   env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
    c.need(data == (work/"stream").read_bytes(),"updated sources")
    parts = [ref(program)[1] for program in sources]
    middle = large.image(cli,bridge(parts,large,previous,568)+b"".join(parts),True)
    expected = bytearray(large.image(cli,bridge(parts,large,HERE,624)+b"".join(parts),True))
    # Reserve two scratch areas in zero-filled data, with one spare interval at the end.
    pack_into("<Q",expected,160,0x3c80000+(16 << 20)+65536-0x500000)
    c.need(middle == (work/"g0").read_bytes(),"intermediate")
    for i in range(1,4):
        c.need(c.pin(work/f"g{i}",IMAGE) == expected,"generation")
    return dict(prior=PRIOR,stream=c.digest(data),intermediate=c.digest(middle),
                fixed_point=[c.digest(expected)]*3,bytes=len(expected))


def nodes(value):
    if type(value) is dict:
        return 1+sum(nodes(v) for v in value.values())
    if type(value) is list:
        return 1+sum(nodes(v) for v in value)
    return 1


def inspect_new(data,exe,model,c,large):
    from hepta.hia_agent_assembly import assemble_program
    checked = assemble_program(data)
    doc = checked.as_dict()
    n = nodes(doc)
    slots = 2
    while slots < 3*n:
        slots *= 2
    arena = 128+24*slots+4096*40+120*n
    c.need(n <= 112000 and arena <= 32 << 20 and (n > 18000) == large,"arena")
    core = checked.canonical_bytes
    c.need(len(core) <= 1048576 and 64+56*n+len(core) <= 8388608,"decode")
    code,labels,symbols = model.statements(doc)
    expected = model.expected(model.clang_text(code,labels),symbols)
    actual = c.arm(exe,data)
    c.need(actual == expected,"all ELF bytes")
    return dict(core=c.digest(core),nodes=n,arena=arena,functions=len(symbols),
                instructions=len(code),object=c.digest(actual),bytes=len(actual))


def regression(params):
    import compile_filters as c
    exe,file,expected,want,size = params
    actual = c.arm(exe,c.pin(file,expected))
    c.need(c.digest(actual) == want and len(actual) == size,("regression",file))
    return size


def regress(rows):
    with ProcessPoolExecutor(max_workers=3,mp_context=get_context("fork")) as pool:
        return {"count":len(rows),"bytes":sum(pool.map(regression,rows))}


def fragment(prefix,full,c):
    from hepta.hia_agent_assembly import assemble_program
    c.need(full.startswith(prefix),"prefix")
    remainder = full[len(prefix):]
    def names(raw):
        return set(re.findall(rb"(?m)^fn (\w+)\(",raw))
    missing = set(re.findall(rb'"function":"(\w+)"',prefix))-names(prefix)
    c.need(missing and missing <= names(remainder),"fragment callees")
    try:
        assemble_program(prefix)
    except Exception as exc:
        c.need("E_HIA_CALL" in str(exc),"fragment reason")
    else:
        raise ValueError("incomplete fragment")
    c.need(assemble_program(prefix+remainder).canonical_bytes == assemble_program(full).canonical_bytes,"join")
    return dict(prefix=c.digest(prefix),suffix=c.digest(remainder),missing=len(missing),complete=c.digest(full))


def verify(root,base,extra,ledger,region,core,boot,single,typed,owned,wide,previous,old,tmp):
    sys.path[1:1] = [str(p) for p in (boot,core,typed,root)]
    import compile_filters as c
    c.pin(boot/"boot_layout.py","6b8ae2c992651528d31b1995602505f5fdd6a0568db69201f3e466abb832f060")
    c.pin(previous/"bridge.S","97d5a0e49fb8821d1ce5358c268ed37afa692a49757479070cea7d7e4545a3df")
    history = json.loads(c.pin(single/"results.json","eb82c01329aa63f038e86069c57a12992d14a3052b9625f3110888428a744725"))
    entries = list(map(json.loads,c.pin(ledger,LEDGER).splitlines()))
    c.need(len(entries) == 796,"ledger")
    work = tmp/"bin"
    builds = build(root,region,previous,old,work,owned,typed,wide,c)
    exe = work/"g3"
    simple,complex_abi = independent(typed,wide,c)
    files = [(base if i < 791 else extra)/entry["path"] for i,entry in enumerate(entries)]
    todo = [(exe,f,row["source"],row["object"],row["bytes"]) for f,row in zip(files,entries,strict=True)
            if "object" in row]
    c.need(len(todo) == 786,"prior corpus")

    def raw(i):
        return c.pin(files[i],entries[i]["source"])

    rejected = {}
    for i in [13,237,241]:
        c.arm(exe,raw(i),75)
        rejected[entries[i]["path"]] = entries[i]["rejected"]
    joins = {}
    sources = {}
    for i,j in [(237,238),(241,242)]:
        prefix,whole = raw(i),raw(j)
        joins[entries[i]["path"]] = fragment(prefix,whole,c)
        sources[j] = prefix + whole[len(prefix):]
    additions = {}
    for i in (5,11,12,*LARGE):
        entry = entries[i]
        data = sources[i] if i in sources else raw(i)
        c.need(c.digest(data) == entry["source"],"exact source")
        result = inspect_new(data,exe,complex_abi if i in LARGE else simple,c,i in LARGE)
        entry.pop("rejected")
        entry.update(result,check="owned" if i in LARGE else "extended")
        additions[entry["path"]] = result
    prior = regress(todo)
    tree = {r["path"]:r["source"] for r in map(json.loads,(region/"result.jsonl").read_bytes().splitlines())
            if r["group"] == "tree"}
    c.need(len(tree) == 570 and tree.keys() == history["cases"].keys(),"historical tree")
    original = regress([(exe,root/p,tree[p],v["object"],v["size"]) for p,v in history["cases"].items()])
    lines = b"".join((json.dumps(r,sort_keys=True,separators=(",",":"))+"\n").encode() for r in entries)
    passed = [r for r in entries if "object" in r]
    c.need(len(passed) == 793,"totals")
    return dict(build=builds,prior=prior,tree=original,additions=additions,rejected=rejected,joins=joins,
                runtime_bytes=sum(r["bytes"] for r in passed),runtime_pass=len(passed),
                runtime_functions=sum(r["functions"] for r in passed),
                previous=LEDGER,ledger=c.digest(lines),executed_runtime_objects=False),lines


if __name__ == "__main__":
    if len(sys.argv) not in (14,15):
        raise SystemExit("see README.md for the thirteen required inputs and optional ledger")
    paths = [Path(x).resolve(strict=True) for x in sys.argv[1:14]]
    with TemporaryDirectory() as folder:
        result, lines = verify(*paths,Path(folder))
    if len(sys.argv) == 15:
        with Path(sys.argv[14]).open("xb") as f:
            f.write(lines)
    print(json.dumps(result,indent=2,sort_keys=True))
