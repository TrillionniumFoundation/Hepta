# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Optional authoring path for the frozen catalog and the HIA query program."""
import json
from pathlib import Path
import re
import sys

BODY = r'''
def query(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(w) < 32768 or length(o) < 4096:
        return NO_SPACE
    n = length(s)
    if n < 4 or n > 38:
        return INVALID
    if byte(s, n - 1) == 10:
        n = n - 1
    if n < 4:
        return INVALID
    mode = byte(s, 0) | (byte(s, 1) << 8) | (byte(s, 2) << 16) | (byte(s, 3) << 24)
    if n == 4:
        if mode == HELP:
            return guide(o)
        if mode == DEMO:
            return example(o)
        return INVALID
    if n < 6 or n > 37 or byte(s, 4) != 32:
        return INVALID
    if mode != SPEC and mode != FIND and mode != NEAR:
        return INVALID
    k = 5
    while k < n:
        c = byte(s, k)
        if (c < 97 or c > 122) and (c < 48 or c > 57) and c != 95 and c != 46:
            return INVALID
        k = k + 1
    init_catalog(w)
    return search(s, o, w, mode, n - 5)

def search(s:readbuf, o:mutbuf, w:mutbuf, mode:u64, size:u64) -> u64:
    record = 0
    cursor = 1
    store(o, 0, 91)
    best = 2
    while record < CATALOG_END:
        width = byte(w, record)
        info = byte(w, record + 1) | (byte(w, record + 2) << 8)
        key = record + 3
        if mode == NEAR:
            cost = distance(s, w, key, width, size)
            if cost < best:
                best = cost
                cursor = 1
            if cost == best:
                cursor = append_name(o, w, cursor, key, width)
        else:
            matched = prefix(s, w, key, width, size)
            if matched == 1:
                if mode == SPEC:
                    if width == size:
                        i = 0
                        while i < info:
                            store(o, i, byte(w, key + width + i))
                            i = i + 1
                        return info
                else:
                    cursor = append_name(o, w, cursor, key, width)
        record = key + width + info
    if mode == SPEC:
        return INVALID
    store(o, cursor, 93)
    store(o, cursor + 1, 10)
    return cursor + 2

def prefix(s:readbuf, w:mutbuf, key:u64, width:u64, size:u64) -> u64:
    if size > width:
        return 0
    i = 0
    while i < size:
        if byte(s, 5 + i) != byte(w, key + i):
            return 0
        i = i + 1
    return 1

def append_name(o:mutbuf, w:mutbuf, cursor:u64, key:u64, width:u64) -> u64:
    if cursor != 1:
        store(o, cursor, 44)
        cursor = cursor + 1
    store(o, cursor, 34)
    cursor = cursor + 1
    i = 0
    while i < width:
        store(o, cursor + i, byte(w, key + i))
        i = i + 1
    store(o, cursor + width, 34)
    return cursor + width + 1

def distance(s:readbuf, w:mutbuf, key:u64, width:u64, size:u64) -> u64:
    i = 0
    while i <= width:
        store(w, ROW + i, i)
        i = i + 1
    pos = 0
    while pos < size:
        diag = pos
        left = pos + 1
        store(w, ROW, left)
        col = 0
        while col < width:
            above = byte(w, ROW + col + 1)
            swap = diag + choose(byte(s, 5 + pos) == byte(w, key + col), 0, 1)
            gap = choose(left < above, left, above) + 1
            left = choose(swap < gap, swap, gap)
            store(w, ROW + col + 1, left)
            diag = above
            col = col + 1
        pos = pos + 1
    return byte(w, ROW + width)
'''


def line(value):
    return (json.dumps(value, ensure_ascii=True, separators=(",", ":"), sort_keys=True) + "\n").encode()


def embed(name, data):
    # Split constant initialization so each HIA function fits the ordinary profile.
    chunks = []
    calls = [f"def {name}(out:mutbuf) -> u64:"]
    for start in range(0, len(data), 384):
        chunk = data[start:start+384]
        label = f"{name}_{start}"
        calls.append(f"    {label}(out)")
        chunks.append(f"def {label}(out:mutbuf) -> u64:")
        for i in range(0, len(chunk), 8):
            n = int.from_bytes(chunk[i:i+8], "little")
            chunks.append(f"    store_word(out, {start+i}, {n})")
        chunks.append("    return 0\n")
    calls.append(f"    return {len(data)}\n")
    return "\n".join(calls + chunks)


def generate(root):
    exp = root / "experiments"
    sys.path[:0] = [str(root), str(exp / "hia_agent_teach"), str(exp / "hia_a64_self")]
    from author import source
    from teach import guide, spec, STARTER
    data = bytearray()
    brief = guide()
    names = brief["opcodes"]
    for name in names:
        if not re.fullmatch(r"[a-z0-9_.]{1,32}", name):
            raise ValueError(name)
        body = line(spec(name))
        if len(body) > 4096:
            raise ValueError("response too large")
        data.extend(bytes([len(name)]) + len(body).to_bytes(2, "little") + name.encode() + body)
    brief["steps"][-1] = "Use spec for the exact contract. Review near candidates manually. Reassemble after any change."
    brief["queries"] = {"help": "this guide", "demo": "v2 source",
                        "spec NAME": "opcode contract", "find PREFIX": "names starting with PREFIX",
                        "near NAME": "nearest names at edit distance up to two, ties preserved"}
    brief["routes"].update(wide="HBW1, explicit wide u32", binary64="HBF1, research only")
    brief["rule"] = "A Core rule does not guarantee a target profile supports that instruction. Check the assembler exit status."
    example = STARTER.encode()
    if (len(data) > 32000 or len(line(brief)) > 4096 or len(example) > 4096 or
            len(line(names)) > 4096):
        raise ValueError("catalog exceeds static budgets")
    constants = {key.upper(): int.from_bytes(key.encode(), "little")
                 for key in ("help", "demo", "spec", "find", "near")}
    constants.update(ROW=32000, CATALOG_END=len(data))
    text = re.sub(r"\b[A-Z_]+\b", lambda m: str(constants.get(m[0], m[0])), BODY)
    text += "\n" + embed("init_catalog", data)
    text += "\n" + embed("guide", line(brief))
    text += "\n" + embed("example", example)
    return source(text=text, module="selfhost_exec")


if __name__ == "__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(strict=True)))
