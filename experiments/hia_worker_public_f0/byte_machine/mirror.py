"""Replay the frozen user functions with a separate x86-64 engine, without guest syscalls."""
from struct import pack
import unicorn as u
import unicorn.x86_const as x

from machine import ENTRY, MASK, need

BASE, INPUT, OUTPUT, TOP = 0x400000, 0x600000, 0x602000, 0x900000
STOP = BASE + 0x51f
SAVED = (x.UC_X86_REG_RBP, x.UC_X86_REG_RBX, x.UC_X86_REG_R12, x.UC_X86_REG_R13,
         x.UC_X86_REG_R14, x.UC_X86_REG_R15)


def cross_check(image, *, stack_bound=4096):
    # One saved RBP and one return address per frame. Check the exact
    # structural budget even if the last mapped page has spare bytes.
    need(type(stack_bound) is int and 0 < stack_bound <= 4*(4096+16), "invalid stack bound")
    extent = (stack_bound + 4095) & -4096
    need(u.__version__ == "2.1.4", "expected Unicorn 2.1.4")
    cpu = u.Uc(u.UC_ARCH_X86, u.UC_MODE_64)
    cpu.mem_map(BASE, (len(image)+4095) & -4096, u.UC_PROT_READ | u.UC_PROT_EXEC)
    cpu.mem_write(BASE, image)
    cpu.mem_map(INPUT, 4096, u.UC_PROT_READ)
    cpu.mem_map(OUTPUT, 4096, u.UC_PROT_WRITE)
    cpu.mem_map(TOP - extent, extent, u.UC_PROT_READ | u.UC_PROT_WRITE)
    state = {}

    def memory(cpu, access, address, size, value, userdata):
        need(size == 8 and not address % 8, "access width or alignment")
        write = access == u.UC_MEM_WRITE
        if INPUT == address and not write:
            state["reads"] += 1
        elif OUTPUT == address and write:
            state["writes"] += 1
        else:
            need(TOP - stack_bound <= address < TOP and address >= cpu.reg_read(x.UC_X86_REG_RSP) - 8,
                 "unmodeled memory access")
            state["stack"] = max(state["stack"], TOP - address)

    def step(cpu, address, size, userdata):
        need(BASE + ENTRY <= address and address + size <= BASE + len(image), "unexpected PC")
        state["steps"] += 1
        if image[address-BASE] == 0x55:
            state["calls"] += 1
            state["level"] += 1
            state["depth"] = max(state["depth"], state["level"])
        if image[address-BASE] == 0xc3:
            state["level"] -= 1

    cpu.hook_add(u.UC_HOOK_CODE, step)
    cpu.hook_add(u.UC_HOOK_MEM_READ | u.UC_HOOK_MEM_WRITE, memory)

    def replay(byte, answer, metrics):
        state.update(steps=0, stack=0, reads=0, writes=0, level=0, depth=0, calls=0)
        pattern = (byte * 73 + 31) & 255
        cpu.mem_write(TOP - extent, bytes([pattern]) * (extent-8) + pack("<Q", STOP))
        cpu.mem_write(INPUT, pack("<Q", byte))
        cpu.mem_write(OUTPUT, pack("<Q", MASK))
        originals = {r: ((pattern + i) * 0x0101010101010101) & MASK for i, r in enumerate(SAVED)}
        for r, value in originals.items():
            cpu.reg_write(r, value)
        cpu.reg_write(x.UC_X86_REG_RSP, TOP - 8)
        cpu.reg_write(x.UC_X86_REG_RDI, INPUT)
        cpu.reg_write(x.UC_X86_REG_RSI, OUTPUT)
        cpu.emu_start(BASE + ENTRY, STOP, count=65537)
        need(cpu.reg_read(x.UC_X86_REG_RIP) == STOP and cpu.reg_read(x.UC_X86_REG_RSP) == TOP
             and all(cpu.reg_read(r) == v for r, v in originals.items()), "ABI or return error")
        need(state["level"] == 0 and state["reads"] == state["writes"] == 1,
             "caller access or call imbalance")
        need(cpu.mem_read(OUTPUT, 8) == pack("<Q", answer), "independent result mismatch")
        need(all(state[k] == v for k, v in metrics.items()), "independent resource mismatch")
    return replay
