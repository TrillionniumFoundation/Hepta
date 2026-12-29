"""Fixed, offline Linux ABI observations for the 124 experimental HIA folds."""
from __future__ import annotations

import _ctypes
import argparse
from contextlib import contextmanager
import ctypes as C
import fcntl
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import platform
import stat
from struct import pack, unpack_from
import subprocess
from tempfile import TemporaryDirectory

INDEX = "2f97712215efd0eb04cff412e900541aea829b4f6d9793dc19b7bd10901629bc"
QEMU = "532b2c75f44749d4c6db3e5f578a76488bfcd7a261289a89675d2ced24a0bd3c"
PACKET = {
    32: "41bea31365b5af205003691c319f720167785bbbebe7e0ab158422ceed54ddcf",
    64: "0d09b5e1655b62f8c8439d4bc2a1e53bf52f0b6040d27fe4a9ca42268b6a5991",
}
CALLER = "98e30c38bf76948fe88fa2633806cd9e25a74d0eafbf3a2b0689f5350c014aa1"
IMAGES = "c469f6f3e077bc07af702dc12baff64e06b2e69e2f888383c0f10d45cc1c0bd3"
ANSWERS = "6c270820196568ce0e4e82a249ef367b444855e6d631d32c8b27d99dafa66ebb"
FULL = (1 << 64) - 1


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def pin(raw):
    return sha256(raw).hexdigest()


def group(digests):
    return pin("".join(digests).encode("ascii"))


def fixed(path, identity, maximum):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as f:
        meta = os.fstat(f.fileno())
        need(stat.S_ISREG(meta.st_mode) and 0 < meta.st_size <= maximum, "regular bounded file")
        raw = f.read(maximum + 1)
    need(len(raw) == meta.st_size and pin(raw) == identity, "file does not match " + path.name)
    return raw


def plans():
    return sorted("a" + "".join(op + arg for op, arg in zip(ops, "bcdef"))
                  for count in range(1, 6) for ops in product("+-", repeat=count))


def vectors(w):
    """512 fixed six-register records. No generated function sees pointers."""
    mask, high = (1 << w) - 1, 1 << (w - 1)
    edges = (0, 1, mask, high, high - 1, high + 1, mask - 1, 0x0123456789abcdef & mask)
    rows, state = [], 0x123456789abcdef0
    for i in range(256):
        row = []
        for j in range(6):
            state = (6364136223846793005 * state + 1442695040888963407) & FULL
            if i < 64:
                x = (i >> j) & 1
            elif i < 128:
                x = edges[((i >> 3) + j * (i & 7)) & 7]
            else:
                x = state & mask
            row.append(x)
        rows.append(tuple(row))
    for i in range(256):
        if w == 64:
            rows.append(tuple(x ^ FULL for x in rows[i]))
        else:
            rows.append(tuple(x | ((0xffffffff if i & 1 else 0xa5a50000 + 6*i+j) << 32)
                              for j, x in enumerate(rows[i])))
    packet = b"".join(pack("<6Q", *row) for row in rows)
    need(len(rows) == 512 and pin(packet) == PACKET[w], "fixed input records")
    return rows, packet


def reference(plan, w, rows):
    mask = (1 << w) - 1
    values = []
    for row in rows:
        acc = row[0] & mask
        for i, sign in enumerate(plan[1::2], 1):
            operand = row[i] & mask
            acc = (acc + operand if sign == "+" else acc - operand) & mask
        values.append(acc)
    return pack("<512Q", *values)


def expected_code(plan, w):
    """One read-only register fold. Restrict the full body through RET."""
    x = bytearray.fromhex("48 89 f8" if w == 64 else "89 f8")
    arm = bytearray()
    for i, sign in enumerate(plan[1::2], 1):
        rex = (8 if w == 64 else 0) | (4 if i >= 4 else 0)
        if rex:
            x.append(0x40 | rex)
        x.extend((1 if sign == "+" else 0x29, (0xf0, 0xd0, 0xc8, 0xc0, 0xc8)[i-1]))
        word = (0x8b000000 if w == 64 else 0x0b000000) | (i << 16)
        arm.extend(pack("<I", word | (0x40000000 if sign == "-" else 0)))
    return bytes(x) + b"\xc3", bytes(arm) + pack("<I", 0xd65f03c0)


