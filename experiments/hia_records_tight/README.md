# HIA canonical record packing on Linux x86-64

The HIA [short scanner](short.hepta) built by the [SSE2 copy candidate](lanes.s) took less wall time than the native Rust and C++ controls in all eight block medians of paired elapsed time ratios. On the 12-program trial, median reductions were **10.71% against Rust** and **5.79% against C++**. On a separate five-program repeat the reductions were **6.57% and 2.94%**. The earlier [single-output command](../hia_records_pack/single.hepta) still trailed both controls on pooled paired wall times.

This is one canonical JSON record workload on a shared AMD Ryzen AI MAX+ 395. The results include process launch, pipes and exit. They say nothing about end-to-end compiler throughput, complete MCP service latency or mobile performance. Both compiler changes are experimental and require no change to the installed compiler.

## Scope and controls

The [measurement](measure_tight.py) uses the frozen [record comparison](../hia_record_compare/measure_records.py) at Hepta `d4d84c54d67ace8e32f55f20c7a9d3a2db17b0c9`. Each pass sends 71 batches from 62 real HIA sources through 71 separate processes. The 2,112 function records total 20,418,048 input bytes and 20,427,125 output bytes including the record length fields. Every invocation checks the complete output against independently sorted JSON bytes, the exit code and empty stderr. Static native Rust and C++ use optimization level 3 and LTO. The [report](report.json) retains compiler versions, flags, source and executable identities, affinity and batch inventories.

The initial four blocks rebuilt all 12 commands independently. Each had 24 passes with equal coverage of every launch position and every ordered predecessor pair per batch. The [repeat](repeat_tight.py) regenerated the 71 batches, used the same binaries in reverse build order, and used a different balanced launch order and shuffling seed for 20 more passes per block. Blocks 0 and 3 allowed all 32 logical CPUs. Blocks 1 and 2 restricted execution to logical CPUs 3 and 6 on different physical cores. All 81,792 initial and 28,400 repeat process samples are retained. Each program in each block also ran the 75 primary controls, 120 extra controls and 71 warmups. There were no observed major page faults.

These were shared-host runs. One-minute load averages at observation boundaries ranged from approximately 20 to 36 on the initial trial and 27 to 28 on repeat. No timing exclusions or replacement blocks were used. Fluctuations matter for the last few percent. Against C++, the selected command won 91 of 96 initial passes and 68 of 80 on repeat. The corresponding wins against Rust were 95 of 96 and 78 of 80.

## What changed

* [loads](loads.hepta) checks common type, literal and attribute patterns in HIA and calls the single-output recognizer directly from the instruction list. It includes a checked short-token test and reuses verified delimiters in output slices. Failed probes fall back to the original grammar. It saved 9.51% versus single in the initial trial, with the same descriptor-reuse compiler.
* [short](short.hepta) adds an eight-byte probe for variable names in token arrays. It compares the exact opening quote and `v`, accepts only printable bytes in the range 0x30 through 0x3f before the closing quote, and verifies the quote itself. This preserves the original token grammar, which permits punctuation. The median gain over loads was 0.72%. [aggr](aggr.hepta) also applies it to the instruction output name. That extra probe cost 0.38% on paired wall time.
* [pair](pair.s) uses scalar head and tail loads on checked disjoint copies of 8 to 32 bytes. [lanes](lanes.s) uses scalar loads for 8 to 15 bytes and unaligned SSE2 loads for 16 to 64. Both retain the existing zero-length and bounds handling and fall back to `rep movsb` for other lengths. The overlapping move operation is unchanged. [emit.py](emit.py) verifies assembler text against the bytes it inserts in the isolated HIA compiler generator.
* With identical short source the SSE2 template improved paired elapsed time by 1.65% initially and 1.62% on repeat. On repeat, the marginal elapsed median for short was 0.20 ms lower than for lanes_short. Pairwise medians and marginal medians summarize different distributions. Short alone had a 1.21% paired advantage versus C++ on repeat and lost one block by 0.20%.

## Measurements

All entries are median milliseconds per 71-process pass. Ratios above use paired pass totals. CPU is the sum of child user and system time. The [summary](summary.json) also includes affinity groups, resources, pass wins and batch wins.

| Program | ELF bytes | Initial wall | Initial CPU | Repeat wall | Repeat CPU |
|---|---:|---:|---:|---:|---:|
| single | 81,594 | 60.089 | 51.513 | 61.212 | 51.441 |
| loads | 86,283 | 54.361 | 45.801 | — | — |
| pair_loads | 87,849 | 54.040 | 45.370 | — | — |
| lanes_loads | 88,777 | 53.326 | 45.088 | — | — |
| short | 87,095 | 53.981 | 45.623 | 55.025 | 45.519 |
| pair_short | 88,661 | 53.545 | 45.322 | — | — |
| lanes_short | 89,589 | 53.036 | 44.248 | 55.225 | 44.370 |
| aggr | 88,128 | 54.363 | 46.027 | — | — |
| pair_aggr | 89,694 | 53.855 | 45.523 | — | — |
| lanes_aggr | 90,622 | 53.135 | 44.422 | — | — |
| Rust | 1,166,528 | 58.707 | 50.519 | 58.960 | 49.655 |
| C++ | 821,736 | 55.596 | 47.526 | 56.252 | 46.935 |

