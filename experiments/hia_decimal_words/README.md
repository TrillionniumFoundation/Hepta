# Guarded AArch64 word operations for HIA byte helpers

This opt-in experiment keeps the stock borrowed-byte wrapper and
does not change the production ABI or optimizer. It extends the
source-independent register plan in hia_decimal_plan. All new code
passes through ordinary HIA assembly and Core verification.

## Optimization and limits

recognize.py accepts only short single-block helpers with a uniform
integer offset, one borrowed buffer, supported unsigned arithmetic and
a fixed stream of loads or stores. It symbolically reconstructs each
address and value. An access is combined only if Z3 finds no bit-vector
counterexample to consecutive offsets, order and little-endian
composition for arbitrary input bytes or stored integers. Unknown
results keep the original lowering. The helper's name is irrelevant.

wide.py emits SUBS, CCMP, B.HI for the unsigned predicate
`size >= width && position <= size - width`. On little-endian Android
A64 this admits an unaligned ordinary word access to caller-owned RAM.
A failure transfers to the original scalar helper, preserving effects
before a later trap, including partially written results. This assumes
live synchronous buffers and excludes MMIO and concurrent mutation.
controls.py checks three widths, rejects two altered helpers, and
executes all capacities from 0 to 16 for an unaligned eight-byte write
at offset 1. For the nine failing cases it checks every byte written
before the actual guest BRK. The other eight return normally.

compact.py and flow.py simplify local branches, remove unreachable
instructions, preserve register dependencies, fuse eligible multiply
and add pairs and avoid a boolean temporary when the register is dead
and the flags remain available. These changes do not require target
profiling. Their correctness relies on the finite encoding subset.
The codec proofs are local, without a complete register allocator,
instruction-emitter or loader proof.

## Matched physical measurements

All six symbols share one linked Android arm64-v8a PIE. hia_word
uses the original Core from hia_decimal_arm. hia_fast uses the
previously verified length.hepta.inc helper. hia_stream explicitly rewrites
the HIA loop to consume a pair of u32 offsets as one little-endian
u64, traverse input and output with byte cursors, and stop checking
overflow before the twentieth digit. Every accepted prefix shorter
than 20 digits fits in u64. A longer canonical integer cannot fit.
The last digit of a 20-digit value still checks the full threshold.
The previous assembly writer helpers and 1 MiB ABI remain unchanged.
All three entries use the same register and codec optimizer.

hia_decimal retains the earlier 480-byte custom encoder. cpp_decimal
and rust_decimal retain the previous matched length strategies.
All three control symbol bodies match their preceding measurements
byte for byte. The C++ control uses Android NDK r28b Clang 19 with
-O3 -march=armv8-a. The Rust control uses Rust 1.95 generic x86-64
frontend IR retargeted by its LLVM 22.1 backend to freestanding A64.
No native Android Rust frontend comparison is implied.

The same physical Android API 36 device ran six rotations on CPU 7
in each direction using the same 411-file corpus. Input preparation
cost median 120.66 / 121.25 ms apart from conversion. Each measured
pass includes 411 ABI calls over 389,270 unsigned spans containing
1,488,384 digits, and writes 4,671,240 bytes. No span was rejected.
Short output, 16,904 conversion controls and 20 ABI cases are checked
separately in each process against an independent 128-bit reference.
A process-local first observation precedes the operand tests. Six
position-balanced warmed blocks follow them.

| Symbol | First ascending ms | First reverse ms | Warm ascending ms | Warm reverse ms |
|---|---:|---:|---:|---:|
| hia_word | 8.473 | 8.435 | 8.385 | 8.363 |
| hia_fast | 5.879 | 5.920 | 5.710 | 5.702 |
| hia_stream | 4.647 | 4.536 | 4.406 | 4.384 |
| hia_decimal | 3.620 | 3.441 | 3.352 | 3.328 |
| cpp_decimal | 3.949 | 3.937 | 3.795 | 3.784 |
| rust_decimal | 4.070 | 4.045 | 3.857 | 3.832 |

