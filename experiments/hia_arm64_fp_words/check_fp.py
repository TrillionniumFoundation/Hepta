# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Replay with independent assembly, encodings and rational arithmetic."""
import json
from pathlib import Path
import re
from struct import pack_into
import subprocess
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
OLD = "c8c8f5eb3def409014dc6efef27197edbcb49a79613101066304f57e9025b5b9"
TEXT = "ce9c25d838834f831197d10aa032ceaf9e19561e4a14834646f09195bf31e33c"
INPUT = "fb1ebf6b20c72edef76240dd5058cc603719b0d653cb19fff1688af1e0e720aa"
LEDGER = "24f4e4842e4acafa180a5bdb3dc18c49760ee605de1f776683ba665afd212499"


def bootstrap(root,region,previous,old,work,c,v):
    import boot_layout as large
    _,ref,cli = c.layout4.setup(root,region)
    c.pin(old/"g3",OLD)
    original = c.pin(old/"stream",TEXT)
    sources = re.split(rb"(?<=\n)(?=hia-asm.v1 )",original)
    c.need(len(sources) == 9, "module count")
    for slot, name in [(0,"route"),(5,"emit"),(8,"writer")]:
        sources[slot] = (work/name).read_bytes()
    c.need(b"".join(sources) == (work/"stream").read_bytes(),"input concatenation")
    parts = [ref(program)[1] for program in sources]

    def image(location, size):
        raw = bytearray(large.image(cli, v.bridge(parts, large, location, size)+b"".join(parts), True))
        pack_into("<Q",raw,160,0x3c80000+(16 << 20)+65536-0x500000)
        return bytes(raw)

    return image(previous,624), image(HERE,656)



def model(typed,wide,c):
    # Work with named FP opcodes directly in the model so a wrap can never
    # produce FP arithmetic in the reference.
    path = typed/"a64.py"
    c.pin(path,"5476f84a37897c28b2cfb468bfb0fbae0a88caab5184058563c30652ba4e9bee")
    delta = c.pin(wide/"abi.patch","a4a3a739a14d4645fc0d762af4f7bfeaffb6a38926104fa3fa3bf0c47fee92b9")
    raw = subprocess.check_output(["patch","-s","-F0","-o","-",path],input=delta,timeout=15)
    c.need(c.digest(raw) == "b0dbb26b8422dcc0487b90016904bd49e734e536e30dec2d261f761b3dc888a3","model")
    body = raw.decode()
    at = '                if tag.startswith("compare."):'
    c.need(body.count(at) == 1,"insertion")
    source = body.replace(at, '''                if tag in {"f64.bits.add.rne","f64.bits.mul.rne"}:
                    mnemonic = "fadd" if tag == "f64.bits.add.rne" else "fmul"
                    op("mrs x2, fpcr", "mrs x3, fpsr", "msr fpcr, xzr", "msr fpsr, xzr",
                       "fmov d0, x0", "fmov d1, x1", mnemonic + " d0, d0, d1", "fmov x0, d0",
                       "msr fpsr, x3", "msr fpcr, x2")
                elif tag.startswith("compare."):''')
    namespace = {}
    exec(source,namespace)
    return SimpleNamespace(**namespace)


def compare(raw,exe,ref,c,research=True):
    from hepta.hia_agent_assembly import assemble_program
    renamed = (raw.replace(b"fp64_words_research.v1",b"v9")
                  .replace(b"f64.bits.mul.rne",b"int.mul.wrap")
                  .replace(b"f64.bits.add.rne",b"int.add.wrap"))
    doc = assemble_program(renamed).as_dict()
    fn, = doc["functions"]
    if research:
        doc["exports"] = [fn["name"]]
        for block in fn["blocks"]:
            for ins in block["ops"]:
                tag = ins["op"]
                if tag in ("int.mul.wrap", "int.add.wrap"):
                    ins["op"] = "f64.bits." + tag.split(".")[1] + ".rne"
    code,labels,symbols = ref.statements(doc)
    expected = ref.expected(ref.clang_text(code,labels),symbols)
    actual = c.arm(exe,raw)
    c.need(actual == expected,"entire object")
    return actual,dict(bytes=len(actual),object=c.digest(actual),source=c.digest(raw),blocks=len(fn["blocks"]),
                       instructions=len(code),fadd=code.count("fadd d0, d0, d1"),fmul=code.count("fmul d0, d0, d1"))