## Correctness

Both changed compiler checkouts passed all 11 cold replay checks and 5,157 fixed Core checks under the original 180-second deadline. Elapsed times were 79.88 and 59.16 seconds. The three CLI builds per block converged, emitted the expected flat images and passed the swap controls. The [qualification](qualification.json) records 26 controller tests, seven filters and 1,206 input and output pairs compared to stock per compiler. The three schema filters remain pending. Each compiler also built a small HIA range-copy command. Its 1,232 successful cases vary source and destination alignments and counts from zero through the copy thresholds, with an exact end boundary. The 79 malformed frames check explicit program refusals. The entire 512-byte output, including both untouched guard regions, is compared for every success.

The [validation](validation.json) compares all ten measured HIA commands with fresh builds. The original M3 compiler and installed Agent produced identical bytes for each normal and specialization-only source. Both forms of all ten candidates reproduced the 71 real batches. Ordinary candidates passed 4,043 controls each. Their specialization-only counterparts refused the 141 late or fallback cases as required within the 3,968 applicable controls. Another 1,368 targeted checks per form cover all possible byte values in five positions of short variable names, varied lengths and literal endings. Those checks also ran on the original bounded HIA, Rust and C++ commands. The HIA VM ran 30 cases with nonzero output and scratch for every normal candidate.

## Offline checks

Run these with the prior experiments alongside this directory.

```bash
python3 -I -S -B test_tight.py
python3 -I -S -B analyze_tight.py | cmp - summary.json
```

## Fresh reproduction

Start with the [pack study setup](../hia_records_pack/README.md#fresh-trial) and the same clean checkout, M3, baseline source parameters and dependencies. Use Bash and a private empty output directory. GNU as and objcopy are required for the candidate byte check. The original controller reference can be reused from the [descriptor trial](../hia_records_borrow/README.md) on this exact checkout or regenerated as below. Fresh report hashes will differ.

```bash
set -euo pipefail
umask 077
HERE=$PWD
PACK=$(realpath ../hia_records_pack)
T="$OUT/tight"
mkdir -m 700 "$T"
(cd "$ROOT" && python3 -I -B tools/qualify_hia_controller_stdio.py --directory "$T/stock")
for kind in pair lanes; do
  dst="$T/$kind"
  mkdir -m 700 "$dst"
  (
    umask 022
    git clone --local --no-hardlinks "$ROOT" "$dst/isolated"
    cd "$dst/isolated"
    git apply "$BORROW/borrow.patch"
    python3 -I -S -B "$HERE/emit.py" "$PWD" "$kind"
    python3 -I -S -B tools/generate_hia_selfhost.py > "$dst/generate.json"
    python3 -I -S -B tools/generate_hia_selfhost_contract.py
    python3 -I -S -B tools/generate_hia_selfhost_contract.py --check
    umask 077
    python3 -I -B tools/replay_hia_selfhost_cold.py --output "$dst/cold.json"
    python3 -I -B tools/qualify_hia_controller_stdio.py --directory "$dst/stdio"
  )
  sed '1s/ selfhost$/ selfhost_exec/' "$dst/isolated/examples/hia_bootstrap/selfhost.hepta" > "$dst/cli.hepta"
  driver="$SEED"
  for i in 1 2 3; do
    "$driver" < "$dst/cli.hepta" > "$dst/cmd$i"
    driver="$dst/cmd$i"
    chmod 500 "$driver"
  done
  cmp "$dst/cmd2" "$dst/cmd3"
done
python3 -I -B qualify.py --root "$ROOT" --words "$WORDS_DIR/generate.py" --snapshots "$T" \
  --stock "$T/stock" --borrow "$BORROW" --output "$T/qual"
python3 -I -B measure_tight.py --root "$ROOT" --compiler "$SEED" --output "$T/runs" \
  --compare "$COMPARE" --cpus 3 6 --bulk "$BULK" --full "$FULL" --borrow "$BORROW" \
  --program "$SNAPSHOT/examples/hia_bootstrap/selfhost.hepta" --source "$WORDS" \
  --words "$PRIOR" --parent "$WORDS_DIR/generate.py" --pack "$PACK" \
  --pair "$T/pair/isolated/examples/hia_bootstrap/selfhost.hepta" \
  --lanes "$T/lanes/isolated/examples/hia_bootstrap/selfhost.hepta"
python3 -I -B confirm_tight.py --root "$ROOT" --records "$T/runs" --compiler "$SEED" \
  --agent "$AGENT" --bulk "$(realpath ../hia_record_bulk/check.py)" --words "$WORDS_DIR/verify.py" \
  --measure "$COMPARE/measure_records.py" --out "$T/validation"
python3 -I -B repeat_tight.py --root "$ROOT" --records "$T/runs" --pack "$PACK" \
  --compare "$COMPARE" --output "$T/repeat"
python3 -I -S -B analyze_tight.py --records "$T/runs" --repeat "$T/repeat" \
  --validation "$T/validation/validation.json" --qualification "$T/qual/qualification.json" > "$T/summary.json"
```