The wall-time ratios below divide within each warm block and take
the median per process, then across processes. The 95% intervals
resample the six process medians over all 46,656 ordered draws. These
descriptive intervals do not bound cross-device variation or control
CPU frequency. Comparisons to earlier series should use the matched
compiler bodies because absolute times vary.

| hia_stream over peer | Ascending [95%] | Reverse [95%] | Slower blocks |
|---|---:|---:|---:|
| cpp_decimal | 1.162 [1.153, 1.165] | 1.158 [1.154, 1.162] | 35/36 and 35/36 |
| rust_decimal | 1.142 [1.141, 1.150] | 1.141 [1.141, 1.149] | 35/36 and 35/36 |
| hia_decimal | 1.313 [1.310, 1.321] | 1.318 [1.314, 1.326] | 36/36 and 35/36 |
| hia_word | 0.525 [0.524, 0.528] | 0.524 [0.523, 0.528] | 0/36 and 0/36 |
| hia_fast | 0.771 [0.769, 0.776] | 0.769 [0.767, 0.771] | 0/36 and 1/36 |

The fastest generic path remains approximately 16% slower than matched
C++ and 14% slower than the Rust control. The unchanged Core with
generic word operations takes 2.210 / 2.210 times the C++ control.
The previous register-only plan had ratios 3.208 / 3.262 on that Core
in separate sessions.

## Independent checks

verify_words.py compares three Unicorn A64 bodies plus the stock x86-64
lowering of the new HIA stream source to the original oracle. Every
entry passes 26 ABI controls, 1,374 batch checks, all 411 real files
and 16,982 generated examples. profile_words.py checks every access
multiplicity of each mapped source, index and destination range. No
timed corpus access transferred to the fallback. Both index and output
ranges were fully consumed by all three implementations. The original
Core still reads the first digit twice. The others read each digit
once. Unicorn counted 76,929,577 guest instructions for hia_word,
45,604,543 for hia_fast and 34,118,154 for hia_stream. These are
guest operations and give no hardware cache or cycle counts.

generality.py also applies the same optimizer to the verified
count_tokens and lex_assembly entries. It reproduces all 16,664,705
tokens and 199,976,460 lexical output bytes on the 411 files, with
the existing 1 MiB capacity, 49 retries and 14,099 additional lexer
controls. There is no new phone timing claim for these two entries.

## Reproduce

Use a local Git history containing both revisions documented in
hia_decimal_arm and the same x86-64 Python, Rust, Unicorn, z3-solver,
GCC and LLVM dependencies. The generated kit is self-contained for
NDK builds and contains the temporary Android protocol. The external
PIE used for linked data inspection has SHA-256
d13774d08a38b0c2fa36595ffa6485a835b69115449d3f46f9a6e75a384db819.
Use --image /path/to/probe for the optional linked-code audit. Without
that input the reviewer still validates the raw records, deterministic
package and object hashes, paired statistics, and six negative cases
and leaves symbols null. No executable or input archive is retained.

```sh
work=$(mktemp -d)
rustc=$(command -v rustc)
python3 -I -B ../hia_decimal_arm/validate.py --rustc "$rustc" --write "$work/previous.json" > "$work/previous-report.json"
python3 -I -B verify_words.py --rustc "$rustc" --parent "$work/previous.json" --write "$work/objects.json" > "$work/verified.json"
python3 -I -B word_package.py --parent "$work/previous.json" --objects "$work/objects.json" --output "$work/android.zip" > "$work/kit.json"
python3 -I -B controls.py > "$work/controls.json"
python3 -I -B generality.py > "$work/generality.json"
python3 -I -B profile_words.py --objects "$work/objects.json" > "$work/profile.json"
for name in verified kit controls generality profile; do
  cmp "$work/$name.json" "results/$name.json"
done
for i in 1 2; do
  python3 -I -B review_words.py --root "results/words-411-$i" --parent "$work/previous.json" --objects "$work/objects.json" > "$work/review-$i.json"
done
```
