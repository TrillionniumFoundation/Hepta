"""Check a freestanding selector sweep, including the write and exit requests."""
import unicorn as u
import unicorn.arm64_const as a
from link import BASE, OFFSET, CODE, need, header


def observe(image, expected, calls, short=False):
    need(u.__version__ == "2.1.4" and image[:OFFSET] == header(len(image)), "envelope")
    cpu = u.Uc(u.UC_ARCH_ARM64, u.UC_MODE_ARM)
    cpu.mem_map(BASE, 65536, u.UC_PROT_READ | u.UC_PROT_EXEC)
    cpu.mem_write(BASE, image)
    top = 0x900000
    cpu.mem_map(top - 16384, 16384, u.UC_PROT_READ | u.UC_PROT_WRITE)
    cpu.reg_write(a.UC_ARM64_REG_SP, top)
    results, events = [], []
    def service(cpu, interrupt, unused):
        pc = cpu.reg_read(a.UC_ARM64_REG_PC) - BASE
        args = [cpu.reg_read(a.UC_ARM64_REG_X0+i) for i in range(3)]
        number = cpu.reg_read(a.UC_ARM64_REG_X8)
        need(interrupt == 2, "unexpected trap")
        if not events:
            need(number == 64 and pc == OFFSET+56 and args == [1,top-256,256], "write ABI")
            need(bytes(cpu.mem_read(args[1],256)) == expected, "unexpected bytes")
            cpu.reg_write(a.UC_ARM64_REG_X0, 255 if short else 256)
        else:
            need(number == 93 and pc == OFFSET+72 and args[0] == int(short), "exit ABI")
            cpu.emu_stop()
        events.append(number)

    def returned(cpu, address, size, unused):
        if address == BASE + OFFSET + 20:
            i = len(results)
            result = cpu.reg_read(a.UC_ARM64_REG_X0)
            need(i < 256 and result == expected[i] and cpu.reg_read(a.UC_ARM64_REG_X19) == i
                 and cpu.reg_read(a.UC_ARM64_REG_X20) == top-256+i
                 and cpu.reg_read(a.UC_ARM64_REG_SP) == top-256, "wrong complete result or ABI")
            results.append(result)

    for site, target in calls.items():
        word = int.from_bytes(image[site:site+4], "little")
        disp = ((word & 0x3ffffff) ^ (1 << 25)) - (1 << 25)
        need(word >> 26 == 37 and site+4*disp == target, "wrong call")
    cpu.hook_add(u.UC_HOOK_INTR, service)
    cpu.hook_add(u.UC_HOOK_CODE, returned, begin=BASE+OFFSET+20, end=BASE+OFFSET+20)
    cpu.emu_start(BASE+OFFSET, BASE+len(image), count=3000000)
    need(events == [64,93] and bytes(results) == expected, "incomplete sweep")
