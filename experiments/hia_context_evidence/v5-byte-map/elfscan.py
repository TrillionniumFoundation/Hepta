"""Inspect only the exact ELF produced by a trusted HIA replay. No loader."""

from __future__ import annotations

import fcntl
from hashlib import sha256
import os
import re
import struct
import subprocess


class Rejected(ValueError):
    pass


def require(value, reason):
    if not value:
        raise Rejected(reason)


def digest(raw):
    return sha256(raw).hexdigest()


def inspect(raw):
    """Independent little-endian ELF64 section, function and RELA inventory."""
    require(type(raw) is bytes and 64 <= len(raw) <= 1 << 20, "elf_size")
    ident, kind, cpu, version, entry, ph, sh, flags, header, _, phnum, stride, count, names = (
        struct.unpack_from("<16sHHIQQQIHHHHHH", raw)
    )
    require(
        ident[:7] == b"\x7fELF\x02\x01\x01"
        and (kind, cpu, version, entry, ph, flags, header, phnum, stride, count)
        == (1, 62, 1, 0, 0, 0, 64, 0, 64, 7)
        and sh >= 64
        and sh + count * 64 == len(raw)
        and names == 5,
        "elf_header",
    )
    sections = [struct.unpack_from("<IIQQQQIIQQ", raw, sh + i * 64) for i in range(count)]

    def at(i):
        off, size = sections[i][4:6]
        require(64 <= off <= off + size <= sh, "section_extent")
        return raw[off : off + size]

    def string(table, offset):
        require(0 <= offset < len(table) and table.find(b"\0", offset) >= offset, "string_extent")
        return table[offset : table.index(b"\0", offset)].decode("ascii")

    require(
        [string(at(names), s[0]) for s in sections]
        == ["", ".text", ".rela.text", ".symtab", ".strtab", ".shstrtab", ".note.GNU-stack"],
        "section_names",
    )
    require(
        sections[1][1:4] == (1, 6, 0)
        and [i for i, s in enumerate(sections) if s[2] & 4] == [1]
        and sections[2][1] == 4
        and sections[2][6:] == (3, 1, 8, 24)
        and sections[3][1] == 2
        and sections[3][6] == 4
        and sections[3][8:] == (8, 24)
        and sections[4][1] == sections[5][1] == 3,
        "sections",
    )
    text = at(1)
    start, size = sections[1][4:6]
    require(start % sections[1][8] == 0 and 0 < len(text) <= 65536, "text_size")
    table = at(4)
    symbols = []
    functions = []
    for i, (off, info, visibility, section, offset, n) in enumerate(struct.iter_unpack("<IBBHQQ", at(3))):
        name = string(table, off)
        symbols.append(name)
        if i < 2:
            require(
                not name and ((i == 0 and info == 0) or (i == 1 and info == 3 and section == 1)),
                "section_symbol",
            )
        elif section:
            public = info == 18
            require(
                (info, visibility) in ((2, 2), (18, 0))
                and section == 1
                and name
                and 0 <= offset < offset + n <= len(text)
                and public == (i >= sections[3][7]),
                "function_symbol",
            )
            functions.append(dict(name=name, offset=offset, size=n, public=public))
        else:
            require(name and info == 16 and visibility == offset == n == 0, "undefined_symbol")
    require(len(set(symbols[2:])) == len(symbols) - 2, "duplicate_symbol")
    functions.sort(key=lambda row: row["offset"])
    relocations = []
    for pos, info, addend in struct.iter_unpack("<QQq", at(2)):
        index = info >> 32
        require(
            2 <= index < len(symbols)
            and info & 0xFFFFFFFF == 4
            and addend == -4
            and 0 < pos <= len(text) - 4
            and text[pos - 1 : pos + 4] == bytes.fromhex("e800000000"),
            "call_relocation",
        )
        relocations.append(dict(offset=pos, type=4, symbol=symbols[index], addend=addend))
    require(len({r["offset"] for r in relocations}) == len(relocations), "duplicate_relocation")
    section = dict(
        index=1,
        name=".text",
        file_offset=start,
        bytes=size,
        alignment=sections[1][8],
        relocations=[
            dict(section_offset=r["offset"], type=r["type"], addend=r["addend"]) for r in relocations
        ],
    )
    return text, section, functions, relocations


def disassemble(raw, text):
    """objdump sees only a sealed, read-only-mode anonymous file, never the user's pathname."""
    fd = os.memfd_create("review.o", os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    try:
        os.fchmod(fd, 0o400)
        require(os.write(fd, raw) == len(raw), "short_write")
        # Linux UAPI <linux/fcntl.h>. Some Python distributions omit these names.
        seals = 0x01 | 0x02 | 0x04 | 0x08
        fcntl.fcntl(fd, getattr(fcntl, "F_ADD_SEALS", 1033), seals)
        require(fcntl.fcntl(fd, getattr(fcntl, "F_GET_SEALS", 1034)) & seals == seals, "seal")
        proc = subprocess.run(
            ["objdump", "-dwz", "-M", "intel", "-j", ".text", f"/proc/self/fd/{fd}"],
            pass_fds=(fd,),
            capture_output=True,
            timeout=10,
            env=dict(PATH=os.environ["PATH"], LC_ALL="C"),
        )
        require(proc.returncode == 0 and not proc.stderr, "objdump")
    finally:
        os.close(fd)
    pos = 0
    instructions = []
    for line in proc.stdout.decode("ascii").splitlines():
        fields = line.split("\t", 2)
        if len(fields) != 3 or not re.fullmatch(r"\s*[0-9a-f]+:", fields[0]):
            continue
        part = bytes.fromhex(fields[1])
        decoded = " ".join(fields[2].split())
        require(
            int(fields[0][:-1], 16) == pos
            and 1 <= len(part) <= 15
            and text[pos : pos + len(part)] == part
            and decoded
            and "(bad)" not in decoded
            and not decoded.startswith("."),
            "decode",
        )
        instructions.append(dict(pc=pos, hex=part.hex(), asm=decoded))
        pos += len(part)
    require(pos == len(text) and len(instructions) <= 8192, "decode_extent")
    return instructions


def transfers(insns, fixups, relocs):
    starts = {x["pc"] for x in insns}
    observed = []
    calls = {r["offset"]: r for r in relocs}
    for insn in insns:
        pos = insn["pc"]
        raw = bytes.fromhex(insn["hex"])
        end = pos + len(raw)
        op = insn["asm"].split()[0]
        if op.startswith("j"):
            require(
                (len(raw) == 5 and raw[0] == 0xE9)
                or (len(raw) == 6 and raw[0] == 15 and 128 <= raw[1] <= 143),
                "branch_form",
            )
            delta = int.from_bytes(raw[-4:], "little", signed=True)
            target = end + delta
            require(target in starts and int(insn["asm"].split()[1], 16) == target, "branch_destination")
            observed.append(
                dict(
                    section_offset_start=end - 4,
                    section_offset_end=end,
                    target_section_offset=target,
                    encoded_displacement=delta,
                )
            )
            insn["destination"] = target
        elif op == "call":
            require(raw == bytes.fromhex("e800000000") and pos + 1 in calls, "unbound_call")
            insn["relocation"] = calls.pop(pos + 1)
            # objdump prints the next PC for the unresolved zero placeholder.
            insn["asm"] = "call <unresolved>"
    require(not calls and observed == fixups, "fixup_inventory")
