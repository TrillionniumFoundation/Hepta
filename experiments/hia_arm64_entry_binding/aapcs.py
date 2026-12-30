# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Machine-code call discipline checks for the two pinned integer profiles."""
from functools import cache
from struct import unpack


# Finite integer data paths. No vector, system, indirect control, SP adjustment,
# link register, FP or callee-saved write. Buffer operations rely on Core
# semantics and the caller providing disjoint valid byte slices off this frame.
DIRECT = {int(x,16) for x in """
2a0903e9 3800152e 381ffd2e 3840154e 385ffd4e 3900012b 3900012c 39400129
53001d29 8b0b0129 8b0c014a 8b0d0129 8b0d014a 91000529
9a8b1149 9a9f07e9 9a9f17e9 9a9f27e9 9a9f37e9 9a9f87e9 9a9f97e9
9aca092c 9aca2129 9aca2529 9b0a7d29 9b0aa589 aa0903ea aa0a0129 aa0a03eb
aa0b03ec aa0c03e9 aa0c03ed ab0a0129 ca0a0129 cb0a018c cb0a01ad cb0b01ce
cb0c01ce d10021ad dac00d29 dac00d6b ea0a0129 eb0a0129 eb0a013f eb0c015f
eb0c017f eb0d015f eb0d017f eb0e017f eb0e019f eb0e01bf f100013f f100015f
f100056b f10005ad f100219f f10021bf f100815f f101015f f800852e f840854e f900012b f9400129
""".split()}
OWNED = {int(x,16) for x in """
38001404 38226803 38236804 3823681f 38266804 38401444 38626800 38666844
8a010000 8b010000 8b01014a 8b020000 8b040000 8b050042 9a821020 9a889042
9a9f07e0 9a9f17e0 9a9f27e0 9a9f37e0 9a9f87e0 9a9f87e2 9a9f9001 9a9f97e0
9ac10800 9ac10802 9ac12000 9ac12400 9b017c00 9b018040 aa0003e2 aa010000
aa0103e0 aa0103e3 aa0203e4 aa0303e5 aa0403e6 aa0a03e0 ca010000 cb010000
cb020021 cb020024 cb040027 cb050067 cb0a0162 d1000463 d10004c6 d3400000
d3401c00 d3407c00 d4200040 d4200080 d42000a0 eb01001f eb01005f eb01007f
eb01009f eb02001f eb0300bf eb0700df eb08005f f100001f f10004c6 f100209f
f101003f f8226803 f8626800
""".split()}
WRAP = (0xd280800c,0xd14007ff,0xf90003fe,0xf100058c,0x54ffffa1,0x910043ea,
        0x915003eb,0x94000004,0xf94003fe,0x915003ff,0xd65f03c0)
FAULT = (0xd2800ac0,0xd2800bc8,0xd4000001)
CALL = (0x910003e0,0xf1000610,0x54000082)+FAULT
AFTER = (0xaa0003e9,0x91000610)
RET = 0xd65f03c0


def require(ok,why):
    if not ok:
        raise ValueError(why)


def local_frames(raw,locals_,kind):
    code = unpack(f"<{len(raw)//4}I",raw)
    owned = kind == "owned"
    data = OWNED if owned else DIRECT
    frames,edges = {},{}
    for key,off,n in locals_:
        start,end = off//4,(off+n)//4
        i = start
        if owned:
            if code[i] == WRAP[0]:
                require(code[i:i+11] == WRAP,"arena wrapper")
                i += 11
            head = i
            while code[i:i+2] == (0xd14007ff,0xf90003fe):
                i += 2
            pages = (i-head)//2
            require(1 <= pages <= 20,"saved link")
            ret = (0xf94003fe,0x914003ff | pages<<10,RET)
            frames[head] = pages*4096
        else:
            head = i
            pages = code[i+2]>>10 & 4095
            require(8 <= pages <= 14 and code[i:i+3] == (0xa9bf7bfd,0x910003fd,0xd14003ff | pages<<10),"frame")
            i += 3
            if i == 3:
                require(code[i] == 0xd2800ff0,"127 calls")
                i += 1
            ret = (0x910003bf,0xa8c17bfd,RET)
            frames[head] = pages*4096+16
        edges[head] = set()
        floor = i
        targets,interior = set(),set()
        while i < end:
            w = code[i]
            if w in data:
                i += 1
                continue
            if w == ret[0] and code[i:i+3] == ret:
                interior.update((i+1,i+2))
                i += 3
                continue
            if not owned:
                if w == CALL[0] and code[i:i+6] == CALL and code[i+7:i+9] == AFTER:
                    interior.update(range(i+1,i+9))
                    i += 6
                    w = code[i]
                    require(w >> 26 == 37,"call")
                elif w == FAULT[0] and code[i:i+3] == FAULT:
                    interior.update((i+1,i+2))
                    i += 3
                    continue
                elif w == 0x914023ef:
                    interior.add(i+1)
                    i += 1
                    w = code[i]
                    require(w >> 22 in (0x3e4,0x3e5) and (w>>5 & 31) == 15,"high frame")
            if w>>26 == 37:
                target = i+((w & 0x3ffffff)^0x2000000)-0x2000000
                require(owned or i in interior and target != 0,"counted call")
                edges[head].add(target)
                i += 1 if owned else 3
                continue
            if w>>26 == 5:
                targets.add(i+((w & 0x3ffffff)^0x2000000)-0x2000000)
            elif w>>24 in (0x54,0xb4,0xb5):
                require(w>>24 != 0x54 or w&16 == 0,"conditional branch")
                targets.add(i+(((w>>5) & 0x7ffff)^0x40000)-0x40000)
            elif w>>22 in (0x3e4,0x3e5):
                base,index,reg = w>>5 & 31,w>>10 & 4095,w & 31
                require(reg < (17 if owned else 15) or reg == 31,"caller-save scalar")
                if base == 0:
                    require(not owned and w>>22 == 0x3e5 and index < 128,"call arguments")
                elif base == 15:
                    require(i in interior and index+4096 < pages*512,"high slot")
                else:
                    require(base == 31 and int(owned) <= index < pages*512,"frame slot")
            elif w>>23 in (0x1a5,0x1e5):
                require((w&31) < (17 if owned else 15),"move immediate")
            else:
                raise ValueError((key,i,hex(w)))
            i += 1
        require(i == end and (code[end-1] == RET or code[end-1]>>26 == 5),"function boundary")
        require(all(floor <= t < end and t not in interior for t in targets),"branch")
    require(all(children <= frames.keys() for children in edges.values()),"direct targets")
    if not owned:
        return max(frames.values())*128

    @cache
    def longest(node):
        require(node not in active,"recursive arena")
        active.add(node)
        bound = frames[node]+max((longest(c) for c in edges[node]),default=0)
        active.remove(node)
        return bound

    active = set()
    return (4<<20)+longest(11)
