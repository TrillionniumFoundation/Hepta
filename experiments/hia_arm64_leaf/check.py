# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Build with HIA, reconstruct every object, cross-check instructions and link five platforms."""
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from leaf import SOURCE,IMAGE,MASK,TARGETS,inspect,need

ROOT = HERE.parents[1]
PAIR = "HIAREG02 2 pair\nadd w0 w0 w1\nadd.lsl w0 w0 w0 1\nadd.i w0 w0 10\nret\n"


def digest(data):
    return sha256(data).hexdigest()


def install(target,dest):
    need(digest(target.read_bytes())=="a0de27a420b22129e82b3173cb26b638accceccff41e05e11518bb82563cb67e","target")
    src = (HERE/"leaf.hepta.inc").read_bytes()
    need(digest(src)==SOURCE,"assembler source")
    raw = run("qemu-aarch64",target,wire=b"cli\n"+src)
    need(digest(raw)==IMAGE,"assembler ELF")
    with dest.open("xb") as f:
        f.write(raw)
    dest.chmod(0o500)


def run(*cmd,wire=None,status=0):
    p = subprocess.run(cmd,input=wire,capture_output=True,timeout=25)
    need(p.returncode==status,(cmd,p.returncode,p.stderr[:400]))
    return p.stdout


def plans():
    yield PAIR
    yield "HIAREG02 1 a\nret\n"
    yield "HIAREG02 6 eight888\n"+"lit w9 305419896\n"*128+"ret\n"
    yield "HIAREG02 5 "+"b"*63+"\n"+"mov w0 w4\n"*128+"ret\n"
    r = Random(20261230)
    for i in range(72):
        n = i%6+1
        lines = [f"HIAREG02 {n} sample_{i}"]
        # Every register has a known value before use.
        lines += [f"mov w{k} w{k%n}" for k in range(n,10)]
        values = (0,1,65535,65536,4294901760,2147483648,4294967295,305419896,0x1234ffff)
        for j in range(3):
            d,x,y,v = (f"w{r.randrange(10)}" for _ in range(4))
            lines.append(f"lit {v} {values[(i+j)%len(values)] if j==0 else r.getrandbits(32)}")
            lines += [f"{op} {d} {x}" for op in ("mov","not","neg")]
            lines += [f"{op} {d} {x} {y}" for op in ("add","sub","mul","and","orr","eor")]
            lines += [f"madd {d} {x} {y} {v}",f"tst.1 {v}",f"lsl {x} {d} {i%32}",
                      f"sel.eq {v} {y} {x}",f"sel.ne {x} {d} {v}",f"cmp {x} {y}"]
            lines += [f"{op}.i {v} {x} {(0,4095,r.randrange(4096))[j]}" for op in ("add","sub")]
            lines += [f"{op}.lsl {d} {v} {y} {(i+j)%32}" for op in ("add","sub")]
            lines += [f"sel.{cond} {d} {x} {v}" for cond in ("eq","ne","hs","lo","hi","ls")]
        lines += [f"mov w0 w{i%10}","ret",""]
        yield "\n".join(lines)


def invalid():
    for body in ["add w2 w2 w1","sel.eq w0 w0 w1","tst.1 w0\nsel.hs w0 w1 w0","cmp w0 w2",
                 "lsl w3 w0 32","lit w2 01","lit w0 4294967296","lit w0 -1","lit w6 0 ",
                 "lit w6 0\nmov w6 w7","mov w10 w1","mov w0 w1 extra","add.i w0 w1 4096",
                 "add.lsl w0 w1 w0 32","neg w1 w1 2","madd w1 w0 w0 w2","mul w0 w0 w9",
                 "ret","mov w0 w1\n"*128+"mov w0 w0","cmp w0 w0\ntst.1 w0\nsel.hi w1 w0 w1",
                 "add w0 w1 w0\r","lit w0 ","mov  w0 w1","add.lslx w0 w0 w1 3"]:
        yield f"HIAREG02 2 pair\n{body}\nret\n"
    for bad in ("","a\n",PAIR[:-1],PAIR+"\n",PAIR+"ret\n",PAIR.replace("pair","1x"),
                PAIR.replace("pair","B"*64),PAIR.replace(" 2 "," 0 "),PAIR.replace(" 2 "," 7 "),
                PAIR.replace("REG02","REG01"),PAIR.replace("pair","a_.")):
        yield bad


