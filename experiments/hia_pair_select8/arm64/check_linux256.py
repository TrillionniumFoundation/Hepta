"""Cross-check the Linux AArch64 HIA writer against Clang and QEMU."""
from collections import Counter
import fcntl
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BASE = 0x400000
FRONT = "5b4e4291af24b238718ca7036fad8195cebc49674e8df2e0260fa5c0887a2b4a"
REL = ("eq", "ne", "lo", "ls", "hi", "hs")
CONDS = (0, 1, 3, 9, 8, 2)
WORDS = (45, 0x8000002d)
ORDERS = ((0, 1), (1, 0), (0, 0), (1, 1))


def digest(data):
    return sha256(data).hexdigest()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def load_leaves(raw):
    require(digest(raw) == FRONT, "native front receipt changed")
    rows = json.loads(raw)["rows"]
    leaves = {}
    for r, d in product(range(6), range(2)):
        row = rows[bytes([r, d]).hex()]
        require(len({item["core_sha256"] for item in row.values()}) == 1, "Core mismatch")
        leaf = bytes.fromhex(row["v2"]["arm64"])
        require(all(item["arm64"] == leaf.hex() for item in row.values()), "leaf mismatch")
        require(leaf == struct.pack("<3I", 0x6b01001f, 0x1a800000 | (1-d) << 16 |
                                    CONDS[r] << 12 | d << 5, 0xd65f03c0), "unexpected leaf")
        leaves[r, d] = leaf
    require(len(rows) == len(set(leaves.values())) == 12, "leaf count")
    return leaves


def expected(r, d, a, b):
    x, y = WORDS[a], WORDS[b]
    take = (x == y, x != y, x < y, x <= y, x > y, x >= y)[r]
    return a if take != bool(d) else b


