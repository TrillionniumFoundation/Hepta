# Same algorithms in three languages

This [follow-up](../hia_leaf_stream/README.md) compares the same two
kernels with handwritten equivalents of the HIA specializations. The
histogram performs eight ordered increments per loop with a scalar tail.
The JSON indexer uses a byte-major 256 × 4 transition table and propagates
the state across chunks. Rust and C++ retain their original buffer ABI,
range, overlap and status checks. The two new controls use the same flags
as their respective ordinary builds, including native CPU targeting and
level 3 optimization. Rust 1.98 and Clang++ 18.1 both reproduced their
matched binaries in a separate directory after timing.

## One physical Intel Core i5-3230M

Median elapsed milliseconds across 24 rounds are shown below. The last
column processes a single decompressed historical CI report.

| Implementation | 135,051,864 B histogram | 979 JSON files, 24,884,893 B | 53,015,541 B CI report |
| --- | ---: | ---: | ---: |
| HIA compact | 220.128 | 144.828 | 307.431 |
| HIA tables | 90.142 | 49.134 | 104.720 |
| C++ ordinary | 97.015 | 55.602 | 123.759 |
| Rust ordinary | 90.293 | 49.993 | 114.153 |
| C++ matched | 90.243 | 51.556 | 109.971 |
| Rust matched | 90.128 | 51.493 | 109.602 |

The histogram medians of the three specialized builds differ by less
than 0.13%. HIA took less time than matched Rust in 9 of 24 rounds and
less than matched C++ in 16. On the two JSON inputs the paired median
HIA/Rust time ratios were 0.9540 and 0.9557. HIA took less time than
matched Rust in 23 and 22 rounds, respectively. Against matched C++ the
ratios were 0.9535 and 0.9548 with 22 faster rounds on each input.
On the repository JSON files ordinary Rust was also faster than its own
table variant. This single-host experiment supports no general language
ranking. The indexer finds structural punctuation and quote spans. It
does no grammar validation.

The original compiler image hashes, observer, inputs, complete reference
outputs and timing boundaries were fixed. Each arm ran in a separate
process per task, round and warmup. Each arm occupied each position four
times. Each ordered adjacent pair occurred four times. All 432 measured
and 18 warmup processes checked every output byte and every chunk status.
The driver retained 6,408 ABI checks and 24 deliberate output mismatches.
The observer times the kernel loop with state transfer and output writes.
It excludes loading, page prefaulting, decompression and checking.
Frequency and unrelated system activity were uncontrolled.

## Verification and replay

Run `python3 -IB experiments/hia_leaf_matched/audit.py` on the archived
[results](results.json). It reports P95, paired ratios and eight negative
checks. For new measurements use the same Intel host and environment as
the [original driver](../hia_leaf_stream/README.md), a clean detached
input checkout of `0833b58fbced0cbeac2c45b3349ad9474f9aa81d` and a separate
source tree containing the historical compiler and these experiment
directories. The driver requires original binaries to reproduce before
timing. Use an absent external destination.

```sh
nice -n 15 taskset -c 2 python3 -IB experiments/hia_leaf_matched/measure.py \
    --source "$SOURCE" --out "$FRESH"
```
