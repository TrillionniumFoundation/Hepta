"""Offline link and validation of the one reviewed Microsoft x64 weighted function."""
from hashlib import sha256
from itertools import product
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
INPUT = HERE.parent / "six-targets"
if not INPUT.is_dir():
    INPUT = HERE.parent / "release-evidence" / "six-targets"
SOURCE = "91086f9ade3e59a722b2a5f08ef6140d9689fc18c023fb518303a6a91bf95670"
CORE = "e080725cd1576eb145cf579792ee882f61c906b85884b05f908c20f61cdc476d"
RECORD = "5d38fa7b78fbbb9869ac4035d3773f6045b96738b8c583f8b3ba492aa45c09a4"
COFF = "788807824f24576ba52e645ce58807fb802a021758f41b759b147bab83b950ed"
TEXT = "f0dc40bcca79337cb442500f7ae5c41c903f239f6dbdc9b8d0661fc0182b203b"
DLL = "4e9acd8f0a51b4f004b4936263b953201d672d344f6cb1e07d55fc555b88dba0"
WINDOWS = "d3782be7dde0e1c78ed29db37a18d029c1b0dac0"
PRIMARY = "3f622aba742181d329ff87e59e1868bad097c658"
TARGET = "x86_64-pc-windows-msvc"
NAME = "weighted.dll"
BASE = 0x180000000
ALTERNATE = 0x145000000
MASK = (1 << 64) - 1
LINK = ("/dll", "/noentry", "/nodefaultlib", "/machine:x64", "/export:weighted",
        "/out:weighted.dll", "/noimplib", "/timestamp:0", "/subsystem:windows",
        "/dynamicbase", "/nxcompat", "/highentropyva", "/manifest:no", "/opt:ref,noicf",
        "/threads:1", "/incremental:no", "/WX", "weighted.obj")
OFFSETS = (0, 3, 7, 10, 13, 16, 19, 22)
ASSEMBLY = ("mov rax,rcx", "imul rax,rdx", "mov r10,rax", "add r10,r8",
            "mov r11,r10", "sub r11,r9", "mov rax,r11", "ret")


def digest(data):
    return sha256(data).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read_subject():
    raw = (INPUT / "six.json").read_bytes()
    require(digest(raw) == RECORD, "six-target record changed")
    receipt = json.loads(raw)
    require(digest((INPUT / "weighted.hepta").read_bytes()) == receipt["source_sha256"] == SOURCE
            and receipt["core_sha256"] == CORE, "source or Core mismatch")
    require(receipt["windows_source"] == WINDOWS and receipt["hepta"] == PRIMARY
            and len(receipt["windows_unsat"]) == 2, "unexpected upstream profile")
    win = receipt["targets"][TARGET]
    obj = bytes.fromhex(win["object_hex"])
    require(len(obj) == 106 and digest(obj) == win["sha256"] == COFF, "COFF mismatch")
    require(struct.unpack_from("<HHIIIHH", obj) == (0x8664, 1, 0, 84, 1, 0, 0)
            and struct.unpack_from("<8sIIIIIIHHI", obj, 20) ==
            (b".text\0\0\0", 0, 0, 23, 60, 0, 0, 0, 0, 0x60500020)
            and struct.unpack_from("<8sIhHBBI", obj, 84) == (b"weighted", 0, 1, 32, 2, 0, 4),
            "COFF section, symbols or relocation profile")
    require(digest(obj[60:83]) == win["text_sha256"] == TEXT, "COFF text mismatch")
    cases = receipt["five_target_emulation"]["matched_cases"]
    require(len(cases) == receipt["windows_emulated_cases"] == 43, "reference corpus changed")
    return obj, cases


def inspect_pe(raw):
    """Independently bind the exact two-section PE32+ profile and named export."""
    require(len(raw) == 1536 and raw[:2] == b"MZ", "DOS header or file length")
    at = struct.unpack_from("<I", raw, 60)[0]
    require(at == 120 and struct.unpack_from("<4sHHIIIHH", raw, at) ==
            (b"PE\0\0", 0x8664, 2, 0, 0, 0, 240, 0x2022), "AMD64 DLL header")
    opt = at + 24
    require(struct.unpack_from("<HBB5IQII", raw, opt) ==
            (0x20b, 14, 0, 512, 512, 0, 0, 4096, BASE, 4096, 512),
            "PE32+ sizes, entry point, base or alignment")
    require(struct.unpack_from("<IIIHH", raw, opt + 56) == (12288, 512, 0, 2, 0x160),
            "image extent or characteristics")
    require(struct.unpack_from("<IIII", raw, opt + 104) == (0, 16, 8192, 72)
            and raw[opt + 120:opt + 240] == bytes(120), "only export directory allowed")

    mapped = bytearray(12288)
    mapped[:512] = raw[:512]
    # The complete raw extents, including linker padding, are checked before
    # simulating the section virtual sizes. Each virtual section has its own page.
    for index, (name, size, rva, offset, flags, pad) in enumerate((
            (b".text\0\0\0", 23, 4096, 512, 0x60000020, 0xcc),
            (b".rdata\0\0", 72, 8192, 1024, 0x40000040, 0))):
        row = struct.unpack_from("<8sIIIIIIHHI", raw, opt + 240 + index * 40)
        require(row == (name, size, rva, 512, offset, 0, 0, 0, 0, flags),
                "section extent or permissions")
        require(raw[offset+size:offset+512] == bytes([pad]) * (512 - size), "section padding")
        mapped[rva:rva+size] = raw[offset:offset+size]
    require(digest(mapped[4096:4119]) == TEXT, "linked text mismatch")
    exports = struct.unpack_from("<IIHH7I", mapped, 8192)
    require(exports == (0, 0, 0, 0, 0x2028, 1, 1, 1, 0x2035, 0x2039, 0x203d),
            "export table inventory or bounds")
    name, ordinal_base, _, _, eat, npt, ordinals = exports[4:]
    require(mapped[name:eat] == b"weighted.dll\0", "wrong DLL name")
    pointer = struct.unpack_from("<I", mapped, npt)[0]
    ordinal = struct.unpack_from("<H", mapped, ordinals)[0]
    require(pointer == 0x203f and mapped[pointer:0x2048] == b"weighted\0"
            and ordinal + ordinal_base == 1, "wrong export name or ordinal")
    entry = struct.unpack_from("<I", mapped, eat + 4 * ordinal)[0]
    require(entry == 4096, "export must point to the beginning of .text")
    require(digest(raw) == DLL, "other PE bytes changed")
    return bytes(mapped), entry


