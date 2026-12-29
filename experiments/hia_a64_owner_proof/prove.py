"""Restricted AArch64 allocation and copy proofs over six final compiler ELFs."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
import z3 as z

# Full-file commitments match hia_a64_owner and hia_a64_linear, independently
# listed here so that no assembler, code generator or project module is imported.
IMAGES = {
    "large":    "63cbf98cc051f2dae8645151a0d95edff9b307001cb0cdecba2d3e35efede3a1",
    "fused":    "fa83b9167b124f50e9e6254e751327a58ee64e01e48fe44bcd50d4f3a7a7c474",
    "wide":     "688f484ef1e3de1102d7bcbe363e0b3b6f7148491b74a5f6a5c0d57925609807",
    "legacy":   "b322639cdc4d6436bc1508e9057acf75dd5f21ce604c8e13f406030f68e9a82d",
    "tuples":   "70c2c39eebff38e8b6d818bc4de11664fff95b67a5ec6b42c26943406fd60775",
    "borrowed": "1a4320c6ef930e8f4077ec47e94a904fc8cfb21eb2350f207aed1e22f16788ba",
}
RW_START, RW_END = 0x500000, 0xf00000
STAGE, ORIGINAL_END = 0x820000, 0xa40000
CAP = 1 << 20
# marker, returned base, capacity, length input at SP, result at SP
SITES = ((0xa50000, 0xb00000, 3*CAP, 1072, 1088),
         (0xa60000, 0xe00000, CAP, 1200, 1216))
DEST = SITES[1][1]
COPYSLOTS = (1360, 1344, 1312, 1368, 1352)
ZERO = z.BitVecVal(0, 64)


def pin(data):
    return sha256(data).hexdigest()


def bv(value):
    return z.BitVecVal(value, 64)


def need(ok, label):
    if not ok:
        raise ValueError(label)


def validate(name, image):
    need(pin(image) == IMAGES[name], "complete ELF identity")
    h = unpack_from("<16sHHIQQQIHHHHHH", image)
    need(h[0] == b"\x7fELF\x02\x01\x01"+bytes(9) and h[1:6] == (2,183,1,0x4000f0,64)
         and h[8:11] == (64,56,3), "AArch64 ELF header")
    rx, rw, stack = (unpack_from("<II6Q", image, off) for off in (64,120,176))
    need(rx[:5] == (1,5,0,0x400000,0x400000) and rx[5] == rx[6] <= len(image)
         and len(image) <= RW_START-rx[3] and rx[-1] == 65536, "RX mapping")
    need(rw == (1,6,len(image),RW_START,RW_START,0,RW_END-RW_START,65536), "zero-file RW")
    need(stack == (0x6474e551,6,0,0,0,0,0,16), "NX stack")
    need(RW_START <= STAGE < STAGE+CAP <= ORIGINAL_END <= SITES[0][0]
         < SITES[0][0]+8 <= SITES[1][0] < SITES[1][0]+8 <= SITES[0][1]
         < SITES[0][1]+SITES[0][2] <= DEST < DEST+CAP == RW_END,
         "pairwise disjoint stage, marks and result storage")
    return rx[5]


def branch(w):
    value = (w >> 5) & 0x7ffff
    return value - (1 << 19) if value >= 1 << 18 else value


def predicate(code, left, right):
    choices = {0:left == right, 1:left != right, 2:z.UGE(left,right), 3:z.ULT(left,right),
               8:z.UGT(left,right), 9:z.ULE(left,right)}
    need(code in choices, "unsupported flag condition")
    return choices[code]


def trap(words, i, flags):
    w = words[i]
    need(w & 0xff000010 == 0x54000000 and branch(w) == 4, "guard skips exactly three instructions")
    need(words[i+1:i+4] == (0xd2800ac0, 0xd2800bc8, 0xd4000001),
         "Linux exit_group(86) guard")
    return predicate(w & 15, *flags)


def stack_slot(w, load):
    need(w & 0xffc003e0 == (0xf94003e0 if load else 0xf90003e0), "64-bit SP addressing")
    offset = ((w >> 10) & 4095) * 8
    need(0 <= offset <= 32768-8, "slot extent")
    return offset


def movz(w, reg):
    need(w & 0xff80001f == 0xd2800000 | reg, "64-bit MOVZ")
    return ((w >> 5) & 0xffff) << (16 * ((w >> 21) & 3))


def operands(w):
    return w & 31, (w >> 5) & 31, (w >> 16) & 31


def compare(w, regs):
    need(w & 0xffe0fc1f == 0xeb00001f, "64-bit register CMP")
    _, a, b = operands(w)
    return regs[a], regs[b]


def load(stack, w, regs):
    d = w & 31
    need(d not in regs and d not in (16,29,30,31), "fresh temporary")
    regs[d] = stack[stack_slot(w, True)]


def obligation(name, pre, *claims):
    solver = z.Solver()
    solver.set(timeout=15000)
    solver.add(pre)
    need(solver.check() == z.sat, "empty or unknown precondition " + name)
    solver.add(z.Not(z.And(*claims)))
    status = solver.check()
    need(status == z.unsat, str((name, status, solver.reason_unknown())))
    return name


def witness(name, pre, actual, expected, bindings):
    solver = z.Solver()
    solver.set(timeout=15000)
    solver.add(pre, actual != expected)
    need(solver.check() == z.sat, "mutant not distinguished " + name)
    model = solver.model()
    return dict(name=name, result="sat", executed=False,
                witness={str(v):model.eval(v, model_completion=True).as_long() for v in bindings})


def allocation(words, index, *, mutant=False):
    marker, base, cap, input_slot, output = SITES[index]
    size, state = z.BitVecs("size marker",64)
    r = {31:ZERO}
    load({input_slot:size}, words[0], r)
    address = movz(words[1], 13)
    need(address == marker and words[2] == 0xf94001ae, "LDR x14, [x13] reads site marker")
    r[13], r[14] = bv(address), state
    need(words[3] == 0xf10001df, "CMP x14, #0")
    can_attempt = trap(words, 4, (r[14],ZERO))
    r[10] = bv(movz(words[8], 10))
    flags = compare(words[9],r)

    for i in (10,11,12,13):
        if i == 11:
            r[12] = bv(movz(words[i], 12))
            continue
        w = words[i]
        d, a, b = operands(w)
        mask = w & 0xffe00c00
        need(mask == (0x9a800400 if i == 10 else 0x9a800000)
             and d == {10:11,12:12,13:9}[i], "CSINC or CSEL result")
        condition = predicate((w >> 12) & 15, *flags)
        r[d] = z.If(condition, r[a], r[b] + (1 if i == 10 else 0))
    need(words[14] == 0xf90001ab, "STR x11, [x13] updates only the site marker")
    result = {}
    for w in words[15:19]:
        offset = stack_slot(w, False)
        need(offset not in result, "disjoint result words")
        result[offset] = r[w & 31]
    need(set(result) == set(range(output,output+32,8)), "exact result extent")
    ok = z.ULE(size,cap)
    ptr, length, flag, pad = (result[output+x] for x in (0,8,16,24))
    if mutant:
        return witness("allocation equality refused", z.And(state==0,size==cap), flag == 1, ok, [size,state])
    widened_end = z.ZeroExt(1,ptr)+z.ZeroExt(1,length)
    return [
        obligation("nonzero_marker_traps_before_writes", state!=0, z.Not(can_attempt)),
        obligation("zero_marker_enters", state==0, can_attempt),
        obligation("success_and_mark", z.And(can_attempt,ok),
                   ptr==base,length==size,flag==1,pad==0,r[11]==1,
                   z.ULE(widened_end,base+cap), z.ULE(widened_end,RW_END)),
        obligation("failure_and_no_mark",z.And(can_attempt,z.Not(ok)),
                   ptr==0,length==0,flag==0,pad==0,r[11]==0),
        obligation("zero_size_success_without_bytes",z.And(can_attempt,size==0),
                   length==0,flag==1,ptr==base),
    ]


def copy(words, *, mutant=False):
    count, dst_len, src_len, i, q = z.BitVecs("count dst_len src_len i q",64)
    initial = dict(zip(COPYSLOTS,(bv(DEST),bv(STAGE),count,dst_len,src_len),strict=True))
    r = {}
    for w in words[:5]:
        load(initial, w, r)
    need(len(r) == 5 and set(r) == {9,10,13,14,17}, "five copy operands")
    pass_dest = trap(words, 6, compare(words[5],r))
    pass_source = trap(words, 11, compare(words[10],r))
    enter = z.And(pass_dest,pass_source)
    pre = z.And(z.ULE(src_len,CAP),z.ULE(dst_len,CAP))
    valid = z.And(z.ULE(count,src_len),z.ULE(count,dst_len))
    if mutant:
        return witness("destination equality refused",
                       z.And(pre,count==1,src_len==1,dst_len==1),enter,valid,[count,dst_len,src_len])
    need(words[15] & 0xff000000 == 0xb4000000 and 15 + branch(words[15]) == 22, "CBZ after loop")
    skip = r[words[15] & 31] == 0
    results = [
        obligation("both_exact_bounds", pre, enter==valid),
        obligation("destination_trap",z.And(pre,z.UGT(count,dst_len)),z.Not(pass_dest)),
        obligation("source_trap",z.And(pre,z.ULE(count,dst_len),z.UGT(count,src_len)),
                   pass_dest,z.Not(pass_source)),
        obligation("empty_skips_loop",z.And(pre,enter),skip==(count==0)),
        obligation("loop_initial_state",z.And(pre,enter,z.Not(skip)),r[9]==DEST,r[10]==STAGE,r[13]==count),
    ]

    # Induction over the number of bytes already copied. M is arbitrary
    # initial memory, T is memory at iteration i. q is an arbitrary byte
    # address, including addresses outside either buffer.
    M, T = (z.Array(key,z.BitVecSort(64),z.BitVecSort(8)) for key in ("M","T"))
    def invariant(addr, done):
        delta = addr-bv(DEST)
        return z.If(z.And(z.UGE(addr,DEST),z.ULT(delta,done)), M[bv(STAGE)+delta], M[addr])

    results.append(obligation("initial_memory", pre, M[q]==invariant(q,ZERO)))
    step = z.And(pre,valid,z.ULT(i,count))
    r.update({9:bv(DEST)+i,10:bv(STAGE)+i,13:count-i})
    w = words[16]
    d,a,_ = operands(w)
    need(w & 0xffc00000 == 0x39400000 and d == 14, "LDRB")
    read = r[a] + ((w >> 10) & 4095)
    value = T[read]
    w = words[17]
    d,a,_ = operands(w)
    need(w & 0xffc00000 == 0x39000000 and d == 14, "STRB of loaded byte")
    write = r[a] + ((w >> 10) & 4095)
    next_mem = z.Store(T,write,value)
    for j in (18,19,20):
        w = words[j]
        d,a,_ = operands(w)
        need(w & 0xffc00000 == (0xf1000000 if j == 20 else 0x91000000)
             and d == (10,9,13)[j-18], "ADD or SUBS immediate")
        amount = (w >> 10) & 4095
        r[d] = r[a] + (-amount if j == 20 else amount)
    w = words[21]
    need(w & 0xff000010 == 0x54000000 and 21 + branch(w) == 16, "conditional loop back-edge")
    repeat = predicate(w & 15, r[13], ZERO)
    results.extend([
        obligation("valid_read_write_extent",step,read==STAGE+i,write==DEST+i,
                   z.UGE(read,STAGE),z.ULT(read,STAGE+src_len),
                   z.UGE(write,DEST),z.ULT(write,DEST+dst_len),read!=write),
        obligation("inductive_frame_and_value",
                   z.And(step,T[q]==invariant(q,i),T[read]==invariant(read,i)),
                   next_mem[q]==invariant(q,i+1)),
        obligation("pointer_step_and_decreasing_variant",step,
                   r[10]==STAGE+i+1,r[9]==DEST+i+1,r[13]==count-(i+1),
                   z.ULT(r[13],count-i),repeat==z.ULT(i+1,count)),
        obligation("exit_has_exact_length",z.And(step,z.Not(repeat)),i+1==count,r[13]==0),
    ])
    return results


def prove(directory):
    reports, mutants = [], []
    for name, digest in IMAGES.items():
        image = (directory/(name+".arm")).read_bytes()
        end = validate(name,image)
        windows = []

        def section(kind, offset, count):
            stop = offset + 4*count
            need(8192 <= offset < stop <= end and offset % 4 == 0,"inside executable text")
            window = image[offset:stop]
            windows.append(dict(kind=kind, file_start=offset, file_end=stop,
                                words=count, sha256=pin(window)))
            return unpack_from("<"+str(count)+"I",image,offset)

        offsets = [0x2038]
        if name != "large":
            offsets.append(0x2394 if name == "fused" else 0x274c)
        for i,offset in enumerate(offsets):
            words = section("allocation"+str(i),offset,19)
            windows[-1]["unsat"] = allocation(words,i)
            if name == "fused":
                need(words[10] == 0x9a9f87eb, "CSET LS anchor")
                # CSET LS -> CSET LO. The mutant exists only as an operand tuple.
                changed = words[:10]+(0x9a9f27eb,)+words[11:]
                mutants.append(allocation(changed,i,mutant=True))
        if name != "large":
            words = section("copy",offsets[1]+0x150,22)
            windows[-1]["unsat"] = copy(words)
            if name == "fused":
                need(words[6] == 0x54000089, "B.LS anchor")
                changed = words[:6]+(0x54000083,)+words[7:]
                mutants.append(copy(changed,mutant=True))
        reports.append(dict(name=name,sha256=digest,rx_file_end=end,windows=windows))
    return dict(schema="hia.experimental.a64-owner-proof.v1", status="PASS", z3=z.get_version_string(),
                checker_sha256=pin(Path(__file__).read_bytes()), images=reports, mutations=mutants,
                proof_count=sum(len(w["unsat"]) for r in reports for w in r["windows"]),
                covered_words=sum(w["words"] for r in reports for w in r["windows"]),
                rw_extent=[RW_START,RW_END], stage=[STAGE,STAGE+CAP],
                sites=[dict(marker=m,buffer=[b,b+c],length_sp=s,result_sp=[o,o+32]) for m,b,c,s,o in SITES],
                copy_slots=dict(zip(("destination","source","count","dest_len","source_len"),COPYSLOTS,strict=True)),
                conditional=True, complete_compiler_proof=False, execution=False,
                assumptions=["valid 32 KiB stack frame disjoint from ELF mappings",
                             "operands in specified SP slots at each cut",
                             "stage and exact buffers at recorded addresses, lengths bounded by one MiB",
                             "sequential ordinary memory and no concurrent writes",
                             "Linux AArch64 exit_group terminates with status 86",
                             "modeled instruction subset and Z3 are trusted"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("report", type=Path)
    args = cli.parse_args()
    result = prove(args.directory)
    data = json.dumps(result, sort_keys=True, indent=2).encode()+b"\n"
    with args.report.open("xb") as stream:
        stream.write(data)
    print(pin(data), result["proof_count"], result["covered_words"], len(result["mutations"]))
