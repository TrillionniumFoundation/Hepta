# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independent frame map and ABI reconstruction for the designated, pinned source ledgers."""
from collections import Counter
import re
from model_win import (need, u32, words, parse_elf, ENTRY, GUARD, STOP, FINISH, TYPED, PROBE,
                       rebuild, coff, reverse, old_frames)
from verify import expected_elf
import model as apple
import a64

ARENA = words(0xd280800c, 0xd14007ff, 0xf90003fe, 0xf100058c, 0x54ffffa1)
SHIM = words(0x910043ea, 0x915003eb, 0x94000004, 0xf94003fe, 0x915003ff, 0xd65f03c0)
WIN_ARENA = ENTRY+words(0xd280800c)+PROBE+words(0xf100058c, 0x54ffffa1)
MOBILE_ARENA = words(0xd280800c, 0xd14007ff, 0xa9007bfd, 0xf100058c, 0x54ffffa1, 0x910003fd)
WIDE = {"wsp_identity_gate_v1": 128, "wsp_quality_gate_v1": 108, "endpoint_scalar_selector_v1": 18}


def entries(code, syms):
    if not code.startswith(ARENA):
        return list(old_frames(code, syms, False))
    pattern = re.escape(ARENA)+b"|(?:"+re.escape(TYPED)+b")+"
    marks = {m.start(): m.group() for m in re.finditer(pattern, code) if m.start() % 4 == 0}
    starts = sorted(marks)
    need(starts[0] == 0 and all(not b and p in marks for _, b, p, _ in syms), "private arena")
    result = []
    for pos, end in zip(starts, starts[1:]+[len(code)]):
        header = marks[pos]
        dynamic = header == ARENA
        if dynamic:
            need(code[pos+len(header):end] == SHIM and end in marks and marks[end] != ARENA,
                 "arena initializer and hidden call")
        pages = 1024 if dynamic else len(header)//8
        need(dynamic or 1 <= pages <= 16, "page count")
        tail = words(0xf94003fe, 0x914003ff | pages << 10, 0xd65f03c0)
        result.append((pos, end, pages, header, tail))
    return result


def apply_formals(body, pages, count, target):
    """Use the *source* arity. Assert every source-slot load and every spill."""
    need(9 <= count <= 128 and pages <= 16, "wide u32 profile")
    head = words(0x914003ec | pages << 10)
    for i in range(8):
        head += words(0xd3407c00+33*i, 0xf90203e0+2049*i)
    for i in range(count-8):
        head += words(0xb9400188 | (2*i << 10), 0xf90243e8+2048*i)
    need(body.startswith(head), "incoming stack ABI")
    changed = bytearray(body)
    if target == "apple":
        for i in range(count-8):
            changed[68+8*i:72+8*i] = words(0xb9400188 | i << 10)
    if target == "windows":
        changed[:4] = words(0x910043ac)  # x12 = fp + 16 = incoming SP
    return bytes(changed)


def transform(code, syms, frames, arities, target):
    mapping, calls, data, spans = {}, {}, bytearray(), []
    for start, end, pages, head, tail in frames:
        mapping[start] = base = len(data)
        body_start = start+len(head)
        payload = code[body_start:end]
        if start in arities:
            payload = apply_formals(payload, pages, arities[start], target)
        dynamic = head == ARENA
        if target == "windows":
            data += WIN_ARENA if dynamic else ENTRY+PROBE*pages
            epilogue = FINISH
        else:
            data += (MOBILE_ARENA if dynamic else
                     words(0xd14007ff, 0xa9007bfd)*pages+words(0x910003fd))
            epilogue = words(0xa9407bfd)+tail[4:]
        new = payload.replace(tail, epilogue)
        returns = [len(data)+m.start()-base for m in re.finditer(re.escape(epilogue), new)]
        for i in range(0, len(new), 4):
            instruction = u32(new, i)
            if instruction >> 26 == 37:
                disp = ((instruction & 0x3ffffff) ^ (1 << 25))-(1 << 25)
                calls[len(data)+i] = body_start+i+4*disp
        data += new
        spans.append((base, len(data), 0 if dynamic else pages, returns))
    for site, destination in calls.items():
        data[site:site+4] = words(0x94000000 | (((mapping[destination]-site)//4) & 0x3ffffff))
    return bytes(data), [(n, b, mapping[p]) for n, b, p, _ in syms], spans


def verify(objects, arity_by_name):
    elf, android, mac, ios, obj = objects
    code, syms = parse_elf(elf, a64)
    labels = [(n, b, p) for n, b, p, _ in syms]
    wide = {p: arity_by_name[n] for n, b, p in labels if b and n in arity_by_name}
    need(len(wide) == len(arity_by_name), "wide symbol visibility")
    if code.startswith(ENTRY):
        need(not wide, "private profile")
        text = code.replace(GUARD, STOP)
        mobile = darwin = (text, labels)
        body, spans, names = rebuild(code, syms, True)
        family = "private"
    else:
        frames = entries(code, syms)
        mobile = transform(code, syms, frames, wide, "android")[:2]
        darwin = transform(code, syms, frames, wide, "apple")[:2] if wide else mobile
        body, names, spans = transform(code, syms, frames, wide, "windows")
        family = "arena" if code.startswith(ARENA) else "typed"
    need(android == expected_elf(*mobile, a64), "Android ELF")
    need(mac == apple.object_file(*darwin, "macos"), "macOS Mach-O")
    need(ios == apple.object_file(*darwin, "ios"), "iOS Mach-O")
    need(obj == coff(body, spans, names), "COFF incl. unwind records")
    if family != "arena" and not wide:
        need(reverse(obj, family == "private") == code, "COFF inverse")
    for variant in (mobile[0], darwin[0], body):
        need(GUARD not in variant, "obsolete Linux exit")
    need((mobile[0] != darwin[0]) == any(n > 9 for n in wide.values()), "Apple stack stride")
    facts = Counter(programs=1, objects=5, symbols=len(syms), exports=sum(b for n, b, p in labels),
                    public_programs=any(b for n, b, p in labels), guards=code.count(GUARD),
                    frames=len(spans), arenas=sum(p == 0 for _, _, p, _ in spans),
                    wide_parameters=sum(wide.values()), wide_functions=len(wide))
    facts[family] += 1
    return [(code, labels), mobile, darwin, darwin, (body, names)], spans, facts
