"""Check the final AAPCS64 combine function and the caller's direct branch."""
from __future__ import annotations

from pathlib import Path
import struct
import sys
import z3 as z

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from leaf_source import src, need
import read_export as scalar
from qualify_arm import pin

CALLER = "8bd9e7443f02e385084733038c9e0132039a55b58bfc7d08f554a9cd3ef8561b"
ENTRY = 0x4000f0
SITE = ENTRY + 180


def register_leaf(text, initial):
    """Interpret ADD/SUB X0,X0,Xn and the final mask. No memory instructions."""
    need(len(text) in (12,16,20,24,28),"bounded register leaf")
    words = struct.unpack("<%dI"%(len(text)//4),text)
    need(words[-2:] == (0x92401c00,0xd65f03c0),"AND X0,X0,#255 and RET X30")
    value = initial[0]
    for index,word in enumerate(words[:-2],1):
        op = word & 0xffe0ffff
        reg = (word>>16) & 31
        need(op in (0x8b000000,0xcb000000) and reg==index,"register operand or operation")
        value = value + initial[reg] if op==0x8b000000 else value - initial[reg]
    return value & 255,dict(stack_bytes=0,instructions=len(words),local_stack_offsets=[])


def query(name, bad, terms=()):
    ctx = z.Context()
    solver = z.Solver(ctx=ctx)
    solver.set(timeout=15000)
    solver.add(bad.translate(ctx))
    smt = solver.to_smt2().encode()
    outcome = solver.check()
    need(outcome in (z.sat,z.unsat),"solver inconclusive")
    row = dict(name=name, result=str(outcome), smt2_sha256=pin(smt))
    if outcome == z.sat:
        model = solver.model()
        row["counterexample"] = {
            key:model.eval(value.translate(ctx),model_completion=True).as_long() for key,value in terms}
    return row


def prove(raw, text, mode):
    program = src.asm.assemble_program(raw)
    doc = program.as_dict()
    fn, = doc["functions"]
    n = len(fn["params"])
    need(doc["schema"]=="hepta.hia.program.v8" and doc.get("exports")==["combine"]
         and fn["name"]=="combine" and not fn["effects"] and fn["returns"]==["u8"]
         and 2<=n<=6 and all(x["type"]=="u8" for x in fn["params"]), "pure single u8 export")
    need(mode in ("ordinary","fold"), "known layout")
    regs = tuple(z.BitVec("x"+str(i),64) for i in range(31))
    if mode=="ordinary":
        actual,details = scalar.machine(text,regs,z)
        need(details["stack_bytes"]==16+16*n and len(text)==56*n+4,"ordinary frame size")
    else:
        actual,details = register_leaf(text,regs)
        need(len(text)==4*(n+1),"fold arity")
    expected = scalar.core(fn,regs,z)
    terms = [("x"+str(i),x) for i,x in enumerate(regs[:n])]
    terms += [("actual",actual),("expected",expected)]
    # The accepted instructions cannot write any x19..x28. Ordinary saves
    # x29/x30, restores them via post-index LDP after resetting SP to FP.
    # The only other accesses are single eight-byte entries decoded by
    # scalar.machine, relative to the incoming SP. Require every entry to
    # remain inside the allocated locals, separate from the saved pair.
    sp = z.BitVec("incoming_sp",64)
    depth = details["stack_bytes"]
    frame = sp-depth
    bad = [frame & 15 != 0, frame+depth != sp]
    for distance in sorted(set(details["local_stack_offsets"])):
        at = sp+distance
        bad.extend([z.ULT(at,frame), z.UGT(at+8,sp-16), z.ULT(at+8,at), at & 7 != 0])
    conditions = z.And(sp & 15 == 0,z.UGE(sp,depth))
    # Independent upper bits on each input, with identical low bytes.
    highs = tuple(z.BitVec("upper"+str(i),56) for i in range(n))
    other = z.substitute(actual,*[(regs[i],z.Concat(highs[i],z.Extract(7,0,regs[i]))) for i in range(n)])
    queries = [
        query("full_x0_matches_core",actual!=expected,terms),
        query("independent_upper_input_bits",actual!=other,terms),
        query("zero_extended_byte",z.UGT(actual,255),terms),
        query("local_frame_within_aligned_stack",z.And(conditions,z.Or(*bad))),
    ]
    return dict(queries=queries,stack_bytes=depth,instructions=details["instructions"],
                text_sha256=pin(text),core_sha256=program.sha256)


def envelope(image,size):
    # Fixed caller, sections, two nonoverlapping mappings, NX stack,
    # and zero padding. Only four sizes and the verified symbol vary.
    need(len(image)==66160 and 12<=size<=340,"ELF bounds")
    fields = ((96,528+size),(104,528+size),(65696,size),(65872,288+size))
    fixed = bytearray(image)
    for pos,value in fields:
        need(struct.unpack_from("<Q",image,pos)[0]==value,"ELF code extent")
        fixed[pos:pos+8] = bytes(8)
    fixed[528:528+size] = bytes(size)
    need(pin(fixed)=="9ff7deb3a2408fb2c923515a3e20fecf281364adce3c52a1b55e6d0bfeded98c",
         "locked Linux ELF layout")


def linked(raw, obj, image, mode):
    bound = scalar.bind_arm64_scalar_object(obj,"combine",scalar.OBJECT_TARGET)
    envelope(image,len(bound.text))
    address,offset,text = scalar.linked_symbol(image,"combine")
    need(text==bound.text and address==0x400210 and offset==528,"object and linked function")
    code = image[240:524]
    need(pin(code)==CALLER, "caller identity")
    bl, = struct.unpack_from("<I",code,180)
    imm = bl & 0x03ffffff
    if imm & (1<<25):
        imm -= 1<<26
    need(bl>>26==0b100101 and SITE+4*imm==address,"BL resolves to combine")
    result = prove(raw,text,mode)
    need(all(r["result"]=="unsat" for r in result["queries"]),"counterexample to Core or frame")
    return dict(result,call_site=SITE,return_to=SITE+4,address=address,offset=offset,
                object_sha256=pin(obj),image_sha256=pin(image))


def caller_proof(image):
    """Decode the actual call site's argument setup and post-return range check."""
    words = struct.unpack_from("<71I",image,240)
    need(words[26:33]==(0x39401a66,0x710004df,0x54000508,0x39401e67,0x350004c7,
                        0xcb0603e6,0xd378dcc6),"reserved zero and high-byte flag")
    need(words[46:52]==(0x910003f1,0xeb17023f,0x54000281,0xf103fc1f,0x54000248,0x38001680),
         "SP and full x0 checks then single byte store")
    flag = z.BitVec("flag",8)
    mask = (-z.ZeroExt(56,flag))<<8
    target = z.If(flag==0,z.BitVecVal(0,64),z.BitVecVal((1<<64)-256,64))
    wrong = []
    for i in range(6):
        ldrb,orr = words[33+i],words[39+i]
        need(ldrb & 0xffc003e0 == 0x39400260 and ldrb & 31 == i and (ldrb>>10)&4095 == i,
             "LDRB Wi,[X19,#i]")
        need(orr==0xaa060000 | i<<5 | i,"ORR Xi,Xi,X6")
        low = z.BitVec("arg"+str(i),8)
        wrong.append((z.ZeroExt(56,low)|mask) != target+z.ZeroExt(56,low))
    result = query("calling_record_to_x0_x5",z.And(z.ULE(flag,1),z.Or(*wrong)))
    need(result["result"]=="unsat","caller argument mapping")
    return result
