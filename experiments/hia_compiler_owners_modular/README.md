# Complete compiler owners as explicit modules

This experiment partitions the entire current graph (14 functions), frontend
(49), object producer (88), and linker (21) into four modules each. It retains
each original function body and call SCC. A private shared composition helper
in the workspace pipeline uses the same graph, whole-Core admission, frontend,
object and linker checks.

The complete frontend needs two u32-to-u64 casts. The original V5 producer's
admission list omits that pair. generate_object.py reproduces the original
complete HIA producer, then changes exactly one authoring predicate. The resulting
producer has 6,035 operations rather than 6,032; 87 of its 88 Core function bodies
are unchanged. This source keeps the original object format, machine emission
and all capacity limits. It is a separate experimental source, leaving the
original V5 source and fixed owner selections intact.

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

The source checkpoint does not assert that this chain has run or passed.
Native reports must separately establish the 4 + 3*4*10 = 124 expected calls,
exact linked payload equality, actual successor execution, finite behavior
controls and boundary probes. Generation 3 still needs a subsequent behavior
run; merely producing its bytes does not count as executing that generation.

The host still partitions sources, admits whole Core, owns processes, marshals
buffers, and inspects ELF/ABI/provenance. Success here does not prove all-input
machine refinement, whole-product native replacement, strict cold closure or
permission to remove the old implementation.
