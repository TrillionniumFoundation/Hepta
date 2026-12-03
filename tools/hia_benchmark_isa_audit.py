"""Read actual x86-64 kernel and IFUNC code, then check its ISA ceiling.

This is a bounded, fail-closed validation observer, not a compiler or a runtime
replacement. The selected exports, their direct control-flow closure, and their
actual ELF GOT targets are decoded from the exact loaded files. A decoder or
assembler refusal, unknown indirect transfer, unbound import, or changed byte
refuses the observation. No CPU feature, compiler optimization, libc routine,
loader environment, or benchmark input is replaced.

The scope is the valid-input kernel call closure in this validation process.
The frozen references' abort path is an explicitly recorded non-returning
boundary. Loader/startup, abort implementation and unrelated library code are
outside this scope. The untouched timing driver is a separate process.
"""
from __future__ import annotations

from collections import deque
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import tempfile


GAS_V3 = ("generic64+sse3+ssse3+sse4.1+sse4.2+cx16+lahf_sahf+popcnt"
          "+avx+avx2+bmi+bmi2+f16c+fma+lzcnt+movbe+xsave")
MAX_INSTRUCTIONS = 16384
MAX_IMAGES = 8
MEMORY_IMPORTS = frozenset(("memcpy", "memmove", "memset"))
TERMINAL_IMPORTS = frozenset(("abort",))
INSTRUCTION = re.compile(r"^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2}\s+)+)\s*(\S.*)$")
DIRECT = re.compile(r"^(?:0x)?([0-9a-f]+)(?:\s+<[^>]+>)?$")
INDIRECT_RIP = re.compile(r"^(?:QWORD PTR )?\[rip(?P<sign>[+-])0x(?P<disp>[0-9a-f]+)\]$")


def require(value, message):
    if not value:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def fingerprint(info):
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def elf(data):
    require(len(data) >= 64, "truncated ELF")
    header = struct.unpack_from("<16sHHIQQQIHHHHHH", data)
    ident, kind, machine, version, _, phoff, shoff, _, ehsize, phsize, phnum, shsize, shnum, _ = header
    require(ident[:7] == b"\x7fELF\x02\x01\x01" and kind in (2, 3) and machine == 62
            and version == 1 and ehsize == 64 and phsize == 56 and 0 < phnum <= 128
            and phoff + phnum * phsize <= len(data), "ordinary x86-64 ELF required")
    loads = []
    for index in range(phnum):
        typ, flags, offset, virtual, _, size, memory, alignment = struct.unpack_from(
            "<IIQQQQQQ", data, phoff + index * phsize)
        if typ == 1:
            require(size <= memory and offset + size <= len(data), "ELF load extent differs")
            loads.append(dict(offset=offset, virtual=virtual, bytes=size, memory=memory, flags=flags))
    require(loads and shsize == 64 and 0 < shnum <= 65535 and
            shoff + shsize * shnum <= len(data), "ELF section authority is required")
    sections = [struct.unpack_from("<IIQQQQIIQQ", data, shoff + index * shsize)
                for index in range(shnum)]

    def section_bytes(index):
        require(0 <= index < len(sections), "ELF section link differs")
        s = sections[index]
        require(s[4] + s[5] <= len(data), "ELF section extent differs")
        return data[s[4]:s[4] + s[5]]

    def symbol_name(symtab, index):
        section = sections[symtab]
        require(section[1] == 11 and section[9] == 24, "dynamic symbol table required")
        raw = section_bytes(symtab)
        require((index + 1) * 24 <= len(raw), "dynamic symbol index differs")
        at, = struct.unpack_from("<I", raw, index * 24)
        strings = section_bytes(section[6])
        stop = strings.find(b"\0", at)
        require(0 <= at <= stop, "dynamic symbol name is unterminated")
        return strings[at:stop].decode("ascii")

    relocations = {}
    for index, section in enumerate(sections):
        if section[1] != 4 or sections[section[6]][1] != 11:
            continue
        raw = section_bytes(index)
        require(section[9] == 24 and len(raw) % 24 == 0, "dynamic RELA record differs")
        for at in range(0, len(raw), 24):
            target, info, addend = struct.unpack_from("<QQq", raw, at)
            kind, symbol = info & 0xffffffff, info >> 32
            if kind in (6, 7):  # GLOB_DAT and JUMP_SLOT: actual RTLD_NOW pointer
                require(target not in relocations, "ambiguous imported pointer")
                relocations[target] = {"name": symbol_name(section[6], symbol),
                                       "kind": kind, "addend": addend}
            elif kind == 8:  # RELATIVE: a statically declared same-image pointer
                require(symbol == 0 and target not in relocations,
                        "ambiguous or symbol-bearing relative pointer")
                relocations[target] = {"name": None, "kind": kind, "addend": addend}
    return loads, relocations


