"""Run fixed A64 leaves only inside an instruction-count-bounded Unicorn VM."""
import unicorn as uc
from unicorn import arm64_const as reg

from pair12_model import decode, require

X = [getattr(reg, f"UC_ARM64_REG_X{i}") for i in range(31)]
D = [getattr(reg, f"UC_ARM64_REG_D{i}") for i in range(8, 16)]
CODE, EXIT, SP = 0x100000, 0x400000, 0x300000


class Leaf:
    def __init__(self, code):
        decode(code)
        self.engine = uc.Uc(uc.UC_ARCH_ARM64, uc.UC_MODE_ARM)
        m = self.engine
        m.mem_map(CODE, 4096, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
        m.mem_write(CODE, code)
        m.mem_protect(CODE, 4096, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
        self.events = []
        # Only one page is mapped. Data reads of the code page also fail the trace.
        m.hook_add(uc.UC_HOOK_CODE, lambda _, a, n, __: self.events.append((a, n)))
        m.hook_add(uc.UC_HOOK_MEM_READ | uc.UC_HOOK_MEM_WRITE,
                   lambda *_: self.events.append("data access"))
        self.initial = {r: 0x6241d100bbfe4455 ^ i for i, r in enumerate(X[1:] + D)}
        self.initial.update({X[30]: EXIT, reg.UC_ARM64_REG_SP: SP})
        for r, value in self.initial.items():
            m.reg_write(r, value)

    def run(self, first, second):
        m = self.engine
        self.events.clear()
        m.reg_write(X[0], first)
        m.reg_write(X[1], second)
        self.initial[X[1]] = second
        m.reg_write(reg.UC_ARM64_REG_NZCV, ((first ^ second) & 15) << 28)
        m.emu_start(CODE, EXIT, count=3)
        require(m.reg_read(reg.UC_ARM64_REG_PC) == EXIT and
                self.events == [(CODE, 4), (CODE + 4, 4), (CODE + 8, 4)], "flow or memory differs")
        require(all(m.reg_read(r) == v for r, v in self.initial.items()), "non-result register changed")
        return m.reg_read(X[0])
