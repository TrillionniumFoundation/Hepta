# Coalesced pure HIA binary64 arithmetic and an honest mixed-workload benchmark

Explicit additive experiment only, exact unchanged stock Hepta source
50fa70272c8f5528172b644b21d3d5630890e451 tree
7525e5bbc2edd81efe5c127950244954aa06df04. No typed f64 ABI,
default/backend/grammar/provider/install change.

The generator retrieves the exact immutable source of prior published
#1618 add/sub, #1626 mul, #1628 div and #1630 sqrt. It verifies each
SHA-256, extracts complete functions, and refuses any differing
duplicate body. Fifteen unique exact original functions are merged
without editing their bodies. Canonical Core comparison re-verifies
every original function dictionary equals its coalesced counterpart.
Four shared bodies (`shift_jam`, `round_pack`, `normalize_sig`,
`finish_product`) are deduplicated only when byte-identical.

One new `binary64_mixed_bits(a:u64,b:u64,c:u64)->u64` wrapper,
mechanically checked canonical call/dataflow:
`sqrt(abs(((a*b+c)-a)/b))`.
Every operation independently canonicalizes any NaN to positive quiet
0x7ff8000000000000; the explicit final absolute value clears sign bit
before sqrt. No FMA or fused rounding. Existing five scalar exports
keep their exact raw integer bit ABI. Whole coalesced module:
16 functions, 353 Core operations, source18,990 SHA256
f97774b16b2d2f56424748ce29130ebdd702f1acb622ebf6daac5c878bf37aef,
canonical Core46,072 SHA256
020fa5977e44e4b60ce8abab0d7fcb716adee2d5d003e1af24c2772302c815da.

## Actual correctness, not just source composition

The independent mathematical oracle/dataset helper is re-read from
each exact immutable prior source commit; every packed prior result row
is regenerated and hashed to its exact recorded prior native report.
Then every original input is actually re-executed in the *new
coalesced* x86-64 shared image:
- add+sub 285,036 input pairs /570,072 calls;
- mul 301,124 pairs/calls;
- div 301,072 pairs/calls;
- sqrt 274,734 input rows/calls.
Total 1,447,002 exact actual scalar calls.

New mixed correctness: 71,677 independent exact mathematical triples
(boundary Cartesian, seeded full-bit random, all exponent complement
strata), plus 8,192 ordinary-normal and 8,192 wide timing-corpus
rows, verified before timing. All 88,061 triples per each HIA/Rust/C++
arm match the independent composed oracle exactly. 93 actual stock
mixed VM calls pass. The selected HIA direct x64 object is independently
bound to entire 17,007-byte loaded nonwritable executable text pre/post,
48 original call relocations, six exported symbols, two changed link
negative controls refused without execution. A64 stock object emitted
with 18,536-byte text; this coalesced receipt contains no guest execution
(the individual previous operators have separately qualified guest rows).

Rust1.95 and GCC14.2 C++ reference source have the same raw u64 ABI,
same intermediate canonical NaN policy, no fast math, no FP fusion.
Actual function disassembly confirms exactly MULSD, ADDSD, SUBSD,
DIVSD, SQRTSD in each hardware reference. HIA machine text comes from
the unchanged stock direct integer backend. Hardware compiler builds only
the ordinary independent comparator and observer. Exceptions and NaN
payload flags are outside all three compared results.

## Actual negative performance results

These samples are actual native x86-64 process execution on the
Dot executor (not QEMU, and no bare-metal/device identity claim). One
pinned CPU, RNE, FTZ=0/DAZ=0. Two independent preverified 8,192-row
corpora; all six permutations of the three arms, same row order and
same outer function boundary. Per-call process CPU and wall times
retained for every arm. All checksum/clock checks must pass.

Initial equal32 repetitions attempt did correctly match all results,
but actual hardware reference process CPU clock granularity sometimes
reported zero delta at ~1–3 ms wall duration. That attempt is not
timing-qualified. A diagnostic retained exact equal CPU counter values
and matching checksums. Final uses HIA32 repetitions versus
Rust/C++2048 of the same row sequence to reliably resolve their very
different runtimes, with exact per-call normalization. A nondegenerate
FNV accumulation is checked against expected results in every sample;
six permutations preserve timing-order balance. Each corpus totals
1,572,864 timed HIA calls and 100,663,296 each Rust/C++ calls.

| Corpus | HIA median CPU ns/call | Rust | C++ | Median paired HIA/Rust | HIA/C++ |
|---|---:|---:|---:|---:|---:|
| Ordinary normal | 2605.59 | 7.50 | 6.09 | 349.46x slower | 442.72x slower |
| Wide signed raw + subnormal | 2058.27 | 16.75 | 13.59 | 115.27x slower | 151.68x slower |

Ratios are median of six *paired normalized per-call* CPU ratios,
not ratios of independent medians. These numbers are deliberately
preserved as negative performance evidence: pure integer semantic
fallback is correctly portable on the tested implementation but
cannot replace hardware floating-point instructions for extreme
throughput. Actual typed FP machine planning, register/ABI and
formal refinement are still required. No universal performance or
whole-language security claim. The raw report's phrase "physical local
x86-64" denotes actual non-QEMU native process execution; it does not
establish whether the executor itself is bare metal.

## Reproduction

Use exact clean stock checkout with immutable ancestor objects and a
fresh output outside source; already available Rust1.95 compiler and
Debian GCC/G++14.2. The stock direct emit and exact old oracle sources
are checked as part of the qualifier.

```sh
python3 -I -B EXP/generate_module.py --hepta CORE --source NEW.hepta --inventory NEW.json
# Compare with the two exact included files; qualifier redoes this comparison.
python3 -I -B EXP/qualify_coalesced.py --hepta CORE --rustc RUSTC --output NEW_OUTPUT
```

Publication preserves actual source and inventory, exact previous ELF
binding function slice, real qualifier, mixed Rust/C++ sources and C
observer, actual direct machine archive, complete timing/negative/
correctness report and summary. The regenerateable private binary
fixture is 30,787,616 bytes, SHA256
f9b030a19682fdbb6543373327e58781960d05554507a8568420ae3793ea732e;
not published bulky. Actual raw report36,436 SHA256
6c2a833f9d12775cc3c5db7ceac529cdf7895b37e319500ecffb37acbb436c97.