def reference(plan):
    # Assemble a second textual representation with LLVM. The HIA path never calls it.
    for line in plan.splitlines()[1:]:
        op,*args = line.split()
        if op=="lit":
            dst,k = args[0],int(args[1])
            lo,hi = k&65535,k>>16
            if hi==65535:
                yield f"movn {dst}, #{65535-lo}"
            elif hi==0:
                yield f"movz {dst}, #{lo}"
            elif lo==0:
                yield f"movz {dst}, #{hi}, lsl #16"
            elif lo==65535:
                yield f"movn {dst}, #{65535-hi}, lsl #16"
            else:
                yield f"movz {dst}, #{lo}"
                yield f"movk {dst}, #{hi}, lsl #16"
            continue
        if op.startswith("sel."):
            args.append(op[4:])
            op = "csel"
        elif op.endswith(".lsl"):
            args[-1] = "lsl #"+args[-1]
            op = op[:3]
        elif op=="tst.1":
            args.append("#1")
            op = "tst"
        elif op=="not":
            op = "mvn"
        elif op.endswith(".i") or op=="lsl":
            args[-1] = "#"+args[-1]
            op = op[:3]
        yield op+" "+", ".join(args)


def link(tmp,idx,paths,names):
    out = tmp/f"linked{idx}"
    if idx<2:
        run("ld.lld-21","-shared","--no-undefined","-o",out,*paths)
    elif idx<4:
        platform,ver = ("macos","13.0") if idx==2 else ("ios","16.0")
        run("ld64.lld-21","-dylib","-arch","arm64","-platform_version",platform,ver,ver,
            "-o",out,*paths)
    else:
        run("lld-link-21","/dll","/noentry","/nodefaultlib","/machine:arm64","/out:"+str(out),
            *["/export:"+s for s in names],*paths)
    if idx==4:
        actual = set(line.strip().split()[-1] for line in run("llvm-readobj-21","--coff-exports",out)
                     .decode().splitlines() if line.strip().startswith("Name: "))
    else:
        actual = set(line.split()[-1] for line in run("llvm-nm-21","-g","--defined-only",out)
                     .decode().splitlines() if line.split())
    need({("_" if idx in (2,3) else "")+s for s in names}<=actual,"linked exports")


def audit(target):
    results = []
    with TemporaryDirectory() as path:
        tmp = Path(path)
        tool = tmp/"hia-leaf"
        install(target,tool)
        master = list(plans())
        assembly = "\n".join(s for plan in master for s in reference(plan))+"\n"
        obj = tmp/"llvm.o"
        run("llvm-mc-21","-triple=aarch64","-filetype=obj","-o",obj,wire=assembly.encode())
        raw = tmp/"llvm.text"
        run("llvm-objcopy-21","-O","binary","--only-section=.text",obj,raw)
        oracle = raw.read_bytes()
        for idx,triple in enumerate(TARGETS):
            paths,names = [],[]
            code = bytearray()
            ledger = sha256()
            prefix = (triple+"\n").encode()
            for i,plan in enumerate(master):
                wire = prefix+plan.encode()
                artifact = run("qemu-aarch64",tool,wire=wire)
                name,n,offset,body,ops = inspect(artifact,idx,plan)
                code.extend(body)
                paths.append(tmp/f"{idx}_{i}.o")
                paths[-1].write_bytes(artifact)
                names.append(name)
                ledger.update(sha256(wire).digest()+sha256(artifact).digest())
                for pos in (0,offset,len(artifact)-1):
                    changed = bytearray(artifact)
                    changed[pos] ^= 1
                    try:
                        inspect(bytes(changed),idx,plan)
                    except ValueError:
                        continue
                    raise ValueError(("changed bytes",idx,i,pos))
            need(code==oracle,"LLVM instructions")
            link(tmp,idx,paths,names)
            bad = [prefix+s.encode() for s in invalid()]+[b"unknown\n"+PAIR.encode()]
            for wire in bad:
                need(not run("qemu-aarch64",tool,wire=wire,status=75),"refusal output")
            results.append(dict(target=triple,objects=len(master),rejected=len(bad),linked_exports=len(names),
                                changes_rejected=3*len(master),pairs_sha256=ledger.hexdigest()))
        return dict(source=SOURCE,image=IMAGE,profiles=results,llvm_text=digest(oracle),
                    instructions_per_profile=len(oracle)//4,execution=False)


if __name__=="__main__":
    target = Path(sys.argv[1]).resolve(strict=True)
    if len(sys.argv)==3:
        install(target,Path(sys.argv[2]))
    else:
        print(json.dumps(audit(target),sort_keys=True,indent=2))
