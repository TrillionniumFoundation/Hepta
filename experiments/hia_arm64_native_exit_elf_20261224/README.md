# HIAA64E1 — tiny pure exit-only native ET_EXEC, STATIC ONLY

Detached finite experimental native HIA ELF author. Explicit 64-byte
packet (eight LE64 fields): magic HIAA64E1, version1, opcode1..6
(unsigned wrapping add/sub/mul/and/or/xor), two constants0..65535,
three reserved zeros. Exact output4104/workspace8 unchanged; complete
packet validation before writes. Native HIA emits all 200 executable
bytes: ELF64 little-endian machine183, ET_EXEC fixed base0x400000,
entry0x4000b0, two program headers: RX PT_LOAD covering file200B,
64KiB alignment and RW nonexecuting GNU_STACK, no section table,
interpreter, dynamic linkage, data/external imports or loader change.
All six actual machine words authored natively: MOVZ X0,argA,
MOVZ X1,argB, selected pure ALU X0,X0,X1, UBFM/UBFX X0 low8,
MOVZ X8,93, SVC0 (ordinary Linux AArch64 process exit only).
No read/write syscall, file/network/external service, alternate
gate, or other OS operation. Pure Core v8 source expression is
two constants, exact wrapping/bitwise operation, and low8 mask;
the bounded Linux exit interface is separately declared, not
general OS integration. Native HIA computes complete machine and
ELF bytes, host supplies bounded typed inputs only. Existing
HIAA64O1/M1/M2/I1/L1/S1/R1 and all original routes unchanged.

HIA producer source4 funcs/46 blocks/190 ops, exact direct helper
A64 object25936B SHA
c6fe147d398c5830a1752f40e5c2114085bd1e0d55649290db087d80c2221ac0,
actual linked DSO67240B SHA
45dc2005be14f1251d2426ac5342da127f107efc5aa93a16018a3d6a7fec1fe0.
Independent twice-identical direct object/link bytes, five defined
spans,37 internal BL and4 abort calls, sole f0, GLIBC_2.17,
RX/NX/RELRO/NOW, original foreign1MiB manifest. Native formatting
helpers exact old source pinned.

18 actual native static ELF outputs, six operations x three input
pairs (0,0;65535,1;12345,54321). Complete independent static ELF
header/program geometry, actual six decoded instruction words,
entire 200-byte reference parity, exact canonical Core and interpreter
low8 expected values. Six symbolic all admitted 16-bit input pair
UNSAT obligations for wrapping computation/low8 template, one
fixed geometry UNSAT; actual supplied words independently decoded.
Eight static format/machine mutants refused (wrong entry/RWX/
interpreter/stack flags/opcode/extraction/syscall/terminal instruction).
Existing official ARM64 readelf and objdump independently parse all
18 actual emitted images and disassemble exact six words including
UBFX and SVC. No target image executed; files retained nonexecutable.

Actual native serializer helper invocations 21 completed under
unchanged original six-limit host+guest readiness, source/ABI and
loaded-code checks, exit0/stderr0: 18 successful static output
images and three atomic raw malformed packet refusals (magic,
version and op0), status0xfffffffd and fully untouched output/
workspace. On fourth malformed control op7 (22nd attempted helper
process) QEMU refused JIT buffer allocation before original guest
READY, exit1, no stdout, no host gate readback or Y release, no
output/workspace. Exact failure retained; nine subsequent raw
controls not attempted, no retry or cap relaxation.

**Target ET_EXEC execution explicitly unsupported under the
unchanged original target gate**: exit-only code has no six-limit
guest resource readback and original READY/Y handshake. We do not
replace, bypass or weaken it, do not substitute a hosted observer,
and do not attempt target execution, even for expected status0.
Native *producer helper* is separate and used the original
guarded process. Static-only actual generated-image evidence,
not Linux loader/runtime qualification or actual exit result.
No physical execution, general OS ABI, whole selfhost, default,
deployment or production claim. DENY_ALL.
