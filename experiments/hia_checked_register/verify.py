# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare complete native receipts to the existing object decoder; never run a submitted object."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from build import FRAME, IMAGE, REG_ASM, OBJECT, SAMPLE, executor, require, digest, pinned

ORACLE = "17ffdd6bac96b93e632b3a12e0daa7a3a3fb6cb59d256cc327a11460d6c1b8a8"
TESTS = "1bca9e0c4799131367fb4f6a41746dafdb51af955a3d60f498beca9237d56862"
SERIES = "8840fb664a0ecb5a601346da17033c9c4f5290900a58fcaff6601f7eecacb102"
REGISTERS = (0,7,6,2,1,8,9,10,11)


def abstract(lines, arity):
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
    return sum(1 << REGISTERS[i] for i in defined), flags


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
    import z3 as z
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root","register","build"):
        parser.add_argument("--"+key,type=lambda p:Path(p).resolve(strict=True),required=True)
    args = parser.parse_args()
    run = executor(args.root)
    reg, checker = args.build/"hia-reg", args.build/"hia-reg-check"
    pinned(reg,REG_ASM)
    pinned(checker,IMAGE)
    pinned(args.register/"register_check.py",ORACLE)
    pinned(args.register/"check.py",TESTS)
    sys.path.insert(0,str(args.register))
    from register_check import decode, inspect
    from check import all_pairs, formulas, OP
    words = [z.BitVec("arg"+str(i),64) for i in range(6)]
    objects, receipts = sha256(), sha256()
    counts, flags_seen = Counter(), Counter()
    combinations, lens, limits = set(), set(), set()

    def accept(lines, n=6, symbol="example", group="historical", expected=None):
        head = frame(symbol,n)
        text = head+("\n".join(lines+["ret",""])).encode()
        obj = run(reg,text)
        out = run(checker, head+obj)
        actual, metadata = decode(obj,symbol,words[:n])
        mask, flags = abstract(lines,n)
        require(out[64:] == obj, "object not bound to receipt")
        require(metadata["instructions"] == len(lines)+1, "instruction count")
        exact = (b"HIAOKR01",n,len(symbol),len(obj),metadata["text_bytes"],len(lines)+1,mask,flags)
        require(FRAME.unpack_from(out) == exact, "receipt fields")
        if group=="historical":
            objects.update(obj)
        for inst in lines:
            op,*args = inst.split()
            if op in OP:
                combinations.add((op,*args))
        receipts.update(struct.pack("<Q",len(out))+out)
        counts[group]+=1
        flags_seen[flags]+=1
        limits.add(len(lines))
        lens.add(len(symbol))
        if expected is not None:
            solver = z.SolverFor("QF_BV")
            solver.set(timeout=5000)
            solver.add(actual!=z.ZeroExt(32,expected))
            require(solver.check()==z.unsat,"symbolic comparison")
            counts["symbolic"]+=1
        return obj

    for lines in all_pairs():
        accept(lines)
    for n in range(1,7):
        accept([f"mov r0 r{n}"],n,"T"+"x"*62)
    for lines, expected in formulas(words):
        accept(lines,expected=expected)
    require(counts["historical"]==247 and objects.hexdigest()==SERIES, "historical object stream")
    for lines,n,name in examples():
        accept(lines,n,name,"boundary")
    require(lens==set(range(1,64)) and limits==set(range(1,129)), "boundary sweep")
    require(len(combinations)==14*81 and set(flags_seen)=={0,1,2}, "operation coverage")
    template = pinned(args.register/"saturate.reg",SAMPLE).decode().splitlines()
    a,b = [z.Extract(31,0,w) for w in words[:2]]
    target = z.If(z.ULT(a+b,a),z.BitVecVal(0xffffffff,32),a+b)
    sample = accept(template[1:-1],2,"flow_saturate","sample",target)
    require(digest(sample)==OBJECT and counts["symbolic"]==220, "saturating sample")

    # Fixed conformance fixtures only. No instruction bytes in these objects are executed.
    refusals = {}
    def refuse(label,obj,symbol="flow_saturate",n=2,kind="layout"):
        if kind=="instruction":
            inspect(obj,symbol)   # Independent confirmation of a valid container.
        try:
            decode(obj,symbol,words[:n])
        except ValueError as failure:
            refusals[label] = str(failure)
        else:
            raise ValueError("unexpected Python result: "+label)
        run(checker,frame(symbol,n)+obj,2)

    refuse("symbol_binding",sample,"other_symbol")
    refuse("too_few_arguments",sample,n=1,kind="instruction")
    refuse("short",sample[:100])
    refuse("missing_tail",sample[:-1])
    refuse("extra_tail",sample+b"\0")
    # Distinguish the independent parts of the prescribed single-symbol ELF.
    table = len(sample)-384
    symtab = struct.unpack_from("<Q",sample,table+2*64+24)[0]
    strtab = struct.unpack_from("<Q",sample,table+3*64+24)[0]
    names = struct.unpack_from("<Q",sample,table+4*64+24)[0]
    for name,offset in [("class",4),("arch",18),("null_header",table),("code_padding",75),
                        ("null_symbol",symtab),("section_symbol",symtab+28),("function_type",symtab+52),
                        ("function_size",symtab+64),("name_nul",strtab),("section_names",names+7),
                        ("section_alignment",table+64+48),("symbol_count",table+128+32),
                        ("public_strings",table+192+24),("name_extent",table+256+32),("stack_flags",table+320+8)]:
        copy = bytearray(sample)
        copy[offset] ^= 1
        refuse(name,bytes(copy))

    def instruction(label,lines,expected,change,arity=2):
        head = frame("Fixture",arity)
        template = run(reg,head+("\n".join(lines+["ret",""])).encode())
        raw = inspect(template,"Fixture")
        require(raw == bytes.fromhex(expected), "wrong control template")
        data = bytes.fromhex(change)
        require(len(data)==len(raw),"different extents")
        obj = template[:64]+data+template[64+len(data):]
        refuse(label,obj,"Fixture",arity,"instruction")

    for label,code in [
            ("read_before_definition","01 f8 c3"), ("uninitialized_return","89 f9 c3"),
            ("undefined_source","89 d0 c3"), ("non_register_form","89 38 c3"),
            ("callee_saved_destination","89 fb c3"), ("incomplete_literal","b8 00 00"),
            ("undefined_unary","f7 d0 c3"), ("unary_form","f7 d8 c3"),
            ("incomplete_extension","89 f8 0f"), ("incomplete_prefix","89 f8 41"),
            ("extra_after_return","c3 89 f8"), ("unknown_operation","00 f7 c3")]:
        instruction(label,["mov r0 r1"],"89 f8 c3",code)
    instruction("unsupported_rex",["mov r0 r5"],"44 89 c0 c3","40 89 f8 c3",6)
    instruction("trailing_instruction",["mov r0 r1","inv r0"],"89 f8 f7 d0 c3","89 f8 c3 f7 d0")
    instruction("no_return",["mov r0 r1","mov r0 r5"],"89 f8 44 89 c0 c3","89 f8 f7 d0 f7 d0",6)
    for label,prefix in [("mov_no_flags","89"),("add_no_equality","01"),("logical_clear","31")]:
        instruction(label,["mov r0 r1","cmp r1 r2","ceq r0 r1"],"89 f8 39 f7 0f 44 c7 c3",
                    "89 f8 "+prefix+" f7 0f 44 c7 c3")
    for label,operands in [("uninitialized_cmov_destination","d7"),("uninitialized_cmov_input","c2")]:
        instruction(label,["mov r0 r1","cmp r1 r2","ceq r0 r1"],"89 f8 39 f7 0f 44 c7 c3",
                    "89 f8 39 f7 0f 44 "+operands+" c3")
    instruction("multiply_clear",["mov r0 r1","cmp r1 r2","ceq r0 r1","clt r0 r1"],
                "89 f8 39 f7 0f 44 c7 0f 42 c7 c3","89 f8 39 f7 0f af c7 0f 42 c7 c3")
    instruction("instruction_limit",["mov r0 r1"]+["inv r0"]*125+["mov r0 r5"]*2,
                "89f8"+"f7d0"*125+"4489c0"*2+"c3","89f8"+"f7d0"*128+"c3",6)

    invalid_headers = {"arity_zero":frame("flow_saturate",0), "arity_seven":frame("flow_saturate",7),
                       "empty_name":frame("",2), "invalid_start":frame("0abc",2), "name_too_long":frame("A"*64,2),
                       "name_punctuation":frame("a-b",2), "wrong_magic":b"HIAREG02 2 flow_saturate\n",
                       "missing_lf":b"HIAREG01 2 flow_saturate", "wrong_ending":b"HIAREG01 2 flow_saturate\r\n"}
    for prefix in invalid_headers.values():
        run(checker,prefix+sample,2)
    print(json.dumps(dict(checker=IMAGE,assembler=REG_ASM,oracle=ORACLE,solver=z.get_version_string(),counts=counts,
                          accepted=counts["historical"]+counts["boundary"]+counts["sample"],flags=flags_seen,
                          source_instruction_counts=len(limits),symbol_lengths=len(lens),register_pairs=len(combinations),
                          original_objects=SERIES,receipt_series=receipts.hexdigest(),binary_refusals=refusals,
                          frame_refusals=sorted(invalid_headers),refusals=len(refusals)+len(invalid_headers),
                          sample_sha256=OBJECT,application_objects_executed=False),indent=2,sort_keys=True))


if __name__=="__main__":
    main()