def exercise(root,work,actual,c):
    import runpy
    path = root/"experiments/hia_fp64_words/cases.py"
    c.pin(path,"40d4ade87fb88e8bb5f87c4f0e6f203c90e0f11c68d9e3758448ef3393ad00ce")
    records,stream = runpy.run_path(str(path))["stream"]()
    c.need(len(records) == 20,"case count")
    (work/"cases.bin").write_bytes(stream)
    (work/"verified.o").write_bytes(actual)
    subprocess.run(["clang-21","-target","aarch64-linux-gnu","-std=c11","-O2","-ffreestanding",
                    "-fno-stack-protector","-fno-builtin","-fno-vectorize","-fno-slp-vectorize","-Wall","-Wextra","-Werror",
                    "-c",HERE/"check.c","-o","checks.o"],cwd=work,check=True,timeout=12)
    subprocess.run(["ld.lld","-static","-e","_start","-o","numeric","checks.o","verified.o"],
                   cwd=work,check=True,timeout=12)
    c.need(c.arm(work/"numeric",b"") == b"","numeric output")
    return dict(synthetic=True,vectors=c.digest(stream),calls=16*len(records),
                compared_bytes=16*sum(len(out) for _,(_,out,_) in records),
                cases={name:status for name,(_,_,status) in records})

def controls(raw,exe,ref,c):
    alternate = raw.replace(b"residual85_f64_alpha1_v1",b"another_module")
    other,renamed = compare(alternate,exe,ref,c)
    altered,substitution = compare(raw.replace(b"f64.bits.mul.rne",b"f64.bits.add.rne",1),exe,ref,c)
    c.need(renamed["fmul"] == 2 and renamed["fadd"] == 3 and other != altered,"rename")
    c.need(substitution["fmul"] == 1 and substitution["fadd"] == 4,"swap")
    plain = raw.replace(b"fp64_words_research.v1",b"v9")
    ints = plain.replace(b"f64.bits.mul.rne",b"int.mul.wrap").replace(b"f64.bits.add.rne",b"int.add.wrap")
    _,standard = compare(ints,exe,ref,c,False)
    c.need(standard["fmul"] == standard["fadd"] == 0,"ordinary integer path")
    rejected = {
        "ordinary":plain,
        "schema":raw.replace(b"fp64_words_research.v1",b"fp64_words_research.v2"),
        "wrap_mul":raw.replace(b"f64.bits.mul.rne",b"int.mul.wrap",1),
        "wrap_add":raw.replace(b"f64.bits.add.rne",b"int.add.wrap",1),
        "unknown_rounding":raw.replace(b".rne(",b".rtz(",1),
        "unlisted":raw.replace(b"bit.xor(",b"bit.or(",1),
        "arity":raw.replace(b"v255,v263)",b"v255)"),
        "limit":raw.ljust(65537,b" "),
        "unsigned_kind":raw.replace(b"v264:u64",b"v264:u32"),
        "signature":raw.replace(b"v1:readbuf",b"v1:mutbuf"),
    }
    for name, data in rejected.items():
        c.need(data != raw,name)
        c.arm(exe,data,75)
    return dict(renamed=renamed,substitution=substitution,ordinary=standard,rejected=sorted(rejected))


def repeat(root,base,extra,ledger,region,single,exe,rate,c,v):
    entries = list(map(json.loads,c.pin(ledger,LEDGER).splitlines()))
    c.need(len(entries) == 796,"ledger")
    history = json.loads(c.pin(single/"results.json","eb82c01329aa63f038e86069c57a12992d14a3052b9625f3110888428a744725"))
    files = [(base if i < 791 else extra)/entry["path"] for i,entry in enumerate(entries)]
    todo = [(exe,f,row["source"],row["object"],row["bytes"]) for f,row in zip(files,entries,strict=True)
            if "object" in row]
    c.need([i for i,e in enumerate(entries) if "object" not in e] == [13,237,241],"prior gaps")
    c.need(rate["source"] == entries[13]["source"] == INPUT,"new entry")
    for i in [237,241]:
        c.arm(exe,c.pin(files[i],entries[i]["source"]),75)
    old = v.regress(todo)
    tree = {r["path"]:r["source"] for r in map(json.loads,(region/"result.jsonl").read_bytes().splitlines())
            if r["group"] == "tree"}
    c.need(len(tree) == 570 and tree.keys() == history["cases"].keys(),"historical tree")
    original = v.regress([(exe,root/p,tree[p],r["object"],r["size"]) for p,r in history["cases"].items()])
    entries[13].pop("rejected")
    entries[13].update(rate,functions=1,check="research-fp64")
    lines = b"".join((json.dumps(r,sort_keys=True,separators=(",",":"))+"\n").encode() for r in entries)
    return dict(tree=original,prior=old,previous=LEDGER,ledger=c.digest(lines),fragments=[237,241],
                runtime_bytes=old["bytes"]+rate["bytes"],runtime_pass=old["count"]+1,
                runtime_functions=sum(r.get("functions",0) for r in entries)),lines