def command(work, *args):
    return subprocess.check_output(args, cwd=work, timeout=15,
                                   env={"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C"})


def listing(work, entry):
    """Obtain and check the full independent GNU disassembly of linked bytes."""
    require(command(work, "objdump", "--version").splitlines()[0].endswith(b" 2.44"),
            "reviewed GNU objdump 2.44 required")
    output = command(work, "objdump", "-d", "-Mintel", "--no-show-raw-insn", NAME)
    lines = [(int(addr, 16) - BASE - entry, " ".join(asm.split()))
             for addr, asm in re.findall(r"^\s*([a-f0-9]+):[ \t]*(.+)$", output.decode("ascii"), re.M)]
    require(lines == list(zip(OFFSETS, ASSEMBLY)), "unexpected linked disassembly")
    return lines


def link(obj):
    require(digest(obj) == COFF, "only retained COFF is admissible")
    tool = shutil.which(os.environ.get("HIA_LLD", "lld"))
    require(tool is not None, "set HIA_LLD to the installed lld or rust-lld driver")
    linker = str(Path(tool).absolute())
    with TemporaryDirectory() as name:
        work = Path(name)
        (work / "weighted.obj").write_bytes(obj)
        version = command(work, linker, "-flavor", "link", "--version").decode("ascii").split()
        require(version[:2] == ["LLD", "20.1.8"], "reviewed LLD 20.1.8 required")
        command(work, linker, "-flavor", "link", *LINK)
        require(sorted(p.name for p in work.iterdir()) == [NAME, "weighted.obj"],
                "unexpected link outputs")
        raw = (work / NAME).read_bytes()
        mapped, entry = inspect_pe(raw)
        require(mapped[entry:entry+23] == obj[60:83], "COFF and linked text differ")
        lines = listing(work, entry)
        require(raw == (work / NAME).read_bytes(), "DLL changed during disassembly")
        return raw, mapped, entry, lines


def vectors(cases):
    for row in cases:
        x, gain, bias, charge = row["arguments"]
        require((x * gain + bias - charge) & MASK == row["result"], "record differs from integers")
        yield x, gain, bias, charge, row["result"]
    edges = (0, 1, 2, 2**63 - 1, 2**63, 2**63 + 1, MASK - 1, MASK)
    for x, gain, bias, charge in product(edges, repeat=4):
        yield x, gain, bias, charge, (x * gain + bias - charge) & MASK


def formula(lines):
    """Reconstruct the unsigned expression from the reviewed register trace."""
    state = dict(zip(("rcx", "rdx", "r8", "r9"), ("x", "gain", "bias", "charge")))
    for _, line in lines[:-1]:
        op, args = line.split()
        dst, src = args.split(",")
        state[dst] = state[src] if op == "mov" else (op, state[dst], state[src])
    require(state["rax"] == ("sub", ("add", ("imul", "x", "gain"), "bias"), "charge"),
            "arithmetic or ABI mismatch")


def build():
    obj, cases = read_subject()
    first = link(obj)
    require(first == link(obj), "independent local links differ")
    raw, _, entry, lines = first
    formula(lines)
    report = {"schema": "hia.weighted.windows-linked.v1", "target": TARGET,
              "six_target_record_sha256": RECORD, "source_sha256": SOURCE, "core_sha256": CORE,
              "coff_sha256": COFF, "text_sha256": TEXT, "dll_sha256": digest(raw),
              "windows_checkout": WINDOWS, "five_target_checkout": PRIMARY,
              "disassembler": "GNU objdump 2.44",
              "linker": "LLD 20.1.8", "link_arguments": LINK, "identical_links": 2,
              "file_bytes": len(raw), "image_bytes": 12288, "text_bytes": 23,
              "sections": {".text": "RX", ".rdata": "R"}, "imports": 0, "tls": False,
              "dll_entry_rva": 0, "export": "weighted", "export_rva": entry, "ordinal": 1,
              "listing": lines, "native_execution": False, "windows_loader_checked": False}
    return first, list(vectors(cases)), report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--emit-dll", type=Path, help="optional new weighted.dll output")
    args = parser.parse_args()
    (dll, _, _, _), _, result = build()
    if args.emit_dll:
        require(args.emit_dll.name == NAME, "DLL name is fixed")
        with args.emit_dll.open("xb") as stream:
            stream.write(dll)
    print(json.dumps(result, sort_keys=True, indent=2))
