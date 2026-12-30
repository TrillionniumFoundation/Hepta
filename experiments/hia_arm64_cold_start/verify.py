# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Offline checks. Only the digest-pinned original assembler is run in the guest."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from multiprocessing import get_context
from pathlib import Path
import resource
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import seed
from source import need, assemble, STREAM

IMAGE = "b10549c9e963ed4b03b514d6da76cb6024a6b234018d34fa391d7f58ccb4d910"
REGION = "bccb4b96002c5418bd3cb95cc5cb07977761613a3c58830b80f4661b5987db12"
TREE = "eb82c01329aa63f038e86069c57a12992d14a3052b9625f3110888428a744725"
BASE = "d547257cbf30a0320fb557f81177295ff2636edac62df4e50a08b5a7a517856b"
EXTRA = "14c40fa6f17e6e8925b04d8348e57b2c4c8ee555306521c4b68641577f5f8d7e"
RUNTIME = "ded3dab02a31689924cc2c9dac07c697f7faf59093cdc461469a680cbb73eae9"
ORDERED = "f8951adbea6097062a102ad6315b5156f3686673e8cb8a13e2da6843245a484b"
LABELS = ("route","nominal","task","admission","version","emit","frontend","assembler","writer")


def digest(data):
    return sha256(data).hexdigest()


def pin(path,key):
    data = path.read_bytes()
    need(digest(data) == key,("digest",path))
    return data


def limits():
    for key,n in ((resource.RLIMIT_CPU,20),(resource.RLIMIT_CORE,0),
                  (resource.RLIMIT_STACK,8<<20),(resource.RLIMIT_AS,2<<30)):
        resource.setrlimit(key,(n,n))


