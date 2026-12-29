"""Read the linked symbol and check the small, supplied A64 instruction subset."""
from __future__ import annotations

from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from checked_export import asm, need, pin
from hepta.hia_arm64_object_format import bind_arm64_scalar_object

OBJECT_TARGET = "aarch64-linux-android"  # repository ELF binding profile, no Android execution


def linked_symbol(image, symbol):
    """Inspect an unstripped, statically linked Linux trial with one RX segment."""
    def span(at, size):
        need(0 <= at <= at + size <= len(image), "ELF bounds")
        return image[at:at+size]

    def unpack(pattern, at):
        return struct.unpack(pattern,span(at,struct.calcsize(pattern)))

    need(64 <= len(image) <= 1 << 20, "bounded ELF file")
    ident, typ, cpu, version, entry, ph, sh, flags, hs, ps, pn, ss, sn, _ = unpack("<16sHHIQQQIHHHHHH",0)
    need(ident[:7] == b"\x7fELF\x02\x01\x01" and (typ,cpu,version,flags,hs,ps,ss)==(2,183,1,0,64,56,64),
         "static AArch64 ELF64 expected")
    need(1 <= pn <= 32 and 1 <= sn <= 64, "bounded ELF tables")
    programs = [unpack("<IIQQQQQQ",ph+i*ps) for i in range(pn)]
    need(all(p[0] not in (2,3) for p in programs), "dynamic loading forbidden for this trial")
    need([p[1] for p in programs if p[0] == 0x6474e551] == [6], "nonexecuting stack")
    code, = [p for p in programs if p[0]==1 and p[1]&1]
    need(code[1]==5 and code[5]==code[6] and code[3] <= entry < code[3]+code[5], "single RX segment")
    sections = [unpack("<IIQQQQIIQQ",sh+i*ss) for i in range(sn)]
    symtab, = [s for s in sections if s[1]==2]
    need(symtab[-1]==24 and symtab[5]%24==0 and symtab[6]<sn, "symbol table")
    strings = sections[symtab[6]]
    need(strings[1]==3, "symbol string table")
    names = span(strings[4], strings[5])
    found = {}
    for at in range(symtab[4],symtab[4]+symtab[5],24):
        key, info, other, sec, address, size = unpack("<IBBHQQ",at)
        if info != 18:
            continue
        name = names[key:names.index(0,key)].decode("ascii")
        need(name not in found and 0 < sec < sn and other == 0 and size > 0, "unique function symbol")
        text = sections[sec]
        need(text[1:3]==(1,6) and text[3] <= address < address+size <= text[3]+text[5], "executable section")
        need(code[3] <= address < address+size <= code[3]+code[5], "executable mapping")
        offset = code[2]+address-code[3]
        need(offset == text[4]+address-text[3], "segment and symbol offsets agree")
        found[name]=(address, offset, span(offset,size))
    need(set(found)=={symbol,"_start"} and found["_start"][0]==entry, "exact two trial symbols")
    return found[symbol]


