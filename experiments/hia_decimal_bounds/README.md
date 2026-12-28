# Core access certificates and A64 cursor scheduling

This isolated follow-up to hia_decimal_words checks an agent-proposed
set of loop facts before generating code. It stays outside production
and keeps the original bounded borrowed-memory ABI. Every measured
implementation still validates sizes, null, address overflow and
conflicting overlap before any caller memory access. Accepted callers
supply live, synchronous ordinary RAM of the claimed extents.

## What passes the checker

The agent proposes block invariants. ranges.py constructs obligations
from the verified Core instructions and actual edge arguments. It
starts with only the wrapper's three independently bounded lengths.
Nonconstant source bytes and index words are arbitrary values of
their declared widths. Integer wrapping, shifts, casts and boolean
guards are modeled explicitly. For each reachable block shape it
checks all incoming transfers, both branch alternatives, and access
widths. Unsupported operations or a failure to prove a claim stop the
candidate before any code is emitted.

For an eight-byte index cursor i and a twelve-byte target cursor o,
the loop keeps 3i = 2o. The accepted length is divisible by eight
and 3 times the index extent fits twice the output capacity. A live
row has i+8 within the index loan. During digit conversion the source
position plus the remaining digits and any pending twentieth digit
must remain strictly below the source length. The optional last digit
needs a separate invariant. Calls to the read and write helpers require
the preceding independent codec proofs and a proof of their full
extent at each call site.

* hia_stream retains the preceding executable body, including scalar
  fallbacks that preserve partial effects when an access fails.
* hia_bound preserves the exact hia_stream Core. Its 34 satisfiable
  premises have unsatisfiable disagreement queries. They cover the
  entry, block transfers and all six access sites. After an accepted
  prefix no reachable access can take the scalar trap path.
* hia_cursor replaces the hot blocks in explicit HIA, keeping the
  verified header, capacity checks, pair reader, writers and terminal
  overflow comparison. It separates the 20-digit path, orders live
  parameters to reduce copies and advances the row after each store.
  Its 40 checked obligations include seven access sites. A local
  scheduling pass hoists the repeated multiplier, forwards comparison
  operands, uses zero branches when flags are dead and combines the
  two little-endian offsets in an LDP. This is a combined source and
  scheduling result. The unscheduled variant is checked separately
  for correctness and has no phone timing attributed to it.
* hia_decimal remains the earlier dedicated 480-byte encoder. Both
  matched compiler controls retain their exact original instructions.
  The Android C++ control uses NDK r28b Clang 19 at -O3 -march=armv8-a.
  The Rust 1.95 control uses generic little-endian x86-64 optimized IR
  lowered to freestanding Arm by the same toolchain's LLVM 22.1. A
  native Android Rust frontend remains outside this series.

check_smt.py independently serializes and replays all 74 range queries
through a separate Z3 process, checking every SHA-256 digest. This uses
the same solver family and is not a second independent proof system.
negative.py mutates the index, stride, capacity, digit offset, row
predicate and codec. All six remain valid HIA programs but fail the
optimization admission before code emission.

**A memory proof alone misses a real numeric error.** Changing only the
threshold from 1844674407370955161 to 1844674407370955160 passes the
range obligations while the resulting guest returns (0,0) on the valid
maximum u64. The independent oracle returns (1,18446744073709551615).
The test records this counterexample explicitly. No altered machine
body is included in the phone kit.

decode_cursor.py additionally checks the emitted cursor body with
LLVM 19 disassembly, independently of the source-level range model.
It checks matching wrapper bytes, stack save and restore, all 103
instruction positions from the size gate to the result join, seven
local transitions, six arithmetic lemmas and five incorrect variants.
The arithmetic includes the overflow threshold and the 19-digit upper
bound. This gives local evidence under a limited instruction model.
It does not certify the disassembler, prove arbitrary Core programs,
or establish absolute safety of a compiler, loader or operating system.

## Measured outcomes

One physical Android arm64-v8a API 36 phone, CPU 7, six processes in
ascending then descending rotation order, same PIE and inputs. The
measurement comes after loading and extracting the 389,270 digit
spans from all 411 historical sources. Extraction took median 120.64
and 121.03 ms separately. Each timed pass includes 411 ABI calls,
1,488,384 digits and 4,671,240 output bytes. No inputs were rejected.
Per-file 128-bit oracle comparisons, short outputs, ABI errors and
16,904 conversion boundary cases precede warmed timing. No phone
serial, executable or compressed corpus is retained.

