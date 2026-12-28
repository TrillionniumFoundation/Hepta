# Direct packing of canonical function records

[The single-output variant](single.hepta) reduced elapsed time by **14.45%** versus the previous HIA [word scanner](../hia_record_words/words.hepta) on paired passes. All 72 passes improved. The remaining median paired gaps were 3.99% versus Rust and 8.37% versus C++. It won one full pass against each. No timing here establishes cross-platform performance or a compiler release.

## What changed

All six variants produce the original length-prefixed canonical JSON function records. All share the validated compact grammar, the original bounded fallback and the same [descriptor-reuse compiler](../hia_records_borrow/README.md). They use the same input, output and workspace limits.

1. [stream](generate.py) keeps an input working copy in scratch, then writes each root object at its final output position. The body starts nine bytes after the cursor, leaving the eight-byte length and opening brace. Failed recognition restarts the original parser on immutable input.
2. [blocks](generate.py) places validated blocks in the final array positions. It exploits the unchanged byte width of sorted field groups. A following array end replaces the last tentative comma.
3. [scatter](scatter.py) removes the full working copy. It writes verified spans directly from the immutable input into output. Each offset comes from an already matched key, delimiter or child span. Reversing the order of two branch destinations requires retaining both split positions. Only six eight-byte scratch slots starting at offset 910,000 are needed for these cursors on the fast path.
4. [slim](quick.py) removes unused mutable-buffer arguments from read-only helpers. This retains the same token and array parser.
5. [single](quick.py) matches the exact one-output instruction prefix and parses both name and type with the original string scanner. Other instructions still use the general instruction path. It had the lowest pooled wall and child CPU times.
6. [literal](literal.py) also checks the exact constant-operation envelope, preserving the scalar parser and both closing delimiters. [The resulting program](literal.hepta) was slightly larger and had a median paired time ratio of 1.00174 versus single.

Sorting preserves key, value, delimiter and object widths. The output limit covers at most 900,000 input bytes plus at most 256 length headers of eight bytes each. The underlying HIA buffer operations still enforce their range checks. An unsuccessful command exposes no stdout.

## Complete input and output checks

Each fresh build reconstructed 71 batches from 62 HIA files containing 2,112 functions. Each measured pass read 20,418,048 bytes and wrote 20,427,125 bytes. The full sorted output and every length prefix were compared with the existing independent JSON reference. Every measured or control process had to produce the correct exit code and empty stderr.

* [measure_pack.py](measure_pack.py) independently rebuilt all executables four times. Every build used the original 75 controls and [120 additional cases](controls.py) per program before the 71 warmup batches. The extra cases include 256 records, 899,999 through 900,001 bytes, long arrays, varying field order, later generic records and invalid bytes following a valid prefix.
* [confirm_pack.py](confirm_pack.py) rebuilt the six variants and their six specialization-only forms with the original compiler, the installed native Agent and the experimental compiler. The Agent and original compiler produced identical bytes for each source. Each ordinary experimental image matched the measured command. The specialization-only form changes only the unique entry-point call to the fallback into a refusal.
* All twelve experimental forms reproduced all 71 real batches. This establishes that the workload reached the new paths. Ordinary images and the original bounded command also passed all **4,043** existing controls. Specialization-only images ran the 3,968 cases outside the original general grammar fixtures. The 99 fallback and 42 late-restart cases required explicit refusal there.
* Each ordinary HIA source ran 30 selected cases in the reference VM with nonzero output and scratch bytes. The VM had to preserve the input and match the status and complete successful result. [validation.json](validation.json) includes the compiler and Agent pins, executable pairs, control transcript digest and VM counts.

The compiler is unchanged from the [direct fixed Core trial](../hia_records_words/direct.json) and [independent cold export](../hia_records_borrow/repeat.json). Both passed all 5,157 checks at d4d84c5. This experiment built new HIA programs using that compiler.

## Process measurements

A balanced nine-program order and its reverse gave every program each position twice and each ordered predecessor pair twice per batch and block. Each block had 18 passes. The four complete sample streams contain 46,008 measured processes. Blocks 0 and 3 used the original CPU set. Blocks 1 and 2 used logical CPUs 3 and 6 on different physical cores. Rust and C++ used the same static, native CPU, level 3 optimization and LTO builds as the preceding comparison.