def decode(text):
    result = {}
    for line in text.splitlines():
        match = INSTRUCTION.match(line)
        if match is None:
            continue
        at = int(match[1], 16)
        raw = bytes.fromhex(match[2])
        assembly = match[3].split("#", 1)[0].strip()
        require(0 < len(raw) <= 15 and at not in result, "ambiguous decoded instruction")
        require(assembly and "(bad)" not in assembly and not assembly.startswith(".byte"),
                "undecoded instruction bytes")
        result[at] = {"address": at, "raw": raw, "assembly": assembly}
    require(result, "empty native disassembly")
    return result


def operation(assembly):
    # objdump prints legacy prefixes as separate words. They must not hide a
    # transfer from the closure walk (for example, a REP-prefixed RET).
    prefixes = {"rep", "repz", "repnz", "data16", "addr32", "cs", "ds", "es", "ss", "fs", "gs",
                "bnd", "notrack"}
    words = assembly.split(None, 1)
    while words[0] in prefixes and len(words) == 2:
        words = words[1].split(None, 1)
    return words[0], words[1] if len(words) == 2 else ""


def v3_source(instructions):
    """Feature-check decoded instructions without changing the observed code."""
    lines = [".intel_syntax noprefix", ".text"]
    compatible_nops = []
    for index, row in enumerate(instructions):
        raw, assembly = row["raw"], row["assembly"]
        # An EVEX encoding can print a mnemonic also available with VEX. It may
        # not be silently re-encoded as VEX for the ISA test. XOP is also out.
        start = 0
        while start < len(raw) and (raw[start] in (0x26, 0x2e, 0x36, 0x3e, 0x64, 0x65,
                                                  0x66, 0x67, 0xf0, 0xf2, 0xf3)
                                  or 0x40 <= raw[start] <= 0x4f):
            start += 1
        require(start < len(raw) and raw[start] != 0x62, "EVEX exceeds x86-64-v3")
        require(not (raw[start] == 0x8f and start + 1 < len(raw) and raw[start + 1] & 31 >= 8),
                "XOP exceeds x86-64-v3")
        if raw == bytes.fromhex("f30f1efa") and assembly == "endbr64":
            # The exact backwards-compatible landing pad executes as a NOP
            # without CET; no CET state or IBT capability is required here.
            compatible_nops.append(index)
            lines.append("nop")
            continue
        require(not any(token in assembly for token in ("{", "}", ";", ".byte", "notrack", "bnd ")),
                "unregistered instruction syntax or prefix")
        mnemonic, operand = operation(assembly)
        if mnemonic.startswith("j") or mnemonic.startswith("loop") or mnemonic == "call":
            if DIRECT.fullmatch(operand):
                assembly = assembly[:-len(operand)].rstrip() + " ."
        # GNU objdump spells padding prefixes separately; keeping all of them
        # sometimes duplicates GAS's automatic operand prefix. Only decoded
        # NOPs are normalized; every other instruction is checked as printed.
        if re.fullmatch(r"(?:(?:data16|cs|ds|es|ss|fs|gs) )*nop(?: .*)?", assembly):
            assembly = "nop"
        lines.append(assembly)
    return "\n".join(lines) + "\n", compatible_nops


