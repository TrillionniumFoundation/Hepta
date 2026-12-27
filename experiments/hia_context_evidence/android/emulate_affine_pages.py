"""Run the reviewed ARM64 JNI entry in Unicorn at 4 KiB and 16 KiB page sizes."""
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from pathlib import Path
import struct
import zipfile

import elftools
from elftools.elf.elffile import ELFFile
import unicorn as uc
from unicorn import arm64_const as arm

AAR_SHA256 = "beabb8b265e4594f5709911156bdcd7850d98096a06e749e12726da57e87b8a4"
ELF_SHA256 = "deb622e21c46c40c54cc5d26c1cec919450d7fa3cbb4314b2063da0021b17bcd"
LIB = "jni/arm64-v8a/libhia_affine.so"
JNI = "Java_org_hepta_scalar_NativeAffine_affine"
BASE, STACK, STOP = 0x100000, 0x300000, 0x400000
VALUES = (0, 1, 2, 0x7fffffff, 0x80000000, 0x80000001, 0xfffffffe, 0xffffffff)
X = [getattr(arm, f"UC_ARM64_REG_X{i}") for i in range(31)]
SAVED = X[18:30] + [getattr(arm, f"UC_ARM64_REG_D{i}") for i in range(8, 16)]


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def load_reviewed_elf():
    here = Path(__file__).resolve().parent
    path = here / "hia-affine.aar"
    if not path.exists():
        path = here.parent / "android" / "hia-affine.aar"
    require(path.is_file() and not path.is_symlink(), "expected local hia-affine.aar")
    with path.open("rb") as source:
        archive = source.read(3636)
    require(sha256(archive).hexdigest() == AAR_SHA256, "AAR identity mismatch")
    with zipfile.ZipFile(BytesIO(archive)) as package:
        raw = package.read(LIB)
    require(sha256(raw).hexdigest() == ELF_SHA256, "ELF identity mismatch")
    elf = ELFFile(BytesIO(raw))
    require((elf["e_type"], elf["e_machine"], elf.elfclass, elf.little_endian)
            == ("ET_DYN", "EM_AARCH64", 64, True), "expected AArch64 ELF shared library")
    table = elf.get_section_by_name(".dynsym")
    symbols = table.get_symbol_by_name(JNI)
    require(table.num_symbols() == 2 and symbols and len(symbols) == 1, "JNI export inventory")
    entry = symbols[0]
    require(entry["st_info"]["type"] == "STT_FUNC" and entry["st_info"]["bind"] == "STB_GLOBAL"
            and entry["st_other"]["visibility"] == "STV_DEFAULT"
            and entry["st_shndx"] == elf.get_section_index(".text"), "JNI export binding")
    return raw, elf, entry["st_value"]


def emulate(raw, elf, entry, page):
    vm = uc.Uc(uc.UC_ARCH_ARM64, uc.UC_MODE_ARM)
    # Set this before any other Unicorn operation initializes the engine.
    vm.ctl_set_page_size(page)
    actual_page = vm.ctl_get_page_size()
    require(actual_page == page, "Unicorn rejected the requested page size")
    permissions = {4: uc.UC_PROT_READ, 5: uc.UC_PROT_READ | uc.UC_PROT_EXEC,
                   6: uc.UC_PROT_READ | uc.UC_PROT_WRITE}
    segments = []
    for load in elf.iter_segments(type="PT_LOAD"):
        flags, align = load["p_flags"], load["p_align"]
        off, va = load["p_offset"], load["p_vaddr"]
        size, mem = load["p_filesz"], load["p_memsz"]
        require(flags in permissions and align >= page and (off - va) % page == 0,
                "load permissions or page congruence")
        require(0 < size <= mem and off + size <= len(raw), "load extent")
        start, file_start = va & -page, off & -page
        length = (va - start + mem + page - 1) & -page
        vm.mem_map(BASE + start, length, permissions[flags])
        vm.mem_write(BASE + start, raw[file_start:off + size])
        segments.append({"flags": flags, "relative_start": start, "mapped_bytes": length})
    require([s["flags"] for s in segments] == [4, 5, 6], "unexpected load inventory")
    vm.mem_map(STACK, page, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
    top = STACK + page
    vm.reg_write(arm.UC_ARM64_REG_SP, top)
    vm.reg_write(X[30], STOP)
    for i, register in enumerate(SAVED):
        vm.reg_write(register, 0x11110000 + i)
    digest = sha256()
    calls = 0
    for x, gain, bias in product(VALUES, repeat=3):
        # Unmapped dummy JNIEnv* and jclass handles. Only the low 32 bits of
        # each jint carry arguments. Distinct high halves exercise truncation.
        args = (0x12340000, 0x56780000, x | 0x9999999900000000,
                gain | 0x8888888800000000, bias | 0x7777777700000000)
        for register, value in zip(X, args):
            vm.reg_write(register, value)
        vm.emu_start(BASE + entry, STOP, count=200)
        context = f"page={page}, arguments={(x, gain, bias)}"
        require(vm.reg_read(arm.UC_ARM64_REG_PC) == STOP, "return PC differs for " + context)
        require(vm.reg_read(arm.UC_ARM64_REG_SP) == top and vm.reg_read(X[30]) == STOP,
                "stack or LR differs for " + context)
        require(all(vm.reg_read(r) == 0x11110000 + i for i, r in enumerate(SAVED)),
                "preserved register differs for " + context)
        result = vm.reg_read(X[0])
        require(result == (x * gain + bias - 1) & 0xffffffff, "result differs for " + context)
        digest.update(struct.pack("<4I", x, gain, bias, result))
        calls += 1
    require(calls == 512, "incomplete Cartesian product")
    return {"unicorn_page_bytes": actual_page, "loads": segments, "matched_calls": calls,
            "vectors_sha256": digest.hexdigest()}


def main():
    raw, elf, entry = load_reviewed_elf()
    runs = [emulate(raw, elf, entry, page) for page in (4096, 16384)]
    require(runs[0]["vectors_sha256"] == runs[1]["vectors_sha256"], "page results disagree")
    result = {"schema": "hepta.affine-jni-unicorn-pages.v1",
              "aar_sha256": AAR_SHA256, "elf_sha256": ELF_SHA256, "library": LIB,
              "jni_export": JNI, "entry_rva": entry, "input_values": VALUES,
              "unicorn": uc.__version__, "pyelftools": elftools.__version__,
              "register_checks": ["SP", "LR", "X18-X29", "D8-D15", "return PC"],
              "runs": runs, "total_calls": sum(r["matched_calls"] for r in runs),
              "android_execution": False, "apk_checked": False, "lan_transport": False}
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
