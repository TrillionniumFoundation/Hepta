# Opt-in A64 registers and inlining for verified Core v8

The preceding hia_decimal_arm experiment measured a large gap between
a literal stack-slot lowering and a single manually specialized leaf.
This experiment applies one source-independent plan to the original
verified program and one explicit source change. No production file,
default policy, ABI or published optimizer rule changes here.

## What is evaluated

register_core.py accepts a checked subset of HIA v8. It validates the
Core and foreign buffer export, then calls the official A64 borrowed
byte wrapper generator. The independent body receives that wrapper's
private argument and result vectors. For scalar unsigned arithmetic,
boolean operators, comparisons, selects, constant right shifts,
wrapping casts, byte loads and stores it emits A64 instructions
directly. Every byte access retains its unsigned index guard.
A failing guard reaches a local terminal BRK.

The plan uses per-block last uses and the caller's live values to
allocate up to 23 registers. Caller values that remain live across an
inlined call are excluded from the child's pool. Inlined returns and
block edges use simultaneous assignments with x17 for cycles. The
wrapper-facing body saves x19 through x28 once and leaves the platform
register x18 untouched. x19 retains the result vector pointer. It
rejects unsupported operations, recursion, excess pressure and large
expansions. There is no register spilling or automatic fallback. There
are no function-name or source-hash recognizers in the optimizer.

* hia_plan and hia_stock use identical Core and ABI. Their difference
  isolates the change of lowering. hia_decimal is the prior specialized
  direct encoder for this same Core.
* hia_source uses the same register allocation and encoding code as
  hia_plan. It replaces only unsigned_decimal with length.hepta.inc before
  ordinary assembly and verification. Length and leading-zero checks
  permit guarding overflow only at the last digit of a 20-digit value.
  All byte checks remain. The original read and write helpers, framing
  and batch behavior are unchanged.
* cpp_decimal and rust_decimal retain the matched length strategy from
  hia_decimal_arm. Both controls and both prior HIA symbol bodies are
  byte-identical to their previously measured versions. The Rust
  control uses Rust 1.95 optimized generic little-endian x86-64 IR
  retargeted by the toolchain's own LLVM to A64. The C++ control uses
  Android NDK r28b Clang 19 at -O3 -march=armv8-a.

## Results

The same physical Android API 36 device ran the same PIE twice in
ascending then descending rotation order. Each series has six distinct
processes on CPU 7. Each process has a first pass and six warmed,
position-balanced blocks for all six entries. Every timed pass performs
411 calls over 389,270 spans of the 50,109,325-byte inventory and
writes 4,671,240 output bytes. The process separately checks every
output byte against a 128-bit oracle, all short targets, malformed
ranges and boundary cases. Independent span preparation took median
120.51 / 120.66 ms outside the conversion window.

| Entry | First ascending ms | First descending ms | Warm ascending ms | Warm descending ms |
|---|---:|---:|---:|---:|
| hia_stock | 156.817 | 157.098 | 156.551 | 156.798 |
| hia_plan | 13.019 | 13.009 | 12.878 | 12.882 |
| hia_source | 10.436 | 10.502 | 10.275 | 10.249 |
| hia_decimal | 3.731 | 3.761 | 3.665 | 3.606 |
| cpp_decimal | 4.057 | 4.180 | 4.055 | 3.971 |
| rust_decimal | 4.211 | 4.225 | 4.096 | 4.034 |

The ratios divide wall times in the same warmed block before taking
within-process then across-process medians. The displayed 95% intervals
resample all six process medians with replacement. They describe the
observed processes under one device's frequency and thermal variation.
Neither process affinity nor reverse ordering fixes CPU frequency.

