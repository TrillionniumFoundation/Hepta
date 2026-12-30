# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Fixed three-buffer text and Apple ABI checks. No object loading."""
from collections import Counter
from hashlib import sha256
import re
from struct import pack, unpack_from

PROLOGUE = pack("<II", 0xa9bf7bfd, 0x910003fd)
RETURN = pack("<III", 0x910003bf, 0xa8c17bfd, 0xd65f03c0)
OLD = pack("<III", 0xd2800ac0, 0xd2800bc8, 0xd4000001)
NEW = pack("<III", *(3*[0xd4200ac0]))
SIGNATURE = rb"^fn \w+\(\w+:readbuf,\w+:mutbuf,\w+:mutbuf\) -> \(u32\) effects\(read,write,trap\) entry\(\w+\)$"


def need(ok, label):
    if not ok:
        raise ValueError(label)


def digest(data):
    return sha256(data).hexdigest()


def read(path, pin):
    data = path.read_bytes()
    need(not path.is_symlink() and digest(data) == pin, path.name)
    return data


def indexed(raw, body):
    names = re.findall(rb"^fn ([A-Za-z_][A-Za-z0-9_]*)\(", raw, re.M)
    need(names and len(names) == len(set(names)) and b"\nexports(" not in raw, "local names")
    need(re.fullmatch(SIGNATURE, raw.splitlines()[1]), "three-buffer entry")
    starts = []
    for m in re.finditer(re.escape(PROLOGUE), body):
        at = m.start()
        if at % 4 == 0:
            sub, = unpack_from("<I", body, at+8)
            need(sub & 0xffc003ff == 0xd14003ff and 0 < ((sub >> 10) & 4095), "SP decrement")
            starts.append(at)
    need(len(names) == len(starts) and starts[0] == 0, "one prologue per name")
    # The first function accepts (pointer, length) in x0/x1, x2/x3 and x4/x5.
    first = unpack_from("<7I", body, 12)
    need(first == (0xd2800ff0, 0xf90203e0, 0xf90207e1, 0xf9020be2, 0xf9020fe3,
                   0xf90213e4, 0xf90217e5), "budget and argument slots")
    return [(name.decode(), False, start) for name, start in zip(names, starts)]


def replacement(original):
    positions = []
    for m in re.finditer(re.escape(OLD), original):
        at = m.start()
        need(at >= 4 and at % 4 == 0 and
             unpack_from("<I", original, at-4)[0] & 0xfffffff0 == 0x54000080, "B.cond +16")
        positions.append(at)
    return original.replace(OLD, NEW), positions


def decode(dis, code, symbols, guards):
    starts = {offset for _, _, offset in symbols}
    boundaries = sorted(starts) + [len(code)]
    pages = Counter(str((unpack_from("<I", code, p+8)[0] >> 10) & 4095) for p in starts)
    need(not re.search(rb"\b[wx](?:1[89]|2[0-8])\b|<unknown>|\t(?:svc|br|blr|udf|hvc|smc|\.\w+)\b", dis),
         "x18, callee-saved register or unknown control transfer")
    need(dis.count(b"\tbrk\t") == dis.count(b"\tbrk\t#0x56\n") == 3*len(guards), "BRK #86")
    offsets = re.findall(rb"^([a-f0-9]{16})\t", dis, re.M)
    need(len(offsets)*4 == len(code) and all(int(key, 16) == 4*i for i, key in enumerate(offsets)),
         "every decoded address")
    returns = re.findall(rb"^([a-f0-9]{16})\tret$", dis, re.M)
    need(all(code[int(s, 16)-8:int(s, 16)+4] == RETURN for s in returns), "frame restore")
    need(dis.count(b"\tstp\tx29, x30, [sp, #-0x10]!\n") == len(starts) and
         dis.count(b"\tmov\tx29, sp\n") == len(starts) and
         dis.count(b"\tldp\tx29, x30, [sp], #0x10\n") == len(returns) and
         dis.count(b"\tmov\tsp, x29\n") == len(returns), "frame chain")
    current = 0
    calls = branches = 0
    for m in re.finditer(rb"^([a-f0-9]{16})\t(bl|b|b\.[a-z]+|cbnz|cbz)\t", dis, re.M):
        at = int(m[1], 16)
        while at >= boundaries[current+1]:
            current += 1
        word, = unpack_from("<I", code, at)
        if m[2] in (b"b", b"bl"):
            bits = 26
            immediate = word & 0x3ffffff
        else:
            bits = 19
            immediate = (word >> 5) & 0x7ffff
        half = 1 << (bits-1)
        dest = at+4*((immediate ^ half)-half)
        if m[2] == b"bl":
            need(dest in starts and word >> 26 == 37, "internal call")
            calls += 1
        else:
            need(boundaries[current] <= dest < boundaries[current+1], ("branch", at, dest))
            branches += 1
    return dict(instructions=len(offsets), calls=calls, branches=branches, returns=len(returns),
                functions=len(starts), guards=len(guards)), pages
