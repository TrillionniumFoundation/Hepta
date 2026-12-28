# Word scanning with three HIA compiler variants

This trial measures [the same word-scanning program](../hia_record_words/words.hepta) built with three compiler variants. A fourth HIA executable builds the earlier bulk program with the same descriptor-reuse backend. All six programs, including Rust and C++, ran against the original 71 batches, with a new balanced order in each block.

## Matched results

Times are median milliseconds per 71-process pass. Every process read one full batch from stdin. Timing includes start, pipe transfer, execution and exit. Child CPU includes user and system time. Blocks 0 and 3 used the original CPU set. Blocks 1 and 2 used two separate physical cores. The reference hardware, software versions and build flags are recorded in [report.json](report.json).

| Program | ELF bytes | Wall 0 | Wall 1 | Wall 2 | Wall 3 | Pooled wall | Pooled CPU |
|---|---:|---:|---:|---:|---:|---:|---:|
| Stock + words | 182,010 | 101.375 | 92.277 | 97.386 | 100.566 | 99.118 | 91.262 |
| Full + words | 120,754 | 76.573 | 69.735 | 73.922 | 77.172 | 75.361 | 67.399 |
| Reuse + words | 75,205 | 69.386 | 62.243 | 63.364 | 68.299 | 66.823 | 59.194 |
| Reuse + bulk | 76,031 | 80.221 | 73.379 | 76.597 | 79.398 | 77.994 | 71.082 |
| Rust | 1,166,528 | 54.995 | 51.899 | 56.195 | 55.480 | 54.548 | 47.438 |
| C++ | 821,736 | 53.896 | 49.266 | 53.025 | 53.081 | 52.689 | 45.624 |

The word algorithm reduced time by 14.89% with the reuse compiler held fixed. With the word algorithm held fixed, full saved 24.43% versus stock and reuse saved another 11.30% versus full. These are medians of same-pass wall ratios. Reuse + words won all 48 full passes against the other HIA entries and all 71 per-batch medians against each. It took 20.44% longer than Rust and 26.35% longer than C++ on paired passes. It won 13 batch medians against Rust and two against C++. Neither comparison produced a faster complete pass.

## Verification boundary

[measure_words.py](measure_words.py) reuses the original three-generation builds, static native compilation flags, [four compiler swap controls](../hia_partition_next/swap.hepta) and the conflicting-loan refusal. Shared executable digests match the [previous six-way study](../hia_records_borrow/README.md). Each program and rebuild passed 31 positive and 44 refusal controls before 71 warmup batches. Every measured process verified exit status, empty stderr and all output bytes. Each pass covers 2,112 functions and emits 20,427,125 bytes, including the record lengths.

The [direct qualification](direct.json) checked the exact d4d84c5 isolated source used here. It passed all 5,157 fixed Core checks in 71.228 seconds. The [independent cold export](../hia_records_borrow/repeat.json) passed the same 5,157 checks and all 11 outer checks in 70.847 seconds. Both reports bind the same three identical flat generations and matching modified-wrapper generations. [fixed.py](fixed.py) also recompiled both the flat compiler and word-scanner executable with each of the four fresh CLI builds and compared the measured binaries byte for byte. The compiler changes remain experimental.

## Replay

The offline verifier checks all four streams, including a recomputed order for each of 20,448 invocations.

```bash
python3 -I -S -B test_words.py
python3 -I -S -B analyze_words.py | cmp - summary.json
```

For a fresh run, first follow the [descriptor-reuse qualification recipe](../hia_records_borrow/README.md) through the second snapshot. Retain the same absolute `ROOT`, `OUT`, `SEED`, `FULL`, `BULK` and `COMPARE` paths. The private output tree must have space for another direct qualification. Select two available logical CPUs on separate cores. Then run the following commands from this directory.

```bash
set -eu
umask 077
BORROW=$(realpath ../hia_records_borrow)
WORDS=$(realpath ../hia_record_words/words.hepta)
SNAPSHOT="$OUT/second/isolated"
WORK="$OUT/words"
mkdir -m 700 "$WORK"
python3 -I -B measure_words.py --root "$ROOT" --compiler "$SEED" --output "$WORK/runs" \
  --compare "$COMPARE" --cpus 3 6 --source "$BULK" --full "$FULL" --borrow "$BORROW" \
  --program "$SNAPSHOT/examples/hia_bootstrap/selfhost.hepta" --words "$WORDS"
(cd "$SNAPSHOT" && python3 -I -S -B tools/qualify_hia_selfhost.py --output "$WORK/fixed.json")
python3 -I -S -B fixed.py --snapshot "$SNAPSHOT" --work "$WORK" --records "$WORK/runs" \
  --program "$WORDS" --borrow "$BORROW" --replay "$OUT/repeat.json" > "$WORK/direct.json"
python3 -I -S -B analyze_words.py --records "$WORK/runs" > "$WORK/summary.json"
```

[summary.json](summary.json) contains all block and affinity medians, paired counts, context-dependent program comparisons and resource counters. Measurements belong to the stated host and workload.
