# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Cross-check receipts on trusted synthetic objects. No candidate object is executed."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct
import subprocess
import sys
import z3 as z

sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import X64_ON_ARM, FRAME, IMAGE, AARCH64, REG_ASM, OBJECT, executor, require, digest, pinned

X64_CHECK = "5da8f3ba469cc3e9d0cb2d29795a207b1e561a92cf830b2a98cc73e6fa92c955"
X64_ASM = "35184be981f40b2e82d543fea90045cfcaec00928233817bf3504af07cbf7040"
X64_ORACLE = "17ffdd6bac96b93e632b3a12e0daa7a3a3fb6cb59d256cc327a11460d6c1b8a8"
X64_TESTS = "1bca9e0c4799131367fb4f6a41746dafdb51af955a3d60f498beca9237d56862"
A64_ORACLE = "ce91349b5d7f3b46471d2d5b029ed81ad9c01629d1eb13236dc82b8a83fad7f9"
A64_TESTS = "7729a304597fb99366be8aeccb9b548a1d27dfa176b4f367e323c39b6a165edf"
A64_CASES = "a470c87a5fecc1bc84743fd10adbc0c6fc27aa0784d1607c776ecf30fe45a965"
X64 = (0,7,6,2,1,8,9,10,11)
ARM = (9,0,1,2,3,4,5,10,11)


def abstract(lines, arity, mapping):
    """A source-side prediction, independent of the HIA walk over physical instruction bytes."""
    defined = set(range(1,arity+1))
    flags = 0
    for line in lines:
        op,dst,*tail = line.split()
        d = int(dst[1:])
        if op in ("lit","mov"):
            defined.add(d)
        if op in ("sub","cmp"):
            flags = 2
        if op == "add":
            flags = 1
        if op in ("and","ior","xor","mul"):
            flags = 0
    return sum(1 << mapping[i] for i in defined), flags


def frame(name,arity):
    return f"HIAREG01 {arity} {name}\n".encode("ascii")


