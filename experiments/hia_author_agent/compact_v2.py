# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check a HIA-native v2 spelling proposal against the original text and every Core field."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from rename import digest, invoke, pinned, require, wire

IMAGE = "ad15e01d7d94aa9c013e966af304314eaf0ceb95d0f0b8a22f11280479824a91"
V1, V2 = "hia-asm.v1", "hia-asm.v2"
CONST = re.compile(r'const\(\)[ \t]+\{"value":(-?[0-9]+|true|false|null)\}')
CALL = re.compile(r'call(\([^()]*\))[ \t]+\{"function":"([A-Za-z_][A-Za-z_0-9]{0,127})"\}')


def edits(raw, surface):
    from hepta import hia_agent_assembly as asm
    entry = None
    offset = 0
    for number, text in enumerate(raw.decode("utf-8").split("\n"), 1):
        start = offset + len(text) - len(text.lstrip(" \t"))
        offset += len(text.encode()) + 1
        line = text.removesuffix("\r").strip(" \t")
        if surface == V2:
            line = asm._without_comment(line)
        if not line:
            continue
        if surface == V1 and line.startswith(V1):
            yield number, "header", start+9, start+10, b"2"
        elif line.startswith("fn") and (fn := asm._FUNCTION.fullmatch(line)):
            entry = fn[5]
        elif line == "end":
            entry = None
        elif line.startswith(("block ", "block\t")) and (block := asm._BLOCK.fullmatch(line)):
            if block[1] == entry and block[2].strip(" \t") not in ("", "*"):
                a, b = block.span(2)
                yield number, "entry", start+len(line[:a].encode()), start+len(line[:b].encode()), b"*"
        elif "=" in line:
            left, _, rest = line.partition("=")
            rhs = rest.lstrip(" \t")
            if not rhs.startswith(("const(", "call(")):
                continue
            if match := CONST.fullmatch(rhs):
                kind, new = "const", "const " + match[1]
            elif match := CALL.fullmatch(rhs):
                kind, new = "call", "call " + match[2] + match[1]
            else:
                continue
            end = start+len(line.encode())
            yield number, kind, end-len(rhs.encode()), end, new.encode()


def recover(raw, inverse):
    pieces, last = [], 0
    for record in inverse:
        require(type(record) is list and len(record) == 3, "inverse record")
        lo, hi, old = record
        require(type(lo) is int and type(hi) is int and last <= lo < hi <= len(raw) and
                type(old) is str and old and "\n" not in old, "inverse range")
        pieces.extend((raw[last:lo], old.encode()))
        last = hi
    pieces.append(raw[last:])
    return b"".join(pieces)


def preview(tool, raw, source_sha256):
    from hepta import hia_agent_assembly as asm
    require(type(raw) is bytes and digest(raw) == source_sha256, "stale_source")
    pinned(tool, IMAGE)
    before = asm.assemble_program(raw)
    surface = asm.declared_assembly_header(raw)
    candidate = invoke(tool, raw)
    require(0 < len(candidate) <= len(raw) and asm.declared_assembly_header(candidate) == V2,
            "proposal shape")
    # Project the text independently. Verify every unchanged byte and
    # retain the disjoint reverse edits in coordinates of the new text.
    counts, inverse, positions = Counter(), [], []
    last = here = 0
    for line, kind, a, b, new in edits(raw, surface):
        require(last <= a < b <= len(raw), "projection order")
        lo = here + a - last
        hi = lo + len(new)
        require(candidate[here:lo] == raw[last:a] and candidate[lo:hi] == new, "projection mismatch")
        inverse.append([lo, hi, raw[a:b].decode()])
        positions.append([line, kind, a, b, lo, hi])
        counts[kind] += 1
        last, here = b, hi
    require(candidate[here:] == raw[last:] and recover(candidate, inverse) == raw, "source inverse")
    after = asm.assemble_program(candidate)
    require(before.canonical_bytes == after.canonical_bytes, "different Core")
    require(invoke(tool, candidate) == candidate, "second pass")
    pinned(tool, IMAGE)
    return dict(schema="hepta.experimental.hia.compact-v2.v1", source=candidate.decode(),
                source_sha256=digest(candidate), original_sha256=source_sha256, original_surface=surface,
                surface=V2, original_bytes=len(raw), bytes=len(candidate), saved_source_bytes=len(raw)-len(candidate),
                core_sha256=before.sha256, counts=counts, position_digest=digest(wire(positions)),
                inverse=inverse, exact_inverse=True, identical_core=True, idempotent=True,
                native_operator=IMAGE, changed=raw != candidate, requires_review=True, writes_sources=False,
                inputs_executed=False, products_loaded=False, machine_code_checked=False)


def restore(tool, raw, source_sha256, original_sha256, inverse):
    require(type(raw) is bytes and digest(raw) == source_sha256, "stale_source")
    require(type(inverse) is list and len(inverse) <= 16384, "inverse")
    previous = recover(raw, inverse)
    require(digest(previous) == original_sha256, "recovery digest")
    replay = preview(tool, previous, original_sha256)
    require(replay["source"].encode() == raw and inverse == replay["inverse"], "recovery replay")
    return dict(source=previous.decode(), source_sha256=original_sha256, core_sha256=replay["core_sha256"],
                surface=replay["original_surface"], requires_review=True, writes_sources=False,
                inputs_executed=False, products_loaded=False)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("operator", type=Path)
    cli.add_argument("--restore", action="store_true", help="read the JSON preview from stdin")
    arg = cli.parse_args()
    sys.path.insert(0, str(arg.root.resolve(strict=True)))
    operator = arg.operator.absolute()
    if arg.restore:
        from bridge import decode
        packet = decode(sys.stdin.buffer.read((16 << 20) + 1))
        data = restore(operator, packet["source"].encode(), packet["source_sha256"],
                       packet["original_sha256"], packet["inverse"])
        sys.stdout.buffer.write(data["source"].encode())
    else:
        original = sys.stdin.buffer.read((1 << 20) + 1)
        result = preview(operator, original, digest(original))
        print(json.dumps(result, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