def check_v3(instructions, assembler=None):
    assembler = assembler or shutil.which("as")
    require(assembler is not None, "GNU assembler feature checker is required")
    source, compatible = v3_source(instructions)
    with tempfile.TemporaryDirectory(prefix="hia-v8-isa-") as temporary:
        output = Path(temporary) / "audit.o"
        process = subprocess.run([assembler, "--64", "-march=" + GAS_V3, "-o", str(output), "-"],
                                 input=source.encode(), capture_output=True, timeout=30)
    require(process.returncode == 0 and not process.stderr,
            "native call closure exceeds the declared ISA or is undecodable: " + process.stderr.decode())
    return dict(profile="x86-64-v3", assembler=str(Path(assembler).resolve()),
                assembler_sha256=sha256(Path(assembler).read_bytes()).hexdigest(),
                feature_selector=GAS_V3, instructions=len(instructions),
                exact_compatible_endbr64_nops=len(compatible), assembly=pin(source.encode()))


class DlInfo(ctypes.Structure):
    _fields_ = [("name", ctypes.c_char_p), ("base", ctypes.c_void_p),
                ("symbol", ctypes.c_char_p), ("symbol_address", ctypes.c_void_p)]


def maps():
    rows = []
    for line in Path("/proc/self/maps").read_text().splitlines():
        parts = line.split(None, 5)
        start, end = (int(word, 16) for word in parts[0].split("-"))
        major, minor = (int(word, 16) for word in parts[3].split(":"))
        rows.append(dict(start=start, end=end, flags=parts[1], offset=int(parts[2], 16),
                         dev=os.makedev(major, minor), inode=int(parts[4])))
    return rows


class LoadedImage:
    def __init__(self, path, base, observer):
        self.path, self.base = Path(path).resolve(strict=True), base
        self.fd = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW)
        self.info = os.fstat(self.fd)
        require(0 < self.info.st_size <= 64 << 20, "bounded loaded image required")
        self.data = os.pread(self.fd, self.info.st_size + 1, 0)
        require(len(self.data) == self.info.st_size, "loaded image extent changed")
        self.loads, self.relocations = elf(self.data)
        self.mappings = [row for row in maps() if (row["dev"], row["inode"]) ==
                         (self.info.st_dev, self.info.st_ino)]
        require(self.mappings, "actual image mapping is missing")
        process = subprocess.run([observer, "-d", "-M", "intel", "--insn-width=16", str(self.path)],
                                 capture_output=True, timeout=30)
        require(process.returncode == 0 and not process.stderr, "native disassembler failed")
        self.instructions = decode(process.stdout.decode())
        self.observed = {}
        self.imports = []
        self.local_transfers = []

    def bytes_at(self, offset, size, executable):
        candidates = [p for p in self.loads if p["virtual"] <= offset and
                      offset + size <= p["virtual"] + p["bytes"]]
        require(len(candidates) == 1, "instruction or pointer is outside one file-backed segment")
        segment = candidates[0]
        if executable:
            require(segment["flags"] & 5 == 5 and not segment["flags"] & 2,
                    "code segment is not read/execute only")
        address, stop = self.base + offset, self.base + offset + size
        cursor = address
        while cursor < stop:
            rows = [m for m in self.mappings if m["start"] <= cursor < m["end"]]
            require(len(rows) == 1 and "r" in rows[0]["flags"], "actual mapped bytes unavailable")
            row = rows[0]
            if executable:
                require("x" in row["flags"] and "w" not in row["flags"], "actual code is not RX")
            require(row["offset"] + cursor - row["start"] ==
                    segment["offset"] + cursor - self.base - segment["virtual"],
                    "actual virtual/file mapping differs")
            cursor = min(stop, row["end"])
        actual = ctypes.string_at(address, size)
        if executable:
            at = segment["offset"] + offset - segment["virtual"]
            require(actual == self.data[at:at + size], "actual executable bytes differ from file")
        return actual

    def instruction(self, offset):
        require(offset in self.instructions, "control transfer enters undecoded bytes")
        row = self.instructions[offset]
        require(self.bytes_at(offset, len(row["raw"]), True) == row["raw"],
                "disassembled and actual loaded instruction differ")
        self.observed[offset] = row
        return row

    def finish(self):
        require(fingerprint(os.fstat(self.fd)) == fingerprint(self.info)
                and Path(self.path).stat().st_ino == self.info.st_ino
                and Path(self.path).read_bytes() == self.data, "image changed during ISA audit")
        instructions = [dict(address=at, bytes=row["raw"].hex(), assembly=row["assembly"])
                        for at, row in sorted(self.observed.items())]
        return dict(path=str(self.path), base=self.base, **pin(self.data),
                    actual_file_bytes_match=True, instructions=instructions, imports=self.imports,
                    local_relative_transfers=self.local_transfers)

    def close(self):
        os.close(self.fd)