| Entry | First ascending ms | First reverse ms | Warm ascending ms | Warm reverse ms |
|---|---:|---:|---:|---:|
| hia_stream | 4.638 | 4.493 | 4.379 | 4.385 |
| hia_bound | 4.303 | 4.124 | 4.032 | 4.037 |
| hia_cursor | 3.845 | 3.767 | 3.669 | 3.667 |
| hia_decimal | 3.605 | 3.618 | 3.323 | 3.322 |
| cpp_decimal | 3.944 | 3.995 | 3.774 | 3.780 |
| rust_decimal | 4.070 | 4.008 | 3.837 | 3.840 |

Each warm ratio divides wall times in the same block, then takes
within-process and across-process medians. The displayed 95% intervals
resample the six process medians across all 46,656 ordered draws. The
series share hardware and a historical development corpus. The
intervals describe the observed processes and do not account for
device selection, CPU frequency changes or repeated optimization.

| Paired ratio | Ascending [95%] | Reverse [95%] | Slower numerator blocks |
|---|---:|---:|---:|
| hia_bound / hia_stream | 0.922 [0.920, 0.926] | 0.922 [0.920, 0.923] | 1/36 and 1/36 |
| hia_bound / cpp_decimal | 1.071 [1.066, 1.074] | 1.070 [1.065, 1.074] | 34/36 and 35/36 |
| hia_cursor / hia_bound | 0.908 [0.906, 0.912] | 0.910 [0.907, 0.912] | 1/36 and 1/36 |
| hia_cursor / cpp_decimal | 0.970 [0.965, 0.975] | 0.973 [0.968, 0.976] | 2/36 and 1/36 |
| hia_cursor / rust_decimal | 0.954 [0.950, 0.958] | 0.956 [0.954, 0.959] | 2/36 and 2/36 |
| hia_cursor / hia_decimal | 1.103 [1.099, 1.106] | 1.103 [1.100, 1.106] | 35/36 and 34/36 |

Removing proved-redundant checks saved about 7.8% on the unchanged
stream Core. Only the revised HIA and scheduling combination moved
ahead of the matched C++ and Rust controls. It still took about 10%
longer than the dedicated encoder. No broader ranking follows.
Unicorn counted 27,637,956 and 18,516,804 guest instructions for the
two new paths, versus 34,118,154 in the earlier guarded stream.
Per-address checks show each digit, index byte and output byte
was accessed exactly once, with all return values checked.

## Reproduction

Use the same toolchain and full Git history as hia_decimal_words.
Run its verify_words.py first and retain its object bundle and that
of hia_decimal_arm. Supply Z3 4.15.4 on PATH. The formula exporter
writes to an existing, empty directory. The generated ZIP includes
the same transient Android execution procedure. For an optional
linked image inspection add --image /path/to/probe to review_bounds.py
with SHA-256 102cc41c187159fffdf585efa6e62696120c2a9436e57465e4ef3e303c339717.
Without the PIE the record reviewer still reconstructs all timings,
checks object identities and rejects changed records.

```sh
work=$(mktemp -d)
rustc=$(command -v rustc)
python3 -I -B ../hia_decimal_arm/validate.py --rustc "$rustc" --write "$work/old.json" > "$work/old-check.json"
python3 -I -B ../hia_decimal_words/verify_words.py --rustc "$rustc" --parent "$work/old.json" --write "$work/words.json" > "$work/words-check.json"
python3 -I -B verify_bounds.py --rustc "$rustc" --words "$work/words.json" --write "$work/objects.json" > "$work/verified.json"
python3 -I -B bounds_package.py --parent "$work/old.json" --objects "$work/objects.json" --output "$work/android.zip" > "$work/kit.json"
python3 -I -B negative.py > "$work/negative.json"
mkdir "$work/smt"
python3 -I -B check_smt.py --export "$work/smt" > "$work/smt.json"
python3 -I -B decode_cursor.py --objects "$work/objects.json" > "$work/decoded.json"
python3 -I -B profile_bounds.py --objects "$work/objects.json" > "$work/profile.json"
for name in verified kit negative smt decoded profile; do
  cmp "$work/$name.json" "results/$name.json"
done
for i in 1 2; do
  python3 -I -B review_bounds.py --root "results/bounds-411-$i" --parent "$work/old.json" --objects "$work/objects.json" > "$work/review-$i.json"
done
```
