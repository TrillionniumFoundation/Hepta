"""Finite machine-code/VM comparison for the portable scalar build.

The mobile and Darwin objects are bound to the same instruction bytes before
this function is called. Emulate that code once, separately from the two Linux
wrappers and optional Microsoft x64 leaf. No OS services are emulated.
"""
from __future__ import annotations

from hashlib import sha256
from io import BytesIO
import struct

from hepta.hia_program import execute_program

CODE = 0x100000
ABORT = 0x180000  # unmapped, so an unexpected trap path fails the comparison
STACK = 0x200000
LIMIT = 0x10000
RETURN = 0x300000


def _linux_image(obj, symbol, x86):
    """Resolve only the two call relocations of the checked scalar wrapper."""
    from elftools.elf.elffile import ELFFile
    from elftools.elf.relocation import RelocationSection

    elf = ELFFile(BytesIO(obj))
    section = elf.get_section_index(".text")
    code = bytearray(elf.get_section(section).data())
    sets = [s for s in elf.iter_sections() if isinstance(s, RelocationSection)]
    if (len(sets) != 1 or sets[0]["sh_info"] != section or not sets[0].is_RELA()
            or sets[0].num_relocations() != 2):
        raise ValueError("expected exactly two Linux text call relocations")
    table = elf.get_section(sets[0]["sh_link"])
    exports = table.get_symbol_by_name(symbol)
    if not exports or len(exports) != 1 or exports[0]["st_shndx"] != section:
        raise ValueError("expected one public wrapper in the Linux text section")
    resolved = set()
    for row in sets[0].iter_relocations():
        at = row["r_offset"]
        target = table.get_symbol(row["r_info_sym"])
        if target.name == "abort" and target["st_shndx"] == "SHN_UNDEF":
            address = ABORT
            resolved.add("abort")
        elif (target["st_shndx"] == section and target["st_info"]["bind"] == "STB_LOCAL"
              and target["st_info"]["type"] == "STT_FUNC" and target["st_value"] < len(code)):
            address = CODE + target["st_value"]
            resolved.add("body")
        else:
            raise ValueError("unexpected Linux scalar relocation target")
        displacement = address - (CODE + at)
        if x86:
            if (row["r_info_type"], row["r_addend"], code[at-1:at+4]) != (4, -4, b"\xe8" + bytes(4)):
                raise ValueError("expected an x86 PLT32 call")
            struct.pack_into("<i", code, at, displacement - 4)
        else:
            if ((row["r_info_type"], row["r_addend"], code[at:at+4]) != (283, 0, b"\0\0\0\x94")
                    or at % 4 or displacement % 4 or not -(1 << 27) <= displacement < (1 << 27)):
                raise ValueError("expected a bounded AArch64 CALL26")
            struct.pack_into("<I", code, at, 0x94000000 | ((displacement >> 2) & 0x3ffffff))
    if resolved != {"body", "abort"}:
        raise ValueError("expected one internal call and one abort import")
    return bytes(code), exports[0]["st_value"]