def examples():
    for count in range(1,129):
        n = 1+(count-1)%6
        name = "R"+"_"*((count-1)%63)
        yield [f"mov r0 r{n}"]+["inv r0"]*(count-1),n,name
    yield ["lit r0 c3c3c3c3"]+["lit r8 c3c3c3c3"]*127,1,"L"+"1"*62
    for maker in ("cmp","sub","add"):
        line = [f"{maker} r1 r2","mov r0 r2","lit r8 00000020","inv r8"]
        for predicate in ("clt","cge","ceq","cne","cle","cgt"):
            if maker!="add" or predicate in ("clt","cge"):
                line.append(f"{predicate} r0 r8")
        yield line,2,"Flag_"+maker


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "register", "x64", "build", "x64-tools"):
        p.add_argument("--"+key, type=lambda path:Path(path).resolve(strict=True), required=True)
    p.add_argument("--arm-host", action="store_true")
    args = p.parse_args()
    run = executor(args.root)
    assembler, checker = args.build/"hia-reg-arm64", args.build/"hia-reg-arm64-check"
    xreg, xchecker = args.x64_tools/"hia-reg", args.x64_tools/"hia-reg-check"
    host = args.build/"arm-host-check"
    other_host = args.build/"arm-host-check-x64"
    for path, pin in ((assembler,REG_ASM),(checker,IMAGE),(xreg,X64_ASM),(xchecker,X64_CHECK),
                      (args.register/"arm_read.py",A64_ORACLE),(args.register/"verify.py",A64_TESTS),
                      (args.x64/"register_check.py",X64_ORACLE),(args.x64/"check.py",X64_TESTS)):
        pinned(path,pin)
    if args.arm_host:
        pinned(host,AARCH64)
        pinned(other_host,X64_ON_ARM)
    sys.path[:0] = [str(args.register),str(args.x64)]
    import arm_read, verify as corpus, check as x64
    from register_check import decode as xdecode

    def check(raw, ok, x86=False):
        receipt = run(xchecker if x86 else checker,raw,0 if ok else 2)
        if args.arm_host:
            q = subprocess.run(["qemu-aarch64",other_host if x86 else host], input=raw, capture_output=True, timeout=10)
            require(q.returncode == (0 if ok else 75) and q.stdout == receipt and not q.stderr,
                    "ARM-hosted result")
        return receipt

    words = [z.BitVec("arg"+str(i),64) for i in range(6)]
    all_objects, arm_receipts, x_receipts = sha256(), sha256(), sha256()
    flags, plans, lengths, combinations = Counter(), set(), set(), set()
    matched = 0
    def accept(lines,n,name):
        nonlocal matched
        header = frame(name,n)
        source = header + ("\n".join([*lines,"ret",""])).encode()
        obj = run(assembler,source)
        xobj = run(xreg,source)
        receipt = check(header+obj,True)
        xreceipt = check(header+xobj,True,x86=True)
        value, stats = arm_read.decode(receipt[64:],name,words[:n])
        ref, xstats = xdecode(xreceipt[64:],name,words[:n])
        corpus.prove(value,ref)
        for out, raw, meta, mapping, stream in ((receipt,obj,stats,ARM,arm_receipts),
                                                 (xreceipt,xobj,xstats,X64,x_receipts)):
            mask, flag = abstract(lines,n,mapping)
            expected = FRAME.pack(b"HIAOKR01",n,len(name),len(raw),meta["text_bytes"],
                                  meta["instructions"],mask,flag)
            require(out == expected+raw, "complete receipt")
            stream.update(struct.pack("<Q",len(out))+out)
        require(stats["operations"] == len(lines) and xstats["instructions"] == len(lines)+1,
                "plan length")
        flags[flag] += 1
        plans.add(len(lines))
        lengths.add(len(name))
        for inst in lines:
            op,*args_ = inst.split()
            if op in x64.OP:
                combinations.add((op,*args_))
        matched += 1
        return obj,xobj,value

    sample = None
    saturation = {}
    for lines,n,name,goal,proposal in corpus.cases(x64,words):
        obj,xobj,expr = accept(lines,n,name)
        all_objects.update(obj)
        if proposal:
            expected = z.sat if proposal == "external0" else z.unsat
            corpus.prove(expr,z.ZeroExt(32,goal),expected)
            saturation[proposal] = str(expected)
            if proposal == "carry":
                sample,xsample = obj,xobj
    require(all_objects.hexdigest()==A64_CASES and matched==340, "prior arm object stream")
    require(sample is not None and digest(sample)==OBJECT,"saturation object")
    for rows,n,name in examples():
        accept(rows,n,name)
    require(plans==set(range(1,129)) and lengths==set(range(1,64)), "size coverage")
    require(len(combinations)==14*81 and set(flags)=={0,1,2},"operation coverage")

    refusals = Counter()
    def refuse(obj, reason, symbol="flow_saturate", n=2):
        if reason == "instruction":
            arm_read.inspect(obj,symbol)
        try:
            arm_read.decode(obj,symbol,words[:n])
        except ValueError:
            pass
        else:
            raise AssertionError(("unexpected decoder acceptance",reason))
        require(check(frame(symbol,n)+obj,False) == b"", "refusal emitted bytes")
        refusals[reason] += 1

    refuse(sample,"interface","flow_other")
    refuse(sample,"interface",n=1)
    refuse(xsample,"target")
    check(frame("flow_saturate",2)+sample,False,x86=True)
    for v in (sample[:100],sample[:-1],sample+b"\0"):
        refuse(v, "length")
    table = len(sample)-384
    def offset(i):
        return struct.unpack_from("<Q",sample,table+64*i+24)[0]
    symbols, names, sections = (offset(i) for i in (2,3,4))
    # One inconsistent field per fixture, with a known reference for each part of this container.
    for start in (4,18,40,84,symbols,symbols+28,symbols+48,symbols+56,symbols+76,symbols+88,
                  names,names+1,names+2,names+4,sections-1,sections+7,sections+48,table,
                  table+64+48,table+128+32,table+192+24,table+256+32,table+320+8):
        data = bytearray(sample)
        data[start] ^= 1
        refuse(bytes(data),"layout")

    def negative(body,changes):
        ident = "Fixture"
        template = run(assembler,frame(ident,2)+("\n".join([*body,"ret",""])).encode())
        original = arm_read.inspect(template,ident)
        for index, expected, other in changes:
            require(struct.unpack_from("<I",original,index*4)[0]==expected,"wrong fixture instruction")
            data = bytearray(template)
            struct.pack_into("<I",data,64+4*index,other)
            refuse(bytes(data),"instruction",ident)

    # Definedness, allowed operands, epilogue and wide-move encoding.
    mov = 0x2a0003e9
    negative(["mov r0 r1"],[(0,mov,v) for v in
            (0x2a0503e9,0x2a0003ea,0x2a0003f3,0x2b000129,0x1a892009,0x72a00009,0x52c00009,
             0xd65f03c0)] + [(1,0x2a0903e0,0x2a0a03e0),(2,0xd65f03c0,0x2a0903e0)])
    negative(["lit r0 12345678"],[(1,0x72a24689,0x72a2468a),(1,0x72a24689,0x72824689)])
    # CSEL predicates outside the active class, register after invalidation, logical count.
    negative(["lit r0 ffffffff","add r1 r2","cge r0 r1"],
             [(2,0x1a893009,v) for v in (0x1a890009,0x1a898009,0x1a893049,0x1a89300a)])
    negative(["lit r0 ffffffff","cmp r1 r2","cge r0 r1"],
             [(2,0x1a892009,0x1a89c009),(1,0x6b01001f,0x4a010000)])
    negative(["lit r0 12345678"]+["inv r0"]*127,[(1,0x72a24689,mov)])
    for head in (b"",b"HIAREG01 0 a\n",b"HIAREG01 7 a\n",b"HIAREG01 1 _x\n",
                 b"HIAREG01 2 a-b\n", b"HIAREG01 2 "+b"a"*64+b"\n",
                 b"HIAREG01 2 flow_saturate\r\n", b"HIAREG01 2 \n",b"HIAREG02 2 flow_saturate\n"):
        check(head+sample,False)
        refusals["header"] += 1

    report = dict(arm_checker=IMAGE, arm_host=AARCH64 if args.arm_host else None,
                  x64_checker=X64_CHECK, x64_on_arm=X64_ON_ARM if args.arm_host else None,
                  cross_target_equalities=matched, original_objects=340,
                  arm_receipts=arm_receipts.hexdigest(), x64_receipts=x_receipts.hexdigest(),
                  conditions=dict(flags), saturation_differences=saturation, binary_pairs=len(combinations),
                  operation_counts=len(plans), symbol_lengths=len(lengths), arm_rejections=dict(refusals),
                  rejected_arm_as_x64=True, application_objects_executed=False, solver=z.get_version_string())
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