def fixture(request, leaves):
    """Each ELF field is fixed or chosen from a finite corpus."""
    require(type(request) is bytes and len(request) == 18, "bad request")
    r, d = request[:2]
    a, b, z, reverse = request[14:]
    require((r, d) in leaves and max(a, b, z, reverse) <= 1
            and request[2:14] == leaves[r, d], "unrecognized request")
    entry, leaf = (192, 176) if reverse else (176, 240)
    image = bytearray(256)
    struct.pack_into("<16sHHIQQQIHHHHHH", image, 0, b"\x7fELF\x02\x01\x01", 2, 183, 1,
                     BASE + entry, 64, 0, 0, 64, 56, 2, 0, 0, 0)
    struct.pack_into("<II6Q", image, 64, 1, 5, 0, BASE, BASE, 256, 256, 65536)
    struct.pack_into("<II6Q", image, 120, 0x6474e551, 6, 0, 0, 0, 0, 0, 16)
    branch = 0x94000000 | (((leaf - (entry + 16)) // 4) & 0x3ffffff)
    struct.pack_into("<13I", image, entry,
                     0x528005a0, 0x72a00000 | a << 20, 0x528005a1, 0x72a00001 | b << 20, branch,
                     0x528005a2, 0x72a00002 | z << 20, 0x6b02001f, 0x1a9f17e0,
                     0x11010000, 0x52800ba8, 0xd4000001, 0xd4200000)
    image[leaf:leaf + 12] = leaves[r, d]
    return bytes(image)


def assembly(request):
    r, d = request[:2]
    a, b, z, reverse = request[14:]
    entry = f""".Lstart:
        movz w0, #45
        movk w0, #{a * 32768}, lsl #16
        movz w1, #45
        movk w1, #{b * 32768}, lsl #16
        bl .Lcalculate
        movz w2, #45
        movk w2, #{z * 32768}, lsl #16
        cmp w0, w2
        cset w0, eq
        add w0, w0, #64
        movz w8, #93
        svc #0
        brk #0
"""
    leaf = f""".Lcalculate:
        cmp w0, w1
        csel w0, w{d}, w{1-d}, {REL[r]}
        ret
"""
    body = leaf + ".zero 4\n" + entry + ".zero 12\n" if reverse else entry + ".zero 12\n" + leaf + ".zero 4\n"
    return (".text\n" + body).encode()


def oracle(clang, request):
    result = subprocess.run([clang, "--target=aarch64-linux-gnu", "-x", "assembler", "-c", "-o", "-", "-"],
                            input=assembly(request), capture_output=True, check=True, timeout=10)
    obj = result.stdout
    require(obj[:7] == b"\x7fELF\x02\x01\x01" and struct.unpack_from("<HH", obj, 16) == (1, 183),
            "wrong Clang target")
    offset, = struct.unpack_from("<Q", obj, 40)
    stride, count = struct.unpack_from("<HH", obj, 58)
    require(stride == 64 and len(obj) >= offset + count * stride, "bad section table")
    sections = list(struct.iter_unpack("<IIQQQQIIQQ", obj[offset:offset + count * stride]))
    require(not any(sh[1] in (4, 9) and sh[5] for sh in sections), "unresolved Clang relocations")
    text, = [obj[sh[4]:sh[4] + sh[5]] for sh in sections if sh[1] == 1 and sh[2] & 4]
    require(len(text) == 80, "unexpected text extent")
    return text


def execute(qemu, image, request, leaves, clang_bytes):
    require(image == fixture(request, leaves) and image[176:] == clang_bytes, "unreviewed executable")
    fd = os.memfd_create("pair12", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    try:
        require(os.write(fd, image) == 256, "short write")
        seals = fcntl.F_SEAL_SHRINK | fcntl.F_SEAL_GROW | fcntl.F_SEAL_WRITE | fcntl.F_SEAL_SEAL
        fcntl.fcntl(fd, fcntl.F_ADD_SEALS, seals)
        require(fcntl.fcntl(fd, fcntl.F_GET_SEALS) & seals == seals
                and os.pread(fd, 257, 0) == image, "changed memfd")
        child = subprocess.run([qemu, f"/proc/self/fd/{fd}"], pass_fds=(fd,), input=b"",
                               capture_output=True, env={"LC_ALL": "C"}, timeout=10)
        require(child.stdout == child.stderr == b"" and child.returncode in (64, 65), "unexpected exit")
        return child.returncode
    finally:
        os.close(fd)


def write(program, request, cap, fill=0xa5):
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    machine = _Machine(program, 2048, 0, None, 16)
    src = _Owner(-1, bytearray(request))
    dst = _Owner(-2, bytearray([fill]) * cap)
    tmp = _Owner(-3, bytearray([0x55]) * 8)
    code, = machine.invoke(machine.functions["f0"], [_View(src, False), _View(dst, True), _View(tmp, True)])
    require(src.data == request and tmp.data == b"\x55" * 8 and not machine.allocation_attempts,
            "unexpected input, scratch or heap effect")
    return code, bytes(dst.data)


def refusals(program, leaves):
    sample = bytes(2) + leaves[0, 0] + bytes(4)
    cases = {sample[:i] for i in range(len(sample))}
    cases.add(sample + b"\0")
    for at, value in ((0, 6), (1, 2), (14, 2), (15, 2), (16, 2), (17, 2)):
        cases.add(sample[:at] + bytes([value]) + sample[at + 1:])
    for (r, d), leaf in leaves.items():
        packet = bytes([r, d]) + leaf + bytes(4)
        for other in leaves.values():
            if other != leaf:
                cases.add(packet[:2] + other + packet[14:])
        for at in range(2, 14):
            cases.add(packet[:at] + bytes([packet[at] ^ 1]) + packet[at + 1:])
    for request in sorted(cases):
        for cap in (0, 264):
            require(write(program, request, cap) == (0xffffffff, b"\xa5" * cap), "invalid request wrote data")
    for cap in range(256):
        require(write(program, sample, cap) == (0xfffffffe, b"\xa5" * cap), "short output wrote data")
    return {"invalid_packets": len(cases), "invalid_calls": len(cases) * 2, "short_capacities": 256}


def identity(name):
    path = Path(shutil.which(name)).resolve(strict=True)
    return str(path), {"sha256": digest(path.read_bytes()),
                       "version": subprocess.check_output([str(path), "--version"], text=True).splitlines()[0]}


def run():
    sys.path.insert(0, str(HERE))
    sys.path.insert(0, str(HERE.parents[2]))
    from generate_linux256 import generate
    from hepta.hia_agent_assembly import assemble_program
    source = (HERE / "linux256.hepta").read_bytes()
    require(digest(source) == "0cdb6c5618f2f200500cf86ad7acde9bb72bb2fd6cc255917dc836c294df2fb3"
            and generate() == source, "source changed")
    program = assemble_program(source)
    require(program.sha256 == "0f22418c19d16d70ed1a8f5b7d65d501aa2178cede7e2fc7d972221a6f8ada56",
            "Core changed")
    leaves = load_leaves((HERE.parent / "native-front.json").read_bytes())
    clang, cc = identity("clang")
    qemu, emulator = identity("qemu-aarch64")
    negatives = refusals(program, leaves)
    rows, statuses, seen = {}, Counter(), set()
    for (r, d), leaf in leaves.items():
        items = []
        for (a, b), wrong, rev in product(ORDERS, range(2), range(2)):
            request = bytes([r, d]) + leaf + bytes([a, b, expected(r, d, a, b) ^ wrong, rev])
            count, image = write(program, request, 256)
            require(count == 256 and image == fixture(request, leaves), "writer mismatch")
            require(write(program, request, 264, 0x5a) == (256, image + b"\x5a" * 8), "extent or fill dependence")
            clang_bytes = oracle(clang, request)
            status = execute(qemu, image, request, leaves, clang_bytes)
            require(status == 65 - wrong, "wrong 32-bit comparison or exit")
            items.append([request.hex(), digest(image), status])
            seen.add(digest(image))
            statuses[status] += 1
        rows[bytes([r, d]).hex()] = items
    require(len(seen) == 192 and statuses == {64: 96, 65: 96}, "matrix coverage")
    require(identity("clang") == (clang, cc) and identity("qemu-aarch64") == (qemu, emulator), "tools changed")
    return {"schema": "hia.pair12.linux256.v1", "status": "PASS", "writer_core": program.sha256,
            "writer_source": digest(source), "native_front": FRONT, "driver": digest(Path(__file__).read_bytes()),
            "generator": digest((HERE / "generate_linux256.py").read_bytes()), "vm": "hosted Hepta _Machine",
            "clang": cc, "qemu": emulator, "executions": len(seen), "exit_codes": dict(statuses),
            "refusals": negatives, "writer_built_by_b3": False, "native_hardware": False,
            "columns": ["request_hex", "file_sha256", "observed_exit"], "cases": rows}


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, separators=(",", ":")))
