# Register allocation and proved access ranges for HIA leaf functions

This explicit hosted Linux x86-64 profile uses the existing direct machine
encoder, loan wrappers, object writer, ELF checks and no-replace publisher.
The ordinary compiler must first admit the same immutable Core program and
export tuple. The optimization accepts a bounded instruction subset and
makes no decisions based on function names, input contents or benchmark
hashes. Existing default routes and native compiler owners are unchanged.

## Native observations

The [state workload experiment](../hia_state_workloads/README.md) supplies
the 135,051,864-byte binary histogram, 24,884,893-byte JSON structural
index, all per-chunk oracles and the original three libraries. The new
driver rebuilt those three libraries and the native observer, then required
their original **complete binary hashes**. It rebuilt the three new libraries
again after timing and checked byte equality. All 288 measured processes
and 12 warmups completed with every output byte and return checked.
All six libraries passed the same 1,068 boundary and semantic controls each.

| Arm | Histogram median ms | P95 ms | Peak KiB | JSON median ms | P95 ms | Peak KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ordinary HIA | 2,192.640 | 2,328.060 | 133,912 | 728.009 | 858.483 | 50,460 |
| Registers | 653.713 | 744.828 | 133,908 | 226.532 | 364.283 | 50,456 |
| Ranges | 503.609 | 661.693 | 133,908 | 210.438 | 280.077 | 50,456 |
| Compact | 221.086 | 328.205 | 133,908 | 144.980 | 148.115 | 50,456 |
| Clang++ 18.1 native O3 | 97.086 | 140.901 | 135,892 | 55.719 | 70.584 | 52,376 |
| Rust 1.98 native O3 | 90.337 | 96.837 | 134,212 | 50.036 | 58.374 | 50,760 |

Relative to ordinary HIA in the same trial, compact lowering
gave **9.92×** histogram and **5.02×** JSON speedups. Histogram elapsed
time remained 2.45× Rust and 2.28× C++. JSON elapsed time remained 2.90×
Rust and 2.60× C++. These numbers concern two particular workloads and
one physical Intel Core i5-3230M. They establish a remaining performance
gap for this general-purpose path.

The order was balanced across six arms and 24 rounds. Every arm occupied
every position four times and each ordered pair appeared adjacently
four times. The two workload orders alternated. The same native observer
measured one complete invocation per process with CPU affinity 2 and
niceness 15. CPU frequency was uncontrolled. Peak RSS is the maximum
process VmHWM before mapping the reference, including the loaded image,
prefaulted input and outputs. P95 is the 23rd sorted value out of 24.
The receipt retains CPU times, faults, context switches and individual
elapsed times. The JSON task labels structural bytes and quoted spans.
It does not construct a DOM.

## What changed

The table counts static instructions in the complete private function
bodies with GNU objdump. A frame reference here means a memory operand
based on RBP. Counts include entry and return code. There was no
hardware-counter sampling.

| Arm | Histogram instructions | RBP references | Conditional branches | JSON instructions | RBP references | Conditional branches |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Ordinary | 188 | 119 | 8 | 451 | 323 | 12 |
| Registers | 128 | 18 | 8 | 237 | 22 | 6 |
| Ranges | 110 | 18 | 2 | 230 | 22 | 3 |
| Compact | 81 | 18 | 2 | 154 | 18 | 3 |

* **Registers** keeps the dynamic checks. It allocates positional homes
  for block arguments, reuses dead locations, rematerializes constants
  and schedules true parallel copies. Independent symbolic replay checks
  every live use and each edge copy. Register-only conditional moves and
  exact short immediates are also enabled. Together these changes reduced
  the two medians by 70.2% and 68.9%.
* **Ranges** additionally propagates length equalities, constant lengths
  and valid access widths through actual SSA edges. It reduced the
  registers medians by another 23.0% and 7.1%. The analyzer takes
  intersections at joins. The certificate replay requires an empty
  initial fact set and an implication for every edge, including
  backedges. Analysis and replay share the transfer function.
* **Compact** additionally reuses two registers only in blocks where
  the ABI leaves them free. It selects register operands directly,
  replaces exact powers of two in wrapping 64-bit multiplication with
  shifts and removes redundant unsigned widening operations. The
  additional reductions were 56.1% and 31.1%. Both final functions
  used 48-byte frames and zero spill words. These are cumulative
  comparisons, so they cannot isolate a single instruction's cost.

The histogram's length predicate requires 2,048 output bytes. The largest
offset from a zero-extended byte times eight is 2,040. That establishes
the eight-byte access, and a successful load licenses a later store to
the same range. The input loop condition protects one input byte.
For JSON, equality of the two lengths transfers the valid index fact to
the output at the join, even though the two paths produce different
labels. In either loop the valid index proves that adding one is safe.
The receipt lists every removed guard by block, instruction and reason.
No branch guard grants pointer provenance. The caller remains responsible
for live allocations, their actual sizes and exclusive mutable access.

The unit tests cover clobbered allocations, invalid certificates, a
12-value rotating backedge with spills, all 7,776 five-destination copy
combinations, 128 randomized unaligned buffers and four deliberate trap
variants in each of four modes. Trap tests observe SIGABRT and the memory
written before the trap. This is bounded evidence. The profile makes no
universal code-generation or language proof claim.

## Integration and replay

```python
from hepta.hia_leaf_native import build_leaf

receipt = build_leaf(program, output, mode="compact",
                     foreign_buffer_exports=(("histogram", 1048576),
                                             ("json_marks", 1048576)))
```

The API requires verified, primitive, block-local SSA leaf functions
returning one u32, an explicit borrowed-buffer export for each function
and an explicit mode. The operation set is listed in
`hepta/hia_leaf_registers.py`. Owners, calls, signed scalar values,
unreviewed operations and simultaneous native owner selections are
outside the profile. Unknown bounds keep the ordinary check. Rejection
does not select another implementation. Linkage is through the native
C driver. The published file must be new.

From the repository root, run the offline audit and native tests.

```sh
python3 -IB experiments/hia_leaf_opt/audit.py
python3 -B -m unittest discover -s tests -p test_hia_leaf_native.py -v
```

The recorded build used the compiler files from
[0833b58](https://github.com/TrillionniumFoundation/Hepta/commit/0833b58fbced0cbeac2c45b3349ad9474f9aa81d)
with the three new `hepta/hia_leaf_*.py` modules and the two experiment
directories added. Keep a separate clean checkout for the input data.
Use the same machine and compiler versions as the baseline. The driver
requires binary identity with the earlier measurements and stops if
the machine, compiler inputs, tool versions or controls differ.

```sh
set -eu
root=/absolute/path/to/clean/Hepta-at-0833b58
work=$(mktemp -d)
export TMPDIR="$work"
nice -n 15 taskset -c 2 python3 -IB experiments/hia_leaf_opt/measure_leaf.py \
    --source "$root" --out "$work/results"
```