| Paired numerator / denominator | Ascending [95%] | Descending [95%] |
|---|---:|---:|
| hia_stock / hia_plan | 12.157 [12.029, 12.214] | 12.175 [12.078, 12.223] |
| hia_stock / hia_source | 15.230 [15.126, 15.300] | 15.302 [15.162, 15.358] |
| hia_source / hia_plan | 0.798 [0.793, 0.802] | 0.797 [0.793, 0.800] |
| hia_plan / cpp_decimal | 3.208 [3.134, 3.257] | 3.262 [3.212, 3.299] |
| hia_plan / rust_decimal | 3.148 [3.069, 3.174] | 3.195 [3.111, 3.249] |
| hia_source / cpp_decimal | 2.559 [2.477, 2.581] | 2.584 [2.530, 2.620] |
| hia_source / rust_decimal | 2.511 [2.466, 2.524] | 2.548 [2.506, 2.584] |

Both generic variants lost to both compiler controls in every measured
warm block. Only the custom direct encoder remained ahead of them on
the central timing estimates. The original-source plan improved on
the official backend in all 72 paired warm blocks. The source rewrite
improved on the original-source plan in 71 of 72. These results concern
one isolated stage on the historical inventory.

profile.py measures locally reconstructed guest operations with Unicorn,
independently of Android timings. It checks the per-address multiplicity
of every source, index and destination byte. The original-source plan
retains both reads of each first digit. The rewritten helper reads
every digit once. Both perform every index read and output write.

| Guest events | Official | Same source plan | Revised source plan |
|---|---:|---:|---:|
| Executed instructions | 1,051,570,620 | 133,490,268 | 100,591,838 |
| BL calls | 3,435,145 | 411 | 411 |
| Stack access bytes | 3,405,341,400 | 173,984 | 173,984 |
| Output byte stores | 4,671,240 | 4,671,240 | 4,671,240 |

Stack traffic and helper-call overhead have largely disappeared. The
remaining conversion still loads each byte of both offsets individually,
issues 12 separate guarded output stores and moves values across blocks.
Guest event totals are independent emulation observations, with no
hardware cache or cycle interpretation.

## Correctness and scope

The host official implementation, host revised implementation and both
new A64 guests each passed 26 ABI guards and 1,374 batch checks over
the real corpus plus the prior 16,982 generated cases. Rejection
ordering, untouched canaries, unaligned buffers, controlled out-of-bounds
traps and preserved registers are checked. tests.py exhausts 117,649
six-register simultaneous assignments, including cycles, repeated
sources and a literal. It also exercises 257 lengths through a loop with
swapped registers and nested two-value return, an actual A64 bounds
trap and rejection of a checked cast and register pressure.

other_cores.py applies the unchanged plan to the separately verified
bootstrap count_tokens and lex_assembly. Under Unicorn the former
reproduced all 16,664,705 tokens over 411 files. The latter reproduced
all 199,976,460 output bytes including 49 retry files under the 1 MiB
ABI and 14,099 additional controls. Those two checks make no performance
claim. Differential execution, register tests and disassembly are
insufficient to establish full compiler correctness.

## Reproduction

Use the dependencies and full Git history documented in the sibling
hia_decimal_arm experiment. All output paths below are temporary.
The ZIP includes instructions for authorized transient Android runs.
For full linked-symbol replay, supply an external copy of the recorded
PIE c8cf89b04892a2ded7caf09d5855ab8b3337a5415f172a7c584825993022840b
to review.py with --image. Without an image the reviewer still checks
the object and record digests and emits null for symbols.

```sh
work=$(mktemp -d)
rustc=$(command -v rustc)
python3 -I -B ../hia_decimal_arm/validate.py --rustc "$rustc" --write "$work/previous.json" > "$work/previous-report.json"
python3 -I -B prepare.py --rustc "$rustc" --write "$work/objects.json" > "$work/verified.json"
python3 -I -B package.py --parent "$work/previous.json" --objects "$work/objects.json" --output "$work/android.zip" > "$work/kit.json"
python3 -I -B tests.py > "$work/tests.json"
python3 -I -B other_cores.py > "$work/other_cores.json"
python3 -I -B profile.py --objects "$work/objects.json" > "$work/profile.json"
for name in verified kit tests other_cores profile; do
  cmp "$work/$name.json" "results/$name.json"
done
for i in 1 2; do
  python3 -I -B review.py --root "results/decplan-411-$i" --parent "$work/previous.json" --objects "$work/objects.json" > "$work/review-$i.json"
done
```