def guest(exe,data,rc=0):
    result = subprocess.run(["qemu-aarch64",exe],input=data,timeout=12,preexec_fn=limits,
                            capture_output=True,env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
    need(result.returncode == rc and not result.stderr and bool(result.stdout) == (rc == 0),
         ("guest",digest(data),result.returncode,result.stderr[:64]))
    return result.stdout


def cold(stream,tmp):
    need(digest(stream) == STREAM,"source")
    # Only this one Python file is staged. No history, HIA library or test
    # process state is imported by the fresh isolated interpreter.
    (tmp/"seed.py").write_bytes((HERE/"seed.py").read_bytes())
    result = subprocess.run([sys.executable,"-ISB","seed.py"],input=stream,capture_output=True,
                            timeout=35,cwd=tmp,env={"LC_ALL":"C"},preexec_fn=limits)
    need(result.returncode == 0 and not result.stderr,(result.returncode,result.stderr[:300]))
    original = result.stdout
    need(digest(original) == IMAGE and len(original) == 3014656,"first ELF")
    image = original
    generations = []
    for i in range(4):
        if i:
            image = guest(exe,stream)
        exe = tmp/f"g{i}"
        need(image == original,"complete image")
        with exe.open("xb") as fd:
            fd.write(image)
        pin(exe,IMAGE)
        exe.chmod(0o500)
        generations.append(digest(image))
    return exe,original,dict(bytes=len(original),source_bytes=len(stream),stream=STREAM,generations=generations)


def one(item):
    exe,path,src,expect,length = item
    out = guest(exe,pin(path,src),75 if expect == "-" else 0)
    if expect == "-":
        return "-",0
    value = digest(out)
    need((expect is None or value == expect) and (length is None or len(out) == length),path)
    need(out[:6] == b"\x7fELF\x02\x01" and out[16:20] == b"\x01\x00\xb7\x00","ARM64 ET_REL")
    return value,len(out)


def corpus(exe,root,base,extra,region,single,manifest,additions,ledger=None):
    tree = {r["path"]:r["source"] for r in map(json.loads,pin(region,REGION).splitlines())
            if r["group"] == "tree"}
    prior = json.loads(pin(single,TREE))["cases"]
    need(len(tree) == 570 and tree.keys() == prior.keys(),"Hepta cases")
    work = [(exe,root/p,tree[p],r["object"],r["size"]) for p,r in prior.items()]
    cases = [(p,key) for p,key,_ in map(json.loads,pin(manifest,BASE).splitlines())]
    need(len(cases) == 791,"Runtime base")
    cases.extend((p,key) for p,key in json.loads(pin(additions,EXTRA)))
    expected = [None]*796
    for i in (237,241):
        expected[i] = "-"
    if ledger:
        rows = list(map(json.loads,pin(ledger,RUNTIME).splitlines()))
        need([(r["path"],r["source"]) for r in rows] == cases,"ledger order")
        expected = [r.get("object","-") for r in rows]
    for i,((path,key),want) in enumerate(zip(cases,expected,strict=True)):
        work.append((exe,(base if i < 791 else extra)/path,key,want,None))
    with ProcessPoolExecutor(max_workers=3,mp_context=get_context("fork")) as pool:
        out = list(pool.map(one,work))
    hepta,runtime = out[:570],out[570:]
    ordered = digest("".join(key+"\n" for key,_ in runtime).encode())
    need(ordered == ORDERED and [i for i,(_,n) in enumerate(runtime) if not n] == [237,241],"Runtime results")
    def summary(entries):
        return dict(compiled=sum(n > 0 for _,n in entries),bytes=sum(n for _,n in entries),
                    distinct_objects=len({key for key,n in entries if n}))
    return dict(hepta=summary(hepta),runtime=summary(runtime),runtime_hashes=ordered,fragments=[237,241],
                executed_objects=False)


# Change a live bound or return code in each module, growing its body.
# Do not edit the startup and pack functions used by the layout interpreter.
CHANGES = [
    ("v5","u64",2,"add"),("v5","u64",131072,"sub"),("v5","u64",131072,"sub"),
    ("v43","u64",4294967293,"sub"),("bound","u8",8,"sub"),("v5","u64",33554432,"add"),
    ("v5","u64",65536,"add"),("v5","u64",1048576,"add"),("v40","u64",1048576,"sub"),
]


def differences(exe,stream,original):
    from struct import unpack_from
    parts = seed.split(stream)
    parsed = [seed.parse(p) for p in parts]
    bodies = [seed.encode(u) for u in parsed]
    start = unpack_from("<Q",original,96)[0]-sum(map(len,bodies))
    need(start == 8848 and original[start:start+sum(map(len,bodies))] == b"".join(bodies),"body layout")
    changes = {}
    for i,(label,(var,typ,number,op)) in enumerate(zip(LABELS,CHANGES,strict=True)):
        before = f'  {var}:{typ} = const() {{"value":{number}}}\n'
        after = (f'  savedword:{typ} = const() {{"value":{number}}}\n'
                 f'  changedby:{typ} = const() {{"value":1}}\n'
                 f'  {var}:{typ} = int.{op}.wrap(savedword,changedby)\n')
        trial = parts.copy()
        trial[i] = trial[i].replace(before.encode(),after.encode(),1)
        need(trial[i] != parts[i],"live binding")
        new = b"".join(trial)
        want = seed.build(new)
        actual = guest(exe,new)
        need(actual == want and want != original,("cold/native variant",label))
        growth = unpack_from("<Q",actual,96)[0]-unpack_from("<Q",original,96)[0]
        need(0 < growth < 512,"expression growth")
        begin = start+sum(map(len,bodies[:i]))
        end = begin+len(bodies[i])
        need(actual[start:begin] == original[start:begin] and
             actual[end+growth:] == original[end:-growth],"sibling bodies")
        moved = []
        for pos in range(8192,start,4):
            a,b = [unpack_from("<I",s,pos)[0] for s in (original,actual)]
            if a != b:
                need(a>>26 == b>>26 == 37 and 4*(b-a) == growth,"BL displacement")
                moved.append(pos)
        need(bool(moved) == (i != 8),"later modules")
        changes[label] = dict(stream=digest(new),image=digest(actual),growth=growth,relocations=moved)
    need(len({d["image"] for d in changes.values()}) == len(parts),"distinct")
    rejected = {}
    for kind,data in {"short":b"".join(parts[:-1]),"extra":stream+parts[0],
                      "no_lf":stream[:-1],"unknown_op":stream.replace(b"buffer.len(",b"buffer.na(",1),
                      "dialect":stream.replace(b"hia-asm.v1",b"hia-asm.v2",1),
                      "large":parts[0].ljust(1048577)+b"\n"+b"".join(parts[1:])}.items():
        guest(exe,data,75)
        rejected[kind] = digest(data)
    return dict(variants=changes,rejected=rejected,
                modules={k:dict(input=digest(raw),functions=len(unit),bytes=len(body),text=digest(body))
                         for k,raw,unit,body in zip(LABELS,parts,parsed,bodies,strict=True)})


def verify(root,base,extra,ledger=None):
    exp = root/"experiments"
    stream = assemble(root)
    with TemporaryDirectory() as directory:
        exe,original,build = cold(stream,Path(directory))
        tests = differences(exe,stream,original)
        totals = corpus(exe,root,base,extra,exp/"hia_arm64_regions/result.jsonl",
                        exp/"hia_arm64_source_single/results.json",exp/"hia_runtime_corpus/sources.jsonl",
                        exp/"hia_arm64_runtime_objects/extra.json",ledger)
    return dict(build=build,totals=totals,**tests)


if __name__ == "__main__":
    print(json.dumps(verify(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),indent=2,sort_keys=True))
