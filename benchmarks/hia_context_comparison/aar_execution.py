"""Emulate the exact JNI entry points in the fixed Android sample AAR.

Only CPU instructions in the RX segment and a private RW stack are modeled.
No Android loader, Java runtime, native system libraries, or JNI services.
"""
import argparse
import io
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import zipfile

from elftools.elf.elffile import ELFFile
import unicorn as uc
from unicorn import arm64_const as reg

HERE = Path(__file__).resolve().parent
BIAS, STACK, STOP = 0x100000, 0x500000, 0x900000
STACK_SIZE = 16384
SP = STACK + STACK_SIZE
PAGE = 4096
MASK = 2**64 - 1
JAVA = "Java_org_trillionnium_hia_ScalarDemo_"


def require(ok, what):
    if not ok:
        raise ValueError(what)


def run(source):
    meta = json.loads((HERE / "evidence/portable-jni.json").read_text())
    require(subprocess.check_output(["git", "-C", source, "rev-parse", "HEAD"],
                                    text=True).strip() == meta["hepta"], "source revision")
    require(not subprocess.check_output(["git", "-C", source, "status", "--porcelain"]), "source drift")
    sys.path.insert(0, str(source))
    from tools.qualify_hia_macos_arm64_scalar import fixtures, fixture_files
    from hepta.hia_program import verify_program
    fhash = {n: sha256(x).hexdigest() for n, x in fixture_files().items()}
    require(sha256(json.dumps(fhash, sort_keys=True).encode()).hexdigest() ==
            meta["fixture_map_sha256"], "fixture drift")
    aar = (HERE / "hia-scalars-arm64.aar").read_bytes()
    require(sha256(aar).hexdigest() == meta["aar_sha256"], "bundle mismatch")
    with zipfile.ZipFile(io.BytesIO(aar)) as bundle:
        raw = bundle.read("jni/arm64-v8a/libhia_scalars.so")
    require(sha256(raw).hexdigest() == meta["android_arm64"]["sha256"], "image mismatch")
    elf = ELFFile(io.BytesIO(raw))
    require(elf["e_machine"] == "EM_AARCH64" and elf["e_type"] == "ET_DYN" and
            elf.little_endian and elf.elfclass == 64, "unexpected target")
    code, = (s for s in elf.iter_segments() if s["p_type"] == "PT_LOAD" and s["p_flags"] & 1)
    require(code["p_flags"] == 5 and code["p_memsz"] == code["p_filesz"], "expected RX text")
    base = BIAS + code["p_vaddr"]
    text = code.data()
    start = base // PAGE * PAGE
    end = (base + len(text) + PAGE - 1) // PAGE * PAGE
    machine = uc.Uc(uc.UC_ARCH_ARM64, uc.UC_MODE_ARM)
    machine.mem_map(start, end - start, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
    machine.mem_write(base, text)
    machine.mem_map(STACK, STACK_SIZE, uc.UC_PROT_READ | uc.UC_PROT_WRITE)

    def function(table, name):
        symbol, = elf.get_section_by_name(table).get_symbol_by_name(name)
        address = BIAS + symbol["st_value"]
        size = symbol["st_size"]
        require(symbol["st_info"]["type"] == "STT_FUNC" and size > 0 and
                base <= address < address + size <= base + len(text), "symbol range")
        return address, text[address-base:address-base+size]

    bodies = {}
    for item in meta["entries"]:
        address, body = function(".symtab", item["symbol"])
        require(sha256(body).hexdigest() == item["arm_text"], "linked HIA text")
        bodies[address] = item["symbol"]
    require(len(bodies) == 11, "body count")
    entries = []
    trace = []

    def observe(cpu, address, size, data):
        if address in bodies:
            trace.append(bodies[address])

    machine.hook_add(uc.UC_HOOK_CODE, observe)
    regs = [getattr(reg, "UC_ARM64_REG_X" + str(i)) for i in range(30)]
    for item, fixture in zip(meta["entries"], fixtures(), strict=True):
        require(item["symbol"] == fixture["name"] and
                item["core"] == verify_program(fixture["document"]).sha256, "Core mismatch")
        entry, shim = function(".dynsym", JAVA + item["method"])
        width = int(item["width"][1:])
        outputs = []
        for case in fixture["cases"]:
            arguments = case["arguments"]
            require(len(arguments) == item["inputs"] <= 6, "JNI arity")
            for dirty in ([False, True] if width < 64 else [False]):
                trace.clear()
                index = len(outputs)
                machine.mem_write(STACK, bytes([index % 256]) * STACK_SIZE)
                initial = [(j + 1) * 0x0101010101010101 + index for j in range(30)]
                for r, value in zip(regs, initial, strict=True):
                    machine.reg_write(r, value)
                # JNIEnv* and jclass point outside any mapped page. The shim never uses them.
                for j, x in enumerate(arguments):
                    high = MASK ^ ((1 << width) - 1) if dirty else 0
                    machine.reg_write(regs[j+2], x | high)
                machine.reg_write(reg.UC_ARM64_REG_LR, STOP)
                machine.reg_write(reg.UC_ARM64_REG_SP, SP)
                machine.emu_start(entry, STOP, count=2048)
                require(machine.reg_read(reg.UC_ARM64_REG_PC) == STOP and
                        machine.reg_read(reg.UC_ARM64_REG_SP) == SP, "return convention")
                require(trace == [item["symbol"]], "unexpected HIA calls")
                require([machine.reg_read(r) for r in regs[18:]] == initial[18:], "saved x18-x29")
                result = machine.reg_read(regs[0])
                require(result == case["expected"], "return bits")
                outputs.append(result)
        entries.append({"method": item["method"], "symbol": item["symbol"],
                        "wrapper_bytes": len(shim), "original_cases": len(fixture["cases"]),
                        "additional_high_bit_cases": len(outputs) - len(fixture["cases"]),
                        "outputs_sha256": sha256(json.dumps(outputs).encode()).hexdigest()})
    require(bytes(machine.mem_read(base, len(text))) == text, "RX bytes changed")
    total = sum(row["original_cases"] for row in entries)
    require(total == 868, "fixture count")
    return {"hepta": meta["hepta"], "aar_sha256": meta["aar_sha256"],
            "so_sha256": sha256(raw).hexdigest(), "harness_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
            "unicorn": uc.__version__, "original_cases": total,
            "additional_high_bit_cases": sum(row["additional_high_bit_cases"] for row in entries),
            "checked": ["matching HIA entry exactly once", "x18-x29", "SP", "PC", "x0", "RX bytes"],
            "android_os": False, "android_device": False, "android_jvm": False, "entries": entries}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    print(json.dumps(run(parser.parse_args().source.resolve()), sort_keys=True, indent=2))
