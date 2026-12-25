"""AArch64 v9 finite development observations. No native or device authority."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import argparse
import json
import subprocess
import sys
import tempfile

from elftools.elf.elffile import ELFFile
import unicorn as uc
from unicorn import arm64_const as reg

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from hepta.hia_program import verify_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from tests.test_hia_safe_core_word_memory import word_document

CODE, STOP, ABORT, STACK, DATA = 0x100000, 0x120000, 0x140000, 0x160000, 0x180000
PAGE = 4096
ORDER = {"le": "little", "be": "big"}
VALUE = 0xfedcba9876543210


def require(condition, message):
    if not condition:
        raise ValueError(message)


def observe(linker, directory, kind, write, read):
    core = verify_program(word_document(kind, write, read))
    obj = emit_program_aarch64_direct(core, foreign_buffer_exports=(("word_access", 64),))
    (directory / "case.o").write_bytes(obj.object_bytes)
    subprocess.run([linker, "-flavor", "gnu", "-m", "aarch64elf", "--entry=word_access",
                    "-Ttext=" + hex(CODE), "--defsym=abort=" + hex(ABORT), "-o", "case", "case.o"],
                   check=True, cwd=directory, timeout=10)
    elf = ELFFile(BytesIO((directory / "case").read_bytes()))
    section = elf.get_section_by_name(".text")
    text, entry = section.data(), elf["e_entry"]
    require(elf["e_machine"] == "EM_AARCH64" and section["sh_addr"] == CODE
            and len(text) < PAGE and CODE <= entry < CODE + len(text), "unexpected layout")
    machine = uc.Uc(uc.UC_ARCH_ARM64, uc.UC_MODE_ARM)
    machine.mem_map(CODE, PAGE, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
    machine.mem_write(CODE, text)
    machine.mem_map(ABORT, PAGE, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
    machine.mem_map(STACK, PAGE, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
    machine.mem_map(DATA, PAGE, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
    machine.hook_add(uc.UC_HOOK_CODE, lambda cpu, *unused: cpu.emu_stop(), begin=ABORT, end=ABORT)
    touched = []
    def track(cpu, mode, address, size, value, unused):
        touched.append((mode, address - DATA, size))
    machine.hook_add(uc.UC_HOOK_MEM_READ | uc.UC_HOOK_MEM_WRITE, track, begin=DATA, end=DATA + PAGE - 1)
    counts = Counter()
    # Offset 1 is unaligned even with a full-length base. Include every
    # near-edge offset and offsets whose unchecked sum would wrap.
    for length in (0, 1, 7, 8, 9, 15, 16, 31, 32, 64, 65):
        for offset in [*range(18), 24, 56, 57, 1 << 63, (1 << 64) - 7, (1 << 64) - 1]:
            for other in ([0, 1, 7, 8, 9, 56, (1 << 64) - 1] if kind == "overlap" else [offset]):
                for invert in ([False] if kind == "store" else [False, True]):
                    initial = bytes((i * 113 + 23) & 255 for i in range(80))
                    expected = bytearray(initial)
                    events = []
                    args = [DATA, length, offset]
                    status, result = "returned", 0
                    if length > 64:
                        status, result = "extent_refusal", 1 << 32
                    elif offset + 8 > length:
                        status = "initial_trap"
                    if kind != "load":
                        args.append(VALUE)
                        if status == "returned":
                            expected[offset:offset + 8] = VALUE.to_bytes(8, ORDER[write])
                            events.append((uc.UC_MEM_WRITE, offset, 8))
                    if kind == "overlap":
                        args.append(other)
                    if kind != "store":
                        compare = 0
                        if status == "returned":
                            if other + 8 > length:
                                status = "read_trap_after_store"
                            else:
                                events.append((uc.UC_MEM_READ, other, 8))
                                compare = int.from_bytes(expected[other:other + 8], ORDER[read]) ^ invert
                                result = int(not invert)
                        args.append(compare)
                    machine.mem_write(DATA, initial)
                    machine.reg_write(reg.UC_ARM64_REG_SP, STACK + PAGE)
                    machine.reg_write(reg.UC_ARM64_REG_LR, STOP)
                    for i, arg in enumerate(args):
                        machine.reg_write(reg.UC_ARM64_REG_X0 + i, arg)
                    touched.clear()
                    machine.emu_start(entry, STOP, count=2000)
                    pc = machine.reg_read(reg.UC_ARM64_REG_PC)
                    if "trap" in status:
                        require(pc == ABORT, "expected a bounds trap")
                    else:
                        require(pc == STOP and machine.reg_read(reg.UC_ARM64_REG_X0) == result,
                                "unexpected return or exhausted fuel")
                        require(machine.reg_read(reg.UC_ARM64_REG_SP) == STACK + PAGE, "stack drift")
                    require(touched == events, "wrong order, width or position of data accesses")
                    require(machine.mem_read(DATA, len(initial)) == expected, "final bytes differ")
                    counts[status] += 1
    return {"kind": kind, "write": write if kind != "load" else None, "read": read if kind != "store" else None,
            "core": core.sha256, "object": obj.sha256, "linked_text": sha256(text).hexdigest(),
            "counts": dict(counts), "cases": sum(counts.values())}


def run(linker):
    with tempfile.TemporaryDirectory() as tmp:
        records = [observe(linker, Path(tmp), k, a, b) for k in ("load", "store", "overlap")
                   for a in ORDER for b in (ORDER if k == "overlap" else [a])]
    return {"observations": records, "cases": sum(r["cases"] for r in records),
            "unicorn": uc.__version__, "linker": sha256(linker.read_bytes()).hexdigest(),
            "driver": sha256(Path(__file__).read_bytes()).hexdigest(),
            "native_execution_observed": False, "full_refinement_proved": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rust_lld", type=Path)
    print(json.dumps(run(parser.parse_args().rust_lld.resolve()), indent=2, sort_keys=True))
