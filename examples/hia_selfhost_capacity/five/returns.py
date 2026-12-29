# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Exercise ordered return tuples using fixed, deterministic HIA programs."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0,str(Path.cwd()))
from hepta.hia_agent_assembly import assemble_program,render_assembly
from hepta.hia_program import verify_program

OLD = "358139bfd33e803577c05c7913ccf1304984b3a7901862955a35ba9caecc29db"
NEW = "bc77b175d36434fd7662cb6e20e3a2136b0ac9c24658d3eb5e57ea397081b4d0"
WIDTH = {"u8":8,"u32":32,"u64":64,"usize":64}
VECTORS = (0,1,7,127,255,256,0x80000000,0xffffffff,0x100000000,0x123456789abcdef,2**63,2**64-1)


def digest(b):
    return sha256(b).hexdigest()


def need(ok,why):
    if not ok:
        raise ValueError(why)


def generate(types,nested,reverse):
    n = len(types)
    signature = ",".join(types)
    names = ",".join(f"x{i}:{t}" for i,t in enumerate(types))
    out = ["hia-asm.v2 hepta.hia.program.v9 selfhost_exec",
           "fn main(s:readbuf,d:mutbuf,w:mutbuf) -> (u32) effects(read,write,trap) entry(begin)",
           "block begin(*)","  zero:usize = const 0","  arg:u64 = buffer.load.u64.le(s,zero)",
           f"  {names} = call {'mirror' if nested else 'values'}(arg)"]
    # Keep the results of one call live through another call.
    if nested:
        extra = ",".join(f"y{i}:{t}" for i,t in enumerate(types))
        out.extend(["  step:u64 = const 9","  other:u64 = int.add.wrap(arg,step)",
                    f"  {extra} = call values(other)"])
    for k,t in enumerate(types*(2 if nested else 1)):
        src = ("x" if k<n else "y")+str(k%n)
        if t=="bool":
            out.extend([f"  yes{k}:u64 = const 1",f"  no{k}:u64 = const 0",
                        f"  v{k}:u64 = select({src},yes{k},no{k})"])
            src = f"v{k}"
        elif t!="u64":
            out.append(f'  v{k}:u64 = int.cast({src}) {{"mode":"wrap"}}')
            src = f"v{k}"
        out.extend([f"  at{k}:usize = const {8*k}",f"  _ = buffer.store.u64.le(d,at{k},{src})"])
    out.extend([f"  size:u32 = const {8*n*(1+int(nested))}","  ret(size)","end"])
    order = list(range(n))
    if nested:
        out.extend([f"fn mirror(a:u64) -> ({signature}) effects() entry(m)",
                    "block m(*)",f"  {names} = call values(a)"])
        # Only permute equal types. Do not insert an implicit cast.
        if reverse:
            for t in sorted(set(types)):
                same = [i for i,v in enumerate(types) if v==t]
                for i,j in zip(same,same[::-1]):
                    order[i] = j
        out.extend(["  ret("+",".join("x"+str(i) for i in order)+")","end"])
    out.extend([f"fn values(b:u64) -> ({signature}) effects() entry(v)","block v(*)"])
    for i,t in enumerate(types):
        out.append(f"  k{i}:u64 = const {i*67+3}")
        if t=="bool":
            out.append(f"  t{i}:bool = compare.lt(b,k{i})")
        else:
            dst = ("t" if t=="u64" else "wide")+str(i)
            out.append(f"  {dst}:u64 = int.add.wrap(b,k{i})")
            if t!="u64":
                out.append(f'  t{i}:{t} = int.cast({dst}) {{"mode":"wrap"}}')
    out.extend(["  ret("+",".join("t"+str(i) for i in range(n))+")","end",""])
    return "\n".join(out).encode(),order


def expected(types,x,nested,order):
    def words(a):
        return [int(a<i*67+3) if t=="bool" else (a+i*67+3)%(1<<WIDTH[t])
                for i,t in enumerate(types)]
    original = words(x)
    result = [original[i] for i in order]
    if nested:
        result.extend(words((x+9)%(1<<64)))
    return b"".join(struct.pack("<Q",v) for v in result)


def run(tool,src,code):
    r = subprocess.run([tool],input=src,env={"PATH":""},timeout=30,capture_output=True)
    need(r.returncode==code and not r.stderr and bool(r.stdout)==(code==0),
         (tool.name,code,r.returncode,len(r.stdout),r.stderr[:100]))
    return r.stdout


def trial(base,compiler,d,types,nested,reverse):
    source,order = generate(types,nested,reverse)
    checked = assemble_program(source)
    core = checked.canonical_bytes
    v1 = render_assembly(checked.as_dict()).encode()
    need(verify_program(core).canonical_bytes==assemble_program(v1).canonical_bytes==core,"roundtrip")
    need(v1.startswith(b"hia-asm.v1 "),"v1")
    data = [source,v1,core]
    n = len(types)
    old = [run(base,s,0 if n<=3 else 2) for s in data]
    new = [run(compiler,s,0 if n<=5 else 2) for s in data]
    need(len(set(old))==len(set(new))==1 and (n>3 or old[0]==new[0]),"frontend products")
    outputs = []
    if new[0]:
        tool = d/"test"
        with tool.open("xb") as f:
            f.write(new[0])
        tool.chmod(0o500)
        for x in VECTORS:
            observed = run(tool,struct.pack("<Q",x),0)
            need(observed==expected(types,x,nested,order),(types,nested,reverse,x,observed.hex()))
            outputs.append(observed)
        tool.unlink()
    return [types,nested,reverse,digest(core),digest(new[0]),len(new[0]),digest(b"".join(outputs)),len(outputs)]


def main(base,compiler):
    need(digest(base.read_bytes())==OLD and digest(compiler.read_bytes())==NEW,"compiler")
    shapes = [[t]*n for t in WIDTH for n in range(1,7)]
    shapes += [["bool","usize","usize","usize"],["u8","bool","u32","u64","usize"],
               ["u64","usize","u8","u64","bool"],["bool","bool","u32","bool","bool","usize"]]
    with TemporaryDirectory() as folder:
        rows = [trial(base,compiler,Path(folder),types,nested,reverse) for types in shapes
                for nested,reverse in ((False,False),(True,False),(True,True))]
    return dict(schema="hepta.hia.five.scalar.v1",parent=OLD,compiler=NEW,programs=len(rows),
                old_accept=sum(len(t[0])<=3 for t in rows),new_accept=sum(len(t[0])<=5 for t in rows),
                held=sum(len(t[0])>5 for t in rows),native_calls=sum(t[7] for t in rows),
                compiles=6*len(rows),examples=[rows[i] for i in (55,74,77)],
                ordered=digest(json.dumps(rows,separators=(",",":")).encode()))


if __name__=="__main__":
    print(json.dumps(main(*(Path(n).resolve(strict=True) for n in sys.argv[1:])),sort_keys=True,indent=2))
