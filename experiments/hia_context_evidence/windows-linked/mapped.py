"""Replay only the pinned, freshly linked weighted export under Unicorn."""
import json
from pathlib import Path
import struct
import sys
import unicorn as uc
from unicorn import x86_const as r

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check as pe


def simulate(base):
    (dll, _, _, _), rows, _ = pe.build()
    mapped, entry = pe.inspect_pe(dll)
    pe.require(base in (pe.BASE, pe.ALTERNATE), "unexpected simulation base")
    pe.require(uc.__version__ == "2.1.4", "reviewed Unicorn required")
    vm = uc.Uc(uc.UC_ARCH_X86, uc.UC_MODE_64)
    for offset in range(0, len(mapped), 4096):
        perms = uc.UC_PROT_READ | (uc.UC_PROT_EXEC if offset == entry else 0)
        vm.mem_map(base + offset, 4096, perms)
        vm.mem_write(base + offset, mapped[offset:offset+4096])
    pe.require(bytes(vm.mem_read(base, len(mapped))) == mapped, "mapping changed")
    stack, stop = 0x200000, 0x400000
    sp = stack + 2048 - 8  # RSP mod 16 == 8 at entry. Caller reserves 32 bytes above return.
    initial = bytearray(b"\xa5" * 4096)
    struct.pack_into("<Q", initial, sp - stack, stop)
    vm.mem_map(stack, 4096, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
    vm.mem_write(stack, bytes(initial))
    args = (r.UC_X86_REG_RCX, r.UC_X86_REG_RDX, r.UC_X86_REG_R8, r.UC_X86_REG_R9)
    gpr = ("RBX", "RBP", "RSI", "RDI", "R12", "R13", "R14", "R15")
    saved = {getattr(r, "UC_X86_REG_" + name): 0x7654321000000000+i for i, name in enumerate(gpr)}
    saved.update({getattr(r, f"UC_X86_REG_XMM{i}"): (1 << 127) | (i << 64) | i
                  for i in range(6,16)})
    for reg, value in saved.items():
        vm.reg_write(reg, value)
    trace, reads, writes = [], [], []
    vm.hook_add(uc.UC_HOOK_CODE, lambda v, a, n, d: trace.append(a - base - entry))
    vm.hook_add(uc.UC_HOOK_MEM_READ, lambda v, t, a, n, x, d: reads.append((a, n)))
    vm.hook_add(uc.UC_HOOK_MEM_WRITE, lambda v, t, a, n, x, d: writes.append((a, n)))

    def call(words):
        vm.reg_write(r.UC_X86_REG_RSP, sp)
        for reg, value in zip(args, words, strict=True):
            vm.reg_write(reg, value)
        trace.clear()
        reads.clear()
        writes.clear()
        vm.emu_start(base + entry, stop, count=9)
        pe.require(tuple(trace) == pe.OFFSETS and vm.reg_read(r.UC_X86_REG_RIP) == stop,
                   "incorrect instruction trace or return PC")
        pe.require(reads == [(sp, 8)] and not writes and vm.reg_read(r.UC_X86_REG_RSP) == sp+8,
                   "unexpected memory operation or stack change")
        pe.require(all(vm.reg_read(reg) == v for reg, v in saved.items()), "nonvolatile register changed")
        return vm.reg_read(r.UC_X86_REG_RAX)

    packed = bytearray()
    for x, gain, bias, charge, expected in rows:
        observed = call((x, gain, bias, charge))
        pe.require(observed == expected, "returned word disagrees")
        packed.extend(struct.pack("<5Q", x, gain, bias, charge, observed))
    pe.require(len(rows) == 43 + 4096, "insufficient vectors")
    pe.require(call((7,6,9,2)) == 49 and call((7,6,2,9)) == 35, "ABI negative control")
    pe.require(bytes(vm.mem_read(stack,4096)) == bytes(initial) and
               bytes(vm.mem_read(base,len(mapped))) == mapped, "stack or image changed")
    return {"image_base": base, "preferred": base == pe.BASE, "packed_sha256": pe.digest(packed),
            "retained_vectors": 43, "edge_vectors": 4096, "matched": len(rows),
            "nonvolatile_gpr": list(gpr), "nonvolatile_vector_registers": "XMM6-XMM15",
            "stack_reads_per_call": 1, "writes_per_call": 0,
            "abi_control": {"normal": 49, "r8_r9_swapped": 35}}


if __name__ == "__main__":
    runs = [simulate(base) for base in (pe.BASE, pe.ALTERNATE)]
    pe.require(runs[0]["packed_sha256"] == runs[1]["packed_sha256"], "different words across bases")
    print(json.dumps({"schema": "hia.weighted.windows-linked-unicorn.v1",
                      "dll_sha256": pe.DLL, "unicorn": uc.__version__, "runs": runs,
                      "matched_excluding_controls": sum(row["matched"] for row in runs),
                      "windows_loader_checked": False, "native_execution": False},
                     sort_keys=True, indent=2))
