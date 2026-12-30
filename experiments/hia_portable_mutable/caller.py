"""Fixed input records for a fresh Linux process per call, including traps."""
from collections import Counter
from hashlib import sha256
import os
import signal
import struct
import subprocess

from fixtures import MAX64, expected, vectors

SPAN = 65536
BYTES = 6 * SPAN
DRIVER = r"""
typedef unsigned char byte;
typedef unsigned long long u64;
extern long protect(byte *, u64, unsigned);
extern byte *map_data(void);
enum { SPAN = 65536 };
/* Only two sentinels represent numerical ABI controls. All other pointers
 * are offsets into the private test data mapping. */
static byte *at(byte *pages, u64 offset) {
    if (offset == 0 || offset == ~0ULL) return (byte *)offset;
    return pages + offset;
}
"""
MAIN = r"""
int check_all(void) {
    byte *pages = map_data();
    if ((u64)pages >= (u64)-4095) return 1;
    if (protect(pages, SPAN, 0) || protect(pages+SPAN, SPAN, 1)
        || protect(pages+2*SPAN, SPAN, 0) || protect(pages+4*SPAN, SPAN, 0)
        || protect(pages+5*SPAN, SPAN, 1)) return 2;
    const u64 *v = (const u64 *)(pages+5*SPAN);
    if ((v[1] >= 5*SPAN && v[1] != ~0ULL) || (v[3] >= 5*SPAN && v[3] != ~0ULL)) return 3;
    const byte *src = at(pages, v[1]);
    byte *dst = at(pages, v[3]);
    u64 answer;
    switch (v[0]) {
"""


def caller(arities):
    lines = [DRIVER]
    for name, arity in arities.items():
        signature = "const byte *, u64, byte *, u64" + ", unsigned"*arity
        lines.append(f"extern u64 {name}({signature});")
    lines.append(MAIN)
    for index, (name, arity) in enumerate(arities.items()):
        extras = "".join(f", (unsigned)v[{5+j}]" for j in range(arity))
        lines.append(f"    case {index}: answer = {name}(src,v[2],dst,v[4]{extras}); break;")
    lines += ["    default: return 4;", "    }",
              "    return (v[7] == ~0ULL || answer != v[7]) ? 5 : 0;", "}", ""]
    return "\n".join(lines)


def vm_cases(program, name):
    from hepta.hia_agent_buffers import reference_observation
    for src, dst, args in vectors(name):
        buffers = [dict(bytes_hex=src.hex()), dict(bytes_hex=dst.hex())]
        case = dict(function=name, arguments=[*buffers, *args])
        state = reference_observation(program, case, ((name, 65535),), steps=3_000_000, heap=4 << 20)
        if state["status"] not in ("returned", "trapped"):
            raise ValueError((name, state["status"]))
        observed = state["values"][0] if state["status"] == "returned" else state["trap_code"]
        answer, after = expected(name, src, dst, args)
        if (observed != answer or [b["sha256"] for b in state["buffers"]] !=
                [sha256(b).hexdigest() for b in (src, after)]):
            raise ValueError((name, len(src), len(dst), args, observed, answer))
        yield src, dst, args, answer, after


def packets(serial, name, cases):
    for src, dst, args, answer, after in cases:
        n, m = len(src), len(dst)
        layouts = [(SPAN, 3*SPAN), (2*SPAN-n, 4*SPAN-m)]
        if not n or not m:
            layouts += [(SPAN if n else 0, 3*SPAN if m else 0)]
            if not n:
                layouts += [(3*SPAN, 3*SPAN)]
            else:
                layouts += [(SPAN, SPAN)]
        if name == "copy_prefix" and n == m == 8:
            layouts += [(3*SPAN+64, 3*SPAN+72), (3*SPAN+72, 3*SPAN+64)]
        first, second, *_ = (*args, 0, 0)
        result = MAX64 if answer == "bounds" else answer
        kind = "returned"
        if result == MAX64:
            kind = "trap_committed" if dst != after else "trap_unchanged"
        for a, b in layouts:
            v = (serial, a, n, b, m, first, second, result)
            yield kind, v, src, dst, after

    # These descriptors cannot be represented in the snapshot VM. Validate the
    # explicit foreign contract directly, with the entire mapping unchanged.
    p, q = SPAN+64, 3*SPAN+64
    controls = [
        (0, SPAN, q, 1, 1), (0, 1, q, 1, 2), (MAX64, 1, q, 1, 3),
        (p, 1, 0, SPAN, 1), (p, 1, 0, 1, 2), (p, 1, MAX64, 1, 3),
        (0, 1, MAX64, SPAN, 2), (MAX64, MAX64, 0, 0, 1), (p, 1, MAX64, MAX64, 1),
        (q, 8, q, 8, 4), (q, 8, q+7, 8, 4), (q+7, 8, q, 8, 4),
        (q, 8, q+2, 4, 4), (q+2, 4, q, 8, 4),
    ]
    for a, n, b, m, status in controls:
        yield f"abi_{status}", (serial, a, n, b, m, 0, 0, status << 32), b"", b"", b""


def mapping(record):
    kind, fields, src, dst, after = record
    image = bytearray(b"\xd3") * BYTES
    a, b = fields[1], fields[3]
    if src:
        image[a:a+len(src)] = src
    if dst:
        image[b:b+len(dst)] = dst
    struct.pack_into("<8Q", image, 5*SPAN, *fields)
    initial = bytes(image)
    if after:
        image[b:b+len(dst)] = after
    if len(initial) != BYTES or len(image) != BYTES:
        raise ValueError(kind)
    return initial, image


def signature(records):
    digest = sha256()
    for record in records:
        for block in mapping(record):
            digest.update(block)
    return digest.hexdigest()


def run_all(cmd, work, env, records):
    counts = Counter()
    for record in records:
        kind, fields, *_ = record
        initial, after = mapping(record)
        fd = os.memfd_create("hia-mutable-test")
        try:
            if os.pwrite(fd, initial, 0) != BYTES:
                raise ValueError("short initial write")
            result = subprocess.run(cmd, cwd=work, stdin=fd, capture_output=True, env=env, timeout=10)
            expected_exit = -signal.SIGILL if kind.startswith("trap") else 0
            if (result.returncode != expected_exit or result.stdout or (not expected_exit and result.stderr)):
                raise ValueError((kind, fields, result.returncode, result.stderr[:120]))
            if os.pread(fd, BYTES+1, 0) != after:
                raise ValueError(("memory disagreement", kind, fields))
        finally:
            os.close(fd)
        counts[kind] += 1
    return dict(total=len(records), compared_bytes_per_call=BYTES, outcomes=dict(counts))