def code(blob, arch, shared, expected):
    kind, section, at = (3, 5, 4096) if shared else (1, 1, 64)
    need(blob[:7] == b"\x7fELF\x02\x01\x01" and unpack_from("<HHI", blob, 16) == (kind, arch, 1),
         "ELF encoding")
    table, = unpack_from("<Q", blob, 40)
    step, count = unpack_from("<HH", blob, 58)
    need(step == 64 and section < count and table + step * count == len(blob), "section table")
    _, typ, flags, va, offset, size, *_ = unpack_from("<IIQQQQIIQQ", blob, table + 64 * section)
    need((typ, flags, va, offset, size) == (1, 6, at if shared else 0, at, len(expected)),
         "text layout")
    actual = blob[at:at+size]
    need(actual == expected, "unexpected leaf body")
    return actual


def arm_elf(packet, leaf):
    # Fixed AAPCS64 calling probe. x19 and x20 are input and output cursors,
    # x21 counts records, x22 holds SP. Only the function body is imported.
    words = [
        0xd2a00a13, 0xd2a00c14, 0xd2804015, 0x910003f6,   # 0x500000, 0x600000, 512, SP
        0xa9400660, 0xa9410e62, 0xa9421664, 0x94000029,   # LDP x0..x5 then BL 0x400200
        0x910003f0, 0xeb16021f, 0x540001e1, 0xf9000280,   # verify SP then STR x0
        0x91002294, 0x9100c273, 0xf10006b5, 0x54fffea1,   # advance, decrement, B.NE word 4
        0xd2800020, 0xd2a00c01, 0xd2820002, 0xd2800808,   # write(1, results, 4096)
        0xd4000001, 0xf140041f, 0x54000061, 0xd2800000,   # short write -> failure
        0x14000002, 0xd2800120, 0xd2800ba8, 0xd4000001, 0xd4200000,  # exit(0 or 9)
    ]
    start = pack("<29I", *words)
    need(pin(start) == CALLER and 320 + 7*4 + 4*(words[7] & 0x3ffffff) == 512, "BL to leaf")
    def segment(tag, flags, offset, addr, size, align):
        return pack("<IIQQQQQQ", tag, flags, offset, addr, addr, size, size, align)
    header = pack("<16sHHIQQQIHHHHHH", b"\x7fELF\x02\x01\x01", 2, 183, 1, 0x400140,
                  64, 0, 0, 64, 56, 4, 0, 0, 0)
    header += segment(1, 5, 0, 0x400000, 512+len(leaf), 65536)
    header += segment(1, 4, 65536, 0x500000, len(packet), 65536)
    header += segment(1, 6, 131072, 0x600000, 4096, 65536)
    header += segment(0x6474e551, 6, 0, 0, 0, 16)
    need(len(header) == 288 and len(packet) == 24576, "static layout")
    prefix = header.ljust(320, b"\0") + start
    return ((prefix.ljust(512, b"\0") + leaf).ljust(65536, b"\0") + packet).ljust(135168, b"\0")


def prepare(root):
    # Reject changes to ANY file, launcher or expected result before executing the first case.
    index = json.loads(fixed(root / "index.json", INDEX, 1 << 20))
    inputs = {w: vectors(w) for w in (32, 64)}
    sequence = plans()
    need(len(sequence) == 62 and len(index) == 124, "fixture count")
    batch = []
    for i, plan in enumerate(sequence):
        for j, w in enumerate((32, 64)):
            key, width, hashes = index[2*i+j]
            need(key == plan and w == width, "fixture ordering")
            def load(kind):
                size, digest = hashes[kind]
                raw = fixed(root / f"{i}-{w}-{kind}", digest, 32768)
                need(size == len(raw), "fixed ELF size")
                return raw
            x, arm = expected_code(plan, w)
            library = load("xlink")
            code(load("x86"), 62, False, x)
            code(library, 62, True, x)
            body = code(load("arm"), 183, False, arm)
            rows, packet = inputs[w]
            image = arm_elf(packet, body)
            answers = reference(plan, w, rows)
            batch.append((plan, w, rows, x, library, image, answers))
    need(group(pin(case[-2]) for case in batch) == IMAGES, "whole ARM image set")
    need(group(pin(case[-1]) for case in batch) == ANSWERS, "independent output set")
    return batch


@contextmanager
def sealed(image):
    with os.fdopen(os.memfd_create("hia-typed", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING), "w+b") as f:
        fd = f.fileno()
        need(f.write(image) == len(image), "write")
        f.flush()
        os.fchmod(fd, 0o500)
        fcntl.fcntl(fd, fcntl.F_ADD_SEALS, 15)
        def verify():
            need(fcntl.fcntl(fd, fcntl.F_GET_SEALS) & 15 == 15 and
                 os.pread(fd, len(image)+1, 0) == image, "sealed bytes")
        verify()
        try:
            yield fd, f"/proc/self/fd/{fd}"
        finally:
            verify()


