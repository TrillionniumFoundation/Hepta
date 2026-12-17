# Complete compiler owners as explicit modules

This experiment partitions the entire current graph (14 functions), frontend
(49), object producer (88), and linker (21) into four modules each. It retains
every selected function body and call SCC. A private shared composition helper
uses the original workspace graph, whole-Core admission, frontend, object and
linker checks.

The actual first-generation runs identified two operation gaps in the original
V5 producer. The complete frontend contains two u32-to-u64 casts. The complete
linker contains five checked divisions and two checked remainders. The original
producer refuses both arithmetic opcodes before emitting any object bytes.

The independent generator first reproduces the exact original V5 HIA source.
Its separate object_complete_ops.hepta changes only functions f12 and f22:
operation admission gains the three required operations, and unsigned u64
quotient/remainder gain guarded machine emission. A zero divisor executes UD2
before DIV; every nonzero u64 divisor has an in-range quotient. Signed arithmetic
is not added. The repaired producer retains 88 functions, has 1,118 blocks and
6,080 operations, and keeps the original function/block/operation/SSA capacities.
All other 86 function bodies and the existing machine-emission branches remain
unchanged. The original V5 source and fixed owner selections are untouched.

Run with isolated Python supporting Linux memfd:

    python -I -B experiments/hia_compiler_owners_modular/run_chain.py \
      --development-compiler /absolute/path/to/B3.image.bin \
      --output /absolute/new/directory

Only the exact 627,843-byte development B3 with SHA-256
515c38463d19e40c88f136b70386902d5dfc9b6cc7ca8ddd2f18bee7a702aa3a is admitted.
A B3 retained from a failed cold run remains development-only. This command does
not replace the separate strict cold/report/source-built-owner CI entry.

The intended native chain builds four monolithic seed owners, then compiles each
complete owner through its four explicit modules for three generations. Each
owned stage preserves wall 20 seconds, CPU 10 seconds, cleanup 3 seconds,
address space 256 MiB and stack 8 MiB. Successful products must match their
original guarded output prefixes after ECHILD and original inode custody checks.
Only those products become inputs to the following generation. Slot ABI C
wrapper status and the zero-extended Core u32 result are checked separately.

The u32-only run retained PASS for seed, G1 graph, G1 frontend and G1 object, then
HOLD for G1 linker: its first module returned the original object refusal
0xffffffff at int.rem.checked. All 37 actual calls and cleanup are retained.
The new complete-operation source checkpoint does not claim that its next chain
has passed. Native reports must establish the 4 + 3*4*10 = 124 expected calls,
exact linked payload equality, actual successor execution, finite behavior
controls and boundary probes. Generation 3 needs a subsequent behavior run;
merely producing its bytes does not count as executing that generation.

The host still partitions sources, admits whole Core, owns processes, marshals
buffers, and inspects ELF/ABI/provenance. Success here does not prove all-input
machine refinement, whole-product native replacement, strict cold closure or
permission to remove the old implementation.