def machine(text, initial, z):
    """Decode every supplied word. Only x0, x9, x10 and scratch x16 may change.

    Assume an aligned, writable, nonwrapping 576-byte stack, separate from
    the text, and a valid link register. Exact frame words and adjacent
    address/load or address/store pairs make all memory offsets concrete.
    """
    need(32 <= len(text) <= 2464 and len(text)%4==0, "complete A64 instructions")
    words = struct.unpack("<%dI" % (len(text)//4),text)
    need(words[:2]==(0xa9bf7bfd,0x910003fd) and words[-3:]==(0x910003bf,0xa8c17bfd,0xd65f03c0),
         "exact frame save and restoration")
    frame = (words[2]>>10)&4095
    need(words[2] & 0xffc003ff == 0xd10003ff and 16<=frame<=560 and not frame%16,"local frame")
    regs, stack, accesses = dict(enumerate(initial)), {}, []
    bv = lambda x:z.BitVecVal(x,64)
    pc = 3
    while pc < len(words)-3:
        ins = words[pc]
        pc += 1
        if ins & 0xffe0ffff == 0xaa0003e9:
            src = (ins>>16)&31
            need(src<6, "parameter register")
            regs[9] = regs[src]
        elif ins & 0xff80001f in (0xd2800009,0xf2800009):
            shift = 16*((ins>>21)&3)
            imm = ((ins>>5)&65535)<<shift
            high = (regs[9] & bv(~(65535<<shift))) if ins & (1<<29) else bv(0)
            regs[9] = high | bv(imm)
        elif ins & 0xffc00000 == 0xd3400000:
            reg, src, r, s = ins&31,(ins>>5)&31,(ins>>16)&63,(ins>>10)&63
            need(reg == src and reg in (0,9) and (s==63 or s+1==r), "LSL or LSR only")
            regs[reg] = z.LShR(regs[src],r) if s==63 else regs[src]<<(64-r)
        elif ins & 0xffc003ff == 0xd10003b0:
            distance = (ins>>10)&4095
            need(8 <= distance <= frame and not distance%8 and pc < len(words)-3, "in-frame x16 address")
            transfer = words[pc]
            pc += 1
            if transfer == 0xf9000209:
                stack[distance] = regs[9]
            else:
                need(transfer in (0xf9400200,0xf9400209,0xf940020a) and distance in stack,
                     "initialized local load")
                regs[transfer&31] = stack[distance]
            accesses.append(-16-distance)
        else:
            a,b = regs[9],regs[10]
            forms = {0xab0a0129:a+b,0xeb0a0129:a-b,0x9b0a7d29:a*b,
                     0x8a0a0129:a&b,0xaa0a0129:a|b,0xca0a0129:a^b}
            need(ins in forms, "unknown A64 word at byte " + str((pc-1)*4))
            regs[9] = forms[ins]
    need(pc==len(words)-3,"complete body")
    return regs[0],dict(stack_bytes=frame+16, instructions=len(words), local_stack_offsets=accesses)


def core(fn, initial, z):
    def norm(value, kind):
        bits = {"u8":8,"u32":32,"u64":64}[kind]
        return value & ((1<<bits)-1)

    block, = fn["blocks"]
    need(block["params"]==fn["params"] and block["term"]["op"]=="ret" and not fn["effects"],
         "straight-line Core for semantic check")
    values = {p["name"]:norm(initial[i],p["type"]) for i,p in enumerate(fn["params"])}
    for op in block["ops"]:
        out, = op["out"]
        if op["op"]=="const":
            value = z.BitVecVal(op["attrs"]["value"],64)
        else:
            x,y = [values[name] for name in op["args"]]
            choices = {"int.add.wrap":x+y, "int.sub.wrap":x-y,"int.mul.wrap":x*y,
                       "bit.and":x&y,"bit.or":x|y,"bit.xor":x^y}
            need(op["op"] in choices,"known Core operation")
            value = choices[op["op"]]
        values[out["name"]] = norm(value,out["type"])
    return norm(values[block["term"]["values"][0]],fn["returns"][0])


def compare(raw, text):
    """Check the exact full x0, including high bits, on all incoming GPR values."""
    import z3 as z
    program = asm.assemble_program(raw)
    doc = program.as_dict()
    fn, = doc["functions"]
    need(doc["schema"]=="hepta.hia.program.v8" and doc.get("exports")==[fn["name"]]
         and len(fn["params"])<=6 and len(fn["returns"])==1,"single explicit v8 export")
    initial = tuple(z.BitVec("x"+str(i),64) for i in range(31))
    result, details = machine(text,initial,z)
    expected = core(fn,initial,z)
    solver = z.Solver()
    solver.set(timeout=15000)
    solver.add(result != expected)
    query = solver.to_smt2().encode()
    status = solver.check()
    need(status in (z.sat,z.unsat), "solver inconclusive")
    if status == z.sat:
        model = solver.model()
        evaluate = lambda e:model.eval(e,model_completion=True).as_long()
        details.update(counterexample=dict(arguments=[evaluate(initial[i]) for i in range(len(fn["params"]))],
                                          actual=evaluate(result), expected=evaluate(expected)))
    return dict(details,result=str(status),text_sha256=pin(text),core_sha256=pin(program.canonical_bytes),
                z3=z.get_version_string(),query_sha256=pin(query))


def trial_binding(raw, obj, image):
    fn, = asm.assemble_program(raw).as_dict()["functions"]
    bound = bind_arm64_scalar_object(obj,fn["name"],OBJECT_TARGET)
    address, offset, text = linked_symbol(image,fn["name"])
    need(text == bound.text, "final linked function bytes changed")
    result = compare(raw,text)
    need(result["result"]=="unsat","final function differs from Core")
    return dict(result, address=address, offset=offset, file_sha256=pin(image))