Times are median milliseconds per 71-process pass. Wall time includes launch, pipes and process exit. CPU sums child user and system time. No measured invocation recorded a major page fault.

| Program | ELF bytes | Wall 0 | Wall 1 | Wall 2 | Wall 3 | Pooled wall | Pooled CPU | Minor faults |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Word baseline | 75,205 | 68.783 | 62.086 | 63.250 | 69.124 | 66.465 | 59.578 | 16,648.5 |
| Stream | 75,365 | 67.686 | 64.730 | 65.001 | 67.821 | 66.006 | 58.459 | 16,643 |
| Blocks | 75,889 | 67.867 | 62.227 | 62.190 | 67.826 | 64.860 | 57.906 | 16,665.5 |
| Scatter | 76,567 | 60.349 | 56.257 | 56.808 | 61.789 | 59.318 | 51.925 | 11,631 |
| Slim | 75,391 | 59.684 | 54.335 | 55.185 | 59.854 | 57.263 | 50.547 | 11,602 |
| Single | 81,594 | 57.612 | 54.083 | 53.851 | 59.329 | 56.586 | 49.705 | 11,859.5 |
| Literal | 84,220 | 59.060 | 53.897 | 54.960 | 59.033 | 56.693 | 49.866 | 11,850 |
| Rust | 1,166,528 | 54.632 | 52.227 | 53.439 | 55.270 | 54.144 | 47.334 | 13,275 |
| C++ | 821,736 | 54.006 | 49.687 | 50.612 | 53.243 | 52.274 | 45.414 | 13,293 |

The strongest individual improvement came from scatter, which saved 9.24% versus blocks and removed about 5,000 minor faults per pass. Stream by itself had a paired ratio of 1.01301 versus the word baseline, despite a slightly lower marginal median. Single won 35 of the 71 batch medians against Rust and 19 against C++. The two-core paired gaps were 3.00% and 7.88%. On the original CPU set the gaps were 7.04% and 9.48%. The [summary](summary.json) includes per-block ratios, per-batch wins and resource counts. All quoted comparisons use the median of same-pass ratios.

## Offline replay

Run from this directory with the preceding studies alongside it.

```bash
python3 -I -S -B test_pack.py
python3 -I -S -B analyze_pack.py | cmp - summary.json
```

## Fresh trial

Follow the [word-scanner recipe](../hia_records_words/README.md) for the absolute checkout, trusted M3, isolated compiler source and comparison paths. Keep the same `ROOT`, `SEED`, `OUT`, `SNAPSHOT`, `COMPARE`, `FULL`, `BORROW`, `BULK` and `WORDS` variables. Set `AGENT` to the trusted installed Agent executable with SHA-256 `66f84136964760e1669cd102650e2776aa532d62d8d4e7063dcb138cd5b8c7f2`. Use the same Linux x86-64 dependencies and choose two permitted CPU numbers on separate physical cores.

```bash
set -eu
umask 077
WORDS_DIR=$(realpath ../hia_record_words)
PRIOR=$(realpath ../hia_records_words)
WORK="$OUT/pack"
mkdir -m 700 "$WORK"
python3 -I -B measure_pack.py --root "$ROOT" --compiler "$SEED" --output "$WORK/runs" \
  --compare "$COMPARE" --cpus 3 6 --bulk "$BULK" --full "$FULL" --borrow "$BORROW" \
  --program "$SNAPSHOT/examples/hia_bootstrap/selfhost.hepta" --source "$WORDS" \
  --words "$PRIOR" --parent "$WORDS_DIR/generate.py"
cmp single.hepta "$WORK/runs/build-0/single.hepta"
cmp literal.hepta "$WORK/runs/build-0/literal.hepta"
python3 -I -B confirm_pack.py --root "$ROOT" --records "$WORK/runs" --compiler "$SEED" \
  --agent "$AGENT" --bulk "$(realpath ../hia_record_bulk/check.py)" --words "$WORDS_DIR/verify.py" \
  --measure "$COMPARE/measure_records.py" --out "$WORK/validation"
python3 -I -S -B analyze_pack.py --records "$WORK/runs" \
  --validation "$WORK/validation/validation.json" > "$WORK/summary.json"
```

The published receipt hashes are specific to these runs. The analyzer independently validates order, coverage, controls and program identities on fresh runs. The test suite additionally pins the committed receipts and aggregates.
