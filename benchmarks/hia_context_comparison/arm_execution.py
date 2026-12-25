"""Exercise only the repository's fixed portable integer fixtures in an A64 emulator."""
from __future__ import annotations

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from elftools import __version__ as elf_version
from elftools.elf.elffile import ELFFile
import unicorn as uc
from unicorn import arm64_const as reg

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
from hepta.hia_program import verify_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
from tools.qualify_hia_macos_arm64_scalar import fixtures, fixture_files

CODE, EXIT, STACK = 0x100000, 0x110000, 0x300000
PAGE = 4096
SP = STACK + PAGE


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def linked(linker, obj, name, directory):
    source = directory / "input.o"
    source.write_bytes(obj)
    output = directory / "linked.elf"
    # No libc. Aborting transfers to an unmapped address and fails the run.
    cmd = [linker, "-flavor", "gnu", "-m", "aarch64elf", "--entry=" + name,
           "-Ttext=" + hex(CODE), "--defsym=abort=0x200000", "-o", output, source]
    subprocess.run(cmd, check=True, timeout=15)
    raw = output.read_bytes()
    elf = ELFFile(BytesIO(raw))
    section = elf.get_section_by_name(".text")
    require(elf["e_machine"] == "EM_AARCH64" and section["sh_addr"] == CODE, "wrong target")
    data = section.data()
    require(0 < len(data) <= PAGE and CODE <= elf["e_entry"] < CODE + len(data), "bad range")
    return data, elf["e_entry"]


def run_cases(text, entry, cases):
    machine = uc.Uc(uc.UC_ARCH_ARM64, uc.UC_MODE_ARM)
    machine.mem_map(CODE, PAGE, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
    machine.mem_write(CODE, text)
    machine.mem_map(STACK, PAGE, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
    saved = [getattr(reg, "UC_ARM64_REG_X" + str(i)) for i in range(19, 30)]
    observed = []
    for i, case in enumerate(cases):
        machine.mem_write(STACK, bytes([i % 256]) * PAGE)
        sentinels = [(j + 1) * 0x101010101010101 + i for j in range(len(saved))]
        for register, value in zip(saved, sentinels, strict=True):
            machine.reg_write(register, value)
        for j in range(8):
            machine.reg_write(reg.UC_ARM64_REG_X0 + j, 0xBBBBBBBBBBBBBBBB)
        for j, value in enumerate(case["arguments"]):
            machine.reg_write(reg.UC_ARM64_REG_X0 + j, value)
        machine.reg_write(reg.UC_ARM64_REG_LR, EXIT)
        machine.reg_write(reg.UC_ARM64_REG_SP, SP)
        machine.emu_start(entry, EXIT, count=2048)
        require(machine.reg_read(reg.UC_ARM64_REG_PC) == EXIT, "did not return")
        require(machine.reg_read(reg.UC_ARM64_REG_SP) == SP, "stack not restored")
        require([machine.reg_read(r) for r in saved] == sentinels, "callee-saved register changed")
        result = machine.reg_read(reg.UC_ARM64_REG_X0)
        require(result == case["expected"], "incorrect scalar result")
        observed.append(result)
    require(bytes(machine.mem_read(CODE, len(text))) == text, "code changed")
    return sha256(json.dumps(observed).encode()).hexdigest()


def run(linker):
    fixture_map = {name: sha256(raw).hexdigest() for name, raw in fixture_files().items()}
    rows = []
    for fixture in fixtures():
        program = verify_program(fixture["document"])
        results = []
        for producer in (emit_android_arm64_scalar_object, emit_program_aarch64_direct):
            image = producer(program)
            with tempfile.TemporaryDirectory() as tmp:
                text, entry = linked(linker, image.object_bytes, fixture["name"], Path(tmp))
            result = run_cases(text, entry, fixture["cases"])
            results.append(result)
            rows.append({"target": image.target, "fixture": fixture["name"],
                         "core_sha256": program.sha256, "object_sha256": sha256(image.object_bytes).hexdigest(),
                         "linked_text_sha256": sha256(text).hexdigest(), "entry_offset": entry - CODE,
                         "cases": len(fixture["cases"]), "returns_sha256": result})
        require(len(set(results)) == 1, "target disagreement")
    require(len(rows) == 22 and sum(r["cases"] for r in rows) == 1736, "fixture set changed")
    return {"schema": "hia.context-comparison.a64-emulation.v1", "rows": rows,
            "fixture_map_sha256": sha256(json.dumps(fixture_map, sort_keys=True).encode()).hexdigest(),
            "driver_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
            "linker_sha256": sha256(linker.read_bytes()).hexdigest(),
            "linker": subprocess.check_output([linker, "-flavor", "gnu", "--version"], text=True).strip(),
            "unicorn": uc.__version__, "pyelftools": elf_version,
            "full_abi_proved": False, "os_loader_exercised": False, "device_observed": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rust_lld", type=Path)
    print(json.dumps(run(parser.parse_args().rust_lld.resolve()), indent=2, sort_keys=True))
