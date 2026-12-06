"""Independent ELF relocation and Unicorn execution for A64 development tests.

This is instruction emulation, never a Linux process, actual-device result or
whole-backend proof. Runtime callbacks are an independently observed finite
allocator/libc model. Native Linux C/allocator qualification is a separate gate.
"""
from __future__ import annotations

import struct

from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM, UC_HOOK_CODE
from unicorn import arm64_const as registers


class EmulatedAbort(RuntimeError):
    pass


class A64Emulator:
    BASE = 0x1000000
    IMPORTS = 0x2000000
    HEAP = 0x3000000
    STACK = 0x4000000
    STACK_BYTES = 2 * 1024 * 1024
    STOP = 0x5000000

    def __init__(self, object_bytes):
        data = object_bytes
        assert type(data) is bytes and data[:8] == b"\x7fELF\x02\x01\x01\x00"
        header = struct.unpack_from("<16sHHIQQQIHHHHHH", data)
        assert header[1:4] == (1, 183, 1)
        shoff, entsize, count = header[6], header[11], header[12]
        assert entsize == 64 and count == 7 and shoff + count * entsize == len(data)
        sections = [struct.unpack_from("<IIQQQQIIQQ", data, shoff + i * 64) for i in range(count)]
        names_header = sections[header[13]]
        names = data[names_header[4]:names_header[4] + names_header[5]]
        section_by_name = {}
        for index, row in enumerate(sections[1:], 1):
            name = names[row[0]:].split(b"\0", 1)[0].decode("ascii")
            assert name not in section_by_name and row[4] + row[5] <= shoff
            section_by_name[name] = (index, row, data[row[4]:row[4] + row[5]])
        text_index, text_section, text = section_by_name[".text"]
        assert text_section[1:3] == (1, 6) and len(text) % 4 == 0
        assert section_by_name[".note.GNU-stack"][1][2] == 0
        _, symbols_header, symbol_bytes = section_by_name[".symtab"]
        _, _, strings = section_by_name[".strtab"]
        assert symbols_header[9] == 24 and len(symbol_bytes) % 24 == 0
        symbols, definitions, undefined = [], {}, []
        for offset in range(0, len(symbol_bytes), 24):
            name_at, info, other, section, value, size = struct.unpack_from("<IBBHQQ", symbol_bytes, offset)
            name = strings[name_at:].split(b"\0", 1)[0].decode("ascii")
            row = {"name": name, "info": info, "section": section, "offset": value, "size": size}
            symbols.append(row)
            if section == text_index and info & 15 == 2:
                assert name not in definitions and value + size <= len(text) and value % 4 == 0
                definitions[name] = self.BASE + value
            elif section == 0 and name:
                assert name not in undefined
                undefined.append(name)
        assert set(undefined) <= {"abort", "calloc", "malloc", "free", "memcpy", "memmove", "memset"}
        self.entries = definitions
        self.stub_names = {self.IMPORTS + index * 16: name for index, name in enumerate(undefined)}
        targets = {name: address for address, name in self.stub_names.items()} | definitions
        patched = bytearray(text)
        _, reloc_header, relocations = section_by_name[".rela.text"]
        assert reloc_header[9] == 24 and len(relocations) % 24 == 0
        seen = set()
        for offset in range(0, len(relocations), 24):
            location, info, addend = struct.unpack_from("<QQq", relocations, offset)
            assert location not in seen and location % 4 == 0 and location + 4 <= len(text)
            seen.add(location)
            assert info & 0xffffffff == 283 and addend == 0
            assert patched[location:location + 4] == b"\0\0\0\x94"
            symbol = symbols[info >> 32]["name"]
            delta = targets[symbol] - (self.BASE + location)
            assert delta % 4 == 0 and -(1 << 27) <= delta < (1 << 27)
            struct.pack_into("<I", patched, location, 0x94000000 | ((delta >> 2) & 0x3ffffff))
        self.uc = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
        self.uc.mem_map(self.BASE, (len(patched) + 4095) & -4096)
        self.uc.mem_write(self.BASE, bytes(patched))
        self.uc.mem_map(self.IMPORTS, 4096)
        for address in self.stub_names:
            self.uc.mem_write(address, struct.pack("<I", 0xd65f03c0))
        self.uc.mem_map(self.HEAP, 4 * 1024 * 1024)
        self.uc.mem_map(self.STACK, self.STACK_BYTES)
        self.uc.mem_map(self.STOP, 4096)
        self.uc.hook_add(UC_HOOK_CODE, self._runtime, begin=self.IMPORTS, end=self.IMPORTS + 4095)

    @staticmethod
    def reg(index):
        return getattr(registers, "UC_ARM64_REG_X" + str(index))

    def _range(self, pointer, length):
        if length == 0:
            return
        assert any(base <= pointer and pointer + length <= base + size
                   for base, size in self.active.items()), ("outside live allocation", pointer, length)

    def _runtime(self, uc, address, size, user):
        name = self.stub_names[address]
        args = [uc.reg_read(self.reg(i)) for i in range(3)]
        self.events.append((name, tuple(args)))
        answer = 0
        if name == "abort":
            self.aborted = True
            uc.emu_stop()
            return
        if name in {"malloc", "calloc"}:
            self.attempts += 1
            length = args[0] if name == "malloc" else args[0] * args[1]
            if (length > self.max_allocation or length > 4 * 1024 * 1024
                    or self.fail_alloc_on == self.attempts
                    or self.cursor + max(16, length) > self.HEAP + 4 * 1024 * 1024):
                self.denied += 1
            else:
                answer = self.cursor
                self.cursor += (max(16, length) + 15) & -16
                self.active[answer] = length
                self.allocations += 1
                if length:
                    uc.mem_write(answer, (b"\0" if name == "calloc" else b"\xa5") * length)
        elif name == "free":
            if args[0]:
                assert args[0] in self.active, ("invalid or duplicate free", args[0])
                del self.active[args[0]]
                self.releases += 1
        elif name == "memset":
            self._range(args[0], args[2])
            uc.mem_write(args[0], bytes([args[1] & 255]) * args[2])
            answer = args[0]
        elif name in {"memcpy", "memmove"}:
            self._range(args[0], args[2])
            self._range(args[1], args[2])
            if name == "memcpy" and args[2]:
                assert args[0] + args[2] <= args[1] or args[1] + args[2] <= args[0]
            uc.mem_write(args[0], bytes(uc.mem_read(args[1], args[2])))
            answer = args[0]
        else:
            raise AssertionError("unreviewed emulated runtime import")
        # A real AAPCS64 callee may destroy all these registers. Poisoning
        # them catches dependence on accidental Python callback preservation.
        for index in range(1, 18):
            uc.reg_write(self.reg(index), 0xa5a5000000000000 | index)
        uc.reg_write(registers.UC_ARM64_REG_NZCV, 0xa0000000)
        uc.reg_write(self.reg(0), answer)

    def call(self, name, arguments, return_type, *, fail_alloc_on=None,
             max_allocation=1 << 20, dirty_highs=False, instruction_limit=3000000):
        assert name in self.entries and len(arguments) <= 128
        self.events, self.active = [], {}
        self.cursor = self.HEAP
        self.allocations = self.releases = self.denied = self.attempts = 0
        self.aborted = False
        self.fail_alloc_on, self.max_allocation = fail_alloc_on, max_allocation
        stack_pointer = self.STACK + self.STACK_BYTES - 4096
        for index in range(31):
            self.uc.reg_write(self.reg(index), 0x1234000000000000 | index)
        saved = {index: self.uc.reg_read(self.reg(index)) for index in range(18, 30)}
        for index, value in enumerate(arguments):
            value = int(value) & ((1 << 64) - 1)
            if index < 8:
                self.uc.reg_write(self.reg(index), value)
            else:
                self.uc.mem_write(stack_pointer + (index - 8) * 8, struct.pack("<Q", value))
        self.uc.reg_write(registers.UC_ARM64_REG_SP, stack_pointer)
        self.uc.reg_write(self.reg(30), self.STOP)
        self.uc.emu_start(self.entries[name], self.STOP, timeout=2000000, count=instruction_limit)
        if self.aborted:
            raise EmulatedAbort(name)
        assert self.uc.reg_read(registers.UC_ARM64_REG_PC) == self.STOP, "emulation exhausted its bound"
        assert self.uc.reg_read(registers.UC_ARM64_REG_SP) == stack_pointer, "unbalanced AAPCS64 stack"
        for index, value in saved.items():
            assert self.uc.reg_read(self.reg(index)) == value, ("callee/platform register changed", index)
        value = self.uc.reg_read(self.reg(0))
        if return_type in {None, "unit"}:
            answer = None
        elif return_type == "bool":
            answer = bool(value & 1)
        else:
            bits = 64 if return_type.endswith("size") else int(return_type[1:])
            value &= (1 << bits) - 1
            answer = value - (1 << bits) if return_type.startswith("i") and value >> (bits - 1) else value
        return {"result": answer, "allocations": self.allocations, "releases": self.releases,
                "live_owners": len(self.active), "denied": self.denied,
                "events": tuple(self.events), "instruction_emulation": True,
                "native_linux_execution": False, "physical_device_execution": False}