def proved_sequences(actual,stats,c):
    import os
    from struct import unpack_from
    output = subprocess.check_output([os.getenv("LEAN","lean"),"--run",HERE/"State.lean"],timeout=60)
    add,mul = map(json.loads,output.splitlines())
    c.need(len(add) == len(mul) == 10 and add[6] != mul[6],"Lean sequences")
    words = list(unpack_from(f'<{stats["instructions"]}I',actual,64))
    sites = {"add":[],"mul":[]}
    for i,word in enumerate(words):
        if word in (add[6],mul[6]):
            kind = "add" if word == add[6] else "mul"
            c.need(i >= 6 and words[i-6:i+4] == (add if kind == "add" else mul),
                   "word sequence in .text")
            sites[kind].append(i*4)
    c.need(len(sites["add"]) == 3 and len(sites["mul"]) == 2,"count")
    return sites


def validate(root,region,core,boot,prev,old,work,typed,wide,owned,base,extra,ledger,single,tmp):
    sys.path[:0] = [str(p) for p in (prev,boot,core,root)]
    import compile_filters as c
    c.pin(prev/"verify.py","c56ff220a606d90c571b20a1b633e3d97cacf7eceed80e554681fad434aed332")
    c.pin(prev/"bridge.S","125ca77ddfa87f1b73ed6214de866db880152c6f61dde3bd52bfa821ea4ebe3e")
    c.pin(boot/"boot_layout.py","6b8ae2c992651528d31b1995602505f5fdd6a0568db69201f3e466abb832f060")
    import verify as v
    stream = c.pin(work/"stream","6b3ad47a5b29f09e631378eb501c1185c132f5c8f9df2fe0dc7617bba68a443a")
    subprocess.run([sys.executable,"-IB",HERE/"generate_fp.py",root,prev,owned,typed,wide,tmp],
                   check=True,timeout=90)
    for name in ("route","emit","writer"):
        c.need((tmp/name).read_bytes() == (work/name).read_bytes(),name)
    middle,final = bootstrap(root,region,prev,old,work,c,v)
    c.need(middle == (work/"g0").read_bytes(),"intermediate")
    c.need(c.digest(final) == "b10549c9e963ed4b03b514d6da76cb6024a6b234018d34fa391d7f58ccb4d910","image")
    for i in range(1,4):
        c.need((work/f"g{i}").read_bytes() == final,"generation")
    exe = work/"g3"
    c.need(c.arm(exe,stream) == final, "independent fourth generation")
    path = json.loads(c.pin(ledger,LEDGER).splitlines()[13])["path"]
    raw = c.pin(base/path,INPUT)
    ref = model(typed,wide,c)
    data,stats = compare(raw,exe,ref,c)
    c.need(stats["object"] == "4914291fe312cee368597f8f2c36d72ce0e9046030e55e428453283807b32a04",
           "reviewed arithmetic")
    cases = exercise(root,tmp,data,c)
    cases['proved_sequence_offsets'] = proved_sequences(data,stats,c)
    probes = controls(raw,exe,ref,c)
    totals,lines = repeat(root,base,extra,ledger,region,single,exe,stats,c,v)
    build = dict(prior=OLD,stream=c.digest(stream),input_bytes=len(stream),intermediate=c.digest(middle),
                 fixed_point=[c.digest(final)]*4,bytes=len(final))
    return dict(build=build,totals=totals,source=path,numeric=stats,tests=cases,controls=probes),lines


if __name__ == "__main__":
    from tempfile import TemporaryDirectory
    if len(sys.argv) not in (15,16):
        raise SystemExit("see README.md for fourteen inputs and optional new ledger")
    paths = [Path(x).resolve(strict=True) for x in sys.argv[1:15]]
    with TemporaryDirectory() as folder:
        result,lines = validate(*paths,Path(folder))
    if len(sys.argv) == 16:
        with Path(sys.argv[15]).open("xb") as f:
            f.write(lines)
    print(json.dumps(result,indent=2,sort_keys=True))