def observe(fd, pointer, text):
    # Bind the dlsym address to this file's actual RX mapping, including file offset.
    meta = os.fstat(fd)
    for line in Path("/proc/self/maps").read_text("ascii", errors="replace").splitlines():
        bounds, access, offset, device, inode, *_ = line.split()
        start, end = (int(x, 16) for x in bounds.split("-"))
        if start <= pointer and pointer + len(text) <= end:
            major, minor = (int(x, 16) for x in device.split(":"))
            need(access == "r-xp" and os.makedev(major, minor) == meta.st_dev and
                 int(inode) == meta.st_ino and pointer - start + int(offset, 16) == 4096,
                 "unexpected x86-64 mapping")
            need(C.string_at(pointer, len(text)) == text, "live x86-64 bytes")
            return
    raise ValueError("missing x86-64 mapping")


def sysv(library, text, n, w, rows):
    with sealed(library) as (fd, path):
        native = C.CDLL(path, mode=os.RTLD_LOCAL | os.RTLD_NOW)
        try:
            pointer = C.cast(native.combine, C.c_void_p).value
            observe(fd, pointer, text)
            word = C.c_uint32 if w == 32 else C.c_uint64
            typed = C.CFUNCTYPE(word, *([word] * n))(pointer)
            raw = C.CFUNCTYPE(C.c_uint64, *([C.c_uint64] * n))(pointer)
            # First half use the declared C signature. For narrow arguments the
            # second half deliberately includes nonzero upper register bits.
            values = [typed(*r[:n]) for r in rows[:256]]
            values += [raw(*r[:n]) for r in rows[256:]]
            observe(fd, pointer, text)
            return pack("<512Q", *values)
        finally:
            _ctypes.dlclose(native._handle)


def aapcs(qemu_fd, qemu_path, image, work):
    with sealed(image) as (fd, path):
        task = subprocess.run([qemu_path, path], pass_fds=(qemu_fd, fd), cwd=work,
                              stdin=subprocess.DEVNULL, capture_output=True, timeout=15,
                              env={"PATH":"", "LC_ALL":"C"})
    need(task.returncode == 0 and not task.stderr and len(task.stdout) == 4096,
         f"QEMU rc={task.returncode} out={len(task.stdout)} err={task.stderr[:120]!r}")
    return task.stdout


def main(args):
    need(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64 required")
    batch = prepare(args.products.resolve(strict=True))
    qemu = fixed(args.qemu.resolve(strict=True), QEMU, 128 << 20)
    need(qemu[:7] == b"\x7fELF\x02\x01\x01", "QEMU ELF")
    observations = []
    with TemporaryDirectory(prefix="hia-abi-") as work, sealed(qemu) as (qfd, qpath):
        for plan, width, rows, x, library, image, answers in batch:
            n = (len(plan)+1)//2
            host = sysv(library, x, n, width, rows)
            guest = aapcs(qfd, qpath, image, work)
            need(host == answers == guest, f"result mismatch {plan} u{width}")
            observations.append([plan, width, pin(library), pin(image), pin(host), pin(guest)])
    checks = len(observations)
    need(checks == 124 and group(item[4] for item in observations) ==
         group(item[5] for item in observations) == ANSWERS, "result coverage")
    print(json.dumps(dict(
        schema="hepta.hia.typed-linux-abi.v1", status="PASS", index_sha256=INDEX,
        script_sha256=pin(Path(__file__).read_bytes()), qemu_sha256=QEMU,
        caller_sha256=CALLER, ordered_arm_images_sha256=IMAGES,
        packet_sha256=PACKET, ordered_outputs_sha256=ANSWERS,
        profiles=checks, vectors_per_profile=512,
        sysv_x86_64_native_calls=checks*512, aapcs64_qemu_calls=checks*512,
        u32_nonzero_high_inputs_per_architecture=62*256,
        x86_pre_post_rx_observations=2*checks, arm_stack_pointer_checked=True,
        arm_physical_execution=False, formal_proof=False, exhaustive_inputs=False,
        row_fields=["plan","width","xlink","arm_probe","x86_output","arm_output"],
        rows=observations), sort_keys=True, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--products", type=Path, required=True)
    cli.add_argument("--qemu", type=Path, default=Path("/usr/bin/qemu-aarch64"))
    main(cli.parse_args())