def _call(code, entry, x86, arguments, *, windows=False):
    import unicorn as uc
    from unicorn import arm64_const as arm, x86_const as x

    if not 0 <= entry < len(code) <= LIMIT:
        raise ValueError("emulated scalar image is outside its bounds")
    if x86:
        vm = uc.Uc(uc.UC_ARCH_X86, uc.UC_MODE_64)
        params = (x.UC_X86_REG_RDI, x.UC_X86_REG_RSI, x.UC_X86_REG_RDX,
                  x.UC_X86_REG_RCX, x.UC_X86_REG_R8, x.UC_X86_REG_R9)
        saved = (x.UC_X86_REG_RBX, x.UC_X86_REG_RBP, x.UC_X86_REG_R12,
                 x.UC_X86_REG_R13, x.UC_X86_REG_R14, x.UC_X86_REG_R15)
        if windows:
            if len(arguments) > 4:
                raise ValueError("Microsoft x64 scalar arguments must fit four registers")
            params = (x.UC_X86_REG_RCX, x.UC_X86_REG_RDX, x.UC_X86_REG_R8, x.UC_X86_REG_R9)
            saved += (x.UC_X86_REG_RDI, x.UC_X86_REG_RSI)
        pc, sp, result = x.UC_X86_REG_RIP, x.UC_X86_REG_RSP, x.UC_X86_REG_RAX
    else:
        vm = uc.Uc(uc.UC_ARCH_ARM64, uc.UC_MODE_ARM)
        params = [getattr(arm, f"UC_ARM64_REG_X{i}") for i in range(6)]
        saved = [getattr(arm, f"UC_ARM64_REG_X{i}") for i in range(18, 30)]
        pc, sp, result = arm.UC_ARM64_REG_PC, arm.UC_ARM64_REG_SP, arm.UC_ARM64_REG_X0
    vm.mem_map(CODE, LIMIT, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
    vm.mem_write(CODE, code)
    vm.mem_map(STACK, LIMIT, uc.UC_PROT_READ if windows else uc.UC_PROT_READ | uc.UC_PROT_WRITE)
    top = STACK + LIMIT - (32 if windows else 0)  # caller home space on Win64
    if x86:
        vm.reg_write(sp, top - 8)
        vm.mem_write(top - 8, struct.pack("<Q", RETURN))
    else:
        vm.reg_write(sp, top)
        vm.reg_write(arm.UC_ARM64_REG_LR, RETURN)
    for register, value in zip(params, arguments):
        vm.reg_write(register, value)
    for reg in saved:
        vm.reg_write(reg, 0xABC00000 + reg)
    vm.emu_start(CODE + entry, RETURN, timeout=500000, count=8192)
    if (vm.reg_read(pc) != RETURN or vm.reg_read(sp) != top
            or any(vm.reg_read(reg) != 0xABC00000 + reg for reg in saved)):
        raise ValueError("scalar return, stack or preserved register mismatch")
    return vm.reg_read(result)


def _cases(params):
    limits = [(1 << int(p["type"][1:])) - 1 for p in params]
    if not limits:
        return [[]]
    cases = [[0] * len(limits), [1] * len(limits), limits]
    for i, limit in enumerate(limits):
        for value in (limit, (limit + 1) // 2):
            args = [1] * len(limits)
            args[i] = value
            cases.append(args)
    for case in range(32):
        cases.append([int.from_bytes(sha256(f"hia-case-{case}-{i}".encode()).digest()[:8], "little")
                      & limit for i, limit in enumerate(limits)])
    return cases


def compare(checked, common, linux_x86, linux_arm, *, windows=None):
    import elftools
    import unicorn

    fn = checked.as_dict()["functions"][0]
    symbol = fn["name"]
    images = {"linux_x86_64": _linux_image(linux_x86, symbol, True),
              "linux_aarch64": _linux_image(linux_arm, symbol, False),
              "common_arm64": (common, 0)}
    if windows is not None:
        from hepta.hia_windows_x64_scalar_validation import bind_windows_x64_scalar_object
        code, _ = bind_windows_x64_scalar_object(windows, export=symbol)
        images["windows_x64"] = (code, 0)
    rows = []
    mask = (1 << int(fn["returns"][0][1:])) - 1
    for args in _cases(fn["params"]):
        expected = execute_program(checked, symbol, args)
        if expected["status"] != "returned":
            raise ValueError("unexpected VM outcome")
        for name, (code, entry) in images.items():
            try:
                observed = _call(code, entry, name in ("linux_x86_64", "windows_x64"),
                                 args, windows=name == "windows_x64") & mask
            except unicorn.UcError as exc:
                raise ValueError(f"{name} emulation failed for {args}: {exc}") from exc
            if observed != expected["result"]:
                raise ValueError(f"{name} differs from Core for {args}")
        rows.append({"arguments": args, "result": expected["result"]})
    return {"unicorn": unicorn.__version__, "pyelftools": elftools.__version__,
            "instruction_images": {k: {"entry": at, "sha256": sha256(code).hexdigest()}
                                   for k, (code, at) in images.items()},
            "calls": len(images) * len(rows), "matched_cases": rows}