def audit_loaded_symbols(path, symbols, *, observer=None, assembler=None):
    """Audit exports and the actual RTLD_NOW GOT bindings, including IFUNCs."""
    require(symbols and len(set(symbols)) == len(symbols), "explicit unique kernel exports required")
    require(not any(name in os.environ for name in ("LD_PRELOAD", "LD_AUDIT", "GLIBC_TUNABLES")),
            "unregistered loader selectors present")
    observer = observer or shutil.which("objdump")
    require(observer is not None, "GNU objdump is required")
    library = ctypes.CDLL(str(Path(path).absolute()), mode=os.RTLD_NOW | os.RTLD_LOCAL)
    libc = ctypes.CDLL(None)
    libc.dladdr.argtypes, libc.dladdr.restype = [ctypes.c_void_p, ctypes.POINTER(DlInfo)], ctypes.c_int
    images, entries, pending, visited, boundaries = {}, {}, deque(), set(), []

    def locate(address):
        info = DlInfo()
        require(libc.dladdr(address, ctypes.byref(info)) == 1 and info.base and info.name,
                "actual code pointer has no loaded ELF owner")
        file = Path(os.fsdecode(info.name)).resolve(strict=True)
        key = (str(file), info.base)
        if key not in images:
            require(len(images) < MAX_IMAGES, "loaded call closure exceeds image bound")
            images[key] = LoadedImage(file, info.base, observer)
        return key, address - info.base

    def nonreturning_abort_chain(key, offset):
        """Recognize a bounded straight forwarding chain to the abort boundary.

        A direct CALL to abort@PLT has no return edge. Walking its lexical
        successor can otherwise cross a cold function's end into unrelated
        startup code. No unknown indirect transfer or ordinary callee is
        assumed non-returning. Only NOPs, exact frame setup, and declared direct
        or same-image relative transfers are followed. A return, branch, cycle,
        unknown instruction, or nonterminal import gives no such conclusion.
        Every byte and actual pointer is checked by the normal closure walk.
        """
        seen = set()
        image = images[key]
        for _ in range(64):
            if offset in seen:
                return False
            seen.add(offset)
            row = image.instruction(offset)
            mnemonic, operand = operation(row["assembly"])
            following = offset + len(row["raw"])
            if mnemonic == "nop" or (row["raw"] == bytes.fromhex("f30f1efa")
                                      and row["assembly"] == "endbr64") or row["raw"] in (
                                          bytes.fromhex("55"), bytes.fromhex("4889e5")):
                offset = following
                continue
            if mnemonic not in ("jmp", "call"):
                return False
            direct = DIRECT.fullmatch(operand)
            if direct:
                offset = int(direct[1], 16)
                continue
            indirect = INDIRECT_RIP.fullmatch(operand)
            if indirect is None:
                return False
            disp = int(indirect["disp"], 16) * (-1 if indirect["sign"] == "-" else 1)
            slot = following + disp
            imported = image.relocations.get(slot)
            if imported is None:
                return False
            if imported["kind"] == 8:
                address, = struct.unpack("<Q", image.bytes_at(slot, 8, False))
                require(address == image.base + imported["addend"],
                        "actual local relative pointer differs from ELF addend")
                require(locate(address) == (key, imported["addend"]),
                        "relative control transfer escapes its declared image")
                offset = imported["addend"]
                continue
            if imported["name"] not in TERMINAL_IMPORTS:
                return False
            require(imported["addend"] == 0, "imported call has an unregistered addend")
            address, = struct.unpack("<Q", image.bytes_at(slot, 8, False))
            locate(address)  # actual, physically owned target; never a symbol-name guess
            return True
        return False

    try:
        for name in symbols:
            address = ctypes.cast(getattr(library, name), ctypes.c_void_p).value
            key, offset = locate(address)
            require(Path(key[0]).samefile(path), "requested kernel export resolves to another image")
            entries[name] = {"path": key[0], "offset": offset}
            pending.append((key, offset))
        while pending:
            key, offset = pending.popleft()
            if (key, offset) in visited:
                continue
            require(len(visited) < MAX_INSTRUCTIONS, "native call closure exceeds instruction bound")
            visited.add((key, offset))
            image = images[key]
            row = image.instruction(offset)
            mnemonic, operand = operation(row["assembly"])
            next_offset = offset + len(row["raw"])
            if mnemonic in ("ret", "retq", "ud2", "hlt", "int3"):
                continue
            transfer = mnemonic == "call" or mnemonic.startswith("j") or mnemonic.startswith("loop")
            if transfer:
                direct = DIRECT.fullmatch(operand)
                target = None
                terminal = False
                if direct:
                    target = (key, int(direct[1], 16))
                    if mnemonic == "call":
                        terminal = nonreturning_abort_chain(*target)
                else:
                    indirect = INDIRECT_RIP.fullmatch(operand)
                    require(indirect is not None and mnemonic in ("call", "jmp"),
                            "unknown indirect control transfer: " + row["assembly"])
                    disp = int(indirect["disp"], 16) * (-1 if indirect["sign"] == "-" else 1)
                    slot = next_offset + disp
                    require(slot in image.relocations, "indirect transfer is not a declared ELF relocation")
                    imported = image.relocations[slot]
                    address, = struct.unpack("<Q", image.bytes_at(slot, 8, False))
                    if imported["kind"] == 8:
                        require(address == image.base + imported["addend"],
                                "actual local relative pointer differs from ELF addend")
                        target = locate(address)
                        require(target == (key, imported["addend"]),
                                "relative control transfer escapes its declared image")
                        image.local_transfers.append(dict(relocation=slot, relocation_kind=8,
                            target_offset=imported["addend"], actual_pointer=address,
                            observation="actual pointer equals loaded base plus ELF RELATIVE addend"))
                        if mnemonic == "call":
                            terminal = nonreturning_abort_chain(*target)
                    else:
                        require(imported["addend"] == 0, "imported call has an unregistered addend")
                        name = imported["name"]
                        imported_key, imported_offset = locate(address)
                        binding = dict(name=name, relocation=slot, relocation_kind=imported["kind"],
                                       provider=imported_key[0], provider_offset=imported_offset,
                                       actual_pointer=address, observation="actual RTLD_NOW GOT slot")
                        require(name in MEMORY_IMPORTS | TERMINAL_IMPORTS,
                                "unregistered imported kernel call: " + name)
                        if name in TERMINAL_IMPORTS:
                            terminal = True
                            boundaries.append(dict(binding, scope="invalid-input non-returning abort path"))
                        else:
                            target = (imported_key, imported_offset)
                        image.imports.append(binding)
                if target is not None:
                    pending.append(target)
                if mnemonic == "jmp" or terminal:
                    continue
            pending.append((key, next_offset))
        all_instructions = [row for image in images.values() for row in image.observed.values()]
        checked = check_v3(all_instructions, assembler)
        result = dict(schema="hepta.hia.loaded-kernel-isa.v1", ok=True, pid=os.getpid(),
                      selected_exports=entries, feature_check=checked,
                      images=[image.finish() for image in images.values()],
                      explicit_terminal_boundaries=boundaries,
                      instruction_count=len(visited),
                      environment_selectors_modified=False,
                      scope="kernel direct control-flow closure and actual imported memory IFUNC code in this validation process; timing driver is separate")
        return result
    finally:
        for image in images.values():
            image.close()
