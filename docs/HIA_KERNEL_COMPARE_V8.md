# Complete current-host kernel comparison, protocol v8

This is a kernel component experiment. It does not qualify a common Hepta / Runtime
installation, a fresh Agent, NDU, a whole language, or a deployment to a different
machine. A successful functional control run is not a benchmark result.

## Frozen comparison

The first phase invokes the existing v7 runner without changing its source,
protocol, cases, driver, C/Rust implementations, iteration counts or proof
budgets. It retains all 2,281 cells and 47,901 measured samples, including the
763-cell v6 phase and 1,518-cell layout phase. All original files, command streams,
proof queries and failures remain in their original directories.

The added phase has 139 scenarios: one scalar scenario, 23 sum scenarios,
23 zero-scan scenarios and 92 copy scenarios. A scalar scenario runs six arms;
each span scenario runs all 11 existing arms and two actual C++ arms. The added
denominator is 1,800 cells and 37,800 measured samples. The complete denominator
is **4,081 cells and 85,701 measured samples**. Each cell keeps three warmup
batches and all 21 measured batches. Calls per batch are the original v6 values.

Both C++ arms compile the same `reference_cpp.cpp`: GCC and Clang each use
`-O3 -march=native -std=c++20 -fopenmp-simd -fPIC -shared -fno-exceptions -fno-rtti`.
The implementation uses the standard unsequenced transform/reduce algorithms
and `std::copy_n`; it does not disable vectorization or deliberately restrict
optimization to benefit HIA. Sum expands unsigned bytes to wrapping `uint64_t`;
zero-scan reduces byte OR; scalar multiply-add wraps in `uint64_t`. Copy inputs
are disjoint. The original direct packed-u32 arm retains its original valid-input
equivalence and distinct invalid-input ABI scope.

The actual driver executable and compiler version are recorded. The `-###`
frontend/assembler/linker plan, each executable's exact bytes, original build
arguments, disassembly and final ELF are retained. A compiler plan is not a
syscall trace of the compiler's child processes.

## Same actual addresses

Each added scenario owns one 262,144-byte, page-aligned arena before loading the
business images. Every arm receives the identical source and destination base
addresses, length, direction, gap and per-call offset `1 + (iteration & 15)` in
that process. Copy covers both directions and gaps 131,072 / 131,136; reductions
retain gap 131,072 and source-low direction. The entire arena is reset and
prefaulted outside each timed batch; independent checksums, nonzero controls and
copy canaries are checked outside the timed loop. Affinity remains one selected
CPU and is checked around every batch. Affinity does not imply exclusive CPU
ownership. These layouts do not cover all physical placements or cache states.

Scenario order uses seed 20261206. Every warmup/measured batch independently
shuffles all its arms with seed `202612060000 + scenario_index * 64 + ordinal`.
No arm, cell or sample is selected after observing timing; there is no resume,
selected-cell retry or replacement of a failed run by an old result.

## ISA and loaded bytes

`-march=native` alone is not evidence that a competitor matches a specific HIA
SSE2, AVX2 or AVX512 arm. The frozen primary ceiling is x86-64-v4. The primary HIA
arm is scalar-verified for scalar, verified-avx512-bounded-one for sum/zero, and
verified-avx512-copy-endpoints-fast for copy. Each is paired in advance with C,
Rust, GCC C++ and Clang C++; the complete set contains 556 primary pairs.
All other HIA arms and native competitors remain visible regardless of primary
qualification. No best-performing HIA arm is chosen after measurement.

Each business ELF and the common driver are loaded from retained sealed memfds.
The actual entry address is bound to the ELF symbol and descriptor identity.
Every executable segment's full live bytes are compared with the file before
and after all samples. This observes the ordinary trusted Linux loader; it does
not grant execution authority from a report or prove general ELF semantics.

The pinned iced-x86 1.21.0 decoder walks the finite reachable CFG. Instruction
bytes, CPUID features, imports and unresolved edges are retained in full.
Actual memcpy/memmove GOT targets must equal same-process dlsym targets; their
actual loaded library and complete reachable callee instructions are included.
Actual abort / stack-check-failure targets must also bind to same-process dlsym
and the ordinary final ELF export. Unknown/interposed targets cannot acquire a
known fatal classification merely from their relocation name. The independent
reader recomputes CFG membership and features from the original ELF files.

The exact scope is **reachable CFG with explicitly declared fatal-error tails
excluded; measured input behavior checked**. It does not prove fatal paths
unreachable for every valid input or prove whole C++, Rust or libc semantics.
Fatal-tail instructions are excluded explicitly. CET landing pads are recorded
separately. An unresolved edge or an instruction beyond the fixed ceiling keeps
the measured result but refuses that same-ceiling qualification. A runtime IFUNC
with stronger ISA is never silently counted as same ISA.

## Complete readback and costs

The historical v6/v7 readers remain unchanged. Their old ai395 compiler, linker,
libc and affinity identities do not qualify a new pocket4 execution. The new
`read_hia_kernel_compare.py` is an explicit current-host consumer. It reads all
original v6/v7 rows and commands, candidate object identities, 18 wide proofs,
356 query files, actual current final ELFs/toolchain/libc and the fixed historical
Z3 implementation. It then reads every new original scenario, image, loaded
segment, CFG, shuffle, address, checksum, sample and cost record. It does not
promote historical environment scope or reexecute a kernel to validate a report.

The new phase adds 153 recorded commands; the original phase retains its 2,333
commands. Ordinary commands keep the original 120-second bound, source/version/
compiler-plan commands use 10 seconds, and original proof budgets stay at 60,000
milliseconds. Bounded-owner failures and original streams remain failures.

The whole elapsed cost includes the original complete v7, build/proof work,
current-host readback and new comparison. Each new worker separately partitions
driver load and arena setup, all native-image loading and verification, ISA/
dependency observation, timed warmups, measured kernels, terminal byte/GOT checks
and the remaining host control/record work. Subtotals nested inside commands are
not added again to the whole wall time. Compilation, proof, observation and local
load costs are reported; there is no production deployment or remote adoption
cost measured here. Model requests during this deterministic campaign are zero;
the earlier authoring/model cost is unmeasured and must not be represented as zero.

## Execution

Run from the exact clean committed source on the selected machine, with the
recorded Python environment containing z3-solver 4.15.4.0 and iced-x86 1.21.0:

```sh
python -I -B tools/benchmark_hia_kernel_compare.py --output NEW_EMPTY_PATH --cpu 0
python -I -B tools/read_hia_kernel_compare.py --result NEW_EMPTY_PATH/RESULT.json --expected-commit EXACT_SOURCE_SHA
```

Choose the CPU and new output path before execution. Preserve any failure and
its source identity. A later corrected run must have a different output directory
and an explicit new source scope; it must not overwrite or relabel the failure.
