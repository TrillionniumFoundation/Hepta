# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Optional HIA source generator for the offline target selector."""
import json
from pathlib import Path
import sys

TARGETS = ["x86_64-unknown-linux-gnu", "aarch64-unknown-linux-gnu",
           "aarch64-linux-android", "arm64-apple-macos13", "arm64-apple-ios16.0",
           "x86_64-pc-windows-msvc"]
TAGS = [b"x86_64g\n", b"linux64\n", b"android\n", b"macos13\n", b"ios16.0\n", bytes(8)]
# Each profile has an explicit module index. Zero is reserved for discovery.
MODES = {"flow": [3, 3, 3, 3, 3, 6], "buffer": [4]*5 + [14], "mutable": [5]*5 + [15],
         "rollback": [13]*5 + [16],
         "reg": [7, 8, 0, 0, 0, 9], "check": [10, 11]}
MODULES = ["route", "frontend", "flow", "buffer", "mutable", "win", "xreg", "areg", "wreg",
           "xcheck", "acheck", "guide", "rollback", "wbuf", "wmut", "wback"]

ROUTER = r'''
def route(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    n = length(s)
    if length(o) < 1048576:
        return NO_SPACE
    if n < 4 or n > 1048560:
        return INVALID
    word = byte(s, 0) | (byte(s, 1) << 8) | (byte(s, 2) << 16) | (byte(s, 3) << 24)
    if word == HELP or word == DEMO or word == SPEC or word == FIND or word == NEAR:
        return forward(s, o, 0, 12, 0)
    k = 0
    while k < n and k < 48 and byte(s, k) != 10:
        k = k + 1
    if k == 7 and (n == 7 or n == 8):
        if word == TARGET and byte(s, 4) == 101 and byte(s, 5) == 116 and byte(s, 6) == 115:
            return catalog(o)
    if k == 48 or k + 1 >= n:
        return INVALID
'''

FORWARD = r'''
    return INVALID

def forward(s:readbuf, o:mutbuf, start:u64, mode:u64, tag:u64) -> u64:
    n = length(s)
    if start >= n or n - start > length(o) - 16:
        return INVALID
    store_word(o, 0, mode)
    store_word(o, 8, tag)
    i = 0
    while i + 8 <= n - start:
        store_word(o, 16 + i, load_word(s, start + i))
        i = i + 8
    while i < n - start:
        store(o, 16 + i, byte(s, start + i))
        i = i + 1
    return 16 + i

def catalog(o:mutbuf) -> u64:
    store_word(o, 0, 0)
    store_word(o, 8, 0)
'''


def literal(raw):
    return int.from_bytes(raw, "little")


def generate(root):
    sys.path[:0] = [str(root / "experiments/hia_a64_self"), str(root)]
    from author import source
    body = ROUTER.replace("TARGET", str(literal(b"targ")))
    for cmd in ("help", "demo", "spec", "find", "near"):
        body = body.replace(cmd.upper(), str(literal(cmd.encode())))
    profiles = {}
    for profile, numbers in MODES.items():
        if profile == "rollback":
            body += "    return more(s, o, k)\n\ndef more(s:readbuf, o:mutbuf, k:u64) -> u64:\n"
        profiles[profile] = []
        for target, number, tag in zip(TARGETS, numbers, TAGS):
            if not number:
                continue
            profiles[profile].append(target)
            line = (profile + " " + target).encode()
            full = len(line) & ~7
            tests = [f"k == {len(line)}"]
            for pos in range(0, full, 8):
                tests.append(f"load_word(s, {pos}) == {literal(line[pos:pos+8])}")
            if len(line) > full:
                tests.append(f"load_word(s, {len(line)-8}) == {literal(line[-8:])}")
            body += "    if " + " and ".join(tests) + ":\n"
            body += f"        return forward(s, o, k + 1, {number}, {literal(tag)})\n"
    body += FORWARD
    desc = dict(host=TARGETS[0], profiles=profiles, max_request_bytes=1048560,
                request="profile SPACE target LF payload", tools=["help", "demo", "spec", "near", "find"],
                inputs={"flow": "u32 v1/v2", "buffer": "read-only borrow v1/v2",
                        "mutable": "separate read and write borrows v1/v2",
                        "rollback": "mutable with private staging until success, output copy on commit",
                        "reg": "HIAREG01 plan", "check": "trusted HIAREG01 interface line + ELF"},
                effects={"executes_output": False, "automatic_fallback": False},
                example="flow " + TARGETS[0] + "\n<source from demo>")
    raw = (json.dumps(desc, sort_keys=True, separators=(",", ":")) + "\n").encode()
    if len(raw) > 2048:
        raise ValueError("catalog")
    for i in range(0, len(raw), 8):
        body += f"    store_word(o, {16+i}, {literal(raw[i:i+8])})\n"
    body += f"    return {16+len(raw)}\n"
    return source(text=body, module="pipeline_native")


if __name__ == "__main__":
    sys.stdout.buffer.write(generate(Path(sys.argv[1]).resolve(strict=True)))
